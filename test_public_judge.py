import os, subprocess, sys, unittest
class PublicJudge(unittest.TestCase):
    def run_code(self,code,**extra):
        r=subprocess.run([sys.executable,'-c',code],env={**os.environ,'AUDITFORGE_PUBLIC_URL':'','RENDER_EXTERNAL_URL':'https://auditforge-test.onrender.com',**extra},capture_output=True,text=True,timeout=60)
        self.assertEqual(r.returncode,0,r.stdout+r.stderr)
    def test_cloud_config_isolation(self):
        self.run_code('''from public_judge import configure
assert configure()=='https://auditforge-test.onrender.com'
from app import app, DATA, STORE, PROD, JUDGE, JUDGE_WRITES
from fastapi.testclient import TestClient
import zipfile,shutil
try:
 assert PROD and JUDGE and not JUDGE_WRITES
 assert 'auditforge-public-judge-' in str(STORE)
 with zipfile.ZipFile(DATA) as z: assert all(x.startswith('SyntheticWorks/') for x in z.namelist())
 c=TestClient(app,base_url='https://auditforge-test.onrender.com'); assert c.get('/api/session').json()['judge']; assert not c.get('/api/session').json()['ai_configured']
 assert c.get('/api/assessment').status_code==401
 r=c.post('/api/judge-login',json={'role':'admin'},headers={'Origin':'https://auditforge-test.onrender.com'}); assert r.status_code==200 and 'Secure' in r.headers['set-cookie']
 assert len(c.get('/api/assessment').json()['findings'])==4
 assert c.post('/api/upload',json={}).status_code==403
 assert c.post('/api/assist',json={'question':'test','external':True}).status_code==400
 assert c.post('/api/judge-login',json={'role':'client'},headers={'Origin':'https://wrong.test'}).status_code==403
 assert c.get('/pwa/icon-192.png').status_code==200
 assert c.get('/service-worker.js').status_code==200
finally: shutil.rmtree(STORE.parent)
''',AUDITFORGE_STATE='/private/not-to-be-used',AUDITFORGE_DATA='/private/not-to-be-used.zip',AUDITFORGE_JUDGE_WRITE='1',SPUR_API_KEY='fake-test',SPUR_MODEL='fake')
    def test_missing_https_fails_closed(self):
        self.run_code('''from public_judge import configure
try: configure()
except RuntimeError: pass
else: raise AssertionError('Expected missing origin to fail')
''',RENDER_EXTERNAL_URL='http://example.com')
if __name__=='__main__':unittest.main()
