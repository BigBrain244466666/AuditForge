"""Evidence-first quality intelligence. All checks are preparation aids, not ISO determinations."""
import hashlib, re, json, itertools
from datetime import date
from collections import defaultdict, deque
from engine import analyze, rows_for, key, day, AREAS, extract

CATALOG = {
'4.1':('Context','context','Identify internal and external conditions and relevant risks.'),
'4.2':('Interested parties','context','Identify relevant customer and stakeholder requirements.'),
'4.3':('QMS scope','scope','Review boundaries, scope and design applicability.'),
'4.4':('Processes','process','Identify processes and their interactions.'),
'5.1':('Leadership','leadership','Establish accountable leadership and quality responsibilities.'),
'5.2':('Quality policy','policy','Review approved policy and communication evidence.'),
'5.3':('Responsibilities','leadership','Identify process owners and delegated responsibilities.'),
'6.1':('Risks and opportunities','risk','Review identified risks and planned responses.'),
'6.2':('Quality objectives','objectives','Review measurable objectives and monitoring.'),
'6.3':('Changes','change','Review planning and control of changes.'),
'7.1':('Resources','resource','Review resources needed to support operations.'),
'7.1.5':('Measurement resources','calibration','Review calibration and measurement validity.'),
'7.2':('Competence','competence','Review evidence that personnel are competent.'),
'7.3':('Awareness','training','Review quality awareness records.'),
'7.4':('Communication','communication','Review relevant communication practices.'),
'7.5':('Documented information','document','Review approval, availability and version control.'),
'8.1':('Operational planning','process','Review manufacturing planning and controls.'),
'8.2':('Customer requirements','customer','Review customer specifications and communications.'),
'8.3':('Design and development','design','Determine applicability and review design controls.'),
'8.4':('External providers','supplier','Review supplier approval and control.'),
'8.5':('Production control','revision','Review released revisions and production controls.'),
'8.6':('Release','release','Review inspection and release evidence.'),
'8.7':('Nonconforming outputs','ncr','Review disposition and control of nonconforming product.'),
'9.1':('Monitoring and evaluation','objectives','Review performance monitoring and evaluation.'),
'9.2':('Internal audit','audit','Review completed audits and evidence of results.'),
'9.3':('Management review','management','Review decisions and actions from management review.'),
'10.1':('Improvement','improvement','Review improvement opportunities and activities.'),
'10.2':('Corrective action','corrective','Review investigation, actions and effectiveness.'),
'10.3':('Continual improvement','improvement','Review evidence of ongoing improvement.')}
# A mapping is a candidate evidence relationship, not an equivalence between standards.
CROSSWALK={'calibration':[('AS9100','7.1.5','partial'),('IATF 16949','7.1.5','partial')], 'competence':[('ISO 14001','7.2','partial'),('ISO 45001','7.2','partial')], 'document':[('ISO 14001','7.5','partial'),('ISO 45001','7.5','partial')], 'audit':[('ISO 14001','9.2','partial'),('ISO 45001','9.2','partial')], 'management':[('ISO 14001','9.3','partial'),('ISO 45001','9.3','partial')]}
GROUPS={
'calibration':('Measurement control',350,5,10,[], 'Quality / maintenance','Review applicability; arrange calibration; assess affected measurements; record disposition and approval.'),
'competence':('Competence verification',120,4,7,[], 'HR / production','Verify qualifications and supervised work; plan training; record competence evaluation.'),
'supplier':('Supplier controls',100,3,8,[], 'Purchasing','Review supplier scope, evaluate approval evidence and contain affected receipts.'),
'revision':('Engineering release reconciliation',150,4,9,[], 'Engineering','Reconcile released drawing and ERP BOM; investigate affected work orders; approve changes.'),
'design':('Design applicability review',50,2,5,[], 'Engineering / management','Confirm scope and design responsibility; plan design controls where applicable.'),
'document':('Document control',120,4,5,[], 'Quality','Review draft procedures, approve controlled revisions and withdraw obsolete copies.'),
'scope':('QMS scope review',80,3,5,['design'], 'Management','Review scope and applicability against activities; approve the scope.'),
'risk':('Risk planning',100,3,5,[], 'Management','Review risks, assign actions and measure effectiveness.'),
'objectives':('Performance objectives',100,3,4,[], 'Management','Confirm current targets and monitoring, investigate performance gaps.'),
'training':('Quality awareness',100,4,4,['document'], 'HR','Deliver awareness training; verify understanding and record attendance.'),
'process':('Production process controls',150,5,6,['document'], 'Production','Review routings, process controls, traceability and evidence of implementation.'),
'ncr':('Nonconforming output review',120,4,8,[], 'Quality / production','Contain open issues; confirm authorized disposition and product traceability.'),
'corrective':('Corrective action investigation',180,5,9,['calibration','ncr'], 'Quality','Investigate cause without assuming causation, assign actions, verify effectiveness.'),
'audit':('Execute internal audit programme',250,8,7,['document'], 'Quality / trained auditors','Approve programme, assign impartial auditors, conduct audits and retain results.'),
'management':('Management review',100,2,5,['audit','objectives'], 'Leadership','Review performance and audit results; record decisions, resources and actions.'),
'claims':('Reconcile public claims',50,2,4,['calibration'], 'Management / marketing','Verify claims against records and correct unsupported statements.')}

