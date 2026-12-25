"""A canvas that takes Godot's draw_ calls."""
import cv2,numpy as np,math
import gdlib as L
_I={}
def img(p):
    if p not in _I:_I[p]=cv2.imread(p,-1)
    return _I[p]
class Canvas:
    def __init__(s,w,h):s.w,s.h=w,h;s.T={};s.bad={}
    def begin(s,im,cam,z):s.i=im;s.cam=cam;s.z=z;s.T={}
    def tf(s,n):
        t=s.T.get(id(n));z=s.z
        if t is None:m=np.array([[z,0,0],[0,z,0]],float)
        else:
            o,r,k=t;c,q=math.cos(r)*z,math.sin(r)*z;m=np.array([[c*k.x,-q*k.y,o.x*z],[q*k.x,c*k.y,o.y*z]])
        m[0,2]+=(n.position.x-s.cam[0])*z+s.w/2;m[1,2]+=(n.position.y-s.cam[1])*z+s.h/2;return m
    def pt(s,m,p):return np.array([[m[0,0]*q.x+m[0,1]*q.y+m[0,2],m[1,0]*q.x+m[1,1]*q.y+m[1,2]] for q in p])
    def sh(s,P,pad,a,col,f):
        if not np.isfinite(P).all():s.bad['nan']=s.bad.get('nan',0)+1;return
        a=min(max(a,0.),1.)
        if a<=.004:return
        x0,y0=np.floor(P.min(0)-pad).astype(int);x1,y1=np.ceil(P.max(0)+pad).astype(int)+1;x0,y0=max(x0,0),max(y0,0);x1,y1=min(x1,s.w),min(y1,s.h)
        if x1<=x0 or y1<=y0:return
        v=s.i[y0:y1,x0:x1];o=v.copy();c=tuple(int(min(max(q,0),1)*255+.5) for q in(col.b,col.g,col.r));f(o,np.round((P-[x0,y0])*16).astype(np.int32),c);cv2.addWeighted(o,a,v,1-a,0,v)
    def set_transform(s,n,o=None,r=0.,k=None):s.T[id(n)]=(o or L.V2(),r,k or L.V2(1,1))
    def circle(s,n,p,r,c,*a):
        if r<=0:return
        k=max(12,min(48,int(r*s.z*.9)+8));s.poly(n,[L.V2(p.x+r*math.cos(i*L.TAU/k),p.y+r*math.sin(i*L.TAU/k)) for i in range(k)],c)
    def poly(s,n,p,c):P=s.pt(s.tf(n),p);s.sh(P,1,c.a,c,lambda o,q,k:cv2.fillPoly(o,[q],k,cv2.LINE_AA,4))
    def lines(s,n,p,c,w,closed=False):
        m=s.tf(n);P=s.pt(m,p);k=math.sqrt(abs(m[0,0]*m[1,1]-m[0,1]*m[1,0]));w=max((w if w>0 else .3)*k,.6);al=c.a*min(w,1)
        if w<3:s.sh(P,w+1,al,c,lambda o,q,z:cv2.polylines(o,[q],closed,z,max(1,int(round(w))),cv2.LINE_AA,4));return
        def f(o,q,z):                       # butt ends, as Godot's are
            F=q/16.
            for a,b in zip(F[:-1],F[1:]):
                d=b-a;l=np.hypot(*d)
                if l<1e-3:continue
                e=np.array([-d[1],d[0]])/l*w/2;cv2.fillPoly(o,[np.round(np.array([a+e,b+e,b-e,a-e])*16).astype(np.int32)],z,cv2.LINE_AA,4)
            for a in F[1:-1]:cv2.circle(o,tuple(np.round(a*16).astype(int).tolist()),int(w*8),z,-1,cv2.LINE_AA,4)
        s.sh(P,w+1,al,c,f)
    def line(s,n,a,b,c,w=-1.,*x):s.lines(n,[a,b],c,w)
    def dashed_line(s,n,a,b,c,w=1.,d=2.,*x):s.lines(n,[a,b],c,w)
    def polyline(s,n,p,c,w=-1.,*x):
        if len(p)<2:s.bad['polyline<2']=1;return
        s.lines(n,p,c,w)
    def arc(s,n,p,r,a,b,k,c,w=-1.,*x):s.lines(n,[L.V2(p.x+r*math.cos(a+(b-a)*i/(k-1)),p.y+r*math.sin(a+(b-a)*i/(k-1))) for i in range(k)],c,w)
    def rect(s,n,r,c,fill=True,w=-1.,*x):
        a,b=r.position,r.end;p=[a,L.V2(b.x,a.y),b,L.V2(a.x,b.y)]
        s.poly(n,p,c) if fill else s.lines(n,p+[a],c,w)
    def colored_polygon(s,n,p,c,uv=None,tex=None):
        if len(p)<3:s.bad['polygon<3']=1;return
        A=sum(p[i].x*p[(i+1)%len(p)].y-p[(i+1)%len(p)].x*p[i].y for i in range(len(p)))
        if abs(A)<1e-6 and len(p)>3:s.bad['flat polygon']=s.bad.get('flat polygon',0)+1
        if tex is not None:return s.textured(n,p,uv,tex,c)
        s.poly(n,p,c)
    def polygon(s,n,p,cs,*x):
        k=len(cs);s.poly(n,p,L.Col(*[sum(getattr(c,q) for c in cs)/k for q in 'rgba']))
    def primitive(s,n,p,cs,uv,*x):
        if len(cs)==1:return s.poly(n,p,cs[0])
        s.polygon(n,p,cs)
    def warp(s,I,M,al,mod,mask=None):
        h,w=I.shape[:2];Q=np.array([[0,0],[w,0],[w,h],[0,h]])@M[:,:2].T+M[:,2] if mask is None else mask;x0,y0=np.maximum(np.floor(Q.min(0)).astype(int)-1,0);x1,y1=np.ceil(Q.max(0)).astype(int)+2;x1,y1=min(x1,s.w),min(y1,s.h)
        if x1<=x0 or y1<=y0 or al<=.004:return
        N=M.copy();N[:,2]-=[x0,y0];k=math.sqrt(abs(np.linalg.det(N[:,:2])));o=cv2.warpAffine(I,N,(int(x1-x0),int(y1-y0)),flags=cv2.INTER_AREA if k<1 else cv2.INTER_LINEAR).astype(np.float32)
        a=o[...,3:]*(al/255.)
        if mask is not None:q=np.zeros(o.shape[:2],np.uint8);cv2.fillPoly(q,[np.round((mask-[x0,y0])*16).astype(np.int32)],255,cv2.LINE_AA,4);a=a*(q[...,None]/255.)
        v=s.i[y0:y1,x0:x1];v[:]=(v*(1-a)+np.minimum(o[...,:3]*np.array([mod.b,mod.g,mod.r],np.float32),255)*a).clip(0,255).astype(np.uint8)
    def texture_rect_region(s,n,tex,d,r,mod=None,*x):
        mod=mod or L.Col(1,1,1);I=img(tex.path);a,b=int(r.position.x),int(r.position.y);c=I[b:b+int(r.size.y),a:a+int(r.size.x)];m=s.tf(n);kx,ky=d.size.x/r.size.x,d.size.y/r.size.y
        M=np.array([[m[0,0]*kx,m[0,1]*ky,m[0,0]*d.position.x+m[0,1]*d.position.y+m[0,2]],[m[1,0]*kx,m[1,1]*ky,m[1,0]*d.position.x+m[1,1]*d.position.y+m[1,2]]]);s.warp(c,M,min(mod.a,1),mod)
    def texture_rect(s,n,tex,d,tile=False,mod=None,*x):sz=tex.get_size();s.texture_rect_region(n,tex,d,L.R2(L.V2(),sz),mod)
    def textured(s,n,p,uv,tex,c):
        I=img(tex.path);h,w=I.shape[:2];P=s.pt(s.tf(n),p);S=np.array([[u.x*w,u.y*h] for u in uv]);A_=np.c_[S,np.ones(len(S))];M=np.linalg.lstsq(A_,P,rcond=None)[0].T;s.warp(I,M,min(c.a,1),c,mask=P)
    def string(s,*a):pass
    string_outline=multiline_string=style_box=string
