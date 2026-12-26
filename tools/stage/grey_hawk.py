from paragons import *
def hawk():
    g=G();H=[put(g,0,'grey_hawk',-230-14*(k%2),-50+34*k) for k in range(4)];F=foes(g,(('gnawer',60,-24),('hellpriest',96,-30),('gnawer',84,14),('hellpriest',120,30),('gnawer',70,44)));T=9.
    im=put(g,1,'imp',150,-60);im.command_stop()
    def go():
        g.sfx.play_order('grey_hawk',V(CX,CY))
        for h in H:h.command_attack_move(V(CX+110,CY))
    l=film('h1x',g,T,z=3.2,at=[(.6,go)],stills=[int(q*30) for q in(.4,1.2,1.8,2.0,2.15,2.3,2.5,3.,3.6,4.6,6,8)],cam=(-24,0),label=lab('The Grey Hawk'))
    print('left',len([h for h in H if not h.dead]),'foes',len([f for f in F if not f.dead]));return l,T
def size():
    g=G();P=[put(g,0,'archer',-150,0),put(g,0,'grey_hawk',-90,0),put(g,0,'gryphon',0,0),put(g,0,'seraphim',110,0)]
    for q in P:q.scout=True;q._facing=V(.6,1).normalized()
    film('h0',g,.5,z=3.4,stills=[8],cam=(-10,-10),out=False)
def drop():
    g=G();P=[put(g,0,'grey_hawk',-50+90*k,0,(1,.3)) for k in(0,1)];T=3.6
    l=film('h2',g,T,z=5.,at=[(.5,lambda:P[0].take_damage(999,1)),(.9,lambda:P[1].take_damage(999,1))],stills=[int(q*30) for q in(.4,.7,.9,1.1,1.3,1.6,2.2,3.)],cam=(0,-6),label=lab('and when one is brought down'))
    return l,T
def mews():
    g=G();g.players[0].minerals=9999;b=g.place_building(g.players[0],'bestiary',L.V2i(48,47),True);g.players[0].supply_cap=200;print(g.queue_unit(b,'grey_hawk'),g.queue_unit(b,'grey_hawk'));T=6.
    def hurry():
        if not b.queue.is_empty():b.train_progress+=.25
    l=film('h3',g,T,z=3.6,at=[(.2+k/30.,hurry) for k in range(170)],stills=[int(q*30) for q in(1.5,2.6,3.6,5.5)],cam=(0,-10),label=lab('The Bestiary keeps hawks now'))
    return l,T
if __name__=='__main__':
    size();r=[]
    for n,f in(('h3',mews),('h1x',hawk),('h2',drop)):
        l,T=f();r.append((f'{H}/{n}.mp4',l,T))
    join([a for a,_,_ in r],[mix(l,T) for _,l,T in r],'/home/claude/work/grey-hawk.mp4')
