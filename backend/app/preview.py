"""Public, read-only review accounts. Never bind these identities to PostgreSQL."""

from datetime import date, datetime, timedelta, timezone
from functools import lru_cache
import secrets
import sqlite3
import jwt
from fastapi import FastAPI, Depends
from fastapi.security import HTTPBearer
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from sqlalchemy.pool import NullPool
from . import models as m
from .db import db
from .security import check, current, key, limit
from .schemas import Login
from .seed import guide

ACCOUNTS = {
    "admin@demo.invalid": (1, "admin", "Demo Admin", "AdminView27"),
    "collector@demo.invalid": (2, "worker", "Demo Collector", "CollectView27"),
    "home@demo.invalid": (3, "household", "Demo Household", "HomeView27"),
}


@lru_cache(maxsize=2)
def sample(today):
    # Keep an anchor connection to this process-private in-memory database.
    uri = "file:preview-" + secrets.token_hex(12) + "?mode=memory&cache=shared"

    def connect():
        return sqlite3.connect(uri, uri=True, check_same_thread=False)

    anchor = connect()
    engine = create_engine("sqlite://", creator=connect, poolclass=NullPool)
    m.Base.metadata.create_all(engine)
    with Session(engine) as s, s.begin():
        for email, (uid, role, name, _) in ACCOUNTS.items():
            s.add(
                m.User(id=uid, role=role, name=name, email=email, password="disabled")
            )
        for i, (name, stream, tip, mistake) in enumerate(guide, 1):
            s.add(m.Category(id=i, name=name, stream=stream))
            s.add(
                m.Rule(
                    category=i,
                    instruction=tip,
                    mistake=mistake,
                    source="Sample guidance",
                )
            )
            s.add(
                m.Lesson(
                    id=i, category=i, question="Which material matches this guidance?"
                )
            )
        for i in (1, 2):
            s.add(
                m.Ward(
                    id=i,
                    name=f"Sample ward {i}",
                    zone="Demo zone",
                    schedule="Wednesday 9–11 am · example",
                )
            )
        for i in range(4):
            uid = i + 3
            if i:
                s.add(
                    m.User(
                        id=uid,
                        name=f"Sample family {i + 1}",
                        email=f"family{i}@demo.invalid",
                        password="disabled",
                    )
                )
            location = f"Sample pickup point {i + 1}"
            s.add(
                m.Home(
                    id=i + 1, user=uid, ward=i % 2 + 1, size=i + 2, location=location
                )
            )
            for j in range(60):
                day = today - timedelta(days=j)
                stamp = datetime.combine(day, datetime.min.time())
                batch = i * 60 + 60 - j
                cat = (i + j) % 6 + 1
                mass = 1 + ((i + 3 * j) % 8) / 8
                loss = 0.125 if j < 28 else 0.25
                s.add(
                    m.Waste(
                        id=batch,
                        home=i + 1,
                        category=cat,
                        weight=mass,
                        day=day,
                        method="Handover",
                        notes="Sample batch",
                    )
                )
                status = (
                    "Completed"
                    if j
                    else ["Assigned", "In Progress", "Pending", "Assigned"][i]
                )
                s.add(
                    m.Request(
                        id=batch,
                        waste=batch,
                        location=location,
                        status=status,
                        created_at=stamp,
                    )
                )
                if status != "Pending":
                    s.add(m.Assignment(request=batch, worker=2))
                if not j:
                    s.add(
                        m.PickupPin(
                            request=batch,
                            lat=10.304 + i * 0.002,
                            lng=76.332 + (i % 2) * 0.004,
                        )
                    )
                    continue
                dry = cat != 1
                s.add(
                    m.Collection(
                        request=batch,
                        category=cat,
                        accepted=mass,
                        notes="Sample collection",
                    )
                )
                s.add(
                    m.Audit(
                        waste=batch,
                        inspector=2,
                        audited=mass,
                        correct=mass - loss,
                        stream=mass if dry else 0,
                        contaminant=loss if dry else 0,
                        created_at=stamp,
                    )
                )
                s.add(
                    m.Movement(
                        waste=batch,
                        kind="Recycled" if dry else "Composted",
                        weight=mass - loss,
                        proof="Sample receipt",
                        verifier=1,
                        created_at=stamp,
                    )
                )
        s.add(
            m.Report(
                user=3,
                title="Missed collection",
                issue="Missed pickup",
                location="Sample pickup point 1",
                description="Please check the next collection round.",
                status="Assigned",
                worker=2,
            )
        )
        for uid in (1, 2):
            s.add(
                m.PickupAlert(
                    user=uid,
                    request=60,
                    body="Sample pickup #60 assigned to Demo Collector.",
                )
            )
        s.add(m.Progress(user=3, lesson=1, passed=True))
    return engine, anchor


