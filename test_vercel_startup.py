import os, subprocess, sys, secrets, unittest
from unittest.mock import patch
from pathlib import Path
from vercel_config import is_vercel

class Startup(unittest.TestCase):
    def test_detection(self):
        with patch.dict(os.environ, {}, clear=True):
            self.assertFalse(is_vercel('/local/app.py'))
            self.assertTrue(is_vercel('/var/task/app.py'))
        for flag,value in [('VERCEL','1'),('VERCEL_ENV','production'),('VERCEL_URL','demo.vercel.app'),('AUDITFORGE_VERCEL_MODE','1')]:
            with patch.dict(os.environ,{flag:value},clear=True):
                self.assertTrue(is_vercel('/local/app.py'))
    def test_explicit_cloud_startup_without_system_flags(self):
        env={k:v for k,v in os.environ.items() if not k.startswith(('VERCEL','AUDITFORGE_','SPUR_'))}
        env.update(AUDITFORGE_VERCEL_MODE='1',AUDITFORGE_PUBLIC_URL='https://demo.vercel.app',AUDITFORGE_VERCEL_SECRET=secrets.token_hex(32),AUDITFORGE_STATE='/var/task/private',AUDITFORGE_DATA='/var/task/private-data.zip',SPUR_API_KEY='fake-secret',AUDITFORGE_JUDGE_WRITE='1')
        subprocess.run([sys.executable,'-c', '''from app import app,STORE,DATA
from fastapi.testclient import TestClient
import shutil
assert STORE.is_relative_to('/tmp') and DATA.is_relative_to('/tmp')
c=TestClient(app,base_url='https://demo.vercel.app')
assert c.get('/').status_code==200
s=c.get('/api/session').json(); assert s['judge'] and s['production'] and not s['judge_writes'] and not s['ai_configured']
assert c.post('/api/judge-login',json={'role':'admin'},headers={'Origin':'https://demo.vercel.app'}).status_code==200
assert c.get('/api/dataset/config').status_code==200
assert c.post('/api/upload',json={}).status_code==403
shutil.rmtree(STORE.parent)
'''],env=env,check=True,timeout=30)
        env.pop('AUDITFORGE_VERCEL_SECRET')
        proc=subprocess.run([sys.executable,'-c','import app'],env=env,capture_output=True,text=True,timeout=30)
        self.assertNotEqual(proc.returncode,0); self.assertIn('AUDITFORGE_VERCEL_SECRET',proc.stderr)
