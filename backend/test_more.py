from test_flow import c
import os


def test_csv_and_access(c):
    def login(who):
        token = c.post(
            "/api/auth/login",
            json=dict(
                email=who + "@sortsmart.test", password=os.environ["DEMO_PASSWORD"]
            ),
        ).json()["token"]
        c.headers["Authorization"] = "Bearer " + token

    login("admin")
    body = b"source,day,scope,unit,verified,kind,value\nSynthetic,2025-01-03,W0,kg,yes,audit,10"

    def post(b):
        return c.post("/api/imports", files={"file": ("demo.csv", b)})

    assert post(body.replace(b",10", b",-1")).status_code == 422
    assert post(body).json() == 1
    assert c.get("/api/imports").json()[0]["scope"] == "W0"
    login("home")
    assert post(body).status_code == 403
    if not os.getenv("LLM_KEY"):
        for question, expected in [
            ("my schedule", "Wednesday"),
            ("what do I do with a battery?", "Hazardous Waste"),
            ("my diversion", "Verified diversion"),
            ("what are my collection hours?", "Wednesday"),
        ]:
            response = c.post("/api/assistant", json={"question": question})
            assert expected in response.json(), response.text
    assert c.get("/api/config").json()["mode"] == "demo"
    login("worker")
    assert c.get("/api/waste/records").status_code == 403
    assert (
        c.get("/api/analytics/overview?start=2025-01-01&end=2025-01-02").status_code
        == 403
    )
    assert all(x["worker"] == 2 for x in c.get("/api/collection/requests").json())
