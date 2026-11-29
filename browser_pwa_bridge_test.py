"""UI smoke test when direct Chromium networking is blocked. No native installation claims."""
import os,sys,tempfile,subprocess,time,socket
from pathlib import Path
import httpx
from playwright.sync_api import sync_playwright
with tempfile.TemporaryDirectory() as tmp:
 with socket.socket() as s:s.bind(('127.0.0.1',0));port=s.getsockname()[1]
 url=f'http://127.0.0.1:{port}'
 env={**os.environ,'AUDITFORGE_STATE':tmp,'AUDITFORGE_JUDGE_MODE':'1','AUDITFORGE_JUDGE_WRITE':'0','AUDITFORGE_PRODUCTION':'0','AUDITFORGE_ALLOW_AI':'0','AUDITFORGE_PUBLIC_URL':url,'SPUR_API_KEY':'','SPUR_VISION_API_KEY':''}
 proc=subprocess.Popen([sys.executable,'-m','uvicorn','app:app','--host','127.0.0.1','--port',str(port)],env=env,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
 try:
  with httpx.Client(trust_env=False,timeout=15) as client:
   for i in range(60):
    try:
     if client.get(url+'/api/session',timeout=.5).status_code==200:break
    except Exception:pass
    time.sleep(.2)
   else:raise RuntimeError('Backend not reachable')
   with sync_playwright() as p:
    b=p.chromium.launch(executable_path=os.environ.get('CHROMIUM_BIN','/usr/bin/chromium'),headless=True,args=['--no-sandbox'])
    page=b.new_page(viewport={'width':390,'height':844},is_mobile=True,has_touch=True);page.set_default_timeout(10000);errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
    def fetch_api(path,method,body):
     r=client.request(method,url+path,content=body,headers={'Content-Type':'application/json'} if body is not None else {});return {'status':r.status_code,'body':r.text,'type':r.headers.get('content-type','application/json')}
    page.expose_function('afFetch',fetch_api)
    bridge="<script>window.fetch=async(path,opt={})=>{const r=await window.afFetch(path,opt.method||'GET',opt.body||null);return new Response(r.body,{status:r.status,headers:{'Content-Type':r.type}})}</script>"
    html=client.get(url).text.replace('<script defer src="/pwa/install.js"></script>', '<script>'+client.get(url+'/pwa/install.js').text+'</script>').replace('<script>\n\'use strict\';',bridge+"<script>\n'use strict';")
    page.set_content(html);page.locator('#judgeAdmin').wait_for();page.locator('#login .install-app').click();page.locator('#installGuide').wait_for();assert 'HTTPS' in page.locator('#installInstructions').inner_text();page.locator('#closeInstallGuide').click();print('PASS mobile installation help on insecure origin',flush=True)
    page.locator('#judgeAdmin').click();page.get_by_role('heading',name='Quality command center').wait_for();assert page.evaluate('document.documentElement.scrollWidth')<=392
    page.locator('#shell .install-app').click();page.locator('#installGuide').wait_for();page.locator('#closeInstallGuide').click();print('PASS judge login and mobile dashboard install control',flush=True)
    for width in (320,768,1440):
     page.set_viewport_size({'width':width,'height':900});assert page.evaluate('document.documentElement.scrollWidth')<=width+2,width
    page.evaluate("Object.defineProperty(navigator,'onLine',{configurable:true,value:false});window.dispatchEvent(new Event('offline'))");assert page.locator('#connectionNotice').is_visible();page.evaluate("Object.defineProperty(navigator,'onLine',{configurable:true,value:true});window.dispatchEvent(new Event('online'))");assert not page.locator('#connectionNotice').is_visible()
    page.locator('#logout').click();page.locator('#judgeAdmin').wait_for();assert not errors,errors;print('PASS 320/390/768/1440 widths, offline banner, logout; zero JS errors',flush=True);b.close()
 finally:proc.terminate();proc.wait(timeout=10)
