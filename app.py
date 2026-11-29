"""FastAPI application; SQLite workflow state, private dataset, role-separated approval."""
import os, json, sqlite3, hashlib, secrets, hmac, base64, time, threading, zipfile, io, re
from pathlib import Path, PurePosixPath
from contextlib import contextmanager
from datetime import date
from fastapi import FastAPI, HTTPException, Request, Response
from fastapi.responses import FileResponse, JSONResponse, HTMLResponse, StreamingResponse
from pydantic import BaseModel, Field
from dotenv import load_dotenv
from intelligence import build, optimize, impact, ref
from retrieval import retrieve
from product import case_evidence, grounded_checks, focused_paths, unique_web, case_conclusion
from reports import case_pdf
from investigation import cases, reconstruct, trace
from integrations import configured, website, vision, assist, extract_candidates, utc, WebsiteUnavailable
# Vercel always serves the isolated synthetic, read-only judge workspace.
# Explicit cloud flag also works when automatic system variables are disabled.
from vercel_config import is_vercel, configure as configure_vercel
CLOUD=is_vercel(Path(__file__))
if CLOUD:
    configure_vercel()
BASE=Path(__file__).resolve().parent;load_dotenv(BASE/'.env');DATA=Path(os.getenv('AUDITFORGE_DATA',str(BASE/'data/fabieworks.zip'))).resolve();STORE=Path(os.getenv('AUDITFORGE_STATE',str(BASE/'private'))).resolve();STORE.mkdir(parents=True,exist_ok=True)
# Public judge access is never enabled on the configured company archive or its database.
# It gets a generated, known synthetic fixture and a separate state subdirectory.
JUDGE=os.getenv('AUDITFORGE_JUDGE_MODE')=='1'
if JUDGE:
    from synthetic_demo import create as create_judge_fixture
    STORE=STORE/('judge-training-v42' if os.getenv('AUDITFORGE_JUDGE_WRITE')=='1' and os.getenv('AUDITFORGE_PRODUCTION')!='1' else 'judge-preview-v42');STORE.mkdir(parents=True,exist_ok=True)
    DATA=STORE/'synthetic-judge.zip'
    # Validate any existing fixture against a newly generated reference, not its name.
    import tempfile
    with tempfile.TemporaryDirectory() as temp:
        expected=Path(temp)/'fixture.zip';create_judge_fixture(expected)
        if DATA.exists():
            with zipfile.ZipFile(DATA) as actual,zipfile.ZipFile(expected) as reference:
                if sorted(actual.namelist())!=sorted(reference.namelist()) or any(actual.read(n)!=reference.read(n) for n in reference.namelist()):raise RuntimeError('Judge fixture is not the generated synthetic dataset. Use a fresh judge state directory.')
        else:DATA.write_bytes(expected.read_bytes())
    os.environ['AUDITFORGE_ALLOW_AI']='0'
PROD=os.getenv('AUDITFORGE_PRODUCTION')=='1'; ADMIN=os.getenv('AUDITFORGE_ADMIN_PASSWORD','local-admin'); CLIENT=os.getenv('AUDITFORGE_CLIENT_PASSWORD','local-client'); SECRET=os.getenv('AUDITFORGE_SECRET') or secrets.token_hex(32)
JUDGE_WRITES=JUDGE and not PROD and os.getenv('AUDITFORGE_JUDGE_WRITE')=='1'
if PROD and (ADMIN=='local-admin' or CLIENT=='local-client' or len(ADMIN)<12 or len(CLIENT)<12 or ADMIN==CLIENT or len(os.getenv('AUDITFORGE_SECRET',''))<32):raise RuntimeError('Production requires distinct strong role passwords and stable session secret.')
if PROD and not re.fullmatch(r'https://[A-Za-z0-9.-]+(?::[0-9]+)?',os.getenv('AUDITFORGE_PUBLIC_URL','')):raise RuntimeError('Set AUDITFORGE_PUBLIC_URL to the exact HTTPS origin.')
app=FastAPI(title='AuditForge',docs_url=None,redoc_url=None,openapi_url=None); lock=threading.RLock(); cache={}; db_lock=threading.Lock()
@contextmanager
def db():
    c=sqlite3.connect(STORE/'state.db',timeout=20);c.row_factory=sqlite3.Row
    try:
        with c:
            c.execute('CREATE TABLE IF NOT EXISTS records (kind TEXT,id TEXT,body TEXT,PRIMARY KEY(kind,id))')
            c.execute('CREATE TABLE IF NOT EXISTS events (id INTEGER PRIMARY KEY, at TEXT, actor TEXT, action TEXT, target TEXT)')
            yield c
    finally:c.close()

def get(kind):
    with db() as c:return {r['id']:json.loads(r['body']) for r in c.execute('SELECT id,body FROM records WHERE kind=?',(kind,))}
def save(kind,id,body,actor,action):
    with db_lock,db() as c:
        c.execute('INSERT OR REPLACE INTO records VALUES(?,?,?)',(kind,id,json.dumps(body,ensure_ascii=False)));c.execute('INSERT INTO events(at,actor,action,target) VALUES(?,?,?,?)',(utc(),actor,action,id))
def log(actor,action,target):
    with db_lock,db() as c:c.execute('INSERT INTO events(at,actor,action,target) VALUES(?,?,?,?)',(utc(),actor,action,target))
def workspace_key():
    return hashlib.sha256(str(STORE).encode()).hexdigest()[:16]
def cookie_name():return 'af_session_'+workspace_key()
def company_name():return 'Synthetic Works · Judge sandbox' if JUDGE else os.getenv('AUDITFORGE_COMPANY','Avonbrook Precision Works')[:100]
def synthetic_workspace():return JUDGE or 'synthetic' in company_name().casefold() or 'demo only' in company_name().casefold()
def token(role):
    payload=f'{role}.{int(time.time())+43200}.{secrets.token_hex(10)}';return payload+'.'+hmac.new(SECRET.encode(),(workspace_key()+'.'+payload).encode(),'sha256').hexdigest()
def role_for_cookie(request,name):
    t=request.cookies.get(name,'');parts=t.split('.')
    if len(parts)!=4:return None
    try:
        p='.'.join(parts[:3]);return parts[0] if parts[0] in ('admin','client') and int(parts[1])>time.time() and hmac.compare_digest(parts[3],hmac.new(SECRET.encode(),(workspace_key()+'.'+p).encode(),'sha256').hexdigest()) else None
    except ValueError:return None
def role_for(request):return role_for_cookie(request,cookie_name())
def dataset_cookie_name():return cookie_name()+'_dataset'
def dataset_role(request):return (role_for_cookie(request,dataset_cookie_name()) if JUDGE else None) or role_for(request)
def dataset_cookie_for(request):return dataset_cookie_name() if JUDGE and role_for_cookie(request,dataset_cookie_name()) else cookie_name()
@app.middleware('http')
async def protect(request:Request,call_next):
    request.state.role=role_for(request)
    try:
        if int(request.headers.get('content-length','0'))>(4_000_000 if request.url.path.startswith('/api/dataset/') else 22_000_000):return JSONResponse({'detail':'Request too large'},413)
    except ValueError:return JSONResponse({'detail':'Invalid length'},400)
    if request.method not in ('GET','HEAD','OPTIONS') and request.url.path.startswith('/api/'):
        origin=request.headers.get('origin')
        if origin and origin not in ([os.getenv('AUDITFORGE_PUBLIC_URL')] if PROD else [str(request.base_url).rstrip('/'),os.getenv('AUDITFORGE_PUBLIC_URL')]):return JSONResponse({'detail':'Cross-origin write denied'},403)
        if 'application/json' not in request.headers.get('content-type',''):return JSONResponse({'detail':'JSON required'},415)
    if request.url.path.startswith('/api/') and request.url.path not in ('/api/login','/api/session','/api/judge-login','/api/dataset/start') and not (dataset_role(request) if request.url.path.startswith('/api/dataset/') or request.url.path in ('/api/record-template','/api/event-template') else request.state.role):return JSONResponse({'detail':'Login required'},401)
    if JUDGE and request.url.path.startswith('/api/') and request.method not in ('GET','HEAD','OPTIONS'):
        if request.url.path in ('/api/website','/api/vision','/api/extract-facts'):
            return JSONResponse({'detail':'External processing is disabled in the synthetic judge sandbox.'},403)
        if not JUDGE_WRITES and not request.url.path.startswith('/api/dataset/') and request.url.path not in ('/api/login','/api/judge-login','/api/logout','/api/plan','/api/compare','/api/assist'):
            return JSONResponse({'detail':'Public judge sandbox is read-only. Explore, simulate and export; use a private workspace for saved changes.'},403)
    r=await call_next(request);r.headers.update({'Cache-Control':'no-store','X-Content-Type-Options':'nosniff','X-Frame-Options':'DENY','Referrer-Policy':'no-referrer','Content-Security-Policy':"default-src 'self'; script-src 'self' 'unsafe-inline'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; connect-src 'self'; object-src 'none'; frame-ancestors 'none'"});
    if PROD:r.headers['Strict-Transport-Security']='max-age=31536000'
    return r
