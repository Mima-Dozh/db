"""Build the report and ER diagrams; requires Times New Roman fonts."""
import json
import os
import re
from pathlib import Path
from xml.sax.saxutils import escape
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY, TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, PageBreak, Table, TableStyle
from reportlab.graphics.shapes import Drawing, Rect, String, Line, Polygon

ROOT=Path(__file__).resolve().parents[1]
FONT_DIR=Path(os.environ.get('REPORT_FONT_DIR','/System/Library/Fonts/Supplemental'))
for name,file in [('TimesRU','Times New Roman.ttf'),('TimesRU-Bold','Times New Roman Bold.ttf')]:
    pdfmetrics.registerFont(TTFont(name,str(FONT_DIR/file)))
W=A4[0]-45*mm
styles={
 'body':ParagraphStyle('Body',fontName='TimesRU',fontSize=14,leading=21,alignment=TA_JUSTIFY,firstLineIndent=12.5*mm,spaceAfter=5),
 'heading':ParagraphStyle('Heading',fontName='TimesRU-Bold',fontSize=14,leading=21,spaceAfter=18),
 'center':ParagraphStyle('Center',fontName='TimesRU',fontSize=14,leading=21,alignment=TA_CENTER,spaceAfter=12),
 'toc':ParagraphStyle('TOC',fontName='TimesRU',fontSize=14,leading=21,spaceAfter=7),
 'cell':ParagraphStyle('Cell',fontName='TimesRU',fontSize=11,leading=14),
}

def er(finance):
    d=Drawing(W,430 if finance else 330)
    nodes={}
    def box(key,x,y,title,fields):
        width=142;height=60
        d.add(Rect(x,y,width,height,fillColor=colors.HexColor('#f4f6f8'),strokeColor=colors.HexColor('#334155'),strokeWidth=.7))
        d.add(String(x+width/2,y+43,title,fontName='TimesRU-Bold',fontSize=11,textAnchor='middle'))
        for i,line in enumerate(fields):d.add(String(x+width/2,y+27-i*12,line,fontName='TimesRU',fontSize=10,textAnchor='middle'))
        nodes[key]=(x,y,width,height)
    def link(a,b,label,sa='bottom',sb='top',dx=7,dy=0):
        def anchor(key,side):
            x,y,w,h=nodes[key]
            return {'top':(x+w/2,y+h),'bottom':(x+w/2,y),'left':(x,y+h/2),'right':(x+w,y+h/2)}[side]
        x,y=anchor(a,sa);xx,yy=anchor(b,sb)
        d.add(Line(x,y,xx,yy,strokeColor=colors.HexColor('#475569'),strokeWidth=.8))
        d.add(String((x+xx)/2+dx,(y+yy)/2+dy,label,fontName='TimesRU',fontSize=10))
    if finance:
        box('p',0,355,'participants',['PK participant_id','UK email'])
        box('c',324,355,'conferences',['PK conference_id','registration_fee'])
        box('r',162,245,'registrations',['PK/FK conference_id,','participant_id; fee_due'])
        box('s',324,145,'conference_settings',['PK/FK conference_id','capacity, seats_used'])
        box('t',0,145,'tickets',['PK ticket_id','UK/FK registration'])
        box('pay',162,115,'payments',['PK payment_id','UK/FK registration'])
        box('ref',162,5,'refunds',['PK refund_id','UK/FK payment_id'])
        link('p','r','1:N',sb='left',dx=-15,dy=12)
        link('c','r','1:N',sb='right',dx=-12,dy=12)
        link('c','s','1:1')
        link('r','t','1:0..1',sa='left',dx=-38,dy=0)
        link('r','pay','1:0..1')
        link('pay','ref','1:0..1')
    else:
        box('c',0,255,'conferences',['PK conference_id','title, starts_on, ends_on'])
        box('r',324,255,'rooms',['PK room_id','UK address + room_name'])
        box('s',162,145,'sections',['PK conference_id, section_no','FK room_id; time interval'])
        box('p',0,5,'participants',['PK participant_id','full_name, email'])
        box('t',324,5,'talks',['PK talk_id; FK speaker_id','FK conference_id, section_no'])
        link('c','s','1:N',sb='left',dx=-15,dy=10)
        link('r','s','1:N',sb='right',dx=-15,dy=10)
        link('s','t','1:N',dx=0,dy=0)
        link('p','t','1:N',sa='right',sb='left',dx=-10,dy=8)
    return d

