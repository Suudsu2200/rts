"""The slice of Godot the game's scripts use, enough to run them outside it."""
import math,random as _r,builtins
PI=math.pi;TAU=math.tau;INF=math.inf;NAN=math.nan
class V2:
    __slots__=('x','y')
    def __init__(s,x=0.0,y=None):
        if y is None:
            if x==0.0 and not isinstance(x,(V2,)):s.x=s.y=0.0;return
            s.x,s.y=float(x.x),float(x.y)
        else:s.x,s.y=float(x),float(y)
    def _w(s,k,v):return type(s)(v,s.y) if k=='x' else type(s)(s.x,v)
    def __add__(s,o):return type(s)(s.x+o.x,s.y+o.y)
    def __sub__(s,o):return type(s)(s.x-o.x,s.y-o.y)
    def __mul__(s,o):
        if isinstance(o,V2):return type(s)(s.x*o.x,s.y*o.y)
        if isinstance(o,(int,float)):return V2(s.x*o,s.y*o) if isinstance(o,float) else type(s)(s.x*o,s.y*o)
        return NotImplemented
    __rmul__=__mul__
    def __truediv__(s,o):return V2(s.x/o.x,s.y/o.y) if isinstance(o,V2) else V2(s.x/o,s.y/o)
    def __neg__(s):return type(s)(-s.x,-s.y)
    def __pos__(s):return s
    def __eq__(s,o):return isinstance(o,V2) and s.x==o.x and s.y==o.y
    def __ne__(s,o):return not s==o
    def __hash__(s):return hash((s.x,s.y))
    def __repr__(s):return f'({s.x:.3f}, {s.y:.3f})'
    def __getitem__(s,i):return (s.x,s.y)[i]
    def length(s):return math.hypot(s.x,s.y)
    def length_squared(s):return s.x*s.x+s.y*s.y
    def normalized(s):l=math.hypot(s.x,s.y);return V2(s.x/l,s.y/l) if l>0 else V2(0.,0.)
    def angle(s):return math.atan2(s.y,s.x)
    def angle_to(s,o):return math.atan2(s.x*o.y-s.y*o.x,s.x*o.x+s.y*o.y)
    def angle_to_point(s,o):return (o-s).angle()
    def rotated(s,a):c,n=math.cos(a),math.sin(a);return V2(s.x*c-s.y*n,s.x*n+s.y*c)
    def orthogonal(s):return V2(s.y,-s.x)
    def lerp(s,o,k):return V2(s.x+(o.x-s.x)*k,s.y+(o.y-s.y)*k)
    def slerp(s,o,k):return s.rotated(s.angle_to(o)*k)
    def dot(s,o):return s.x*o.x+s.y*o.y
    def cross(s,o):return s.x*o.y-s.y*o.x
    def distance_to(s,o):return math.hypot(s.x-o.x,s.y-o.y)
    def distance_squared_to(s,o):return (s.x-o.x)**2+(s.y-o.y)**2
    def direction_to(s,o):return (o-s).normalized()
    def limit_length(s,m=1.0):l=s.length();return s*(m/l) if l>m else s
    def clamp(s,a,b):return type(s)(min(max(s.x,a.x),b.x),min(max(s.y,a.y),b.y))
    def floor(s):return V2(math.floor(s.x),math.floor(s.y))
    def round(s):return V2(round(s.x),round(s.y))
    def abs(s):return type(s)(abs(s.x),abs(s.y))
    def move_toward(s,o,d):v=o-s;l=v.length();return o if l<=d or l<1e-6 else s+v*(d/l)
    def is_equal_approx(s,o):return abs(s.x-o.x)<1e-5 and abs(s.y-o.y)<1e-5
    def is_zero_approx(s):return s.is_equal_approx(V2())
    def max(s,o):return V2(max(s.x,o.x),max(s.y,o.y))
    def min(s,o):return V2(min(s.x,o.x),min(s.y,o.y))
    def snapped(s,o):return V2(round(s.x/o.x)*o.x,round(s.y/o.y)*o.y)
    @staticmethod
    def from_angle(a):return V2(math.cos(a),math.sin(a))
class V2i(V2):
    __slots__=()
    def __init__(s,x=0,y=None):
        if y is None:x,y=(x.x,x.y) if isinstance(x,V2) else (0,0)
        s.x,s.y=int(x),int(y)
