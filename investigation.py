"""Deterministic case reconstruction. Dates and assertions are source-bound, never causal proof."""
import re
from datetime import date, datetime
from email.utils import parsedate_to_datetime
from collections import defaultdict, deque
from intelligence import ref

ISO=r'20\d{2}-\d{2}-\d{2}'
def dt(s):
    try:return date.fromisoformat(s[:10])
    except (ValueError,TypeError):return None

def iso_dates(s):return [x for x in (dt(v) for v in re.findall(ISO,s)) if x]
def has(s,term):return bool(re.search(r'(?<![\w-])'+re.escape(term)+r'(?![\w-])',s,re.I))
def normalized(s):return re.sub(r'[_\s-]+',' ',s.lower())
def doc_text(d):return '\n'.join(b['text'] for b in d['blocks'])
def eligible(a):return [d for d in a['documents'] if d['status'] in ('indexed','vision_extracted') and d.get('source_type')!='website' and 'DO_NOT_SHARE' not in d.get('path','').upper()]
def pipe(s):return [p.strip() for p in s.split('|')]
def md(s,year):
    if re.fullmatch(r'\d{1,2}/\d{1,2}',s):
        try:return date(year,*map(int,s.split('/')))
        except ValueError:pass
    return dt(s)

def cases(a):
    results=[]
    for n in a['graph']['nodes']:
        if re.fullmatch(r'CC-\d{2}-\d+',n['id']):results.append({'id':n['id'],'label':n['label'],'kind':'complaint'})
    for f in a['findings']:
        if f['check']=='supplier' and 'certificate' in f['message'].lower() and 'expiry' in f['message'].lower():results.append({'id':'supplier:'+f['subject'],'label':f['message'].split(':')[0]+' · certificate status','kind':'certificate'})
    for cid in sorted(a.get('event_ledgers',{})):
        results.append({'id':'ledger:'+cid,'label':cid+' · event ledger','kind':'ledger'})
    for f in a['findings']:
        results.append({'id':'finding:'+f['id'],'label':f['subject']+' · '+f['title'],'kind':'finding'})
    return results

class Case:
    def __init__(self,subject,asof):self.subject=subject;self.asof=asof;self.events=[];self.flags=[];self.actions=[];self.facts=[]
    def event(self,when,label,evidence,kind='record',note=''):
        if not when:return
        day=when.isoformat(); item={'date':day,'label':label,'kind':kind,'note':note,'evidence':evidence,'future':when>self.asof}
        if item not in self.events:self.events.append(item)
    def flag(self,title,detail,ev,kind='gap'):self.flags.append({'title':title,'detail':detail,'kind':kind,'evidence':ev})
    def result(self):return {'id':self.subject,'as_of':self.asof.isoformat(),'events':sorted(self.events,key=lambda x:(x['date'],x['label'])),'flags':self.flags,'actions':self.actions,'facts':self.facts,'notice':'Candidate reconstruction from supplied records. Dates inferred from partial scan dates are labeled. Unverified scan transcriptions and associations do not prove causation or conformity.'}

