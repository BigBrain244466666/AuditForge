"""Real Chromium PWA smoke test. Requires Playwright and a Chromium executable."""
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
  for i in range(60):
   try:
    if httpx.get(url+'/api/session',timeout=.5).status_code==200:break
   except Exception:pass
   time.sleep(.2)
  else:raise RuntimeError('Backend not reachable')
  with sync_playwright() as p:
   b=p.chromium.launch(executable_path=os.environ.get('CHROMIUM_BIN','/usr/bin/chromium'),headless=True,args=['--no-sandbox','--no-proxy-server'])
   c=b.new_context(viewport={'width':390,'height':844},is_mobile=True,has_touch=True);page=c.new_page();page.set_default_timeout(8000);errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
   page.goto(url,timeout=8000);page.locator('#judgeAdmin').wait_for();print('PASS direct Chromium connection',flush=True)
   page.evaluate('navigator.serviceWorker.ready');page.wait_for_function('!!navigator.serviceWorker.controller');assert page.evaluate('isSecureContext');print('PASS worker controls localhost',flush=True)
   page.locator('#login .install-app').click();# Headless Chromium may supply a native prompt instead of help; force help by opening new page without prompt if necessary.
   if page.locator('#installGuide').is_visible():page.locator('#closeInstallGuide').click()
   page.locator('#judgeAdmin').click();page.get_by_role('heading',name='Quality command center').wait_for();assert page.evaluate('document.documentElement.scrollWidth')<=392
   assert page.evaluate('caches.keys()')==[];print('PASS reviewer login, 390px layout, no Cache Storage',flush=True)
   c.set_offline(True);page.goto(url);page.get_by_role('heading',name='AuditForge is offline').wait_for();assert page.evaluate('caches.keys()')==[];print('PASS offline landing, no cached evidence',flush=True)
   c.set_offline(False);page.goto(url);page.get_by_role('heading',name='Quality command center').wait_for();page.locator('#logout').click();page.locator('#judgeAdmin').wait_for();assert not errors,errors
   print('PASS reconnect and sign-out, no uncaught JS errors',flush=True);b.close()
 finally:proc.terminate();proc.wait(timeout=10)
