"""Run against an isolated seeded demo after starting the two local services."""

from pathlib import Path
from dotenv import dotenv_values
from playwright.sync_api import sync_playwright
import uuid

cfg = dotenv_values("backend/.env")
assert cfg["MODE"] == "demo"
url = "http://127.0.0.1:5173/"
with sync_playwright() as p:
    browser = p.chromium.launch(channel="chrome", headless=True)
    page = browser.new_page()
    page.set_default_timeout(12000)
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))

    def go(path):
        page.goto(url + "#/" + path)

    def click(name):
        page.get_by_role("button", name=name, exact=True).first.click()

    def fill(name, val):
        page.locator(f'[name="{name}"]').first.fill(val)

    def check(txt):
        page.get_by_text(txt, exact=False).first.wait_for()

    def login(email, password):
        go("login")
        fill("email", email)
        fill("password", password)
        click("Sign in")

    try:
        page.goto(url)
        check("See the impact")
        page.screenshot(path="../../work/landing.png")
        login("home@sortsmart.test", "incorrect")
        check("Invalid credentials")
        fill("password", cfg["DEMO_PASSWORD"])
        click("Sign in")
        check("Weekly waste")
        page.screenshot(path="../../work/dashboard.png")
        go("Scanner")
        check("Identify an item")
        page.set_viewport_size({"width": 390, "height": 844})
        assert page.evaluate("document.documentElement.scrollWidth<=window.innerWidth")
        go("Impact")
        check("Equal periods")
        go("Coach")
        check("lessons complete")
        click("Sign out")
        go("register")
        email = uuid.uuid4().hex + "@sortsmart.test"
        fill("email", email)
        fill("password", cfg["DEMO_PASSWORD"])
        fill("name", "Demo Test")
        fill("location", "Synthetic address")
        fill("size", "2")
        page.select_option("select[name=ward]", index=1)
        click("Register")
        check("Weekly waste")
        go("Ledger")
        page.select_option("select[name=category]", index=2)
        fill("weight", "1.56")
        click("Save entry")
        check("1.56 kg")
        page.reload()
        check("1.56 kg")
        page.once("dialog", lambda d: d.accept())
        click("Delete")
        check("No records here")
        click("Sign out")
        for role in ["worker", "admin"]:
            login(role + "@sortsmart.test", cfg["DEMO_PASSWORD"])
            check("open pickups" if role == "worker" else "Weekly waste")
            assert not page.get_by_role("link", name="Scanner").count()
            if role == "admin":
                for path, title in [
                    ("Wards", "Ward priorities"),
                    ("Imports", "Evidence register"),
                    ("Verification", "Batch history"),
                    ("Rules", "Local guidance"),
                    ("People", "Add worker"),
                ]:
                    go(path)
                    check(title)
            click("Sign out")
        assert not errors, errors
        print("Browser workflows passed")
    finally:
        print(errors)
        print(page.locator("body").inner_text()[:320])
        browser.close()
