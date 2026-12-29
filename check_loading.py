"""Verify public pages remain usable while the configuration API is stalled."""
from playwright.sync_api import sync_playwright
import os

base = os.getenv("CHECK_SITE", "http://127.0.0.1:5173")
with sync_playwright() as pw:
    browser = pw.chromium.launch(channel="chrome", headless=True)
    page = browser.new_page(viewport={"width": 390, "height": 844})
    page.set_default_timeout(15000)
    pending = []
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.route("**/api/config", lambda route: pending.append(route))
    page.goto(base + "/")
    page.locator(".hero h1").wait_for()
    page.locator("#preview").wait_for(state="detached")
    assert not pending
    page.get_by_text("Local evidence", exact=True).first.click()
    page.get_by_text("incorrect suggestions flagged", exact=False).first.wait_for()
    assert not pending
    page.goto(base + "/#/Check")
    page.get_by_label("Check items").wait_for(state="attached")
    page.wait_for_function("document.title.startsWith('Check')")
    assert pending
    pending.pop().abort()
    page.get_by_text("Disposal guidance unavailable", exact=False).wait_for()
    page.get_by_label("Check items").wait_for(state="attached")
    page.unroute("**/api/config")
    with page.expect_response("**/api/config") as response:
        page.get_by_role("button", name="Retry", exact=True).click()
    assert response.value.ok
    page.get_by_text("Disposal guidance unavailable", exact=False).wait_for(state="hidden")
    page.goto(base + "/#/guide")
    page.get_by_role("heading", name="Hazardous Waste").wait_for()
    assert not errors, errors
    print("Home and evidence independent of API. Scanner, failure, retry and guide passed.")
    browser.close()
