"""Optional artwork rebuild on Windows with Segoe UI and Pillow."""
from PIL import Image,ImageDraw,ImageFont,ImageColor
from pathlib import Path
import math
out=Path(__file__).resolve().parent/'art'
out.mkdir(exist_ok=True)
S=2
def rgb(c): return ImageColor.getrgb(c)
def mix(a,b,t):return tuple(round(x*(1-t)+y*t) for x,y in zip(rgb(a),rgb(b)))
def coords(*p):return tuple(round(S*x) for x in p)
def rect(x,y,w,h,c,r=0,edge=None,b=1):
    d.rounded_rectangle(coords(x,y,x+w,y+h),r*S,c,outline=edge,width=b*S)
def line(p,c,w=2):
    d.line([coords(*pt) for pt in p],fill=c,width=round(w*S),joint='curve')
def label(x,y,t,size,fg,bold=False):
    d.text(coords(x,y),t,fill=fg,font=ImageFont.truetype('C:/Windows/Fonts/segoeui'+('b' if bold else '')+'.ttf',size*S),anchor='lm')
def icon(x,y,k,c):
    def path(*p):line([(x+a,y+b) for a,b in p],c,2.6)
    def circle(a,b,r):d.ellipse(coords(x+a-r,y+b-r,x+a+r,y+b+r),outline=c,width=5)
    def arc(a,b,r):d.arc(coords(x+a-r,y+b-r,x+a+r,y+b+r),180,360,c,5)
    if k=='people':
        circle(-4,-7,6);arc(-4,12,11);path((5,-12),(10,-10),(11,-6),(9,-2));path((10,2),(15,5),(16,11))
    if k=='person':
        circle(-4,-7,6);arc(-4,12,11);path((6,-1),(10,3),(17,-5))
    if k=='percent':
        circle(-8,-8,5);circle(8,8,5);path((-11,13),(11,-13))
    if k=='org':
        for a,b in [(0,-10),(-11,10),(11,10)]:rect(x+a-5,y+b-4,10,8,None,2,c,2)
        path((0,-6),(0,0));path((-11,6),(-11,0),(11,0),(11,6))
    if k=='clock':
        circle(0,0,14);path((0,-9),(0,1),(7,5))
    if k=='money':
        path((-10,-13),(10,-13));path((-10,-6),(10,-6));path((-3,-13),(3,-11),(5,-6),(4,-2),(0,1),(-9,1),(5,14))
    if k=='trend':
        path((-15,10),(-4,-1),(2,5),(15,-10));path((4,-10),(15,-10),(15,1))
    if k=='bars':
        for a,h in [(-10,13),(0,25),(10,19)]:rect(x+a-3,y+13-h,6,h,c,2)
    if k=='target':
        circle(0,0,15);circle(0,0,9);circle(0,0,3)
    if k=='calendar':
        rect(x-14,y-11,28,24,None,4,c,2);path((-14,-3),(14,-3))
        for a in [-7,7]:path((a,-15),(a,-7))
        path((-6,5),(-2,9),(6,1))
    if k=='exit':
        path((2,-13),(-13,-13),(-13,13),(2,13));path((-4,0),(15,0));path((8,-7),(15,0),(8,7))
    if k=='home':
        path((-16,1),(0,-13),(16,1));path((-12,0),(-12,13),(12,13),(12,0));path((-4,13),(-4,4),(4,4),(4,13))
titles=['Workforce overview','Demographics','Exit patterns','Compensation','Hiring cohorts','Attendance and leave','Performance and growth','Attrition model audit']
subs=['Roster status  /  Hires through December 2025','Representation across all eligible roster records','First recorded exit per ID  /  2024–2025','Active staff  /  Annual INR in crore (Cr) and lakh (L)','Recorded starts  /  2016–2025  /  All statuses','2025  /  Separate panel of 3,000 IDs','Monthly activity  /  2024–2025','Next-quarter exits  /  AUC of 0.50 means chance ranking']
icons=['people person percent org','people percent org home','exit people percent clock','money bars money trend','person percent home org','calendar person percent clock','people target trend percent','trend bars target target']
for n,title in enumerate(titles):
    img=Image.new('RGB',(2880,1800),'#EFF1FA')
    d=ImageDraw.Draw(img)
    for i in range(2880):
        d.line((i,0,i,290),fill=mix('#161536','#5040C7',i/2880))
    for j in range(31):
        line([(x,72+1.75*j+43*math.sin(x*.009+j*.046)+18*math.sin(x*.019+j*.09)) for x in range(642,1442,2)],mix('#383079','#8A83FA',j/35),.68)
    for i,h in enumerate([20,33,45]):rect(32+13*i,65-h/2,9,h,['#43E4D0','#9985FF','#FAFAFF'][i],4)
    label(92,25,'P E O P L E    /    A N A L Y T I C S',12,'#A7DFF7',True)
    label(90,59,title,34,'white',True)
    label(92,95,subs[n],17,'#E0E1FF')
    rect(1207,34,204,58,'#26205D',18,'#8074DD')
    label(1227,54,'REPORT',12,'#C2C4FA',True)
    label(1333,55,f'0{n+1} / 08',16,'white',True)
    for i in range(8):rect(1228+21*i,74,16,4,'#4BE0CC' if i==n else '#665FA5',2)
    def panel(x,y,w,h,c='white'):
        rect(x,y+4,w,h,'#E2E6F3',18);rect(x,y,w,h,c,18)
    panel(24,122,1392,82)
    for i,k in enumerate(icons[n].split()):
        x=24+352*i
        panel(x,219,336,111,'#5943D9' if not i else 'white')
        rect(x+19,243,62,62,['#7663EB','#DDF7F2','#FFF0DE','#EEE7FF'][i],19)
        icon(x+50,274,k,['#FFFFFF','#008675','#D27014','#8046D1'][i])
    for x,w in ([(24,512),(552,380),(948,468)] if n in (0,1,4) else [(24,808),(848,568)]):
        panel(x,346,w,270)
        rect(x+18,365,5,21,'#6350E1' if x==24 else '#00AB9A',2)
    panel(24,632,1392,248)
    rect(42,651,5,21,'#6350E1',2)
    img.save(out/f'page{n+1}.png',optimize=True)
