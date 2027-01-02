"""Isolated browser test. Never target production."""

import os, sys, threading, time
from pathlib import Path
from dotenv import dotenv_values
from fastapi.staticfiles import StaticFiles
from playwright.sync_api import sync_playwright
import uvicorn

os.environ.update(dotenv_values("../../work/isolated-demo.env"))
os.environ["PYTHON_DOTENV_DISABLED"] = "1"
sys.path.insert(0, "backend")
from app.main import app
from app.db import MODE, engine

assert MODE == "demo" and engine.url.host in ("localhost", "127.0.0.1")
app.mount("/", StaticFiles(directory="frontend/dist", html=True))
server = uvicorn.Server(
    uvicorn.Config(app, host="127.0.0.1", port=8028, log_level="error")
)
t = threading.Thread(target=server.run, daemon=True)
t.start()
while not server.started and t.is_alive():
    time.sleep(0.1)
assert server.started
url = "http://127.0.0.1:8028/#/"
with sync_playwright() as pw:
    b = pw.chromium.launch(channel="chrome", headless=True)
    errors = []

    def login(name):
        p = b.new_page(viewport={"width": 390, "height": 844})
        p.on("pageerror", lambda e: errors.append(e.stack))
        p.set_default_timeout(12000)
        p.goto(url + "login")
        p.locator(".role-picker button").filter(
            has_text={"worker": "Collector", "admin": "Admin", "home": "Household"}[
                name
            ]
        ).click()
        p.fill("[name=email]", name + "@sortsmart.test")
        p.fill("[name=password]", os.environ["DEMO_PASSWORD"])
        p.get_by_role("button", name="Sign in as", exact=False).click()
        p.get_by_role("button", name="Sign out").wait_for()
        return p

    h = login("home")
    h.goto(url + "Collections")
    h.get_by_text("Share pickup location", exact=True).first.click()
    h.locator(".leaflet-container").click(position={"x": 110, "y": 145})
    h.get_by_text("Save pin", exact=True).click()
    h.get_by_text("Edit pickup pin", exact=True).first.wait_for()
    try:
        for role in ("admin", "worker"):
            p = login(role)
            p.get_by_role("link", name="Pickup map", exact=True).first.click()
            p.locator(".pickup-marker").first.wait_for()
            p.get_by_text("Locate #", exact=False).first.click()
            p.locator(".leaflet-tile-loaded").first.wait_for()
            assert p.locator('a[href*="google.com/maps"]').count()
            print(
                role,
                "tiles loaded",
                p.locator(".leaflet-tile-loaded").count(),
                flush=True,
            )
            assert p.evaluate("document.documentElement.scrollWidth<=window.innerWidth")
            p.get_by_role("link", name="Alerts", exact=True).first.click()
            p.get_by_text("Optional n8n delivery").wait_for()
            assert p.locator("a[download]").count() == 3
            assert p.evaluate("document.documentElement.scrollWidth<=window.innerWidth")
    finally:
        h.get_by_text("Edit pickup pin", exact=True).first.click()
        h.get_by_text("Remove pin", exact=True).first.click()
        h.get_by_text("Edit pickup pin", exact=True).first.wait_for(state="hidden")
    assert not errors, errors
    print("Map, opt-in pin, directions and both staff alert panels passed.")
    b.close()
server.should_exit = True
t.join(5)
