import io, os, uuid
from datetime import date
from PIL import Image
from fastapi.testclient import TestClient
from app.main import app
from app.db import db, Session, MODE
from app.analytics import pct, diff
import pytest


@pytest.fixture
def c():
    assert MODE == "demo"
    with Session() as s:
        conn = s.connection()

        def nested():
            with Session(bind=conn, join_transaction_mode="create_savepoint") as tx:
                yield tx

        app.dependency_overrides[db] = nested
        with TestClient(app) as client:
            yield client
        app.dependency_overrides.clear()
        s.rollback()


def test_math():
    assert pct(0, 0) == None and pct(3, 4) == 75
    data = dict(
        active=1,
        generated=10,
        per_person=5,
        accuracy=60,
        contamination=None,
        diversion=0,
        participation=100,
        completion=0,
        diverted=0,
    )
    assert diff(data, dict(data, accuracy=80))["accuracy"] == dict(
        change=20, relative=33.33
    )


def test_flow(c):
    def call(path, p=None, method="post", code=200, **kw):
        res = c.request(method, "/api/" + path, json=p, **kw)
        assert res.status_code == code, res.text
        if code == 200:
            return res.json()

    def auth(email):
        t = call(
            "auth/login",
            dict(email=email + "@sortsmart.test", password=os.environ["DEMO_PASSWORD"]),
        )
        c.headers["Authorization"] = "Bearer " + t["token"]

    call("auth/me", method="get", code=401)
    d = dict(
        email=uuid.uuid4().hex + "@test.net",
        name="Test",
        password="LongEnough9",
        location="test",
        size=3,
        ward=1,
    )
    t = call("auth/register", d)
    c.headers["Authorization"] = "Bearer " + t["token"]
    call("users", method="get", code=403)
    day = str(date.today())

    def stats():
        return call("analytics/overview?start=" + day + "&end=" + day, method="get")

    assert stats()["now"]["accuracy"] is None
    buf = io.BytesIO()
    Image.new("RGB", (12, 12)).save(buf, "PNG")
    call("scanner/predict", files={"file": ("x.jpg", b"bad")}, code=422)
    x = call("scanner/predict", files={"file": ("x.png", buf.getvalue())})
    assert x == {"items": []}
    assert call("check-item", files={"file": ("x.png", buf.getvalue())})["items"] == []
    entry = dict(category=2, weight=2, day=day, method="Handover")
    call("waste/records", dict(entry, weight=-1), code=422)
    path = "waste/records/" + str(call("waste/records", entry)["id"])
    call(path, entry, "put")
    call(path, method="delete")
    wid = call("waste/records", entry)["id"]
    r = call("collection/requests", dict(waste=wid))
    path = "collection/" + str(r["id"])
    auth("worker")
    call(path, method="patch", code=403)
    auth("admin")
    call(path + "/assign", dict(worker=2))
    auth("worker")
    call(path, method="patch")
    finish = dict(
        category=2,
        accepted=1.5,
        rejected=0.5,
        reason="wet",
        audited=2,
        correct=1.5,
        stream=2,
        contaminant=0.5,
    )
    call(path + "/finish", dict(finish, contaminant=3), code=422)
    call(path + "/finish", finish)
    auth("admin")
    for kind in ["MCF", "Sorting", "Recycled", "Reused"]:
        call(
            "recycling/records",
            dict(waste=wid, kind=kind, weight=1.5, proof="test receipt"),
            code=422 if kind == "Reused" else 200,
        )
    c.headers["Authorization"] = "Bearer " + t["token"]
    result = stats()
    assert (
        result["now"]["accuracy"] == 75
        and result["now"]["diversion"] == 75
        and result["now"]["contamination"] == 25
    )
    assert result["delta"]["generated"] is None
    call(
        "reports",
        dict(title="Missed", issue="Missed pickup", location="A", description="demo"),
    )
    assert len(call("reports", method="get")) == 1
    call("education", dict(lesson=1, category=1))
    assert call("education", method="get")["week"] == 1
