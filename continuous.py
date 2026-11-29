"""Portable record rules and evidence change tracking. No model calls, no company IDs.
Only explicit, supported table schemas are interpreted; unknown documents remain searchable.
"""
import hashlib,json,re,calendar
from collections import defaultdict
from datetime import date
from engine import rows_for,day,key

FIELDS={
 'calibrationdue':('calibration','7.1.5','Calibration due'),
 'certificateexpiry':('supplier','8.4','Certificate expiry'),
 'supplierreviewdue':('supplier','8.4','Supplier review due'),
 'maintenancedue':('process','8.5','Maintenance due'),
 'auditdue':('audit','9.2','Audit due'),
 'qualificationexpiry':('competence','7.2','Qualification expiry'),
 'approvedrevision':('revision','8.5','Approved revision'),
 'supplierapproval':('supplier','8.4','Supplier approval'),
 'equipmentcapacity':('process','8.5','Equipment capacity'),
}
DATE_FIELDS={k for k in FIELDS if k.endswith(('due','expiry'))}

def digest(value):return hashlib.sha256(json.dumps(value,sort_keys=True,ensure_ascii=False).encode()).hexdigest()

def month_end(value):
    d=day(value)
    if d:return d
    if re.fullmatch(r'\d{4}-\d{2}',value or ''):
        y,m=map(int,value.split('-'))
        if 1<=y<=9999 and 1<=m<=12:return date(y,m,calendar.monthrange(y,m)[1])
    return None

def facts(tables,asof):
    """Canonical claims, native tables, and explicit scoped assertions. Unknown start dates are not inferred."""
    out=[]
    def add(entity,field,value,e,scope='default',start=None,end=None,source='native',planned=False):
        entity=entity.strip();value=value.strip();scope=scope.strip() or 'default'
        if not entity or not value or field not in FIELDS:return
        if start and start>asof or end and end<asof:return
        out.append({'entity':entity,'field':field,'value':value,'scope':scope,'effective_from':str(start) if start else None,'effective_to':str(end) if end else None,'source':source,'planned':planned,'evidence':e})
    for r,e in rows_for(tables,['tag','equipment','nextpm','status']):
        if not r['equipment'] or re.search(r'retired|disposed|scrapped|decommission',r['status'],re.I):continue
        add(r['tag'],'maintenancedue',r['nextpm'],e,planned=True)
    for r,e in rows_for(tables,['code','supplier','nextreview','status']):
        if r['status'].strip().lower()=='approved':add(r['code'],'supplierreviewdue',r['nextreview'],e,planned=True)
    # Existing native rules already flag these expiries. They are included in the horizon, not duplicated.
    for r,e in rows_for(tables,['id','instrument','due','status']):
        if r['instrument'] and not re.search('no cal required|never',r['status'],re.I):add(r['id'],'calibrationdue',r['due'],e)
    for r,e in rows_for(tables,['code','supplier','certno','certexpiry']):
        if r['certno']:add(r['code'],'certificateexpiry',r['certexpiry'],e,r['certno'])
    # Portable register: exact known field names, explicit scope and optional validity dates.
    for r,e in rows_for(tables,['entityid','field','value']):
        field=key(r['field']);raw_start=r.get('effectivefrom','');raw_end=r.get('effectiveto','');start=day(raw_start);end=day(raw_end)
        if (raw_start and not start) or (raw_end and not end) or (start and end and start>end):continue
        add(r['entityid'],field,r['value'],e,r.get('scope','default'),start,end,'portable')
    return out

def checks(tables,asof,*,extra_claims=()):
    claims=facts(tables,asof)+list(extra_claims); groups=defaultdict(list);out=[];deadlines=[]
    for f in claims:groups[(f['entity'].casefold(),f['field'],f['scope'].casefold())].append(f)
    for _,fs in sorted(groups.items()):
        f=fs[0];field=f['field'];entity=f['entity'];scope=f['scope'];check,clause,label=FIELDS[field];subject=f'{entity} / {label}'+(' / '+scope if scope!='default' else '')
        # Date values normalize timestamps, so equivalent representations never create conflicts.
        values={str(month_end(x['value'])) if field in DATE_FIELDS and month_end(x['value']) else ' '.join(x['value'].casefold().split()) for x in fs}
        ev=[x['evidence'] for x in fs]
        caveat=' Includes user-mapped AI candidates; verify original source and scope.' if any(x.get('provenance') for x in fs) else ''
        portable=any(x['source']=='portable' for x in fs)
        if len(values)>1 and (portable or field in ('maintenancedue','supplierreviewdue')):
            out.append((check,subject+' / conflicting assertions',f'{label}: active supplied records contain differing values ({"; ".join(sorted(values))}). Verify applicable version and scope; do not assume the newer file is authoritative.'+caveat,ev,'high',clause))
        if field in DATE_FIELDS:
            for v in sorted(values):
                due=month_end(v)
                if not due:continue
                delta=(due-asof).days
                deadlines.append({'subject':subject,'due':str(due),'days':delta,'state':'overdue' if delta<0 else 'due_today' if delta==0 else 'due_soon' if delta<=30 else 'upcoming','evidence':[x['evidence'] for x in fs if month_end(x['value'])==due],'ambiguous':len(values)>1})
            if len(values)==1 and (portable or field in ('maintenancedue','supplierreviewdue')):
                due=month_end(next(iter(values)))
                if due and due<asof:
                    out.append((check,subject,f'{label} recorded as {due}, before assessment date. Confirm completion, applicability and current records; the date alone does not establish nonconformity.'+caveat,ev,'medium',clause))
    return claims,out,sorted(deadlines,key=lambda x:(x['due'],x['subject']))

