from units import *
import sys
def engine():
    g=game(('abyssal','human'));g.extra=[]
    F=[dummy(g,120,-6),dummy(g,140,-30),dummy(g,98,24)];u=put(g,0,'engine',-150,14);u.min_range=0.;ar=u.attack_range;u.attack_range=250.
    T=12.3
    return film('eng',g,T,z=3.7,at=[(.1,lambda:(g.sfx.play_order('engine',V(CX,CY)),u.command_move(V(CX-84,CY+14)))),(2.2,lambda:u.set_rooted(True)),(2.25,lambda:u.command_attack(F[0])),(8.7,lambda:(u.command_stop(),u.set_rooted(False))),(10.1,lambda:u.command_move(V(CX-20,CY+40)))],stills=[int(q*30) for q in [1.2,2.35,2.6,2.8,3.0,3.3,3.6,3.9,4.3,5.0,7.0,9.0,9.4,9.8,11.2]],cam=(14,-8),label=lambda im,t:text(im,'Infernal Engine',34,24)),T
def tree():
    g=game(('faedrel','human'));g.extra=[]
    F=[dummy(g,40,-24),dummy(g,46,2)];u=put(g,0,'treant',-60,-20);f2=dummy(g,2,62);u2=put(g,0,'treant',2,8)
    T=7.4;return film('tree',g,T,z=4.2,at=[(.1,lambda:(g.sfx.play_order('treant',V(CX,CY)),u.command_attack(F[0]))),(.6,lambda:u2.command_attack(f2))],stills=[int(q*30) for q in np.arange(1.3,4.3,.15)],cam=(0,0),label=lambda im,t:text(im,'Treefolk',34,24)),T
def golem():
    g=game(('human','abyssal'));g.extra=[]
    F=[dummy(g,120,-34),dummy(g,150,-28)];u=put(g,0,'golem',-100,-34);u.attack_range=230.;f2=dummy(g,62,58);u2=put(g,0,'golem',-52,-4);u2.attack_range=230.
    T=9.4;return film('gol',g,T,z=4.0,at=[(.1,lambda:(g.sfx.play_order('golem',V(CX,CY)),u.command_attack(F[0]))),(1.2,lambda:u2.command_attack(f2))],stills=[int(q*30) for q in np.arange(1.2,6.,.24)],cam=(14,-8),label=lambda im,t:text(im,'Runestone Golem',34,24)),T
A={'eng':engine,'tree':tree,'gol':golem}
if __name__=='__main__':
    w=sys.argv[1:] or list(A);r={n:A[n]() for n in w}
    for n,(l,T) in r.items():print(n,[(round(t,2),b) for t,b,_ in l][:22])
    join([f'{H}/{n}.mp4' for n in r],[mix(l,T) for l,T in r.values()],'/home/claude/work/'+('three.mp4' if len(r)>1 else w[0]+'_t.mp4'))
