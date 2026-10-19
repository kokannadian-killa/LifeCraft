from lc import *
with Session('09-defeat') as s:
    p = s.page
    p.goto(BASE + '?dev=1', wait_until='load'); p.wait_for_timeout(2500)
    s.ev("document.getElementById('modal').hidden=true;battle=null")
    h = s.ev("(()=>{initHordes();const me=stand();return FIELD.hordes.filter(h=>!state.claims['horde-'+h.id]).map(h=>({id:h.id,name:h.name,lvl:h.level,d:Math.round(meters(me,h)),lat:h.lat,lng:h.lng})).sort((a,b)=>b.lvl-a.lvl||a.d-b.d)[0]})()")
    snap = s.ev("JSON.stringify({x:state.xp,l:state.level,c:state.coins,i:(state.inventory||[]).length,p:state.potions})")
    s.mark('target strongest', h=h, hp=s.ev("[LCBattle.playerHp(),LCBattle.playerMaxHp()]"), pos=s.ev("stand()"))
    s.ev("(h)=>walkTo({lat:h.lat,lng:h.lng})", h); p.wait_for_selector('#modal .lc3d', timeout=90000)
    # Leave mid battle
    p.wait_for_timeout(1000); s.timed('Leave mid-battle', lambda: (s.ev("document.querySelector('#modal [data-act=leave-battle]').click()"), p.wait_for_timeout(1200)))
    s.mark('after leave', battle=s.ev("!!battle"), modal=s.ev("document.getElementById('modal').hidden?null:document.getElementById('modal').innerText.slice(0,200)"), d=s.ev("(h)=>Math.round(meters(stand(),h))", h))
    s.shot('09-after-leave')
    # re-open the same horde: walk away and back
    s.ev("document.getElementById('modal').hidden=true")
    s.ev("(h)=>{world.gated='';LCBattle&&openBattle(h.id)}", h); p.wait_for_selector('#modal .lc3d', timeout=20000)
    t = time.time(); s.mark('idle: waiting for defeat by idling')
    try: p.wait_for_selector('#modal .lc-defeat', timeout=180000); s.mark('idle defeat', ms=int((time.time()-t)*1000), turns=s.ev("LCBattle.lastTurn?LCBattle.lastTurn.turn:null"))
    except Exception as e: s.mark('no idle defeat in 180s', err=str(e)[:100])
    p.wait_for_timeout(800); s.shot('09-defeat')
    s.mark('defeat state', hp=s.ev("[state.hp,LCBattle.playerMaxHp()]"), same=snap == s.ev("JSON.stringify({x:state.xp,l:state.level,c:state.coins,i:(state.inventory||[]).length,p:state.potions})"), horde_still=s.ev("(id)=>FIELD.hordes.some(x=>x.id===id)", h['id']), txt=s.ev("document.getElementById('modal').innerText.slice(0,300)"))
    s.timed('Back to the map', lambda: (p.click('#modal button:has-text("Back to the map")'), p.wait_for_timeout(1200)))
    s.mark('after back', modal=s.ev("document.getElementById('modal').hidden"), battle=s.ev("!!battle"), d=s.ev("(h)=>Math.round(meters(stand(),h))", h), pos=s.ev("stand()"))
    s.shot('09-after-back')
    # does standing on the horde re-trigger immediately? wait 6 s
    p.wait_for_timeout(6000); s.mark('6s later standing on horde', modal=s.ev("document.getElementById('modal').hidden"), battle=s.ev("!!battle"))
    p.keyboard.down('s'); p.wait_for_timeout(2500); p.keyboard.up('s'); p.wait_for_timeout(1500)
    s.mark('walked off a bit', d=s.ev("(h)=>Math.round(meters(stand(),h))", h), modal=s.ev("document.getElementById('modal').hidden"))
