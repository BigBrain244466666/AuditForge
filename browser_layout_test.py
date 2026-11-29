"""Responsive browser regression using real ASGI responses and isolated synthetic state."""
import os,tempfile
from pathlib import Path
from fastapi.testclient import TestClient
from playwright.sync_api import sync_playwright
WIDTHS=(320,360,390,600,768,820,821,1024,1280,1440,1920)
PAGES=[('Overview','Quality command center'),('ISO readiness','ISO 9001 readiness'),('Findings','Risk radar & findings'),('Company graph','Company quality twin'),('Investigations','Investigation intelligence'),('Scenarios','Remediation scenario lab'),('Audit rehearsal','Guided audit rehearsal'),('Roadmap','Remediation optimizer'),('Evidence vault','Evidence vault'),('AI workspace','AI quality workspace'),('Crosswalks','Reusable evidence crosswalks'),('Demo & validation','Demo & validation'),('Change monitor','Change monitor'),('Guided preparation','Guided preparation'),('Comparative validation','Comparative validation'),('Review history','Review history')]
with tempfile.TemporaryDirectory() as td:
 os.environ.update(AUDITFORGE_STATE=td,AUDITFORGE_JUDGE_MODE='1',AUDITFORGE_JUDGE_WRITE='0',AUDITFORGE_PRODUCTION='0',AUDITFORGE_ALLOW_AI='0')
 from app import app
 c=TestClient(app,base_url='http://auditforge.test')
 def fetch_api(path,method,body):
  r=c.request(method,path,content=body,headers={'Content-Type':'application/json'} if body is not None else {})
  return {'status':r.status_code,'body':r.text,'type':r.headers.get('content-type','application/json')}
 with sync_playwright() as p:
  b=p.chromium.launch(executable_path=os.getenv('CHROMIUM_BIN','/usr/bin/chromium'),headless=True,args=['--no-sandbox']);page=b.new_page(viewport={'width':1440,'height':900});page.set_default_timeout(10000);errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
  page.expose_function('afFetch',fetch_api)
  bridge="<script>window.fetch=async(path,opt={})=>{const r=await window.afFetch(path,opt.method||'GET',opt.body||null);return new Response(r.body,{status:r.status,headers:{'Content-Type':r.type}})}</script>"
  page.set_content(Path('static/index.html').read_text().replace("<script>\n'use strict';",bridge+"<script>\n'use strict';"))
  page.locator('#judgeAdmin').wait_for()
  def check(width,context):
   page.set_viewport_size({'width':width,'height':900});page.evaluate('new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)))')
   result=page.evaluate('''()=>{const overlap=(a,b)=>Math.min(a.right,b.right)-Math.max(a.left,b.left)>2&&Math.min(a.bottom,b.bottom)-Math.max(a.top,b.top)>2;const groups=[...document.querySelectorAll('.top>.row,#dlg>.row,.tour-steps,.home-actions,.home-stats,.controls')].filter(e=>e.getClientRects().length);const collisions=[];for(const g of groups){const children=[...g.children].filter(e=>e.getClientRects().length);for(let i=0;i<children.length;i++)for(let j=i+1;j<children.length;j++){if(overlap(children[i].getBoundingClientRect(),children[j].getBoundingClientRect()))collisions.push([g.className,children[i].id||children[i].textContent.slice(0,30),children[j].id||children[j].textContent.slice(0,30)])}}return {width:document.documentElement.scrollWidth,collisions}}''')
   assert result['width']<=width+2,(context,width,result)
   assert not result['collisions'],(context,width,result)
  for w in WIDTHS:check(w,'Login')
  if os.getenv('AF_POLISH_SHOTS'):
   page.set_viewport_size({'width':390,'height':844});page.screenshot(path=os.path.join(os.environ['AF_POLISH_SHOTS'],'AuditForge_polished_login.png'))
  page.set_viewport_size({'width':1440,'height':900});page.locator('#judgeAdmin').click();page.get_by_role('heading',name='Quality command center').wait_for()
  for name,heading in PAGES:
   page.set_viewport_size({'width':1440,'height':900});page.evaluate('(name)=>navigate(name)',name);page.get_by_role('heading',name=heading,exact=True).wait_for()
   # Wait for asynchronous rendering rather than measuring skeletons.
   selectors={'Company graph':'#graphOutput svg','Investigations':'#caseOutput .timeline','Scenarios':'#scenarioOutput .scenario-card','Roadmap':'#planOutput','Change monitor':'#monitorOutput .metric','Guided preparation':'#pSave','Comparative validation':'#fairRubric','Review history':'#eventList table','Demo & validation':'#benchRun'}
   if name in selectors:page.locator(selectors[name]).first.wait_for()
   for w in WIDTHS:check(w,name)
   if name=='Overview' and os.getenv('AF_POLISH_SHOTS'):
    for w in (390,1440):
     page.set_viewport_size({'width':w,'height':900});page.screenshot(path=os.path.join(os.environ['AF_POLISH_SHOTS'],f'AuditForge_polished_{w}.png'))
   if name=='Investigations':
    page.set_viewport_size({'width':390,'height':844});page.locator('#casePaths').click();page.locator('#dlg').wait_for();page.locator('.focused-branches').wait_for()
    for w in WIDTHS:check(w,'Relationship modal')
    page.get_by_role('button',name='Close',exact=True).click()
    page.locator('#caseOutput [data-doc]').first.click();page.locator('#dlg').wait_for()
    for w in WIDTHS:check(w,'Evidence modal')
    if os.getenv('AF_POLISH_SHOTS'):
     page.set_viewport_size({'width':390,'height':844});page.screenshot(path=os.path.join(os.environ['AF_POLISH_SHOTS'],'AuditForge_polished_evidence.png'))
    page.get_by_role('button',name='Close',exact=True).click()
   print('PASS',name,flush=True)
  assert not errors,errors
  print('PASS 11 widths × 16 workspaces, login, 2 dialogs; no tested control intersections or page overflow; zero JS errors',flush=True);b.close()
