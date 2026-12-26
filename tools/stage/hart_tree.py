from hart1 import *
def go(name,start,run,T,z,cam,stills,lab):
    g=base();b=g.place_building(g.players[0],'ancient',L.V2i(48,47),True);g.queue_unit(b,'hart');b.train_progress=110.*start;b.blossom=b.stirring=start
    def fast():b.train_progress+=110*(1-start)/run*(1/30.)
    return film(name,g,T,z=z,at=[(k/30.+.3,fast) for k in range(int((run-.4)*30))],stills=[int(q*30) for q in stills],cam=cam,label=lambda im,t:text(im,lab(t),34,24)),T
a=go('h6',0,12.,12.6,3.3,(-16,-18),(1.5,4,6,8,10,11.7),lambda t:'Elder Ancient, calling the White Hart  (110 s, sped up)')
o=1.7
c=go('h8',.985,1.5,11.,4.6,(-16,6),[o+q for q in(.5,1.0,1.6,2.0,2.4,2.8,3.2,3.6,4.1,4.6,5.1,5.6,6.2,6.8,8.2)],lambda t:'White Hart')
join([f'{H}/h6.mp4',f'{H}/h8.mp4'],[mix(a[0],a[1]),mix(c[0],c[1])],'/home/claude/work/white-hart-tree.mp4');print([(round(t,2),q) for t,q,_ in c[0]][:12])
