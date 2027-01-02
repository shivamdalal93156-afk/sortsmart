"""The review accounts must work even if no production SQL can run."""

from datetime import date, timedelta
from fastapi.testclient import TestClient
from app.main import app
from app.preview import ACCOUNTS
from app.db import engine
from sqlalchemy import event


def test_preview_isolated():
    def forbidden(*args):
        raise AssertionError("Demo touched the main database")

    event.listen(engine, "before_cursor_execute", forbidden)
    try:
        with TestClient(app, base_url="http://localhost") as c:
            url = "/api/preview"
            assert (
                c.post(
                    url + "/login",
                    json=dict(email="admin@demo.invalid", password="wrong"),
                ).status_code
                == 401
            )
            assert c.get(url + "/users").status_code in (401, 403)
            for email, (_, role, _, password) in ACCOUNTS.items():
                result = c.post(
                    url + "/login", json=dict(email=email, password=password)
                )
                assert result.status_code == 200
                c.headers["Authorization"] = "Bearer " + result.json()["token"]
                assert c.get(url + "/auth/me").json()["role"] == role
                assert c.get(url + "/config").json()["mode"] == "demo"
                assert c.get(url + "/users").status_code == (
                    200 if role == "admin" else 403
                )
                assert c.post(url + "/users", json={}).status_code == (
                    422 if role == "admin" else 403
                )
                assert c.put(url + "/alerts", json={}).status_code == (
                    403 if role == "household" else 200
                )
                zone = c.get(url + "/dispatch/zones")
                if role == "household":
                    assert zone.status_code == 403
                else:
                    board = zone.json()
                    assert {z["quality"] for z in board["zones"]} == {"High", "Low"}
                    assert sum(len(z["stops"]) for z in board["zones"]) == (
                        4 if role == "admin" else 3
                    )
                    assert sum(z["uncovered"] for z in board["zones"]) == (
                        1 if role == "admin" else 0
                    )
                    assert c.get(url + "/dispatch/zones?days=0").status_code == 422
                assert c.get(url + "/reports").json()
                rows = c.get(url + "/collection/requests").json()
                assert (
                    len([r for r in rows if r["pin"]])
                    == {"admin": 4, "worker": 3, "household": 1}[role]
                )
                if role != "worker":
                    d = date.today()
                    stats = c.get(
                        url + "/analytics/overview",
                        params={"start": d - timedelta(days=27), "end": d},
                    ).json()
                    assert (
                        stats["now"]["generated"] > 0 and stats["base"]["audited"] > 0
                    )
                    assert c.get(url + "/waste/records").json()
                if role == "household":
                    assert c.get(url + "/education").json()["followup"]
                # Reject preview tokens in the real auth dependency before user lookup.
                from app.security import current
                from fastapi import HTTPException
                from fastapi.security import HTTPAuthorizationCredentials
                import pytest

                with pytest.raises(HTTPException) as denial:
                    current(
                        HTTPAuthorizationCredentials(
                            scheme="Bearer", credentials=result.json()["token"]
                        ),
                        None,
                    )
                assert denial.value.status_code == 401
    finally:
        event.remove(engine, "before_cursor_execute", forbidden)