def complaint(a,subject,asof):
    c=Case(subject,asof); docs=eligible(a); inv=[]; complaint_docs=[]; lots=set(); parts=set(); aliases=set(); date_sent=None; ncr=[]; coat=[]; shipments=[]; logs=[]; calibrations=[]
    for d in docs:
        t=doc_text(d)
        if not has(t+' '+d['name'],subject):continue
        if re.search('investigation|root cause',normalized(d['name'])):inv.append(d)
        if d['name'].lower().endswith('.eml') and 'complaint' in normalized(d['name']):complaint_docs.append(d)
        if not d['name'].lower().endswith('.xlsx'):
            lots.update(re.findall(r'\bJ-\d{2}-\d+\b',t));parts.update(re.findall(r'\bAMB-\d+\b',t))
    for d in complaint_docs:
        for b in d['blocks']:
            t=b['text']; e=ref(d,b)
            if b['location']=='headers':
                m=re.search(r'^Date: (.+)$',t,re.M)
                if m:
                    try:date_sent=parsedate_to_datetime(m.group(1)).date();c.event(date_sent,'Complaint correspondence', [e])
                    except (TypeError,ValueError):pass
            m=re.search(r'(\d+)\s*(?:pcs|pieces|units)\s+have been rejected',t,re.I); q=re.search(r'\((\d+)\s*(?:pcs|pieces|units)\s+invoiced',t,re.I)
            if m and q:
                rejected,total=int(m.group(1)),int(q.group(1))
                if 0<=rejected<=total and total:c.facts.append({'label':'Reported rejects / lot quantity','value':f'{rejected} / {total}','detail':f'{rejected/total:.1%} reported rejected; other units not proven defective.','evidence':[e]})
    for d in inv:
        for b in d['blocks']:
            t=b['text'];e=ref(d,b)
            if re.search(r'date started',t,re.I):
                for day in iso_dates(t):c.event(day,'Investigation opened',[e])
            aliases.update(re.findall(r'\b[A-Z]{2}-\d{2}\b',t))
            if re.search(r'\b(?:maybe|suspect|possibly)\b',t,re.I):c.flag('Unconfirmed cause hypothesis',t,[e],'hypothesis')
    # Restrict to exact complaint in a row, then exact lot in its traveller.
    for d in docs:
        for b in d['blocks']:
            t=b['text'];e=ref(d,b);cols=pipe(t)
            if re.match(r'NCR-\d{2}-\d+',cols[0]) and has(t,subject) and len(cols)>6:
                day=dt(cols[1]);c.event(day,'Nonconformance recorded: '+cols[0],[e]);ncr.append((cols,e))
                lots.update(re.findall(r'\bJ-\d{2}-\d+\b',t));parts.update(re.findall(r'\bAMB-\d+\b',t))
                m=re.search(r'\bshipped\s+('+ISO+r')',t,re.I)
                if m:shipments.append((dt(m.group(1)),e));c.event(dt(m.group(1)),'Shipment date reported in NCR',[e])
    year=date_sent.year if date_sent else (dt(ncr[0][0][1]).year if ncr and dt(ncr[0][0][1]) else None)
    for d in docs:
        if d.get('source_type')!='ai_transcription':continue
        t=doc_text(d)
        if re.search(r'travell?er',normalized(d['name'])) and any(has(t+' '+d['name'],lot) for lot in lots):
            for b in d['blocks']:
                # Transcriptions may contain flattened markdown tables; delimit via pipes.
                e=ref(d,b)
                for m in re.finditer(r'\|\s*(Powder coat(?:ing)?|Ship(?:ping)?)\s*\|\s*(\d{1,2}/\d{1,2}|'+ISO+r')\s*\|([^\n]*?)(?=\|\s*\||\n|$)',b['text'],re.I):
                    raw=m.group(2); day=md(raw,year) if year else dt(raw)
                    if not day:continue
                    note='Unverified scan; '+('year inferred from linked complaint. ' if '/' in raw else '')+m.group(0)[:300]
                    c.event(day,'Powder coating recorded' if m.group(1).lower().startswith('powder') else 'Shipment recorded in traveller',[e],'scan',note)
                    if m.group(1).lower().startswith('powder'):coat.append((day,e,m.group(0)))
                    else:shipments.append((day,e))
        if re.search(r'(oven|cure).*log',normalized(d['name'])) and (any(has(t,x) for x in aliases) or 'powder coat' in normalized(t)):
            for b in d['blocks']:
                e=ref(d,b); txt=b['text']; found=[]
                for m in re.finditer(r'\|\s*(\d{1,2}/\d{1,2}|'+ISO+r')\s*\|\s*([^|\n]*)\|\s*([^|\n]*)\|\s*([^|\n]*)\|',txt):
                    day=md(m.group(1),year) if year else dt(m.group(1))
                    if not day:continue
                    found.append(day)
                    try:setpoint=float(m.group(3).strip());actual=float(m.group(4).strip())
                    except ValueError:continue
                    if actual<setpoint:c.event(day,f'Oven log: {actual:g} °C vs {setpoint:g} °C setpoint',[e],'scan','Not evidence of this lot without a batch link; tolerance and cure specification not verified.')
                if found:logs.append((min(found),max(found),e));c.event(min(found),'First available oven-log entry',[e],'scan','Unverified transcription; year inferred if omitted.')
    # Calibration register row joins by exact instrument aliases in investigation.
    for d in docs:
        if d.get('source_type'):continue
        for b in d['blocks']:
            p=pipe(b['text']);e=ref(d,b)
            if len(p)>=7 and re.fullmatch(r'AV-CAL-\d+',p[0]) and any(has(p[1],al) for al in aliases):
                due=dt(p[5]);calibrations.append((due,e,p[0],p[6]));c.event(due,'Calibration due: '+p[1],[e])
    for day,e,raw in coat:
        for first,last,le in logs:
            if day<first or day>last:c.flag('Cure date outside available log window',f'Traveller indicates coating on {day}; supplied log entries span {first} to {last}. Later temperatures do not establish this batch’s actual cure temperature.',[e,le],'temporal_gap')
        for due,ce,ident,status in calibrations:
            if due and due<day:c.flag('Measurement validity at production date',f'{ident} was due {due}, before recorded coating on {day}. Register status: {status or "not recorded"}. Investigate validity of readings and affected output; no causal conclusion.',[ce,e],'temporal_conflict')
        if '?' in raw:c.flag('Uncertain process reading','Traveller contains a question-mark notation. Confirm the original and applicable cure specification.',[e],'uncertain')
    if len({d for d,e in shipments if d})>1:c.flag('Shipment dates disagree','Different shipment dates appear in linked records: '+', '.join(sorted({d.isoformat() for d,e in shipments if d}))+'. Reconcile shipping and invoice evidence; they may describe different events.',[e for d,e in shipments],'conflict')
    if not coat:c.flag('Production date not resolved','No parsed coating operation from a linked traveller. Retrieve or verify the original scan.',[])
    if not logs:c.flag('Oven log not resolved','No parsed dated oven log entries available for this case.',[])
    c.actions=['Confirm immediate containment, customer notification and lot disposition; do not assume all lot units are defective.','Verify original scans, process specification and actual cure record for the production date. Do not backfill missing measurements.','Arrange instrument calibration and investigate previous measurement validity.','Document root-cause investigation, corrective action and effectiveness evidence for reviewer approval.']
    return c.result()

