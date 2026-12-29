"""Run with a local server and the original held-out image directory."""

import zipfile, json
from pathlib import Path
from playwright.sync_api import sync_playwright

root = Path("../../work/data")
test = json.loads((root / "split.json").read_text())["test"]
z = zipfile.ZipFile(root / "trashnet.zip")
images = [
    dict(name=str(i) + ".jpg", mimeType="image/jpeg", buffer=z.read(r[3]))
    for i, r in enumerate([r for r in test if r[0] == "trashnet"][:2])
]
with sync_playwright() as pw:
    b = pw.chromium.launch(channel="chrome", headless=True)
    p = b.new_page(viewport={"width": 375, "height": 830})
    p.set_default_timeout(18000)
    errors = []
    p.on("pageerror", lambda e: errors.append(str(e)))

    def click(name):
        p.get_by_role("button", name=name, exact=True).click()

    def within():
        assert p.evaluate("document.documentElement.scrollWidth<=window.innerWidth")

    p.goto("http://127.0.0.1:5173/#/Check")
    click("Before & after")
    p.get_by_label("Check items").set_input_files(images)
    within()
    for i, r in enumerate(["Dry", "Organic"]):
        p.get_by_label("Your first choice").nth(i).select_option(r)
    click("Check 2 photos")
    # Both labels must be visible before the first answer can be changed.
    p.get_by_label("Your final choice").first.wait_for()
    assert p.get_by_label("Your final choice").count()==2
    for i, r in enumerate(["Dry", "Dry"]):
        p.get_by_label("Your final choice").nth(i).select_option(r)
    click("Hide answers for reviewer")
    assert not p.get_by_text("Your first choice").count()
    for i in range(2):
        p.get_by_label("Reviewer route").nth(i).select_option("Dry")
    click("Compare decisions")
    p.get_by_text("1 changed to match").wait_for()
    within()
    with p.expect_download() as d:
        p.get_by_text("Download reviewed CSV").click()
    assert len(d.value.path().read_text().splitlines()) == 3
    click("Clear batch")
    p.get_by_label("Check items").set_input_files(images)
    for i, r in enumerate(["Dry", "Dry"]):
        p.get_by_label("Your first choice").nth(i).select_option(r)
    click("Check 2 photos")
    for i in range(2):
        p.get_by_label("Your final choice").nth(i).select_option("Organic")
    click("Hide answers for reviewer")
    for i, r in enumerate(["Dry", "Unsure"]):
        p.get_by_label("Reviewer route").nth(i).select_option(r)
    click("Compare decisions")
    p.get_by_text("1 changed away").wait_for()
    p.get_by_text("1 excluded because").wait_for()
    click("Clear batch")
    click("Dry materials")
    p.get_by_label("Check items").set_input_files(images[:1])
    click("Check 1 photo")
    p.get_by_text("Five-material suggestion").wait_for()
    within()
    p.goto("http://127.0.0.1:5173/#/guide")
    p.get_by_role("searchbox").fill("batteries")
    p.get_by_role("heading", name="Hazardous Waste").wait_for()
    assert not errors, errors
    print("Mobile review, export, specialist and search passed")
    b.close()
