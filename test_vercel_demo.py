import os, subprocess, sys, unittest, secrets, json

class VercelDemo(unittest.TestCase):
    def test_cold_start_and_permissions(self):
        env = {**os.environ, 'VERCEL':'1', 'AUDITFORGE_VERCEL_SECRET':secrets.token_hex(32),
               'AUDITFORGE_PUBLIC_URL':'https://auditforge-test.vercel.app', 'AUDITFORGE_STATE':'/not-company-state',
               'AUDITFORGE_DATA':'/not-company-data.zip', 'AUDITFORGE_JUDGE_WRITE':'1', 'SPUR_API_KEY':'not-real'}
        def run(code):
            return subprocess.check_output([sys.executable,'-c',code],env=env,text=True,timeout=30).strip()
        cookie = run('''from app import app, STORE, DATA
from fastapi.testclient import TestClient
import zipfile, shutil
c=TestClient(app,base_url='https://auditforge-test.vercel.app')
assert c.get('/').status_code==200
assert c.get('/pwa/icon-192.png').status_code==200
assert c.get('/service-worker.js').status_code==200
assert c.get('/api/assessment').status_code==401
s=c.get('/api/session').json();assert s['judge'] and s['production'] and not s['judge_writes'] and not s['ai_configured']
with zipfile.ZipFile(DATA) as z: assert all(x.startswith('SyntheticWorks/') for x in z.namelist())
r=c.post('/api/judge-login',json={'role':'admin'},headers={'Origin':'https://auditforge-test.vercel.app'});assert r.status_code==200 and 'Secure' in r.headers['set-cookie']
assert c.get('/api/assessment?as_of=2026-11-27').status_code==200
assert c.post('/api/upload',json={}).status_code==403
assert c.post('/api/judge-login',json={'role':'client'},headers={'Origin':'https://other.test'}).status_code==403
from app import cookie_name
print(cookie_name()+'='+c.cookies.get(cookie_name()))
shutil.rmtree(STORE.parent)
''')
        run('''from app import app, STORE
from fastapi.testclient import TestClient
import shutil
c=TestClient(app,base_url='https://auditforge-test.vercel.app')
assert c.get('/api/session',headers={'Cookie':%r}).json()['role']=='admin'
assert c.get('/api/assessment?as_of=2026-11-27',headers={'Cookie':%r}).status_code==200
shutil.rmtree(STORE.parent)
''' % (cookie,cookie))
    def test_missing_secret(self):
        env={**os.environ,'VERCEL':'1','AUDITFORGE_VERCEL_SECRET':'','AUDITFORGE_PUBLIC_URL':'https://auditforge-test.vercel.app'}
        p=subprocess.run([sys.executable,'-c','import app'],env=env,capture_output=True,text=True,timeout=30)
        self.assertNotEqual(p.returncode,0)
        self.assertIn('AUDITFORGE_VERCEL_SECRET',p.stderr)
if __name__=='__main__': unittest.main()
