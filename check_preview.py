"""Exercise only the public sample accounts, without writing records."""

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
        p.locator(".demo-role").last.wait_for()
        assert p.locator(".demo-role").count() == 3
        assert p.evaluate("document.documentElement.scrollWidth<=innerWidth")
        p.get_by_role("button", name="Open " + role + " demo").click()
        p.locator(".preview-notice").get_by_text(
            "Demo · " + role, exact=True
        ).wait_for()

        def see(text):
            p.get_by_text(text, exact=False).first.wait_for()

        see("open pickups" if role == "Collector" else "Weekly waste")
        if role == "Admin":
            p.goto(url + "/#/Wards")
            see("Ward priorities")
            p.locator("td").get_by_text("Sample ward 1").or_(
                p.locator("td").filter(has_text="Sample ward 1")
            ).first.wait_for()
        if role == "Collector":
            p.goto(url + "/#/Pickup%20map")
            p.locator(".pickup-marker").first.wait_for()
            assert p.locator(".pickup-marker").count() == 3
        if role == "Household":
            p.goto(url + "/#/Ledger")
            see("Sample batch")
            p.goto(url + "/#/Coach")
            see("Latest")
        print(role, "passed", flush=True)
        p.get_by_role("button", name="Switch role").click()
    p.set_viewport_size({"width": 1366, "height": 850})
    p.locator(".demo-role").first.wait_for()
    creds = p.locator(".demo-role").first.locator("dd").all_text_contents()
    p.locator("input[name=email]").fill(creds[0])
    p.locator("input[name=password]").fill(creds[1])
    p.get_by_role("button", name="Sign in", exact=True).click()
    see("Weekly waste")
    p.reload()
    see("Weekly waste")
    p.get_by_role("button", name="Exit demo").click()
    see("Try a demo account")
    assert not errors, errors
    print("Manual credentials, refresh and sign-out passed")
    browser.close()
