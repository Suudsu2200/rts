from paragon_cases import *
print('-----')
g=G();s=put(g,0,'seraphim',0,0);s.kills=3;k=put(g,1,'swordsman',330,0);k.command_stop();g.players[0].supply_used=4
s.command_cast(V(1930,1600));print('down',run(g,3,lambda:s._seraph.landed()),'at',s.position.x-1600,'sword hp',k.hp,'stunned',k._stunned>0,'flying',s.flying)
s.command_move(V(1600,1700));print('up',run(g,5,lambda:s.type_id=='descended'),s.hp,'kills',s.kills,'supply',g.players[0].supply_used,s.supply,'z',s.z_index);run(g,6);print('went where it was told',round(s.position.distance_to(V(1600,1700))))
g=G();s=put(g,0,'seraphim',0,0);s.command_cast(V(1900,1600));run(g,3,lambda:s._seraph.landed());s.take_damage(9999,1);run(g,.5);print('killed kneeling',s.dead)
g=G();s=put(g,0,'descended',0,0);p=put(g,0,'paragon_mage',0,60);b=g.place_building(g.players[1],'warren',L.V2i(54,49),True);h=b.hp;s.command_attack(b);p.command_attack(b);run(g,8);print('at a building',h,round(b.hp),'range',s.gap_to(b))
g=G();s=put(g,0,'descended',0,0);i=put(g,1,'imp',90,0);run(g,8);print('at a flyer, dead',i.dead)
for n in(3,4):
    g=G();p=put(g,1,'seraphim',0,0);F=[put(g,0,'gnawer',200+8*q,10*q) for q in range(n)];[f.command_stop() for f in F];run(g,.07);g._ai_cast(L.A([p]));print('ai',n,p.order)
g=G();b=g.place_building(g.players[0],'barracks',L.V2i(20,20),True);r=g.place_building(g.players[0],'reliquary',L.V2i(48,47),True);g.players[0].supply_cap=99;g.players[0].minerals=999;print('barracks',b.info().trains,'seraph without armory',g.queue_unit(r,'seraphim'),'cleric',g.queue_unit(r,'cleric'))
g=G();s=put(g,0,'seraphim',0,0);g.selection=L.A([s]);x=g.card_buttons();print(x[6].name);g.run_card_command('descend');print(g.target_mode)
for a in('seraphim','descended','gryphon'):print(a,[(n,duel(a,n,c,130)) for n,c in(('archer',4),('swordsman',3),('gryphon',1),('gnawer',6),('mage',2))])