def ref(d,b): return {'doc':d['id'],'file':d['name'],'location':b['location'],'excerpt':b['text'][:1500]}
def legacy_fingerprint(f): return hashlib.sha256(json.dumps([f['message'],f['evidence']],sort_keys=True).encode()).hexdigest()
def fingerprint(f):
    # Elapsed days are presentation, not a change in underlying evidence.
    message=re.sub(r'\b\d+ days overdue\b','overdue',f['message'])
    return hashlib.sha256(json.dumps([message,f['evidence']],sort_keys=True).encode()).hexdigest()
def build(path,asof,web_docs=(),vision_docs=(),extra_docs=(),*,extracted=None,extra_claims=()):
    extracted=extract(path) if extracted is None else extracted; a=analyze(path,asof,extracted); docs=a['documents']; _,tables,_=extracted
    docs.extend(extra_docs); docs.extend(web_docs); docs.extend(vision_docs)
    # Narrow applicability checks: don't claim a generic design-source mention is a nonconformity.
    byid={d['id']:d for d in docs}; findings=a['findings']; covered=defaultdict(list)
    def find(check,subject,message,ev,sev='medium',clause=None):
        clause=clause or next((c for c,v in CATALOG.items() if v[1]==check),'7.5')
        ev=list({(x['doc'],x['location']):x for x in ev}.values())
        if not ev:return
        findings.append(dict(id=hashlib.sha256((check+'|'+subject).encode()).hexdigest()[:14],check=check,clause=clause,subject=subject,title=GROUPS.get(check,(check,))[0],message=message,severity=sev,evidence=ev,status='requires_review'))
    def search(pattern,exclude_memo=True,limit=8,source=None):
        rx=re.compile(pattern,re.I); out=[]
        for d in docs:
            if d['status'] not in ('indexed','vision_extracted') or (not source and d.get('source_type')=='website') or (exclude_memo and 'status_memo' in d['name'].lower()) or (source and d.get('source_type','document')!=source):continue
            for b in d['blocks']:
                if rx.search(b['text']):out.append(ref(d,b));break
            if len(out)>=limit:break
        return out
    def table(req): return list(rows_for(tables,req))
    cal_versions=defaultdict(list)
    for r,e in table(['id','instrument','due','status']):
        if r.get('instrument'):cal_versions[r['id']].append((r,e))
    for identifier,versions in cal_versions.items():
        if len({(r.get('lastcal',''),r.get('due','')) for r,e in versions})>1:
            find('calibration',identifier+' / conflicting records','Multiple register entries disagree on last calibration or due date. Review source versions and approve the applicable record before relying on a date.',[e for r,e in versions],'high')
    # Match native supplier notices by exact certificate identifier and explicit expiry.
    # A stale certificate is a review trigger, not automatic supplier disqualification.
    for r,e in table(['code','supplier','status','certno','iso9001status']):
        cert=r.get('certno','').strip()
        if not cert or not re.search(r'\bvalid\b',r['iso9001status'],re.I) or re.search(r'not valid|invalid|expired',r['iso9001status'],re.I):continue
        expiry=day(r.get('certexpiry')); sources=[]
        if expiry and expiry<asof:sources.append(e)
        for d in docs:
            if d['status']!='indexed' or d.get('source_type') or d['id']==e['doc']:continue
            for b in d['blocks']:
                t=re.sub(r'\s+',' ',b['text'])
                if not re.search(r'(?<![\w-])'+re.escape(cert)+r'(?![\w-])',t,re.I):continue
                # Require explicit expiry language near the exact identifier or date field.
                for m in re.finditer(r'(?:\bexpired\s+(?:on|since)|\bexpir(?:ed|ation date)\s*[:=]?|\b(?:échu|expiré)\s+(?:depuis|le)|\b(?:valid to|válido hasta|expiry date)\s*[:=]?)\s*(?:[^.]{0,35}?)(\d{4}-\d{2}-\d{2})',t,re.I):
                    dt=day(m.group(1))
                    if dt and dt<asof:
                        expiry=dt; sources.append(ref(d,b));break
        if sources:
            find('supplier',r['code'],f"{r['supplier']}: supplier register lists certificate {cert} as valid, but dated evidence indicates expiry {expiry}. Verify current certification or renewal, update the register and review the approval basis; expiry alone does not prove supplier disqualification.",[e]+sources,'high')
    for r,e in table(['name','dept','role','iso9001awareness']):
        if not r.get('dept') or not r.get('role'):continue
        ticket=r.get('welderticketwca',''); m=re.search(r'\d{4}-\d{2}-\d{2}',ticket)
        if 'lapsed' in ticket.lower():find('competence',r['name'],f'Welder qualification marked {ticket}; confirm current authorization.',[e],'high')
        elif m and day(m.group())<asof and ('exp' in ticket.lower() or 'valid' in ticket.lower()):find('competence',r['name'],f'Welder qualification date {m.group()} is past; confirm qualification validity and authorization.',[e],'high')
        if 'cmm' in r['role'].lower() and not r.get('cmm'):find('competence',r['name'],'CMM role has no corresponding competence entry in the training matrix.',[e],'high')
        covered['competence'].append(e);covered['training'].append(e)
    for r,e in table(['ncrno','opened','partitem','status']):
        opened=day(r['opened']); closed=day(r.get('closed')); covered['ncr'].append(e)
        if opened and opened<=asof and (not closed or closed>asof) and r['status'].lower()=='open':
            elapsed=(asof-opened).days
            find('ncr',r['ncrno'],f"Open nonconformance for {r['partitem']}: {r.get('description','')}. Open {elapsed} days; review containment and authorized disposition.",[e],'high' if elapsed>30 else 'medium')
    for d in docs:
        if d['status']!='indexed' or 'status_memo' in d['name'].lower():continue
        blocks=d['blocks']; text='\n'.join(b['text'] for b in blocks)
        if re.search(r'Corrective Action Request \(CAR\)',text,re.I):
            vals={b['text'].split(' | ',1)[0]:b for b in blocks if ' | ' in b['text']}; due=day(vals.get('Due Date',{}).get('text','').split(' | ')[-1]); subject=vals.get('CAR Number',{}).get('text','').split(' | ')[-1]
            if due and due<asof and not re.search(r'(?im)^Corrective Action:[ \t]+\S[^\n]+',text):
                ev=[ref(d,b) for b in blocks if any(q in b['text'] for q in ('Due Date','CAR Number','Corrective Action:','Root Cause:'))];find('corrective',subject,'Corrective action request past its due date; completion/effectiveness evidence not found in this form.',ev,'high')
        if re.search(r'(?i)\bQP-\d+\b',text) and re.search(r'(?i)(?:^|[_ -])draft(?:[_ .-]|$)',d['name']):
            b=next((b for b in blocks if re.search('draft',b['text'],re.I)),None) or next((b for b in blocks if re.search(r'QP-\d+',b['text'])),None)
            if b:find('document',d['name'],'Draft-labelled procedure located; confirm approval and controlled release before use.',[ref(d,b)])
    exclusion=search(r'(?:design and development.*(?:is excluded|excluded)|excluded.*customer.supplied drawings)',limit=6)
    for f in findings:
        if f['check']=='design' and exclusion:
            f['message'] += ' The quality manual also claims design exclusion. Compare the documented design responsibility with this proposed scope.'
            f['evidence'].extend(exclusion[:3])
    for r,e in table(['action','description','clause','owner','target','status']):
        clause=r['clause'].split(' ')[0]; target=day(r['target']); cat=CATALOG.get(clause)
        if not cat:continue
        check=cat[1]; covered[check].append(e)
        if target and target<asof and r['status'].lower()!='done' and check in ('scope','risk','process','management','document'):
            find(check,r['action'],f"Project action '{r['description']}' was recorded as {r['status']} in the supplied project plan; target {target}. Verify current completion evidence.",[e],clause=clause)
    obj=table(['objective','target','jan','feb']); covered['objectives'] += [e for r,e in obj]
    if obj:
        current=[]; years=[]
        for d,s,rs in tables:
            if any('quality objectives' in ' '.join(r).lower() for _,r in rs[:3]):
                for _,r in rs[:3]:years.extend(int(y) for y in re.findall(r'\b20\d{2}\b',' '.join(r)))
        if years and max(years)<asof.year:find('objectives','Current objectives',f'Objective tracking found for {max(years)}; no current-year objective table identified by this parser. Review current objectives and results.',[e for r,e in obj[:4]])
    patterns={'context':r'company overview|interested parties|risks \(half-page','scope':r'quality management system.*scope|scope of (the )?quality management system','process':r'production control|routing AMB|process map','leadership':r'quality coordinator|organi[sz]ational chart','policy':r'quality policy','risk':r'risks \(half-page|risks and opportunities','change':r'engineering change notice|ECN-\d','resource':r'equipment list|machine list','calibration':r'calibration register','communication':r'communication|customer feedback','document':r'control of documented information','customer':r'customer requirements|purchase order|customer complaint','design':r'design source|design and development','supplier':r'approved supplier list','revision':r'drawing register|engineering BOM','release':r'final inspection and release|first article inspection','audit':r'internal audit schedule','management':r'management review agenda','corrective':r'corrective action request|corrective action procedure','improvement':r'continuous improvement|improvement opportunities'}
    for k,p in patterns.items():covered[k].extend(search(p,limit=5))
    # Public statements are not evidence of implementation. Only compare directly observed claims.
    public=search(r'all (?:our )?(?:gauges|instruments|measuring equipment|inspection equipment).*calibrat|full calibration traceability',source='website',limit=5)
    gaps=[f for f in findings if f['check']=='calibration']
    if public and gaps:find('claims','Calibration claim','Public calibration claim conflicts with supplied register entries; verify claim scope and dates.',public+[e for f in gaps for e in f['evidence']][:8],'high','7.1.5')
    audit_claim=search(r'regularly reviews.*internal audit results',source='website',limit=3)
    audit_gaps=[f for f in findings if f['check']=='audit']
    if audit_claim and audit_gaps:find('claims','Internal audit claim','Website describes regular review of internal audit results, while the supplied schedule has overdue entries without completion/report references. Check whether other audit records exist.',audit_claim+[e for f in audit_gaps for e in f['evidence']][:9],'medium','9.2')
    machines=table(['tag','equipment','capacitysize','status'])
    laser_claim=search(r'\b\d+(?:\.\d+)?\s*kW\s+(?:fibre|fiber) laser',source='website',limit=3)
    for r,e in machines:
        if 'laser' not in r['equipment'].lower():continue
        actual=re.search(r'(\d+(?:\.\d+)?)\s*kW',r['capacitysize'],re.I)
        if actual and laser_claim:
            advertised=re.search(r'(\d+(?:\.\d+)?)\s*kW',laser_claim[0]['excerpt'],re.I)
            if advertised and float(advertised.group(1))!=float(actual.group(1)):find('claims',r['tag']+' / laser specification',f'Website advertises {advertised.group(1)} kW; equipment register records {actual.group(1)} kW. Verify current capacity and public description.',laser_claim+[e],'medium','7.1')
    # Graph: entities are resolved by exact business identifiers; no causal inference from co-occurrence.
    nodes={}; edges={}
    def node(id,kind,label=None):nodes.setdefault(id,{'id':id,'kind':kind,'label':label or id});return id
    def link(x,y,rel,e,confidence='direct'):
        if x==y:return
        node(x,'record');node(y,'record'); k=(x,y,rel)
        edges.setdefault(k,dict(source=x,target=y,relation=rel,provenance='source-record',confidence=confidence,evidence=[]))
        if e and e not in edges[k]['evidence']:edges[k]['evidence'].append(e)
    def ids(text):return list(dict.fromkeys(re.findall(r'\b(?:AV-CAL-\d+|EQ-\d+|AMB-\d+|J-\d{2}-\d+|CC-\d{2}-\d+|NCR-\d{2}-\d+|CAR-\d{2}-\d+|PO-\d{2}-\d+)\b',text)))
    def typed(i):return node(i,'instrument' if i.startswith('AV-CAL') else 'equipment' if i.startswith('EQ') else 'product' if i.startswith('AMB') else 'batch' if i.startswith('J-') else 'issue' if i.startswith(('CC-','NCR-','CAR-')) else 'order')
    for r,e in table(['id','instrument','due','status']):
        i=node(r['id'],'instrument',r['id']+' · '+r['instrument']);covered['calibration'].append(e)
        for j in ids(r.get('usedfor','')+' '+r['instrument']):link(i,typed(j),'used_for_or_on',e)
    for r,e in table(['ncrno','opened','partitem','status']):
        i=typed(r['ncrno'])
        for j in ids(' '.join([r['partitem'],r.get('jobpo',''),r.get('complaintcarref','')])):link(i,typed(j),'recorded_against',e)
    for r,e in table(['pono','suppliercode','item','status']):
        if not r.get('suppliercode') or not r.get('item'):continue
        s=node('supplier:'+r['suppliercode'],'supplier',r.get('supplier',r['suppliercode'])); p=typed(r['pono']);it=node('item:'+r['item'],'component',r['item']);link(s,p,'supplied_order',e);link(p,it,'ordered_component',e)
    for d,s,rs in tables:
        if re.fullmatch(r'AMB-\d+',s):
            for n,r in rs:
                b=next((b for b in d['blocks'] if b['location']==f'{s} row {n}'),None)
                if not b:continue
                if r and r[0].isdigit():
                    for j in ids(' '.join(r)):link(typed(s),typed(j),'routing_reference',ref(d,b))
                    if len(r)>2 and re.match(r'^(?:RM|HW|PC|CN)-',r[1]):link(typed(s),node('item:'+r[1],'component',r[1]),'bom_component',ref(d,b))
    # Explicit co-occurrence within investigation documents, labelled as such.
    for d in docs:
        if d['status']!='indexed' or not re.search(r'investigation[_ ]notes|complaint',d['name'],re.I):continue
        allids=ids(' '.join(b['text'] for b in d['blocks'])); complaints=[i for i in allids if i.startswith('CC-')]
        for c in complaints:
            for b in d['blocks']:
                for j in ids(b['text']):
                    if j!=c:link(typed(c),typed(j),'mentioned_in_investigation',ref(d,b),'document-level association')
                # Match exact named instrument alias from register, rather than inventing an ID.
                for r,e in table(['id','instrument','due','status']):
                    aliases=re.findall(r'\b[A-Z]{2}-\d{2}\b',r['instrument'])
                    if any(re.search(r'\b'+re.escape(alias)+r'\b',b['text'],re.I) for alias in aliases):link(typed(c),typed(r['id']),'investigation_mentions_instrument',ref(d,b),'possible association')
    # Explicit associations from scan transcriptions remain unverified candidate evidence.
    # Join only known manufacturing identifiers and explicit labelled fields / BOM rows.
    supplier_names={re.sub(r'[^a-z0-9]','',n['label'].lower().split()[0]):n['id'] for n in nodes.values() if n['kind']=='supplier' and n['label']}
    for d in vision_docs:
        if d.get('source_type')!='ai_transcription' or d['status']!='vision_extracted':continue
        title=d['name'].lower()
        for b in d['blocks']:
            text=b['text'];e=ref(d,b)
            if re.search(r'travell?er',title):
                batch=re.search(r'(?:job\s*(?:no|number)[.:* ]+)(J-\d{2}-\d+)',text,re.I)
                part=re.search(r'(?:part(?: number)?[.:* ]+)(AMB-\d+)',text,re.I)
                if batch and part:link(typed(batch.group(1)),typed(part.group(1)),'traveller_identifies_product',e,'unverified scan transcription')
            if re.search(r'bom|bill of materials',title):
                part=re.search(r'\bAMB-\d+\b',title.upper()) or re.search(r'\bAMB-\d+\b',text)
                if not part:continue
                for m in re.finditer(r'\|\s*((?:RM|HW|PC|CN)-[A-Z0-9-]+)\s*\|([^|\n]*)\|([^|\n]*)\|([^|\n]*)\|([^|\n]*)\|',text):
                    item=node('item:'+m.group(1),'component',m.group(1));link(typed(part.group()),item,'bom_component',e,'unverified scan transcription')
                    name=re.sub(r'[^a-z0-9]','',m.group(5).strip().lower());sid=supplier_names.get(name)
                    if sid:link(sid,item,'bom_names_supplier',e,'unverified scan transcription')
    # Promote narrow, source-supported temporal observations to the same review workflow.
    # A missing window is not proof that no other log exists; related existing calibration
    # findings are not counted again. Native-only builds preserve their original subjects.
    if vision_docs:
        from investigation import cases, reconstruct
        provisional={'documents':docs,'findings':findings,'graph':{'nodes':list(nodes.values()),'edges':list(edges.values())}}
        for case in cases(provisional):
            if case['kind']!='complaint':continue
            case_result=reconstruct(provisional,case['id'],asof)
            for title,kinds,clause in [('Coating evidence review',{'temporal_gap','uncertain'},'8.5'),('Shipment date reconciliation',{'conflict'},'8.6')]:
                flags=[x for x in case_result['flags'] if x['kind'] in kinds and x['evidence']]
                if not flags:continue
                before=len(findings);find('process',case['id']+' / '+title,' '.join(x['detail'] for x in flags),[e for x in flags for e in x['evidence']],'high' if clause=='8.5' else 'medium',clause)
                if len(findings)>before:findings[-1]['case_id']=case['id']
    from continuous import checks, event_ledgers
    claims_v4, findings_v4, deadlines = checks(tables,asof,extra_claims=extra_claims)
    ledgers, event_findings = event_ledgers(tables,asof)
    findings_v4 += event_findings
    for check,subject,message,ev,sev,clause in findings_v4:
        find(check,subject,message,ev,sev,clause)
    a.update(structured_claims=claims_v4,deadlines=deadlines,event_ledgers=ledgers)
    for cid,events in ledgers.items():
        for event in events:
            e=event['evidence'][0];link(node('ledger:'+cid,'issue',cid),node('record:'+event['entity'],'record',event['entity']),'declared_event_entity',e,'declared record association')
            link(node('ledger:'+cid,'issue',cid),node('evidence:'+e['doc'],'evidence',e['file']),'declared_event_source',e)
    for claim in claims_v4:
        if claim['source']!='portable':continue
        entity=claim['entity'];ident=entity if entity in nodes else ('supplier:'+entity if 'supplier:'+entity in nodes else 'record:'+entity)
        e=claim['evidence'];link(node(ident,'record',entity),node('evidence:'+e['doc'],'evidence',e['file']),'structured_assertion_source',e)

    # Readiness map: evidence presence is not conformity. A human reviews each clause.
    clauses=[]
    for c,(title,check,summary) in CATALOG.items():
        fs=[f for f in findings if f['check']==check or f['clause']==c or (f['check']=='claims' and f['clause']==c) or (c=='7.2' and f['check']=='training')]
        ev=list({(e['doc'],e['location']):e for e in covered[check]+[e for f in fs for e in f['evidence']]}.values())[:20]
        status='partial' if fs else 'evidence_found' if ev else 'not_assessed'
        clauses.append(dict(clause=c,title=title,check=check,summary=summary,status=status,evidence=ev,findings=[f['id'] for f in fs]))
    for f in findings:
        f['legacy_fingerprint']=legacy_fingerprint(f);f['fingerprint']=fingerprint(f)
        f['action']=GROUPS.get(f['check'],('',0,0,0,[], 'Quality','Review evidence and resolve with approved records.'))[6]
        if 'maintenance due' in f['subject'].casefold():
            f['action']='Reconcile the equipment maintenance schedule against actual service records and applicable intervals; assess equipment condition and any affected production; arrange authorized maintenance if due and verify completion before requesting closure.'
        f['owner']=GROUPS.get(f['check'],('',0,0,0,[], 'Quality',''))[5]
        fid=node('finding:'+f['id'],'finding',f['title']+' · '+f['subject'])
        for i in ids(f['subject']):link(fid,typed(i),'concerns',f['evidence'][0])
        if f['check']=='supplier':link(fid,node('supplier:'+f['subject'],'supplier'),'concerns',f['evidence'][0])
        subject_base=f['subject'].split(' / ')[0]
        if 'record:'+subject_base in nodes:link(fid,'record:'+subject_base,'concerns',f['evidence'][0])
    # Deduplicate stable IDs (e.g. duplicate registers); retain the evidence.
    unique={}
    for f in findings:
        if f['id'] in unique:
            prev=unique[f['id']];prev['evidence']=list({(e['doc'],e['location']):e for e in prev['evidence']+f['evidence']}.values());prev['legacy_fingerprint']=legacy_fingerprint(prev);prev['fingerprint']=fingerprint(prev)
        else:unique[f['id']]=f
    a.update(documents=docs,findings=list(unique.values()),clauses=clauses,graph={'nodes':list(nodes.values()),'edges':list(edges.values())},mappings=[dict(iso_clause=c,standard=s,target=t,relation=r,provenance='prototype candidate / human verification required',confidence=None,valid_from='2015 edition baseline',valid_to=None,evidence=next(x['evidence'][:3] for x in clauses if x['clause']==c)) for c,(_,k,_) in CATALOG.items() for s,t,r in CROSSWALK.get(k,[])])
    return a

