"""Private benchmark: original archive versus renamed/no-memo archive. No private data is written to the repo."""
import os,tempfile,zipfile,time,json
from pathlib import Path
from datetime import date
from collections import Counter
from intelligence import build,optimize,impact
p=Path(os.environ.get('AUDITFORGE_DATA','data/fabieworks.zip'))
def run(path):
 t=time.perf_counter();a=build(path,date(2026,11,27));elapsed=time.perf_counter()-t
 t=time.perf_counter();plan=optimize(a['findings'],1500,40);solver=time.perf_counter()-t
 return a,{'seconds':round(elapsed,3),'optimizer_seconds':round(solver,3),'inventory':dict(Counter(d['status'] for d in a['documents'])),'findings':len(a['findings']),'check_families':dict(Counter(f['check'] for f in a['findings'])),'graph_nodes':len(a['graph']['nodes']),'graph_edges':len(a['graph']['edges']),'topics':len(a['clauses']),'errors':len(a['errors']),'example_budget_cost':plan['cost'],'example_budget_hours':plan['hours']}
a,original=run(p)
with tempfile.TemporaryDirectory() as td:
 altered=Path(td)/'heldout.zip'
 with zipfile.ZipFile(p) as z,zipfile.ZipFile(altered,'w') as out:
  for i,n in enumerate(z.namelist()):
   if 'status_memo' in n.lower():continue
   renamed=n
   if any(s in n.lower() for s in ('calibration_register','approved_supplier_list','po_log','drawing_register','erp_bom_export','training_matrix','internal_audit_schedule')):renamed=str(Path(n).parent/f'heldout-{i}{Path(n).suffix}')
   out.writestr(renamed,z.read(n))
 b,held=run(altered)
 original_pairs={(f['check'],f['subject']) for f in a['findings']}; held_pairs={(f['check'],f['subject']) for f in b['findings']}
 print(json.dumps({'original':original,'held_out_memo_and_renamed_tables':held,'retained_original_finding_subjects':len(original_pairs & held_pairs),'original_finding_subjects':len(original_pairs),'caveat':'Runtime measured on this environment. No human consultant baseline, no precision/recall ground truth, no actual cost savings claim.'},indent=2))
