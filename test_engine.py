import os, tempfile, unittest, zipfile, io
from datetime import date
from pathlib import Path
from openpyxl import Workbook
from engine import analyze,plan
class Tests(unittest.TestCase):
 def test_renamed_table_and_time(self):
  with tempfile.TemporaryDirectory() as tmp:
   f=Path(tmp)/'test.zip'; w=Workbook();s=w.active;s.append(['ID','Instrument','Due','Status']);s.append(['A','Gauge','2026-12-01','OK']);b=io.BytesIO();w.save(b)
   with zipfile.ZipFile(f,'w') as z:z.writestr('random-name.xlsx',b.getvalue())
   self.assertFalse(analyze(f,date(2026,11,27))['findings'])
   self.assertEqual(len(analyze(f,date(2026,12,2))['findings']),1)
 def test_budget(self):
  fs=[{'check':'calibration'},{'check':'supplier'}];self.assertEqual(plan(fs,0,0)['actions'],[]);p=plan(fs,100,3);self.assertEqual(p['cost'],100);self.assertEqual(p['actions'][0]['key'],'supplier')
 @unittest.skipUnless(os.environ.get('AUDITFORGE_DATA'),'optional dataset integration')
 def test_real_archive(self):
  x=analyze(os.environ['AUDITFORGE_DATA'],date(2026,11,27)); docs={d['id']:d for d in x['documents']};self.assertEqual(len(docs),191);self.assertFalse(x['errors']);self.assertEqual(sum(f['check']=='calibration' for f in x['findings']),8);self.assertEqual(sum(f['check']=='revision' for f in x['findings']),1)
  for f in x['findings']:
   for e in f['evidence']: self.assertTrue(any(b['location']==e['location'] for b in docs[e['doc']]['blocks']))
if __name__=='__main__':unittest.main()