V2.ZERO=V2(0,0);V2.ONE=V2(1,1);V2.INF=V2(INF,INF);V2.UP=V2(0,-1);V2.DOWN=V2(0,1);V2.LEFT=V2(-1,0);V2.RIGHT=V2(1,0)
V2i.ZERO=V2i(0,0);V2i.ONE=V2i(1,1);V2i.UP=V2i(0,-1);V2i.DOWN=V2i(0,1);V2i.LEFT=V2i(-1,0);V2i.RIGHT=V2i(1,0)
class V3:
    def __init__(s,x=0.,y=0.,z=0.):s.x,s.y,s.z=float(x),float(y),float(z)
    def _w(s,k,v):q=V3(s.x,s.y,s.z);setattr(q,k,v);return q
    def __add__(s,o):return V3(s.x+o.x,s.y+o.y,s.z+o.z)
    def __sub__(s,o):return V3(s.x-o.x,s.y-o.y,s.z-o.z)
    def __mul__(s,k):return V3(s.x*k,s.y*k,s.z*k)
    def lerp(s,o,k):return s+(o-s)*k
class Col:
    __slots__=('r','g','b','a')
    def __init__(s,r=0.,g=None,b=None,a=1.0):
        if isinstance(r,Col):s.r,s.g,s.b,s.a=r.r,r.g,r.b,r.a if g is None else float(g)
        elif isinstance(r,str):
            h=r.lstrip('#');s.r,s.g,s.b=[int(h[i:i+2],16)/255 for i in(0,2,4)];s.a=1.0 if g is None else g
        elif b is None:raise TypeError('Color()')if g is not None else TypeError('Color() of one number') if r else None or _black(s)
        else:s.r,s.g,s.b,s.a=float(r),float(g),float(b),float(a)
    def _w(s,k,v):q=Col(s);setattr(q,k,float(v));return q
    def lerp(s,o,k):return Col(s.r+(o.r-s.r)*k,s.g+(o.g-s.g)*k,s.b+(o.b-s.b)*k,s.a+(o.a-s.a)*k)
    def lightened(s,k):return Col(s.r+(1-s.r)*k,s.g+(1-s.g)*k,s.b+(1-s.b)*k,s.a)
    def darkened(s,k):return Col(s.r*(1-k),s.g*(1-k),s.b*(1-k),s.a)
    def __mul__(s,o):return Col(s.r*o.r,s.g*o.g,s.b*o.b,s.a*o.a) if isinstance(o,Col) else Col(s.r*o,s.g*o,s.b*o,s.a*o)
    def __eq__(s,o):return isinstance(o,Col) and (s.r,s.g,s.b,s.a)==(o.r,o.g,o.b,o.a)
    def __hash__(s):return hash((s.r,s.g,s.b,s.a))
    def __repr__(s):return f'Color({s.r:.2f},{s.g:.2f},{s.b:.2f},{s.a:.2f})'
Col.WHITE=Col(1,1,1);Col.BLACK=Col(0,0,0);Col.TRANSPARENT=Col(0,0,0,0)
class R2:
    def __init__(s,a=None,b=None,c=None,d=None):
        if a is None:s.position,s.size=V2(),V2()
        elif c is None:s.position,s.size=a,b
        else:s.position,s.size=V2(a,b),V2(c,d)
    @property
    def end(s):return s.position+s.size
    def has_point(s,p):return s.position.x<=p.x<s.end.x and s.position.y<=p.y<s.end.y
    def grow(s,k):return R2(s.position-V2(k,k),s.size+V2(2*k,2*k))
    def get_center(s):return s.position+s.size*0.5
    def intersects(s,o):return s.position.x<o.end.x and o.position.x<s.end.x and s.position.y<o.end.y and o.position.y<s.end.y
    def _w(s,k,v):q=R2(s.position,s.size);setattr(q,k,v);return q
class T2:
    def __init__(s,rot=0.,a=None,b=None,c=None):
        if b is None:sc,sk,o=V2(1,1),0,a
        else:sc,sk,o=a,b,c
        s.x=V2(math.cos(rot),math.sin(rot))*sc.x;s.y=V2(-math.sin(rot+sk),math.cos(rot+sk))*sc.y;s.origin=o or V2()
    def __mul__(s,p):return s.x*p.x+s.y*p.y+s.origin if isinstance(p,V2) else A(s*q for q in p)
