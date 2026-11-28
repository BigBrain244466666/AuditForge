"""One synthetic image, no company records, no saved state or printed API key."""
import os, io, base64, re
from pathlib import Path
import httpx
from PIL import Image, ImageDraw
from dotenv import load_dotenv
load_dotenv(Path(__file__).resolve().parent/'.env')
model=os.getenv('SPUR_VISION_MODEL','spur-vision')
key=os.getenv('SPUR_VISION_API_KEY') or os.getenv('SPUR_API_KEY')
if not key: raise SystemExit('Set SPUR_API_KEY or SPUR_VISION_API_KEY in .env')
print('Text model:',os.getenv('SPUR_MODEL'))
print('Vision model:',model)
print('Using separate vision key:',bool(os.getenv('SPUR_VISION_API_KEY')))
im=Image.new('RGB',(320,180),'white'); ImageDraw.Draw(im).rectangle((90,30,230,150),fill='red')
buf=io.BytesIO();im.save(buf,format='JPEG');encoded=base64.b64encode(buf.getvalue()).decode()
try:
 r=httpx.post('https://ai.spuric.com/v1/chat/completions',headers={'Authorization':'Bearer '+key},json={'model':model,'messages':[{'role':'user','content':[{'type':'text','text':'What color is the rectangle? Answer in one word.'},{'type':'image_url','image_url':{'url':'data:image/jpeg;base64,'+encoded}}]}],'max_tokens':128},timeout=60)
except httpx.RequestError as e: raise SystemExit('Network or timeout error: '+type(e).__name__) from None
print('HTTP status:',r.status_code)
try: data=r.json()
except ValueError: raise SystemExit('Provider returned a non-JSON response (body omitted).') from None
if not r.is_success:
 err=data.get('error',data.get('detail','No error message provided'))
 if isinstance(err,dict): err=err.get('message') or err.get('code') or 'No error message provided'
 if not isinstance(err,str):err='Structured error; check provider dashboard.'
 for name in ('SPUR_API_KEY','SPUR_VISION_API_KEY','AUDITFORGE_SECRET','AUDITFORGE_ADMIN_PASSWORD','AUDITFORGE_CLIENT_PASSWORD'):
  s=os.getenv(name);err=err.replace(s,'[redacted]') if s else err
 err=err.replace(encoded,'[image omitted]');err=re.sub(r'sk-[A-Za-z0-9_-]+','[redacted]',err);err=re.sub(r'[A-Za-z0-9+/=]{80,}','[payload omitted]',err)
 print('Provider error:',err[:600]);raise SystemExit(1)
choices=data.get('choices') or []
if choices:
 print('Finish reason:',choices[0].get('finish_reason'));print('Answer:',str(choices[0].get('message',{}).get('content'))[:200])
else:print('No choices returned.')
