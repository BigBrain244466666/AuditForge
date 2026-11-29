"""Private, printable case report; no external network or font dependencies."""
from io import BytesIO
from xml.sax.saxutils import escape
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.pagesizes import letter
from reportlab.platypus import SimpleDocTemplate, Paragraph, Table, TableStyle, KeepTogether, PageBreak
NAVY=colors.HexColor('#142b3d');TEAL=colors.HexColor('#087f79');MUTED=colors.HexColor('#526778');LINE=colors.HexColor('#d8e3e9')
def case_pdf(case, paths):
    buf=BytesIO(); doc=SimpleDocTemplate(buf,pagesize=letter,leftMargin=44,rightMargin=44,topMargin=60,bottomMargin=52,title='AuditForge private investigation',author='AuditForge')
    styles=getSampleStyleSheet();styles.add(ParagraphStyle(name='BodyAF',fontName='Helvetica',fontSize=10,leading=13,textColor=NAVY,spaceAfter=6));styles.add(ParagraphStyle(name='SmallAF',parent=styles['BodyAF'],fontSize=8,leading=10,textColor=MUTED,spaceAfter=4));styles.add(ParagraphStyle(name='SectionAF',fontName='Helvetica-Bold',fontSize=15,leading=18,textColor=TEAL,spaceBefore=10,spaceAfter=7,keepWithNext=True));styles.add(ParagraphStyle(name='TitleAF',fontName='Helvetica-Bold',fontSize=27,leading=31,textColor=NAVY,spaceAfter=9));styles.add(ParagraphStyle(name='LabelAF',fontName='Helvetica-Bold',fontSize=9,leading=12,textColor=MUTED,spaceAfter=4))
    def p(t,style='BodyAF'):return Paragraph(escape(str(t)).replace('\n','<br/>'),styles[style])
    story=[]; refs={}; source_items=[]
    def cite(es):
        ids=[]
        for e in es:
            k=(e['doc'],e['location'])
            if k not in refs:refs[k]=len(refs)+1;source_items.append(e)
            ids.append('S'+str(refs[k]))
        return ', '.join(dict.fromkeys(ids)) or 'No resolved source'
    def section(t):story.append(p(t,'SectionAF'))
    def table(rows,widths):
        t=Table(rows,colWidths=widths,repeatRows=1,hAlign='LEFT');t.setStyle(TableStyle([('VALIGN',(0,0),(-1,-1),'TOP'),('LEFTPADDING',(0,0),(-1,-1),8),('RIGHTPADDING',(0,0),(-1,-1),8),('TOPPADDING',(0,0),(-1,-1),6),('BOTTOMPADDING',(0,0),(-1,-1),6),('LINEBELOW',(0,0),(-1,-1),.5,LINE),('ROWBACKGROUNDS',(0,1),(-1,-1),[colors.white,colors.HexColor('#f3f7f8')]),('BACKGROUND',(0,0),(-1,0),colors.HexColor('#e5efef'))]));return t
    story.extend([p('PRIVATE QUALITY WORKSPACE  /  INVESTIGATION BRIEF','LabelAF'),p(case.get('title',case['id']),'TitleAF'),p('Assessment date: '+case['as_of'],'SmallAF'),p(case['notice'],'SmallAF')]);section('Executive summary')
    def counted(items, label):return f'{len(items)} {label}'+('' if len(items)==1 else 's')
    story.append(p(' | '.join([counted(case['events'],'dated event'),counted(case['flags'],'review observation'),counted(case['actions'],'proposed action')])))
    for f in case['facts']:story.extend([p(f['label']+': '+f['value']),p(f['detail']+' ['+cite(f['evidence'])+']','SmallAF')])
    story.append(p('Decision status: investigation candidate. Root cause, conformity and closure require review of original evidence.'))
    section('Priority observations')
    for f in case['flags']:story.append(KeepTogether([p(f['title'],'LabelAF'),p(f['detail']),p('Sources: '+cite(f['evidence']),'SmallAF')]))
    section('Recommended response')
    for i,a in enumerate(case['actions'],1):story.append(p(f'{i}. {a}'))
    story.append(p('Assign actual owners and dates in the quality workflow. No action is represented as completed.','SmallAF'))
    story.append(PageBreak());section('Evidence timeline')
    rows=[[p(x,'LabelAF') for x in ('Date / type','Recorded event and qualification','Source')]]
    for e in case['events']:rows.append([p((e['date'][:7] if e['kind']=='planned' else e['date'])+'\n'+e['kind']+(' / future' if e['future'] else ''),'SmallAF'),p(e['label']+'\n'+e['note']),p(cite(e['evidence']),'SmallAF')])
    story.append(table(rows,[91,359,74]));section('Direct evidence relationships')
    intro=p('Documented associations, not a proven chain of causation.','SmallAF');intro.keepWithNext=True;story.append(intro)
    for path in paths['paths'][:12]:
        step=path['path'][0];story.append(KeepTogether([p(step['from']+' / '+step['to']+' / '+step['relation'].replace('_',' ')),p(step['confidence']+' | '+step['direction']+' | '+cite(step['evidence']),'SmallAF')]))
    story.append(KeepTogether([p('Reviewer disposition','SectionAF'),p('Owner: _________________________    Target date: _________________________'),p('Reviewer: _______________________    Review date: _________________________'),p('Disposition / evidence required: __________________________________________'),p('Unsigned draft. Sign-off must be recorded by an authorized reviewer.','SmallAF')]));section('Source index')
    for i,e in enumerate(source_items,1):story.append(KeepTogether([p(f'S{i}  {e["file"]}','LabelAF'),p(e['location'],'SmallAF')]))
    def page(canvas,doc):
        w,h=letter;canvas.setFillColor(NAVY);canvas.rect(0,h-36,w,36,fill=1,stroke=0);canvas.setFillColor(colors.white);canvas.setFont('Helvetica-Bold',12);canvas.drawString(44,h-23,'AuditForge');canvas.setFont('Helvetica',9);canvas.drawRightString(w-44,h-23,'PRIVATE / PREPARATION ONLY');canvas.setStrokeColor(LINE);canvas.line(44,36,w-44,36);canvas.setFillColor(MUTED);canvas.setFont('Helvetica',8);canvas.drawString(44,22,'Private company evidence | preparation only');canvas.drawRightString(w-44,22,f'Page {doc.page}')
    doc.build(story,onFirstPage=page,onLaterPages=page);return buf.getvalue()