class Login(BaseModel):role:str;password:str=Field(max_length=300)
failed={};auth_lock=threading.Lock()
@app.post('/api/login')
def login(v:Login,request:Request,response:Response):
    if JUDGE:raise HTTPException(403,'Use the judge role buttons in this synthetic sandbox.')
    ip=request.client.host if request.client else 'unknown'
    with auth_lock:
        now=time.monotonic(); rec=[t for t in failed.get(ip,[]) if now-t<60];failed[ip]=rec
        if len(rec)>=12:raise HTTPException(429,'Too many login attempts; retry later')
        ok=v.role in ('admin','client') and secrets.compare_digest(v.password,ADMIN if v.role=='admin' else CLIENT)
        if not ok:rec.append(now);raise HTTPException(401,'Invalid credentials')
        failed.pop(ip,None)
    response.set_cookie(cookie_name(),token(v.role),httponly=True,samesite='strict',secure=PROD,max_age=43200);log(v.role,'login','session');return {'role':v.role}
class JudgeLogin(BaseModel):role:str
@app.post('/api/judge-login')
def judge_login(v:JudgeLogin,request:Request,response:Response):
    if not JUDGE:raise HTTPException(404,'Judge access is not enabled for this workspace.')
    if v.role not in ('admin','client'):raise HTTPException(400,'Invalid role')
    # No shared public write state: only local opt-in training mode saves decisions.
    response.set_cookie(cookie_name(),token(v.role),httponly=True,samesite='strict',secure=PROD,max_age=43200)
    if JUDGE_WRITES:log(v.role,'judge_login','session')
    return {'role':v.role}
@app.post('/api/logout')
def logout(response:Response):response.delete_cookie(cookie_name());return {'ok':True}
@app.get('/api/session')
def session(request:Request):return {'role':request.state.role,'production':PROD,'company':company_name(),'workspace':workspace_key(),'synthetic':synthetic_workspace(),'judge':JUDGE,'judge_writes':JUDGE_WRITES,'ai_configured':configured(),'vision_configured':configured() and bool(os.getenv('SPUR_VISION_MODEL')),'cloud_workspace':CLOUD or (JUDGE and PROD),'dataset_active':bool(JUDGE and role_for_cookie(request,dataset_cookie_name()))}
@app.get('/')
def home():return FileResponse(BASE/('static/dataset.html' if CLOUD or (JUDGE and PROD) else 'static/index.html'))
@app.get('/demo')
def demo_page():
    if not JUDGE:raise HTTPException(404,'Demo is not enabled on this company workspace.')
    return FileResponse(BASE/'static/index.html')
@app.post('/api/dataset/start')
def dataset_start(request:Request,response:Response):
    if not JUDGE:raise HTTPException(403,'Sign in to your company workspace first.')
    if not role_for_cookie(request,dataset_cookie_name()):
        response.set_cookie(dataset_cookie_name(),token('client'),httponly=True,samesite='strict',secure=PROD,max_age=43200)
    return {'ok':True}
@app.post('/api/dataset/end')
def dataset_end(response:Response):
    if JUDGE:response.delete_cookie(dataset_cookie_name(),secure=PROD,httponly=True,samesite='strict')
    return {'ok':True}
# Public installation assets only. Never mount the private state or source archive.
PWA_ASSETS={'manifest.webmanifest':'application/manifest+json','install.js':'text/javascript','icon-192.png':'image/png','icon-512.png':'image/png','icon-180.png':'image/png','icon-maskable.png':'image/png'}
@app.get('/pwa/{asset}')
def pwa_asset(asset:str):
    if asset not in PWA_ASSETS:raise HTTPException(404,'Unknown installation asset')
    return FileResponse(BASE/'static/pwa'/asset,media_type=PWA_ASSETS[asset])
@app.get('/service-worker.js')
def pwa_worker():
    return FileResponse(BASE/'static/pwa/service-worker.js',media_type='text/javascript',headers={'Service-Worker-Allowed':'/'})

def admin(request):
    if request.state.role!='admin':raise HTTPException(403,'Reviewer permission required')
def datecheck(as_of):
    if not date(2000,1,1)<=as_of<=date(2100,1,1):raise HTTPException(400,'Invalid assessment date')
def incoming_id(name):return hashlib.sha256(('Avonbrook/Updates/'+name).encode()).hexdigest()[:16]
def lifecycle_records():return get('evidence_lifecycle')
def inactive_ids():return {k for k,v in lifecycle_records().items() if v.get('state')!='active'}
def imported_catalog():
    # The base archive, website records and generated transcriptions are not mutable imports.
    meta=lifecycle_records(); result={}
    for id,d in get('upload').items():
        result[id]={'id':id,'name':d['name'],'kind':'text','uploaded_at':d.get('uploaded_at')}
    folder=STORE/'incoming'
    if folder.exists():
        for p in sorted(folder.iterdir()):
            if p.is_file() and re.fullmatch(r'[0-9a-f]{12}__.+',p.name) and not p.name.endswith('.tmp'):
                id=incoming_id(p.name);result[id]={'id':id,'name':p.name,'kind':'binary'}
    return {k:{**d,'state':'active',**meta.get(k,{})} for k,d in result.items()}
def effective_data():
    """Preserve the supplied archive. Rebuild an internal combined copy only when additions exist."""
    files=STORE/'incoming'; inactive=inactive_ids();items=sorted(p for p in files.iterdir() if p.is_file() and not p.name.endswith('.tmp') and incoming_id(p.name) not in inactive) if files.exists() else []
    if not items:return DATA
    dest=STORE/'combined.zip'; stamp=hashlib.sha256(str([(str(DATA),DATA.stat().st_mtime_ns)]+[(p.name,p.stat().st_mtime_ns) for p in items]).encode()).hexdigest(); stampfile=STORE/'combined.sha'
    if not dest.exists() or not stampfile.exists() or stampfile.read_text()!=stamp:
        tmp=STORE/'combined.tmp'
        with zipfile.ZipFile(DATA) as source,zipfile.ZipFile(tmp,'w',compression=zipfile.ZIP_DEFLATED) as out:
            for info in source.infolist():
                if not info.is_dir():out.writestr(info.filename,source.read(info))
            for f in items:out.writestr('Avonbrook/Updates/'+f.name,f.read_bytes())
        tmp.replace(dest);stampfile.write_text(stamp)
    return dest

def current(as_of=date(2026,11,27)):
    datecheck(as_of)
    if not DATA.is_file():raise HTTPException(503,'Dataset missing. Set AUDITFORGE_DATA to the private sponsor ZIP.')
    with lock:
        path=effective_data();k=(str(as_of),path.stat().st_mtime_ns)
        if k not in cache:
            cache.clear(); web=unique_web(list(get('web').values())); inactive=inactive_ids();extra=[d for d in get('upload').values() if d['id'] not in inactive]; scanned=[d for d in get('vision').values() if d.get('original_id') not in inactive];reviews=get('scan_review'); rejected=[{**d,'status':'vision_rejected'} for d in scanned if scan_state(d,reviews).get('state')=='rejected']; accepted=[d for d in scanned if scan_state(d,reviews).get('state')!='rejected'];cache[k]=build(path,as_of,web,accepted,extra);cache[k]['documents'].extend(rejected)
        return cache[k]
