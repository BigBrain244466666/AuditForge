import os,io,json,zipfile,base64,unittest, tempfile, secrets
from unittest.mock import patch
from pathlib import Path
from datetime import date
from general_dataset import unpack_batch,pack,unpack,analyze_packets,summary,DatasetError, candidate_facts
from fastapi.testclient import TestClient

def item(name,txt):return {'name':name,'data':base64.b64encode(txt.encode() if isinstance(txt,str) else txt).decode()}
class DatasetTests(unittest.TestCase):
    def setUp(self):self.secret=b'private-test-secret'; self.asof=date(2026,11,27)
    def test_cross_file_aliases(self):
        one=pack(unpack_batch([item('alpha/meter.csv','Asset ID,Next Calibration,Scope\nX-901,2026-01-01,east\nX-902,2026-12-01,east\n')]),self.secret)
        two=pack(unpack_batch([item('beta/other.csv','Asset ID,Calibration Due Date,Scope\nX-901,2027-02-01,east\n')]),self.secret)
        a,m,s=analyze_packets([one,two],self.secret,self.asof)
        self.assertTrue(any('X-901' in f['subject'] and 'conflicting assertions' in f['subject'] for f in a['findings']));self.assertEqual(len(m),2)
        self.assertTrue(any('X-902' in f['subject'] for f in analyze_packets([one,two],self.secret,date(2026,12,2))[0]['findings']))
        self.assertEqual(len([d for d in a['deadlines'] if 'X-901' in d['subject']]),2)
    def test_unknown_and_security(self):
        p=pack(unpack_batch([item('x.csv','Date,Status,Note\n2020-01-01,overdue,example'),item('abc/DO_NOT_SHARE.txt','secret'),item('abc.md','hello world')]),self.secret)
        a,m,s=analyze_packets([p],self.secret,self.asof);self.assertFalse(a['findings']);self.assertEqual(len(s),1);self.assertEqual(len(a['documents']),2)
        with self.assertRaises(DatasetError):unpack(p,b'other session')
        with self.assertRaises(DatasetError):unpack(p[:-1]+('0' if p[-1]!='0' else '1'),self.secret)
        with self.assertRaises(DatasetError):unpack_batch([item('../evil.csv','hello')])
    def test_duplicate_cross_batch(self):
        a=pack(unpack_batch([item('a.csv','Asset ID,Next Maintenance\nAA-1,2026-01-01')]),self.secret);b=pack(unpack_batch([item('b.csv','Asset ID,Next Maintenance\nAA-1,2026-01-01')]),self.secret)
        r,m,s=analyze_packets([a,b],self.secret,self.asof);self.assertEqual(len(r['findings']),1);self.assertEqual(r['documents'][1]['status'],'duplicate')
    def test_ai_exact_quote(self):
        d=unpack_batch([item('note.txt','METER-A calibration due 2026-01-01')])['docs'][0]
        mocked={'text':json.dumps({'facts':[{'entity':'METER-A','field':'calibrationdue','value':'2026-01-01','block_id':0,'quote':'METER-A calibration due 2026-01-01'},{'entity':'METER-A','field':'calibrationdue','value':'2025-01-01','block_id':0,'quote':'METER-A calibration due 2026-01-01'}]}),'model':'mock','usage':{}}
        with patch('general_dataset.spur_call',return_value=mocked):r=candidate_facts(d,'key','model')
        self.assertEqual(len(r['facts']),1);self.assertEqual(r['rejected'],1)
    def test_http(self):
        from app import app, JUDGE
        c=TestClient(app,base_url='https://testserver' if os.getenv('AUDITFORGE_PRODUCTION')=='1' else 'http://testserver');other=TestClient(app,base_url=str(c.base_url));self.assertEqual(c.get('/api/dataset/config').status_code,401)
        def login(cl):return cl.post('/api/judge-login',json={'role':'admin'}) if JUDGE else cl.post('/api/login',json={'role':'admin','password':os.getenv('AUDITFORGE_ADMIN_PASSWORD','local-admin')})
        self.assertEqual(login(c).status_code,200);self.assertEqual(login(other).status_code,200)
        r=c.post('/api/dataset/batch',json={'files':[item('new.csv','Asset ID,Next Calibration\nX-1,2026-01-01')]});self.assertEqual(r.status_code,200,r.text);p=r.json()['packet'];b={'packets':[p],'as_of':'2026-11-27'}
        r=c.post('/api/dataset/analyze',json=b);self.assertEqual(r.status_code,200,r.text);a=r.json();self.assertTrue(a['findings']);self.assertEqual(other.post('/api/dataset/analyze',json=b).status_code,400)
        self.assertEqual(c.post('/api/dataset/evidence',json={'packet':p,'id':a['documents'][0]['id']}).status_code,200)
        self.assertEqual(c.post('/api/dataset/case',json={**b,'id':a['cases'][0]['id']}).status_code,200)
        self.assertTrue(c.post('/api/dataset/case-pdf',json={**b,'id':a['cases'][0]['id']}).content.startswith(b'%PDF'))
        self.assertEqual(c.post('/api/dataset/plan',json={**b,'budget':1500,'hours':40}).status_code,200)
        self.assertEqual(c.post('/api/dataset/ask',json={**b,'question':'X-1'}).status_code,400)
        with patch('general_dataset.spur_call',return_value={'text':'Recorded deadline [E1].','model':'mock','usage':{},'provider':'Spur'}):
            r=c.post('/api/dataset/ask',json={**b,'question':'X-1 calibration','api_key':'fake-test','model':'spur-chat-large','consent':True});self.assertEqual(r.status_code,200,r.text);self.assertTrue(r.json()['sources'])
        note=c.post('/api/dataset/batch',json={'files':[item('new-note.txt','METER-Z calibration due 2026-01-01')]}).json();np=note['packet'];nd=unpack(np, __import__('hmac').new(__import__('app').SECRET.encode(),c.cookies.get(__import__('app').cookie_name()).encode(),__import__('hashlib').sha256).digest())['docs'][0]
        fake={'text':json.dumps({'facts':[{'entity':'METER-Z','field':'calibrationdue','value':'2026-01-01','block_id':0,'quote':'METER-Z calibration due 2026-01-01'}]}),'model':'mock','usage':{},'provider':'Spur'}
        ai={'api_key':'fake-test','model':'spur-chat-large','consent':True}
        with patch('general_dataset.spur_call',return_value=fake):
            r=c.post('/api/dataset/facts',json={'packet':np,'id':nd['id'],**ai});self.assertEqual(r.status_code,200,r.text);candidate=r.json()['candidate_token']
        body={'packet':np,'candidate_token':candidate,'selection':[0],'scope':'shop','confirmed':True}
        r=c.post('/api/dataset/map',json=body);self.assertEqual(r.status_code,200,r.text)
        mapped=c.post('/api/dataset/analyze',json={'packets':[np,r.json()['packet']],'as_of':'2026-11-27'}).json();self.assertTrue(any('METER-Z' in f['subject'] and 'AI candidates' in f['message'] for f in mapped['findings']))
        from PIL import Image
        image=io.BytesIO();Image.new('RGB',(200,100),'white').save(image,format='PNG')
        with patch('general_dataset.spur_call',return_value={'text':'Example transcribed text','model':'mock','usage':{},'provider':'Spur'}) as mock:
            r=c.post('/api/dataset/vision',json={'name':'scan.png','data':base64.b64encode(image.getvalue()).decode(),'page':1,**ai});self.assertEqual(r.status_code,200,r.text);self.assertTrue(r.json()['document']['path'].endswith('[AI transcription page 1]'));self.assertIn('data:image/jpeg;base64,',mock.call_args.args[0][0]['content'][1]['image_url']['url'])
        if JUDGE:
            self.assertEqual(c.post('/api/upload',json={}).status_code,403)
            with patch.dict(os.environ,{'AUDITFORGE_DATASET_AI_CODE':'secure-demo-test-1234','AUDITFORGE_DATASET_SPUR_KEY':'fake-server-key','AUDITFORGE_DATASET_SPUR_MODEL':'spur-chat-large'}),patch('general_dataset.spur_call',return_value={'text':'Recorded deadline [E1].','model':'mock','usage':{},'provider':'Spur'}) as mock:
                self.assertEqual(c.post('/api/dataset/ask',json={**b,'question':'X-1 calibration','consent':True,'access_code':'wrong'}).status_code,400)
                self.assertEqual(c.post('/api/dataset/ask',json={**b,'question':'X-1 calibration','consent':True,'access_code':'secure-demo-test-1234'}).status_code,200)
                self.assertEqual(mock.call_args.args[1],'fake-server-key')
if __name__=='__main__':unittest.main()
