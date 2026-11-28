"""V3 presentation and grounding helpers; all decisions remain review candidates."""
from investigation import trace
from hashlib import sha256
import json

def case_evidence(context, retrieved, limit=12):
    """Reserve space for primary sources of deterministic findings before lexical results."""
    if not context:return retrieved[:limit]
    ordered=[];seen=set()
    def add(e):
        key=(e['doc'],e['location'])
        if key not in seen and len(ordered)<limit:
            seen.add(key);ordered.append(e)
    for f in sorted(context['flags'],key=lambda f:-len(f['evidence'])):
        for e in f['evidence']:add(e)
    for f in context['facts']:
        for e in f['evidence']:add(e)
    for event in context['events']:
        for e in event['evidence']:add(e)
    for e in retrieved:add(e)
    return ordered

def grounded_checks(context, evidence):
    if not context:return []
    index={(e['doc'],e['location']):f'E{i+1}' for i,e in enumerate(evidence)}
    result=[]
    for f in context['flags']:
        refs=[index.get((e['doc'],e['location'])) for e in f['evidence']]
        if refs and all(refs):result.append({'title':f['title'],'detail':f['detail'],'refs':list(dict.fromkeys(refs))})
    return result

def focused_paths(graph, subject, mode='direct'):
    root=subject.split(':',1)[1] if subject.startswith('supplier:') else subject
    nodes={n['id']:n for n in graph['nodes']}
    if root not in nodes and subject.startswith('supplier:'):
        root=next((k for k in nodes if k.lower()=='supplier:'+root.lower()),root)
    if root not in nodes:return {'root':root,'paths':[],'notice':'No graph entity resolved for this case.'}
    paths=trace(graph,root,{'direct':1,'exposure':2,'network':3}[mode])
    if mode=='exposure':paths=[p for p in paths if p['hops']==1 or p['kind'] in ('equipment','instrument','supplier','component','product','batch')]
    return {'root':root,'paths':paths,'notice':'Direct links and broader associations are not proof of affected output. Inspect the evidence for every step.'}

def unique_web(docs):
    out=[];seen=set()
    for d in sorted(docs,key=lambda d:(len(d['name']),d['name'])):
        key=sha256(json.dumps([' '.join(b['text'].split()) for b in d['blocks']],ensure_ascii=False).encode()).hexdigest()
        if key not in seen:out.append(d);seen.add(key)
    return out


def case_conclusion(context):
    if not context:return None
    if context['id'].startswith(('finding:','ledger:')):
        return {'title':'Evidence-led conclusion','detail':'The supplied records raise a review candidate. Confirm applicability, actual current status and corrective evidence; date mentions are not proof of causation or completion.'}
    if context['id'].startswith('CC-'):
        return {'title':'Evidence-led conclusion','detail':'This reconstruction has not established a proven root cause. Treat recorded calibration status and scan-derived dates separately from verified measurements; do not infer causation from later oven readings. Review originals and determine containment and corrective action.'}
    if context['id'].startswith('supplier:'):
        return {'title':'Evidence-led conclusion','detail':'A recorded certificate-status discrepancy requires review. Certificate expiry alone does not prove supplier disqualification; verify renewal and approval basis.'}
    return None
