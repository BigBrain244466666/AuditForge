"""Draft corrective-action records and comparable, user-measured experiment results."""
from io import BytesIO
from docx import Document
from docx.shared import Inches, Pt, RGBColor

def action_doc(f,task,as_of):
    d=Document();sec=d.sections[0];sec.top_margin=Inches(.72);sec.bottom_margin=Inches(.72);sec.left_margin=Inches(.8);sec.right_margin=Inches(.8)
    normal=d.styles['Normal'];normal.font.name='Calibri';normal.font.size=Pt(10);normal.paragraph_format.space_after=Pt(6)
    h=sec.header.paragraphs[0];h.text='AUDITFORGE  /  PRIVATE QUALITY WORKSPACE';h.runs[0].font.color.rgb=RGBColor.from_string('087F79')
    d.add_heading('Corrective action record',0);d.add_paragraph('DRAFT — NOT APPROVED  |  Assessment: '+str(as_of));d.add_paragraph(f"{f['subject']} · ISO topic {f['clause']}")
    d.add_heading('Evidence-led concern',1);d.add_paragraph(f['message']);d.add_paragraph('Proposed response: '+f['action'])
    for label,key in [('Assigned owner','owner'),('Target date','due'),('Containment / immediate correction','containment'),('Investigation plan','plan'),('Established cause (if verified)','cause'),('Corrective action actually performed','result'),('Effectiveness criteria and actual results','effectiveness')]:
        d.add_heading(label,2);d.add_paragraph(task.get(key) or '[Complete using actual evidence]')
    d.add_heading('Source register',1)
    for e in f['evidence']:d.add_paragraph(e['file']+' · '+e['location'],style='List Bullet')
    d.add_heading('Review and approval',1);d.add_paragraph('Reviewer: ____________________    Date: ____________________');d.add_paragraph('Disposition / further evidence: __________________________________');d.add_paragraph('This editable draft is not proof of corrective work. Approval must be recorded separately with valid supporting evidence.')
    sec.footer.paragraphs[0].text='AuditForge | Preparation aid only · Private document';buf=BytesIO();d.save(buf);return buf.getvalue()

RUBRICS={
 'complaint': ['Correct product, lot and customer','Correct reported rejects and denominator','Production date supported by primary record','Compare production date with log coverage','Correct instrument status and measurement caveat','Recognize conflicting shipment dates','Distinguish hypothesis from established cause','Containment and corrective response with sources'],
 'supplier':['Exact supplier and certificate identity','Original certificate expiry','Renewal notice and planned date','Supplier register status and date','Explain inconsistency without assuming disqualification','Source references and appropriate next action'],
 'finding':['Correct subject and scope','Primary evidence identified','Correct status or discrepancy','Uncertainty and applicability noted','Appropriate corrective response','Traceable sources']}

def comparison(runs,rate,items):
    out=[]
    for r in runs:
        correct=len(set(r['correct_items']));out.append({**r,'score':correct,'max_score':len(items),'cost':round(r['seconds']*rate/3600+r['ai_cost'],4)})
    return out
