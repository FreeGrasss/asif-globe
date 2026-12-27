import numpy as np, cv2, json, csv, ctypes, subprocess, sys, datetime as dt, glob, os, time
from PIL import Image, ImageDraw, ImageFont
from functools import lru_cache
W,H,FPS=1920,1080,30; G='/tmp/G/asif-globe/'; S='/home/claude/asif-charts.github.io/'
lib=ctypes.CDLL('/tmp/film/g.so'); P=lambda a:a.ctypes.data_as(ctypes.c_void_p); F=ctypes.c_float
rgb=lambda h:np.array([int(h[i:i+2],16) for i in(1,3,5)],float)/255
earth=np.ascontiguousarray(np.asarray(Image.open('/home/claude/asif-globe/test/earth.webp').convert('RGB'))); land=np.ascontiguousarray(np.asarray(Image.open('/home/claude/asif-globe/test/earth-land.webp').convert('L')))
ICE=json.load(open(G+'ice/ice.json')); low=ICE['years']['n']['low']; warm=ICE['warm']['frames']
def lut(stops,lo,hi,al=None):
    v=np.linspace(lo,hi,256); k=[s[0] for s in stops]; c=np.array([rgb(s[1]) for s in stops]); o=np.stack([np.interp(v,k,c[:,i]) for i in range(3)]+[np.interp(v,*al) if al else np.full(256,.93)],1); return np.ascontiguousarray(o.astype(np.float32))
