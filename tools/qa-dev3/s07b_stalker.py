from lc import *
with Session('07b-stalker') as s:
    p = s.page
    p.goto(BASE + '?dev=1', wait_until='load'); p.wait_for_timeout(3000)
    s.ev("localStorage.setItem('lifecraft.scares','3')")
    s.mark('stalker cfg', lvl=s.ev("LCBattle.scareLevel()"), hour=s.ev("new Date().getHours()"), elig=s.ev("LCBattle.eligibleStalkers(new Date().getHours(),null).map(x=>x.id||x)"), stats=s.ev("(()=>{const o=LCBattle.stalkerStats();return o?{last:o.last,defeated:o.defeated,survived:o.survived}:null})()"))
    got=None
    for sel in ['#modal [data-act=close]', '#modal button.primary']:
        bb = p.query_selector(sel)
        if bb and bb.is_visible(): bb.click(); p.wait_for_timeout(800)
    s.ev("document.getElementById('modal').hidden=true;battle=null")
    s.mark('busy?', busy=s.ev("typeof stalkerBusy==='function'?stalkerBusy():'n/a'"))
    if not got:
        r = s.ev("LCBattle._stalk.last=0;(()=>{const o=LCBattle.stalkerStats();if(o)o.last=0})();LCBattle.stalkerTick({force:true,rng:()=>0.1})")
        s.mark('forced stalkerTick (lurkChance path)', r=r, lurker=s.ev("LCBattle._stalk.lurker"))
    lk = s.ev("LCBattle._stalk.lurker")
    if lk:
        s.mark('lurker', d=s.ev("(()=>Math.round(meters(stand(),LCBattle._stalk.lurker)))()"), unease=s.ev("LCBattle.uneaseLevel()"))
        s.ev("(l)=>walkTo({lat:l.lat,lng:l.lng})", lk); p.wait_for_timeout(1500)
        s.mark('approaching', d=s.ev("LCBattle._stalk.lurker?Math.round(meters(stand(),LCBattle._stalk.lurker)):null"), unease=s.ev("LCBattle.uneaseLevel()"), el=s.ev("!!document.getElementById('lc-unease')"))
        s.shot('07b-unease')
        s.ev("LCBattle.stalkerTick()")
    try:
        p.wait_for_selector('#lc-jump', timeout=20000); s.shot('07b-jump-scare'); s.mark('jump scare', txt=s.ev("document.getElementById('lc-jump').innerText.slice(0,200)"))
    except Exception as e: s.mark('no jump scare', err=str(e)[:150])
    try:
        p.wait_for_selector('#modal .lc-stalker-fight', timeout=20000)
    except Exception as e: s.mark('no stalker fight', err=str(e)[:150])
    p.wait_for_timeout(2000); s.shot('07b-stalker-fight'); s.mark('fight', txt=s.ev("document.getElementById('modal').innerText.slice(0,300)"), imgs=s.broken_images(), res=s.ev("performance.getEntriesByType('resource').filter(e=>e.name.includes('stalker')).map(e=>[e.name.split('/').slice(-2).join('/'),e.responseStatus,Math.round(e.duration)])"))
    turns = []
    for i in range(50):
        st = s.ev("battle?{cd:battle.cd,busy:battle.busy,focus:battle.focus,turn:battle.turn,you:battle.you}:null")
        if not st: break
        if st['busy']: p.wait_for_timeout(250); continue
        act = 'special' if st['cd'] == 0 else ('strike' if st['focus'] or st['turn'] % 2 == 0 else 'guard')
        t = time.time()
        if not s.ev(f"(()=>{{const b=document.querySelector('#modal [data-act={act}]');if(!b||b.disabled)return false;b.click();return true}})()"): p.wait_for_timeout(300); continue
        try: p.wait_for_function("!battle || !battle.busy", timeout=20000)
        except Exception: s.mark('turn stuck', i=i)
        turns.append(int((time.time()-t)*1000))
        if i == 2: s.shot('07b-stalker-turn2')
    p.wait_for_timeout(1500)
    s.mark('stalker result', turns=turns, txt=s.ev("document.getElementById('modal').hidden?'':document.getElementById('modal').innerText.slice(0,400)"), imgs=s.broken_images(), stats=s.ev("(()=>{const o=LCBattle.stalkerStats();return o?{defeated:o.defeated,survived:o.survived}:null})()"))
    s.shot('07b-stalker-result')
