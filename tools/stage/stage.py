"""A stage for the game's own code: a flat field, the real main.gd running on it, and a film of what it draws and plays."""
import sys,os;H=os.path.dirname(os.path.abspath(__file__));sys.path[:0]=[H,'/home/claude/work']
import random,math,re,glob,wave,subprocess,traceback,numpy as np,cv2
import gdc,gdlib as L,gdview
V=L.V2;W_,H_=1280,720;FPS=30;SR=44100
class Terrain:
    """open ground"""
    CELL=32;SIZE=100
    def __getattr__(s,k):
        if k.startswith('is_'):return lambda *a:False
        raise AttributeError(k)
    def nearest_open(s,p,*a):return p
    def cell_of(s,p):return L.V2i(int(p.x//32),int(p.y//32))
    def cell_center(s,c):return V(c.x*32+16,c.y*32+16)
    def level_at(s,p):return 0
    def level_of(s,c):return 0
    def has_los(s,*a):return True
    def push_out(s,p,*a):return p
    def set_blocked(s,*a):pass
    def is_area_free(s,*a):return True
    def find_path(s,a,b,*x):return L.A([b])
    def is_path_cell(s,*a):return True
SFT=open('/home/claude/rts/sfx.gd').read();DB={m[1]:float(m[2]) for m in re.finditer(r'"(\w+)": \[\d+, (-?[\d.]+),',SFT)}
class Snd(L.Node):
    def __init__(s):L.Node.__init__(s);s.log=[];s.last={};s.lo=-9
    def has(s,n):return bool(glob.glob(f'/home/claude/rts/assets/sfx/{n}_1.wav'))
    def play(s,n,p,pitch=1.0):
        t=L.CLOCK[0]
        if not isinstance(p,V):raise TypeError('sound without a place')
        if not s.has(n):s.miss=getattr(s,'miss',set())|{n};return
        if t-s.last.get(n,-9)<.025:return
        s.last[n]=t;s.log.append((t,n,pitch))
    def play_order(s,i,p):
        if s.has('order_'+i):s.play('order_'+i,p)
WORLD=None
def game(races=('human','abyssal')):
    global WORLD
    WORLD=WORLD or gdc.World('/home/claude/rts/');M=WORLD.script('main');L.TREE.timers=[]
    WORLD.S['terrain'].vinit=[];WORLD.S['terrain'].cls._init=lambda s:None;g=M();g.terrain=Terrain()
    for q in('_update_fog','_run_ai','announce','_play_ready','_check_victory','_end_game'):setattr(g,q,lambda *a:None)
    g.sfx=Snd();g.bloom_layer=L.Node();g.building_layer=g.unit_layer=L.Node();g.overlay=L.Node();g.camera=L.Node();g.camera.zoom=V(1.5,1.5);g.camera.get_screen_center_position=lambda:V(1600,1600)
    n=(int(g.MAP_SIZE.x/32)+4)**2;g._fog_visible=L.A([1]*n);g._fog_seen=L.A([1]*n);g._vision=L.A([L.A([1]*n),L.A([1]*n)]);g._fog_index=lambda p:0
    for i in range(2):
        p=M.Player();p.id=i;p.name='P%d'%i;p.color=M.PLAYER_COLORS[i];p.race=races[i];p.start_cell=L.V2i(1,1);g.players.append(p)
    return g
CX,CY=1600,1600
def put(g,pid,typ,x,y,look=(1,0)):
    u=g.spawn_unit(g.players[pid],typ,V(CX+x,CY+y));u._facing=V(*look).normalized();u._cooldown=0.0;return u
_bg={}
def film(name,g,T,z=4.4,cam=(0,-6),at=(),label=None,stills=(),out=None,bars=False):
    """at: [(time, function)] to do on the way. Returns sounds."""
    import pv
    cv=gdview.Canvas(W_,H_);L.Node.cv=cv
    if z not in _bg:_bg[z]=(pv.render(1100,1100,z,W_,H_)[...,::-1]*255).astype(np.uint8)
    p=subprocess.Popen(['ffmpeg','-y','-loglevel','error','-f','rawvideo','-pix_fmt','bgr24','-s',f'{W_}x{H_}','-r',str(FPS),'-i','-','-c:v','libx264','-crf','17','-pix_fmt','yuv420p',out or f'{H}/{name}.mp4'],stdin=subprocess.PIPE) if out!=False else None
    at=sorted(at,key=lambda q:q[0]);L.CLOCK[0]=t0=getattr(film,'clock',100.0);dt=1/FPS;err={}
    def guard(f,*a):
        try:f(*a)
        except Exception as e:
            tb=[q for q in traceback.extract_tb(e.__traceback__) if '.gd:' in q.filename];k=(tb[-1].filename+' < '+tb[max(-3,-len(tb))].filename if tb else '')+f' {type(e).__name__}: {e}';err[k]=err.get(k,0)+1
    N=int(T*FPS)
    for f in range(N):
        t=f*dt
        while at and at[0][0]<=t:guard(at.pop(0)[1])
        L.CLOCK[0]+=dt;guard(g._physics_process,dt)
        for u in list(g.units)+list(g.buildings):
            if not getattr(u,'_freed',0) and not u.dead:guard(u._physics_process,dt)
        L.TREE.step(dt)
        im=_bg[z].copy();cv.begin(im,(CX+cam[0],CY+cam[1]),z);guard(g._draw_bloom)
        for u in sorted([q for q in list(g.units)+list(g.buildings) if not getattr(q,'_freed',0) and not q.dead],key=lambda q:(q.z_index,q.position.y)):
            if not bars and hasattr(u,'max_hp'):h=u.hp;m=u.max_hp;u.max_hp=min(m,h);guard(u._draw);u.max_hp=m
            else:guard(u._draw)
        guard(g._draw_overlay)
        sk=float(getattr(g,'_shake',0) or 0)
        if sk>0.01:
            r=np.random.RandomState(f);dx,dy=(r.rand(2)*2-1)*sk*sk*8.0*z;im=cv2.warpAffine(im,np.float32([[1,0,dx],[0,1,dy]]),(W_,H_),borderMode=cv2.BORDER_REPLICATE);g._shake=max(sk-dt*2.2,0)
        if label:label(im,t)
        k=min(f,N-f,8)/8
        if k<1:im=(im*k).astype(np.uint8)
        if p:p.stdin.write(im.tobytes())
        if f in stills:cv2.imwrite(f'{H}/{name}_{list(stills).index(f)}.png',im)
    if p:p.stdin.close();p.wait()
    film.clock=L.CLOCK[0]
    for k,v in err.items():print('ERR',name,v,k)
    if cv.bad:print('DRAW',name,cv.bad)
    if getattr(g.sfx,'miss',0):print('no sound file:',g.sfx.miss)
    return [(a-t0,b,c) for a,b,c in g.sfx.log if a>=t0]
def wavf(p):
    w=wave.open(p);x=np.frombuffer(w.readframes(w.getnframes()),'<i2').astype(float)/32768;x=x.reshape(-1,w.getnchannels()).mean(1);r=w.getframerate();return np.interp(np.arange(0,len(x)-1,r/SR),np.arange(len(x)),x) if r!=SR else x
def mix(log,T):
    b=np.zeros(int(T*SR));k={}
    for t,n,pt in log:
        fs=sorted(glob.glob(f'/home/claude/rts/assets/sfx/{n}_[0-9].wav'));i=k.get(n,0);k[n]=i+1;x=wavf(fs[i%len(fs)]);x=np.interp(np.arange(0,len(x)-1,pt),np.arange(len(x)),x);j=int(t*SR);x=x[:max(len(b)-j,0)]
        db=DB.get(n,DB.get(n.split('_')[0],-12));b[j:j+len(x)]+=x*10**(db/20)
    return b
def join(files,auds,out):
    a=np.tanh(np.concatenate(auds));w=wave.open(H+'/j.wav','wb');w.setnchannels(1);w.setsampwidth(2);w.setframerate(SR);w.writeframes((a*32767).astype('<i2').tobytes());w.close();open(H+'/j.txt','w').write(''.join(f"file '{f}'\n" for f in files));subprocess.run(['ffmpeg','-y','-loglevel','error','-f','concat','-safe','0','-i',H+'/j.txt','-i',H+'/j.wav','-c:v','copy','-c:a','aac','-b:a','160k','-movflags','+faststart',out],check=True)