WL=lut([[-6,"#1b0b4a"],[-4,"#1f3f9e"],[-2.5,"#2f7fc6"],[-1.2,"#7dbde0"],[-.4,"#d3e6ee"],[0,"#f4f3ee"],[.4,"#fae3c0"],[1.2,"#f6b26b"],[2.5,"#e4603a"],[4,"#a81529"],[6,"#4a0418"]],-6,6)
QL=lut([[0,"#0b2a4a"],[15,"#2a6f9e"],[30,"#7cc4dd"],[45,"#e8f6fb"],[60,"#ffffff"],[75,"#ffffff"]],0,75,([0,8,20,40,60],[0,.05,.42,.74,.86]))
IL=np.ascontiguousarray(lut([[0,"#10304d"],[.15,"#17466c"],[.45,"#3f86b5"],[.75,"#83bbdc"],[.9,"#bcdcee"],[.97,"#e6f3fa"],[1,"#ffffff"]],0,1)[:,:3].copy())
wrap=lambda a,w,h:cv2.resize(np.hstack([a[:,-4:],a,a[:,:4]]),(w+8*w//a.shape[1],h),interpolation=cv2.INTER_CUBIC)[:,4*w//a.shape[1]:-4*w//a.shape[1]]
@lru_cache(12)
def wm(i):
    a=np.asarray(Image.open(G+f'ice/warm/{warm[i][1]}w.webp').convert('RGB')).astype(np.float32); return wrap(a[...,0]/255,720,360)
@lru_cache(12)
def wq(i): return wrap((np.asarray(Image.open(G+f'ice/warm/{warm[i][1]}w.webp').convert('RGB'))[...,1]>127).astype(np.float32),720,360)
@lru_cache(12)
def im(i): a=np.asarray(Image.open(G+f'ice/y/{low[i][2]}.webp').convert('L')).astype(np.float32)/250; return cv2.resize(a,(912,1344),interpolation=cv2.INTER_CUBIC)
AN=[q for q in json.load(open(G+'anom/anom.json'))['frames']]
AN=[q for q in AN if q[0]>='2026-01-01']
@lru_cache(12)
def an(i): return np.asarray(Image.open(G+f'anom/{AN[i][1]}a.webp').convert('RGB')).astype(np.float32)[...,0]/255
MO=sorted(glob.glob('/tmp/film/f/*j.webp'))
@lru_cache(12)
def mo(i): return np.asarray(Image.open(MO[i]).convert('RGB')).astype(np.float32)[...,2]/255
def between(f,x,n): x=min(max(x,0),n-1.0001); i=int(x); return f(i)*(1-(x-i))+f(i+1)*(x-i)
g0=im(0); c,_=cv2.findContours((cv2.resize(cv2.GaussianBlur(np.asarray(Image.open(G+f'ice/y/{low[0][2]}.webp').convert('L')).astype(np.float32)/250,(0,0),1),(2432,3584),interpolation=cv2.INTER_CUBIC)>.15).astype(np.uint8),cv2.RETR_LIST,cv2.CHAIN_APPROX_NONE)
ghost=np.zeros((3584,2432),np.uint8); cv2.drawContours(ghost,[q for q in c if len(q)>150],-1,255,5,cv2.LINE_AA); ghost=cv2.GaussianBlur(ghost,(0,0),1)
rng=np.random.default_rng(4); NOISE=rng.random((H,W,1)).astype(np.float32); sky=np.zeros((H,W,3),np.uint8); sky[:]=(5,11,20)
for _ in range(700): x,y,b=rng.integers(W),rng.integers(H),int(rng.beta(1,5)*150)+18; sky[y,x]=(b*.85,b*.93,b)
# numbers
nino=[(dt.date.fromisoformat(r[0]),float(r[1])) for r in list(csv.reader(open(S+'charts/climate/nino34_weekly.csv')))[1:]]
core=[]; 
for l in open('/tmp/film/f/co2core.txt'):
    q=l.split()
    if len(q)>1 and l[0]!='#':
        try: core.append((float(q[0]),float(q[1])))
        except ValueError: pass
core=sorted([(1950-a,v) for a,v in core if 1950-a<1958]); mlo=[(int(l.split(',')[0]),float(l.split(',')[1])) for l in open('/tmp/film/f/mlo.csv') if l[:1].isdigit()]
before=max(v for y,v in core if y<1800); CO=core+mlo
ew=lambda x:x*x*(3-2*x); sm=lambda a,b,t:ew(min(max((t-a)/(b-a),0),1)); fade=lambda a,b,t,d=.7:sm(a,a+d,t)*(1-sm(b-d,b,t))
FD='/usr/share/fonts/opentype/inter/'
@lru_cache(64)
def font(sz,w='Bold',disp=False): return ImageFont.truetype(FD+('InterDisplay-' if disp else 'Inter-')+w+'.otf',sz)
@lru_cache(600)
def txt(s,sz,w,col,disp,gap=1.25):
    f=font(sz,w,disp); L=s.split('\n'); ft=['tnum']; ws=[f.getlength(q,features=ft) for q in L]; im=Image.new('L',(int(max(ws))+12,int(sz*gap*len(L)+sz*.5)),0); d=ImageDraw.Draw(im)
    for i,q in enumerate(L): d.text((6,int(i*sz*gap)+4),q,font=f,fill=255,features=ft)
    return np.asarray(im).astype(np.float32)/255,ws
def put(o,s,x,y,sz,a=1,w='Bold',col=(255,255,255),anchor='l',disp=None,gap=1.25):
    if a<=.004 or not s: return
    m,ws=txt(s,sz,w,col,sz>60 if disp is None else disp,gap); h,wd=m.shape; x=int(x-6-(0 if anchor=='l' else (wd-12)/2 if anchor=='c' else wd-12)); y=int(y); x0,y0,x1,y1=max(x,0),max(y,0),min(x+wd,W),min(y+h,H)
    if x1<=x0 or y1<=y0: return
    k=(m[y0-y:y1-y,x0-x:x1-x]*a)[...,None]; r=o[y0:y1,x0:x1]; r[:]=(r*(1-k)+np.array(col,np.float32)*k+.5).astype(np.uint8)
def shade(o,a,x1=900):                                  # a soft dark side under the words
    if a<=0: return
    k=1-a*np.clip(1-np.arange(x1)/x1,0,1)**.8*.8; o[:,:x1]=(o[:,:x1]*k[None,:,None].astype(np.float32)+NOISE[:,:x1]).astype(np.uint8)
def cam(la,lo,roll=0):
    a,b=np.radians(la),np.radians(lo); r=np.array([-np.sin(b),np.cos(b),0]); u=np.array([-np.sin(a)*np.cos(b),-np.sin(a)*np.sin(b),np.cos(a)]); f=np.cross(r,u); return np.ascontiguousarray(np.stack([r,u,f]).astype(np.float32))
def key(t,K): 
    for (a,x),(b,y) in zip(K,K[1:]):
        if t<=b: 
            e=sm(a,b,t); return tuple(p+(q-p)*e for p,q in zip(x,y)) if isinstance(x,tuple) else x+(y-x)*e
    return K[-1][1]
ORANGE=(255,122,60); ICEB=(150,215,245); GREY=(170,186,200); RED=(240,90,60)
END=134
def lon(t):                                              # the turning of the Earth, without a jump
    return key(t,[(0,-10.),(10,-28.)]) if t<10 else None
CAM=[(0,(18.,20.,300.,960.)),(3.5,(18.,0.,300.,960.)),(10,(18.,-40.,470.,1330.)),(41,(18.,-405.,470.,1330.)),(47,(76.,-405.,620.,1330.)),(52.5,(77.,-405.,640.,1330.)),(58,(83.,-405.,940.,1480.)),(80.5,(83.,-405.,970.,1480.)),(86,(20.,-420.,400.,1480.)),(97,(14.,-470.,400.,1480.)),(101,(8.,-490.,480.,1330.)),(110,(8.,-540.,480.,1330.)),(114,(0.,-500.,500.,1330.)),(124,(0.,-498.,520.,1330.)),(130,(35.,-405.,380.,1430.)),(END,(38.,-395.,380.,1430.))]
def frame(t):
    o=sky.copy(); la,lo,R,cx=key(t,CAM); 
    if 10<t<41: lo=-40-365*((t-10)/31)                   # an even turn while the years go by
    inn=sm(2.2,5,t); wa=.95*sm(6.5,9,t)*(1-sm(51,54,t)); ia=sm(51,54,t); mois=sm(98,101,t)*(1-sm(110,112.5,t)); el=sm(111,113.5,t)*(1-sm(125,128,t)); ga=sm(57,59.5,t)*(1-sm(80,83,t))
    yi=key(t,[(0,0.),(13.5,0.),(13.5001,0.)]) if t<13.5 else min(146.,(t-13.5)/24*146); 
    if t>41: yi=146-sm(41,42.5,t)                         # 2025, the last whole year, for the comparison with the Arctic
    li=min(47.,max(0,(t-60)/15*47)); A=np.zeros((2,2),np.float32); Q=None; L=WL; aa=0; mode=0
    if wa>0: A=between(wm,yi,147); aa=wa; Q=np.ascontiguousarray(between(wq,yi,147).astype(np.float32))
    if mois>0: A=between(mo,(t-98)/14.5*(len(MO)-1),len(MO)); L=QL; aa=mois
    ai=min(1,max(0,(t-112.5)/11))*(len(AN)-1)
    if el>0 and t>110.5:
        B=between(an,ai,len(AN)); 
        A,L,aa,mode=(B,WL,el,1) if mois<.02 or el>mois else (A,L,aa,mode)
        if mois>=.02 and el>mois: pass
    A=np.ascontiguousarray(A.astype(np.float32)); I=np.ascontiguousarray(between(im,li,48).astype(np.float32)) if ia>0 else np.zeros((2,2),np.float32)
    if t>114: I=np.ascontiguousarray(im(47))
    dim=inn*(1-.45*sm(81,85,t)*(1-sm(96,99,t)))
    lib.render(P(o),W,H,F(cx),F(545),F(R),P(cam(la,lo)),P(earth),P(land),4096,2048,P(A),P(Q) if Q is not None else None,A.shape[1],A.shape[0],P(L),F(aa),mode,P(I),I.shape[1],I.shape[0],P(IL),F(ia),P(ghost),2432,3584,F(ga),F(dim),F(inn))
    shade(o,sm(9,11,t)*.9*(1-.6*sm(82,85,t)))
    # 1 title
    a=fade(.4,5.2,t,.9); 
    if a>0: o[:]=(o*(1-.35*a)).astype(np.uint8)
    put(o,"We broke the weather.",960,440,118,a,'Black',anchor='c'); put(o,"Here is the data.",960,600,58,fade(2.4,5.2,t,.8),'Medium',GREY,'c')
    X=110
    # 2 the warming
    a=fade(7.5,41.2,t)
    if a>0:
        i=min(146,int(yi+.5)) if t<41 else 146; y,_,v,m=warm[i]; put(o,str(y),X,250,190,a,'Black'); 
        put(o,f"{v:+.2f} °C".replace('-','−'),X,470,96,a,'Bold',(255,200-int(max(0,min(1,v/1.2))*95),165-int(max(0,min(1,v/1.2))*110)) if v>0 else ICEB); put(o,"against the mean of 1951 to 1980",X,590,30,a,'Medium',GREY)
        bx,by=X,800; 
        for k in range(i+1):
            u=warm[k][2]; h=int(abs(u)*105); c=np.array(WL[int((max(-6,min(6,u*2.2))+6)/12*255),:3]*255); x=bx+int(k*4.6); r=o[by-h if u>0 else by:by if u>0 else by+h,x:x+4]; r[:]=(r*(1-a)+c*a).astype(np.uint8)
        put(o,"1880",bx,by+48,24,a,'Medium',GREY); put(o,"2026",bx+int(146*4.6)+4,by+48,24,a,'Medium',GREY,'r')
    put(o,"This is the Earth in 1880.\nBlue is colder, red is warmer.",X,890,40,fade(8.2,14.5,t),'SemiBold')
    put(o,"Every year since then,\nmeasured with thermometers.",X,890,40,fade(15,25,t),'SemiBold'); put(o,"Now watch what happens.",X,890,40,fade(28.5,35.5,t),'SemiBold')
    put(o,"2024 was the warmest whole year.\n2026 until November is above it.",X,890,40,fade(37,41.4,t),'SemiBold')
    # 3 the Arctic
    a=fade(43,52.5,t); put(o,"2025",X,210,64,a,'Bold',GREY); put(o,"The whole Earth",X,330,40,a,'SemiBold'); put(o,"+1.2 °C",X,380,120,a,'Black',(255,190,120)); b=fade(45,52.5,t); put(o,"The Arctic",X,570,40,b,'SemiBold'); put(o,"+2.9 °C",X,625,142,b,'Black',RED); put(o,"More than twice as fast.",X,890,40,fade(46.5,52.5,t),'SemiBold')
    # 4 the ice
    a=fade(54,82,t)
    if a>0:
        k=int(min(47,li+.5)); y,d,_,v=low[k]; put(o,str(y),X,190,150,a,'Black'); put(o,f"{v:.2f}",X,365,96,a,'Bold',ICEB); put(o,"million km² of sea ice\non the lowest day of the year",X,485,30,a,'Medium',GREY)
        x=lambda k:X+k*13.2; yy=lambda v:int(810-(v-2.5)*42)
        pts=np.array([[x(q)*16,yy(low[q][3])*16] for q in range(k+1)],np.int32); ov=o.copy(); 
        if len(pts)>1: cv2.polylines(ov,[pts],False,ICEB,4,cv2.LINE_AA,4)
        cv2.circle(ov,(int(x(k)),yy(v)),9,(255,255,255),-1,cv2.LINE_AA); cv2.addWeighted(ov,a,o,1-a,0,o); put(o,"1979",X,835,24,a,'Medium',GREY); put(o,"2026",x(47),835,24,a,'Medium',GREY,'r')
    put(o,"This ice reflects sunlight.\nIt keeps the Earth cool.",X,890,40,fade(54.5,59.5,t),'SemiBold'); put(o,"The orange line: the ice of 1979.",X,890,40,fade(60.2,69,t),'SemiBold',ORANGE)
    put(o,"First ten years: 7.0. Last ten years: 4.4.\nGone: 2.5 million km², more than Algeria.",X,890,40,fade(74,82,t),'SemiBold')
    # 5 the air
    a=fade(84,98.5,t)
    if a>0:
        x0,x1,y0,y1=X,1330,790,230; first=-798000; T=lambda yr:x0+(yr-first)/(2026-first)*(x1-x0); V=lambda v:y0-(v-160)/(440-160)*(y0-y1); ov=o.copy(); p=sm(85,91.5,t)
        for g in (200,300,400): cv2.line(ov,(x0,int(V(g))),(x1,int(V(g))),(45,62,80),1,cv2.LINE_AA); put(ov,str(g),x0-14,V(g)-16,24,1,'Medium',GREY,'r')
        old=[q for q in CO if q[0]<1850]; n=max(2,int(p*len(old)+.5)); lim=first+p*(1850-first); pts=[(T(a_),V(b_)) for a_,b_ in old if a_<=lim]
        if len(pts)>1: cv2.polylines(ov,[np.array([[int(u*16),int(w*16)] for u,w in pts],np.int32)],False,ICEB,3,cv2.LINE_AA,4)
        q=sm(92.6,94.6,t)
        if q>0:
            new=[z for z in CO if z[0]>=1850]; new=new[:max(2,int(q*len(new)))]; pts=[(T(a_),V(b_)) for a_,b_ in new]; cv2.polylines(ov,[np.array([[int(u*16),int(w*16)] for u,w in pts],np.int32)],False,RED,6,cv2.LINE_AA,4); cv2.circle(ov,(int(pts[-1][0]),int(pts[-1][1])),10,RED,-1,cv2.LINE_AA); put(ov,f"{new[-1][1]:.0f}",pts[-1][0]-26,pts[-1][1]-50,84,1,'Black',RED,'r')
        cv2.addWeighted(ov,a,o,1-a,0,o); put(o,"CO₂ in the air, parts per million",x0,130,34,a,'SemiBold'); put(o,"800,000 years ago",x0,y0+14,24,a,'Medium',GREY); put(o,"now",x1,y0+14,24,a,'Medium',GREY,'r')
    put(o,"Old ice in Antarctica keeps old air.\nSo we know what was in it.",X,890,40,fade(84.6,91.3,t),'SemiBold'); put(o,"In all that time it never went above 300.",X,890,40,fade(91.6,94,t,.4),'SemiBold'); put(o,"Then we started to burn coal, oil and gas.",X,890,40,fade(94.2,98.5,t,.4),'SemiBold',(255,170,140))
    # 6 the water in the air
    a=fade(99.8,112,t); put(o,"Warm air\nholds more\nwater.",X,250,108,a,'Black',gap=1.12); put(o,"About 7% more\nfor every degree.",X,660,52,fade(101.8,112,t),'SemiBold',ICEB,gap=1.2); put(o,"So when it rains, more comes down.",X,890,40,fade(104.5,112,t),'SemiBold')
    # 7 el nino
    a=fade(112.8,127,t)
    if a>0:
        d0=dt.date.fromisoformat(AN[int(ai+.5)][0][:10]); wk,v=[q for q in nino if q[0]<=d0][-1]; put(o,"And now, on top of that:",X,200,40,a,'SemiBold'); put(o,"El Niño",X,250,130,a,'Black'); put(o,f"{v:+.1f} °C".replace('-','−'),X,470,120,a,'Black',RED if v>.5 else ICEB); put(o,f"in the middle of the Pacific\nweek of {wk.day} {wk:%B %Y}",X,625,32,a,'Medium',GREY)
    put(o,"The warmest since these measurements\nbegan in 1981.",X,890,40,fade(121.8,127,t),'SemiBold')
    # 8 the end
    a=sm(127.5,128.7,t); put(o,"This is all real data.",X,250,72,a,'Black'); put(o,"Don't believe us. Look for yourself.",X,360,40,sm(128.6,129.6,t),'SemiBold',GREY); put(o,"asif-charts.github.io",X,470,60,sm(129.4,130.4,t),'Bold',ORANGE); put(o,"Made by FreeGrass",X,575,32,sm(129.4,130.4,t),'Medium')
    put(o,"Data: NASA GISTEMP v4 · NSIDC Sea Ice Index v4 · Antarctic ice cores (Bereiter and others, 2015)\nNOAA Mauna Loa · NOAA GFS · NOAA OISST and CPC · Land: NASA Blue Marble, NOAA ETOPO",X,950,23,a,'Medium',GREY,gap=1.5)
    src="NASA GISTEMP v4" if 8<t<42 else "NASA GISTEMP v4, the Arctic is north of 64° N" if 42<t<52 else "NSIDC Sea Ice Index" if 54<t<82 else "NOAA Paleoclimatology · Mauna Loa, NOAA" if 84<t<98 else "Water in the air, 24 to 31 December 2026, NOAA weather model GFS" if 100<t<111.5 else "NOAA OISST: warmer or colder than 1971 to 2000" if 113<t<126.5 else ""
    put(o,src,X,1026,22,.8,'Medium',GREY)
    if t>END-1: o[:]=(o*(1-sm(END-.8,END-.05,t))).astype(np.uint8)
    return o
if __name__=="__main__":
    print('before 1800 max',before,'mlo',mlo[-1],len(MO),len(AN),AN[-1],'low',len(low),np.mean([q[3] for q in low[:10]]),np.mean([q[3] for q in low[-10:]]))
    if sys.argv[1]=='s':
        T=[float(x) for x in sys.argv[2:]]; t0=time.time(); ims=[cv2.resize(frame(x),(960,540),interpolation=cv2.INTER_AREA) for x in T]; print('sec a frame',(time.time()-t0)/len(T)); n=(len(T)+1)//2; big=np.zeros((n*545,1925,3),np.uint8)
        for i,q in enumerate(ims): big[i//2*545:i//2*545+540,i%2*965:i%2*965+960]=q
        Image.fromarray(big).save('/tmp/film/stills.jpg',quality=88)
    else:
        a,b,name=int(sys.argv[2]),int(sys.argv[3]),sys.argv[4]; p=subprocess.Popen(['ffmpeg','-y','-loglevel','error','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r',str(FPS),'-i','-','-c:v','libx264','-preset','medium','-crf','19','-pix_fmt','yuv420p',name],stdin=subprocess.PIPE)
        for k in range(a,b): p.stdin.write(frame(k/FPS).tobytes())
        p.stdin.close(); p.wait(); print('done',a,b)