def footer(canvas,doc):
    if doc.page>1:
        canvas.setFont('TimesRU',12);canvas.drawCentredString(A4[0]/2,12*mm,str(doc.page))

def document(path,story):
    doc=SimpleDocTemplate(str(path),pagesize=A4,leftMargin=30*mm,rightMargin=15*mm,topMargin=20*mm,bottomMargin=20*mm,
      title='Информационная система организации конференций',author='Реквизиты автора заполняются перед сдачей')
    doc.build(story,onFirstPage=footer,onLaterPages=footer)

def main():
    template=ROOT/'docs/report_template.md'
    if not template.exists(): template.write_text((ROOT/'docs/report.md').read_text())
    source=template.read_text()
    results=json.loads((ROOT/'results/benchmark.json').read_text())['results']
    table=['| Запрос | До, мс | После, мс |','|---|---:|---:|']
    for key,v in results.items(): table.append(f"| {key} | {v['before']['median_ms']:.3f} | {v['after']['median_ms']:.3f} |")
    test=(ROOT/'results/test_results.txt').read_text()
    summary=re.search(r'\d+ passed in [\d.]+s',test).group()
    source=source.replace('{{BENCHMARK_TABLE}}','\n'.join(table)).replace('{{TEST_RESULT}}',summary)
    (ROOT/'docs/report.md').write_text(source.replace('{{ER_FINANCE}}','[Графическая схема регистрации и финансов](er_diagram.pdf), страница 1.').replace('{{ER_PROGRAM}}','[Графическая схема программы](er_diagram.pdf), страница 2.'))
    story=[]
    for page_no,page in enumerate(source.split('<!-- page -->'),1):
        if page_no>1: story.append(PageBreak())
        for block in re.split(r'\n\s*\n',page.strip()):
            if block.startswith('# '):
                style=styles['center'] if page_no==1 else styles['heading']
                story.append(Paragraph(escape(block[2:]),style))
                if page_no==1:story.append(Spacer(1,15*mm))
            elif block=='{{ER_FINANCE}}': story.append(er(True))
            elif block=='{{ER_PROGRAM}}': story.append(er(False))
            elif block.startswith('|'):
                rows=[]
                for line in block.splitlines():
                    if re.match(r'^\|[-:| ]+\|$',line): continue
                    rows.append([Paragraph(escape(s.strip()),styles['cell']) for s in line.strip('|').split('|')])
                t=Table(rows,colWidths=[W*.62,W*.19,W*.19],hAlign='LEFT')
                t.setStyle(TableStyle([('GRID',(0,0),(-1,-1),.5,colors.grey),('BACKGROUND',(0,0),(-1,0),colors.HexColor('#eef0f2')),('VALIGN',(0,0),(-1,-1),'TOP'),('TOPPADDING',(0,0),(-1,-1),5),('BOTTOMPADDING',(0,0),(-1,-1),5)]))
                story.extend([t,Spacer(1,7)])
            else:
                style=styles['center'] if page_no==1 else styles['toc'] if page_no==3 else styles['body']
                story.append(Paragraph(escape(block.replace('\n',' ')),style))
    document(ROOT/'docs/report.pdf',story)
    document(ROOT/'docs/er_diagram.pdf',[Paragraph('Регистрации и финансы',styles['heading']),er(True),Paragraph('1:N — один ко многим; 1:0..1 — необязательная единичная связь.',styles['body']),PageBreak(),Paragraph('Программа конференции',styles['heading']),er(False)])
    print('Built docs/report.pdf and docs/er_diagram.pdf')
if __name__=='__main__':main()
