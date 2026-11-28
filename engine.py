"""AuditForge: local, evidence-first prototype. No dataset is bundled."""
import csv, hashlib, io, re, zipfile, json, calendar
from datetime import date, datetime
from collections import defaultdict
from email import policy
from email.parser import BytesParser
from pathlib import PurePosixPath
import pymupdf as fitz
import openpyxl
from docx import Document

AREAS={'4':'Context','5':'Leadership','6':'Planning','7':'Support','8':'Operations','9':'Performance evaluation','10':'Improvement'}
CHECKS={'calibration':('7.1.5','Calibration and measurement'), 'supplier':('8.4','Supplier approval'), 'revision':('8.5 / 7.5','Engineering revision control'), 'audit':('9.2','Internal audit execution'), 'design':('8.3','Design applicability'), 'training':('7.2 / 7.3','Competence and awareness')}
def clean(x):
    return x.isoformat() if isinstance(x,(date,datetime)) else '' if x is None else str(x).strip()
def key(x): return re.sub(r'[^a-z0-9]+','',clean(x).lower())
def day(x):
    try: return date.fromisoformat(clean(x)[:10])
    except (ValueError,TypeError): return None

def extract(path):
    docs=[]; tables=[]; digest={}; errors=[]
    with zipfile.ZipFile(path) as z:
        infos=z.infolist()
        if len(infos)>3000 or sum(i.file_size for i in infos)>300_000_000: raise ValueError('Archive exceeds limits')
        for info in infos:
            name=info.filename; base=PurePosixPath(name).name
            if info.is_dir() or base.startswith(('KDub','K-Dub')): continue
            if 'DO_NOT_SHARE' in name.upper():
                docs.append(dict(id=hashlib.sha256(name.encode()).hexdigest()[:16],name=base,path=name,status='restricted',blocks=[])); continue
            raw=z.read(info); sha=hashlib.sha256(raw).hexdigest(); doc=dict(id=hashlib.sha256(name.encode()).hexdigest()[:16],name=base,path=name,status='indexed',blocks=[],sha=sha)
            docs.append(doc)
            if sha in digest: doc.update(status='duplicate',duplicate_of=digest[sha]);continue
            digest[sha]=doc['id']; ext=PurePosixPath(name).suffix.lower()
            def add(loc,text):
                if text.strip(): doc['blocks'].append(dict(location=loc,text=text[:24000]))
            try:
                if ext=='.xlsx':
                    w=openpyxl.load_workbook(io.BytesIO(raw),data_only=True,read_only=True)
                    for s in w:
                        rows=[]
                        for i,r in enumerate(s.values,1):
                            vals=[clean(v) for v in r]; rows.append((i,vals)); add(f'{s.title} row {i}',' | '.join(vals))
                        tables.append((doc,s.title,rows))
                    w.close()
                elif ext=='.csv':
                    rows=[(i,r) for i,r in enumerate(csv.reader(io.StringIO(raw.decode('utf-8-sig',errors='replace'))),1)]
                    for i,r in rows: add(f'row {i}',' | '.join(r))
                    tables.append((doc,'',rows))
                elif ext=='.pdf':
                    with fitz.open(stream=raw,filetype='pdf') as pdf:
                        for i,p in enumerate(pdf,1):
                            text=p.get_text(); add(f'page {i}',text)
                            useful=re.sub(r'Fictitious company created.*?not for payment\.?','',text,flags=re.I|re.S).strip()
                            if len(useful)<100 and p.get_images():doc.setdefault('vision_pages',[]).append(i)
                    if not doc['blocks'] or doc.get('vision_pages'): doc['status']='vision_needed'
                elif ext=='.docx':
                    d=Document(io.BytesIO(raw))
                    for i,p in enumerate(d.paragraphs,1): add(f'paragraph {i}',p.text)
                    for ti,t in enumerate(d.tables,1):
                        for ri,r in enumerate(t.rows,1): add(f'table {ti} row {ri}',' | '.join(c.text for c in r.cells))
                elif ext=='.eml':
                    m=BytesParser(policy=policy.default).parsebytes(raw); add('headers','\n'.join(f'{k}: {m.get(k, "")}' for k in ('Subject','From','To','Date')))
                    body=m.get_body(preferencelist=('plain','html')) if m.is_multipart() else m
                    if body: add('body',str(body.get_content()))
                elif ext in ('.txt','.ics','.edi'): add('text',raw.decode('utf-8',errors='replace'))
                elif ext in ('.png','.jpg','.jpeg'): doc['status']='vision_needed'
                else: doc['status']='unsupported'
                if doc['status']=='indexed' and not doc['blocks']: doc['status']='empty'
            except Exception as e: doc['status']='error'; errors.append({'file':name,'error':str(e)})
    return docs,tables,errors

def rows_for(tables,required):
    for doc,sheet,rows in tables:
        for ix,(num,r) in enumerate(rows[:12]):
            headers=[key(v) for v in r]
            if set(required)<=set(headers):
                for n,rr in rows[ix+1:]:
                    data={h:rr[j] if j<len(rr) else "" for j,h in enumerate(headers)};
                    if not data.get(required[0]) or data[required[0]].startswith('Fictitious'): continue
                    yield data,{'doc':doc['id'],'file':doc['name'],'location':f'{sheet+" " if sheet else ""}row {n}','excerpt':' | '.join(rr)}
                break

