"""Public browser regression check using real photos, no account writes."""
from pathlib import Path
import os,zipfile
from playwright.sync_api import sync_playwright
from skimage import data
from PIL import Image
import io

root=Path("../../work/data")
def photo(name,raw):
    return dict(name=name+".jpg",mimeType="image/jpeg",buffer=raw)

images=[]
for k in ["astronaut","cat"]:
    buf=io.BytesIO()
    Image.fromarray(getattr(data,k)()).save(buf,"JPEG")
    images.append(photo(k,buf.getvalue()))

with zipfile.ZipFile(root/"india.archive") as z:
    choices=[n for n in z.namelist() if n.startswith("test/") and n.endswith(".jpg") and 2<=len(z.read(n[:-4]+".txt").decode().strip().splitlines())<=5]
    for i in [4,19]:
        images.append(photo(str(i),z.read(choices[i])))
with sync_playwright() as pw:
    b=pw.chromium.launch(channel="chrome",headless=True)
    p=b.new_page(viewport={"width":375,"height":830})
    p.set_default_timeout(60000)
    errors=[]
    p.on("pageerror",lambda e: errors.append(str(e)))
    p.goto(os.getenv("CHECK_SITE","http://127.0.0.1:5173")+"/#/Check")
    p.get_by_label("Check items").set_input_files(images)
    p.get_by_role("button",name="Check 4 photos").click()
    p.get_by_text("Review queue").wait_for()
    print(p.locator(".check-row h3").all_text_contents(),p.locator(".scene-result b").all_text_contents())
    assert p.get_by_text("No waste detected",exact=True).count()==2
    assert p.locator(".scene-map").count()==2
    assert p.locator(".scene-map span").count()>=4
    assert p.evaluate("document.documentElement.scrollWidth<=window.innerWidth")
    p.get_by_text("Missed an item? Crop it").last.click()
    m=p.locator(".scene-map").last
    m.scroll_into_view_if_needed()
    rect=m.bounding_box()
    p.mouse.move(rect['x']+10,rect['y']+12)
    p.mouse.down()
    p.mouse.move(rect['x']+120,rect['y']+140,steps=8)
    p.mouse.up()
    p.get_by_text("Add close-up",exact=True).click()
    p.get_by_text("5 of 10 photos").wait_for()
    assert not errors,errors
    print("Mobile rejection, annotations and crop passed")
    b.close()
