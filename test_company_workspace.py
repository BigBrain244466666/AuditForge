import os, subprocess, sys, secrets, unittest

class CompanyWorkspace(unittest.TestCase):
    def test_cloud_company_and_demo_independence(self):
        env={k:v for k,v in os.environ.items() if not k.startswith(('VERCEL','AUDITFORGE_','SPUR_'))}
        env.update(AUDITFORGE_VERCEL_MODE='1',AUDITFORGE_PUBLIC_URL='https://demo.vercel.app',AUDITFORGE_VERCEL_SECRET=secrets.token_hex(32),AUDITFORGE_DATASET_AI_CODE='test-code-not-a-secret-42',AUDITFORGE_DATASET_SPUR_KEY='mock-server-key',AUDITFORGE_DATASET_VISION_KEY='mock-vision-key')
        subprocess.run([sys.executable,'-c', '''from app import app,STORE
from fastapi.testclient import TestClient
from unittest.mock import patch
import base64,shutil
c=TestClient(app,base_url='https://demo.vercel.app');other=TestClient(app,base_url='https://demo.vercel.app')
assert 'Create your workspace' in c.get('/').text
assert 'Choose your role' in c.get('/demo').text
assert c.get('/dataset.js').status_code==200
assert c.get('/pwa/manifest.webmanifest').status_code==200
assert c.get('/api/dataset/config').status_code==401
assert c.post('/api/dataset/start',json={},headers={'Origin':'https://wrong.example'}).status_code==403
assert c.post('/api/dataset/start',json={}).status_code==200
assert c.get('/api/session').json()['role'] is None
assert c.get('/api/assessment').status_code==401
assert c.get('/api/dataset/config').json()['server_ai_available']
assert c.get('/api/dataset/config').json()['server_vision_available']
r=c.post('/api/dataset/batch',json={'files':[{'name':'cal.csv','data':base64.b64encode(b'Asset ID,Next Calibration\\nTEST-1,2026-01-01').decode()}]});assert r.status_code==200,r.text
b={'packets':[r.json()['packet']],'as_of':'2026-11-27'}
assert c.post('/api/dataset/analyze',json=b).status_code==200
assert c.post('/api/dataset/start',json={}).status_code==200
assert c.post('/api/dataset/analyze',json=b).status_code==200
for role in ('admin','client'):
 assert c.post('/api/judge-login',json={'role':role}).status_code==200
 assert c.post('/api/dataset/analyze',json=b).status_code==200
 assert c.post('/api/upload',json={}).status_code==403
assert c.post('/api/logout',json={}).status_code==200
assert c.post('/api/dataset/analyze',json=b).status_code==200
assert other.post('/api/dataset/start',json={}).status_code==200
assert other.post('/api/dataset/analyze',json=b).status_code==400
with patch('general_dataset.spur_call',return_value={'text':'Recorded deadline [E1].','model':'mock','usage':{},'provider':'Spur'}) as m:
 for code in ('','wrong'):
  assert c.post('/api/dataset/ask',json={**b,'question':'TEST-1 calibration','consent':True,'access_code':code}).status_code==400
 r=c.post('/api/dataset/ask',json={**b,'question':'TEST-1 calibration','consent':True,'access_code':'test-code-not-a-secret-42'})
 assert r.status_code==200,r.text
 assert m.call_args.args[1]=='mock-server-key'
assert c.post('/api/dataset/end',json={}).status_code==200
assert c.get('/api/dataset/config').status_code==401
assert c.post('/api/dataset/start',json={}).status_code==200
assert c.post('/api/dataset/analyze',json=b).status_code==400
shutil.rmtree(STORE.parent)
'''],env=env,check=True,timeout=40)