def review_matches(r,f):
    return not r.get('invalidated_at') and r.get('fingerprint') in (f['fingerprint'],f.get('legacy_fingerprint',f['fingerprint']))
def evidence_stamp(d):
    return hashlib.sha256(json.dumps([d.get('sha'),d['status'],d['blocks']],ensure_ascii=False,sort_keys=True).encode()).hexdigest()
def decorate(a):
    reviews=get('review'); scan_reviews=get('scan_review'); docs={d['id']:d for d in a['documents']}; fs=[]
    for f in a['findings']:
        r=reviews.get(f['id'],{});valid=review_matches(r,f);d=docs.get(r.get('evidence_id'))
        if r.get('state') in ('submitted','closed') and (not d or d['status'] in ('restricted','vision_rejected') or (d.get('source_type')=='ai_transcription' and scan_state(d,scan_reviews).get('state')!='verified')):valid=False
        if d and r.get('evidence_stamp') and r['evidence_stamp']!=evidence_stamp(d):valid=False
        fs.append({**f,'review_state':r.get('state','open') if valid else 'open','review':r if valid else None})
    return fs
@app.get('/api/assessment')
def assessment(as_of:date=date(2026,11,27)):
    a=current(as_of);fs=decorate(a);rs=get('clause');clauses=[]
    for c in a['clauses']:
        active=[f for f in fs if f['id'] in c['findings'] and f['review_state']!='closed'];stamp=hashlib.sha256(json.dumps([c['evidence'],[(f['id'],f['review_state'],f['fingerprint']) for f in fs if f['id'] in c['findings']]],sort_keys=True).encode()).hexdigest();r=rs.get(c['clause'],{});legacy=hashlib.sha256(json.dumps([c['evidence'],[(f['id'],f['review_state'],f.get('legacy_fingerprint',f['fingerprint'])) for f in fs if f['id'] in c['findings']]],sort_keys=True).encode()).hexdigest();valid=not r.get('invalidated_at') and r.get('stamp') in (stamp,legacy)
        clauses.append({**c,'active':len(active),'stamp':stamp,'review':r if valid else None,'display_status':r['state'] if valid else c['status']})
    docs=[{**{k:v for k,v in d.items() if k!='blocks'},'block_count':len(d['blocks'])} for d in a['documents'] if d['status']!='restricted']; counts={}
    for d in a['documents']:counts[d['status']]=counts.get(d['status'],0)+1
    return {'as_of':a['as_of'],'documents':docs,'counts':counts,'findings':fs,'clauses':clauses,'errors':a['errors'],'graph_counts':{'nodes':len(a['graph']['nodes']),'edges':len(a['graph']['edges'])},'mappings':a['mappings'],'ai_configured':configured(),'cases':cases(a),'scan_reviews':scan_summary(a),'version':'4.2'}
@app.get('/api/evidence/{id}')
def evidence(id:str,as_of:date=date(2026,11,27)):
    d=next((d for d in current(as_of)['documents'] if d['id']==id and d['status']!='restricted'),None)
    if not d:raise HTTPException(404,'Document unavailable')
    return {**d,'scan_review':scan_state(d)} if d.get('source_type')=='ai_transcription' else d
@app.get('/api/source/{id}')
def original(id:str,as_of:date=date(2026,11,27)):
    d=evidence(id,as_of)
    if d.get('source_type') or d['path'].startswith('Updates/'):raise HTTPException(404,'Original not available through this route')
    try:
        with lock:
            with zipfile.ZipFile(effective_data()) as z:raw=z.read(d['path'])
    except KeyError:raise HTTPException(404,'Original unavailable')
    return Response(raw,media_type='application/octet-stream',headers={'Content-Disposition':f'attachment; filename="{re.sub(r"[^A-Za-z0-9._-]","_",d["name"])}"'})
@app.get('/api/graph')
def graph(as_of:date=date(2026,11,27)):return current(as_of)['graph']
@app.get('/api/impact')
def graph_impact(id:str,depth:int=3,as_of:date=date(2026,11,27)):
    return impact(current(as_of)['graph'],id,max(1,min(4,depth)))
class Plan(BaseModel):budget:int=Field(ge=0,le=1000000);hours:int=Field(ge=0,le=1000000);as_of:date=date(2026,11,27);overrides:dict=Field(default_factory=dict)
@app.post('/api/plan')
def plan(v:Plan):
    try:return optimize(decorate(current(v.as_of)),v.budget,v.hours,v.overrides)
    except (ValueError,TypeError):raise HTTPException(400,'Invalid estimates')
class Review(BaseModel):state:str;note:str=Field(min_length=3,max_length=4000);evidence_id:str|None=None;as_of:date=date(2026,11,27)
@app.post('/api/review/{id}')
def review(id:str,v:Review,request:Request):
    with lock:
        f=next((f for f in current(v.as_of)['findings'] if f['id']==id),None)
        if not f:raise HTTPException(404,'Finding not found')
        if v.state not in ('in_progress','submitted','closed','open'):raise HTTPException(400,'Invalid state')
        if v.state in ('closed','open'):admin(request)
        existing=get('review').get(id,{})
        if request.state.role!='admin' and existing.get('state')=='closed' and review_matches(existing,f):raise HTTPException(403,'Only a reviewer can reopen a closed finding')
        if v.state in ('submitted','closed'):
            if not v.evidence_id:raise HTTPException(400,'Attach reviewed evidence')
            d=evidence(v.evidence_id,v.as_of)
            if d.get('source_type')=='ai_transcription' and scan_state(d).get('state')!='verified':raise HTTPException(400,'Reviewer must verify the transcription against the original before using it for closure')
            if d['status'] in ('duplicate','error','empty','unsupported','vision_needed','vision_rejected') or d.get('source_type')=='website':raise HTTPException(400,'Select accessible supporting evidence, not a website claim or unprocessed record')
        if v.state=='closed':
            old=get('review').get(id,{})
            if old.get('state')!='submitted' or not review_matches(old,f) or old.get('evidence_id')!=v.evidence_id or (old.get('evidence_stamp') and old['evidence_stamp']!=evidence_stamp(d)):raise HTTPException(409,'Submit this evidence for review before closure')
        body={'state':v.state,'note':v.note,'evidence_id':v.evidence_id,'fingerprint':f['fingerprint'],'evidence_stamp':evidence_stamp(d) if v.state in ('submitted','closed') else None,'supporting_ids':sorted({e['doc'] for e in f['evidence']}),'actor':request.state.role,'at':utc()};body['subject']=f['subject'];save('review',id,body,request.state.role,'finding_'+v.state);return body
@app.post('/api/clause/{id}')
def clause_review(id:str,v:Review,request:Request):
    with lock:
        admin(request);c=next((c for c in assessment(v.as_of)['clauses'] if c['clause']==id),None)
        if not c:raise HTTPException(404,'Clause not found')
        if v.state not in ('reviewed_supported','reviewed_partial','reviewed_missing','not_applicable'):raise HTTPException(400,'Invalid state')
        if v.state=='reviewed_supported' and c['active']:raise HTTPException(409,'Resolve active findings before marking supported')
        if v.state=='reviewed_supported' and not c['evidence']:raise HTTPException(400,'No evidence located')
        body={'state':v.state,'note':v.note,'stamp':c['stamp'],'actor':request.state.role,'at':utc()};save('clause',id,body,request.state.role,'clause_review');return body
class Upload(BaseModel):name:str=Field(max_length=160);text:str=Field(min_length=5,max_length=60000);workspace:str|None=None
def check_workspace(value):
    if value is not None and value!=workspace_key():raise HTTPException(409,'Workspace changed. Reload before uploading.')