def preview_db():
    engine, anchor = sample(date.today())
    with Session(engine) as session:
        session.connection().exec_driver_sql("PRAGMA query_only=ON")
        yield session


def visitor(auth=Depends(HTTPBearer()), s=Depends(preview_db)):
    try:
        email = jwt.decode(
            auth.credentials, key, algorithms=["HS256"], audience="sortsmart-preview"
        )["sub"]
        uid = ACCOUNTS[email][0]
    except (jwt.InvalidTokenError, KeyError):
        check(False, "Sign in to the demo again", 401)
    return s.get(m.User, uid)


def mount_preview(app):
    demo = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)
    demo.dependency_overrides = {db: preview_db, current: visitor}

    @demo.post("/login", dependencies=[Depends(limit)])
    def login(d: Login):
        email = d.email.lower()
        account = ACCOUNTS.get(email)
        check(
            account
            and secrets.compare_digest(d.password.encode(), account[3].encode()),
            "Invalid demo credentials",
            401,
        )
        token = jwt.encode(
            dict(
                sub=email,
                aud="sortsmart-preview",
                exp=datetime.now(timezone.utc) + timedelta(hours=2),
            ),
            key,
            algorithm="HS256",
        )
        return {"token": token}

    @demo.get("/auth/me")
    def me(u=Depends(visitor), s=Depends(preview_db)):
        return dict(
            id=u.id,
            email=u.email,
            name=u.name,
            role=u.role,
            preview=True,
            home=s.query(m.Home).filter_by(user=u.id).first(),
        )

    @demo.get("/config")
    def config(u=Depends(visitor), s=Depends(preview_db)):
        return dict(
            mode="demo",
            localGuide=True,
            wards=s.query(m.Ward).all(),
            categories=[
                dict(
                    id=c.id,
                    name=c.name,
                    stream=c.stream,
                    instruction=r.instruction,
                    mistake=r.mistake,
                    source=r.source,
                )
                for c, r in s.query(m.Category, m.Rule)
                .join(m.Rule)
                .order_by(m.Category.id)
            ],
        )

    # Explicit allowlist. Keep the original role checks and replace both session dependencies.
    from . import main, workflow, analytics, dispatch, extras

    def sample_stats(
        start: date,
        end: date,
        baseline: date | None = None,
        ward: int = 0,
        category: int = 0,
        status: str = "",
        participation: str = "",
        s=Depends(preview_db),
        u=Depends(visitor),
    ):
        check(u.role in ("household", "admin"), "Access denied", 403)
        stats = analytics.overview(
            start, end, baseline, ward, category, status, participation, s, u
        )
        return {**stats, "mode": "demo"}

    for path, handler in {
        "/users": main.users,
        "/collection/requests": workflow.requests,
        "/waste/records": main.entries,
        "/recycling/records": workflow.history,
        "/analytics/overview": sample_stats,
        "/waste/summary": sample_stats,
        "/reports": workflow.reports,
        "/alerts": dispatch.alerts,
        "/education": extras.learn,
    }.items():
        demo.add_api_route(path, handler, methods=["GET"])
    app.mount("/api/preview", demo)
