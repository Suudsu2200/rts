from paragon_cases import *
print('-----')
g=G();s=put(g,0,'seraphim',0,0);a=put(g,1,'archer',150,0);k=put(g,1,'swordsman',60,0);k.command_stop()
s.command_cast(V(1660,1600));print(run(g,3,lambda:s._seraph.busy() and not s.flying),'down at',s.position.x-1600,'sword hp',k.hp,'stunned',k._stunned>0)
h=s.hp;k._stunned=0.;k.command_attack(s);print('up again',run(g,3,lambda:not s._seraph.busy()),'flying',s.flying,'hurt on the ground',h-s.hp,'cd',round(s.ability_cd,1))
s.command_cast(V(1700,1600));s.ability_cd=0.;s.command_cast(V(1700,1600));run(g,3,lambda:s._seraph.busy() and not s.flying);s.take_damage(9999,1);run(g,.3);print('killed on the ground',s.dead)
g=G();p=put(g,1,'seraphim',0,0);F=[put(g,0,'gnawer',120+8*q,10*q) for q in range(4)];[f.command_stop() for f in F];run(g,.07);g._ai_cast(L.A([p]));print('ai',p.order,p.goal.x-1600)
g=G();b=g.place_building(g.players[0],'barracks',L.V2i(20,20),True);r=g.place_building(g.players[0],'reliquary',L.V2i(48,47),True);g.players[0].supply_cap=99;print('barracks cleric' ,b.info().trains,'seraph without armory',g.queue_unit(r,'seraphim'),'cleric',g.queue_unit(r,'cleric'))
g.selection=L.A([r]) if 0 else g.selection
for a in('seraphim','gryphon'):print(a,[(n,duel(a,n,c)) for n,c in(('archer',4),('swordsman',2),('gryphon',1),('imp',2))])
