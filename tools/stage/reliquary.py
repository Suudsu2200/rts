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
    g=G();p=put(g,0,'seraphim',-130,-10);p.command_attack_move(V(CX+90,CY));F=foes(g,(('gnawer',10,0),('gnawer',40,-24),('gnawer',46,20),('souldrinker',90,0),('gnawer',96,-30),('gnawer',104,28),('hellpriest',140,0),('gnawer',84,46)));T=9.5
    l=film('r2',g,T,z=3.6,at=[(.2,lambda:g.sfx.play_order('seraphim',V(CX,CY))),(4.6,lambda:p.command_cast(V(CX+60,CY+2)))],stills=[int(q*30) for q in(.5,1.,1.15,1.25,1.4,2.4,4.9,5.2,5.38,5.45,5.6,6.2,6.6,7.0,8.4)],cam=(-6,-14),label=lab(lambda t:'The Seraphim' if t<4.6 else 'Descend'))
    print('kills',p.kills,'hp',p.hp,'flying',p.flying);return l,T
def end():
    g=G();p=put(g,0,'seraphim',-40,0,(1,.4));q=put(g,0,'swordsman',30,14);r=put(g,0,'cleric',62,14);T=5.
    l=film('r3',g,T,z=4.6,at=[(1.,lambda:p.take_damage(9999,1))],stills=[int(q*30) for q in(.5,1.2,1.5,1.8,2.1,2.6,3.6,4.4)],cam=(0,-6),label=lab('The Seraphim falls'))
    return l,T
if __name__=='__main__':
    J={'1':rel,'2':fight,'3':end}
    for n in sys.argv[1]:
        r=J[n]();print(n,[(round(t,2),q) for t,q,_ in r[0]][:40])
