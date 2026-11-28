"""Offline checks against the private archive. No API calls."""
import os, sys, io, base64, unittest, zipfile
from unittest.mock import patch
from pathlib import Path
from PIL import Image
import integrations as v
from engine import extract
DATA=Path(os.getenv('AUDITFORGE_DATA','data/fabieworks.zip'))
ENV={'SPUR_API_KEY':'dummy-text','SPUR_MODEL':'spur-chat-large','SPUR_VISION_API_KEY':'dummy-vision','SPUR_VISION_MODEL':'spur-vision','AUDITFORGE_ALLOW_AI':'1'}
class TestVision(unittest.TestCase):
    def test_all_candidates(self):
        docs,_,_=extract(DATA)
        jobs=[(d,p) for d in docs if d['status']=='vision_needed' for p in d.get('vision_pages') or [1]]
        self.assertTrue(jobs)
        sizes=[]
        def fake(messages,model,max_tokens):
            url=messages[0]['content'][1]['image_url']['url']; data=base64.b64decode(url.split(',',1)[1]); self.assertLessEqual(len(data),85000)
            with Image.open(io.BytesIO(data)) as im: self.assertEqual(im.format,'JPEG'); im.verify()
            sizes.append(len(data));return {'text':'MOCK','usage':{},'model':model}
        with patch.dict(os.environ,ENV),patch.object(v,'chat',side_effect=fake):
            for d,p in jobs: v.vision(DATA,d,p)
        print(f'Encoded {len(sizes)} real image/page candidates; maximum JPEG {max(sizes)} bytes.')
    def test_400_retry(self):
        docs,_,_=extract(DATA);d=next(d for d in docs if d['status']=='vision_needed')
        sizes=[]
        def fake(messages,model,max_tokens):
            data=base64.b64decode(messages[0]['content'][1]['image_url']['url'].split(',',1)[1]);sizes.append(len(data))
            if len(sizes)<3:raise ValueError('Spur HTTP 400 for spur-vision.')
            return {'text':'MOCK','usage':{},'model':model}
        with patch.dict(os.environ,ENV),patch.object(v,'chat',side_effect=fake): r=v.vision(DATA,d)
        self.assertEqual(len(sizes),3);self.assertLessEqual(sizes[1],45000);self.assertLessEqual(sizes[2],22000);self.assertEqual(r['image_metadata']['size_limit'],22000)
    def test_restricted(self):
        with patch.dict(os.environ,ENV),patch.object(v,'chat') as mock:
            with self.assertRaisesRegex(ValueError,'Restricted'):v.vision(DATA,{'status':'restricted','path':'DO_NOT_SHARE','name':'x'})
            mock.assert_not_called()
if __name__=='__main__': unittest.main()
