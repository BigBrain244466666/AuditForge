"""V3 regression tests against real archive and explicitly synthetic scan fixtures."""
import os, tempfile, unittest, copy, io
from pathlib import Path
from unittest.mock import patch
from fastapi.testclient import TestClient
from test_v2 import fixtures, DAY
from product import case_evidence, grounded_checks, focused_paths, unique_web
from investigation import reconstruct
DATA=os.getenv('AUDITFORGE_DATA')
@unittest.skipUnless(DATA,'Set AUDITFORGE_DATA')
class V3Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import app as mod
        cls.mod=mod;cls.old=mod.STORE;cls.tmp=tempfile.TemporaryDirectory();mod.STORE=Path(cls.tmp.name);mod.cache.clear();mod.assist_cache.clear()
        cls.admin=TestClient(mod.app);cls.client=TestClient(mod.app);cls.guest=TestClient(mod.app)
        for c,role,pw in [(cls.admin,'admin',mod.ADMIN),(cls.client,'client',mod.CLIENT)]:c.post('/api/login',json={'role':role,'password':pw}).raise_for_status()
        for d in fixtures(mod.current()):mod.save('vision',d['id'],d,'test','fixture')
        mod.cache.clear()
    @classmethod
    def tearDownClass(cls):cls.mod.cache.clear();cls.mod.assist_cache.clear();cls.mod.STORE=cls.old;cls.tmp.cleanup()
    def test_primary_evidence_reserved(self):
        q={'question':'Based on complaint CC-26-007, can we prove that inadequate oven temperature caused the powder-coat failure? Compare the production date with the available oven log, evaluate the thermocouple calibration status, and distinguish verified facts from suspected causes.','external':True}
        with patch('app.configured',return_value=True),patch('app.assist',return_value={'text':'Mock answer [E1]','usage':{}}) as ai:
            r=self.admin.post('/api/assist',json=q);r.raise_for_status();b=r.json();names=[e['file'] for e in b['evidence']];self.assertTrue(any('Calibration_Register' in n for n in names));self.assertTrue(any('Traveller_' in n for n in names));self.assertTrue(any('Oven_Log' in n for n in names));checks=b['grounded_checks'];self.assertIn('Cure date outside available log window',[x['title'] for x in checks]);self.assertEqual(len(next(x for x in checks if x['title']=='Measurement validity at production date')['refs']),2);self.assertEqual(ai.call_args.kwargs['observations'],checks)
    def test_incomplete_observation_not_forwarded(self):
        r=reconstruct(self.mod.current(),'CC-26-007',DAY);ev=case_evidence(r,[],limit=1);self.assertFalse(any(x['title']=='Cure date outside available log window' for x in grounded_checks(r,ev)))
    def test_focus_paths(self):
        direct=self.admin.get('/api/focused-paths',params={'id':'CC-26-007'}).json();network=self.admin.get('/api/focused-paths',params={'id':'CC-26-007','mode':'network'}).json();self.assertTrue(direct['paths']);self.assertTrue(all(p['hops']==1 for p in direct['paths']));self.assertGreater(len(network['paths']),len(direct['paths']));self.assertTrue(all(p['path'][0]['evidence'] for p in direct['paths']));self.assertEqual(self.admin.get('/api/focused-paths',params={'id':'supplier:ALU'}).json()['root'],'supplier:ALU');self.assertEqual(self.guest.get('/api/focused-paths',params={'id':'CC-26-007'}).status_code,401)
    def test_pdf(self):
        import pymupdf
        r=self.admin.get('/api/case-pdf',params={'id':'CC-26-007'});r.raise_for_status();self.assertEqual(r.headers['content-type'],'application/pdf');self.assertTrue(r.content.startswith(b'%PDF'));self.assertEqual(self.guest.get('/api/case-pdf',params={'id':'CC-26-007'}).status_code,401)
        with pymupdf.open(stream=r.content,filetype='pdf') as pdf:
            t=' '.join(' '.join(p.get_text().split()) for p in pdf);self.assertIn('37 / 500',t);self.assertIn('Cure date outside available log window',t);self.assertIn('Source index',t);self.assertIn('Reviewer disposition',t)
    def test_private_preview(self):
        from PIL import Image
        a=self.mod.current();d=next(d for d in a['documents'] if 'Traveller_' in d['name'] and d.get('source_type')=='ai_transcription');r=self.admin.get('/api/preview/'+d['id']);r.raise_for_status();im=Image.open(io.BytesIO(r.content));self.assertEqual(im.format,'PNG');self.assertLessEqual(max(im.size),1800);self.assertEqual(self.guest.get('/api/preview/'+d['id']).status_code,401);restricted=next(d for d in a['documents'] if d['status']=='restricted');self.assertEqual(self.admin.get('/api/preview/'+restricted['id']).status_code,404)
        cert=next(d for d in a['documents'] if 'Certificat_ISO9001_Alumarel' in d['name'] and d.get('source_type')=='ai_transcription');self.admin.get('/api/preview/'+cert['id']).raise_for_status();self.assertEqual(self.admin.get('/api/preview/'+cert['id'],params={'page':99}).status_code,404)
    def test_planned_renewal(self):
        r=self.admin.get('/api/case',params={'id':'supplier:ALU'}).json();p=next(x for x in r['events'] if x['kind']=='planned');self.assertTrue(p['date'].startswith('2027-01'));self.assertIn('sorting placeholder',p['note']);self.assertTrue(p['future'])
    def test_website_dedupe_and_claim(self):
        d={'id':'fixture-web','name':'https://avonbrook.fabieworks.com/','path':'https://avonbrook.fabieworks.com/','source_type':'website','status':'indexed','provider':'fixture HTTPS','retrieved_at':'2026-11-27T00:00:00Z','blocks':[{'location':'web paragraph 1','text':'All gauges are calibrated.'}]};e={**d,'id':'fixture-web2','name':d['name']+'index.html','path':d['name']+'index.html'}
        self.assertEqual(len(unique_web([e,d])),1)
        with patch('app.website',return_value=[d,e]):r=self.admin.post('/api/website',json={'use_router':True}).json();self.assertEqual(r['unique_pages'],1);self.assertEqual(r['pages'],2)
        c=self.admin.get('/api/website-claims').json();self.assertEqual(c['pages'],1);self.assertTrue(c['findings']);self.assertEqual(len(self.admin.get('/api/website-history').json()),2)
    def test_benchmark_saved_and_permissions(self):
        p={'case_id':'CC-26-007','manual_seconds':600,'assisted_seconds':120,'hourly_rate':60,'ai_cost':0.1,'notes':'Synthetic unit test only; not a measured result.'};self.assertEqual(self.client.post('/api/benchmark-record',json=p).status_code,403);r=self.admin.post('/api/benchmark-record',json=p);r.raise_for_status();b=r.json();self.assertEqual(b['time_reduction'],80);self.assertEqual(b['manual_cost'],10);self.assertAlmostEqual(b['assisted_cost'],2.1);self.assertEqual(self.admin.get('/api/benchmark-record').json()[0]['notes'],p['notes']);self.assertEqual(self.admin.post('/api/benchmark-record',json={**p,'manual_seconds':0}).status_code,422);r=self.admin.get('/api/case-runtime',params={'id':'CC-26-007'}).json();self.assertGreaterEqual(r['seconds'],0);self.assertIn('excludes',r['notice'])
if __name__=='__main__':unittest.main()
