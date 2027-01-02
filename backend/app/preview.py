"""Each demo request uses a private SQLite copy. Only authenticated snapshots
produced here can be restored. No server affinity or production writes required.
"""

import base64
import hmac
import zlib
import json
import bcrypt
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from starlette.requests import Request
from starlette.responses import JSONResponse
from cryptography.exceptions import InvalidTag
from sqlalchemy.pool import StaticPool
from datetime import date, datetime, timedelta, timezone
from functools import lru_cache
import secrets
import sqlite3
import jwt
from fastapi import FastAPI, Depends
from fastapi.security import HTTPBearer
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from . import models as m
from .db import db
from .security import check, current, key, limit
from .schemas import SignIn
from .seed import guide

ACCOUNTS = {
    "admin@demo.invalid": (1, "admin", "Demo Admin", "AdminView27"),
    "collector@demo.invalid": (2, "worker", "Demo Collector", "CollectView27"),
    "home@demo.invalid": (3, "household", "Demo Household", "HomeView27"),
}


@lru_cache(maxsize=2)
def sample(today):
    engine = create_engine("sqlite://", poolclass=StaticPool)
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
                loss = (0.30 if i % 2 == 0 else 0.075) if j < 28 else 0.25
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
                        created_at=stamp
                        if j
                        else datetime.now(timezone.utc)
                        - timedelta(hours=[9, 4, 51, 6][i]),
                    )
                )
                if status != "Pending":
                    s.add(m.Assignment(request=batch, worker=2))
                if not j:
                    s.add(
                        m.PickupPin(
                            request=batch,
                            lat=10.304 + (i // 2) * 0.0016,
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

    with engine.connect() as conn:
        raw = conn.connection.driver_connection.serialize()
    engine.dispose()
    return raw


cipher = AESGCM(hmac.digest(key.encode(), b"sortsmart/demo-snapshot/v1", "sha256"))


def seal(raw, sid):
    nonce = secrets.token_bytes(12)
    return base64.urlsafe_b64encode(
        nonce + cipher.encrypt(nonce, zlib.compress(raw, 3), sid.encode())
    ).decode()


def restore(blob, sid):
    data = base64.urlsafe_b64decode(blob)
    return zlib.decompress(cipher.decrypt(data[:12], data[12:], sid.encode()))


class Workspace:
    """Carry state in the body so even photo uploads survive serverless cold starts.
    Only this mounted app sees the inner method. Never forward paths or credentials.
    """

    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            return await self.app(scope, receive, send)
        req = Request(scope, receive)
        method = req.headers.get("x-demo-method")
        if method:
            if req.method != "POST" or method not in (
                "GET",
                "POST",
                "PUT",
                "DELETE",
                "PATCH",
            ):
                return await JSONResponse({"detail": "Invalid demo request"}, 400)(
                    scope, receive, send
                )
            snapshot, sep, body = (await req.body()).partition(b"\n")
            if not sep or len(snapshot) > 3000000:
                return await JSONResponse({"detail": "Invalid demo workspace"}, 400)(
                    scope, receive, send
                )
            req.state.snapshot = snapshot
            scope["method"] = method
            scope["headers"] = [
                (k, v) for k, v in scope["headers"] if k != b"content-length"
            ] + [(b"content-length", str(len(body)).encode())]
            original = receive

            async def replay():
                nonlocal body
                if body is None:
                    return await original()
                chunk, body = body, None
                return {"type": "http.request", "body": chunk, "more_body": False}

            receive = replay

        async def capture(message):
            if (
                message["type"] == "http.response.start"
                and message["status"] == 200
                and getattr(req.state, "save", False)
            ):
                raw = req.state.conn.serialize()
                snapshot = seal(raw, req.state.sid)
                if len(snapshot) > 3000000:
                    message["status"] = 413
                    req.state.full = True
                req.state.output = snapshot
                message["headers"] = [
                    (k, v) for k, v in message["headers"] if k != b"content-length"
                ]
            elif message["type"] == "http.response.body" and hasattr(
                req.state, "output"
            ):
                value = (
                    {"detail": "Demo storage full. Exit demo to start fresh."}
                    if getattr(req.state, "full", False)
                    else {
                        "workspace": req.state.output,
                        "result": json.loads(message["body"]),
                    }
                )
                message["body"] = json.dumps(value).encode()
                del req.state.output
            await send(message)

        try:
            await self.app(scope, receive, capture)
        finally:
            if hasattr(req.state, "conn"):
                req.state.conn.close()


def preview_db(request: Request):
    # Nested role and route dependencies must share the same writable copy.
    if hasattr(request.state, "session"):
        yield request.state.session
        return
    sid = request.headers.get("x-demo-id", "standalone")
    check(0 < len(sid) <= 64, "Invalid workspace")
    blob = getattr(request.state, "snapshot", b"")
    try:
        raw = restore(blob, sid) if blob else sample(date.today())
    except (ValueError, InvalidTag, zlib.error):
        check(False, "Demo expired. Reset the demo to continue.", 409)
    connection = sqlite3.connect(":memory:", check_same_thread=False)
    connection.deserialize(raw)
    request.state.conn = connection
    request.state.sid = sid
    engine = create_engine(
        "sqlite://", creator=lambda: connection, poolclass=StaticPool
    )
    with Session(engine, expire_on_commit=False, info={"preview": True}) as session:
        request.state.session = session
        yield session


def visitor(request: Request, auth=Depends(HTTPBearer()), s=Depends(preview_db)):
    try:
        claims = jwt.decode(
            auth.credentials,
            key,
            algorithms=["HS256"],
            audience="sortsmart-preview",
            options={"require": ["exp", "sub", "sid"]},
        )
        check(claims["sid"] == request.state.sid, "Wrong demo session", 401)
        uid = int(claims["sub"])
    except (jwt.InvalidTokenError, KeyError, ValueError):
        check(False, "Sign in to the demo again", 401)
    user = s.get(m.User, uid)
    check(
        user and user.active and user.role in ("admin", "worker", "household"),
        "Account unavailable",
        403,
    )
    request.state.save = request.method != "GET" and not request.url.path.endswith(
        "/assistant"
    )
    return user


def sample_config(s):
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
            for c, r in s.query(m.Category, m.Rule).join(m.Rule).order_by(m.Category.id)
        ],
    )


def mount_preview(app):
    from . import main, workflow, analytics, dispatch, extras
    from sqlalchemy.exc import IntegrityError
    from .security import resident

    demo = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)
    demo.add_exception_handler(IntegrityError, main.conflict)
    demo.dependency_overrides = {db: preview_db, current: visitor}

    @demo.post("/login", dependencies=[Depends(limit)])
    def login(d: SignIn, request: Request, s=Depends(preview_db)):
        email = d.email.lower()
        account = ACCOUNTS.get(email)
        user = s.query(m.User).filter_by(email=email, active=True).first()
        check(
            user
            and (not d.role or d.role == user.role)
            and (
                secrets.compare_digest(d.password.encode(), account[3].encode())
                if account
                else user.role == "worker"
                and user.password != "disabled"
                and len(d.password.encode()) <= 72
                and bcrypt.checkpw(d.password.encode(), user.password.encode())
            ),
            "Check your role, email and password or reset the demo",
            401,
        )
        return {
            "token": jwt.encode(
                dict(
                    sub=str(user.id),
                    sid=request.state.sid,
                    aud="sortsmart-preview",
                    exp=datetime.now(timezone.utc) + timedelta(hours=2),
                ),
                key,
                algorithm="HS256",
            )
        }

    @demo.get("/auth/me")
    @demo.get("/households/me", dependencies=[Depends(resident)])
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
        return sample_config(s)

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

    demo.include_router(workflow.router)
    demo.include_router(extras.extra)
    for path, handler, method in [
        ("/analytics/overview", sample_stats, "GET"),
        ("/waste/summary", sample_stats, "GET"),
        ("/households/me", main.profile, "PUT"),
        ("/users", main.users, "GET"),
        ("/users", main.create, "POST"),
        ("/users/{uid}", main.toggle, "PATCH"),
        ("/wards", main.zone, "POST"),
        ("/rules", main.guide, "POST"),
        ("/waste/records", main.entries, "GET"),
        ("/waste/records", main.record, "POST"),
        ("/waste/records/{wid}", main.record, "PUT"),
        ("/waste/records/{wid}", main.remove, "DELETE"),
        ("/collection/{id}/pin", dispatch.pin, "PUT"),
        ("/dispatch/zones", dispatch.zones, "GET"),
        ("/alerts", dispatch.alerts, "GET"),
        ("/alerts", dispatch.settings, "PUT"),
    ]:
        demo.add_api_route(path, handler, methods=[method])
    app.mount("/api/preview", Workspace(demo))
