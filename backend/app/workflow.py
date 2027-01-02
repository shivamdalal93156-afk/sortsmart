from fastapi import APIRouter
from .models import *
from .security import *
from . import schemas as dto
from .seed import add
from .dispatch import notify, clear_pin

router = APIRouter()


def locked(s, model, id):
    row = s.query(model).filter_by(id=id).with_for_update().first()
    check(row, "Record missing", 404)
    return row


def valid_worker(s, id):
    check(
        s.query(User).filter_by(id=id, role="worker", active=True).first(),
        "Choose an active worker",
    )


@router.post("/collection/requests")
def pickup(d: dto.Pickup, s=Depends(db), u=Depends(resident)):
    x = locked(s, Waste, d.waste)
    h = s.get(Home, x.home)
    check(h.user == u.id, "Unavailable", 403)
    check(not s.query(Audit).filter_by(waste=x.id).first(), "Batch already audited")
    check(
        x.method == "Handover" and not s.query(Movement).filter_by(waste=x.id).first(),
        "Entry unavailable",
    )
    r = s.query(Request).filter_by(waste=x.id).first()
    if r:
        check(r.status == "Cancelled", "Already requested")
        r.status = "Pending"
        r.location = h.location
    else:
        r = add(s, Request(waste=x.id, location=h.location))
    notify(s, r, "New pickup requested")
    s.commit()
    return r


@router.get("/collection/requests")
def requests(s=Depends(db), u=Depends(roles("admin", "worker", "household"))):
    q = (
        s.query(Request, Waste, Assignment, Collection, PickupPin)
        .join(Waste, Request.waste == Waste.id)
        .join(Home, Waste.home == Home.id)
        .outerjoin(Assignment, Assignment.request == Request.id)
        .outerjoin(Collection, Collection.request == Request.id)
        .outerjoin(PickupPin, PickupPin.request == Request.id)
    )
    if u.role == "household":
        q = q.filter(Home.user == u.id)
    if u.role == "worker":
        q = q.filter(Assignment.worker == u.id)
    return [
        dict(
            id=r.id,
            waste=x.id,
            category=x.category,
            weight=x.weight,
            day=x.day,
            status=r.status,
            location=r.location
            if r.status in ["Pending", "Assigned", "In Progress"]
            else None,
            pin=[float(pin.lat), float(pin.lng)]
            if pin and r.status in ["Pending", "Assigned", "In Progress"]
            else None,
            worker=a.worker if a else None,
            result=c,
        )
        for r, x, a, c, pin in q.order_by(Request.id.desc())
    ]


@router.post("/collection/{id}/assign")
def assign(id: int, d: dto.Assign, s=Depends(db), u=Depends(admin)):
    r = locked(s, Request, id)
    check(r.status in ["Pending", "Assigned"])
    valid_worker(s, d.worker)
    a = s.query(Assignment).filter_by(request=id).first() or add(
        s, Assignment(request=id, worker=d.worker)
    )
    if r.status == "Assigned":
        if a.worker == d.worker:
            return
        notify(s, r, "Pickup reassigned away from you", a.worker)
    a.worker = d.worker
    r.status = "Assigned"
    notify(s, r, "Pickup assigned to you", d.worker)
    s.commit()


def own(s, id, u):
    check(
        s.query(Assignment).filter_by(request=id, worker=u.id).first(),
        "Not assigned",
        403,
    )


@router.patch("/collection/{id}")
def change(id: int, s=Depends(db), u=Depends(roles("worker", "household"))):
    r = locked(s, Request, id)
    if u.role == "worker":
        own(s, id, u)
        check(r.status == "Assigned")
        r.status = "In Progress"
    else:
        check(
            s.get(Home, s.get(Waste, r.waste).home).user == u.id, "Private pickup", 403
        )
        check(r.status == "Pending")
        r.status = "Cancelled"
        clear_pin(s, id)
    notify(s, r, r.status)
    s.commit()


def audit(s, x, u, d):
    check(
        0 < d.audited <= x.weight
        and d.stream <= d.audited
        and d.contaminant <= d.stream
        and d.correct + d.contaminant <= d.audited,
        "Audit mass is inconsistent",
    )
    s.add(
        Audit(
            waste=x.id,
            inspector=u.id,
            **d.model_dump(include={"audited", "correct", "stream", "contaminant"}),
        )
    )


