from stage import *
exec(re.search(r"HU=\[.*?\nAB=.*?\n",open('/home/claude/work/f_all.py').read(),re.S)[0])
RACE={**{n:'human' for n,_ in HU},**{n:'faedrel' for n,_ in FA_},**{n:'abyssal' for n,_ in AB}}
from PIL import Image,ImageDraw,ImageFont
FN=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',34);_lab={}
def text(im,s,x,y,al=1):
    if s not in _lab:
        w=int(FN.getlength(s))+16;q=Image.new('L',(w,50));ImageDraw.Draw(q).text((8,4),s,font=FN,fill=255);a=np.array(q);_lab[s]=(a,cv2.dilate(a,np.ones((5,5),np.uint8)))
    a,k=_lab[s];h,w=a.shape;v=im[y:y+h,x:x+w];k=k[...,None]/255.*al;a=a[...,None]/255.*al;v[:]=(v*(1-k*.8)*(1-a)+255*a).astype(np.uint8)
def dummy(g,x,y,pid=1,typ='swordsman'):
    f=put(g,pid,typ,x,y,(-1,0));f.hp=f.max_hp=5000.;f.damage=0.;f.speed=0.;f._acquire_target=lambda:None;f._engage=lambda d:None;f.command_stop();return f
FLY=('fae','wisp','imp','gryphon')
def actor(g,n,y,ph):
    """puts unit n on its row, and says when things happen: [(t, f)], when it dies"""
    t=WORLDT()[n];rng=t.range;far=rng>60;ev=[];sp=t.speed
    if n in('worker','mycolid','drudge'):
        M=WORLD_().script('main').Mineral;m=M();m.game=g;m.setup(L.V2i(50,50));m.position=V(CX+34,CY+y);g.minerals.append(m);g.extra.append(m);u=put(g,0,n,-40,y);ev.append((.1+ph,lambda:u.command_gather(m)));return u,ev,3.3+ph
    if n=='cleric':
        f=dummy(g,40,y,0);f.hp=60.;f.max_hp=200.;u=put(g,0,n,-60,y);ev.append((.1+ph,lambda:u.command_move(V(CX-2,CY+y))));return u,ev,3.9+ph
    if n=='wisp':
        u=put(g,0,n,-90,y);ev+=[(.1+ph,lambda:u.command_move(V(CX+80,CY+y-6))),(1.4+ph,lambda:u.command_move(V(CX+10,CY+y+8)))];return u,ev,2.6+ph
    x=(20 if n=='engine' else 82) if far else 34
    if n=='engine':x=110
    f=dummy(g,x,y);X=x-(min(rng,125 if n!='engine' else 150)+t.radius+10)-min(sp*.8,95) if far else x-min(sp*1.1,120)-t.radius-20
    u=put(g,0,n,X,y);u.foe=f
    if far:u.attack_range=min(rng,120.) if n!='engine' else 150.
    if n=='engine':u.min_range=0.
    ev.append((.1+ph,lambda:u.command_attack(f)))
    lead=.8 if far else .95;c=t.cooldown;hits=3 if c<1.2 else 2
    if n=='engine':return u,ev,6.4+ph
    if n=='golem':return u,ev,6.2+ph
    return u,ev,ph+lead+.9+c*(hits-1)+.35+(.5 if n in('baloth','treant','broodmother') else 0)
def WORLD_():import stage;return stage.WORLD
def WORLDT():return WORLD_().script('unit_types').TYPES
def page(nm,us,out=True,stills=()):
    import stage
    if stage.WORLD is None:game()
    g=game((RACE[us[0][0]],'human'));g.extra=[];ev=[];end=0
    ys=[-29,33] if len(us)>1 else [8]
    for i,(n,l) in enumerate(us):
        u,e,die=actor(g,n,ys[i],.3*i);ev+=e
        ev.append((.12+.35*i,lambda n=n:g.sfx.play_order(n,V(CX,CY))))
        def kill(u=u):
            u.take_damage(99999.,1)
        ev.append((die,kill));tail=stage.WORLD.script('falls').TYPES.get(n,L.D(time=1.0)).time+.8
        if n=='wildfire':tail+=2.6
        end=max(end,die+min(tail,2.6))
    db=g._draw_bloom
    def bl():
        db()
        for m in g.extra:m._draw()
    g._draw_bloom=bl
    def lab(im,t):
        for i,(n,l) in enumerate(us):text(im,l,34,([112,388] if len(us)>1 else [250])[i])
        text(im,nm,34,24,min(1,max(0,(2.2-t)/.4)))
    log=film(nm.replace(' ','_'),g,end,label=lab,at=ev,stills=stills,cam=(0,-6),out=None if out else False);return log,end
def pages(nm,Q):return [(f'{nm} {i//2+1}',Q[i:i+2]) for i in range(0,len(Q),2)]
P=pages('Humans',HU)+pages('Faedrel',FA_)+pages('Abyssals',AB)
