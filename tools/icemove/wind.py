import re,json,datetime as D,pandas as pd,sys
src=open('move.py').read().split('\nif __name__')[0]; exec(src)
T=[D.datetime.strptime(re.search(r'_(\d{10})_',f).group(1),'%Y%m%d%H')+D.timedelta(hours=6) for f in F]; Z=np.load('move.npz'); U,V=Z['U'],Z['V']; dist=nd.distance_transform_edt(~land)*3.125
# geography of every point of the grid
def inv(c,r):
    x,y=(-3850+3.125*(c+350.5))*1e3,(5850-3.125*(r+900.5))*1e3; a,e=6378273.,.081816153; s=np.radians(70); t=np.tan(np.pi/4-s/2)/((1-e*np.sin(s))/(1+e*np.sin(s)))**(e/2); m=np.cos(s)/np.sqrt(1-(e*np.sin(s))**2); k=np.pi/2-2*np.arctan(np.hypot(x,y)*t/(a*m)); E=e*e
    return np.degrees(np.arctan2(x,-y))-45,np.degrees(k+(E/2+5*E**2/24+E**3/12)*np.sin(2*k)+(7*E**2/48+29*E**3/240)*np.sin(4*k))
def rc(lo,la):
    a,e=6378273.,.081816153; s=np.radians(70); t=lambda f:np.tan(np.pi/4-f/2)/((1-e*np.sin(f))/(1+e*np.sin(f)))**(e/2); m=np.cos(s)/np.sqrt(1-(e*np.sin(s))**2); q=a*m*t(np.radians(la))/t(s); g=np.radians(lo+45); return (q*np.sin(g)/1e3+3850)/3.125-.5-350,(5850+q*np.cos(g)/1e3)/3.125-.5-900
K=16; cy,cx=np.mgrid[8:H[0]:K,8:H[1]:K]; lo,la=inv(cx,cy); g=np.radians(lo+45)      # east there points to (cos g, sin g) on the paper, north to (-sin g, cos g)
from PIL import Image
WC={}
def wind(t):
    k=t.strftime('%Y%m%d%H')
    if k not in WC:
        a=np.asarray(Image.open(f'/tmp/wd/wd/{k}.webp').convert('RGB')).astype(float); u,v=a[...,1]/255*100-50,a[...,2]/255*100-50; y=(90-la)/180*180-.5; x=(lo%360)-.5; s=lambda z:nd.map_coordinates(z,[np.clip(y,0,179),x],order=1,mode='grid-wrap'); e,n=s(u),s(v); WC[k]=(e*np.cos(g)-n*np.sin(g), e*np.sin(g)+n*np.cos(g))
    return WC[k]
def meanwind(t0,t1):
    q=[t0+D.timedelta(hours=6*i) for i in range(int((t1-t0).total_seconds()/21600)+1)]; w=[wind(t) for t in q]; ww=np.ones(len(q)); ww[0]=ww[-1]=.5; return sum(a*b[0] for a,b in zip(ww,w))/ww.sum(),sum(a*b[1] for a,b in zip(ww,w))/ww.sum()
if __name__=="__main__":
    print(T[0],T[-1],wind(T[-1])[0].mean(), la.min(), la.max())
    G=[i for i in range(len(U)) if (T[i+1]-T[i]).days==1]; DX=np.array([U[i][cy,cx]*3.125 for i in G]); DY=np.array([-V[i][cy,cx]*3.125 for i in G]); W=np.array([meanwind(T[i],T[i+1]) for i in G]); ice=np.array([(A[i][cy,cx]>85)&(A[i][cy,cx]<=100)&(dist[cy,cx]>12) for i in G])
    z=(DX+1j*DY); w=W[:,0]+1j*W[:,1]; m=ice
    c=(z[m]*np.conj(w[m])).sum()/(np.abs(w[m])**2).sum(); print('one number for all: %.2f km/day per m/s = %.2f%% , turned %.0f deg'%(abs(c),abs(c)/86.4*100,np.degrees(np.angle(c))),'explains %.2f'%(1-(np.abs(z-c*w)[m]**2).sum()/(np.abs(z)[m]**2).sum()))
    # per place, neighbours together, a turning and a steady part (the current), one day left out each time
    def fit(use):
        q=ice*use[:,None,None]; S=lambda x:nd.gaussian_filter(x.real,5)+1j*nd.gaussian_filter(x.imag,5) if np.iscomplexobj(x) else nd.gaussian_filter(x.astype(float),5)
        n=S(q.sum(0).astype(float))+1e-6; sw=S((q*w).sum(0)); sz=S((q*z).sum(0)); sww=S((q*np.abs(w)**2).sum(0)); szw=S((q*z*np.conj(w)).sum(0)); L=.15*sww+1; a=(szw-sz*np.conj(sw)/n+c*L)/(sww-np.abs(sw)**2/n+L); return a,(sz-a*sw)/n
    e0=e1=ez=0; 
    for d in range(len(G)):
        use=np.ones(len(G)); use[max(0,d-1):d+2]=0; a,b=fit(use); q=ice[d]; e0+=(np.abs(z[d]-c*w[d])[q]**2).sum(); e1+=(np.abs(z[d]-a*w[d]-b)[q]**2).sum(); ez+=(np.abs(z[d])[q]**2).sum()
    print('explains, one day left out: one number %.2f, per place %.2f'%(1-e0/ez,1-e1/ez)); a,b=fit(np.ones(len(G))); np.savez('fit.npz',a=a,b=b,c=c); print('per place: %% of the wind'%(),np.percentile(np.abs(a)[ice[-1]]/86.4*100,[5,50,95]).round(2),'turn',np.percentile(np.degrees(np.angle(a))[ice[-1]],[5,50,95]).round(),'current km/day',np.percentile(np.abs(b)[ice[-1]],[5,50,95]).round(1))
    # laid beside the buoys
    B=pd.read_csv('/home/claude/asif-charts.github.io/charts/buoys/tracks.csv'); B['t']=pd.to_datetime(B.date); R=[]
    for bid,gr in B.groupby('id'):
        gr=gr.drop_duplicates('t').set_index('t')
        for k,i in enumerate(G):
            for sh in (0,):
                d0=pd.Timestamp(T[i]).normalize()+pd.Timedelta(days=sh); d1=d0+pd.Timedelta(days=1)
                if d0 in gr.index and d1 in gr.index:
                    p,q=gr.loc[d0],gr.loc[d1]; c0,r0=rc(p.lon,p.lat); c1,r1=rc(q.lon,q.lat)
                    if 5<c0<H[1]-5 and 5<r0<H[0]-5 and dist[int(r0),int(c0)]>60 and 85<A[i][int(r0),int(c0)]<=100: j,l=min(int(r0)//K,cy.shape[0]-1),min(int(c0)//K,cy.shape[1]-1); R.append((complex(c1-c0,-(r1-r0))*3.125,z[k,j,l],a[j,l]*w[k,j,l]+b[j,l]))
    R=np.array(R); ok=np.abs(R[:,0])<80; R=R[ok]
    for n,q in(("measured from the ice",1),("from the wind",2)): print(n,len(R),'corr %.3f'%(abs((R[:,q]*np.conj(R[:,0])).sum())/np.sqrt((abs(R[:,q])**2).sum()*(abs(R[:,0])**2).sum())),'slope %.2f'%((R[:,q]*np.conj(R[:,0])).real.sum()/(abs(R[:,0])**2).sum()),'median error %.1f km/day of %.1f'%(np.median(abs(R[:,q]-R[:,0])),abs(R[:,0]).mean()))