@router.post("/audits")
def inspect(d: dto.Inspection, s=Depends(db), u=Depends(admin)):
    x = locked(s, Waste, d.waste)
    check(
        not s.query(Request).filter_by(waste=x.id).first(),
        "Use worker audit for pickups",
    )
    audit(s, x, u, d)
    s.commit()


@router.post("/collection/{id}/finish")
def finish(id: int, d: dto.Finish, s=Depends(db), u=Depends(worker)):
    r = locked(s, Request, id)
    own(s, id, u)
    check(r.status == "In Progress")
    x = locked(s, Waste, r.waste)
    check(d.accepted + d.rejected == x.weight, "Account for the full batch weight")
    check(not d.rejected or d.reason, "Provide a rejection reason")
    audit(s, x, u, d)
    r.status = (
        "Rejected"
        if not d.accepted
        else "Partially Completed"
        if d.rejected
        else "Completed"
    )
    s.add(
        Collection(
            request=id,
            **d.model_dump(
                include={"category", "accepted", "rejected", "reason", "notes"}
            ),
        )
    )
    clear_pin(s, id)
    notify(s, r, r.status)
    s.commit()


@router.post("/recycling/records")
def verify(d: dto.Verify, s=Depends(db), u=Depends(admin)):
    x = locked(s, Waste, d.waste)
    cap = x.weight
    if x.method == "Handover":
        c = (
            s.query(Collection)
            .join(Request, Collection.request == Request.id)
            .filter(Request.waste == x.id)
            .first()
        )
        check(c, "Pickup required first")
        cap = c.accepted
    moves = s.query(Movement).filter_by(waste=x.id).all()
    stages = ["MCF", "Sorting"]
    used = sum(m.weight for m in moves if m.kind not in stages)
    check(0 < d.weight <= cap - used, "Exceeds remaining batch mass")
    if d.kind in stages:
        check(
            not used
            and not any(
                m.kind == d.kind or (d.kind == "MCF" and m.kind == "Sorting")
                for m in moves
            ),
            "Invalid stage",
        )
    s.add(Movement(verifier=u.id, **d.model_dump()))
    s.commit()


@router.get("/recycling/records")
def history(s=Depends(db), u=Depends(roles("admin", "household"))):
    q = s.query(Movement).join(Waste).join(Home)
    if u.role == "household":
        q = q.filter(Home.user == u.id)
    return [
        dict(
            waste=m.waste,
            weight=m.weight,
            kind=m.kind,
            day=m.created_at,
            proof=m.proof if u.role == "admin" else None,
        )
        for m in q.order_by(Movement.id.desc())
    ]


@router.post("/reports")
def report(d: dto.Issue, s=Depends(db), u=Depends(resident)):
    if d.photo:
        check(s.query(Photo).filter_by(id=d.photo, owner=u.id).first())
    check(
        not s.query(Report)
        .filter_by(user=u.id, issue=d.issue, location=d.location)
        .filter(Report.status.notin_(["Resolved", "Rejected"]))
        .first(),
        "Already reported",
    )
    r = add(s, Report(user=u.id, **d.model_dump()))
    s.add(History(report=r.id, actor=u.id, status=r.status))
    s.commit()


@router.get("/reports")
def reports(s=Depends(db), u=Depends(roles("admin", "worker", "household"))):
    q = s.query(Report)
    if u.role == "household":
        q = q.filter_by(user=u.id)
    if u.role == "worker":
        q = q.filter_by(worker=u.id)
    return [
        dict(
            id=r.id,
            title=r.title,
            description=r.description,
            issue=r.issue,
            location=r.location,
            status=r.status,
            photo=r.photo if u.role != "worker" else None,
            worker=r.worker,
            time=r.created_at,
        )
        for r in q.order_by(Report.id.desc())
    ]


@router.patch("/reports/{id}")
def update(id: int, d: dto.Update, s=Depends(db), u=Depends(admin)):
    r = locked(s, Report, id)
    if d.status == "Assigned":
        valid_worker(s, d.worker)
    r.status = d.status
    r.worker = d.worker if d.status == "Assigned" else None
    s.add(History(report=id, actor=u.id, status=r.status))
    s.commit()
