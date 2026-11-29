"""Chromium smoke test for synthetic one-click access and guided workflow. No external network."""
import os,tempfile
from pathlib import Path
from fastapi.testclient import TestClient
from playwright.sync_api import sync_playwright
with tempfile.TemporaryDirectory() as td:
    os.environ.update(AUDITFORGE_STATE=td,AUDITFORGE_DATA='/not-a-real-company.zip',AUDITFORGE_JUDGE_MODE='1',AUDITFORGE_JUDGE_WRITE='0',AUDITFORGE_PRODUCTION='0',AUDITFORGE_ALLOW_AI='0')
    from app import app
    tc=TestClient(app,base_url='http://auditforge.test')
    def fetch_api(path,method,body):
        r=tc.request(method,path,content=body,headers={'Content-Type':'application/json'} if body is not None else {})
        return {'status':r.status_code,'body':r.text,'type':r.headers.get('content-type','application/json')}
    with sync_playwright() as p:
        b=p.chromium.launch(executable_path=os.getenv('CHROMIUM_BIN') or None,headless=True,args=['--no-sandbox']);page=b.new_page(viewport={'width':1440,'height':1000});errors=[];page.on('pageerror',lambda e:errors.append(str(e)));page.set_default_timeout(10000)
        page.expose_function('afFetch',fetch_api);bridge="<script>window.fetch=async(path,opt={})=>{const r=await window.afFetch(path,opt.method||'GET',opt.body||null);return new Response(r.body,{status:r.status,headers:{'Content-Type':r.type}})}</script>"
        page.set_content(Path('static/index.html').read_text().replace("<script>\n'use strict';",bridge+"<script>\n'use strict';"))
        page.locator('#judgeAdmin').wait_for();assert not page.locator('#passwordDetails').is_visible()
        if os.getenv('AF_JUDGE_LOGIN_SCREENSHOT'):page.screenshot(path=os.environ['AF_JUDGE_LOGIN_SCREENSHOT'])
        page.locator('#judgeAdmin').click();page.get_by_role('heading',name='Quality command center').wait_for();assert not page.locator('#advancedNav').evaluate('(el)=>el.open');assert page.locator('#roleTag').inner_text()=='Reviewer / admin'
        if os.getenv('AF_JUDGE_HOME_SCREENSHOT'):page.screenshot(path=os.environ['AF_JUDGE_HOME_SCREENSHOT'])
        page.locator('#startTour').click();page.locator('#caseOutput').get_by_text('Evidence timeline',exact=True).wait_for();page.locator('#tourPanel').get_by_text('Guided tour · 1 of 4').wait_for();page.locator('#caseOutput [data-doc]').first.click();page.locator('#dlg').wait_for();page.get_by_role('button',name='Close',exact=True).click()
        if os.getenv('AF_JUDGE_TOUR_SCREENSHOT'):page.screenshot(path=os.environ['AF_JUDGE_TOUR_SCREENSHOT'])
        page.locator('#tourNext').click();page.locator('#findList [data-finding]').first.click();assert page.locator('#reviewSave').is_disabled();page.get_by_role('button',name='Close',exact=True).click();page.locator('#tourNext').click();page.locator('#pSave').wait_for();assert page.locator('#pSave').is_disabled();page.locator('#tourNext').click();page.locator('#monitorOutput').get_by_text('Changes since checkpoint').wait_for();page.locator('#tourAdvance').click();page.locator('#monitorOutput').get_by_text('METER-Z9 / Calibration due / plant-east',exact=True).first.wait_for();assert page.locator('#asof').input_value()=='2026-12-02';assert page.locator('#monitorSave').is_disabled();page.locator('#tourResetDate').click();page.locator('#monitorOutput').get_by_text('No changes against baseline, or no baseline saved.').wait_for();page.locator('#tourNext').click();page.get_by_role('heading',name='Quality command center').wait_for()
        page.locator('#navSearch').fill('budget');page.locator('#navMatches').get_by_role('button',name='Roadmap',exact=True).click();page.get_by_role('heading',name='Remediation optimizer').wait_for()
        page.locator('#quickSwitch').click();page.get_by_role('heading',name='Quality command center').wait_for();assert page.locator('#roleTag').inner_text()=='Operator / client';assert page.locator('#nav').get_by_text('Review history').count()==0
        page.set_viewport_size({'width':390,'height':844});page.locator('#startTour').wait_for();assert page.evaluate('document.documentElement.scrollWidth <= window.innerWidth + 2');
        if os.getenv('AF_JUDGE_MOBILE_SCREENSHOT'):page.screenshot(path=os.environ['AF_JUDGE_MOBILE_SCREENSHOT'],full_page=True)
        page.locator('#logout').click();page.locator('#judgeClient').wait_for();assert not errors,errors;print('PASS one-click roles, hidden advanced navigation, tour, source links, read-only controls, date transition, tool search, mobile width, sign-out; no uncaught JS errors');b.close()