def supplier(a,subject,asof):
    c=Case(subject,asof); code=subject.split(':',1)[1]; f=next((f for f in a['findings'] if f['check']=='supplier' and f['subject']==code and 'certificate' in f['message'].lower()),None)
    if not f:return c.result()
    c.flag('Certification status mismatch',f['message'],f['evidence'],'conflict')
    m=re.search(r'certificate\s+([A-Z0-9-]+)',f['message']); cert=m.group(1) if m else None
    if cert:
        for d in eligible(a):
            for b in d['blocks']:
                if not has(b['text'],cert):continue
                t=re.sub(r'\s+',' ',b['text']);e=ref(d,b)
                for m in re.finditer(r'(?:expir(?:ation|y)(?: date)?|date d.expiration|échu depuis|valid to|válido hasta)\s*[|: ]*('+ISO+r')',t,re.I):c.event(dt(m.group(1)),'Certificate expiry recorded',[e],'scan' if d.get('source_type')=='ai_transcription' else 'record')
                if 'ASL row' in b['location']:
                    cols=pipe(b['text']);day=dt(cols[9]) if len(cols)>9 else None;c.event(day,'Supplier register evaluation',[e])
                if re.search(r'audit de renouvellement|renewal audit',t,re.I):
                    m=re.search(r'\bDate\s+('+ISO+r')',t,re.I)
                    if m:c.event(dt(m.group(1)),'Renewal notice issued',[e])
                    planned=re.search(r'(?:janvier|january)\s+(20\d{2})',t,re.I)
                    if planned:c.event(date(int(planned.group(1)),1,1),'Renewal audit planned for January',[e],'planned','Month only; day 1 is a sorting placeholder, not an appointment or proof of renewal.')
    c.actions=['Verify current certificate and any renewal or extension with issuer.','Update certificate status and re-evaluate supplier approval basis; expiry is not automatic disqualification.','Identify receipts and products relying on the affected supplier evidence; review risk and retain approval decision.']
    return c.result()