@app.post('/api/upload')
def upload(v:Upload,request:Request):
    check_workspace(v.workspace)
    name=PurePosixPath(v.name.replace('\\','/')).name
    if 'DO_NOT_SHARE' in name.upper() or not name:raise HTTPException(400,'Restricted or invalid name')
    id=hashlib.sha256((name+'\0'+v.text).encode()).hexdigest()[:16];body={'id':id,'name':name,'path':'Updates/'+name,'status':'indexed','source_type':'user_submission','blocks':[{'location':f'paragraph {i+1}','text':t[:6000]} for i,t in enumerate(v.text.splitlines()) if t.strip()],'uploaded_at':utc()}
    with lock:
        if id in inactive_ids():raise HTTPException(409,'This exact record is archived. Ask a reviewer to restore it.')
        if id not in get('upload'):save('upload',id,body,request.state.role,'evidence_uploaded')
        cache.clear()
    return {'id':id}
class BinaryUpload(BaseModel):name:str=Field(min_length=1,max_length=180);content:str=Field(min_length=4,max_length=21000000);workspace:str|None=None
@app.post('/api/import')
def import_record(v:BinaryUpload,request:Request):
    check_workspace(v.workspace)
    name=PurePosixPath(v.name.replace('\\','/')).name
    if not name or 'DO_NOT_SHARE' in name.upper() or not re.fullmatch(r'[\w .()&+-]+',name):raise HTTPException(400,'Invalid or restricted filename')
    ext=Path(name).suffix.lower()
    if ext not in ('.xlsx','.csv','.pdf','.docx','.eml','.txt','.ics','.edi','.png','.jpg','.jpeg'):raise HTTPException(400,'Unsupported file type')
    try:raw=base64.b64decode(v.content,validate=True)
    except Exception:raise HTTPException(400,'Invalid file encoding')
    if not raw or len(raw)>15_000_000:raise HTTPException(400,'File exceeds 15 MB limit')
    if ext in ('.xlsx','.docx'):
        try:
            with zipfile.ZipFile(io.BytesIO(raw)) as z:
                infos=z.infolist();assert len(infos)<10000 and sum(i.file_size for i in infos)<100_000_000
                assert ('xl/workbook.xml' if ext=='.xlsx' else 'word/document.xml') in z.namelist()
        except Exception:raise HTTPException(400,'Invalid or excessive Office archive')
    elif ext=='.pdf' and not raw.startswith(b'%PDF-'):raise HTTPException(400,'Invalid PDF header')
    elif ext in ('.png','.jpg','.jpeg'):
        from PIL import Image
        try:
            im=Image.open(io.BytesIO(raw));assert im.width*im.height<40_000_000;im.verify()
        except Exception:raise HTTPException(400,'Invalid or excessive image')
    digest=hashlib.sha256(raw).hexdigest();folder=STORE/'incoming';folder.mkdir(exist_ok=True);target=folder/(digest[:12]+'__'+name)
    with lock:
        if incoming_id(target.name) in inactive_ids():raise HTTPException(409,'This exact file is archived. Ask a reviewer to restore it.')
        files=list(folder.iterdir())
        if not target.exists() and (len(files)>=40 or sum(p.stat().st_size for p in files)+len(raw)>100_000_000):raise HTTPException(400,'Private import limit reached')
        tmp=target.with_suffix(target.suffix+'.tmp');tmp.write_bytes(raw);tmp.replace(target);cache.clear()
    log(request.state.role,'binary_evidence_import',name)
    return {'id':hashlib.sha256(('Avonbrook/Updates/'+target.name).encode()).hexdigest()[:16],'name':name,'notice':'Imported for reassessment; records may conflict and still require review.'}
class LifecycleEdit(BaseModel):
    action:str;reason:str=Field(min_length=8,max_length=2000);replacement_id:str|None=None
    expected_revision:int=Field(default=0,ge=0);as_of:date=date(2026,11,27);workspace:str|None=None
@app.get('/api/evidence-lifecycle')
def evidence_lifecycle(request:Request):
    admin(request)
    return {'records':list(imported_catalog().values()),'history':sorted(get('lifecycle_history').values(),key=lambda x:x['at'],reverse=True)[:100]}
@app.get('/api/evidence-lifecycle/{id}/original')
def archived_original(id:str,request:Request):
    admin(request)
    with lock:
        d=imported_catalog().get(id)
        if not d:raise HTTPException(404,'Imported record not found')
        if d['kind']=='binary':raw=(STORE/'incoming'/d['name']).read_bytes();name=d['name']
        else:
            raw='\n'.join(b['text'] for b in get('upload')[id]['blocks']).encode('utf-8');name='saved-text-'+d['name']+'.txt'
        return Response(raw,media_type='application/octet-stream',headers={'Content-Disposition':f'attachment; filename="{re.sub(r"[^A-Za-z0-9._-]","_",name)}"'})
@app.post('/api/evidence-lifecycle/{id}')
def edit_lifecycle(id:str,v:LifecycleEdit,request:Request):
    admin(request);check_workspace(v.workspace);datecheck(v.as_of)
    if not v.reason.strip() or len(v.reason.strip())<8:raise HTTPException(400,'Provide a meaningful reason.')
    if v.action not in ('archive','restore','supersede'):raise HTTPException(400,'Invalid lifecycle action')
    with lock:
        catalog=imported_catalog();old=catalog.get(id)
        if not old:raise HTTPException(404,'Only submitted or imported evidence can be managed. Base dataset is immutable.')
        if old.get('revision',0)!=v.expected_revision:raise HTTPException(409,'Record changed elsewhere. Reload.')
        if v.action=='restore':
            if old['state']=='active':raise HTTPException(409,'Already active')
            state='active'
        else:
            if old['state']!='active':raise HTTPException(409,'Only active evidence can be archived or superseded')
            state='superseded' if v.action=='supersede' else 'archived'
        replacement=None
        if v.action=='supersede':
            replacement=catalog.get(v.replacement_id)
            if not replacement or replacement['id']==id or replacement['state']!='active':raise HTTPException(400,'Select a different active imported replacement record.')
            candidate=evidence(replacement['id'],v.as_of)
            if candidate['status'] not in ('indexed','vision_extracted'):raise HTTPException(400,'Replacement must be indexed and reviewable.')
        a=current(v.as_of);affected={id}|{d['id'] for d in a['documents'] if d.get('original_id')==id}
        # Keep old review metadata, but require fresh review after archive/supersession. Restoring does not revive invalidated approvals.
        related={f['id'] for f in a['findings'] if any(e['doc'] in affected for e in f['evidence'])}
        # Across assessment dates, the stored approval may cite a now-undetected finding. Conservatively invalidate all stored clause decisions.
        at=utc();body={'state':state,'revision':old.get('revision',0)+1,'reason':v.reason.strip(),'at':at,'replacement_id':replacement['id'] if replacement else None}
        hist={'id':id,'name':old['name'],'action':v.action,'from':old['state'],**body,'replacement_name':replacement['name'] if replacement else None,'actor':request.state.role}
        with db_lock,db() as conn:
            def put(kind,key,value):conn.execute('INSERT OR REPLACE INTO records VALUES(?,?,?)',(kind,key,json.dumps(value,ensure_ascii=False)))
            def event(action,target):conn.execute('INSERT INTO events(at,actor,action,target) VALUES(?,?,?,?)',(at,request.state.role,action,target))
            put('evidence_lifecycle',id,body);put('lifecycle_history',secrets.token_hex(12),hist);event('evidence_'+v.action,id)
            if v.action!='restore':
                for row in conn.execute("SELECT kind,id,body FROM records WHERE kind IN ('review','clause')").fetchall():
                    record=json.loads(row['body'])
                    if row['kind']=='clause' or row['id'] in related or record.get('evidence_id') in affected or affected.intersection(record.get('supporting_ids',[])) or ('supporting_ids' not in record and row['id'] not in {f['id'] for f in a['findings']}):
                        if not record.get('invalidated_at'):
                            record.update(invalidated_at=at,invalidation_reason='Evidence lifecycle change: '+old['name']);put(row['kind'],row['id'],record);event('review_invalidated',row['id'])
        cache.clear()
        return hist

