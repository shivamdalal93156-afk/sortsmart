"""Exercise only the public sample accounts, including edits isolated to a single tab."""

import os, sys, threading, time
from playwright.sync_api import sync_playwright

url = os.getenv("PREVIEW_SITE")
if not url:
    from dotenv import dotenv_values
    from fastapi.staticfiles import StaticFiles
    import uvicorn

    os.environ.update(dotenv_values("../../work/isolated-demo.env"))
    os.environ["PYTHON_DOTENV_DISABLED"] = "1"
    sys.path.insert(0, "backend")
    from app.main import app
    from app.db import MODE

    assert MODE == "demo"
    app.mount(
        "/",
        StaticFiles(directory=os.getenv("PREVIEW_DIST", "frontend/dist"), html=True),
    )
    server = uvicorn.Server(
        uvicorn.Config(app, host="127.0.0.1", port=8031, log_level="error")
    )
    t = threading.Thread(target=server.run, daemon=True)
    t.start()
    while not server.started and t.is_alive():
        time.sleep(0.1)
    assert server.started
    url = "http://127.0.0.1:8031"
with sync_playwright() as pw:
    browser = pw.chromium.launch(channel="chrome", headless=True)
    p = browser.new_page(viewport={"width": 390, "height": 844})
    p.set_default_timeout(35000)
    errors = []
    p.on("pageerror", lambda e: errors.append(str(e)))
    p.on(
        "response",
        lambda r: (
            errors.append((r.status, r.url))
            if "/api/" in r.url and r.status >= 400
            else None
        ),
    )
    p.goto(url + "/#/login")
    for role in ["Admin", "Collector", "Household"]:
        p.locator(".role-picker").wait_for()
        assert p.locator(".role-picker button").count() == 3
        p.locator(".role-picker button").filter(has_text=role).click()
        p.get_by_text(role + " sign in", exact=True).wait_for()
        assert p.locator(".demo-role").count() == 1
        assert p.evaluate("document.documentElement.scrollWidth<=innerWidth")
        p.get_by_role("button", name="Open " + role + " demo").click()
        p.locator(".preview-notice").get_by_text(
            "Demo · " + role, exact=True
        ).wait_for()

        def see(text):
            p.get_by_text(text, exact=False).first.wait_for()

        see("open pickups" if role == "Collector" else "Weekly waste")
        checks = {
            "Admin": {
                "People": "Add worker",
                "Verification": "Batch history",
                "Imports": "Evidence register",
                "Rules": "Local guidance",
                "Alerts": "Test alert settings",
                "Assistant": "Ask about local guidance",
                "Reports": "Missed collection",
            },
            "Collector": {
                "Alerts": "Test alert settings",
                "Reports": "Missed collection",
            },
            "Household": {
                "Scanner": "Identify waste",
                "Profile": "home@demo.invalid",
                "Assistant": "Ask about local guidance",
                "Reports": "Report an issue",
            },
        }
        for name, heading in checks[role].items():
            p.goto(url + "/#/" + name)
            see(heading)
        if role == "Admin":
            p.goto(url + "/#/Wards")
            see("Ward priorities")
            p.locator("td").get_by_text("Sample ward 1").or_(
                p.locator("td").filter(has_text="Sample ward 1")
            ).first.wait_for()
        if role in ("Admin", "Collector"):
            p.goto(url + "/#/Pickup%20map")
            p.locator(".pickup-marker").first.wait_for()
            expected = 4 if role == "Admin" else 3
            assert p.locator(".pickup-marker").count() == expected
            assert p.locator(".risk-halo").count() == expected
            p.get_by_label("Map layer").select_option("quality")
            p.get_by_label("Risk level").select_option("High")
            p.wait_for_function(
                "document.querySelectorAll('.pickup-marker').length=="
                + str(2 if role == "Admin" else 1)
            )
            p.get_by_label("Map layer").select_option("staffing")
            p.get_by_label("Map layer").select_option("delay")
            p.get_by_label("Audit window").select_option("7")
            p.locator(".dispatch-board .zone-card").first.wait_for()
            p.get_by_role("button", name="Reset filters").click()
            p.locator(".risk-halo").first.wait_for()
            p.locator(".leaflet-tile-loaded").first.wait_for(timeout=12000)
            p.wait_for_timeout(600)
            if os.getenv("MAP_SHOT"):
                p.locator(".leaflet-container").screenshot(
                    path=os.environ["MAP_SHOT"] + role + ".png"
                )
            assert not p.get_by_text("Street map unavailable", exact=False).count()
            assert p.evaluate("document.documentElement.scrollWidth<=innerWidth")
        if role == "Household":
            p.goto(url + "/#/Ledger")
            see("Sample batch")
            p.locator("select[name=category]").first.select_option(index=1)
            p.locator("input[name=weight]").first.fill("1")
            p.locator("input[name=notes]").first.fill("Tab test entry")
            p.get_by_role("button", name="Save entry").click()
            p.wait_for_function("!!sessionStorage.workspace")
            p.reload()
            see("Tab test entry")
            p.get_by_role("button", name="Request pickup").first.click()
            p.locator(".row").filter(has_text="Tab test entry").get_by_text(
                "Tracked batch"
            ).wait_for()
            p.goto(url + "/#/Collections")
            see("Pending · Batch #241")
            p.goto(url + "/#/Coach")
            see("Latest")
        print(role, "passed", flush=True)
        p.get_by_role("button", name="Switch role").click()

    def enter(role):
        p.locator(".role-picker button").filter(has_text=role).click()
        p.get_by_role("button", name="Open " + role + " demo").click()
        see("Demo · " + role)
        p.goto(url + "/#/Collections")

    enter("Admin")
    row = p.locator(".row").filter(has_text="Batch #241")
    row.locator("select[name=worker]").select_option("2")
    row.get_by_role("button", name="Assign").click()
    see("Assigned · Batch #241")
    p.get_by_role("button", name="Switch role").click()
    enter("Collector")
    row.get_by_role("button", name="Mark arrival").click()
    see("In Progress · Batch #241")
    for field, value in {
        "accepted": 1,
        "rejected": 0,
        "correct": 1,
        "stream": 0,
        "contaminant": 0,
    }.items():
        row.locator("input[name=" + field + "]").fill(str(value))
    row.get_by_role("button", name="Complete pickup").click()
    p.get_by_text("3 open pickups", exact=True).first.wait_for()
    p.get_by_role("button", name="Switch role").click()
    enter("Household")
    p.locator("select").first.select_option(label="History")
    see("Completed · Batch #241")
    p.get_by_role("button", name="Switch role").click()
    print("Cross-role pickup passed")
    p.set_viewport_size({"width": 1366, "height": 850})
    p.locator(".role-picker button").filter(has_text="Admin").click()
    creds = p.locator(".demo-role").first.locator("dd").all_text_contents()
    p.locator("input[name=email]").fill(creds[0])
    p.locator("input[name=password]").fill(creds[1])
    p.get_by_role("button", name="Sign in as Admin", exact=True).click()
    see("Weekly waste")
    p.reload()
    see("Weekly waste")
    p.get_by_role("button", name="Exit demo").click()
    see("Choose your role")
    assert not p.evaluate("!!sessionStorage.workspace")
    assert not errors, errors
    print("Manual credentials, refresh and sign-out passed")
    browser.close()
