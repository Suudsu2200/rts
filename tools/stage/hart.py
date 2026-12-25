from units import *
import sys
def base(races=('faedrel','human')):
    g=game(races);g.extra=[];g.players[0].minerals=9999;g.players[0].supply_cap=200;return g
def entrance():
    g=base();b=g.place_building(g.players[0],'ancient',L.V2i(48,47),True);print('ancient at',b.position.x-1600,b.position.y-1600)
    print('queued',g.queue_unit(b,'hart'),'again',g.queue_unit(b,'hart'))
    b.train_progress=0.;T=15.5;st={}
    def fast():
        # the 110 s of growing, in seven
        b.train_progress+=110/7.*(1/30.)
    ats=[(k/30.+.3,fast) for k in range(int(6.75*30))]
    l=film('h1',g,T,z=2.9,at=ats,stills=[int(q*30) for q in(1.2,3.2,5.2,7.2,8.2,8.9,9.5,10.1,10.7,11.2,11.7,13.)],cam=(-16,-22),label=lambda im,t:text(im,'White Hart',34,24))
    print('called',b.hart_called,'blossom',b.blossom,'units',[u.type_id for u in g.units],'again',g.queue_unit(b,'hart'))
    return l,T
def fight():
    g=base();F=[dummy(g,x,y) for x,y in((52,-26),(74,-8),(56,14),(92,14),(88,-34))]
    u=put(g,0,'hart',-170,4);C=[dummy(g,x,y) for x,y in((210,-20),(232,4),(206,26),(238,-34),(250,26))]
    T=13.0
    l=film('h2',g,T,z=2.55,at=[(.1,lambda:(g.sfx.play_order('hart',V(CX,CY)),u.command_move(V(CX-20,CY)))),(1.5,lambda:u.command_attack(F[1])),(5.3,lambda:u.command_cast(V(CX+226,CY+2))),(7.4,lambda:u.command_attack(C[1])),(8.6,lambda:u.take_damage(99999,1))],
       stills=[int(q*30) for q in(1.0,2.0,2.2,3.7,5.6,5.8,6.1,6.4,7.8,8.9,10.0,11.3)],cam=(60,-10),label=lambda im,t:text(im,'White Hart',34,24))
    return l,T
def run():
    g=base();u=put(g,0,'hart',-210,-20);[put(g,0,'wolf',-60+30*k,64+8*(k%2)) for k in range(3)]
    T=10.
    return film('h4',g,T,z=2.9,at=[(.1,lambda:(g.sfx.play_order('hart',V(CX,CY)),u.command_move(V(CX+150,CY-34)))),(4.0,lambda:u.command_move(V(CX+40,CY+50))),(5.8,lambda:u.command_move(V(CX-140,CY-10))),(8.3,lambda:u.command_move(V(CX-60,CY-60)))],stills=[int(q*30) for q in(.8,1.2,1.6,2.0,2.4,2.8,3.4,4.9,5.4,6.6,7.4,9.6)],cam=(0,-6),label=lambda im,t:text(im,'White Hart',34,24)),T
def wild():
    g=base();u=put(g,0,'hart',-150,20);R=[put(g,1,'swordsman',150+20*(k%3),-34+26*(k//3)) for k in range(9)];A=[put(g,0,'wolf',-175-14*k,-30+26*k) for k in range(4)]
    for r in R:r.max_hp=r.hp=4000.;r.damage=0.
    for a in A:a.max_hp=a.hp=4000.
    def hold():
        for r in R:
            if r.order!=g.Unit.Order.MOVE if hasattr(g,'Unit') else False:pass
    T=10.5
    l=film('h3',g,T,z=2.9,at=[(.0,lambda:[r.command_move(V(CX-300,CY+r.position.y-1600)) for r in R]),(.1,lambda:(g.sfx.play_order('hart',V(CX,CY)),u.command_wildwood(V(CX+60,CY+10)))),(4.2,lambda:[a.command_attack_move(V(CX+110,CY)) for a in A])],
       stills=[int(q*30) for q in(.6,.9,1.1,1.6,2.4,3.4,4.6,5.2,6.0,7.6,8.4,9.6)],cam=(0,4),label=lambda im,t:text(im,'Wildwood',34,24))
    return l,T
if __name__=='__main__':
    r=[]
    for n,f in(('1',entrance),('4',run),('2',fight),('3',wild)):
        if len(sys.argv)>1 and n not in sys.argv[1]:continue
        l,T=f();r.append((f'{H}/h{n}.mp4',l,T));print([(round(t,2),q) for t,q,_ in l][:40])
    join([a for a,_,_ in r],[mix(l,T) for _,l,T in r],'/home/claude/work/white-hart.mp4')
