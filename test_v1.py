import os,tempfile,unittest,zipfile,io,base64,json
from datetime import date
from pathlib import Path
from collections import Counter
from unittest.mock import patch
from fastapi.testclient import TestClient
from intelligence import build,optimize,impact,ref
from engine import extract
DATA=os.environ.get('AUDITFORGE_DATA')
@unittest.skipUnless(DATA,'Set AUDITFORGE_DATA for private archive integration tests')
class Integration(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.temp=tempfile.TemporaryDirectory(); os.environ['AUDITFORGE_STATE']=cls.temp.name
  import app as mod
  cls.mod=mod;cls.app=mod.app;cls.client=TestClient(cls.app);cls.admin=TestClient(cls.app);cls.operator=TestClient(cls.app)
  cls.admin.post('/api/login',json={'role':'admin','password':mod.ADMIN}).raise_for_status();cls.operator.post('/api/login',json={'role':'client','password':mod.CLIENT}).raise_for_status()
  cls.a=cls.admin.get('/api/assessment').json()
 @classmethod
 def tearDownClass(cls):cls.temp.cleanup()
 def test_01_real_archive(self):
  a=self.a; self.assertEqual(sum(a['counts'].values()),191);self.assertEqual(a['counts']['restricted'],1);self.assertEqual(len(a['clauses']),29);self.assertFalse(a['errors']);self.assertEqual(Counter(f['check'] for f in a['findings'])['calibration'],8);self.assertEqual(Counter(f['check'] for f in a['findings'])['competence'],4);self.assertEqual(Counter(f['check'] for f in a['findings'])['corrective'],1)
 def test_02_auth_and_restricted(self):
  self.assertEqual(self.client.get('/api/assessment').status_code,401);self.assertEqual(self.operator.get('/api/events').status_code,403);self.assertEqual(self.operator.post('/api/website',json={}).status_code,403);self.assertEqual(self.client.post('/api/login',json={'role':'admin','password':'bad'}).status_code,401)
  d=next(x for x in self.mod.current()['documents'] if x['status']=='restricted');self.assertEqual(self.admin.get('/api/evidence/'+d['id']).status_code,404);self.assertEqual(self.admin.get('/api/source/'+d['id']).status_code,404)
 def test_03_citations(self):
  a=self.mod.current();docs={d['id']:d for d in a['documents']}
  for ev in [e for f in a['findings'] for e in f['evidence']]+[e for c in a['clauses'] for e in c['evidence']]+[e for ed in a['graph']['edges'] for e in ed['evidence']]:
   self.assertTrue(any(b['location']==ev['location'] for b in docs[ev['doc']]['blocks']),ev)
 def test_04_graph(self):
  g=self.admin.get('/api/impact',params={'id':'AV-CAL-008','depth':2}).json();self.assertIn('CC-26-007',{n['id'] for n in g['nodes']});self.assertIn('J-26-0412',{n['id'] for n in g['nodes']});self.assertTrue(any('possible' in e['confidence'] for e in g['edges']))
 def test_05_optimizer(self):
  for budget,hours in [(0,0),(100,3),(500,12),(1500,40)]:
   p=self.admin.post('/api/plan',json={'budget':budget,'hours':hours}).json();self.assertLessEqual(p['cost'],budget);self.assertLessEqual(p['hours'],hours);keys=set()
   for a in p['actions']:self.assertTrue(set(a['dependencies'])<=keys);keys.add(a['key'])
 def test_06_workflow(self):
  f=self.a['findings'][0];id=f['id'];u=self.operator.post('/api/upload',json={'name':'test-only.txt','text':'Automated test fixture, not actual closure evidence.'}).json()['id'];body={'state':'closed','note':'Test only','evidence_id':u};self.assertEqual(self.operator.post('/api/review/'+id,json=body).status_code,403);self.assertEqual(self.admin.post('/api/review/'+id,json=body).status_code,409);self.operator.post('/api/review/'+id,json={**body,'state':'submitted'}).raise_for_status();self.admin.post('/api/review/'+id,json=body).raise_for_status();self.assertEqual(next(f for f in self.admin.get('/api/assessment').json()['findings'] if f['id']==id)['review_state'],'closed');self.assertTrue(any(e['action']=='finding_closed' for e in self.admin.get('/api/events').json()));self.admin.post('/api/review/'+id,json={'state':'open','note':'Reset test'}).raise_for_status()
 def test_07_local_coach(self):
  f=self.a['findings'][0];r=self.admin.post('/api/assist',json={'question':'Draft calibration checklist','mode':'draft','finding_id':f['id']}).json();self.assertIn('DRAFT',r['text']);self.assertTrue(r['evidence']);self.assertIn('local',r['provider'])
 def test_08_report(self):
  r=self.admin.get('/api/report');self.assertEqual(r.status_code,200);self.assertIn('Not certification',r.text)
 def test_09_claim_mock(self):
  d={'id':'web-fixture','name':'https://example.invalid','path':'https://example.invalid','status':'indexed','source_type':'website','blocks':[{'location':'web paragraph 1','text':'All gauges are calibrated.'}]};a=build(DATA,date(2026,11,27),[d]);self.assertTrue(any(f['check']=='claims' for f in a['findings']))
 def test_10_external_contract_mock(self):
  import integrations
  with patch.dict(os.environ,{'SPUR_API_KEY':'test-key','SPUR_MODEL':'test-model','AUDITFORGE_ALLOW_AI':'1'}),patch('integrations.httpx.post') as post:
   post.return_value.json.return_value={'choices':[{'message':{'content':'Mock [E1]'}}],'usage':{'total_tokens':3}}
   r=integrations.assist('test',[{'file':'test','location':'row 1','excerpt':'test'}]);self.assertEqual(r['text'],'Mock [E1]');self.assertEqual(r['usage']['total_tokens'],3);self.assertEqual(post.call_args.args[0],'https://ai.spuric.com/v1/chat/completions')
 def test_11_date_reassessment(self):
  future=self.admin.get('/api/assessment',params={'as_of':'2026-12-21'}).json();self.assertGreater(Counter(f['check'] for f in future['findings'])['calibration'],8)
 def test_12_clause_permissions(self):
  self.assertEqual(self.operator.post('/api/clause/7.1.5',json={'state':'reviewed_supported','note':'Test'}).status_code,403);self.assertEqual(self.admin.post('/api/clause/7.1.5',json={'state':'reviewed_supported','note':'Test'}).status_code,409)
 def test_14_binary_import(self):
  from openpyxl import Workbook
  w=Workbook();w.active.append(['ID','Instrument','Last cal','Due','Status']);w.active.append(['AV-CAL-002','Digital caliper 0-300 mm','2026-11-25','2027-11-25','OK']);b=io.BytesIO();w.save(b)
  sha_before=__import__('hashlib').sha256(Path(DATA).read_bytes()).hexdigest();r=self.operator.post('/api/import',json={'name':'review-only-fixture.xlsx','content':base64.b64encode(b.getvalue()).decode()});r.raise_for_status();id=r.json()['id'];a=self.admin.get('/api/assessment').json();self.assertTrue(any(d['id']==id for d in a['documents']));self.assertTrue(any('conflicting records' in f['subject'] for f in a['findings']));self.assertEqual(sha_before,__import__('hashlib').sha256(Path(DATA).read_bytes()).hexdigest());self.assertEqual(self.admin.get('/api/source/'+id).status_code,200)
 def test_15_ai_quote_validation(self):
  import integrations
  d={'id':'fixture','name':'fixture.txt','blocks':[{'location':'line 1','text':'Gauge due 2026-12-20.'}]};raw={'facts':[{'kind':'calibration','subject':'gauge','value':'2026-12-20','block_id':1,'quote':'Gauge due 2026-12-20.'},{'kind':'calibration','subject':'gauge','value':'made up','block_id':1,'quote':'Nonexistent quotation'}]}
  with patch('integrations.chat',return_value={'text':json.dumps(raw),'usage':{},'model':'fixture'}):
   r=integrations.extract_candidates(d);self.assertEqual(len(r['facts']),1);self.assertEqual(r['rejected'],1);self.assertEqual(r['facts'][0]['status'],'requires_review')
 def test_13_csrf(self):
  self.assertEqual(self.admin.post('/api/upload',json={'name':'x','text':'aaaaa'},headers={'Origin':'https://evil.example'}).status_code,403)
if __name__=='__main__':unittest.main()