def snapshot(a,reviewed,scan_reviews=None,tasks=None):
    """Only hashes and review metadata persist, not additional copies of source text."""
    def semantic(f):
        return digest([re.sub(r'\b\d+ days overdue\b','overdue',f['message']),f['severity'],sorted((e['doc'],e['location'],digest(e.get('excerpt',''))) for e in f['evidence'])])
    return {'as_of':a['as_of'],'documents':{d['id']:{'name':d['name'],'hash':digest([d.get('sha'),d['status'],d['blocks'],(scan_reviews or {}).get(d['id'],{}).get('state')])} for d in a['documents'] if d['status']!='restricted'},'findings':{f['id']:{'subject':f['subject'],'hash':semantic(f),'state':f['review_state']} for f in reviewed},'tasks':{f['id']:{'subject':f['subject'],'hash':digest((tasks or {})[f['id']]),'state':(tasks or {})[f['id']]['stage'],'due':(tasks or {})[f['id']].get('due'),'due_state':'overdue' if (tasks or {})[f['id']].get('due') and (tasks or {})[f['id']]['due']<a['as_of'] and f['review_state']!='closed' else 'not overdue'} for f in reviewed if f['id'] in (tasks or {})},'deadlines':{digest([d['subject'],d['due']])[:16]:{'subject':d['subject'],'due':d['due'],'state':d['state']} for d in a.get('deadlines',[])}}

def changes(before,after):
    if not before:return []
    out=[]
    for category in ('documents','findings','deadlines','tasks'):
        a,b=before.get(category,{}),after.get(category,{})
        for ident in sorted(set(a)|set(b)):
            old,new=a.get(ident),b.get(ident);label=(new or old).get('subject',(new or old).get('name',ident))
            if old is None:kind='added'
            elif new is None:kind='no longer detected' if category=='findings' else 'removed'
            elif old==new:continue
            elif category=='findings' and old['state']=='closed' and new['state']!='closed':kind='review reopened'
            else:kind='changed'
            out.append({'category':category,'kind':kind,'subject':label,'id':ident,'before':old,'after':new})
    return out

EVENT_TYPES={'production':'Production recorded','shipment':'Shipment recorded','complaint':'Complaint recorded','logstart':'Available log starts','logend':'Available log ends','calibrationdue':'Recorded calibration due','investigationopened':'Investigation opened','correctiveaction':'Corrective action recorded','effectivenessreview':'Effectiveness review recorded'}

def event_ledgers(tables,asof):
    """Opt-in event ledger for arbitrary case IDs. Only compare like entity and scope."""
    ledgers=defaultdict(list); findings=[]
    for r,e in rows_for(tables,['caseid','eventtype','eventdate','entityid']):
        kind=key(r['eventtype']);when=day(r['eventdate']);cid=r['caseid'].strip();entity=r['entityid'].strip();scope=r.get('scope','').strip() or 'default'
        if not cid or not entity or kind not in EVENT_TYPES or not when:continue
        ledgers[cid].append({'date':str(when),'label':EVENT_TYPES[kind]+' · '+entity,'kind':'declared event','note':r.get('note','')[:500]+' · Scope: '+scope+'; reported record, not independently verified.','evidence':[e],'future':when>asof,'type':kind,'entity':entity,'scope':scope})
    for cid,events in ledgers.items():
        groups=defaultdict(list)
        for ev in events:
            # Future declared events may be useful context, not observations of completed work.
            if not ev['future']:groups[(ev['entity'].casefold(),ev['scope'].casefold())].append(ev)
        for _,group in groups.items():
            entity=group[0]['entity'];scope=group[0]['scope'];by=defaultdict(list)
            for ev in group:by[ev['type']].append(ev)
            for kind in ('production','shipment'):
                ds={ev['date'] for ev in by[kind]}
                if len(ds)>1:
                    findings.append(('process',f'{cid} / {entity} / {scope} / {kind} dates',f'Declared {kind} dates disagree ({", ".join(sorted(ds))}) within the same entity and scope. Check whether records describe distinct events.',[x for ev in by[kind] for x in ev['evidence']],'medium','8.5'))
            start={ev['date'] for ev in by['logstart']};end={ev['date'] for ev in by['logend']};prod={ev['date'] for ev in by['production']}
            if len(start)==len(end)==len(prod)==1:
                lo,hi,when=next(iter(start)),next(iter(end)),next(iter(prod))
                if lo>hi or not lo<=when<=hi:
                    findings.append(('process',f'{cid} / {entity} / {scope} / log coverage',f'Declared production date {when} and log window {lo} to {hi} do not establish matching coverage. Verify event scope and original records; no causal inference.',[x for kind in ('production','logstart','logend') for ev in by[kind] for x in ev['evidence']],'high','8.5'))
    return dict(ledgers),findings
