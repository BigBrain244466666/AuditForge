"""Batch vision job. Dry-run by default. No credentials or records are bundled."""
import argparse, hashlib, json, os
import httpx
from app import current,effective_data,get,save,cache,lock
from integrations import configured,vision,utc
p=argparse.ArgumentParser();p.add_argument('--limit',type=int,default=5);p.add_argument('--execute',action='store_true');args=p.parse_args()
if not 1<=args.limit<=150:p.error('--limit must be 1..150')
if args.execute and not configured():p.error('Configure Spur and approve external processing in .env first.')
if args.execute and not os.getenv('SPUR_VISION_MODEL','').strip():p.error('SPUR_VISION_MODEL is missing. Set SPUR_VISION_MODEL=spur-vision in the project .env file.')
if args.execute:
 print('Text model:', os.getenv('SPUR_MODEL'))
 print('Vision model:', os.getenv('SPUR_VISION_MODEL'))
 print('API key present:', bool(os.getenv('SPUR_API_KEY')))
 print('Using separate vision key:',bool(os.getenv('SPUR_VISION_API_KEY')))

def safe_error(e):
 # Never print request headers, raw provider bodies, full URLs, or image content.
 if isinstance(e,httpx.HTTPStatusError):
  return f'HTTP {e.response.status_code}; check vision model access and image support.'
 if isinstance(e,httpx.TimeoutException):return 'Provider timeout; retry a single job or check the vision endpoint.'
 if isinstance(e,httpx.RequestError):return 'Network error contacting Spur.'
 if isinstance(e,ValueError):
  msg=str(e)
  known=('Opt in and set SPUR_VISION_MODEL','Restricted document','Page out of range','Image has one page','Model returned no visible answer','Spur returned no complete visible answer','Spur timed out for ','Spur HTTP ')
  if msg.startswith(known):
   for name in ('SPUR_API_KEY','SPUR_VISION_API_KEY','AUDITFORGE_SECRET','AUDITFORGE_ADMIN_PASSWORD','AUDITFORGE_CLIENT_PASSWORD'):
    secret=os.getenv(name,'')
    if secret:msg=msg.replace(secret,'[redacted]')
   return msg[:500]
  return 'Unexpected ValueError; response or document could not be parsed.'
 if isinstance(e,KeyError):return 'Response or archive missing a required field.'
 return type(e).__name__

a=current();prior=get('vision');jobs=[]
for d in a['documents']:
 if d['status']!='vision_needed':continue
 for page in d.get('vision_pages') or [1]:
  id=hashlib.sha256((d['id']+str(page)+'vision').encode()).hexdigest()[:16]
  if id not in prior:jobs.append((d,page,id))
print(f'{len(jobs)} unprocessed image/page candidates. Limit: {args.limit}. Execute: {args.execute}')
for d,page,id in jobs[:args.limit]:
 print(f'{d["name"]} page {page}',flush=True)
 if not args.execute:continue
 try:
  r=vision(effective_data(),d,page);body={'id':id,'name':d['name']+' · AI transcription','path':d['path'],'status':'vision_extracted','source_type':'ai_transcription','original_id':d['id'],'blocks':[{'location':f'page {page} · unverified AI transcription','text':r['text']}],'usage':r['usage'],'model':r['model'],'retrieved_at':utc(),'image_metadata':r.get('image_metadata',{})};save('vision',id,body,'admin-cli','vision_extracted');print('  saved candidate; usage:',json.dumps(r['usage']),'image:',json.dumps(r.get('image_metadata',{})),flush=True)
 except Exception as e:print('  provider or document error:',safe_error(e),flush=True)
cache.clear()
print('Done. Restart any already-running server to reload CLI-created records. Original scans remain flagged for human verification.')
