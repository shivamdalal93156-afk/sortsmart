from datetime import date, timedelta
from collections import Counter, defaultdict
from fastapi import APIRouter
from .models import *
from .security import *
from .db import MODE

analytics = APIRouter()


def pct(n, d):
    return round(100 * float(n) / float(d), 2) if d else None


def totals(rows, homes):
    v = Counter()
    materials = Counter()
    statuses = Counter()
    active = set()
    for x, c, r, a, p, moves in rows:
        active.add(x.home)
        v["generated"] += x.weight
        v[c.stream] += x.weight
        materials[c.name] += x.weight
        if x.method == "Compost":
            v["reported_compost"] += x.weight
        if r:
            statuses[r.status] += 1
        if a:
            for k in ["audited", "correct", "stream", "contaminant"]:
                v[k] += getattr(a, k)
        if p:
            v["collected"] += p.accepted
            v["rejected"] += p.rejected
        for m in moves:
            v[m.kind] += m.weight
    v["diverted"] = sum(v[k] for k in ["Recycled", "Composted", "Reused"])
    out = {
        k: float(v[k])
        for k in "generated Organic Dry Special Residual reported_compost collected rejected audited correct stream contaminant Recycled Composted Reused diverted".split()
    }
    out.update(
        households=len(homes),
        active=len(active),
        participation=pct(len(active), len(homes)),
        accuracy=pct(v["correct"], v["audited"]),
        contamination=pct(v["contaminant"], v["stream"]),
        diversion=pct(v["diverted"], v["generated"]),
        coverage=pct(v["audited"], v["generated"]),
        completion=pct(
            statuses["Completed"], sum(statuses.values()) - statuses["Cancelled"]
        ),
        materials=materials,
        statuses=statuses,
    )
    for key, n in [
        ("per_home", len(homes)),
        ("per_person", sum(h.size for h in homes)),
    ]:
        out[key] = round(out["generated"] / n, 3) if n and active else None
    return out


def diff(a, b):
    return {
        k: dict(change=round(b[k] - a[k], 3), relative=pct(b[k] - a[k], a[k]))
        if a[k] != None and b[k] != None and a["active"] and b["active"]
        else None
        for k in [
            "generated",
            "per_person",
            "accuracy",
            "contamination",
            "diversion",
            "participation",
            "completion",
            "diverted",
        ]
    }


def groups(rows, by, homes):
    result = defaultdict(list)
    for row in rows:
        result[by(row[0].day)].append(row)
    return [dict(label=k, **totals(v, homes)) for k, v in sorted(result.items())]


@analytics.get("/analytics/overview")
@analytics.get("/waste/summary")
def overview(
    start: date,
    end: date,
    baseline: date | None = None,
    ward: int = 0,
    category: int = 0,
    status: str = "",
    participation: str = "",
    s=Depends(db),
    u=Depends(roles("household", "admin")),
):
    days = (end - start).days + 1
    check(1 <= days <= 730, "Select 1–730 days")
    before = baseline or start - timedelta(days=days)
    stop = before + timedelta(days=days - 1)
    check(stop < start, "Baseline must end before the current period")
    q = s.query(Home)
    if u.role == "household":
        q = q.filter_by(user=u.id)
    if ward:
        q = q.filter_by(ward=ward)
    homes = q.all()
    query = (
        s.query(Waste, Category, Request, Audit, Collection)
        .join(Category, Waste.category == Category.id)
        .outerjoin(Request, Waste.id == Request.waste)
        .outerjoin(Audit, Audit.waste == Waste.id)
        .outerjoin(Collection, Collection.request == Request.id)
        .filter(Waste.home.in_([h.id for h in homes]), Waste.day.between(before, end))
    )
    if category:
        query = query.filter(Waste.category == category)
    if status:
        query = query.filter(Request.status == status)
    rows = query.all()
    moves = defaultdict(list)
    for m in s.query(Movement).filter(Movement.waste.in_([r[0].id for r in rows])):
        moves[m.waste].append(m)
    if participation:
        ids = {r[0].home for r in rows if r[0].day >= start}
        homes = [h for h in homes if (h.id in ids) == (participation == "active")]
    eligible = {h.id for h in homes}
    data = [(*r, moves[r[0].id]) for r in rows if r[0].home in eligible]
    current_rows = [r for r in data if r[0].day >= start]
    past = [r for r in data if r[0].day <= stop]
    a, b = totals(past, homes), totals(current_rows, homes)
    wards = []
    if u.role == "admin":
        for w in s.query(Ward).all():
            wh = [h for h in homes if h.ward == w.id]
            if ward and ward != w.id:
                continue
            wards.append(
                dict(
                    name=w.name,
                    **totals(
                        [r for r in current_rows if r[0].home in {h.id for h in wh}], wh
                    ),
                )
            )
    return dict(
        mode=MODE,
        before=before,
        stop=stop,
        base=a,
        now=b,
        delta=diff(a, b),
        wards=wards,
        weekly=groups(
            current_rows, lambda d: (d - timedelta(days=d.weekday())).isoformat(), homes
        ),
        monthly=groups(current_rows, lambda d: d.strftime("%Y-%m"), homes),
        days=days,
    )