class A(list):
    def size(s):return len(s)
    def is_empty(s):return not s
    def push_back(s,x):s.append(x)
    def push_front(s,x):s.insert(0,x)
    def append_array(s,o):s.extend(o)
    def pop_front(s):return s.pop(0) if s else None
    def pop_back(s):return s.pop() if s else None
    def back(s):return s[-1]
    def front(s):return s[0]
    def has(s,x):return x in s
    def find(s,x,*a):return s.index(x) if x in s else -1
    def erase(s,x):
        if x in s:s.remove(x)
    def remove_at(s,i):del s[i]
    def resize(s,n):
        while len(s)>n:s.pop()
        while len(s)<n:s.append(0)
    def fill(s,x):s[:]=[x]*len(s)
    def filter(s,f):return A(x for x in s if f(x))
    def map(s,f):return A(f(x) for x in s)
    def any(s,f):return any(f(x) for x in s)
    def all(s,f):return all(f(x) for x in s)
    def reduce(s,f,i=None):
        for x in s:i=f(i,x) if i is not None else x
        return i
    def duplicate(s,deep=False):return A(s)
    def slice(s,a,b=None):return A(s[a:b])
    def sort_custom(s,f):
        import functools;s.sort(key=functools.cmp_to_key(lambda a,b:-1 if f(a,b) else (1 if f(b,a) else 0)))
    def min(s):return min(s)
    def max(s):return max(s)
    def shuffle(s):_r.shuffle(s)
    def pick_random(s):return _r.choice(s)
    def __add__(s,o):return A(list(s)+list(o))
    def __hash__(s):return id(s)
class D(dict):
    def __getattr__(s,k):
        if k.startswith('__'):raise AttributeError(k)
        try:return s[k[:-2] if k.endswith('_k') and k not in s else k]
        except KeyError:raise AttributeError(f'Dictionary has no key {k!r}: {list(s)[:12]}')
    def __setattr__(s,k,v):s[k]=v
    def _w(s,k,v):s[k]=v;return s
    def has(s,k):return k in s
    def size(s):return len(s)
    def is_empty(s):return not s
    def erase(s,k):return s.pop(k,None) is not None
    def keys(s):return A(dict.keys(s))
    def values(s):return A(dict.values(s))
    def duplicate(s,deep=False):return D(s)
    def merge(s,o,over=False):
        for k,v in o.items():
            if over or k not in s:s[k]=v
    def __hash__(s):return id(s)
COLL={'size','keys','values','get','has','clear','items','pop','copy','update','merge','erase'}
def _ga(o,k):return o[k] if isinstance(o,D) else getattr(o,k)
def _div(a,b):
    if isinstance(a,int) and isinstance(b,int):return int(a/b)
    return a/b
def _mod(a,b):
    if isinstance(a,str):return a%(tuple(b) if isinstance(b,(list,tuple)) else (b,))
    return math.fmod(a,b) if isinstance(a,float) or isinstance(b,float) else int(math.fmod(a,b))
def _it(x):return range(int(x)) if isinstance(x,(int,float)) and not isinstance(x,bool) else (list(x) if isinstance(x,(list,)) else x)
def _setw(o,k,v):
    if isinstance(o,(V2,V3,Col,R2,D)):return o._w(k,v)
    setattr(o,k,v);return o
class Callable_:
    def __init__(s,f,a):s.f,s.a=f,a
    def __call__(s,*b):return s.f(*b,*s.a)
    call=__call__
def _sm(o,n,*a):
    if n=='bind':return Callable_(o,a)
    if n=='call' and callable(o):return o(*a)
    if isinstance(o,str):
        f={'begins_with':lambda q:o.startswith(q),'ends_with':lambda q:o.endswith(q),'to_upper':lambda:o.upper(),'to_lower':lambda:o.lower(),'length':lambda:len(o),'is_empty':lambda:not o,'substr':lambda i,l=-1:o[i:] if l<0 else o[i:i+l],'trim_suffix':lambda q:o[:-len(q)] if o.endswith(q) else o,'trim_prefix':lambda q:o[len(q):] if o.startswith(q) else o,'split':lambda q,*z:A(o.split(q)),'capitalize':lambda:o.replace('_',' ').title(),'join':lambda q:o.join(q),'replace':lambda p,q:o.replace(p,q),'contains':lambda q:q in o,'to_int':lambda:int(o),'hash':lambda:hash(o)}.get(n)
        return f(*a)
    return getattr(o,n)(*a)
