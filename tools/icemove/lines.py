src=open('film.py').read().split('\nif __name__')[0]; exec(src.replace("import sys,os,subprocess","import sys,os"))
# wind lines at the true speed: a picture is an hour
rng=np.random.default_rng(4); N=2600; SZ=1920/1824/3.125      # pixels of the film for a km
def grid(t):
    h=t.replace(hour=t.hour//6*6,minute=0); w=(t-h).total_seconds()/21600; A1=wind(h)
    try: B1=wind(h+D.timedelta(hours=6))
    except FileNotFoundError: B1=A1
    return A1[0]*(1-w)+B1[0]*w, A1[1]*(1-w)+B1[1]*w
def sample(g,p):      # p in film pixels
    c=p[:,0]*1824/1920+c0; r=p[:,1]*1026/1080+r0; q=[(r-8)/K,(c-8)/K]; return np.stack([nd.map_coordinates(z,q,order=1,mode='nearest') for z in g],1)
new=lambda n:np.stack([rng.uniform(0,1920,n),rng.uniform(0,1080,n)],1)
p=new(N); age=rng.integers(0,40,N); tail=np.repeat(p[:,None],13,1); os.makedirs('fw',exist_ok=True); os.makedirs('fz',exist_ok=True); t0=D.datetime(2026,12,22,18); M=len([x for x in os.listdir('fr') if x<'9'])
for i in range(-14,M):
    t=t0+D.timedelta(hours=max(0,i)); gw=grid(t)
    for _ in range(1):
        w=sample(gw,p); v=w*3.6*SZ; v[:,1]*=-1; m=w; 
        for k in range(4): p=p+v/4*.55; 
    age+=1; dead=(age>46)|(p[:,0]<-20)|(p[:,0]>1940)|(p[:,1]<-20)|(p[:,1]>1100); p[dead]=new(dead.sum()); age[dead]=0; tail=np.roll(tail,1,1); tail[:,0]=p; tail[dead]=p[dead][:,None]
    if i<0: continue
    im=cv2.imread(f'fr/{i:04d}.jpg'); lay=np.zeros((1080,1920),np.uint8); sp=np.hypot(w[:,0],w[:,1]); 
    for j in np.nonzero(sp>1.5)[0]:
        a=float(np.clip(sp[j]/12,.2,1)); th=1 if sp[j]<6 else 2
        for q in range(12): 
            x0,y0=tail[j,q]; x1,y1=tail[j,q+1]
            if abs(x0-x1)+abs(y0-y1)<.05: continue
            cv2.line(lay,(int(x0*8),int(y0*8)),(int(x1*8),int(y1*8)),int(255*a*(1-q/12)),th,cv2.LINE_AA,3)
    al=(lay[...,None]/255.)*.95; br=im.mean(-1,keepdims=True)>120; col=np.where(br,np.array([92,48,14.]),np.array([255,240,225.])); o=im*(1-al)+col*al; o[:120,:760]=im[:120,:760]; o[1015:,:1150]=im[1015:,:1150]; cv2.imwrite(f'fw/{i:04d}.jpg',o.astype(np.uint8),[cv2.IMWRITE_JPEG_QUALITY,94])
    z=im[430:430+450,440:440+800]; z=cv2.resize(z,(1920,1080),interpolation=cv2.INTER_CUBIC); P9=Image.fromarray(z[...,::-1]); d9=ImageDraw.Draw(P9); fc=t>T[-1]; d9.text((36,28),t.strftime('%a %-d %b, %H:00 UTC'),font=FT(40),fill='white',stroke_width=5,stroke_fill=(8,24,40)); d9.text((36,82),('forecast: carried on by the wind' if fc else 'measured')+' · close up, the Pole and north of Canada',font=FT(24),fill=(255,160,100) if fc else (190,225,245),stroke_width=4,stroke_fill=(8,24,40)); P9.save(f'fz/{i:04d}.jpg',quality=93)
print(M)
