"""Run the production-mode upload and AI authorization UI with mocked Spur."""
import os, secrets, tempfile, zipfile, json
from pathlib import Path
from unittest.mock import patch
from playwright.sync_api import sync_playwright
from fastapi.testclient import TestClient
os.environ.update(AUDITFORGE_VERCEL_MODE='1',AUDITFORGE_PUBLIC_URL='https://auditforge.test',AUDITFORGE_VERCEL_SECRET=secrets.token_hex(32),AUDITFORGE_DATASET_AI_CODE='sample-demo-code-42',AUDITFORGE_DATASET_SPUR_KEY='mock-server-key')
from app import app,STORE
c=TestClient(app,base_url='https://auditforge.test')
with tempfile.TemporaryDirectory() as td, patch('general_dataset.spur_call',return_value={'text':'The register records an overdue calibration [E1].','model':'mock','usage':{},'provider':'Spur'}) as mocked, sync_playwright() as p:
 z=Path(td)/'test.zip'
 with zipfile.ZipFile(z,'w',compression=zipfile.ZIP_DEFLATED) as f:f.writestr('cal.csv','Asset ID,Next Calibration\nCAL-123,2026-01-01\n')
 b=p.chromium.launch(executable_path='/usr/bin/chromium',headless=True,args=['--no-sandbox']);page=b.new_page(viewport={'width':1440,'height':1000});page.set_default_timeout(10000);errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
 def bridge(path,method,body):
  import base64
  r=c.request(method,path,content=body,headers={'Content-Type':'application/json','Origin':'https://auditforge.test'} if method=='POST' else {});return {'status':r.status_code,'body':base64.b64encode(r.content).decode(),'type':r.headers.get('content-type','text/plain')}
 page.expose_function('afFetch',bridge)
 # Network navigation is prohibited in the test environment. Bridge all requests to an HTTPS TestClient; only bypass the browser origin guard for this test page.
 js=Path('static/dataset.js').read_text().replace("location.protocol!=='https:'", "false")
 html=c.get('/').text.replace('<script src="/dataset.js" defer></script>','<script>window.fetch=async(path,opt={})=>{let r=await window.afFetch(path,opt.method||"GET",opt.body||null);return new Response(Uint8Array.from(atob(r.body),x=>x.charCodeAt(0)),{status:r.status,headers:{"Content-Type":r.type}})}</script><script>'+js+'</script>')
 page.set_content(html);page.locator('#studio').wait_for();assert page.locator('#companyTitle').inner_text()=='Your company workspace';page.locator('#companyName').fill('Example Company');page.locator('#archive').set_input_files(str(z));page.locator('#uploadConsent').check();page.locator('#upload').click();page.locator('#results').wait_for();assert page.locator('#companyTitle').inner_text()=='Example Company';page.get_by_role('tab',name='AI assistant',exact=True).click();page.locator('#question').fill('CAL-123 calibration');page.locator('#ask').click();page.locator('#aiDialog').wait_for();assert page.locator('#serverAccess').is_visible();assert not page.locator('#textKey').is_visible();page.locator('#code').fill('sample-demo-code-42');page.locator('#consent').check();page.locator('#saveAi').click();page.get_by_text('The register records an overdue calibration [E1].',exact=True).wait_for();assert mocked.call_args.args[1]=='mock-server-key';page.locator('#ask').click();page.wait_for_function('document.querySelector("#answer").textContent.includes("overdue calibration")');assert not page.locator('#aiDialog').is_visible();page.locator('#topHelp').click();assert page.locator('#demoLink').get_attribute('href')=='/demo';assert page.locator('#demoLink').get_attribute('target')=='_blank';page.locator('#closeHelp').click();page.get_by_role('tab',name='Overview',exact=True).click();assert 'CAL-123' in page.locator('#panel').inner_text();assert not errors,errors;print('PASS hosted landing, ZIP onboarding, company name, server AI code flow, repeated AI without modal, help link, no JS errors');b.close()
import shutil
shutil.rmtree(STORE.parent,ignore_errors=True)
