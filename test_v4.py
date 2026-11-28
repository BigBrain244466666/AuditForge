"""Tests with independently named synthetic records; no sponsor evidence required."""
import tempfile,unittest,os,base64,io,zipfile
from pathlib import Path
from datetime import date
from fastapi.testclient import TestClient
from intelligence import build
from continuous import snapshot,changes
from synthetic_demo import create
from docx import Document
from investigation import cases,reconstruct
DAY=date(2026,11,27)

class Portable(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp=tempfile.TemporaryDirectory();cls.path=Path(cls.tmp.name)/'synthetic.zip';create(cls.path);cls.a=build(cls.path,DAY)
    @classmethod
    def tearDownClass(cls):cls.tmp.cleanup()
    def test_new_company_without_known_ids(self):
        fs=self.a['findings'];self.assertTrue(any('ASSEMBLY-X7 / Approved revision / release / conflicting assertions'==f['subject'] for f in fs));self.assertTrue(any('PRESS-X2 / Maintenance due' in f['subject'] for f in fs));self.assertFalse(any('METER-Z9' in f['subject'] for f in fs));self.assertTrue(any(n['id']=='record:ASSEMBLY-X7' for n in self.a['graph']['nodes']))
    def test_event_ledger(self):
        r=reconstruct(self.a,'ledger:INCIDENT-NEW',DAY);self.assertEqual(len(r['events']),5);self.assertEqual(len(r['flags']),2);self.assertTrue(any('matching coverage' in f['detail'] for f in r['flags']));self.assertTrue(any('dates disagree' in f['detail'] for f in r['flags']))
    def test_scope_and_future_filter(self):
        a=build(self.path,date(2026,5,1));self.assertFalse(any('ASSEMBLY-X7' in f['subject'] for f in a['findings']));self.assertFalse(any('INCIDENT-NEW' in f['subject'] for f in a['findings']));self.assertFalse(any('plant-west' in x['subject'] for x in a['deadlines']))
    def test_deadline_transition(self):
        a=build(self.path,date(2026,12,2));self.assertTrue(any('METER-Z9' in f['subject'] for f in a['findings']));before=snapshot(self.a,[{**f,'review_state':'open'} for f in self.a['findings']]);after=snapshot(a,[{**f,'review_state':'open'} for f in a['findings']]);diff=changes(before,after);self.assertTrue(any(x['kind']=='added' and 'METER-Z9' in x['subject'] for x in diff));self.assertTrue(any(x['category']=='deadlines' and x['after']['state']=='overdue' for x in diff if x['after']))
    def test_stable_fingerprint(self):
        from intelligence import fingerprint,legacy_fingerprint
        a={"message":"Gauge due 2026-01-01; 10 days overdue.","evidence":[{"doc":"a","location":"r","excerpt":"same"}]}
        b={**a,"message":"Gauge due 2026-01-01; 11 days overdue."}
        self.assertEqual(fingerprint(a),fingerprint(b));self.assertNotEqual(legacy_fingerprint(a),legacy_fingerprint(b));self.assertNotEqual(fingerprint(a),fingerprint({**b,"evidence":[{"doc":"a","location":"r","excerpt":"changed"}]}))
    def test_source_locations(self):
        docs={d['id']:d for d in self.a['documents']};self.assertFalse(self.a['errors'])
        for c in cases(self.a):
            r=reconstruct(self.a,c['id'],DAY)
            for x in r['events']+r['flags']+r['facts']:
                for e in x['evidence']:self.assertTrue(any(b['location']==e['location'] and e['excerpt'] in b['text'] for b in docs[e['doc']]['blocks']))

class Api(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import app as m
        cls.m=m;cls.old=(m.DATA,m.STORE);cls.tmp=tempfile.TemporaryDirectory();cls.path=Path(cls.tmp.name)/'synthetic.zip';create(cls.path);m.DATA=cls.path;m.STORE=Path(cls.tmp.name)/'state';m.STORE.mkdir();m.cache.clear();m.assist_cache.clear();cls.admin=TestClient(m.app);cls.client=TestClient(m.app);cls.guest=TestClient(m.app)
        for c,role,pw in [(cls.admin,'admin',m.ADMIN),(cls.client,'client',m.CLIENT)]:c.post('/api/login',json={'role':role,'password':pw}).raise_for_status()
    @classmethod
    def tearDownClass(cls):cls.m.DATA,cls.m.STORE=cls.old;cls.m.cache.clear();cls.m.assist_cache.clear();cls.tmp.cleanup()
    def test_01_checkpoint_import_date_and_permissions(self):
        self.assertEqual(self.guest.get('/api/monitor').status_code,401);self.assertEqual(self.client.post('/api/monitor',json={}).status_code,403);self.assertTrue(self.admin.post('/api/monitor',json={}).json()['initial']);self.assertFalse(self.admin.get('/api/monitor').json()['changes']);r=self.admin.get('/api/monitor',params={'as_of':'2026-12-02'}).json();self.assertTrue(any('METER-Z9' in x['subject'] for x in r['changes']));self.admin.post('/api/monitor',json={'as_of':'2026-12-02'}).raise_for_status();self.assertEqual(self.admin.post('/api/monitor',json={'as_of':'2026-11-27'}).status_code,409);self.assertEqual(len(self.admin.get('/api/monitor-history').json()),2)
    def test_02_import_real_records_and_new_conflict(self):
        b=b'Entity ID,Field,Value,Scope,Effective from,Effective to\nPRESS-X2,maintenancedue,2027-01-01,plant-east,2026-11-01,\n';r=self.client.post('/api/import',json={'name':'fixture.csv','content':base64.b64encode(b).decode()});r.raise_for_status();a=self.admin.get('/api/assessment').json();self.assertTrue(any('PRESS-X2' in f['subject'] and 'conflicting assertions' in f['subject'] for f in a['findings']));r=self.admin.get('/api/monitor',params={'as_of':'2026-12-02'}).json();self.assertTrue(any(x['category']=='documents' and x['kind']=='added' for x in r['changes']));self.assertEqual(self.admin.get('/api/record-template').status_code,200);self.assertEqual(self.admin.get('/api/event-template').status_code,200)
    def test_03_general_case_and_docx(self):
        a=self.admin.get('/api/assessment').json();f=next(f for f in a['findings'] if 'ASSEMBLY-X7' in f['subject']);cid='finding:'+f['id'];r=self.admin.get('/api/case',params={'id':cid});r.raise_for_status();self.assertTrue(r.json()['flags']);self.assertTrue(self.admin.get('/api/focused-paths',params={'id':cid}).json()['paths']);self.admin.get('/api/case-pdf',params={'id':cid}).raise_for_status();url='/api/preparation/'+f['id'];p={'owner':'Test operator','due':'2026-12-15','stage':'investigating','plan':'Synthetic investigation only.'};self.assertEqual(self.guest.post(url,json=p).status_code,401);self.assertEqual(self.client.post(url,json={**p,'owner':''}).status_code,400);s=self.client.post(url,json=p);s.raise_for_status();self.assertEqual(s.json()['revision'],1);self.assertEqual(self.client.post(url,json=p).status_code,409);self.assertEqual(self.client.post(url,json={**p,'expected_revision':1,'stage':'effectiveness_review'}).status_code,400);doc=self.admin.get(url+'/docx');doc.raise_for_status();text='\n'.join(p.text for p in Document(io.BytesIO(doc.content)).paragraphs);self.assertIn('DRAFT',text);self.assertIn('ASSEMBLY-X7',text);self.assertIn('Test operator',text);self.assertEqual(next(x for x in self.admin.get('/api/preparation').json() if x['finding']['id']==f['id'])['finding']['review_state'],'open');self.assertTrue(self.admin.get('/api/preparation',params={'as_of':'2026-12-02'}).json())
    def test_04_comparison_and_role_checks(self):
        c='ledger:INCIDENT-NEW';rub=self.admin.get('/api/comparison-rubric',params={'id':c}).json();self.assertEqual(len(rub['items']),6);runs=[{'method':m,'participant':str(i),'seconds':120*(3-i),'ai_cost':0,'correct_items':[0,1],'notes':'Synthetic test only'} for i,m in enumerate(('manual','gpt','auditforge'))];p={'case_id':c,'hourly_rate':60,'protocol':'Synthetic software validation, not measured labour.', 'runs':runs};self.assertEqual(self.client.post('/api/fair-benchmark',json=p).status_code,403);r=self.admin.post('/api/fair-benchmark',json=p);r.raise_for_status();self.assertEqual(r.json()['runs'][0]['cost'],6);self.assertEqual(r.json()['runs'][0]['score'],2);self.assertFalse(r.json()['repeat_participant']);self.assertEqual(len(self.admin.get('/api/fair-benchmark').json()),1);runs[0]['correct_items']=[99];self.assertEqual(self.admin.post('/api/fair-benchmark',json=p).status_code,400)
    def test_05_changed_closure_evidence_reopens(self):
        f=next(f for f in self.admin.get('/api/assessment').json()['findings'] if 'ASSEMBLY-X7' in f['subject']);fid=f['id'];d=self.client.post('/api/upload',json={'name':'synthetic-correction.txt','text':'Synthetic closure test. This is not real evidence.'}).json()['id'];payload={'state':'submitted','note':'Synthetic test only','evidence_id':d};self.client.post('/api/review/'+fid,json=payload).raise_for_status();self.admin.post('/api/review/'+fid,json={**payload,'state':'closed'}).raise_for_status();self.assertEqual(next(x for x in self.admin.get('/api/assessment').json()['findings'] if x['id']==fid)['review_state'],'closed');doc=self.m.get('upload')[d];doc['blocks'][0]['text']='Changed synthetic closure record.';self.m.save('upload',d,doc,'test','fixture');self.m.cache.clear();self.assertEqual(next(x for x in self.admin.get('/api/assessment').json()['findings'] if x['id']==fid)['review_state'],'open')
if __name__=='__main__':unittest.main()
