"""Private regression tests. Scan strings below are synthetic fixtures, not bundled company records."""
import os,unittest,tempfile,hashlib,copy
from datetime import date
from unittest.mock import patch
from intelligence import build
from investigation import reconstruct,cases,trace
from fastapi.testclient import TestClient
DATA=os.getenv('AUDITFORGE_DATA'); DAY=date(2026,11,27)

def fixtures(a):
    # Deliberately minimal transcription shapes modeled after the live user test.
    values={'Traveller_J-26-0412.jpg':'Job No: J-26-0412 Part: AMB-210 | Powder coat | 06/19 | KB | oven 185? | | Ship | 06/29 | BM | |', 'Oven_Log_Jun-Jul2026.jpg':'POWDER-COAT OVEN LOG TC-01 | 06/22 | Load A | 200 | 198 | 10 min | KB | | 06/29 | Load D | 200 | 186 | 10 min | KB |', 'Certificat_ISO9001_Alumarel.pdf':"QC-EX-5521 | Date d'expiration | 2026-06-30 |"}
    out=[]
    for d in a['documents']:
        if d['name'] in values:
            id=hashlib.sha256((d['id']+'1vision').encode()).hexdigest()[:16]
            out.append({'id':id,'name':d['name']+' · AI transcription','path':d['path'],'original_id':d['id'],'status':'vision_extracted','source_type':'ai_transcription','blocks':[{'location':'page 1 · unverified AI transcription','text':values[d['name']]}]})
    return out
@unittest.skipUnless(DATA,'Set AUDITFORGE_DATA')
class TemporalTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.native=build(DATA,DAY);cls.scans=fixtures(cls.native);cls.a=build(DATA,DAY,vision_docs=cls.scans)
    def test_cure_date_and_ship_conflict(self):
        r=reconstruct(self.a,'CC-26-007',DAY);flags={f['title']:f for f in r['flags']};self.assertIn('Cure date outside available log window',flags);self.assertIn('2026-06-19',flags['Cure date outside available log window']['detail']);self.assertIn('2026-06-22',flags['Cure date outside available log window']['detail']);self.assertIn('Measurement validity at production date',flags);self.assertIn('Shipment dates disagree',flags);self.assertIn('Uncertain process reading',flags);self.assertEqual(r['facts'][0]['value'],'37 / 500');self.assertIn('7.4%',r['facts'][0]['detail'])
    def test_no_scan_no_invented_date(self):
        r=reconstruct(self.native,'CC-26-007',DAY);self.assertIn('Production date not resolved',[f['title'] for f in r['flags']]);self.assertFalse(any(e['kind']=='scan' for e in r['events']))
    def test_dates_change_with_records(self):
        a=copy.deepcopy(self.a);d=next(d for d in a['documents'] if d.get('source_type')=='ai_transcription' and 'Traveller_' in d['name']);d['blocks'][0]['text']=d['blocks'][0]['text'].replace('06/19','06/22').replace('06/29','06/30').replace('185?','200');r=reconstruct(a,'CC-26-007',DAY);self.assertNotIn('Cure date outside available log window',[f['title'] for f in r['flags']]);self.assertNotIn('Shipment dates disagree',[f['title'] for f in r['flags']]);self.assertNotIn('Uncertain process reading',[f['title'] for f in r['flags']])
    def test_source_refs(self):
        docs={d['id']:d for d in self.a['documents']}
        for case in cases(self.a):
            r=reconstruct(self.a,case['id'],DAY)
            for item in r['events']+r['flags']+r['facts']:
                for e in item['evidence']:self.assertTrue(any(b['location']==e['location'] and e['excerpt'] in b['text'] for b in docs[e['doc']]['blocks']))
    def test_supplier_and_paths(self):
        r=reconstruct(self.a,'supplier:ALU',DAY);self.assertIn('Certification status mismatch',[f['title'] for f in r['flags']]);self.assertTrue(any(e['date']=='2026-06-30' for e in r['events']));paths=trace(self.a['graph'],'AV-CAL-008',3);p=next(x for x in paths if x['target']=='CC-26-007');self.assertEqual(p['hops'],1);self.assertTrue(p['path'][0]['evidence']);self.assertIn('possible',p['path'][0]['confidence'])
    def test_temporal_findings_integrate(self):
        fs=[f for f in self.a['findings'] if f.get('case_id')=='CC-26-007'];self.assertEqual(len(fs),2);self.assertTrue(all(f['status']=='requires_review' for f in fs));self.assertTrue(any(f['id'] in c['findings'] for f in fs for c in self.a['clauses'] if c['clause']=='8.5'));self.assertTrue(all(f.get('case_id') is None for f in self.native['findings']))
    def test_scan_links(self):
        self.assertTrue(any(e['relation']=='traveller_identifies_product' and 'unverified' in e['confidence'] for e in self.a['graph']['edges']))
