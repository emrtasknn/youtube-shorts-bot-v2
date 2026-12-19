import numpy as np, shapefile, math, random
from shapely.geometry import shape, box, Polygon, Point
from shapely.ops import unary_union, nearest_points
from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageChops
random.seed(3); np.random.seed(3)
W,H=1440,2560
CX,CY=29.008,41.050
LATSPAN=0.205; LONSPAN=LATSPAN*W/H/math.cos(math.radians(41))
X0,X1=CX-LONSPAN/2,CX+LONSPAN/2; Y0,Y1=CY-LATSPAN/2,CY+LATSPAN/2
def P(x,y): return ((x-X0)/(X1-X0)*W,(Y1-y)/(Y1-Y0)*H)
F='/tmp/pm/fonts/'
def font(n,s): return ImageFont.truetype(F+n,s)
sf=shapefile.Reader('ne/ne_10m_land.shp'); bb=box(X0-.05,Y0-.05,X1+.05,Y1+.05)
land=unary_union([shape(s.__geo_interface__).intersection(bb) for s in sf.shapes() if shape(s.__geo_interface__).intersects(bb)])
# Golden Horn (approximate)
gh=Polygon([(28.9900,41.0120),(28.9745,41.0175),(28.9690,41.0230),(28.9600,41.0270),(28.9520,41.0330),(28.9450,41.0390),(28.9380,41.0440),(28.9330,41.0470),(28.9345,41.0490),(28.9410,41.0465),(28.9490,41.0410),(28.9575,41.0345),(28.9660,41.0290),(28.9745,41.0245),(28.9800,41.0215),(28.9950,41.0170)])
land=land.difference(gh)
def polys(g): return [g] if g.geom_type=='Polygon' else list(g.geoms)
# --- paper base
yy,xx=np.mgrid[0:H,0:W]
noise=np.random.normal(0,1,(H//8,W//8)); noise=np.array(Image.fromarray(((noise-noise.min())/(np.ptp(noise))*255).astype(np.uint8)).resize((W,H),Image.BICUBIC)).astype(np.float32)/255
fine=np.random.normal(0,1,(H,W)).astype(np.float32)
# sea & land masks
mask_land=Image.new('L',(W,H),0); md=ImageDraw.Draw(mask_land)
for p in polys(land):
    md.polygon([P(*q) for q in p.exterior.coords],fill=255)
    for h in p.interiors: md.polygon([P(*q) for q in h.coords],fill=0)
ml=np.array(mask_land).astype(np.float32)/255
# distance-from-shore bands in the sea (vintage waterlines)
from PIL import ImageFilter as IF
img=np.zeros((H,W,3),np.float32)
sea_c=np.array([10,135,165],np.float32); sea_c2=np.array([10,80,115],np.float32)
land_c=np.array([240,185,90],np.float32); land_c2=np.array([205,135,70],np.float32)
g=(yy/H)[...,None]
img=(sea_c*(1-g)+sea_c2*g)*(1-ml[...,None]) + (land_c*(1-noise[...,None]*.6)+land_c2*noise[...,None]*.6)*ml[...,None]
im=Image.fromarray(np.clip(img,0,255).astype(np.uint8))
d=ImageDraw.Draw(im,'RGBA')
# waterlines
for k,(r,a) in enumerate([(10,150),(22,110),(36,80),(54,55)]):
    dil=mask_land.filter(IF.MaxFilter(2*(r//2)+1)) if r<20 else mask_land.resize((W//4,H//4)).filter(IF.MaxFilter(2*(r//8)+1)).resize((W,H))
    edge=ImageChops.subtract(dil.filter(IF.MaxFilter(3)),dil)
    im.paste((200,240,245),mask=edge.point(lambda v:a if v>60 else 0))
# coastline ink
for p in polys(land):
    pts=[P(*q) for q in p.exterior.coords]; d.line(pts,fill=(70,35,15,255),width=5,joint='curve')
# wave marks in sea
for _ in range(260):
    x,y=random.uniform(0,W),random.uniform(0,H)
    if ml[int(min(y,H-1)),int(min(x,W-1))]>0.5: continue
    if mask_land.filter if False else False: pass
    w=random.uniform(14,26)
    d.arc([x-w,y-w/3,x,y+w/3],200,340,fill=(220,245,250,140),width=3)
    d.arc([x,y-w/3,x+w,y+w/3],200,340,fill=(220,245,250,140),width=3)
# land hatching dots (hills)
for _ in range(900):
    x,y=random.uniform(0,W),random.uniform(0,H)
    if ml[int(y),int(x)]<0.5: continue
    d.line([x,y,x+random.uniform(6,12),y-random.uniform(3,7)],fill=(140,80,35,90),width=2)
# district labels
lab=font('IMFeENsc28P.ttf',44); lab2=font('IMFeENsc28P.ttf',58)
def text(xy,s,f,fill,anchor='mm',stroke=0,sf=None,angle=0):
    if angle:
        t=Image.new('RGBA',(900,200),(0,0,0,0)); ImageDraw.Draw(t).text((450,100),s,font=f,fill=fill,anchor='mm',stroke_width=stroke,stroke_fill=sf)
        t=t.rotate(angle,expand=True,resample=Image.BICUBIC); im.paste(t,(int(xy[0]-t.width/2),int(xy[1]-t.height/2)),t)
    else: d.text(xy,s,font=f,fill=fill,anchor=anchor,stroke_width=stroke,stroke_fill=sf)
text(P(28.955,41.075),'Pera ve Galata',lab,(90,45,20,230))
text(P(28.955,41.024),'Sultanahmet',lab,(90,45,20,230))
text(P(29.060,41.012),'Üsküdar',lab,(90,45,20,230))
text(P(29.064,41.090),'Anadolu Yakası',lab,(90,45,20,200))
text(P(28.965,41.120),'Rumeli Yakası',lab,(90,45,20,200))
text(P(29.035,41.095),'BOĞAZİÇİ',lab2,(225,250,255,235),angle=58)
text(P(28.952,41.040),'HALİÇ',font('IMFeENsc28P.ttf',40),(225,250,255,235),angle=35)
text(P(28.995,40.975),'MARMARA',lab2,(225,250,255,235))
# compass rose
cx,cy=1210,2250
for a,L,c in [(0,120,(150,25,25,255)),(90,90,(40,30,20,255)),(180,90,(40,30,20,255)),(270,90,(40,30,20,255)),(45,60,(200,150,40,255)),(135,60,(200,150,40,255)),(225,60,(200,150,40,255)),(315,60,(200,150,40,255))]:
    r=math.radians(a); tip=(cx+L*math.sin(r),cy-L*math.cos(r)); l=(cx+14*math.sin(r-math.pi/2),cy-14*math.cos(r-math.pi/2)); rr=(cx+14*math.sin(r+math.pi/2),cy-14*math.cos(r+math.pi/2))
    d.polygon([tip,l,(cx,cy),rr],fill=c,outline=(40,20,10,255))
d.ellipse([cx-130,cy-130,cx+130,cy+130],outline=(60,30,15,200),width=3)
d.text((cx,cy-150),'K',font=font('Cinzel[wght].ttf',44),fill=(60,30,15,255),anchor='mm')
base=im.convert('RGB')
# --- aged texture overlay
def age(im):
    a=np.array(im).astype(np.float32)
    stain=np.zeros((H,W),np.float32)
    for _ in range(9):
        x,y,r=random.uniform(0,W),random.uniform(0,H),random.uniform(120,380)
        stain+=np.exp(-(((xx-x)**2+(yy-y)**2)/(2*r*r)))*random.uniform(.15,.35)
    paper=np.array([238,214,160],np.float32)
    a=a*0.9+paper*0.10
    a*= (1-stain[...,None]*np.array([0.10,0.20,0.35]))
    a+= fine[...,None]*7
    # creases
    for x in (W//2,):
        cr=np.exp(-((xx-x)**2)/(2*6**2)); a*=(1-0.18*cr[...,None]); a+=25*np.exp(-((xx-x-10)**2)/(2*5**2))[...,None]
    for y in (H//3,2*H//3):
        cr=np.exp(-((yy-y)**2)/(2*6**2)); a*=(1-0.15*cr[...,None])
    # burnt vignette
    dx=(xx-W/2)/(W/2); dy=(yy-H/2)/(H/2); r=np.sqrt(dx**4+dy**4)**.5
    v=np.clip((r-0.75)/0.35,0,1)**1.6
    a=a*(1-v[...,None]*np.array([0.55,0.65,0.75]))
    return Image.fromarray(np.clip(a,0,255).astype(np.uint8))
# --- cartouche & border
def frame(im):
    d=ImageDraw.Draw(im,'RGBA')
    d.rectangle([28,28,W-28,H-28],outline=(90,40,15,255),width=6); d.rectangle([44,44,W-44,H-44],outline=(170,110,40,255),width=3)
    d.rounded_rectangle([200,110,W-200,330],radius=40,fill=(245,225,180,235),outline=(120,60,20,255),width=5)
    d.rounded_rectangle([214,124,W-214,316],radius=32,outline=(190,140,50,255),width=2)
    d.text((W/2,195),'DERSAADET',font=font('CinzelDecorative-Bold.ttf',86),fill=(130,25,25,255),anchor='mm')
    d.text((W/2,280),'II. Abdülhamid’in mobilyaları',font=font('IMFeENsc28P.ttf',48),fill=(70,35,15,255),anchor='mm')
    return im
# --- pins
PALACES={'yildiz':('Yıldız Sarayı',(29.0106,41.0490)),'sale':('Şale Köşkü',(29.0135,41.0505)),'beylerbeyi':('Beylerbeyi Sarayı',(29.0398,41.0426))}
def onland(lonlat,inward=0.0012,snap=False):
    p=Point(lonlat)
    if land.contains(p) and not snap: return lonlat
    if land.contains(p):
        q=nearest_points(land.boundary,p)[0]; v=(p.x-q.x,p.y-q.y); n=math.hypot(*v) or 1
        return (q.x+v[0]/n*inward,q.y+v[1]/n*inward)
    q=nearest_points(land,p)[0]; v=(q.x-p.x,q.y-p.y); n=math.hypot(*v) or 1
    return (q.x+v[0]/n*inward,q.y+v[1]/n*inward)
LOC={k:onland(v[1],snap=(k=='beylerbeyi')) for k,v in PALACES.items()}
print({k:(LOC[k],PALACES[k][1]) for k in LOC})
def pin(d,xy,big,lit):
    x,y=xy; r=34 if big else 24
    if lit:
        for k in range(6,0,-1): d.ellipse([x-r-k*12,y-r-k*12,x+r+k*12,y+r+k*12],fill=(255,215,90,18))
    col=(185,20,25,255) if lit else (120,60,50,170)
    d.ellipse([x-r-6,y-r-6,x+r+6,y+r+6],fill=(205,160,50,255) if lit else (150,120,80,160))
    d.ellipse([x-r,y-r,x+r,y+r],fill=col); d.ellipse([x-r/2.6,y-r/2.6,x+r/2.6,y+r/2.6],fill=(250,215,120,255) if lit else (200,170,120,170))
def banner(d,xy,s,lit,side='r'):
    f=font('Cinzel[wght].ttf',54 if lit else 40); x,y=xy
    tw=d.textlength(s,font=f); pad=24
    x0=x+50 if side=='r' else x-50-tw-2*pad
    fill=(250,232,190,245) if lit else (240,220,180,170)
    d.rounded_rectangle([x0,y-46,x0+tw+2*pad,y+46],radius=14,fill=fill,outline=(120,50,20,255) if lit else (120,80,50,150),width=4)
    d.text((x0+pad,y),s,font=f,fill=(120,20,20,255) if lit else (90,60,40,170),anchor='lm')
def render(active):
    im=age(base.copy()); im=frame(im); d=ImageDraw.Draw(im,'RGBA')
    # Beylerbeyi
    pb=P(*LOC['beylerbeyi']); lit=active in ('beylerbeyi','all')
    pin(d,pb,True,lit)
    f=font('Cinzel[wght].ttf',54 if lit else 40); nm='Beylerbeyi Sarayı'; tw=d.textlength(nm,font=f); y=pb[1]+110; xc=min(pb[0],W-90-tw/2-24)
    d.rounded_rectangle([xc-tw/2-24,y-46,xc+tw/2+24,y+46],radius=14,fill=(250,232,190,245) if lit else (240,220,180,170),outline=(120,50,20,255) if lit else (120,80,50,150),width=4)
    d.text((xc,y),nm,font=f,fill=(120,20,20,255) if lit else (90,60,40,170),anchor='mm')
    # Yıldız inset (magnifier)
    py=P(*LOC['yildiz']); ic=(py[0]-330,py[1]-430); R=250
    d.line([py,(ic[0]+R*0.6,ic[1]+R*0.8)],fill=(90,40,15,230),width=5)
    d.ellipse([py[0]-40,py[1]-40,py[0]+40,py[1]+40],outline=(90,40,15,255),width=5)
    d.ellipse([ic[0]-R-10,ic[1]-R-10,ic[0]+R+10,ic[1]+R+10],fill=(205,160,50,255))
    d.ellipse([ic[0]-R,ic[1]-R,ic[0]+R,ic[1]+R],fill=(120,170,80,255),outline=(90,40,15,255),width=5)
    # park texture: trees
    rr=random.Random(5)
    for _ in range(140):
        a=rr.uniform(0,2*math.pi); rad=R*math.sqrt(rr.uniform(0,.92)); x=ic[0]+rad*math.cos(a); y=ic[1]+rad*math.sin(a); t=rr.uniform(9,16)
        d.ellipse([x-t,y-t,x+t,y+t],fill=(60,120,50,200))
    d.text((ic[0],ic[1]-R+50),'Yıldız Korusu',font=font('IMFeENsc28P.ttf',40),fill=(40,25,10,255),anchor='mm')
    a1=(ic[0]-80,ic[1]+80); a2=(ic[0]+90,ic[1]-40)
    for k,pt in (('yildiz',a1),('sale',a2)):
        lit=active in (k,'all'); pin(d,pt,lit,lit)
    # banners for the two outside the magnifier, on the left
    for k,pt,dy in (('yildiz',a1,0),('sale',a2,0)):
        lit=active in (k,'all'); nm=PALACES[k][0]
        f=font('Cinzel[wght].ttf',54 if lit else 40); tw=d.textlength(nm,font=f)
        bx=ic[0]-R-20-tw-48 if False else None
    # put labels under the magnifier
    for i,k in enumerate(('yildiz','sale')):
        lit=active in (k,'all'); nm=PALACES[k][0]; f=font('Cinzel[wght].ttf',54 if lit else 40)
        tw=d.textlength(nm,font=f); y=ic[1]+R+70+i*110; x0=ic[0]-tw/2-24
        d.rounded_rectangle([x0,y-46,x0+tw+48,y+46],radius=14,fill=(250,232,190,245) if lit else (240,220,180,170),outline=(120,50,20,255) if lit else (120,80,50,150),width=4)
        d.text((ic[0],y),nm,font=f,fill=(120,20,20,255) if lit else (90,60,40,170),anchor='mm')
        # tie dot colour to pin
    return im.convert('RGB')
for k in ('all','yildiz','sale','beylerbeyi'):
    render(k).save(f'map/harita-{k}.jpg',quality=92)

# ---- photo insets (polaroid) linked to the active pin
PH={'yildiz':('/home/user/youtube-shorts-bot-v2/media/pm/buyuk-mabeyn.jpg','Yıldız Sarayı'),
    'sale':('/home/user/youtube-shorts-bot-v2/media/pm/sale-8169.jpg','Şale Köşkü'),
    'beylerbeyi':('/home/user/youtube-shorts-bot-v2/media/pm/beylerbeyi-calisma.jpg','Beylerbeyi · çalışma odası')}
def pinxy(k):
    if k=='beylerbeyi': return P(*LOC['beylerbeyi'])
    py=P(*LOC['yildiz']); ic=(py[0]-330,py[1]-430)
    return (ic[0]-80,ic[1]+80) if k=='yildiz' else (ic[0]+90,ic[1]-40)
def with_photo(k):
    im=render(k).convert('RGBA'); src,cap=PH[k]
    ph=Image.open(src).convert('RGB'); pw,phh=860,620
    s=max(pw/ph.width,phh/ph.height); ph=ph.resize((int(ph.width*s),int(ph.height*s)),Image.LANCZOS)
    l=(ph.width-pw)//2; t=(ph.height-phh)//2; ph=ph.crop((l,t,l+pw,t+phh))
    card=Image.new('RGBA',(pw+60,phh+170),(250,244,228,255)); card.paste(ph,(30,30))
    cd=ImageDraw.Draw(card); cd.text((card.width/2,phh+100),cap,font=font('IMFeENsc28P.ttf',64),fill=(70,30,15,255),anchor='mm')
    ang=-4 if k!='beylerbeyi' else 3
    sh=Image.new('RGBA',(card.width+60,card.height+60),(0,0,0,0)); ImageDraw.Draw(sh).rectangle([40,40,card.width+20,card.height+20],fill=(0,0,0,120)); sh=sh.filter(ImageFilter.GaussianBlur(14))
    cr=card.rotate(ang,expand=True,resample=Image.BICUBIC); shr=sh.rotate(ang,expand=True,resample=Image.BICUBIC)
    cx,cy=W/2+40,1880
    d=ImageDraw.Draw(im,'RGBA'); px,py=pinxy(k)
    # dashed string from pin to card
    n=40
    for i in range(0,n,2):
        a=i/n; b=(i+1)/n
        d.line([(px+(cx-px)*a,py+(cy-cr.height/2-py)*a),(px+(cx-px)*b,py+(cy-cr.height/2-py)*b)],fill=(130,20,20,255),width=6)
    im.alpha_composite(shr,(int(cx-shr.width/2+10),int(cy-shr.height/2+14)))
    im.alpha_composite(cr,(int(cx-cr.width/2),int(cy-cr.height/2)))
    # pushpin
    d=ImageDraw.Draw(im,'RGBA'); tx,ty=cx,cy-cr.height/2+40
    d.ellipse([tx-22,ty-22,tx+22,ty+22],fill=(180,20,25,255),outline=(90,10,10,255),width=3); d.ellipse([tx-8,ty-12,tx+2,ty-2],fill=(255,180,180,255))
    return im.convert('RGB')
for k in ('yildiz','sale','beylerbeyi'):
    with_photo(k).save(f'map/harita-{k}-foto.jpg',quality=92)