class Extraction(BaseModel):id:str;as_of:date=date(2026,11,27)
@app.post('/api/extract-facts')
def ai_facts(v:Extraction,request:Request):
    admin(request);d=evidence(v.id,v.as_of)
    if d['status'] not in ('indexed','vision_extracted') or d.get('source_type')=='website':raise HTTPException(400,'Select indexed internal evidence')
    try:result=extract_candidates(d)
    except ValueError as e:raise HTTPException(400,str(e))
    except Exception:raise HTTPException(502,'AI provider failed; check model and credentials')
    save('facts',v.id,result,request.state.role,'ai_fact_extraction');return result
@app.get('/api/facts/{id}')
def stored_facts(id:str):return get('facts').get(id,{'facts':[],'rejected':0})
class Refresh(BaseModel):use_router:bool=False
@app.post('/api/website')
def refresh(v:Refresh,request:Request):
    admin(request)
    if synthetic_workspace():raise HTTPException(400,"Public company website refresh is disabled in the synthetic workspace.")
    try:docs=website(v.use_router)
    except ValueError as e:
        save('web_refresh','latest',{'at':utc(),'state':'failed','diagnostics':getattr(e,'diagnostics',[str(e)]),'pages':0},request.state.role,'website_refresh_failed')
        raise HTTPException(502,str(e))
    for d in docs:
        # Preserve timestamped versions for later inspection, but assess latest per URL only.
        snapshot_id=hashlib.sha256((d['id']+d['retrieved_at']).encode()).hexdigest()[:20];save('web_history',snapshot_id,d,request.state.role,'website_snapshot_version');save('web',d['id'],d,request.state.role,'website_snapshot')
    status={'at':utc(),'state':'success','pages':len(docs),'diagnostics':getattr(docs,'diagnostics',[])};save('web_refresh','latest',status,request.state.role,'website_refresh_completed');cache.clear();return {**status,'unique_pages':len(unique_web(docs)),'providers':sorted({d['provider'] for d in docs}),'router_requested':v.use_router}
class Vision(BaseModel):id:str;page:int=Field(default=1,ge=1,le=500);as_of:date=date(2026,11,27)
@app.post('/api/vision')
def scan(v:Vision,request:Request):
    admin(request);d=evidence(v.id,v.as_of)
    if d['status']!='vision_needed':raise HTTPException(400,'Select a scanned source')
    try:r=vision(effective_data(),d,v.page)
    except ValueError as e:raise HTTPException(400,str(e))
    except Exception:raise HTTPException(502,'Vision provider failed; check credentials and model configuration')
    id=hashlib.sha256((d['id']+str(v.page)+'vision').encode()).hexdigest()[:16];body={'id':id,'name':d['name']+' · AI transcription','path':d['path'],'status':'vision_extracted','source_type':'ai_transcription','original_id':d['id'],'blocks':[{'location':f'page {v.page} · unverified AI transcription','text':r['text']}],'usage':r['usage'],'model':r['model'],'retrieved_at':utc()};save('vision',id,body,request.state.role,'vision_extracted');cache.clear();return {'id':id,'usage':r['usage']}
class Assist(BaseModel):question:str=Field(min_length=1,max_length=3000);mode:str='coach';finding_id:str|None=None;external:bool=False;as_of:date=date(2026,11,27)
@app.post('/api/assist')
def coach(v:Assist,request:Request):
    if v.mode not in ('coach','audit','draft'):raise HTTPException(400,'Invalid mode')
    a=current(v.as_of);f=next((f for f in a['findings'] if f['id']==v.finding_id),None)
    ev=retrieve(a,v.question,f)
    matched=next((c for c in cases(a) if c['id'].lower() in v.question.lower() or (c['kind']=='certificate' and c['label'].split()[0].lower() in v.question.lower())),None)
    context=reconstruct(a,matched['id'],v.as_of) if matched else (reconstruct(a,'finding:'+f['id'],v.as_of) if f else None)
    ev=case_evidence(context,ev)
    if v.external:
        try:r=assisted_cached(v,ev,context)
        except ValueError as e:raise HTTPException(400,str(e))
        except Exception:raise HTTPException(502,'AI provider failed; local evidence mode remains available')
        log(request.state.role,'spur_'+v.mode,str(r['usage']));return {**r,'evidence':ev,'case':context,'notice':'AI draft; references and statements require human review. Deterministic observations are shown separately.','grounded_checks':grounded_checks(context,ev),'case_conclusion':case_conclusion(context)}
    subject=f['subject'] if f else 'the selected quality process';action=f['action'] if f else 'Identify the process owner, compare records with practice, collect missing evidence, and request review.'
    if context and v.mode=='coach':text='Deterministic investigation (review required):\n'+'\n'.join(x['title']+': '+x['detail'] for x in context['flags'])+'\n\nRecommended actions:\n'+'\n'.join(context['actions'])
    elif v.mode=='audit':text=f'Audit question: What objective evidence demonstrates effective control of {subject}? Explain how you verify current status and how you respond to an exception.\nFollow-up: Show the actual record, responsible person and documented disposition. A stated intention is not evidence of execution.'
    elif v.mode=='draft':text=f'DRAFT — NOT APPROVED\nPurpose: Address {subject}.\nOwner: [confirm process owner]\nProcedure: {action}\nRecords to retain: [actual evidence and dates]\nEffectiveness check: [method, criteria, actual result]\nApproval: [authorized reviewer, date]\nDo not enter invented results.'
    else:text=f'For {subject}: {action}\nReview the cited records below. Confirm applicability and collect real evidence before requesting sign-off.'
    return {'text':text,'provider':'local rule/template mode','evidence':ev,'notice':'No external AI call; local evidence retrieval and draft template.','case':context}
@app.get('/api/events')
def events(request:Request,as_of:date=date(2026,11,27)):
    admin(request);a=current(as_of);labels={d['id']:d['name'] for d in a['documents'] if d['status']!='restricted'}
    labels.update({k:v['name'] for k,v in imported_catalog().items()});labels.update({k:v['subject'] for k,v in get('review').items() if v.get('subject')});labels.update({f['id']:f['subject'] for f in a['findings']})
    for id,f in get('monitor').get('latest',{}).get('snapshot',{}).get('findings',{}).items():labels.setdefault(id,f['subject'])
    for history in get('monitor_history').values():
        for change in history['changes']:
            labels.setdefault(change['id'],change['subject'])
    with db() as c:return [{**dict(r),'target_label':labels.get(r['target'],r['target'])} for r in c.execute('SELECT * FROM events ORDER BY id DESC LIMIT 300')]
@app.get('/api/report')
def report(as_of:date=date(2026,11,27)):
    a=assessment(as_of);lines=['# AuditForge — private preparation report',f'Assessment date: {as_of}','Not certification. All automated findings require review.','## Clause assessments']
    for c in a['clauses']:lines.append(f"- {c['clause']} {c['title']}: {c['display_status']} ({c['active']} active findings)")
    lines.append('## Findings')
    for f in a['findings']:
        lines.extend([f"### {f['title']} — {f['subject']}",f"{f['review_state']} / {f['severity']} — {f['message']}",f"Suggested action: {f['action']}"]+[f"- {e['file']} / {e['location']}" for e in f['evidence']])
    return Response('\n'.join(lines),media_type='text/markdown',headers={'Content-Disposition':'attachment; filename="auditforge-private-report.md"'})

# V2: source-bound investigation and reviewer attestation.
def scan_stamp(d):return hashlib.sha256(json.dumps(d['blocks'],ensure_ascii=False,sort_keys=True).encode()).hexdigest()
def scan_state(d,records=None):
    record=(get('scan_review') if records is None else records).get(d['id'],{})
    return record if record.get('stamp')==scan_stamp(d) else {'state':'unverified'}