def analyze(path,asof,extracted=None):
    docs,tables,errors=extracted if extracted is not None else extract(path); findings=[]; coverage={k:0 for k in CHECKS}; entities=[]
    def f(check,subject,message,ev,severity='high'):
        clause,title=CHECKS[check]; fid=hashlib.sha256((check+subject).encode()).hexdigest()[:14]
        findings.append(dict(id=fid,check=check,clause=clause,subject=subject,title=title,message=message,severity=severity,evidence=ev,status='requires_review'))
    for r,e in rows_for(tables,['id','instrument','due','status']):
        if not r.get('instrument'):continue
        coverage['calibration']+=1; due=day(r.get('due')); state=r.get('status','').lower(); entities.append({'kind':'equipment','name':r['id'],'label':r['instrument'],'evidence':e})
        if 'no cal required' in state: continue
        if 'never' in state or 'never' in r.get('lastcal','').lower(): f('calibration',r['id'],f"{r['instrument']} is listed as never calibrated; verify applicability and measurement validity.",[e])
        elif due and due<asof: f('calibration',r['id'],f"{r['instrument']} was due {due}; {(asof-due).days} days overdue. Review affected measurements.",[e])
        elif not due: f('calibration',r['id'],'No valid due date found; verify the calibration requirement.',[e],'medium')
    asl={r['code']:(r,e) for r,e in rows_for(tables,['code','supplier','status']) if r.get('supplier')}
    po=defaultdict(list)
    for r,e in rows_for(tables,['pono','suppliercode','item','status']):
        if not r.get('suppliercode') or not r.get('item') or r.get('status','').lower() in ('cancelled','canceled'):continue
        po[r['suppliercode']].append((r,e))
    coverage['supplier']=sum(map(len,po.values())) if asl else 0
    for code,records in po.items():
        if asl and (code not in asl or asl[code][0]['status'].lower()!='approved'):
            orders={r['pono'] for r,e in records}; evidence=[e for r,e in records[:5]]
            if code in asl:evidence.append(asl[code][1])
            else:evidence.append(next(iter(asl.values()))[1])
            f('supplier',code,f"{records[0][0].get('supplier',code)}: {len(orders)} purchase orders; approval not found in supplied approved list. Verify scope and exceptions.",evidence)
    drawings={}
    for r,e in rows_for(tables,['drawingno','rev','partno','status']):
        if r['status'].lower()!='current' or not r.get('partno'):continue
        drawings[r['partno']]=(r,e); coverage['design']+=1
        if 'apw' in r.get('designsource','').lower(): f('design',r['partno'],f"Design source is {r['designsource']}; verify whether design controls apply.",[e],'medium')
    seen=set()
    for r,e in rows_for(tables,['parentitem','parentrev','componentitem']):
        p=r['parentitem']; rev=r['parentrev']
        if not p or (p,rev) in seen:continue
        seen.add((p,rev));
        if p in drawings:
            coverage['revision']+=1; d,de=drawings[p]
            if d['rev']!=rev: f('revision',p,f"ERP revision {rev} differs from current drawing revision {d['rev']}. Verify release and affected orders.",[de,e])
    for r,e in rows_for(tables,['auditno','planned','status','reportref']):
        if not r.get('planned'):continue
        coverage['audit']+=1
        try:
            dt=datetime.strptime(r['planned'],'%b %Y'); planned=date(dt.year,dt.month,calendar.monthrange(dt.year,dt.month)[1])
        except ValueError: planned=day(r['planned'])
        if planned and planned<asof and (not r['reportref'] or not r['status']): f('audit',r['auditno'],f"{r.get('processarea','Audit')} planned for {r['planned']}; completion or report reference missing.",[e],'medium')
    missing=[]; known=0
    for r,e in rows_for(tables,['name','dept','role','iso9001awareness']):
        if not r.get('dept') or not r.get('role'):continue
        coverage['training']+=1
        if not r['iso9001awareness'] or r['iso9001awareness'] in ('-','[TBD]'):missing.append(e)
        else:known+=1
    if missing:f('training','ISO awareness',f"{len(missing)} of {coverage['training']} listed employees lack an awareness entry; confirm how awareness is demonstrated.",missing[:12],'medium')
    return dict(as_of=str(asof),documents=docs,findings=findings,coverage=coverage,errors=errors,entities=entities)

def plan(findings,budget,hours):
    # Exact subset enumeration for small groups; estimates are editable assumptions, never evidence of closure.
    cfg={'calibration':(350,5,9),'supplier':(100,3,7),'revision':(150,4,8),'audit':(250,8,6),'design':(50,2,4),'training':(100,4,4)}
    groups=[]
    for k,(cost,h,weight) in cfg.items():
        fs=[x for x in findings if x['check']==k]
        if fs:groups.append(dict(key=k,title=CHECKS[k][1],cost=cost,hours=h,impact=weight*len(fs),count=len(fs)))
    feasible=[]
    for mask in range(1<<len(groups)):
        items=[g for i,g in enumerate(groups) if mask>>i&1]; c=sum(g['cost'] for g in items); h=sum(g['hours'] for g in items); score=sum(g['impact'] for g in items)
        if c<=budget and h<=hours:feasible.append((score,-c,-h,items))
    score,c,h,items=max(feasible,key=lambda x:x[:3]);return dict(actions=items,cost=-c,hours=-h,impact=score,assumptions='Illustrative USD preparation effort only; no actual remediation or certification cost. Human approval required.')
