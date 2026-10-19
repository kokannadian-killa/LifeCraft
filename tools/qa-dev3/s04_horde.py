from lc import *
with Session('04-horde') as s:
    p = s.page
    s.timed('goto ?dev=1 load', lambda: p.goto(BASE + '?dev=1', wait_until='load'))
    p.wait_for_timeout(3000)
    h = s.ev("(()=>{initHordes();const me=stand();const hs=FIELD.hordes.filter(h=>!state.claims['horde-'+h.id]).map(h=>({id:h.id,name:h.name,lvl:h.level,count:h.count,d:Math.round(meters(me,h)),lat:h.lat,lng:h.lng})).sort((a,b)=>a.d-b.d);return hs[0]})()")
    s.mark('nearest horde', h=h, lvl=s.ev("state.level"), hp=s.ev("[LCBattle.playerHp(),LCBattle.playerMaxHp()]"))
    t = time.time()
    s.ev("(h)=>walkTo({lat:h.lat,lng:h.lng})", h)
    try:
        p.wait_for_selector('#modal .lc3d', timeout=90000); s.mark('gate opened by walking', ms=int((time.time()-t)*1000), d=s.ev("(h)=>Math.round(meters(stand(),h))", h))
    except Exception as e:
        s.mark('gate did not open by walking', err=str(e)[:200], d=s.ev("(h)=>Math.round(meters(stand(),h))", h), modal=s.ev("document.getElementById('modal').hidden")); s.ev("(id)=>LCBattle&&openBattle(id)", h['id']); p.wait_for_selector('#modal .lc3d', timeout=20000)
    p.wait_for_timeout(1500); s.shot('04-battle-open'); s.mark('broken', imgs=s.broken_images(), o=s.overflow())
    tut = s.ev("(()=>{const t=document.getElementById('lc-tut');return t&&!t.hidden?t.innerText.slice(0,200):null})()"); s.mark('tutorial', txt=tut)
    if tut:
        s.shot('04-battle-tutorial')
        for i in range(8):
            nx = p.query_selector('#lc-tut button:has-text("Next"), #lc-tut [data-tut-next]')
            if nx and nx.is_visible(): s.shot(f'04-battle-tutorial-{i}') if i < 3 else None; nx.click(); p.wait_for_timeout(500)
            else: break
        cl = p.query_selector('#lc-tut button:has-text("Fight"), #lc-tut button:has-text("Got it"), #lc-tut [data-tut-close], #lc-tut button.primary')
        if cl and cl.is_visible(): cl.click(); p.wait_for_timeout(600)
        s.mark('tutorial after', open=s.ev("(()=>{const t=document.getElementById('lc-tut');return !!(t&&!t.hidden)})()"))
    turns = []
    for i in range(40):
        st = s.ev("battle?{you:battle.you,youMax:battle.youMax,foe:battle.foe,foeMax:battle.foeMax,cd:battle.cd,busy:battle.busy,turn:battle.turn}:null")
        if not st: break
        if st['busy']: p.wait_for_timeout(300); continue
        act = 'special' if st['cd'] == 0 else 'strike'
        t = time.time()
        if not s.ev(f"(()=>{{const b=document.querySelector('#modal [data-act={act}]');if(!b||b.disabled)return false;b.click();return true}})()"):
            s.mark('no action button', act=act); p.wait_for_timeout(500); continue
        try: p.wait_for_function("!battle || !battle.busy", timeout=20000)
        except Exception: s.mark('turn stuck busy', turn=i)
        turns.append(int((time.time()-t)*1000))
        if i in (1, 4): s.shot(f'04-battle-turn{i}')
    s.mark('battle turns', n=len(turns), ms=turns, end=s.ev("battle?{you:battle.you,foe:battle.foe}:'ended'"))
    p.wait_for_timeout(1500); s.shot('04-battle-result')
    s.mark('result', modal=s.ev("document.getElementById('modal').hidden?null:document.getElementById('modal').innerText.slice(0,400)"), xp=s.ev("[state.level,state.xp,state.coins]"), imgs=s.broken_images())
    # close result
    for sel in ['#modal [data-act=close]', '#modal button.primary']:
        b = p.query_selector(sel)
        if b and b.is_visible(): s.timed('close result', lambda: b.click()); break
    p.wait_for_timeout(1500); s.shot('04-after-battle'); s.mark('after', modal=s.ev("document.getElementById('modal').hidden"), claimed=s.ev("(id)=>!!state.claims['horde-'+id]", h['id']), still=s.ev("(id)=>FIELD.hordes.some(x=>x.id===id)", h['id']))
