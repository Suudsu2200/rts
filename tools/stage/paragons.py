from vigil import *
import sys
def ready(b):b._vigil.lit=6.;b._vigil._burn=L.A([1.]*6);b._vigil._risen=1.
def crown(kind,n,T=13.6,z=5.0):
    g,b=court();ready(b);s=put(g,0,kind,-70,62);g.Paragon
    l=film(n,g,T,z=z,at=[(.2,lambda:g.Paragon.send(g,L.A([s]),b))],stills=[int(q*30) for q in(3.4,4.4,5.4,7.2,8.2,9.,9.8,10.6,11.4,12.8)],cam=(-6,-30),label=lab(f'A {kind.capitalize()} takes the crown' if kind[0]!='a' else 'An Archer takes the crown'))
    print(s.type_id,s.hp);return l,T
def foes(g,L_,x=1):return [put(g,1,n,a,b,(-1,0)) for n,a,b in L_]
def G():
    g=game(('human','abyssal'));g.extra=[];g.players[0].supply_cap=200;return g
def sword():
    g=G();p=put(g,0,'paragon_swordsman',-120,0);F=foes(g,(('gnawer',30,-22),('gnawer',34,2),('gnawer',28,26),('souldrinker',54,-12),('souldrinker',56,18),('gnawer',74,-30),('gnawer',78,6),('gnawer',72,34)));T=8.
    l=film('q1',g,T,z=4.4,at=[(.2,lambda:(g.sfx.play_order('paragon_swordsman',V(CX,CY)),p.command_attack_move(V(CX+60,CY))))],stills=[int(q*30) for q in(2.2,2.34,2.4,2.44,2.5,2.57,2.7,2.9)],cam=(-4,0),label=lab('Paragon Swordsman'))
    print('kills',p.kills,'hp',p.hp);return l,T
def archer():
    g=G();p=put(g,0,'paragon_archer',-190,0);F=foes(g,(('gnawer',36,0),('gnawer',66,3),('gnawer',92,-3),('souldrinker',118,2),('gnawer',126,-34),('gnawer',146,4),('gnawer',152,28),('hellpriest',176,-2),('souldrinker',196,-6)));T=10.5
    def shot():
        near=min([f for f in F if not f.dead] or [None],key=lambda f:0 if f is None else f.position.x);p.command_cast(V(CX+186,CY)) if near else None
    l=film('q2',g,T,z=3.0,at=[(.2,lambda:g.sfx.play_order('paragon_archer',V(CX,CY))),(5.2,shot)],stills=[int(q*30) for q in(.75,.85,.9,1.0,2.27,3.7,6.6,6.85,6.95,7.05,7.2,7.6)],cam=(0,0),label=lab(lambda t:'Paragon Archer' if t<5.2 else 'Dawnshot'))
    print('kills',p.kills,'hp',p.hp);return l,T
def mage():
    g=G();p=put(g,0,'paragon_mage',-150,10);F=foes(g,(('souldrinker',40,-20),('gnawer',52,10),('gnawer',60,-34),('gnawer',74,-6),('souldrinker',90,24),('hellpriest',110,-14),('gnawer',86,-34),('gnawer',104,40),('souldrinker',120,10)));T=11.
    l=film('q3',g,T,z=3.2,at=[(.2,lambda:g.sfx.play_order('paragon_mage',V(CX,CY))),(4.2,lambda:p.command_cast(V(CX+84,CY+2)))],stills=[int(q*30) for q in(.4,.6,1.8,2.3,2.5,2.7,6.95,7.2,7.32,7.4,7.5,7.6)],cam=(-14,-10),label=lab(lambda t:'Paragon Mage' if t<4.2 else 'Fallen Star'))
    print('kills',p.kills,'hp',p.hp);return l,T
def cleric():
    g=G();p=put(g,0,'paragon_cleric',-46,0);S=[put(g,0,'swordsman',x,y) for x,y in((0,-30),(8,0),(0,32),(-20,-56))]+[put(g,0,'archer',-70,-34),put(g,0,'archer',-74,34)]
    for s,h in zip(S,(60,50,70,55,30,28)):s.hp=float(h)
    F=foes(g,[('gnawer',90+13*(k//5),-52+26*(k%5)) for k in range(15)]+[('souldrinker',150,-30),('souldrinker',150,0),('souldrinker',150,30)]);T=11.
    l=film('q4',g,T,z=3.4,at=[(.2,lambda:g.sfx.play_order('paragon_cleric',V(CX,CY))),(4.4,lambda:p.command_cast(p.position))],stills=[int(q*30) for q in(.6,1.2,1.35,1.5,2.4,3.4,4.8,5.1,5.4,6.2,7.4,8.6,10)],cam=(4,-6),label=lab(lambda t:'Paragon Cleric' if t<4.4 else 'Hold the Vigil'),bars=True)
    print('kills',p.kills,'hp',p.hp,'ours left',[round(s.hp) for s in S if not s.dead]);return l,T
def ends():
    g=G();P=[put(g,0,'paragon_'+n,x,0) for n,x in(('swordsman',-105),('archer',-35),('mage',35),('cleric',105))];T=7.8
    for q in P:q._facing=V(.3,1).normalized()
    l=film('q5',g,T,z=4.2,at=[(.6+1.1*k,lambda q=q:q.take_damage(9999,1)) for k,q in enumerate(P)],stills=[int(q*30) for q in(.3,4.4,4.8,5.2,5.6,5.9,6.3,6.8)],cam=(0,-4),label=lab('How each of them goes'))
    return l,T
def big():
    g=G();P=[put(g,0 if n!='baloth' else 1,n,x,0,(0.3,1)) for n,x in(('swordsman',-190),('paragon_swordsman',-140),('paragon_archer',-85),('paragon_mage',-25),('paragon_cleric',38),('baloth',105),('hart',180))]
    for q in P:q.target=None;q.scout=True;q._facing=V(.25,1).normalized()
    if P[-1]._hart:P[-1]._hart.coming=0.
    film('q0',g,.5,z=3.0,stills=[8],cam=(-4,-4),out=False)
if __name__=='__main__':
    J={'0':big,'1':sword,'2':archer,'3':mage,'4':cleric,'5':ends,'a':lambda:crown('archer','qa'),'m':lambda:crown('mage','qm'),'c':lambda:crown('cleric','qc'),'s':lambda:crown('swordsman','qs')}
    import collections
    for n in sys.argv[1]:
        r=J[n]()
        if r:print(n,[(round(t,2),q) for t,q,_ in r[0] if 'gnaw' not in q and 'claw' not in q][:40])
