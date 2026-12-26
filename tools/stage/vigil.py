from hart1 import *
from stage import *
import sys
def court(x=0,y=-30,pid=0):
    g=game(('human','abyssal'));g.extra=[];g.players[0].minerals=9999;g.players[0].supply_cap=200;g.players[1].supply_cap=200
    b=g.place_building(g.players[pid],'vigil',L.V2i(48,47),True);return g,b
lab=lambda s:(lambda im,t:text(im,s if isinstance(s,str) else s(t),34,24))
def lights():
    g,b=court();T=10.5
    def fast():b._vigil.tick(b,.4)
    s=put(g,0,'swordsman',-95,60);a=put(g,0,'archer',-120,80);
    l=film('p1',g,T,z=5.0,at=[(k/30.+.2,fast) for k in range(int(9.2*30))]+[(9.2,lambda:None)],stills=[int(q*30) for q in(.8,3,5.5,8,9.6,10.2)],cam=(-16,-54),label=lab('The Argent Vigil  (2 minutes, sped up)'))
    print('lit',b._vigil.lit,b._vigil.charged());return l,T
def crowning():
    g,b=court();b._vigil.lit=6.;b._vigil._burn=L.A([1.]*6);b._vigil._risen=1.;s=put(g,0,'swordsman',-105,66);o=put(g,0,'swordsman',-140,84);M=g.__class__
    def go():print('send',g.Paragon.send(g,L.A([o,s]),b),s.order,o.order)
    T=15.
    l=film('p2',g,T,z=5.0,at=[(.4,go),(13.6,lambda:s.command_move(V(CX+70,CY+80)))],stills=[int(q*30) for q in(1.5,2.8,3.6,4.6,5.4,6.2,7.0,7.8,8.6,9.4,10.0,10.6,11.4,12.6,14.6)],cam=(-16,-40),label=lab(lambda t:'A Swordsman takes the crown'))
    print(s.type_id,s.hp,s.max_hp,'lit',b._vigil.lit,'bearer',b._vigil.bearer is s,'supply',g.players[0].supply_used,'again',g.Paragon.refusal(g,o,b));return l,T
def charge():
    g=game(('human','abyssal'));g.extra=[];g.players[0].supply_cap=200;p=put(g,0,'paragon_swordsman',-150,0)
    S=[put(g,0,n,x,y) for n,x,y in(('swordsman',-168,-34),('swordsman',-176,34),('swordsman',-200,0),('archer',-214,-30),('archer',-216,30),('cleric',-232,0))]
    F=[put(g,1,n,x,y,(-1,0)) for n,x,y in(('gnawer',120,-24),('gnawer',126,4),('gnawer',118,30),('souldrinker',146,-34),('souldrinker',150,14),('gnawer',160,40),('gnawer',168,-10),('hellpriest',196,4))]
    T=10.5
    l=film('p3',g,T,z=3.0,at=[(.3,lambda:(g.sfx.play_order('paragon_swordsman',V(CX,CY)),p.command_cast(V(CX+130,CY))))],stills=[int(q*30) for q in(.5,1.0,1.35,1.7,2.2,2.8,3.4,3.8,4.6,5.6,7,9)],cam=(-10,0),label=lab('Lead the Charge'))
    print('kills',p.kills,'hp',p.hp,'foes left',len([f for f in F if not f.dead]));return l,T
def dies():
    g,b=court();b._vigil._look=0.;p=put(g,0,'paragon_swordsman',-120,64,(1,.2));T=15.5
    F=[dummy(g,34,60,1,'souldrinker')]
    def fast():b._vigil.tick(b,.55)
    l=film('p4',g,T,z=4.2,at=[(.3,lambda:p.command_attack(F[0])),(4.4,lambda:p.take_damage(99999,1))]+[(8.+k/30.,fast) for k in range(205)],stills=[int(q*30) for q in(.8,1.3,2.2,4.3,4.8,5.4,6.0,6.6,7.4,10,13,15.2)],cam=(-12,6),label=lab(lambda t:'The Paragon falls' if t<8 else 'and the fires start again  (sped up)'))
    print('lit',b._vigil.lit,'charged',b._vigil.charged());return l,T
if __name__=='__main__':
    r=[]
    for n,f in(('1',lights),('2',crowning),('3',charge),('4',dies)):
        if len(sys.argv)>1 and n not in sys.argv[1]:continue
        l,T=f();r.append((f'{H}/p{n}.mp4',l,T));print(n,[(round(t,2),q) for t,q,_ in l][:26])
    join([a for a,_,_ in r],[mix(l,T) for _,l,T in r],'/home/claude/work/argent-vigil.mp4')
