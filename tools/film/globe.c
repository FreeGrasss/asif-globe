#include <math.h>
#include <stdint.h>
typedef uint8_t u8;
static inline float cl(float v,float a,float b){return v<a?a:v>b?b:v;}
static inline float ss(float a,float b,float v){v=cl((v-a)/(b-a),0,1);return v*v*(3-2*v);}
// value layer A (equirect, float 0..1), lut 256 rgba float; ice N (polar grid) ; ghost line (polar grid u8)
void render(u8*o,int W,int H,float cx,float cy,float R,const float*M,const u8*E,const u8*L,int ew,int eh,
 const float*A,const float*Q,int aw,int ah,const float*lut,float aa,int landmode,
 const float*I,int iw,int ih,const float*il,float ia,const u8*G,int gw,int gh,float ga,float dim,float glow){
 #pragma omp parallel for schedule(dynamic,16)
 for(int j=0;j<H;j++)for(int i=0;i<W;i++){
  float x=(i+.5f-cx)/R,y=(cy-j-.5f)/R,r=sqrtf(x*x+y*y);u8*p=o+3*(j*W+i);
  float out=(r-1)*R; if(out>.5f){float g=glow*.55f*expf(-(r-1)*22.f);if(g>.002f){p[0]=cl(p[0]+g*70,0,255);p[1]=cl(p[1]+g*140,0,255);p[2]=cl(p[2]+g*220,0,255);}continue;}
  float q=r>=1?.99999f/r:1,X=x*q,Y=y*q,Z=sqrtf(cl(1-X*X-Y*Y,0,1));
  float w0=M[0]*X+M[3]*Y+M[6]*Z,w1=M[1]*X+M[4]*Y+M[7]*Z,w2=M[2]*X+M[5]*Y+M[8]*Z;
  float u=atan2f(w1,w0)/6.2831853f;if(u<0)u+=1;float v=acosf(cl(w2,-1,1))/3.14159265f;
  float c[3],ld;{float a=u*ew-.5f,b=cl(v*eh-.5f,0,eh-1.001f);int i0=(int)floorf(a),j0=(int)b;float fa=a-i0,fb=b-j0;i0=(i0+ew)%ew;int i1=(i0+1)%ew;
   const u8*e0=E+3*(j0*ew),*e1=e0+3*ew;for(int k=0;k<3;k++)c[k]=((e0[3*i0+k]*(1-fa)+e0[3*i1+k]*fa)*(1-fb)+(e1[3*i0+k]*(1-fa)+e1[3*i1+k]*fa)*fb)/255.f;
   const u8*l0=L+j0*ew,*l1=l0+ew;ld=((l0[i0]*(1-fa)+l0[i1]*fa)*(1-fb)+(l1[i0]*(1-fa)+l1[i1]*fa)*fb)/255.f;}
  float land=ss(.3f,.7f,ld);
  if(ia>0.001f&&w2>.4f){float la=asinf(cl(w2,-1,1)),e=.0818191908f*w2,rho=12353.62f*tanf((1.57079633f-la)*.5f)/powf((1-e)/(1+e),.0409095954f);float d=sqrtf(w0*w0+w1*w1)+1e-7f,s0=w1/d,c0=w0/d;/*lon+45*/float s=(s0+c0)*.70710678f,k=(c0-s0)*.70710678f;float px=rho*s,py=-rho*k;float a=(px+3850)/7600,b=(5850-py)/11200;
   if(a>0&&a<1&&b>0&&b<1){float ax=cl(a*iw-.5f,0,iw-1.001f),by=cl(b*ih-.5f,0,ih-1.001f);int i0=(int)ax,j0=(int)by;float fa=ax-i0,fb=by-j0;const float*z=I+j0*iw+i0;float t=(z[0]*(1-fa)+z[1]*fa)*(1-fb)+(z[iw]*(1-fa)+z[iw+1]*fa)*fb;
    float al=ss(.10f,.30f,t)*(1-land)*ia;const float*q=il+3*(int)(cl(t*1.02f,0,1)*255);for(int n=0;n<3;n++)c[n]+=(q[n]-c[n])*al;
    if(ga>0){ax=cl(a*gw-.5f,0,gw-1.001f);by=cl(b*gh-.5f,0,gh-1.001f);i0=(int)ax;j0=(int)by;fa=ax-i0;fb=by-j0;const u8*g=G+j0*gw+i0;float t=((g[0]*(1-fa)+g[1]*fa)*(1-fb)+(g[gw]*(1-fa)+g[gw+1]*fa)*fb)/255.f*ga*(1-land);c[0]+=(1.f-c[0])*t;c[1]+=(.42f-c[1])*t;c[2]+=(.12f-c[2])*t;}}}
  if(aa>0.001f){float a=u*aw-.5f,b=cl(v*ah-.5f,0,ah-1.001f);int i0=(int)floorf(a),j0=(int)b;float fa=a-i0,fb=b-j0;i0=(i0+aw)%aw;int i1=(i0+1)%aw;const float*z=A+j0*aw,*y1=z+aw;float t=cl((z[i0]*(1-fa)+z[i1]*fa)*(1-fb)+(y1[i0]*(1-fa)+y1[i1]*fa)*fb,0,1)*255;int k=(int)t;if(k>254)k=254;float f=t-k;const float*q=lut+4*k;float al=(q[3]*(1-f)+q[7]*f)*aa;if(landmode)al*=1-land;
   if(Q){const float*m0=Q+j0*aw,*m1=m0+aw;float m=(m0[i0]*(1-fa)+m0[i1]*fa)*(1-fb)+(m1[i0]*(1-fa)+m1[i1]*fa)*fb;m=ss(.35f,.65f,m);static const float gr[3]={.33f,.37f,.42f};float lm=.7f+.7f*(.3f*c[0]+.55f*c[1]+.15f*c[2]);for(int n=0;n<3;n++)c[n]+=(gr[n]*lm-c[n])*(1-m)*aa;al*=m;}
   float lum=landmode==0?(.80f+.5f*(.3f*c[0]+.55f*c[1]+.15f*c[2])):1;for(int n=0;n<3;n++)c[n]+=((q[n]*(1-f)+q[4+n]*f)*lum-c[n])*al;
   if(landmode==0){float gl=1-fabsf(ld-.5f)*2;c[0]*=1-.45f*gl*aa;c[1]*=1-.45f*gl*aa;c[2]*=1-.45f*gl*aa;}}
  float sh=(.50f+.50f*ss(0,.55f,Z))*dim,rim=.16f*powf(1-Z,3)*glow;float cov=cl(.5f-out,0,1);
  float add[3]={.25f,.55f,.95f};for(int n=0;n<3;n++){float z=cl(c[n]*sh+add[n]*rim,0,1)*255;p[n]=(u8)(p[n]*(1-cov)+z*cov+.5f);}
 }}
