"""Optional Chromium end-to-end smoke test. Uses temporary state; never publishes dataset."""
import os,sys,tempfile,subprocess,time, socket
from pathlib import Path
import httpx
from playwright.sync_api import sync_playwright
with tempfile.TemporaryDirectory() as td:
    with socket.socket() as s:s.bind(('127.0.0.1',0));port=s.getsockname()[1]
    url=f'http://127.0.0.1:{port}';env={**os.environ,'AUDITFORGE_STATE':td,'AUDITFORGE_PRODUCTION':'0','AUDITFORGE_ADMIN_PASSWORD':'local-admin','AUDITFORGE_CLIENT_PASSWORD':'local-client'}
    server=None if os.getenv('AF_ASGI_BROWSER')=='1' else subprocess.Popen([sys.executable,'-m','uvicorn','app:app','--host','127.0.0.1','--port',str(port)],env=env,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
    try:
        for _ in range(0 if server is None else 80):
            try:
                if httpx.get(url+'/api/session',timeout=.5).status_code==200:break
            except Exception:time.sleep(.15)
        with sync_playwright() as p:
            browser=p.chromium.launch(executable_path=os.getenv('CHROMIUM_BIN') or None,headless=True,args=['--no-sandbox']);page=browser.new_page(viewport={'width':1440,'height':1000});page.set_default_timeout(7000);errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
            if os.getenv('AF_ASGI_BROWSER')=='1':
                os.environ.update({k:v for k,v in env.items() if k.startswith('AUDITFORGE_')})
                from fastapi.testclient import TestClient
                from app import app
                tc=TestClient(app,base_url='http://auditforge.test')
                def fetch_api(path,method,body):
                    r=tc.request(method,path,content=body,headers={'Content-Type':'application/json'} if body is not None else {})
                    return {'status':r.status_code,'body':r.text,'type':r.headers.get('content-type','application/json')}
                page.expose_function('afFetch',fetch_api)
                bridge="<script>window.fetch=async(path,opt={})=>{const r=await window.afFetch(path,opt.method||'GET',opt.body||null);return new Response(r.body,{status:r.status,headers:{'Content-Type':r.type}})}</script>"
                page.set_content(Path('static/index.html').read_text().replace('<script>\n\'use strict\';',bridge+"<script>\n'use strict';"))
            else:page.goto(url)
            page.locator('#password').fill('local-admin');page.get_by_role('button',name='Enter workspace').click();page.get_by_role('heading',name='Quality command center').wait_for(timeout=30000);print('PASS reviewer login and overview')
            if os.getenv('AF_SCREENSHOT'):page.screenshot(path=os.getenv('AF_SCREENSHOT'),full_page=True)
            for name,heading in [('ISO readiness','ISO 9001 readiness'),('Findings','Risk radar & findings'),('Company graph','Company quality twin'),('Investigations','Investigation intelligence'),('Scenarios','Remediation scenario lab'),('Audit rehearsal','Guided audit rehearsal'),('Roadmap','Remediation optimizer'),('Evidence vault','Evidence vault'),('AI workspace','AI quality workspace'),('Crosswalks','Reusable evidence crosswalks'),('Demo & validation','Demo & validation'),('Change monitor','Change monitor'),('Guided preparation','Guided preparation'),('Comparative validation','Comparative validation'),('Review history','Review history')]:
                page.locator('#advancedNav').evaluate('(el) => el.open = true');page.locator('#nav').get_by_role('button',name=name,exact=True).click();page.get_by_role('heading',name=heading,exact=True).wait_for();
                if name=='Findings':
                    page.locator('#filter').fill('AV-CAL-008');page.locator('[data-finding]').first.click();page.locator('#dlg').wait_for();page.locator('#dlg [data-doc]').first.click();page.get_by_role('heading',name='Calibration_Register_2026.xlsx',exact=True).wait_for();page.get_by_role('button',name='Close',exact=True).click()
                if name=='Company graph':page.locator('#graphOutput svg').wait_for(timeout=30000);page.locator('#graphOutput').get_by_text('CC-26-007',exact=True).first.wait_for()
                if name=='Investigations':
                    page.locator('#caseOutput').get_by_text('Evidence timeline',exact=True).wait_for(timeout=30000);page.locator('#caseOutput').get_by_text('Production date not resolved',exact=True).wait_for();page.locator('#casePaths').click();page.get_by_role('heading',name='Evidence relationship explorer').wait_for();page.locator('#focusMode').select_option('network');page.locator('.focused-branches .branch').first.wait_for();page.get_by_role('button',name='Close',exact=True).click();page.locator('#caseSelect').select_option('supplier:ALU');page.locator('#openCase').click();page.locator('#caseOutput').get_by_text('Certification status mismatch',exact=True).wait_for()
                if name=='Scenarios':
                    page.locator('#scenarioOutput').get_by_text('Target scenario',exact=True).wait_for(timeout=30000);page.locator('#sb0').fill('0');page.locator('#sh0').fill('0');page.locator('#compareBtn').click();page.locator('#scenarioOutput').get_by_text('0/55',exact=True).wait_for(timeout=30000)
                if name=='Audit rehearsal':
                    page.locator('#startAudit').click();page.locator('#auditAnswer').fill('We always calibrate everything.');page.locator('#auditSubmit').click();page.get_by_text('No eligible source selected.',exact=False).wait_for()
                if name=='Roadmap':page.locator('#planOutput').get_by_text('Recommended sequence').wait_for(timeout=30000);page.locator('#budget').fill('0');page.locator('#optimize').click();page.get_by_text('No feasible actions under these constraints.').wait_for()
                if name=='Evidence vault':page.locator('#docSearch').fill('Calibration_Register');page.get_by_role('button',name='Calibration_Register_2026.xlsx').click();page.locator('#dlg').wait_for();page.get_by_role('button',name='Close',exact=True).click()
                if name=='AI workspace':page.locator('#question').fill('How should calibration be reviewed?');page.locator('#ask').click();page.get_by_text('local rule/template mode').wait_for()
                if name=='Demo & validation':
                    page.locator('#benchRun').click();page.get_by_text('Server runtime',exact=True).wait_for();page.locator('#bmManual').fill('600');page.locator('#bmAssist').fill('120');page.locator('#bmRate').fill('60');page.locator('#bmNotes').fill('Synthetic browser test, not a measured result.');page.locator('#bmSave').click();page.get_by_text('Synthetic browser test, not a measured result.',exact=True).wait_for()
                if name=='Change monitor':
                    page.get_by_text('Deadline alerts',exact=True).wait_for();page.locator('#monitorSave').click();page.get_by_text('Initial baseline',exact=False).wait_for();
                    if os.getenv('AF_V4_SCREENSHOT'):page.screenshot(path=os.getenv('AF_V4_SCREENSHOT'),full_page=False)
                if name=='Guided preparation':
                    page.locator('#pOwner').fill('Synthetic test operator');page.locator('#pSave').click();page.get_by_text('Saved revision 1',exact=True).wait_for();assert page.locator('#pOwner').input_value()=='Synthetic test operator'
                if name=='Comparative validation':
                    page.locator('#fairProtocol').fill('Synthetic browser validation only; not measured human savings.');page.locator('#fairRate').fill('60')
                    for i in range(3):
                        page.locator('#fp'+str(i)).fill('fixture '+str(i));page.locator('#ft'+str(i)).fill('120');page.locator('#fn'+str(i)).fill('Synthetic only');page.locator('#fr'+str(i)+'_0').check()
                    page.locator('#fairSave').click();page.get_by_text('Synthetic browser validation only; not measured human savings.',exact=True).wait_for()
                print('PASS',name)
            page.locator('#logout').click();page.locator('#role').select_option('client');page.locator('#password').fill('local-client');page.get_by_role('button',name='Enter workspace').click();page.get_by_role('heading',name='Quality command center').wait_for(timeout=30000);assert page.locator('#nav').get_by_text('Review history').count()==0;print('PASS client navigation permissions')
            assert not errors,errors;print('PASS no uncaught JavaScript errors');browser.close()
    finally:
        if server is not None:server.terminate();server.wait(timeout=10)