STRM={'begins_with','ends_with','to_upper','to_lower','length','is_empty','substr','trim_suffix','trim_prefix','split','capitalize','join','replace','contains','to_int','bind','call','hash'}
sm=lambda a,b,x:(lambda t:t*t*(3-2*t))(min(max((x-a)/(b-a),0.),1.)) if a!=b else float(x>=a)
def lerp(a,b,k):return a.lerp(b,k) if hasattr(a,'lerp') else a+(b-a)*k
def fposmod(a,b):r=math.fmod(a,b);return r+b if (r<0)!=(b<0) and r!=0 else r
def _round(x):return math.floor(abs(x)+.5)*(1 if x>=0 else -1)
class Obj:pass
class Tree(Obj):
    def __init__(s):s.timers=[]
    def create_timer(s,t,*a):
        q=Sig();o=Obj();o.timeout=q;s.timers.append([t,q]);return o
    def step(s,d):
        for t in s.timers:t[0]-=d
        due=[t for t in s.timers if t[0]<=0];s.timers=[t for t in s.timers if t[0]>0]
        for t in due:t[1].emit()
    def __getattr__(s,k):raise AttributeError(k)
class Sig:
    def __init__(s):s.f=[]
    def connect(s,f,*a):s.f.append(f)
    def emit(s,*a):
        for f in s.f:f(*a)
TREE=Tree();CLOCK=[0.0]
class Time_:
    @staticmethod
    def get_ticks_msec():return int(CLOCK[0]*1000)
class Engine_:
    time_scale=1.0
    @staticmethod
    def get_physics_interpolation_fraction():return 0.0
class Res:
    @staticmethod
    def exists(p):
        import os;return os.path.exists(p.replace('res://',ROOTP))
ROOTP='/home/claude/rts/'
class Geo:
    @staticmethod
    def get_closest_point_to_segment(p,a,b):
        d=b-a;l=d.length_squared();return a if l==0 else a+d*min(max((p-a).dot(d)/l,0),1)
class Node:
    """Node2D: a place, and drawing onto whichever canvas is up."""
    cv=None
    def __init__(s):s.position=V2();s.visible=True;s.z_index=0;s.children=[];s.scale=V2(1,1);s.rotation=0.;s.modulate=Col(1,1,1);s.draw=Sig();s.name='';s.self_modulate=Col(1,1,1)
    def add_child(s,c,*a):
        s.children.append(c);c._parent=s
        if hasattr(c,'_ready') and not getattr(c,'_noready',0):c._ready()
    def queue_free(s):s._freed=True
    def get_instance_id(s):return id(s)
    def queue_redraw(s):pass
    def get_tree(s):return TREE
    def reset_physics_interpolation(s):pass
    def get_global_mouse_position(s):return V2(-9999,-9999)
    def get_viewport_rect(s):return R2(0,0,1280,720)
    def __getattr__(s,k):
        if k.startswith('draw_'):
            f=getattr(Node.cv,k[5:]);return lambda *a:f(s,*a)
        raise AttributeError(f'{type(s).__name__} has no {k}')
class RefCounted(Obj):pass
NODE_NAMES={'position','visible','z_index','scale','rotation','modulate','add_child','queue_free','queue_redraw','get_tree','reset_physics_interpolation','get_viewport_rect','physics_interpolation_mode','y_sort_enabled','self_modulate','get_global_mouse_position'}
DRAWS={'draw_'+n for n in'circle line set_transform rect arc colored_polygon string texture_rect polyline primitive texture_rect_region string_outline multiline_string polygon dashed_line style_box'.split()}
def is_instance_valid(o):return o is not None and not getattr(o,'_freed',False)
class Grad(Obj):
    def __init__(s):s.colors=A();s.offsets=A()
    new=classmethod(lambda c:c())
    def set_color(s,i,c):
        while len(s.colors)<=i:s.colors.append(Col(1,1,1))
        s.colors[i]=c
    def set_offset(s,i,c):pass
class GradTex(Obj):
    FILL_RADIAL=1;width=64;height=64
    new=classmethod(lambda c:c())
    @property
    def path(s):
        import numpy as np,gdview
        k=f'grad{id(s)}'
        if k not in gdview._I:
            y,x=np.mgrid[0:64,0:64];r=np.clip(np.hypot(x-31.5,y-31.5)/32,0,1);C_=s.gradient.colors;O=s.gradient.offsets if len(s.gradient.offsets)==len(C_) else [i/(len(C_)-1) for i in range(len(C_))];gdview._I[k]=np.stack([np.interp(r,O,[getattr(c,q) for c in C_])*255 for q in 'bgra'],-1).astype(np.uint8)
        return k
    def get_size(s):return V2(64,64)
