"""Make the Moodle PDF and rehearsal cards from the saved Spaces slide renders."""
import json,sys,fitz
from pathlib import Path
from reportlab.pdfgen.canvas import Canvas
from reportlab.lib.colors import HexColor
from reportlab.lib.utils import simpleSplit
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfbase import pdfmetrics

root=Path(__file__).resolve().parents[1]
src=Path(sys.argv[1])
data=json.loads((root/'reports/course/talk.json').read_text(encoding="utf-8"))
out=root/'output/Rehearsal'
out.mkdir(parents=True,exist_ok=True)
slides=fitz.open()
for n,row in enumerate(data,1):
    img=src/f'slide-{n}.png'
    layout=json.loads((src/f'slide-{n}.layout.json').read_text(encoding="utf-8"))
    assert layout['elements'][0]['text'].replace('\n',' ')==row[0]
    assert layout['elements'][1]['text']==row[1]
    p=slides.new_page(width=960,height=540)
    p.insert_image(p.rect,filename=str(img))
    if n==10:
        p.insert_link({'kind':fitz.LINK_URI,'from':fitz.Rect(43,461,582,505),
                       'uri':'https://github.com/OsamaOrabi1/HDDA-CCA-ZeroShot-HAR'})
slides.set_metadata(dict(title='Zero-shot activity recognition',author='Yazan Alnakri and Osama Orabi'))
slides.set_toc([[1,row[0],n] for n,row in enumerate(data,1)])
slides.save(root/'output/Moodle/HDDA_HAR_Slides.pdf',deflate=True,garbage=4)
slides.close()
pdfmetrics.registerFont(TTFont("Body","C:/Windows/Fonts/arial.ttf"))
pdfmetrics.registerFont(TTFont("Bold","C:/Windows/Fonts/arialbd.ttf"))
ink,teal,muted='#17324B','#07736E','#4D6578'
def time(t):return f'{t//60}:{t%60:02}'
def line(x,y,txt,font='Body',size=14,col=ink):
    c.setFillColor(HexColor(col))
    c.setFont(font,size)
    c.drawString(x,y,txt)
def wrap(txt,y,size=16.5):
    for line1 in simpleSplit(txt,'Body',size,529):
        line(41,y,line1,'Body',size)
        y-=size*1.41
    return y
c=Canvas(str(out/'HDDA_HAR_Speaking_Script.pdf'),pagesize=(612,850))
c.setTitle('HDDA HAR | Speaking script for Yazan and Osama')
c.setAuthor('Yazan Alnakri and Osama Orabi')
md=['# Zero-shot activity recognition','', 'Yazan presents slides 1–5. Osama presents slides 6–10. Target time 8 min 53 sec. Allow another 4–5 minutes for questions.','']
clock=0
for i,(title,sub,cue,source,sec) in enumerate(data,1):
    speaker='Yazan' if i<=5 else 'Osama'
    stamp=f'{time(clock)} to {time(clock+sec)}'
    md.extend([f'## Slide {i} — {title}','',f'**{speaker}**  ·  {stamp}  ·  {sec} seconds','',cue,''])
    line(40,804,speaker+'   /   Slide '+str(i)+' of 10','Bold',18,teal)
    line(394,805,stamp+'   ('+str(sec)+' sec)','Body',13,muted)
    c.drawImage(str(src/f'slide-{i}.png'),40,480,width=532,height=299.25,mask='auto')
    line(41,442,'Speaking script','Bold',16,teal)
    last=wrap(cue,409)
    print(i,last)
    assert last>=65
    footer='Yazan presents slides 1 to 5. Osama presents slides 6 to 10.'
    if i==5:footer='Hand over to Osama for slide 6.'
    if i==10:footer='Finish at 8:53. Leave 4 to 5 minutes for questions.'
    line(41,37,footer,'Body',12,muted)
    c.bookmarkPage('p'+str(i))
    c.addOutlineEntry(speaker+' / '+title,'p'+str(i))
    c.showPage()
    clock+=sec
c.save()
(out/'HDDA_HAR_Speaking_Script.md').write_text('\n'.join(md),encoding='utf-8')
assert clock==533
