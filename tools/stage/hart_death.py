from hart1 import *
g=base();F=[dummy(g,x,y) for x,y in((-20,-52),(20,60),(-150,40))];u=put(g,0,'hart',-150,-14)
r=put(g,1,'swordsman',190,30);w=[put(g,0,'wolf',170+16*k,-60) for k in range(2)]
for q in[r]+w:q.damage=0.;q.max_hp=q.hp=4000.
T=11.5
l=film('h5',g,T,z=3.3,at=[(.1,lambda:u.command_move(V(CX+10,CY-6))),(1.9,lambda:u.take_damage(99999,1)),(7.,lambda:(r.command_move(V(CX-120,CY+14)),[q.command_move(V(CX-100,CY-20)) for q in w]))],stills=[int(q*30) for q in(1.8,2.2,2.6,2.9,3.2,3.5,3.8,4.2,4.8,5.6,8.4,10.8)],cam=(8,-10),label=lambda im,t:text(im,'White Hart',34,24))
print([(round(t,2),q) for t,q,_ in l if t>1.8][:4]);join([f'{H}/h5.mp4'],[mix(l,T)],'/home/claude/work/white-hart-death.mp4')