def scan_summary(a):
    scans=[d for d in a['documents'] if d.get('source_type')=='ai_transcription'];rs=get('scan_review');states=[scan_state(d,rs)['state'] for d in scans]
    return {'transcriptions':len(scans),'verified':states.count('verified'),'rejected':states.count('rejected'),'pending':states.count('unverified')}
class ScanReview(BaseModel):state:str;note:str=Field(min_length=8,max_length=2000);as_of:date=date(2026,11,27)
@app.post('/api/scan-review/{id}')
def verify_scan(id:str,v:ScanReview,request:Request):
    admin(request);d=evidence(id,v.as_of)
    if d.get('source_type')!='ai_transcription' or v.state not in ('verified','rejected','unverified'):raise HTTPException(400,'Select a transcription and valid decision')
    original=evidence(d.get('original_id',''),v.as_of)
    if original.get('source_type') or original['path']!=d['path']:raise HTTPException(400,'Original source does not match')
    result={'state':v.state,'note':v.note,'stamp':scan_stamp(d),'at':utc(),'actor':request.state.role};save('scan_review',id,result,request.state.role,'scan_'+v.state);cache.clear();return result
@app.get('/api/cases')
def case_list(as_of:date=date(2026,11,27)):return cases(current(as_of))
@app.get('/api/case')
def case_detail(id:str,as_of:date=date(2026,11,27)):
    a=current(as_of)
    if id not in {c['id'] for c in cases(a)}:raise HTTPException(404,'Unknown investigation')
    return reconstruct(a,id,as_of)
@app.get('/api/trace')
def trace_detail(id:str,depth:int=3,as_of:date=date(2026,11,27)):
    a=current(as_of)
    if id not in {n['id'] for n in a['graph']['nodes']}:raise HTTPException(404,'Unknown entity')
    return {'paths':trace(a['graph'],id,max(1,min(depth,4))),'notice':'Shortest association paths, with edge direction and source provenance. Exposure is not proof of affected product.'}
class Scenario(BaseModel):name:str=Field(min_length=1,max_length=60);budget:int=Field(ge=0,le=1000000);hours:int=Field(ge=0,le=1000000)
class Comparison(BaseModel):scenarios:list[Scenario]=Field(min_length=1,max_length=3);as_of:date=date(2026,11,27);overrides:dict=Field(default_factory=dict)
@app.post('/api/compare')
def compare(v:Comparison):
    a=current(v.as_of);fs=decorate(a);active={f['id'] for f in fs if f['review_state']!='closed'};results=[]
    try:
        for s in v.scenarios:
            plan=optimize(fs,s.budget,s.hours,v.overrides);ids={i for g in plan['actions'] for i in g['findings']};results.append({'name':s.name,'budget':s.budget,'available_hours':s.hours,**plan,'addressed':len(ids),'remaining':len(active-ids),'high_remaining':sum(f['severity']=='high' and f['id'] in active-ids for f in fs),'projected_topics':sum(bool(set(c['findings'])&active) and not bool(set(c['findings'])&(active-ids)) for c in a['clauses'])})
    except (ValueError,TypeError,AttributeError):raise HTTPException(400,'Invalid planning assumptions')
    return {'scenarios':results,'active_findings':len(active),'notice':'Hypothetical estimates only; no findings are closed. Topics with all modeled actions selected are not proven conforming.'}

# Cache is private and memory-only; exact question, evidence, dates, config, case context.
assist_cache={};assist_lock=threading.Lock()
def assisted_cached(v,ev,context):
    if not configured():raise ValueError('External AI not configured')
    key=hashlib.sha256(json.dumps([v.question,v.mode,v.as_of.isoformat(),ev,context,os.getenv('SPUR_MODEL'),os.getenv('SPUR_FALLBACK_MODEL'),hashlib.sha256(os.getenv('SPUR_API_KEY','').encode()).hexdigest()],sort_keys=True,ensure_ascii=False).encode()).hexdigest()
    with assist_lock:
        hit=assist_cache.get(key)
        if hit and time.monotonic()-hit[0]<900:return {**hit[1],'cached':True,'usage':{}}
    observations=grounded_checks(context,ev)
    r=assist(v.question,ev,v.mode,observations=observations)
    with assist_lock:
        if len(assist_cache)>=64:assist_cache.pop(next(iter(assist_cache)))
        assist_cache[key]=(time.monotonic(),r)
    return {**r,'cached':False}

# Guided rehearsal: prompts derived from actual finding and source context, not a certification score.
class RehearsalStart(BaseModel):finding_id:str;as_of:date=date(2026,11,27)
class RehearsalAnswer(BaseModel):answer:str=Field(min_length=3,max_length=4000);evidence_ids:list[str]=Field(default_factory=list,max_length=8);external:bool=False
@app.post('/api/rehearsal')
def start_rehearsal(v:RehearsalStart,request:Request):
    a=current(v.as_of);f=next((f for f in a['findings'] if f['id']==v.finding_id),None)
    if not f:raise HTTPException(404,'Finding not found')
    ident=secrets.token_hex(12);body={'id':ident,'actor':request.state.role,'as_of':v.as_of.isoformat(),'finding_id':f['id'],'subject':f['subject'],'fingerprint':f['fingerprint'],'question':f"Show how {f['subject']} is controlled. What evidence demonstrates current status, and how do you handle exceptions?",'turns':[],'status':'active','created_at':utc()}
    save('rehearsal',ident,body,request.state.role,'rehearsal_started');return body
@app.get('/api/rehearsal')
def rehearsal_list(request:Request):
    return sorted([r for r in get('rehearsal').values() if request.state.role=='admin' or r['actor']==request.state.role],key=lambda r:r['created_at'],reverse=True)[:40]
@app.post('/api/rehearsal/{id}')
def answer_rehearsal(id:str,v:RehearsalAnswer,request:Request):
    r=get('rehearsal').get(id)
    if not r or (request.state.role!='admin' and r['actor']!=request.state.role):raise HTTPException(404,'Rehearsal unavailable')
    if r['status']!='active':raise HTTPException(409,'Rehearsal ended')
    day=date.fromisoformat(r['as_of']);a=current(day);f=next((f for f in a['findings'] if f['id']==r['finding_id']),None)
    if not f or f['fingerprint']!=r['fingerprint']:raise HTTPException(409,'Evidence changed; begin a fresh rehearsal')
    ds=[evidence(i,day) for i in dict.fromkeys(v.evidence_ids)];ds=[d for d in ds if d['status'] in ('indexed','vision_extracted') and d.get('source_type')!='website'];selected=[d['id'] for d in ds];linked={e['doc'] for e in f['evidence']};overlap=bool(linked&set(selected));n=len(r['turns']);feedback=[]
    if not selected:feedback.append('No eligible source selected. An oral explanation alone does not establish implementation.')
    elif not overlap:feedback.append('Selected documents are not among the original finding references. Explain relevance and have a reviewer examine their content.')
    else:feedback.append('At least one original finding source is attached. A reviewer must still assess whether the answer is supported and whether the gap was corrected.')
    if any(d.get('source_type')=='ai_transcription' and scan_state(d).get('state')!='verified' for d in ds):feedback.append('An attached scan is unverified. Check the original before relying on it.')
    text=v.answer.lower()
    if re.search(r'\b(all|always|never|fully compliant)\b',text):feedback.append('Your answer uses an absolute claim. Explain its scope and provide objective evidence for exceptions.')
    nextq=(f"The current assessment raises this issue: {f['message']} What record would demonstrate the issue was addressed?" if n==0 else f"How would you verify the effectiveness of the response for {f['subject']} and prevent recurrence?" if n==1 else 'Rehearsal complete. Review the transcript and collect actual supporting evidence.')
    ai_result=None
    if v.external:
        ev=f['evidence'][:6]+[ref(d,b) for d in ds for b in d['blocks'][:1]][:6]
        try:ai_result=assist('Mock audit question: '+r['question']+'\nOperator response: '+v.answer+'\nGive concise feedback and one follow-up question. Do not certify conformity.',ev,'audit')
        except Exception:feedback.append('External AI unavailable; deterministic rehearsal feedback retained.')
    turn={'question':r['question'],'answer':v.answer,'evidence_ids':selected,'feedback':feedback,'ai':ai_result,'at':utc()};r['turns'].append(turn);r['question']=nextq;r['status']='complete' if n>=2 else 'active';save('rehearsal',id,r,request.state.role,'rehearsal_answer');return r

