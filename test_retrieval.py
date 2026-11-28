import os, unittest
from datetime import date
from unittest.mock import patch
from intelligence import build
from retrieval import retrieve
from integrations import assist
DATA=os.getenv('AUDITFORGE_DATA')
@unittest.skipUnless(DATA,'Set AUDITFORGE_DATA')
class RetrievalTests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.a=build(DATA,date(2026,11,27))
  cls.docs=list(cls.a['documents'])
  fixtures={'Certificat_ISO9001_Alumarel.pdf':'TEST FIXTURE: Alumarel ISO 9001 certificate QC-EX-5521','Traveller_J-26-0412.jpg':'TEST FIXTURE: Job J-26-0412 AMB-210 powder coat','Oven_Log_Jun-Jul2026.jpg':'TEST FIXTURE: Oven temperature log TC-01 powder coat'}
  for d in cls.docs:
   if d['name'] in fixtures:
    cls.a['documents'].append({**d,'id':d['id']+'-fixture','name':d['name']+' · AI transcription','status':'vision_extracted','source_type':'ai_transcription','blocks':[{'location':'page 1 · unverified AI transcription','text':fixtures[d['name']]}]})
 def test_alumarel(self):
  ev=retrieve(self.a,"Investigate Alumarel's ISO 9001 certification status. Compare the original certificate, the French renewal postponement letter and the approved supplier register. Identify contradictions and cite each source.")
  self.assertTrue(any('Lettre_renouvellement' in e['file'] for e in ev[:3]));self.assertTrue(any('Certificat_ISO9001_Alumarel' in e['file'] for e in ev[:3]));self.assertTrue(any('ASL row 6'==e['location'] for e in ev[:3]))
 def test_complaint(self):
  ev=retrieve(self.a,'Investigate customer complaint CC-26-007 using the production traveller, oven temperature log, calibration register and investigation records. Identify possible contributing factors and recommend corrective actions.')
  for name in ('Traveller_J-26-0412','Oven_Log_Jun-Jul2026','Calibration_Register','CC-26-007_investigation_notes','Complaint_CC-26-007'):
   self.assertTrue(any(name in e['file'] for e in ev[:8]),name)
  self.assertTrue(any('AV-CAL-008' in e['excerpt'] for e in ev));self.assertTrue(any('running cold' in e['excerpt'] for e in ev));self.assertFalse(any('Insurance' in e['file'] for e in ev))
 def test_native_supplier_rule(self):
  f=next(f for f in self.a['findings'] if f['subject']=='ALU' and f['check']=='supplier');self.assertIn('2026-06-30',f['message']);self.assertTrue(any('Lettre_renouvellement' in e['file'] for e in f['evidence']))
 def test_restricted_and_source_resolution(self):
  docs={d['id']:d for d in self.a['documents']};ev=retrieve(self.a,'HR payroll personal employee restricted DO_NOT_SHARE');self.assertTrue(all(docs[e['doc']]['status']!='restricted' for e in ev));self.assertTrue(all(any(b['location']==e['location'] for b in docs[e['doc']]['blocks']) for e in ev))
 def test_citation_normalization(self):
  with patch('integrations.chat',return_value={'text':'Answer [E#1] [E99]','usage':{}}):
   result=assist('test',[{'file':'test','location':'row 1','excerpt':'test'}]);self.assertIn('[E1]',result['text']);self.assertIn('Citation warning',result['text'])