def reconstruct(a,subject,asof):
    if subject.startswith('ledger:'):return ledger_case(a,subject,asof)
    if subject.startswith('finding:'):return finding_case(a,subject,asof)
    if subject.startswith('supplier:'):return supplier(a,subject,asof)
    return complaint(a,subject,asof)

def trace(graph,subject,depth=3):
    """Shortest evidence paths; do not traverse finding nodes or unrelated reverse order paths without labeling."""
    ns={n['id']:n for n in graph['nodes']};adj=defaultdict(list)
    for e in graph['edges']:
        if e['source'].startswith('finding:') or e['target'].startswith('finding:'):continue
        adj[e['source']].append((e['target'],e,'forward'));adj[e['target']].append((e['source'],e,'reverse'))
    seen={subject};q=deque([(subject,[])]);out=[]
    while q and len(out)<60:
        u,path=q.popleft()
        if len(path)>=depth:continue
        for v,e,direction in adj[u]:
            if v in seen or len(out)>=60:continue
            seen.add(v); p=path+[{'from':u,'to':v,'relation':e['relation'],'confidence':e['confidence'],'direction':direction,'evidence':e['evidence'][:2]}];out.append({'target':v,'kind':ns.get(v,{}).get('kind','record'),'label':ns.get(v,{}).get('label',v),'hops':len(p),'path':p});q.append((v,p))
    return out


def finding_case(a,subject,asof):
    c=Case(subject,asof)
    f=next((f for f in a['findings'] if f['id']==subject.removeprefix('finding:')),None)
    if not f:return c.result()
    c.facts.append({'label':'Finding subject','value':f['subject'],'detail':f['title']+' · '+f['clause'],'evidence':f['evidence'][:5]})
    c.flag(f['title'],f['message'],f['evidence'],'candidate')
    seen=set()
    matching_deadlines=[x for x in a.get('deadlines',[]) if x['subject'].split(' / ')[0].casefold()==f['subject'].split(' / ')[0].casefold()]
    deadline_mentions={(e['doc'],e['location'],str(x['due'])) for x in matching_deadlines for e in x['evidence']}
    docs={d['id']:d for d in eligible(a)}
    for e in f['evidence']:
        d=docs.get(e['doc']);b=next((b for b in d['blocks'] if b['location']==e['location']),None) if d else None
        if not b:continue
        for when in sorted(set(iso_dates(b['text']))):
            marker=(e['doc'],e['location'],when)
            if marker in seen or (e['doc'],e['location'],str(when)) in deadline_mentions or len(c.events)>=40:continue
            seen.add(marker);c.event(when,'Date mentioned in '+e['file'],[e],'date mention','Date meaning requires source review; not necessarily the occurrence date.')
    for deadline in matching_deadlines:
        c.event(dt(deadline['due']),'Recorded deadline: '+deadline['subject'],deadline['evidence'],'deadline','Recorded obligation; completion not established.')
    c.actions=[f['action'],'Check applicable original records and reconcile contradictions.','Assign an owner and target date; retain actual implementation and effectiveness evidence for reviewer approval.']
    r=c.result();r['title']=f['subject'];r['notice']='General finding investigation: source-bound date mentions and supported rules, not an inferred sequence of causes. Review original records and applicable scope.'
    return r


def ledger_case(a,subject,asof):
    c=Case(subject,asof);cid=subject.removeprefix('ledger:');c.events=list(a.get('event_ledgers',{}).get(cid,[]))
    for f in a['findings']:
        if f['subject'].startswith(cid+' / ') and f['check']=='process':c.flag(f['title'],f['message'],f['evidence'],'candidate')
    c.actions=['Verify original event records and confirm matching case, entity and scope.','Resolve missing evidence and contradictory dates; do not infer completion or root cause.','Record proposed actions and submit actual corrective evidence for review.']
    r=c.result();r['notice']='General event ledger reconstruction. Dates and event types are declared in supplied records; no independently verified cause or completion.';return r