@unittest.skipUnless(DATA,'Set AUDITFORGE_DATA')
class V2API(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import app as mod
        cls.mod=mod;cls.old=mod.STORE;cls.tmp=tempfile.TemporaryDirectory();from pathlib import Path
        mod.STORE=Path(cls.tmp.name);mod.cache.clear();mod.assist_cache.clear();cls.admin=TestClient(mod.app);cls.client=TestClient(mod.app);cls.guest=TestClient(mod.app)
        cls.admin.post('/api/login',json={'role':'admin','password':mod.ADMIN}).raise_for_status();cls.client.post('/api/login',json={'role':'client','password':mod.CLIENT}).raise_for_status()
        for d in fixtures(mod.current()):mod.save('vision',d['id'],d,'test','test_fixture')
        mod.cache.clear()
    @classmethod
    def tearDownClass(cls):cls.mod.cache.clear();cls.mod.assist_cache.clear();cls.mod.STORE=cls.old;cls.tmp.cleanup()
    def test_case_and_compare(self):
        self.assertEqual(self.guest.get('/api/case',params={'id':'CC-26-007'}).status_code,401);self.assertEqual(self.admin.get('/api/case',params={'id':'fake'}).status_code,404);self.assertEqual(self.admin.get('/api/trace',params={'id':'fake'}).status_code,404)
        before=self.admin.get('/api/assessment').json();r=self.admin.post('/api/compare',json={'scenarios':[{'name':'zero','budget':0,'hours':0},{'name':'target','budget':1500,'hours':40}]}).json();self.assertEqual(r['scenarios'][0]['addressed'],0);self.assertGreater(r['scenarios'][1]['addressed'],0);self.assertLessEqual(r['scenarios'][1]['cost'],1500);self.assertLessEqual(r['scenarios'][1]['hours'],40);self.assertEqual(r['scenarios'][1]['remaining']+r['scenarios'][1]['addressed'],r['active_findings']);after=self.admin.get('/api/assessment').json();self.assertEqual(before['findings'],after['findings'])
    def test_scan_review_permissions_and_exclusion(self):
        d=next(d for d in self.mod.current()['documents'] if 'Traveller_' in d['name'] and d.get('source_type')=='ai_transcription');id=d['id'];p={'state':'verified','note':'Synthetic test only; compared original fixture.'}
        self.assertEqual(self.client.post('/api/scan-review/'+id,json=p).status_code,403);self.admin.post('/api/scan-review/'+id,json=p).raise_for_status();self.assertEqual(self.admin.get('/api/evidence/'+id).json()['scan_review']['state'],'verified');self.admin.post('/api/scan-review/'+id,json={**p,'state':'rejected'}).raise_for_status();r=self.admin.get('/api/case',params={'id':'CC-26-007'}).json();self.assertFalse(any(e['label']=='Powder coating recorded' for e in r['events']));self.assertEqual(self.admin.get('/api/evidence/'+id).json()['scan_review']['state'],'rejected');self.admin.post('/api/scan-review/'+id,json={**p,'state':'unverified'}).raise_for_status()
    def test_cache_and_context(self):
        self.mod.assist_cache.clear();q={'question':'Investigate CC-26-007 using production traveller, oven log and calibration register','external':True}
        with patch('app.configured',return_value=True),patch('app.assist',return_value={'text':'Mock [E1]','usage':{'total_tokens':5}}) as ai:
            r=self.admin.post('/api/assist',json=q);r.raise_for_status();self.assertFalse(r.json()['cached']);self.assertTrue(ai.call_args.kwargs['observations']);r=self.admin.post('/api/assist',json=q);self.assertTrue(r.json()['cached']);self.assertEqual(ai.call_count,1)
    def test_rehearsal(self):
        f=self.mod.current()['findings'][0];r=self.admin.post('/api/rehearsal',json={'finding_id':f['id']}).json();id=r['id'];p={'answer':'We always calibrate all gauges.','evidence_ids':[]};self.assertEqual(self.client.post('/api/rehearsal/'+id,json=p).status_code,404);r=self.admin.post('/api/rehearsal/'+id,json=p).json();self.assertTrue(any('absolute claim' in t for t in r['turns'][0]['feedback']));self.assertTrue(any('No eligible' in t for t in r['turns'][0]['feedback']));self.admin.post('/api/rehearsal/'+id,json={**p,'evidence_ids':[f['evidence'][0]['doc']]}).raise_for_status();r=self.admin.post('/api/rehearsal/'+id,json=p).json();self.assertEqual(r['status'],'complete');self.assertEqual(self.admin.post('/api/rehearsal/'+id,json=p).status_code,409);self.assertTrue(any(x['id']==id for x in self.admin.get('/api/rehearsal').json()));self.assertFalse(any(x['id']==id for x in self.client.get('/api/rehearsal').json()))
    def test_case_export(self):
        r=self.admin.get('/api/case-report',params={'id':'CC-26-007'});self.assertEqual(r.status_code,200);self.assertIn('Cure date outside available log window',r.text);self.assertEqual(self.guest.get('/api/case-report',params={'id':'CC-26-007'}).status_code,401)
    def test_rejected_scan_reopens_review(self):
        d=next(d for d in self.mod.current()['documents'] if 'Traveller_' in d['name'] and d.get('source_type')=='ai_transcription');id=d['id'];f=self.mod.current()['findings'][0];payload={'state':'verified','note':'Synthetic test: comparison completed.'};self.admin.post('/api/scan-review/'+id,json=payload).raise_for_status();body={'state':'submitted','note':'Synthetic test only','evidence_id':id};self.admin.post('/api/review/'+f['id'],json=body).raise_for_status();self.admin.post('/api/review/'+f['id'],json={**body,'state':'closed'}).raise_for_status();self.admin.post('/api/scan-review/'+id,json={**payload,'state':'rejected'}).raise_for_status();a=self.admin.get('/api/assessment').json();self.assertEqual(next(x for x in a['findings'] if x['id']==f['id'])['review_state'],'open');self.admin.post('/api/review/'+f['id'],json={'state':'open','note':'Test reset'}).raise_for_status();self.admin.post('/api/scan-review/'+id,json={**payload,'state':'unverified'}).raise_for_status()
    def test_web_router_fallback_contract(self):
        import types,sys,httpx
        from integrations import website
        class Router:
            def __enter__(self):return self
            def __exit__(self,*args):pass
            def extract(self,urls,timeout):return {'provider':'fixture','documents':[{'url':urls[0],'content':'All gauges are calibrated.'}]}
        with patch.dict(sys.modules,{'web_router':types.SimpleNamespace(WebRouter=Router)}),patch('integrations.httpx.Client') as h:
            h.return_value.__enter__.return_value.get.side_effect=httpx.ConnectError('fixture offline');docs=website(True);self.assertEqual(docs[0]['provider'],'WebRouter / fixture');self.assertEqual(docs[0]['blocks'][0]['text'],'All gauges are calibrated.')
    def test_fallback(self):
        from integrations import assist
        with patch.dict(os.environ,{'SPUR_MODEL':'primary','SPUR_FALLBACK_MODEL':'fallback'}),patch('integrations.chat',side_effect=[ValueError('Spur timed out for primary'),{'text':'Answer [E1]','usage':{}}]) as c:
            r=assist('test',[{'file':'test','location':'test','excerpt':'test'}]);self.assertTrue(r['fallback_used']);self.assertEqual(c.call_args.kwargs['model'],'fallback')
if __name__=='__main__':unittest.main()