@app.get('/api/case-report')
def case_report(id:str,as_of:date=date(2026,11,27)):
    c=case_detail(id,as_of);lines=['# AuditForge — private investigation',f'Case: {id}',f'Assessment date: {as_of}',c['notice'],'## Evidence timeline']
    for e in c['events']:
        lines.extend([f"- {e['date']} — {e['label']} ({e['kind']})",e['note']]+[f"  - Source: {r['file']} / {r['location']}" for r in e['evidence']])
    lines.append('## Review observations')
    for f in c['flags']:
        lines.extend([f"### {f['title']}",f['detail']]+[f"- Source: {r['file']} / {r['location']}" for r in f['evidence']])
    lines+=['## Recommended actions']+['- '+x for x in c['actions']]
    return Response('\n'.join(lines),media_type='text/markdown',headers={'Content-Disposition':'attachment; filename="auditforge-case.md"'})

@app.get('/api/website-history')
def website_history(request:Request):
    admin(request)
    return sorted([{'id':k,'url':v['name'],'provider':v.get('provider'),'retrieved_at':v.get('retrieved_at'),'blocks':len(v.get('blocks',[]))} for k,v in get('web_history').items()],key=lambda d:d.get('retrieved_at') or '',reverse=True)[:120]

# V3 private workspace endpoints. Existing state schema is unchanged.
@app.get('/api/focused-paths')
def focus(id:str,mode:str='direct',as_of:date=date(2026,11,27)):
    if mode not in ('direct','exposure','network'):raise HTTPException(400,'Invalid graph mode')
    a=current(as_of)
    if id.startswith('finding:'):
        f=next((f for f in a['findings'] if f['id']==id.removeprefix('finding:')),None)
        if f:
            targets=[e['target'] for e in a['graph']['edges'] if e['source']==id]
            target=next((x for x in targets if x.startswith('record:')),targets[0] if targets else None)
            if target:id=target
    return focused_paths(a['graph'],id,mode)

@app.get('/api/case-pdf')
def pdf_report(id:str,as_of:date=date(2026,11,27)):
    c=case_detail(id,as_of);paths=focus(id,'direct',as_of)
    return Response(case_pdf(c,paths),media_type='application/pdf',headers={'Content-Disposition':'attachment; filename="auditforge-investigation.pdf"'})

@app.get('/api/preview/{id}')
def preview(id:str,page:int=1,as_of:date=date(2026,11,27)):
    from PIL import Image,ImageOps
    import pymupdf
    d=evidence(id,as_of)
    if d.get('source_type')=='ai_transcription':d=evidence(d.get('original_id',''),as_of)
    if d.get('source_type') or d['status']=='restricted':raise HTTPException(404,'Original preview unavailable')
    try:
        with lock,zipfile.ZipFile(effective_data()) as z:raw=z.read(d['path'])
        if d['name'].lower().endswith('.pdf'):
            with pymupdf.open(stream=raw,filetype='pdf') as pdf:
                if not 1<=page<=len(pdf):raise HTTPException(404,'Page unavailable')
                pg=pdf[page-1];scale=min(2,1800/max(pg.rect.width,pg.rect.height));raw=pg.get_pixmap(matrix=pymupdf.Matrix(scale,scale),alpha=False).tobytes('png')
        elif not d['name'].lower().endswith(('.jpg','.jpeg','.png')) or page!=1:raise HTTPException(415,'Preview supports images and PDF pages')
        with Image.open(io.BytesIO(raw)) as im:
            im=ImageOps.exif_transpose(im).convert('RGB');im.thumbnail((1800,1800));out=io.BytesIO();im.save(out,format='PNG')
    except HTTPException:raise
    except Exception:raise HTTPException(422,'Unable to render original preview')
    return Response(out.getvalue(),media_type='image/png')

@app.get('/api/website-claims')
def claims(as_of:date=date(2026,11,27)):
    a=current(as_of);docs=unique_web(list(get('web').values()));fs=[f for f in decorate(a) if f['check']=='claims']
    return {'pages':len(docs),'providers':sorted({d.get('provider','unknown') for d in docs}),'findings':fs,'last_refresh':get('web_refresh').get('latest'),'latest_snapshot':max((d.get('retrieved_at','') for d in docs),default=''),'notice':'Public claims are not evidence of implementation. Compare scope, date and internal records before taking action.'}

class BenchmarkEntry(BaseModel):
    case_id:str;as_of:date=date(2026,11,27);manual_seconds:float=Field(gt=0,le=86400);assisted_seconds:float=Field(gt=0,le=86400);hourly_rate:float=Field(ge=0,le=10000);ai_cost:float=Field(ge=0,le=10000);notes:str=Field(min_length=10,max_length=2000)
@app.post('/api/benchmark-record')
def record_benchmark(v:BenchmarkEntry,request:Request):
    admin(request);case_detail(v.case_id,v.as_of);body=v.model_dump(mode='json');baseline=v.manual_seconds*v.hourly_rate/3600;assisted=v.assisted_seconds*v.hourly_rate/3600+v.ai_cost
    body.update({'manual_cost':round(baseline,4),'assisted_cost':round(assisted,4),'time_reduction':round(100*(1-v.assisted_seconds/v.manual_seconds),2),'cost_reduction':round(100*(1-assisted/baseline),2) if baseline else None,'at':utc(),'notice':'User-entered timed comparison; includes review only if operator timed it. Not independently verified or total certification cost.'});ident=secrets.token_hex(10);save('benchmark',ident,body,request.state.role,'benchmark_recorded');return body
@app.get('/api/benchmark-record')
def benchmark_records(request:Request):
    admin(request);return sorted(get('benchmark').values(),key=lambda r:r['at'],reverse=True)[:30]
@app.get('/api/case-runtime')
def case_runtime(id:str,as_of:date=date(2026,11,27)):
    start=time.perf_counter();c=case_detail(id,as_of);return {'seconds':round(time.perf_counter()-start,4),'events':len(c['events']),'observations':len(c['flags']),'notice':'Server reconstruction time only; excludes manual evidence verification, setup, and corrective work.'}

# V4: persistent change checkpoints, general corrective workflow, and three-arm comparisons.
from continuous import snapshot, changes
from workflow import action_doc, RUBRICS, comparison
monitor_lock=threading.Lock()

def monitor_view(as_of):
    a=current(as_of);now=snapshot(a,decorate(a),get('scan_review'),get('task_v4'));prior=get('monitor').get('latest');old=prior.get('snapshot') if prior else None
    if JUDGE and not JUDGE_WRITES:
        baseline=date(2026,11,27);base=current(baseline);old=snapshot(base,decorate(base),{},{});prior={'at':'Synthetic demo baseline (2026-11-27)'}
    tasks=get('task_v4');due_tasks=[]
    for f in decorate(a):
        t=tasks.get(f['id'],{});due=t.get('due')
        if not due or f['review_state']=='closed':continue
        days=(date.fromisoformat(due)-as_of).days
        if days<=30:due_tasks.append({'subject':f['subject']+' / assigned action target','due':due,'days':days,'state':'action overdue' if days<0 else 'action due','evidence':f['evidence'][:2],'ambiguous':False})
    return {'as_of':str(as_of),'baseline':prior.get('at') if prior else None,'baseline_date':old.get('as_of') if old else None,'changes':changes(old,now),'deadlines':sorted([d for d in a.get('deadlines',[]) if d['days']<=30]+due_tasks,key=lambda x:(x['due'],x['subject'])),'claims':len(a.get('structured_claims',[])),'notice':'Compare against the last saved checkpoint. Missing findings are not automatically closed. Assessment uses the selected date, not an assumed real-world status.'}
