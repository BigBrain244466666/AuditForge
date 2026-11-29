"""Installable app routes and authorization; no private inputs needed."""
import io,json,os,subprocess,sys,tempfile,unittest
class PWA(unittest.TestCase):
 def test_assets_and_private_boundaries(self):
  with tempfile.TemporaryDirectory() as tmp:
   env={**os.environ,'AUDITFORGE_STATE':tmp,'AUDITFORGE_JUDGE_MODE':'0','AUDITFORGE_JUDGE_WRITE':'0','AUDITFORGE_PRODUCTION':'0','AUDITFORGE_ALLOW_AI':'0'}
   code='''from app import app
from fastapi.testclient import TestClient
from PIL import Image
import io
c=TestClient(app)
r=c.get('/'); assert r.status_code==200 and '/pwa/manifest.webmanifest' in r.text and '/pwa/install.js' in r.text
m=c.get('/pwa/manifest.webmanifest'); assert m.headers['content-type'].startswith('application/manifest+json'); assert m.headers['cache-control']=='no-store'; d=m.json(); assert d['scope']==d['start_url']==d['id']=='/' and d['display']=='standalone'
for icon in d['icons']:
 r=c.get(icon['src']); assert r.status_code==200 and r.headers['content-type']=='image/png'; assert Image.open(io.BytesIO(r.content)).size==tuple(map(int,icon['sizes'].split('x')))
assert c.get('/pwa/icon-180.png').status_code==200
assert c.get('/pwa/install.js').status_code==200
w=c.get('/service-worker.js'); assert w.status_code==200 and w.headers['service-worker-allowed']=='/' and w.headers['cache-control']=='no-store'
for path in ('/pwa/state.db','/pwa/index.html','/pwa/.env','/private/state.db','/data/fabieworks.zip'):
 assert c.get(path).status_code==404,path
assert c.get('/api/assessment').status_code==401
assert c.post('/api/judge-login',json={'role':'admin'}).status_code==404
'''
   r=subprocess.run([sys.executable,'-c',code],env=env,capture_output=True,text=True,timeout=45);self.assertEqual(r.returncode,0,r.stdout+r.stderr)
if __name__=='__main__':unittest.main()
