"""Entity-aware, multilingual lexical retrieval; no network or embedding service required."""
import re, math, unicodedata
from collections import Counter, defaultdict
from intelligence import ref

STOP=set('a an the and or of in to for from with is are was were be been by as at on it its this that these those what how why which who should would could can do does did using use based identify compare investigate recommend each source sources evidence records document documents actual possible relevant status most significant first next provided company avonbrook iso 9001 2015'.split())
# Query concepts have explicit source-type routing, not company-specific filenames or answers.
ROUTES=[
 (r'\b(?:renewal|postponement|renewing|renouvellement|report[ée]?)\b',r'renouvellement|renewal|postpon|report'),
 (r'\b(?:certificate|certificat|certification)\b',r'(?:certificat|certificate).*iso.?9001|iso.?9001.*(?:certificat|certificate)|iso.?9001'),
 (r'\b(?:approved supplier|supplier register|supplier list|asl|fournisseurs approuv)\b',r'approved supplier|supplier list|supplier register|\basl\b'),
 (r'\b(?:production traveller|job traveller|traveller|traveler)\b',r'travell?er'),
 (r'\b(?:oven|cure|curing|temperature)\s+(?:temperature\s+)?log\b',r'oven log|cure log|temperature log|registre.*four'),
 (r'\b(?:calibration register|calibration log|gauge register)\b',r'calibration register|calibration log|gauge register'),
 (r'\b(?:investigation|root cause)\s*(?:notes|records|report)?\b',r'investigation|root cause'),
 (r'\b(?:customer complaint|complaint)\b',r'complaint|reclamation'),
]
def norm(s):return ''.join(c for c in unicodedata.normalize('NFKD',s.lower()) if not unicodedata.combining(c)).replace('_',' ')
def words(s):return {w for w in re.findall(r'[a-z0-9]+(?:-[a-z0-9]+)*',norm(s)) if len(w)>2 and w not in STOP and not w.isdigit()}
def ids(s):return set(re.findall(r'\b(?:[A-Z]{1,8}-){1,3}(?:[A-Z]*\d[A-Z0-9]*)\b',s.upper().replace('_',' ')))
def trim(s):
    return re.sub(r'Fictitious company created for the K-Dub Hacks 2026 FABIE challenge tracks\.\s*Not a real business\.\s*Sample document, not for payment\.','',s,flags=re.I)

def retrieve(a,question,finding=None,limit=12):
    q=norm(question); qt=words(question); anchors=ids(question)
    docs=[d for d in a['documents'] if d['status'] in ('indexed','vision_extracted') and d.get('source_type')!='website' and d.get('blocks') and 'DO_NOT_SHARE' not in d.get('path','').upper()]
    # Identify names/identifiers in the query from actual supplier/graph labels.
    for n in a.get('graph',{}).get('nodes',[]):
        if n.get('kind')=='supplier':
            name=norm(n.get('label','')).split()[0] if n.get('label') else ''
            if len(name)>3 and name in qt:anchors.add(name.upper())
    # Extend only from exact anchor-bearing sources or directly adjacent entities.
    expanded=set()
    for e in a.get('graph',{}).get('edges',[]):
        for x,y in [(e['source'],e['target']),(e['target'],e['source'])]:
            if x.upper() in anchors and not y.startswith(('finding:','document:','doc:')):expanded.update(ids(y))
    def contains(s,v):return bool(re.search(r'(?<![A-Z0-9])'+re.escape(v)+r'(?![A-Z0-9])',s.upper().replace('_',' ')))
    # When a focused source names an associated instrument or certificate, retain its identifier.
    for d in docs:
        if not anchors:break
        title=d['name']; text='\n'.join(b['text'] for b in d['blocks'])
        if any(contains(title,v) for v in anchors) or (len(d['blocks'])<=25 and any(contains(text,v) for v in anchors) and any(re.search(p,norm(title)) for _,p in ROUTES)):
            expanded.update(ids(text))
    expanded-=anchors
    # Avoid flooding retrieval with every identifier in a large register.
    if len(expanded)>50:expanded=set(sorted(expanded)[:50])
    df=Counter(); corpus=[]
    for d in docs:
        title=norm(d['name']); tw=words(title.replace('-',' ')); full='\n'.join(b['text'] for b in d['blocks']); aw={v for v in anchors if contains(full+' '+title,v)}
        for b in d['blocks']:
            text=b['text']; bt=words(trim(text)); df.update(bt); corpus.append((d,b,title,tw,aw,bt))
    N=max(1,len(corpus)); weight=lambda w:math.log(1+(N-df[w]+.5)/(df[w]+.5))
    active_routes=[(a,p) for a,p in ROUTES if re.search(a,q)]
    scored=[]
    for d,b,title,tw,aw,bt in corpus:
        t=trim(b['text']); block_anchors={v for v in anchors if contains(t,v)}; title_anchors={v for v in anchors if contains(title,v)}
        expanded_hits={v for v in expanded if contains(t+' '+title,v)}
        # Favor document names, rare words, exact identifiers, and direct evidence over generic boilerplate.
        score=sum(weight(w) for w in qt&bt)+1.8*sum(weight(w) for w in qt&tw)+20*len(block_anchors)+15*len(title_anchors)+5*len(aw)+min(12,3*len(expanded_hits))
        matches=[i for i,(_,p) in enumerate(active_routes) if re.search(p,title)]
        if matches:score+=10
        # Short title/header blocks alone rarely answer an investigation.
        if re.search(r'investigation|root cause',title) and (re.search(r'paragraph [1-4]$',b['location']) or 'table ' in b['location']):score*=.45
        if d.get('source_type')=='ai_transcription' and matches:score+=12
        if not t.strip() or len(t.replace('|','').strip())<10:continue
        if re.search(r'\b(?:gap assessment|quality manual|status memo)\b',title) and anchors and not block_anchors:score*=.55
        if score:scored.append((score,d,b,matches,bool(aw or title_anchors),bool(expanded_hits)))
    scored.sort(key=lambda x:-x[0]); out=[]; used=set(); counts=Counter()
    def add(e):
        k=(e['doc'],e['location'])
        if k not in used and len(out)<limit:out.append(e);used.add(k);counts[e['doc']]+=1
    if finding:
        for e in finding.get('evidence',[])[:4]:add(e)
    # Reserve a slot for each explicitly requested source type before general search.
    for i,_ in enumerate(active_routes):
        candidates=[r for r in scored if i in r[3]]
        if anchors:
            related=[r for r in candidates if r[4] or r[5]]
            if related:candidates=related
        if candidates:
            r=candidates[0];add(ref(r[1],r[2]))
    for r in scored:
        if len(out)>=min(limit,8):break
        if re.search(r'investigation|root cause',norm(r[1]['name'])) and r[4] and counts[r[1]['id']]<3 and re.search(r'paragraph (?:[5-9]|1[0-9])$',r[2]['location']):add(ref(r[1],r[2]))
    # Follow up with source diversity, then allow additional relevant rows/paragraphs.
    for r in scored:
        if counts[r[1]['id']] == 0 and (not anchors or r[4] or r[5]):add(ref(r[1],r[2]))
        if len(out)>=min(limit,8):break
    for r in scored:
        if counts[r[1]['id']]<3:add(ref(r[1],r[2]))
        if len(out)>=limit:break
    return out
