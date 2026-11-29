import os,tempfile,zipfile,base64
from pathlib import Path
from fastapi.testclient import TestClient
from playwright.sync_api import sync_playwright
with tempfile.TemporaryDirectory() as td:
 os.environ.update(AUDITFORGE_STATE=td,AUDITFORGE_JUDGE_MODE='1',AUDITFORGE_JUDGE_WRITE='0',AUDITFORGE_PRODUCTION='0')
 from app import app
 c=TestClient(app,base_url='http://auditforge.test');assert c.post('/api/judge-login',json={'role':'admin'}).status_code==200
 z=Path(td)/'unseen.zip'
 with zipfile.ZipFile(z,'w',compression=zipfile.ZIP_DEFLATED) as f:
  f.writestr('Coastal/maintenance.csv','Asset ID,Next Maintenance,Scope\nPRESS-A,2026-01-01,west\n')
  f.writestr('Coastal/new.csv','Asset ID,Next Maintenance,Scope\nPRESS-A,2027-02-01,west\n')
  f.writestr('Coastal/calibration.csv','Instrument ID,Next Calibration\nMETER-77,2026-12-01\n')
  f.writestr('Coastal/notes.md','Independent test record.')
  f.writestr('Coastal/DO_NOT_SHARE.txt','do not process')
 def bridge(path,method,body):
  r=c.request(method,path,content=body,headers={'Content-Type':'application/json'} if body is not None else {});return {'status':r.status_code,'body':base64.b64encode(r.content).decode(),'type':r.headers.get('content-type','application/json')}
 with sync_playwright() as p:
  b=p.chromium.launch(executable_path='/usr/bin/chromium',headless=True,args=['--no-sandbox']);page=b.new_page(viewport={'width':1440,'height':1000});page.set_default_timeout(12000);errors=[];page.on('pageerror',lambda e:errors.append(str(e)));page.expose_function('afFetch',bridge)
  html=Path('static/dataset.html').read_text().replace('<script src="/dataset.js" defer></script>','<script>window.fetch=async(path,opt={})=>{let r=await window.afFetch(path,opt.method||"GET",opt.body||null);return new Response(Uint8Array.from(atob(r.body),x=>x.charCodeAt(0)),{status:r.status,headers:{"Content-Type":r.type}})}</script><script>'+Path('static/dataset.js').read_text()+'</script>')
  page.set_content(html);page.locator('#studio').wait_for();page.screenshot(path='/mnt/data/AuditForge_v51_onboarding.png');page.locator('#companyName').fill('Coastal Manufacturing');page.locator('#uploadConsent').check();page.locator('#archive').set_input_files(str(z));page.locator('#date').fill('2026-11-27');page.locator('#upload').click();page.locator('#results').wait_for();page.get_by_role('tab',name='Findings',exact=True).click();page.get_by_text('PRESS-A / Maintenance due / west / conflicting assertions',exact=True).wait_for();assert '1 source(s) skipped' in page.locator('#warning').inner_text();page.locator('#panel .ref').first.click();page.locator('#sourceDialog').wait_for();assert page.locator('#sourceBody').get_by_text('Asset ID',exact=False).count()>0;page.locator('#closeSource').click()
  page.locator('#date').fill('2026-12-02');page.locator('#recheck').click();page.get_by_text('METER-77 / Calibration due',exact=True).wait_for();
  for tab in ['Evidence vault','Deadlines','Record mappings','Investigations','Action planner','ISO readiness','Findings','Overview','AI assistant']:
   page.set_viewport_size({'width':1440,'height':900});page.get_by_role('tab',name=tab,exact=True).click();
   for w in [320,390,768,1440]:
    page.set_viewport_size({'width':w,'height':900});assert page.evaluate('document.documentElement.scrollWidth<=innerWidth+2'),(tab,w)
  page.set_viewport_size({'width':1440,'height':900});page.get_by_role('tab',name='Investigations',exact=True).click();page.locator('#runCase').click();page.locator('#caseResult').get_by_text('Review observations').wait_for();
  page.get_by_role('tab',name='Action planner',exact=True).click();page.locator('#plan').click();page.locator('#planResult .notice').wait_for();page.get_by_role('tab',name='Overview',exact=True).click();page.set_viewport_size({'width':1440,'height':1000});page.screenshot(path='/mnt/data/AuditForge_v51_findings.png');page.set_viewport_size({'width':390,'height':844});page.screenshot(path='/mnt/data/AuditForge_v51_mobile.png',full_page=True);assert not errors,errors;print('PASS ZIP deflate upload, cross-document conflict, source inspection, date change, investigation, optimization, nine views × four widths, zero JS errors');b.close()
