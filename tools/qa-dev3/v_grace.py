from localsess import *
with local('v-grace') as s:
    p = s.page
    p.wait_for_timeout(2000)
    me = s.ev("(()=>{SPAWN.on=false;clearInterval(spawnState.timer);FIELD.hordes.length=0;const me=stand();const mk=(n,id)=>({...shift(me.lat,me.lng,0,n),id,name:id+' · Lvl 1',level:1,count:3,hordeId:'ash_walkers',img:''});FIELD.hordes.push(mk(50,'qa-A'),{...mk(15,'qa-B'),...shift(me.lat,me.lng,-55,15)});world.gated='';return me})()")
    s.ev("(me)=>walkTo(shift(me.lat,me.lng,0,40))", me)
    p.wait_for_selector('#modal .lc3d', timeout=30000); s.mark('gate A', id=s.ev("battle.id"), y=s.ev("(me)=>Math.round(meters(me,stand()))", me))
    s.mark('grace during battle', g=s.ev("JSON.stringify(BATTLE_GRACE)"), gb=s.ev("battleGrace()"))
    s.ev("document.querySelector('#modal [data-act=leave-battle]').click()"); p.wait_for_timeout(800)
    s.mark('grace after leave', g=s.ev("JSON.stringify(BATTLE_GRACE)"), hidden=s.ev("document.getElementById('modal').hidden"), battle=s.ev("!!battle"))
    t0 = time.time()
    s.ev("(me)=>walkTo(shift(me.lat,me.lng,-35,20))", me); p.wait_for_function("!geo.walk", timeout=20000); p.wait_for_timeout(2500)
    s.mark('walked into B 30 m radius (<40 m from leave spot): no gate expected', toB=s.ev("(()=>Math.round(meters(stand(),FIELD.hordes.find(h=>h.id==='qa-B'))))()"), moved=s.ev("Math.round(meters(stand(),BATTLE_GRACE.pos))"), battle=s.ev("battle?battle.id:null"), grace=s.ev("BATTLE_GRACE.t>0"), ok=s.ev("!battle"))
    # wait out the 20 s, then nudge (tap-glide 2 m) to run the check
    p.wait_for_timeout(max(0, int((20.5 - (time.time() - t0)) * 1000)))
    s.ev("(me)=>walkTo(shift(me.lat,me.lng,-37,20))", me)
    try: p.wait_for_selector('#modal .lc3d', timeout=10000); s.mark('after 20 s grace: gate B opens', id=s.ev("battle&&battle.id"), sec=round(time.time()-t0,1), ok=True)
    except Exception as e: s.mark('after 20 s: no gate', ok=False)
    s.shot('v-grace-B')