ENV=dict(GradientTexture2D=GradTex,Gradient=Grad,floorf=lambda x:float(math.floor(x)),ceilf=lambda x:float(math.ceil(x)),roundf=lambda x:float(_round(x)),PI=PI,TAU=TAU,INF=INF,NAN=NAN,Vector2=V2,Vector2i=V2i,Vector3=V3,Color=Col,Rect2=R2,Rect2i=R2,Transform2D=T2,Array=lambda x=():A(x),Dictionary=D,
 PackedVector2Array=lambda x=():A(V2(q) for q in x),PackedColorArray=lambda x=():A(x),PackedFloat32Array=lambda x=():A(float(q) for q in x),PackedInt32Array=lambda x=():A(int(q) for q in x),PackedStringArray=lambda x=():A(x),PackedByteArray=lambda x=():A(x),
 smoothstep=sm,lerpf=lambda a,b,k:a+(b-a)*k,lerp=lerp,clampf=lambda x,a,b:float(min(max(x,a),b)),clampi=lambda x,a,b:int(min(max(x,a),b)),clamp=lambda x,a,b:min(max(x,a),b),mini=lambda a,b:int(min(a,b)),maxi=lambda a,b:int(max(a,b)),minf=lambda a,b:float(min(a,b)),maxf=lambda a,b:float(max(a,b)),min=min,max=max,abs=lambda x:x.abs() if isinstance(x,V2) else abs(x),absf=abs,absi=abs,
 sin=math.sin,cos=math.cos,tan=math.tan,atan2=math.atan2,asin=math.asin,acos=math.acos,atan=math.atan,tanh=math.tanh,pow=lambda a,b:(math.nan if a<0 and b!=int(b) else a**b),sqrt=lambda x:math.sqrt(x) if x>=0 else math.nan,exp=math.exp,log=math.log,floor=lambda x:float(math.floor(x)),ceil=lambda x:float(math.ceil(x)),round=_round,floori=math.floor,ceili=math.ceil,roundi=lambda x:int(_round(x)),fposmod=fposmod,posmod=lambda a,b:a%b,fmod=math.fmod,wrapi=lambda x,a,b:a+(x-a)%(b-a),wrapf=lambda x,a,b:a+fposmod(x-a,b-a),inverse_lerp=lambda a,b,x:(x-a)/(b-a),remap=lambda x,a,b,c,d:c+(x-a)/(b-a)*(d-c),
 lerp_angle=lambda a,b,k:a+(fposmod(b-a+PI,TAU)-PI)*k,angle_difference=lambda a,b:fposmod(b-a+PI,TAU)-PI,randf=_r.random,randi=lambda:_r.randrange(2**32),randf_range=_r.uniform,randi_range=_r.randint,randomize=lambda:None,sign=lambda x:(x>0)-(x<0),signf=lambda x:float((x>0)-(x<0)),signi=lambda x:(x>0)-(x<0),move_toward=lambda a,b,d:b if abs(b-a)<=d else a+math.copysign(d,b-a),is_instance_valid=is_instance_valid,is_equal_approx=lambda a,b:abs(a-b)<1e-5,is_zero_approx=lambda a:abs(a)<1e-5,int=lambda x=0:int(x),float=lambda x=0:float(x),str=lambda *a:''.join(map(str,a)),bool=bool,String=str,print=print,push_warning=print,push_error=print,range=range,deg_to_rad=math.radians,rad_to_deg=math.degrees,snappedf=lambda x,s:round(x/s)*s,is_nan=math.isnan,
 Time=Time_,Engine=Engine_,ResourceLoader=Res,Geometry2D=Geo,Node2D=Node,Control=Node,Camera2D=Node,CanvasItem=Node,
 _div=_div,_mod=_mod,_it=_it,_ga=_ga,_setw=_setw,_sm=_sm,A=A,D=D)


class RandomNumberGenerator:
    """near enough: the same numbers for the same seed"""
    def __init__(s):s._r=__import__('random').Random(0);s._s=0
    @property
    def seed(s):return s._s
    @seed.setter
    def seed(s,v):s._s=v;s._r.seed(v)
    @classmethod
    def new(c):return c()
    def randf(s):return s._r.random()
    def randf_range(s,a,b):return s._r.uniform(a,b)
    def randi_range(s,a,b):return s._r.randint(a,b)

ENV['RandomNumberGenerator']=RandomNumberGenerator
