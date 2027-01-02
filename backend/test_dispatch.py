import os
from datetime import date
from test_flow import c


def test_alerts_and_location(c):
    def login(name):
        return {
            "Authorization": "Bearer "
            + c.post(
                "/api/auth/login",
                json={
                    "email": name + "@sortsmart.test",
                    "password": os.environ["DEMO_PASSWORD"],
                },
            ).json()["token"]
        }

    admin, worker, home = map(login, ["admin", "worker", "home"])
    assert c.get("/api/alerts", headers=home).status_code == 403

    def opt(user):
        return {
            "X-Alert-Key": c.put(
                "/api/alerts",
                headers=user,
                json={"email": "staff@example.invalid", "phone": "+12025550120"},
            ).json()["key"]
        }

    a, w = opt(admin), opt(worker)
    entry = c.post(
        "/api/waste/records",
        json=dict(category=2, weight=1, day=str(date.today()), method="Handover"),
        headers=home,
    ).json()
    rid = c.post(
        "/api/collection/requests", json={"waste": entry["id"]}, headers=home
    ).json()["id"]
    url = f"/api/collection/{rid}"
    pin = dict(lat=10.3, lng=76.33)
    assert c.put(url + "/pin", headers=worker, json=pin).status_code == 403
    assert (
        c.put(url + "/pin", headers=home, json=dict(lat=91, lng=0)).status_code == 422
    )
    assert c.put(url + "/pin", headers=home, json=pin).status_code == 200

    def get(user):
        return next(
            (
                x
                for x in c.get("/api/collection/requests", headers=user).json()
                if x["id"] == rid
            ),
            None,
        )

    assert get(admin)["pin"] == [10.3, 76.33] and get(worker) is None
    api = "/api/automation/email/"
    assert c.post(api + "claim", headers={"X-Alert-Key": "bad"}).status_code == 403
    event = c.post(api + "claim", headers=a).json()[0]
    assert (
        "New pickup" in event["message"]
        and "priority" in event["message"]
        and event["request"] == rid
        and event["to"] == "staff@example.invalid"
        and "10.3" not in event["message"]
        and c.post(api + "claim", headers=a).json() == []
    )
    ack = api + str(event["id"]) + "/ack"
    assert c.post(ack, headers=w).status_code == 404
    assert c.post(ack, headers=a).status_code == 200
    assert (
        c.post(url + "/assign", headers=admin, json=dict(worker=2)).status_code == 200
    )
    assert get(worker)["pin"] == [10.3, 76.33]
    sms = c.post("/api/automation/sms/claim", headers=w).json()
    assert len(sms) == 1 and "assigned to you" in sms[0]["message"]
    c.put("/api/alerts", headers=worker, json={})
    assert c.post(api + "claim", headers=w).status_code == 403
    assert c.patch(url, headers=worker).status_code == 200
    assert (
        c.post(
            url + "/finish",
            headers=worker,
            json=dict(
                category=2,
                accepted=1,
                rejected=0,
                audited=1,
                correct=1,
                stream=1,
                contaminant=0,
            ),
        ).status_code
        == 200
    )
    assert get(admin)["pin"] is None and get(worker)["location"] is None
    assert c.put(url + "/pin", headers=home, json=pin).status_code == 422
