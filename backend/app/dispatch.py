import hashlib, secrets
from typing import Literal
from fastapi import APIRouter, Depends, Header
from pydantic import Field
from .models import PickupPin, AlertSettings, PickupAlert, Request, Home, Waste, User
from .schemas import Data
from .security import check, roles, resident, limit
from .db import db
from .priority import board, priority_message

dispatch = APIRouter()
staff = roles("admin", "worker")


@dispatch.get("/dispatch/zones")
def zones(days: Literal["7", "28", "90"] = "28", s=Depends(db), u=Depends(staff)):
    return board(s, u, int(days))


class Pin(Data):
    lat: float = Field(ge=-90, le=90)
    lng: float = Field(ge=-180, le=180)


def clear_pin(s, id):
    s.query(PickupPin).filter_by(request=id).delete()


@dispatch.put("/collection/{id}/pin")
def pin(id: int, d: Pin | None = None, s=Depends(db), u=Depends(resident)):
    r = s.query(Request).filter_by(id=id).with_for_update().first()
    check(
        r and s.get(Home, s.get(Waste, r.waste).home).user == u.id,
        "Private pickup",
        403,
    )
    check(r.status in ["Pending", "Assigned", "In Progress"], "Pickup closed")
    clear_pin(s, id)
    if d:
        s.add(PickupPin(request=id, lat=d.lat, lng=d.lng))
    s.commit()


class Contacts(Data):
    email: str = Field(
        default="",
        max_length=200,
        pattern=r"^$|^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$",
    )
    phone: str = Field(default="", pattern=r"^$|^\+[1-9][0-9]{7,14}$")


def notify(s, r, event, worker=None):
    q = (
        s.query(User, AlertSettings)
        .outerjoin(AlertSettings, AlertSettings.user == User.id)
        .filter(User.active.is_(True))
    )
    q = q.filter(User.id == worker) if worker else q.filter(User.role == "admin")
    for who, p in q:
        # Supersede stale alerts while preserving the in-app history.
        for channel in ["email", "sms"]:
            s.query(PickupAlert).filter_by(
                user=who.id, request=r.id, **{channel: "Queued"}
            ).update({channel: "Superseded"})
        s.add(
            PickupAlert(
                user=who.id,
                request=r.id,
                body=f"SortSmart #{r.id} - {event}. Open Collections for details.",
                email="Queued" if p and p.digest and p.email else "Off",
                sms="Queued" if p and p.digest and p.phone else "Off",
            )
        )


@dispatch.get("/alerts")
def alerts(s=Depends(db), u=Depends(staff)):
    p = s.query(AlertSettings).filter_by(user=u.id).first()
    rows = (
        s.query(PickupAlert)
        .filter_by(user=u.id)
        .order_by(PickupAlert.id.desc())
        .limit(30)
    )
    by_id = {x["id"]: zone for zone in board(s, u)["zones"] for x in zone["stops"]}
    return dict(
        email=p.email if p else "",
        phone=p.phone if p else "",
        connected=bool(p and p.digest),
        records=[
            dict(
                id=a.id,
                body=a.body,
                date=a.created_at,
                email=a.email,
                sms=a.sms,
                context=priority_message(by_id[a.request])
                if a.request in by_id
                else None,
            )
            for a in rows
        ],
    )


@dispatch.put("/alerts")
def settings(d: Contacts, s=Depends(db), u=Depends(staff)):
    s.query(User).filter_by(id=u.id).with_for_update().one()
    p = s.query(AlertSettings).filter_by(user=u.id).first()
    if not p:
        p = AlertSettings(user=u.id)
        s.add(p)
    for channel in ["email", "sms"]:
        s.query(PickupAlert).filter_by(user=u.id, **{channel: "Queued"}).update(
            {channel: "Cancelled"}
        )
    p.email, p.phone = d.email, d.phone
    key = secrets.token_urlsafe(32) if d.email or d.phone else None
    p.digest = hashlib.sha256(key.encode()).hexdigest() if key else None
    s.commit()
    return dict(key=key)


def account(s, key):
    digest = hashlib.sha256(key.encode()).hexdigest()
    p = (
        s.query(AlertSettings)
        .join(User, User.id == AlertSettings.user)
        .filter(
            User.active.is_(True),
            User.role.in_(["admin", "worker"]),
            AlertSettings.digest == digest,
        )
        .with_for_update(of=AlertSettings)
        .first()
    )
    check(p, "Invalid alert key", 403)
    return p


Channel = Literal["email", "sms"]


@dispatch.post("/automation/{channel}/claim", dependencies=[Depends(limit)])
def claim(channel: Channel, x_alert_key: str = Header(), s=Depends(db)):
    p = account(s, x_alert_key)
    dest = p.email if channel == "email" else p.phone
    if not dest:
        return []
    rows = (
        s.query(PickupAlert)
        .filter_by(user=p.user, **{channel: "Queued"})
        .order_by(PickupAlert.id)
        .limit(5)
        .with_for_update(skip_locked=True)
        .all()
    )
    result = []
    owner = s.get(User, p.user)
    zone_by_request = (
        {stop["id"]: z for z in board(s, owner)["zones"] for stop in z["stops"]}
        if rows
        else {}
    )
    for row in rows:
        setattr(row, channel, "Claimed")
        zone = zone_by_request.get(row.request)
        detail = (" " + priority_message(zone)) if zone and channel == "email" else ""
        result.append(
            dict(
                id=row.id,
                to=dest,
                message=row.body + detail,
                priority=zone["risk"] if zone else "Update",
                request=row.request,
            )
        )
    s.commit()
    return result


@dispatch.post("/automation/{channel}/{id}/ack", dependencies=[Depends(limit)])
def ack(channel: Channel, id: int, x_alert_key: str = Header(), s=Depends(db)):
    p = account(s, x_alert_key)
    row = s.query(PickupAlert).filter_by(id=id, user=p.user).with_for_update().first()
    check(
        row and getattr(row, channel) in ["Claimed", "Submitted"], "Unknown alert", 404
    )
    setattr(row, channel, "Submitted")
    s.commit()
    return {"ok": True}
