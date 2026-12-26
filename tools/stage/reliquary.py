from paragons import *
def rel():
    g=G();g.players[0].minerals=9999;b=g.place_building(g.players[0],'reliquary',L.V2i(48,47),True)
    g.place_building(g.players[0],'armory',L.V2i(20,20),True);g.place_building(g.players[0],'barracks',L.V2i(16,20),True);T=12.5;born=[]
    b.has_rally=True;b.rally_point=V(CX+120,CY+150)
    def train():g.players[0].supply_cap=200;print('cleric',g.queue_unit(b,'cleric'),'seraphim',g.queue_unit(b,'seraphim'))
    def hurry():
        if b.queue.is_empty():return
        left={'cleric':25.,'seraphim':48.}[b.queue[0]]-b.train_progress
        if left>2.:b.train_progress+=.25 if b.queue[0]=='cleric' else .45
    n=[0]
    def watch(im,t):
        text(im,'The Reliquary',34,24)
        if len(g.units)>n[0]:n[0]=len(g.units);born.append(round(t,2))
    l=film('r1',g,T,z=3.1,at=[(.3,train)]+[(.4+k/30.,hurry) for k in range(345)],stills=[int(q*30) for q in(1.5,4.2,4.5,4.8,5.05,5.3,5.7,6.3,9.3,9.8,10.2,10.6)],cam=(0,-6),label=watch)
    print('came out at',born,'doors',[round(t,2) for t,q,_ in l if q=='reliquary_opens']);return l,T
def fight():
    g=G();p=put(g,0,'seraphim',-150,-30);F=foes(g,(('gnawer',70,-8),('gnawer',96,-30),('gnawer',90,22),('souldrinker',116,-4),('gnawer',128,30),('hellpriest',230,-30),('gnawer',210,24),('gnawer',226,4)));T=14.5
    for f in F:f.command_stop()
    l=film('r2',g,T,z=3.0,at=[(.2,lambda:g.sfx.play_order('seraphim',V(CX,CY))),(1.2,lambda:p.command_cast(V(CX+104,CY)))],stills=[int(q*30) for q in(.8,1.6,1.85,1.95,2.05,2.15,2.25,2.35,2.45,2.55,2.65,2.75,2.85,2.95,3.2,3.6,4.4,5.4,8.0,12)],cam=(0,-8),label=lab(lambda t:'The Seraphim' if t<1.2 else 'Descend' if t<2.9 else 'and it fights on, without its wings'))
    print(p.type_id,'kills',p.kills,'hp',p.hp,p.max_hp,'flying',p.flying,p.supply);return l,T
def swings():
    g=G();T=9.;P=[put(g,0,'seraphim',-120,0),put(g,0,'descended',56,0)];D=[]
    for x in(-76,132):
        d=put(g,1,'golem' if 0 else 'swordsman',x,6,(-1,0));d.max_hp=d.hp=9e5;d.damage=0.;d.command_stop();d.entangle(99.);D.append(d)
    P[0].command_attack(D[0]);P[1].command_attack(D[1])
    l=film('r4',g,T,z=4.2,stills=[int(q*30) for q in SW],cam=(0,-8),label=lab('Both hands: across, and back again'))
    return l,T
SW=(.6,.7,.8,.9,1.0,1.2,1.5,1.9,2.0,2.1,2.2,2.3,2.4,2.6,3.0,3.4)
def end():
    g=G();p=put(g,0,'seraphim',-52,0,(1,.4));q=put(g,0,'descended',40,8,(1,.5));T=6.4
    l=film('r3',g,T,z=4.6,at=[(.6,lambda:p.take_damage(9999,1)),(1.5,lambda:q.take_damage(9999,1))],stills=[int(q*30) for q in(.7,.9,1.2,1.4,1.55,1.62,1.7,1.8,2.0,2.4,2.8,2.95,3.05,3.2,3.5,3.9)],cam=(0,-10),label=lab('How it goes: from the air, and on the ground'))
    return l,T
if __name__=='__main__':
    J={'1':rel,'2':fight,'3':end,'4':swings}
    for n in sys.argv[1]:
        r=J[n]();print(n,[(round(t,2),q) for t,q,_ in r[0]][:40])
