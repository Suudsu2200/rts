from paragons import *
def rel():
    g=G();g.players[0].minerals=9999;b=g.place_building(g.players[0],'reliquary',L.V2i(48,47),False)
    g.place_building(g.players[0],'armory',L.V2i(20,20),True);g.place_building(g.players[0],'barracks',L.V2i(16,20),True)
    w=put(g,0,'worker',-60,120);w.command_build(b);T=17.
    def fast():
        if b.constructing:b.build_progress=min(b.build_progress+.0055,.9999)
    def train():g.players[0].supply_cap=200;print('built',not b.constructing,'cleric',g.queue_unit(b,'cleric'),'seraphim',g.queue_unit(b,'seraphim'))
    def hurry():
        if not b.queue.is_empty():b.train_progress+=.17 if b.queue[0]=='cleric' else .32
    l=film('r1',g,T,z=3.1,at=[(1.0+k/30.,fast) for k in range(165)]+[(7.2,train)]+[(7.3+k/30.,hurry) for k in range(300)],stills=[int(q*30) for q in(1.4,3,5,6.6,8.6,9.8,11.,12.,13.2,14.,14.6,16.2)],cam=(0,-26),label=lab(lambda t:'The Reliquary' if t<7.2 else 'It trains Clerics, and Seraphim'))
    print([u.type_id for u in g.units],b.constructing);return l,T
def fight():
    g=G();p=put(g,0,'seraphim',-210,-30);F=foes(g,(('gnawer',70,-8),('gnawer',96,-30),('gnawer',90,22),('souldrinker',116,-4),('gnawer',128,30),('hellpriest',230,-30),('gnawer',210,24),('gnawer',226,4)));T=13.5
    for f in F:f.command_stop()
    l=film('r2',g,T,z=2.75,at=[(.2,lambda:g.sfx.play_order('seraphim',V(CX,CY))),(1.2,lambda:p.command_cast(V(CX+104,CY)))],stills=[int(q*30) for q in(.8,1.6,1.85,1.95,2.05,2.15,2.25,2.4,2.8,3.2,3.6,3.9,4.4,5.0,5.2,5.35,6.8,8.0,9.5,12)],cam=(4,-8),label=lab(lambda t:'The Seraphim' if t<1.2 else 'Descend' if t<4.3 else 'and it fights on, without its wings'))
    print(p.type_id,'kills',p.kills,'hp',p.hp,p.max_hp,'flying',p.flying,p.supply);return l,T
def end():
    g=G();p=put(g,0,'seraphim',-52,0,(1,.4));q=put(g,0,'descended',40,8,(1,.5));T=5.6
    l=film('r3',g,T,z=4.6,at=[(.6,lambda:p.take_damage(9999,1)),(1.5,lambda:q.take_damage(9999,1))],stills=[int(q*30) for q in(.5,1.2,1.9,2.3,2.7,3.1,3.6,4.4)],cam=(0,-10),label=lab('How it goes: from the air, and on the ground'))
    return l,T
if __name__=='__main__':
    J={'1':rel,'2':fight,'3':end}
    for n in sys.argv[1]:
        r=J[n]();print(n,[(round(t,2),q) for t,q,_ in r[0]][:40])
