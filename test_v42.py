"""Judge access isolation and safe read-only demo tests in fresh subprocesses."""
import os, subprocess, sys, tempfile, unittest
from pathlib import Path

class JudgeAccess(unittest.TestCase):
 def run_code(self, code, **extra):
  with tempfile.TemporaryDirectory() as tmp:
   env={**os.environ,'AUDITFORGE_STATE':tmp,'AUDITFORGE_JUDGE_MODE':'0','AUDITFORGE_JUDGE_WRITE':'0','AUDITFORGE_PRODUCTION':'0','AUDITFORGE_ALLOW_AI':'0','AUDITFORGE_ADMIN_PASSWORD':'local-admin','AUDITFORGE_CLIENT_PASSWORD':'local-client',**extra}
   result=subprocess.run([sys.executable,'-c',code],env=env,capture_output=True,text=True,timeout=50)
   self.assertEqual(result.returncode,0,result.stdout+'\n'+result.stderr)
 def test_private_no_passwordless_access(self):
  self.run_code("from app import app; from fastapi.testclient import TestClient; c=TestClient(app); assert not c.get('/api/session').json()['judge']; assert c.post('/api/judge-login',json={'role':'admin'}).status_code==404; assert c.get('/api/assessment').status_code==401")
 def test_judge_isolated_roles_and_readonly(self):
  self.run_code('''from app import app, DATA, STORE
from fastapi.testclient import TestClient
from pathlib import Path
import os, zipfile
c=TestClient(app); assert c.get('/api/session').json()['judge']; assert c.get('/api/assessment').status_code==401
assert STORE.name=='judge-preview-v42'; assert DATA.parent==STORE
with zipfile.ZipFile(DATA) as z: assert all(n.startswith('SyntheticWorks/') for n in z.namelist())
assert c.post('/api/login',json={'role':'admin','password':'local-admin'}).status_code==403
assert c.post('/api/judge-login',json={'role':'root'}).status_code==400
assert c.post('/api/judge-login',json={'role':'client'}).json()['role']=='client'
assert c.get('/api/events').status_code==403
assert c.post('/api/judge-login',json={'role':'admin'}).json()['role']=='admin'
a=c.get('/api/assessment').json(); assert a['version']=='4.2'; assert len(a['findings'])==4; assert not a['ai_configured']
assert c.get('/api/events').status_code==200
for path in ('/api/upload','/api/import','/api/monitor','/api/website','/api/vision','/api/extract-facts','/api/review/abc','/api/preparation/abc','/api/evidence-lifecycle/abc','/api/fair-benchmark'):
 assert c.post(path,json={}).status_code==403,path
assert c.post('/api/plan',json={'budget':1500,'hours':40}).status_code==200
assert c.post('/api/assist',json={'question':'Review records','external':True}).status_code==400
r=c.get('/api/monitor',params={'as_of':'2026-12-02'}).json(); assert len(r['changes'])==2,r
assert c.get('/api/monitor').json()['changes']==[]
assert c.post('/api/logout',json={}).status_code==200; assert c.get('/api/assessment').status_code==401
''',AUDITFORGE_JUDGE_MODE='1',AUDITFORGE_DATA='/invalid/private/archive.zip',AUDITFORGE_ALLOW_AI='1',SPUR_API_KEY='fake-not-a-real-key',SPUR_MODEL='fake')
 def test_production_forces_readonly(self):
  self.run_code('''from app import app, JUDGE_WRITES
from fastapi.testclient import TestClient
c=TestClient(app,base_url='https://judge.example'); assert not JUDGE_WRITES
r=c.post('/api/judge-login',json={'role':'admin'},headers={'Origin':'https://judge.example'}); assert r.status_code==200; assert 'Secure' in r.headers['set-cookie']; assert c.get('/api/assessment').status_code==200
assert c.post('/api/monitor',json={},headers={'Origin':'https://judge.example'}).status_code==403
assert c.post('/api/judge-login',json={'role':'client'},headers={'Origin':'https://evil.example'}).status_code==403
''',AUDITFORGE_JUDGE_MODE='1',AUDITFORGE_JUDGE_WRITE='1',AUDITFORGE_PRODUCTION='1',AUDITFORGE_ADMIN_PASSWORD='unique-example-admin-password',AUDITFORGE_CLIENT_PASSWORD='unique-example-client-password',AUDITFORGE_SECRET='a'*40,AUDITFORGE_PUBLIC_URL='https://judge.example')
 def test_local_training_optin(self):
  self.run_code('''from app import app
from fastapi.testclient import TestClient
c=TestClient(app); assert c.get('/api/session').json()['judge_writes']; c.post('/api/judge-login',json={'role':'client'}).raise_for_status(); assert c.post('/api/upload',json={'name':'test.txt','text':'Synthetic training only'}).status_code==200; assert c.post('/api/monitor',json={}).status_code==403; c.post('/api/judge-login',json={'role':'admin'}).raise_for_status(); assert c.post('/api/monitor',json={}).status_code==200; assert c.post('/api/website',json={}).status_code==403
''',AUDITFORGE_JUDGE_MODE='1',AUDITFORGE_JUDGE_WRITE='1')
if __name__=='__main__':unittest.main()
