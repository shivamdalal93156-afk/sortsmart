"""Operational screening, not a geographic hazard prediction."""

from collections import Counter, defaultdict
from datetime import datetime, timedelta, timezone
from .models import Assignment, Audit, Home, Request, User, Ward, Waste

OPEN = ("Pending", "Assigned", "In Progress")


def board(s, u, days=28, now=None):
    now = now or datetime.now(timezone.utc)
    active = (
        s.query(Request, Home.ward, Assignment.worker)
        .join(Waste, Request.waste == Waste.id)
        .join(Home, Waste.home == Home.id)
        .outerjoin(Assignment, Assignment.request == Request.id)
        .filter(Request.status.in_(OPEN))
    )
    history = (
        s.query(Home.ward, Audit)
        .select_from(Audit)
        .join(Waste, Waste.id == Audit.waste)
        .join(Home, Home.id == Waste.home)
        .filter(
            Audit.created_at >= now - timedelta(days=days),
            Audit.created_at <= now,
            Audit.stream > 0,
        )
    )
    if u.role == "worker":
        active = active.filter(Assignment.worker == u.id)
        history = history.filter(Audit.inspector == u.id)
    open_rows = active.all()
    workers = s.query(User).filter_by(role="worker", active=True)
    if u.role == "worker":
        workers = workers.filter(User.id == u.id)
    pool = {x.id: x.name for x in workers}
    loads = Counter(worker for _, _, worker in open_rows if worker in pool)
    evidence = defaultdict(list)
    for wid, a in history:
        evidence[wid].append(a)
    zones = []
    groups = defaultdict(list)
    for r, wid, worker in open_rows:
        age = max(
            0,
            int(
                (
                    now
                    - r.created_at.replace(tzinfo=r.created_at.tzinfo or timezone.utc)
                ).total_seconds()
                / 3600
            ),
        )
        groups[wid].append(
            dict(id=r.id, hours=age, worker=worker, covered=worker in pool)
        )
    for w in s.query(Ward).filter(Ward.id.in_(list(groups))):
        stops = groups[w.id]
        samples = evidence[w.id]
        mass = sum(x.stream for x in samples)
        loss = sum(x.contaminant for x in samples)
        rate = round(100 * float(loss / mass), 1) if mass else None
        quality = (
            "Unknown"
            if len(samples) < 3
            else "High"
            if rate >= 15
            else "Watch"
            if rate >= 8
            else "Low"
        )
        oldest = max(x["hours"] for x in stops)
        uncovered = sum(not x["covered"] for x in stops)
        crew = {x["worker"] for x in stops if x["covered"]}
        heavy = any(loads[x] > 4 for x in crew)
        staffing = "High" if not crew else "Watch" if heavy or uncovered else "Low"
        delay = "High" if oldest >= 48 else "Watch" if oldest >= 24 else "Low"
        levels = [quality, staffing, delay]
        risk = next(k for k in ["High", "Watch", "Unknown", "Low"] if k in levels)
        actions = []
        if uncovered:
            actions.append("Assign coverage for " + str(uncovered) + " stop(s)")
        if oldest >= 24:
            actions.append("Review the oldest pickup first")
        if heavy:
            actions.append("Check route capacity")
        if quality in ("High", "Watch"):
            actions.append("Check for contamination at handover")
        if quality == "Unknown":
            actions.append("Collect more stream audits")
        zones.append(
            dict(
                id=w.id,
                name=w.name,
                stops=stops,
                crew=len(crew),
                uncovered=uncovered,
                hours=oldest,
                quality=quality,
                risk=risk,
                delay=delay,
                staffing=staffing,
                count=len(samples),
                stream=float(mass),
                loss=float(loss),
                rate=rate,
                action=". ".join(actions) or "Continue scheduled collection",
            )
        )
    zones.sort(
        key=lambda z: (
            ["High", "Watch", "Unknown", "Low"].index(z["risk"]),
            -z["hours"],
        )
    )
    return {
        "zones": zones,
        "team": sorted(
            [dict(id=i, name=name, load=loads[i]) for i, name in pool.items()],
            key=lambda x: (x["load"], x["id"]),
        ),
    }


def priority_message(zone):
    quality = zone["quality"]
    rate = f"{zone['rate']}%" if quality != "Unknown" else "insufficient audits"
    return f"{zone['risk']} priority. Stream contamination {rate}. {zone['uncovered']} uncovered, oldest {zone['hours']}h. {zone['action']}."
