"""Regression tests for v3.1, with controlled HTTP and scan fixtures."""
import os, tempfile, unittest
from pathlib import Path
from unittest.mock import patch
import httpx
from integrations import website, WebsiteUnavailable, normalize_citations, assist
from product import case_conclusion
from fastapi.testclient import TestClient

class FixTests(unittest.TestCase):
    def test_grouped_citations(self):
        self.assertEqual(normalize_citations('Claim [E#1, E2; E3]. [E4]'), 'Claim [E1] [E2] [E3]. [E4]')
    def test_prompt_uses_recorded_status(self):
        with patch('integrations.chat',return_value={'text':'Verify [E1, E2]','usage':{}}) as call:
            r=assist('Test',[{'file':'register','location':'row 1','excerpt':'OVERDUE'},{'file':'scan','location':'unverified AI transcription','excerpt':'candidate'}],observations=[{'title':'check','detail':'Register status: OVERDUE','refs':['E1']}]);self.assertIn('report that recorded status',call.call_args.args[0][0]['content']);self.assertIn('[E1] [E2]',r['text'])
    def test_direct_retry_and_known_pages(self):
        def get(url):
            if url.endswith('/') and not getattr(get,'retried',False):
                get.retried=True;raise httpx.ConnectError('fixture')
            return httpx.Response(200,request=httpx.Request('GET',url),headers={'Content-Type':'text/html'},text='<html><body><p>Sample public claim</p></body></html>')
        with patch('integrations.httpx.Client') as cl:
            cl.return_value.__enter__.return_value.get.side_effect=get
            result=website(False);self.assertEqual(len(result),9);self.assertTrue(any('ConnectError' in d for d in result.diagnostics))
    def test_diagnostic_no_external_redirect(self):
        def get(url):return httpx.Response(302,headers={'location':'https://not-allowed.invalid/'},request=httpx.Request('GET',url))
        with patch('integrations.httpx.Client') as cl:
            fn=cl.return_value.__enter__.return_value.get;fn.side_effect=get
            with self.assertRaises(WebsiteUnavailable) as error:website(False)
            self.assertIn('Unsafe redirect',str(error.exception));self.assertTrue(all(c.args[0].startswith('https://avonbrook.fabieworks.com/') for c in fn.call_args_list))

@unittest.skipUnless(os.getenv('AUDITFORGE_DATA'),'Set AUDITFORGE_DATA')
class ArchiveTests(unittest.TestCase):
    def setUp(self):
        import app as m
        self.m=m;self.old=m.STORE;self.tmp=tempfile.TemporaryDirectory();m.STORE=Path(self.tmp.name);m.cache.clear();m.assist_cache.clear();self.c=TestClient(m.app);self.c.post('/api/login',json={'role':'admin','password':m.ADMIN}).raise_for_status()
    def tearDown(self):self.m.STORE=self.old;self.m.cache.clear();self.m.assist_cache.clear();self.tmp.cleanup()
    def test_failed_refresh_retains_previous_evidence(self):
        d={'id':'web-test','name':'https://avonbrook.fabieworks.com/quality.html','path':'https://avonbrook.fabieworks.com/quality.html','source_type':'website','status':'indexed','provider':'fixture','retrieved_at':'2026-11-27T00:00:00Z','blocks':[{'location':'web paragraph 1','text':'All gauges are calibrated.'}]}
        with patch('app.website',return_value=[d]):self.c.post('/api/website',json={}).raise_for_status()
        with patch('app.website',side_effect=WebsiteUnavailable(['/: HTTPS ConnectError'])):self.assertEqual(self.c.post('/api/website',json={}).status_code,502)
        r=self.c.get('/api/website-claims').json();self.assertEqual(r['pages'],1);self.assertEqual(r['last_refresh']['state'],'failed');self.assertEqual(r['latest_snapshot'],d['retrieved_at']);self.assertTrue(r['findings'])
    def test_case_conclusion_and_register_status(self):
        from test_v2 import fixtures
        for d in fixtures(self.m.current()):self.m.save('vision',d['id'],d,'test','fixture')
        self.m.cache.clear();r=self.c.get('/api/case',params={'id':'CC-26-007'}).json();self.assertIn('Register status: OVERDUE',next(f['detail'] for f in r['flags'] if f['title']=='Measurement validity at production date'));self.assertIn('not established a proven root cause',case_conclusion(r)['detail'])
        with patch('app.configured',return_value=True),patch('app.assist',return_value={'text':'Mock advice [E1]','usage':{}}):
            response=self.c.post('/api/assist',json={'question':'Investigate CC-26-007','external':True});response.raise_for_status();self.assertTrue(response.json()['case_conclusion'])
    def test_report_heading_not_orphaned(self):
        import pymupdf
        from test_v2 import fixtures
        for d in fixtures(self.m.current()):self.m.save('vision',d['id'],d,'test','fixture')
        self.m.cache.clear();r=self.c.get('/api/case-pdf',params={'id':'CC-26-007'});r.raise_for_status()
        with pymupdf.open(stream=r.content,filetype='pdf') as pdf:
            texts=[p.get_text() for p in pdf];page=next(t for t in texts if 'Direct evidence relationships' in t);self.assertIn('NCR-26-014 / recorded against',page)
            self.assertEqual(len(pdf),3)
            for i,p in enumerate(pdf):p.get_pixmap(matrix=pymupdf.Matrix(1.2,1.2)).save('/tmp/af31-pdf-'+str(i+1)+'.png')
if __name__=='__main__':unittest.main()
