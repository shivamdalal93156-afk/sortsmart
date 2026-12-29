"""Interactive smoke test for the seeded demo using a held-out image."""
import json,zipfile
from pathlib import Path
from dotenv import dotenv_values
from playwright.sync_api import sync_playwright
cfg=dotenv_values('backend/.env')
assert cfg['MODE']=='demo'
data=Path('../../work/data')
example=next(x for x in json.loads((data/'split.json').read_text())['test'] if x[0]=='trashnet')
photo=zipfile.ZipFile(data/'trashnet.zip').read(example[3])
url='http://127.0.0.1:5173/#/'
with sync_playwright() as p:
    browser=p.chromium.launch(channel='chrome',headless=True)
    page=browser.new_page(viewport=dict(width=1280,height=900))
    errors=[]
    page.on('pageerror',lambda e:errors.append(str(e)))
    def see(t): page.get_by_text(t,exact=False).first.wait_for(timeout=30000)
    try:
        page.goto(url+'Evidence')
        see('incorrect suggestions flagged')
        page.screenshot(path='../../work/local-evidence.png')
        page.locator('select').filter(has_text='2023').first.select_option('1')
        see('No change between')
        page.goto(url+'login')
        page.fill('[name=email]','home@sortsmart.test')
        page.fill('[name=password]',cfg['DEMO_PASSWORD'])
        page.get_by_role('button',name='Sign in').click()
        see('Weekly waste')
        page.goto(url+'Assistant')
        page.fill('[name=question]','What are my collection hours?')
        page.get_by_role('button',name='Ask').click()
        see('Wednesday')
        page.goto(url+'Scanner')
        page.set_input_files('input[type=file]',{'name':'example.jpg','mimeType':'image/jpeg','buffer':photo})
        page.get_by_role('button',name='Review photo').click()
        see('Local MobileNetV3')
        z=zipfile.ZipFile(data/'india.archive')
        names=[n for n in z.namelist() if n.startswith('test/') and n.endswith('.jpg') and 2<=len(z.read(n[:-4]+'.txt').decode().strip().splitlines())<=5]
        page.set_input_files('input[type=file]',{'name':'pair.jpg','mimeType':'image/jpeg','buffer':z.read(names[4])})
        page.get_by_role('button',name='Review photo').click()
        see('Item 2')
        assert page.get_by_role('button',name='View photo',exact=True).count()>=2
        page.get_by_role('button',name='View photo',exact=True).first.click()
        page.locator('section img').first.wait_for()
        print('Private multi-item scan and crop access passed')
        assert not errors,errors
        print('Model, guide, and municipal evidence passed')
    finally:
        print(errors)
        print(page.locator('body').inner_text()[-260:])
        browser.close()