@app.get('/api/monitor')
def monitor_get(as_of:date=date(2026,11,27)):return monitor_view(as_of)
class MonitorRun(BaseModel):as_of:date=date(2026,11,27)
@app.post('/api/monitor')
def monitor_run(v:MonitorRun,request:Request):
    admin(request)
    with monitor_lock:
        a=current(v.as_of);now=snapshot(a,decorate(a),get('scan_review'),get('task_v4'));prior=get('monitor').get('latest');old=prior.get('snapshot') if prior else None
        if old and old['as_of']>str(v.as_of):raise HTTPException(409,'Historical dates can be previewed but cannot replace a newer checkpoint.')
        diff=changes(old,now);stamp=utc();record={'snapshot':now,'at':stamp,'change_count':len(diff)}
        # Store immutable change history separately; do not copy source excerpts.
        if not old or diff or old['as_of']!=now['as_of']:
            with db_lock,db() as conn:
                hist={'at':stamp,'as_of':str(v.as_of),'changes':diff,'initial':not bool(old)}
                conn.execute('INSERT INTO records VALUES(?,?,?)',('monitor_history',secrets.token_hex(12),json.dumps(hist,ensure_ascii=False)))
                conn.execute('INSERT OR REPLACE INTO records VALUES(?,?,?)',('monitor','latest',json.dumps(record,ensure_ascii=False)))
                conn.execute('INSERT INTO events(at,actor,action,target) VALUES(?,?,?,?)',(stamp,request.state.role,'monitor_checkpoint','latest'))
        return {'changes':diff,'initial':not bool(old),'as_of':str(v.as_of),'at':stamp,'notice':'Checkpoint saved; no findings closed or approvals changed.'}
@app.get('/api/monitor-history')
def monitor_history(request:Request):
    admin(request);return sorted(get('monitor_history').values(),key=lambda x:x['at'],reverse=True)[:30]

class TaskEdit(BaseModel):
    as_of:date=date(2026,11,27);owner:str=Field(max_length=120);due:date|None=None
    containment:str=Field(default='',max_length=3000);plan:str=Field(default='',max_length=3000);cause:str=Field(default='',max_length=3000);result:str=Field(default='',max_length=3000);effectiveness:str=Field(default='',max_length=3000)
    stage:str='planning';expected_revision:int=Field(default=0,ge=0)
workflow_lock=threading.Lock()
@app.get('/api/preparation')
def preparation(as_of:date=date(2026,11,27)):
    a=current(as_of);tasks=get('task_v4');out=[]
    for f in decorate(a):
        t=tasks.get(f['id']);out.append({'finding':f,'task':t,'stale':bool(t and t['fingerprint']!=f['fingerprint'])})
    return out
@app.post('/api/preparation/{id}')
def task_edit(id:str,v:TaskEdit,request:Request):
    f=next((f for f in decorate(current(v.as_of)) if f['id']==id),None)
    if not f:raise HTTPException(404,'Finding not found')
    if f['review_state']=='closed':raise HTTPException(409,'Reopen the finding with reviewer approval before editing its draft.')
    if v.stage not in ('planning','investigating','implementing','effectiveness_review'):raise HTTPException(400,'Invalid stage; use the existing finding review for closure.')
    if v.stage!='planning' and (not v.owner.strip() or not v.due or not v.plan.strip()):raise HTTPException(400,'Assign owner, due date and plan first.')
    if v.stage=='effectiveness_review' and (not v.result.strip() or not v.effectiveness.strip()):raise HTTPException(400,'Record actual work and effectiveness evidence before review.')
    with workflow_lock:
        old=get('task_v4').get(id,{})
        if old.get('as_of','')>str(v.as_of):raise HTTPException(409,'Historical assessment cannot overwrite a newer action draft.')
        if old.get('revision',0)!=v.expected_revision:raise HTTPException(409,'Draft changed elsewhere. Reload before editing.')
        body=v.model_dump(mode='json');body.update(revision=v.expected_revision+1,fingerprint=f['fingerprint'],at=utc(),actor=request.state.role)
        save('task_v4',id,body,request.state.role,'action_draft_saved');return body
@app.get('/api/preparation/{id}/docx')
def export_action(id:str,as_of:date=date(2026,11,27)):
    f=next((f for f in current(as_of)['findings'] if f['id']==id),None)
    if not f:raise HTTPException(404,'Finding not found')
    t=get('task_v4').get(id,{})
    if t and t['fingerprint']!=f['fingerprint']:raise HTTPException(409,'Evidence changed; review and save the action draft before exporting.')
    return Response(action_doc(f,t,as_of),media_type='application/vnd.openxmlformats-officedocument.wordprocessingml.document',headers={'Content-Disposition':'attachment; filename="auditforge-action-draft.docx"'})

class Trial(BaseModel):
    method:str;participant:str=Field(min_length=1,max_length=100);seconds:float=Field(gt=0,le=86400);ai_cost:float=Field(ge=0,le=10000);correct_items:list[int]=Field(max_length=8);notes:str=Field(min_length=3,max_length=2000)
class FairBenchmark(BaseModel):
    case_id:str;as_of:date=date(2026,11,27);hourly_rate:float=Field(ge=0,le=10000);protocol:str=Field(min_length=10,max_length=3000);runs:list[Trial]=Field(min_length=3,max_length=3)
@app.get('/api/comparison-rubric')
def rubric(id:str,as_of:date=date(2026,11,27)):
    c=next((c for c in cases(current(as_of)) if c['id']==id),None)
    if not c:raise HTTPException(404,'Case not found')
    return {'items':RUBRICS[c['kind'] if c['kind'] in RUBRICS else ('supplier' if c['kind']=='certificate' else 'finding')],'task':'Investigate the selected case with the same permitted evidence, provide source citations, distinguish uncertainty, and verify the originals. Time the whole task.'}
@app.post('/api/fair-benchmark')
def fair_benchmark(v:FairBenchmark,request:Request):
    admin(request);items=rubric(v.case_id,v.as_of)['items'];runs=[r.model_dump() for r in v.runs]
    if {r['method'] for r in runs}!={'manual','gpt','auditforge'}:raise HTTPException(400,'One run per method is required.')
    if any(r['method']=='manual' and r['ai_cost'] for r in runs):raise HTTPException(400,'A manual baseline must not include AI use or cost.')
    if any(any(i<0 or i>=len(items) for i in r['correct_items']) or len(set(r['correct_items']))!=len(r['correct_items']) for r in runs):raise HTTPException(400,'Invalid rubric scoring.')
    body={'case_id':v.case_id,'as_of':str(v.as_of),'hourly_rate':v.hourly_rate,'protocol':v.protocol,'rubric':items,'runs':comparison(runs,v.hourly_rate,items),'at':utc(),'repeat_participant':len({r['participant'].strip().casefold() for r in runs})<3,'notice':'User-entered observations, not independent validation. Compare accuracy and total time; record model/version, access, verification and learning effects. No claim of certification savings.'}
    save('fair_benchmark',secrets.token_hex(12),body,request.state.role,'three_arm_benchmark');return body
@app.get('/api/fair-benchmark')
def fair_benchmarks(request:Request):
    admin(request);return sorted(get('fair_benchmark').values(),key=lambda r:r['at'],reverse=True)[:30]

@app.get('/api/record-schema')
def record_schema():
    from continuous import FIELDS
    return [{'field':k,'label':v[2],'topic':v[1]} for k,v in FIELDS.items()]
@app.get('/api/record-template')
def record_template():
    return Response('Entity ID,Field,Value,Scope,Effective from,Effective to\n',media_type='text/csv',headers={'Content-Disposition':'attachment; filename="auditforge-record-template.csv"'})

@app.get('/api/event-template')
def event_template():
    return Response('Case ID,Event type,Event date,Entity ID,Scope,Note\n',media_type='text/csv',headers={'Content-Disposition':'attachment; filename="auditforge-event-template.csv"'})

# Isolated stateless upload workspace; never changes the company database.
from general_dataset import register as register_dataset
register_dataset(app,SECRET,JUDGE,PROD,dataset_role,dataset_cookie_for)
