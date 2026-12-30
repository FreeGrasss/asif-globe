import sys,os,subprocess
src=open('wind.py').read().split('\nif __name__')[0]; exec(src)
from PIL import ImageDraw,ImageFont
from multiprocessing import Pool
f=np.load('fit.npz'); a9,b9=f['a'],f['b']; n9=len(T); D9=[(U[i][cy,cx]-1j*V[i][cy,cx])*3.125 for i in range(n9-1)]
q=np.isfinite(a9); 
def path(t0,t):      # what the wind alone would have done, km, from t0 to t
    out=0; s=t0
    while s<t:
        e=min(s+D.timedelta(hours=3),t); m=s+(e-s)/2; h=m.replace(hour=m.hour//6*6,minute=0,second=0); w=(m-h).total_seconds()/21600; A1=wind(h); 
        try: B1=wind(h+D.timedelta(hours=6))
        except FileNotFoundError: B1=A1
        z=(A1[0]+1j*A1[1])*(1-w)+(B1[0]+1j*B1[1])*w; out=out+(a9*z+b9)*(e-s).total_seconds()/86400; s=e
    return out if not np.isscalar(out) else np.zeros(cy.shape,complex)
jj,ii=np.indices(cy.shape).astype(float)
def at(z,d):      # the field z at the place x-d (d in km)
    y=jj+d.imag/3.125/K; x=ii-d.real/3.125/K; g=lambda q:nd.map_coordinates(q,[y,x],order=1,mode='nearest'); return g(z.real)+1j*g(z.imag)
PW={}
def inday(i,t):
    s=(t-T[i]).total_seconds()/(T[i+1]-T[i]).total_seconds(); whole=PW.setdefault(i,path(T[i],T[i+1])); return D9[i]*s+(path(T[i],t)-whole*s)*.9
def ways(t):      # [(frame, km to go back from here to where this ice was in that frame, distance in days)]
    out=[]; i=max(k for k in range(n9) if T[k]<=t)
    if i==n9-1:
        tot=np.zeros(cy.shape,complex); s=t; steps=[]
        while s>T[-1]: p=max(T[-1],s-D.timedelta(hours=6)); steps.append(path(p,s)*1.1); s=p
        for st in steps: tot=tot+at(st,tot)
        back=tot; k=i
    else: F0=inday(i,t); back=at(F0,F0/2); k=i; ahead=D9[i]-F0; fw=at(ahead,-ahead/2); out.append((i+1,-fw)); 
    if i+2<n9 and i<n9-1: out.append((i+2,-(fw+at(D9[i+1],-fw))))
    out.append((k,back))
    for m in (1,2):
        if k-m>=0: back=back+at(D9[k-m],back+at(D9[k-m],back)/2); out.append((k-m,back))
    return [(k,b,abs((T[k]-t).total_seconds())/86400) for k,b in out]
r0,r1=int((3037-1950)/3.125),int((3037-1950)/3.125)+1026; c0=int((-3200+2756)/3.125)
mx=((xx-8)/K).astype(np.float32); my=((yy-8)/K).astype(np.float32); big=lambda z:cv2.remap(z.astype(np.float32),mx,my,cv2.INTER_LINEAR)
RAMP=np.array([[0,10,38,64],[15,18,62,98],[40,46,112,152],[65,120,176,205],[80,176,212,229],[90,214,233,242],[96,236,245,250],[100,250,252,253]],float)
def ice(t):
    W=ways(t); n=0; s=0; near=min(d for *_,d in W)
    for k,b,d in W:
        w=float(np.exp(-(d/(1.0 if near<.6 else 1.0+near))**2)); z=np.where(A[k]>100,100,A[k]).astype(np.float32); m=(A[k]<=100).astype(np.float32); u,v=big(b.real)/3.125,-big(b.imag)/3.125; s=s+w*warp(z*m,u,v); n=n+w*warp(m,u,v)
    last=A[min(W,key=lambda q:q[2])[0]].astype(np.float32); last=np.where(last>100,np.nan,last); hole=np.hypot(xx-883,yy-970)<45; fill=np.where(hole,99,last); mix=np.clip(n/.25,0,1); z=np.where(n>.02,s/np.maximum(n,1e-3),np.nan); z=np.where(np.isnan(z),fill,np.where(np.isnan(fill),z,z*mix+fill*(1-mix))); q=100-z; q=np.where(q<25,q*(1.45-.45*np.clip(q,0,25)/25),q); return 100-q
L=np.asarray(Image.open('/home/claude/asif-charts.github.io/data/land-arctic-snow.webp').convert('RGB')).astype(np.float32)
FT=lambda s,b=1:ImageFont.truetype('/usr/share/fonts/opentype/inter/Inter-Bold.otf',s)
def frame(j):
    n,t=j; z=ice(t); Z=np.full((1026,1824),np.nan,np.float32); x0=max(0,-c0); part=z[r0:r1,max(0,c0):max(0,c0)+1824]; o=0 if c0>=0 else -c0; Z[:part.shape[0],o:o+part.shape[1]]=part[:,:1824-o]; ld=np.ones((1026,1824),bool); lp=(A[-1]==110)[r0:r1,max(0,c0):]; ld[:lp.shape[0],o:o+lp.shape[1]]=lp[:,:1824-o]
    top=int((2700-1950)/3.125); G=L[top:top+1026]; rgb=np.stack([np.interp(np.nan_to_num(Z,nan=99),RAMP[:,0],RAMP[:,k+1]) for k in range(3)],-1); 
    sea=np.repeat((~ld)[...,None],3,-1); rgb=np.where(sea,rgb,G); edge=ld&nd.binary_dilation(~ld); rgb[edge]*=.55
    im=Image.fromarray(rgb.clip(0,255).astype(np.uint8)); im=im.resize((1920,1080),Image.LANCZOS); d=ImageDraw.Draw(im); fc=t>T[-1]; tx=t.strftime('%a %-d %b, %H:00 UTC'); d.text((36,28),tx,font=FT(40),fill='white',stroke_width=4,stroke_fill=(8,24,40)); d.text((36,82),'forecast: carried on by the wind' if fc else 'measured',font=FT(24),fill=(255,150,90) if fc else (190,225,245),stroke_width=3,stroke_fill=(8,24,40)); d.text((36,1040),'Ice: AWI, AMSR2 (3 km) · Motion: measured from the ice, forecast from NOAA GFS wind · Test, ASIF Charts',font=FT(18),fill='white',stroke_width=3,stroke_fill=(8,24,40)); im.save(f'fr/{n:04d}.jpg',quality=94); return n
if __name__=="__main__":
    os.makedirs('fr',exist_ok=True); 
    if sys.argv[1]=='one': [frame((9000+i,D.datetime.strptime(s,'%Y%m%d%H'))) for i,s in enumerate(sys.argv[2:])]
    else:
        t0=D.datetime(2026,12,22,18); N=int((D.datetime(2027,1,4,6)-t0).total_seconds()/3600); J=[(i,t0+D.timedelta(hours=i)) for i in range(N+1)]
        with Pool(4) as p: print(sum(1 for _ in p.imap_unordered(frame,J,4)))
