"""Optional browser lifecycle smoke test with isolated synthetic workspace (no live services)."""
import os,tempfile
from pathlib import Path
from playwright.sync_api import sync_playwright
from fastapi.testclient import TestClient
from synthetic_demo import create
with tempfile.TemporaryDirectory() as td:
    p=Path(td);create(p/'synthetic.zip');os.environ.update(AUDITFORGE_DATA=str(p/'synthetic.zip'),AUDITFORGE_STATE=str(p/'state'),AUDITFORGE_COMPANY='Synthetic Works (demo only)',AUDITFORGE_ALLOW_AI='0',AUDITFORGE_PRODUCTION='0',AUDITFORGE_ADMIN_PASSWORD='local-admin',AUDITFORGE_CLIENT_PASSWORD='local-client')
    from app import app
    tc=TestClient(app,base_url='http://auditforge.test')
    def fetch_api(path,method,body):
        r=tc.request(method,path,content=body,headers={'Content-Type':'application/json'} if body is not None else {})
        return {'status':r.status_code,'body':r.text,'type':r.headers.get('content-type','application/json')}
    with sync_playwright() as p:
        browser=p.chromium.launch(executable_path=os.getenv('CHROMIUM_BIN') or None,headless=True,args=['--no-sandbox']);page=browser.new_page(viewport={'width':1440,'height':1000});page.set_default_timeout(10000);errors=[];page.on('pageerror',lambda e:errors.append(str(e)));page.on('dialog',lambda dialog:dialog.accept())
        page.expose_function('afFetch',fetch_api);bridge="<script>window.fetch=async(path,opt={})=>{const r=await window.afFetch(path,opt.method||'GET',opt.body||null);return new Response(r.body,{status:r.status,headers:{'Content-Type':r.type}})}</script>"
        page.set_content(Path('static/index.html').read_text().replace("<script>\n'use strict';",bridge+"<script>\n'use strict';"))
        page.locator('#password').fill('local-admin');page.get_by_role('button',name='Enter workspace').click();page.locator('#workspaceBanner.demo').wait_for();page.locator('#nav').get_by_role('button',name='Evidence vault').click();page.locator('#vaultTools').evaluate('(el) => el.open = true');page.locator('#upName').fill('synthetic-browser.txt');page.locator('#upText').fill('Synthetic browser record for lifecycle testing.');page.locator('#upload').click();page.get_by_role('button',name='synthetic-browser.txt',exact=True).wait_for();page.locator('#lifecycleOpen').click();page.locator('#lifeRecord').wait_for();page.locator('#lifeReason').fill('Synthetic browser archive test.');page.locator('#lifeSave').click();page.locator('#dlgBody').get_by_text('active → archived',exact=False).wait_for();assert page.locator('#docList').get_by_text('synthetic-browser.txt',exact=True).count()==0
        if os.getenv('AF_LIFECYCLE_SCREENSHOT'):page.screenshot(path=os.environ['AF_LIFECYCLE_SCREENSHOT'])
        page.locator('#lifeReason').fill('Synthetic browser restore test.');page.locator('#lifeSave').click();page.locator('#dlgBody').get_by_text('archived → active',exact=False).wait_for();page.get_by_role('button',name='Close',exact=True).click();page.get_by_role('button',name='synthetic-browser.txt',exact=True).wait_for();page.locator('#advancedNav').evaluate('(el) => el.open = true');page.locator('#nav').get_by_role('button',name='Review history').click();page.locator('#eventList').get_by_text('evidence_restore',exact=True).wait_for();assert page.locator('#eventList').get_by_text('synthetic-browser.txt',exact=False).count()>=1
        assert not errors,errors;print('PASS synthetic banner, confirmed import, archive, restore, human-readable history, no uncaught JS errors');browser.close()
