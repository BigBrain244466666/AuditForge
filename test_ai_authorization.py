import os, secrets, subprocess, sys, unittest

class AIAuthorizationTest(unittest.TestCase):
    def test_code_free_configuration_and_usage_limit(self):
        env={k:v for k,v in os.environ.items() if not k.startswith(('VERCEL','AUDITFORGE_','SPUR_'))}
        env.update(AUDITFORGE_VERCEL_MODE='1',AUDITFORGE_PUBLIC_URL='https://sample.vercel.app',AUDITFORGE_VERCEL_SECRET=secrets.token_hex(32),AUDITFORGE_DATASET_SPUR_KEY='mock-server-key',AUDITFORGE_DATASET_VISION_KEY='mock-vision-key')
        subprocess.run([sys.executable,'-c', '''from app import app, STORE
from fastapi.testclient import TestClient
from unittest.mock import patch
import os, shutil, base64
c=TestClient(app,base_url='https://sample.vercel.app')
p='/api/dataset/authorize-ai';b={'consent':True}
assert c.post(p,json=b).status_code==401
assert c.post('/api/dataset/start',json={}).status_code==200
config=c.get('/api/dataset/config').json()
assert config['server_ai_available'] and config['server_vision_available']
assert 'mock-server-key' not in str(config) and 'mock-vision-key' not in str(config)
with patch('general_dataset.spur_call') as m:
 for vision in (True,False):
  r=c.post(p,json={**b,'vision':vision});assert r.status_code==200,r.text
  assert r.json()=={'authorized':True,'provider_checked':False}
 assert c.post(p,json={**b,'consent':False}).status_code==400
 assert c.post(p,json={**b,'vision':'true'}).status_code==400
 assert not m.called
with patch.dict(os.environ,{'AUDITFORGE_DATASET_PUBLIC_AI':'0'}):
 assert not c.get('/api/dataset/config').json()['server_ai_available']
 assert c.post(p,json=b).status_code==400
 assert c.post(p,json={**b,'api_key':'own-key','model':'spur-chat-large'}).status_code==200
with patch.dict(os.environ,{'AUDITFORGE_DATASET_VISION_KEY':''}):
 assert not c.get('/api/dataset/config').json()['server_vision_available']
 assert c.post(p,json={**b,'vision':True}).status_code==400
r=c.post('/api/dataset/batch',json={'files':[{'name':'cal.csv','data':base64.b64encode(b'Asset ID,Next Calibration\\nCAL-123,2026-01-01').decode()}]});assert r.status_code==200,r.text
body={'packets':[r.json()['packet']],'as_of':'2026-11-27','question':'CAL-123 calibration','consent':True,'model':'untrusted-model'}
with patch('general_dataset.spur_call',return_value={'text':'Recorded deadline [E1].','model':'mock','usage':{},'provider':'Spur'}) as m:
 for _ in range(20):
  r=c.post('/api/dataset/ask',json=body);assert r.status_code==200,r.text
  assert m.call_args.args[1:3]==('mock-server-key','spur-chat-large')
 assert c.post('/api/dataset/ask',json=body).status_code==429
 assert m.call_count==20
 assert c.post('/api/dataset/analyze',json=body).status_code==200
shutil.rmtree(STORE.parent)
'''],env=env,check=True,timeout=90)
