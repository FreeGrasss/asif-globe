import tifffile,netCDF4,gzip,numpy as np,cv2,glob,time,warnings; from scipy import ndimage as nd; warnings.filterwarnings("ignore")
src=open('flow.py').read().split('gy,gx=')[0].replace("sorted(glob.glob('ice/nh_SIC-LEADS_*.tiff'))","[f for f in sorted(glob.glob('ice/nh_SIC-LEADS_*.tiff')) if f[-14:-12]!='00' and '12_' in f[-14:]]"); exec(src)
body=open('flow.py').read(); fdef=body[body.index('def field'):body.index('if __name__')]; exec(fdef)
print(len(F),F[0],F[-1]); H=A[0].shape; yy,xx=np.indices(H).astype(np.float32)
def warp(z,u,v): return cv2.remap(z,(xx-u).astype(np.float32),(yy-v).astype(np.float32),cv2.INTER_LINEAR)
def run(p,q,S_,W_,R_):
    global R; R=R_; gy,gx=np.mgrid[W_+R_:H[0]-W_-R_:S_,W_+R_:H[1]-W_-R_:S_]; C=np.zeros(gy.shape+(2*R_+1,2*R_+1),np.float32)
    for i in range(gy.shape[0]):
        for j in range(gy.shape[1]):
            y,x=gy[i,j],gx[i,j]
            if land[y-W_:y+W_+1:4,x-W_:x+W_+1:4].mean()>.6: continue
            t=p[y-W_:y+W_+1,x-W_:x+W_+1]
            if t.std()<1.: continue
            C[i,j]=cv2.matchTemplate(q[y-W_-R_:y+W_+R_+1,x-W_-R_:x+W_+R_+1],t,cv2.TM_CCOEFF_NORMED)
    u,v,pk,ok,far=field(C); u[far]=0; v[far]=0; mx=((xx-gx[0,0])/S_).astype(np.float32); my=((yy-gy[0,0])/S_).astype(np.float32); f=lambda z:cv2.remap(z.astype(np.float32),mx,my,cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE); return f(u),f(v)
if __name__=="__main__":
    dist=nd.distance_transform_edt(~land)*3.125; core=dist>150; UU=[];VV=[]; t0=time.time()
    for i in range(len(P)-1):
        a,b=P[i],P[i+1]; u,v=run(a,b,8,22,18); m=core&(A[i]>85)&(A[i]<=100)&(A[i+1]>85)&(A[i+1]<=100); c=lambda p,q:np.corrcoef(p[m],q[m])[0,1]; w=warp(a,u,v); c1=c(w,b)
        # second look, finer, at what is left. The match is found from where the ice was: turn it to where it is now
        du,dv=run(w,b,6,13,4); u2,v2=u+du,v+dv; c2=c(warp(a,u2,v2),b); UU.append(u2);VV.append(v2); print(F[i][-23:-5],'still %.3f first %.3f second %.3f'%(c(a,b),c1,c2),'%.0fs'%(time.time()-t0),flush=True)
    np.savez('move.npz',U=np.array(UU,np.float32),V=np.array(VV,np.float32))
