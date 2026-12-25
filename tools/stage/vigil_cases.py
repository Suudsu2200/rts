from vigil import *
dt=1/30.
def run(g,T,until=None):
    for k in range(int(T/dt)):
        L.CLOCK[0]+=dt;g._physics_process(dt)
        for u in list(g.units)+list(g.buildings):
            if not getattr(u,'_freed',0) and not u.dead:u._physics_process(dt)
        L.TREE.step(dt)
        if until and until():return round(k*dt,2)
    return None
def fresh():
    g,b=court();g.place_building(g.players[0],'depot',L.V2i(20,20),True);b._vigil.lit=6.;s=put(g,0,'swordsman',-60,60);g.msgs=[];g.announce=lambda *a:g.msgs.append(a[0]);return g,b,s
P=lambda g:g.Paragon
_rs=L.A.resize
def rs(a,n):
    if len(a)==0 and n==12:a.extend([None]*12)
    else:_rs(a,n)
L.A.resize=rs
g,b,s=fresh();P(g).send(g,L.A([s]),b);print('in after',run(g,9,lambda:s._crown is not None and s._crown.phase==2));s.take_damage(9999,1);run(g,.5);print('killed kneeling: lit',b._vigil.lit,'charged',b._vigil.charged())
g,b,s=fresh();P(g).send(g,L.A([s]),b);run(g,9,lambda:s._crown is not None and s._crown.phase==3 and s._crown.t>1);s.take_damage(9999,1);run(g,1);print('killed crowning: lit',round(b._vigil.lit,3),'charged',b._vigil.charged(),'supply',g.players[0].supply_used)
g,b,s=fresh();P(g).send(g,L.A([s]),b);run(g,9,lambda:s._crown is not None and s._crown.phase==2);b.take_damage(99999,1);run(g,1);print('vigil gone, kneeling:',s.type_id,s._crown,s.order)
g,b,s=fresh();P(g).send(g,L.A([s]),b);run(g,9,lambda:s._crown is not None and s._crown.phase==3);b.take_damage(99999,1);run(g,10);print('vigil gone, crowning:',s.type_id,s._crown.phase,s.position.y-1600)
b2=g.place_building(g.players[0],'vigil',L.V2i(40,40),True);run(g,20);print('new vigil, he lives: lit',b2._vigil.lit,'bearer',b2._vigil.bearer is s);s.take_damage(9999,1);run(g,40);print('dead 40 s: lit',round(b2._vigil.lit,2));run(g,85);print('and 125 s:',b2._vigil.lit,b2._vigil.charged())
g,b,s=fresh();g.players[0].upgrades['tower_shield']=True;s.apply_upgrade('tower_shield');s.kills=7;print('swordsman',s.max_hp,s.variant);P(g).send(g,L.A([s]),b);print('whole thing',run(g,30,lambda:s.type_id!='swordsman' and s._crown.phase==0),s.max_hp,repr(s.variant),'kills',s.kills);g.on_research_done if 0 else None
g,b,s=fresh();g.players[0].supply_cap=5;P(g).send(g,L.A([s]),b);print('supply',s.order,g.msgs)
g,b,s=fresh();g.place_building(g.players[0],'barracks',L.V2i(24,20),True);g.place_building(g.players[0],'armory',L.V2i(28,20),True);w=put(g,0,'worker',0,120);print('second vigil',g.order_build(w,'vigil',L.V2i(40,40)),g.msgs)
g,b,s=fresh();c=put(g,0,"horseman",-80,60);print("horseman",P(g).send(g,L.A([c]),b));q=put(g,0,"swordsman",-90,60);P(g).send(g,L.A([s]),b);P(g).send(g,L.A([q]),b);print("two sent",s.order,q.order);run(g,14);print(s.type_id,q.type_id,q.order,g.msgs[-2:])
g,b,s=fresh();P(g).send(g,L.A([s]),b);run(g,9,lambda:s._crown is not None and s._crown.phase==2);s.command_move(V(1800,1700));run(g,14);print('ordered during',s.type_id,s.position.x-1600,s.position.y-1600)
# the card
g,b,s=fresh();g.selection=L.A([s]);print('card',[(x.id,x.key) for x in g.card_buttons() if x]);g.run_card_command('crown');print('order',s.order)
p=put(g,0,'paragon_swordsman',90,60);g.selection=L.A([p]);x=g.card_buttons();print('card',x[7].name,x[7].enabled);g.run_card_command('lead');print(g.target_mode);g._apply_target_mode(V(1900,1600));print('cast',p.order)