def impact(graph,start,depth=3):
    adj=defaultdict(list)
    for e in graph['edges']:
        if e['source'].startswith('finding:') or e['target'].startswith('finding:'):continue
        adj[e['source']].append((e['target'],e));adj[e['target']].append((e['source'],e))
    seen={start}; q=deque([(start,0)]); edges=[]
    while q and len(seen)<80:
        u,d=q.popleft()
        if d>=depth:continue
        for v,e in adj[u]:
            if v not in seen and len(seen)<80:seen.add(v);q.append((v,d+1));edges.append(e)
    return {'nodes':[n for n in graph['nodes'] if n['id'] in seen],'edges':edges,'disclaimer':'Possible operational exposure via documented associations, not confirmed impact or causation.'}

def optimize(findings,budget,hours,overrides=None):
    overrides=overrides or {}; groups=[]
    for k,(title,c,h,w,deps,owner,action) in GROUPS.items():
        fs=[f for f in findings if f['check']==k and f.get('review_state')!='closed']
        if not fs:continue
        o=overrides.get(k,{}); c=int(o.get('cost',c));h=int(o.get('hours',h));
        if min(c,h)<0 or max(c,h)>1000000:raise ValueError('Invalid estimates')
        groups.append(dict(key=k,title=title,cost=c,hours=h,impact=sum(w*(2 if f['severity']=='high' else 1) for f in fs),count=len(fs),findings=[f['id'] for f in fs],dependencies=deps,owner=owner,action=action))
    keys={g['key'] for g in groups}
    for g in groups:g['dependencies']=[d for d in g['dependencies'] if d in keys]
    best=(0,0,0,[])
    for mask in range(1<<len(groups)):
        chosen=[g for i,g in enumerate(groups) if mask>>i&1];c=sum(g['cost'] for g in chosen);h=sum(g['hours'] for g in chosen)
        if c>budget or h>hours:continue
        ks={g['key'] for g in chosen}
        if any(not set(g['dependencies'])<=ks for g in chosen):continue
        score=sum(g['impact'] for g in chosen)
        if (score,-c,-h)>best[:3]:best=(score,-c,-h,chosen)
    score,c,h,chosen=best; ordered=[]
    while chosen:
        ready=next((g for g in chosen if set(g['dependencies'])<={a['key'] for a in ordered}),None)
        if ready is None:break
        ordered.append(ready);chosen.remove(ready)
    return dict(actions=ordered,cost=-c,hours=-h,impact=score,groups=groups,assumptions='User-editable illustrative USD preparation estimates and heuristic risk weights; excludes physical work and independent certification. Optimization is exact for this finite group model. No actual gap is closed by a simulation.')
