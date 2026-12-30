import tifffile,numpy as np,cv2,glob
from scipy import ndimage as nd
F=sorted(glob.glob('ice/nh_SIC-LEADS_*.tiff')); Y=slice(900,2500); X=slice(350,2050)
A=[tifffile.imread(f)[Y,X] for f in F]; land=(A[0]>100)
def feat(a):
    b=a.astype(np.float32); b[a>100]=100; d=np.clip(100-b,0,35); w=(a<=100).astype(np.float32); g=cv2.GaussianBlur(d,(0,0),.9); m=cv2.GaussianBlur(d,(0,0),9)/np.maximum(cv2.GaussianBlur(w,(0,0),9),.05); return (g-m)*w
P=[feat(a) for a in A]
ice=np.array([a for a in A]);
S=8; W=22; R=11
gy,gx=np.mgrid[W+R:A[0].shape[0]-W-R:S,W+R:A[0].shape[1]-W-R:S]
def corr_surf(p,q):
    out=np.zeros(gy.shape+(2*R+1,2*R+1),np.float32)
    for i in range(gy.shape[0]):
        for j in range(gy.shape[1]):
            y,x=gy[i,j],gx[i,j]
            if land[y-W:y+W+1:6,x-W:x+W+1:6].mean()>.6: continue
            t=p[y-W:y+W+1,x-W:x+W+1]
            if t.std()<1.2: continue
            out[i,j]=cv2.matchTemplate(q[y-W-R:y+W+R+1,x-W-R:x+W+R+1],t,cv2.TM_CCOEFF_NORMED)
    return out
def field(C):
    # neighbours help each other: the correlation surfaces are averaged over 3x3 blocks before the peak is taken
    C=nd.uniform_filter(C,(3,3,1,1)); n=2*R+1; k=C.reshape(C.shape[:2]+(-1,)); m=k.argmax(-1); pk=k.max(-1); py,px=np.divmod(m,n)
    def sub(a,b,c): d=a-2*b+c; return np.where(np.abs(d)>1e-6,.5*(a-c)/d,0)
    I,J=np.indices(m.shape); cy=np.clip(py,1,n-2); cx=np.clip(px,1,n-2)
    v=py-R+np.clip(sub(C[I,J,cy-1,cx],C[I,J,cy,cx],C[I,J,cy+1,cx]),-.5,.5); u=px-R+np.clip(sub(C[I,J,cy,cx-1],C[I,J,cy,cx],C[I,J,cy,cx+1]),-.5,.5)
    ok=(pk>.12)
    for _ in range(3):
        mu=nd.generic_filter(np.where(ok,u,np.nan),np.nanmedian,5); mv=nd.generic_filter(np.where(ok,v,np.nan),np.nanmedian,5); ok&=(np.hypot(u-mu,v-mv)<2)
    w=ok*pk; g=lambda z:nd.gaussian_filter(np.where(ok,z,0)*w,1.6)/np.maximum(nd.gaussian_filter(w,1.6),1e-3)
    far=nd.gaussian_filter(w,1.6)<.02
    return g(u),g(v),pk,ok,far
if __name__=="__main__":
    import sys,time,warnings; warnings.filterwarnings("ignore"); t=time.time(); U=[];V=[];K=[]
    for i in range(len(P)-1):
        u,v,pk,ok,far=field(corr_surf(P[i],P[i+1])); u[far]=0; v[far]=0; U.append(u);V.append(v);K.append(ok)
        full=lambda z:cv2.remap(z.astype(np.float32),((np.indices(A[0].shape)[1]-gx[0,0])/S).astype(np.float32),((np.indices(A[0].shape)[0]-gy[0,0])/S).astype(np.float32),cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE)
        uu,vv=full(u),full(v); yy,xx=np.indices(A[0].shape).astype(np.float32); w=cv2.remap(P[i],xx-uu,yy-vv,cv2.INTER_LINEAR); m=(A[i]>85)&(A[i]<=100)&(A[i+1]>85)&(A[i+1]<=100); c=lambda a,b:np.corrcoef(a[m],b[m])[0,1]
        sp=np.hypot(u,v)[ok]*3.125*2; print(F[i][-23:-5],'ok %.2f'%ok.sum(),'corr still %.3f moved %.3f'%(c(P[i],P[i+1]),c(w,P[i+1])),'km/day median %.1f p95 %.1f'%(np.median(sp),np.percentile(sp,95)),'%.0fs'%(time.time()-t),flush=True)
    np.savez('flow.npz',U=np.array(U,np.float32),V=np.array(V,np.float32),K=np.array(K))
