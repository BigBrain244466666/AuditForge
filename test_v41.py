"""Independent lifecycle and workspace isolation regressions."""
import base64,tempfile,unittest
from pathlib import Path
from fastapi.testclient import TestClient
from synthetic_demo import create

class Lifecycle(unittest.TestCase):
 def setUp(self):
  import app as m
  self.m=m;self.old=(m.DATA,m.STORE);self.tmp=tempfile.TemporaryDirectory();p=Path(self.tmp.name);m.DATA=p/'synthetic.zip';create(m.DATA);m.STORE=p/'state';m.STORE.mkdir();m.cache.clear();self.admin=TestClient(m.app);self.operator=TestClient(m.app);self.guest=TestClient(m.app)
  for c,role,pw in [(self.admin,'admin',m.ADMIN),(self.operator,'client',m.CLIENT)]:c.post('/api/login',json={'role':role,'password':pw}).raise_for_status()
  self.workspace=self.admin.get('/api/session').json()['workspace']
 def tearDown(self):
  for c in (self.admin,self.operator,self.guest):c.close()
  self.m.DATA,self.m.STORE=self.old;self.m.cache.clear();self.tmp.cleanup()
 def upload(self,name='correction.txt',text='Synthetic record for lifecycle verification.'):
  r=self.operator.post('/api/upload',json={'name':name,'text':text,'workspace':self.workspace});r.raise_for_status();return r.json()['id']
 def edit(self,id,action,revision=0,**kwargs):
  return self.admin.post('/api/evidence-lifecycle/'+id,json={'action':action,'reason':'Synthetic lifecycle test reason.','expected_revision':revision,'workspace':self.workspace,**kwargs})
 def assessment(self):return self.admin.get('/api/assessment').json()
 def test_binary_archive_restore_checkpoint(self):
  self.admin.post('/api/monitor',json={}).raise_for_status();b=b'Entity ID,Field,Value,Scope,Effective from,Effective to\nPRESS-X2,maintenancedue,2027-01-01,plant-east,2026-11-01,\n';p={'name':'synthetic-maintenance.csv','content':base64.b64encode(b).decode()};r=self.operator.post('/api/import',json=p);r.raise_for_status();id=r.json()['id'];self.assertTrue(any('PRESS-X2' in f['subject'] and 'conflicting assertions' in f['subject'] for f in self.assessment()['findings']));self.admin.post('/api/monitor',json={}).raise_for_status()
  self.edit(id,'archive').raise_for_status();a=self.assessment();self.assertFalse(any('PRESS-X2' in f['subject'] and 'conflicting assertions' in f['subject'] for f in a['findings']));self.assertTrue(any('PRESS-X2' in f['subject'] and 'Maintenance due' in f['subject'] for f in a['findings']));self.assertEqual(self.admin.get('/api/evidence/'+id).status_code,404);self.assertEqual(self.admin.get('/api/source/'+id).status_code,404);self.assertEqual(self.admin.get('/api/evidence-lifecycle/'+id+'/original').content,b);self.assertEqual(self.operator.get('/api/evidence-lifecycle/'+id+'/original').status_code,403);self.assertEqual(self.operator.post('/api/import',json=p).status_code,409);self.assertTrue(any(x['id']==id and x['kind']=='removed' for x in self.admin.get('/api/monitor').json()['changes']));self.m.cache.clear();self.assertFalse(any(d['id']==id for d in self.assessment()['documents']));self.assertEqual(self.edit(id,'restore',0).status_code,409);self.edit(id,'restore',1).raise_for_status();self.assertTrue(any(d['id']==id for d in self.assessment()['documents']));self.assertEqual(len(self.admin.get('/api/evidence-lifecycle').json()['history']),2)
 def test_archived_text_closure_never_revives(self):
  f=next(f for f in self.assessment()['findings'] if 'ASSEMBLY-X7' in f['subject']);id=self.upload();body={'state':'submitted','note':'Simulated evidence submitted.','evidence_id':id};self.operator.post('/api/review/'+f['id'],json=body).raise_for_status();self.admin.post('/api/review/'+f['id'],json={**body,'state':'closed'}).raise_for_status();self.edit(id,'archive').raise_for_status();self.assertEqual(next(x for x in self.assessment()['findings'] if x['id']==f['id'])['review_state'],'open');self.edit(id,'restore',1).raise_for_status();self.assertEqual(next(x for x in self.assessment()['findings'] if x['id']==f['id'])['review_state'],'open');self.assertEqual(self.admin.post('/api/review/'+f['id'],json={**body,'state':'closed'}).status_code,409);events=self.admin.get('/api/events').json();self.assertTrue(any(e['action']=='review_invalidated' and 'ASSEMBLY-X7' in e['target_label'] for e in events));self.assertTrue(any(e['action']=='evidence_archive' and e['target_label']=='correction.txt' for e in events))
 def test_supersede(self):
  old=self.upload('v1.txt');new=self.upload('v2.txt','Synthetic replacement for review.');self.assertEqual(self.edit(old,'supersede',replacement_id=old).status_code,400);self.edit(old,'supersede',replacement_id=new).raise_for_status();a=self.assessment();self.assertFalse(any(d['id']==old for d in a['documents']));self.assertTrue(any(d['id']==new for d in a['documents']));r=self.admin.get('/api/evidence-lifecycle').json();self.assertEqual(next(x for x in r['records'] if x['id']==old)['replacement_id'],new);self.assertEqual(r['history'][0]['replacement_name'],'v2.txt');self.edit(old,'restore',1).raise_for_status();self.assertTrue(any(d['id']==old for d in self.assessment()['documents']))
 def test_permissions_and_workspace(self):
  id=self.upload();p={'action':'archive','reason':'Synthetic reviewer permission check.'};self.assertEqual(self.operator.post('/api/evidence-lifecycle/'+id,json=p).status_code,403);self.assertEqual(self.guest.get('/api/evidence-lifecycle').status_code,401);self.assertEqual(self.operator.get('/api/evidence-lifecycle').status_code,403);base=next(d['id'] for d in self.assessment()['documents'] if d['id']!=id);self.assertEqual(self.edit(base,'archive').status_code,404);self.assertEqual(self.edit(id,'archive',workspace='wrong').status_code,409);self.assertEqual(self.operator.post('/api/upload',json={'name':'wrong.txt','text':'Incorrect workspace test.','workspace':'wrong'}).status_code,409)
 def test_session_scope(self):
  m=self.m;token=m.token('admin');old_cookie=m.cookie_name();old_store=m.STORE
  try:
   m.STORE=old_store.parent/'other';m.STORE.mkdir();m.cache.clear();self.assertNotEqual(old_cookie,m.cookie_name());self.assertIsNone(self.admin.get('/api/session').json()['role']);self.guest.cookies.set(m.cookie_name(),token);self.assertIsNone(self.guest.get('/api/session').json()['role'])
  finally:m.STORE=old_store;m.cache.clear()
  self.assertEqual(self.admin.get('/api/session').json()['role'],'admin')
 def test_maintenance_pdf_dates(self):
  f=next(x for x in self.assessment()['findings'] if 'PRESS-X2 / Maintenance due' in x['subject']);r=self.admin.get('/api/case',params={'id':'finding:'+f['id']}).json();self.assertEqual(r['title'],f['subject']);self.assertIn('service records',r['actions'][0]);self.assertEqual(sum(e['date']=='2026-10-01' for e in r['events']),1)
  import pymupdf
  pdf=self.admin.get('/api/case-pdf',params={'id':'finding:'+f['id']});pdf.raise_for_status()
  with pymupdf.open(stream=pdf.content,filetype='pdf') as d:self.assertIn('PRESS-X2',d[0].get_text());self.assertNotIn('finding:'+f['id'],d[0].get_text())