def test_workspace_round_trip():
    import json

    with TestClient(app, base_url="http://localhost/api/preview/") as c:
        state = ""

        def call(method, path, obj=None, status=200):
            nonlocal state
            r = c.post(
                path,
                headers={
                    "x-demo-id": "example",
                    "x-demo-method": method,
                    "content-type": "application/json",
                },
                content=state + "\n" + (json.dumps(obj) if obj is not None else ""),
            )
            assert r.status_code == status, r.text[:250]
            data = r.json()

            if isinstance(data, dict) and "workspace" in data:
                state = data["workspace"]
                return data["result"]
            return data

        def login(name):
            email = name + "@demo.invalid"
            _, role, _, password = ACCOUNTS[email]
            c.headers["Authorization"] = (
                "Bearer "
                + call(
                    "POST", "login", dict(email=email, password=password, role=role)
                )["token"]
            )

        call(
            "POST",
            "login",
            dict(email="home@demo.invalid", password="HomeView27", role="admin"),
            401,
        )
        login("home")
        call("GET", "users", status=403)
        call("PATCH", "collection/240", status=403)
        call("POST", "collection/180/assign", dict(worker=2), 403)
        call(
            "POST",
            "waste/records",
            dict(
                day=str(date.today()),
                weight=1,
                category=1,
                method="Handover",
                notes="Round trip",
            ),
        )
        assert state
        batch = call("GET", "waste/records")[0]
        assert batch["notes"] == "Round trip"
        call("POST", "collection/requests", dict(waste=batch["id"]))
        rid = call("GET", "collection/requests")[0]["id"]
        assert rid > 240, (rid, batch)
        login("collector")
        assert call("GET", "auth/me")["role"] == "worker"
        call("PATCH", f"collection/{rid}", status=403)
        call("GET", "users", status=403)
        call("GET", "waste/records", status=403)
        login("admin")
        call("POST", f"collection/{rid}/assign", dict(worker=2))
        call("GET", "education", status=403)
        call("GET", "households/me", status=403)
        login("collector")
        call("PATCH", f"collection/{rid}")
        call(
            "POST",
            f"collection/{rid}/finish",
            dict(
                category=1,
                accepted=1,
                rejected=0,
                audited=1,
                correct=1,
                stream=0,
                contaminant=0,
            ),
        )
        login("home")
        assert call("GET", "collection/requests")[0]["status"] == "Completed"
        call("POST", "assistant", dict(question="How do I sort plastic?"))
        assert call("POST", "education", dict(lesson=2, category=2))
        call(
            "PUT",
            "households/me",
            dict(name="Test home", location="Sample lane", size=3, ward=1),
        )
        assert call("GET", "auth/me")["name"] == "Test home"
        call(
            "POST",
            "reports",
            dict(
                title="Test",
                description="Test issue",
                issue="Overflow",
                location="Sample lane",
            ),
        )
        login("admin")
        assert call("GET", "reports")[0]["title"] == "Test"
        call(
            "POST",
            "recycling/records",
            dict(waste=batch["id"], kind="Composted", weight=1, proof="Demo receipt"),
        )
        call("POST", "wards", dict(name="Temporary", zone="Sample"))
        assert len(call("GET", "config")["wards"]) == 3
        call(
            "POST",
            "rules",
            dict(
                name="Example",
                stream="Dry",
                instruction="Separate",
                mistake="Mixing",
                source="Sample",
            ),
        )
        call("PUT", "alerts", dict(email="test@example.invalid"))
        assert call("GET", "alerts")["email"] == "test@example.invalid"
        worker = dict(email="other@example.invalid", password="sample-password")
        call("POST", "users", dict(**worker, name="Added worker"))
        uid = next(x["id"] for x in call("GET", "users") if x["name"] == "Added worker")
        creds = dict(**worker, role="worker")
        c.headers["Authorization"] = "Bearer " + call("POST", "login", creds)["token"]
        assert call("GET", "collection/requests") == []
        call("GET", "imports", status=403)
        login("admin")
        call("PATCH", f"users/{uid}")
        call("POST", "login", creds, 401)
        state = "XXX" + state[3:]
        call("GET", "auth/me", status=409)
        state = ""
        login("home")
        assert call("GET", "waste/records")[0]["notes"] == "Sample batch"


def test_regular_login_role_checks():
    from app.db import db, MODE
    from app import models as m
    from app.security import hashed
    from sqlalchemy import create_engine
    from sqlalchemy.orm import Session
    from sqlalchemy.pool import StaticPool

    engine = create_engine(
        "sqlite://", poolclass=StaticPool, connect_args={"check_same_thread": False}
    )
    m.Base.metadata.create_all(engine)

    def local_db():
        with Session(engine) as s:
            yield s

    password = "test-only-pass"
    hashed_password = hashed(password)
    with Session(engine) as s, s.begin():
        s.add(m.Environment(id=1, mode=MODE))
        for idx, role in enumerate(["household", "worker", "admin"], 1):
            s.add(
                m.User(
                    id=idx,
                    role=role,
                    email=role + "@example.test",
                    password=hashed_password,
                    name=role,
                )
            )
    app.dependency_overrides[db] = local_db
    try:
        with TestClient(app, client=("regular-login-test", 50000)) as c:
            for role in ["household", "worker", "admin"]:
                payload = dict(email=role + "@example.test", password=password)
                wrong = "admin" if role != "admin" else "household"
                assert (
                    c.post(
                        "/api/auth/login", json=dict(payload, role=wrong)
                    ).status_code
                    == 401
                )
                r = c.post("/api/auth/login", json=dict(payload, role=role))
                assert r.status_code == 200
                c.headers["Authorization"] = "Bearer " + r.json()["token"]
                assert c.get("/api/auth/me").json()["role"] == role
                assert c.get("/api/users").status_code == (
                    200 if role == "admin" else 403
                )
                assert c.get("/api/households/me").status_code == (
                    200 if role == "household" else 403
                )
                assert c.get("/api/preview/auth/me").status_code == 401
                if role == "worker":
                    with Session(engine) as s, s.begin():
                        s.get(m.User, 2).active = False
                    assert c.get("/api/collection/requests").status_code == 403
            assert (
                c.post(
                    "/api/auth/register",
                    json=dict(
                        payload,
                        role="admin",
                        ward=1,
                        location="sample",
                        size=1,
                        name="sample",
                    ),
                ).status_code
                == 422
            )
    finally:
        app.dependency_overrides.pop(db)
        engine.dispose()
