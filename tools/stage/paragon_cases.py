from vigil_cases import *
print('---- the new ones')
for k in('archer','mage','cleric'):
    g,b=court();ready=b._vigil;b._vigil.lit=6.;s=put(g,0,k,-60,60);g.msgs=[];g.announce=lambda *a:g.msgs.append(a[0])
    for up in('deadly_shot','blessed_silver','blink'):g.players[0].upgrades[up]=True;s.apply_upgrade(up)
    P(g).send(g,L.A([s]),b);t=run(g,30,lambda:s.type_id!=k and s._crown.phase==0);print(k,t,s.type_id,s.hp,s.supply,'z',s.z_index,'blink',s.blink_ready(),'heals',s.heal_targets,'bonus',s.unarmored_bonus,repr(s.variant))
    g.selection=L.A([s]);x=g.card_buttons();print('  card',x[7].name,'|',x[5].name if x[5] else None)
    g.run_card_command(s.ability);print('  mode',repr(g.target_mode),'order',s.order)
    if g.target_mode:g._apply_target_mode(V(1900,1600))
    run(g,4);print('  cooling',round(s.ability_cd,1),'order',s.order)
from paragons import G,foes
g=G();c=put(g,0,'paragon_cleric',0,0);s=put(g,0,'swordsman',40,0);far=put(g,0,'swordsman',400,0);c.command_cast(c.position);run(g,1.2);s.take_damage(9999,1);far.take_damage(9999,1);print('held:',s.dead,s.hp,'far:',far.dead);s.ignite(50.,3.,1);run(g,2.);print('burning, held',s.dead,round(s.hp,1));run(g,4);print('after',s.dead)
for who,foe in(('archer',[('gnawer',150+22*k,0) for k in range(5)]),('mage',[('gnawer',150+9*k,12*(k%3)) for k in range(6)]),('cleric',[('gnawer',60,20*k) for k in range(2)])):
    g=G();p=put(g,1,'paragon_'+who,0,0,(1,0));F=[put(g,0,*f) for f in foe]
    for f in F:f.command_stop()
    if who=='cleric':
        for q in range(3):put(g,1,'archer',-20,20*q).hp=10.
    run(g,.07);g._ai_cast(L.A([p]));print('ai',who,'order',p.order,p.goal.x-1600,p.goal.y-1600)
def duel(a,b,n=1,d=90):
    g=G();A=put(g,0,a,0,0);B=[put(g,1,b,d+14*(k%4),-24+16*(k//4)*1.0+8*k,(-1,0)) for k in range(n)]
    A.command_attack_move(V(1600+d,1600))
    for q in B:q.command_attack_move(V(1600,1600))
    t=run(g,60,lambda:A.dead or all(q.dead for q in B));return t,'wins' if not A.dead else 'dies',round(max(A.hp,0)),'left',sum(not q.dead for q in B)
for a in('paragon_swordsman','paragon_archer','paragon_mage','paragon_cleric','baloth','hart'):
    print(a,'v baloth',duel(a,'baloth') if a!='baloth' else '', 'v 8 gnawers',duel(a,'gnawer',8),'v 5 swordsmen',duel(a,'swordsman',5),'v 6 archers',duel(a,'archer',6,170))
g=G();p=put(g,0,'paragon_archer',0,0);b=g.place_building(g.players[1],'barracks',L.V2i(56,49),True);h=b.hp;fl=put(g,1,'imp',120,0);fl.command_stop();p.command_cast(V(1900,1600));run(g,3);print('dawnshot: building',h,b.hp,'flyer dead',fl.dead)
