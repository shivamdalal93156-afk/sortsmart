from test_flow import c
import uuid, os
from datetime import date


def test_supervision(c):
    def call(method, path, body=None, status=200):
        r = c.request(method, "/api/" + path, json=body)
        assert r.status_code == status, (path, r.status_code, r.text[:160])
        return r.json()

    pw = os.environ["DEMO_PASSWORD"]

    def login(who):
        x = call("POST", "auth/login", dict(email=who + "@sortsmart.test", password=pw))
        c.headers["Authorization"] = "Bearer " + x["token"]

    code = uuid.uuid4().hex
    login("admin")
    call("POST", "users", dict(name=code, email=code + "@sortsmart.test", password=pw))
    worker = next(r["id"] for r in call("GET", "users") if r["name"] == code)
    call("PATCH", f"users/{worker}")
    call("POST", "auth/login", dict(email=code + "@sortsmart.test", password=pw), 401)
    call("PATCH", f"users/{worker}")
    call("POST", "wards", dict(name=code, zone=code, schedule=code))
    call(
        "POST",
        "rules",
        dict(name=code, stream="Dry", instruction=code, mistake=code, source=code),
    )
    cfg = call("GET", "config")
    assert any(k["name"] == code for k in cfg["categories"])
    ward = next(k["id"] for k in cfg["wards"] if k["schedule"] == code)
    profile = dict(name=code, ward=ward, location=code, size=2)
    t = call(
        "POST",
        "auth/register",
        dict(**profile, email=code + "h@sortsmart.test", password=pw),
    )
    c.headers["Authorization"] = "Bearer " + t["token"]
    call("PUT", "households/me", dict(profile, size=4))
    assert call("GET", "auth/me")["home"]["size"] == 4
    call(
        "POST",
        "reports",
        dict(title=code, issue="Dumping", location=code, description=code),
    )
    rid = call("GET", "reports")[0]["id"]
    x = call(
        "POST",
        "waste/records",
        dict(weight=1, category=2, method="Handover", day=str(date.today())),
    )
    request = call("POST", "collection/requests", dict(waste=x["id"]))
    call("PATCH", "collection/" + str(request["id"]))
    assert (
        call("POST", "collection/requests", dict(waste=x["id"]))["status"] == "Pending"
    )
    w = call(
        "POST",
        "waste/records",
        dict(weight=1, category=1, method="Compost", day=str(date.today())),
    )
    login("admin")
    call(
        "POST",
        "audits",
        dict(waste=w["id"], audited=1, correct=1, stream=0, contaminant=0),
    )
    call(
        "POST",
        "recycling/records",
        dict(waste=w["id"], weight=1, kind="Composted", proof=code),
    )
    call("PATCH", f"reports/{rid}", dict(status="Assigned", worker=worker))
    login(code)
    assert call("GET", "reports")[0]["id"] == rid
    login("admin")
    call("PATCH", f"reports/{rid}", dict(status="Resolved"))
    login(code + "h")
    assert call("GET", "reports")[0]["status"] == "Resolved"
    assert call("GET", "recycling/records")[0]["proof"] is None
    assert code in call("POST", "assistant", dict(question="When is pickup?"))
