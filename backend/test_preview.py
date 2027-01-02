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
                assert c.post(url + "/users", json={}).status_code == 405
                assert c.put(url + "/alerts", json={}).status_code == 405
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
