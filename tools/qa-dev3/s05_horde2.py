from lc import *
with Session('05-horde-win') as s:
    p = s.page
    p.goto(BASE + '?dev=1', wait_until='load'); p.wait_for_timeout(3000)
    sim = s.ev("(()=>{const o={};for(const f of [1,2,3,4,5]){const x={};o['L1 vs '+f]=[Math.round(LCBattle.simBattles(1,f,LCBattle.POLICIES.smart,300,x)*100),Math.round(x.turns*10)/10]}return o})()")
    s.mark('sim win% smart policy (player L1, no gear) [win%, turns]', sim=sim)
    hs = s.ev("(()=>{initHordes();const me=stand();return FIELD.hordes.map(h=>({id:h.id,name:h.name,lvl:h.level,d:Math.round(meters(me,h)),lat:h.lat,lng:h.lng})).sort((a,b)=>a.d-b.d).slice(0,14)})()")
    s.mark('hordes near', hs=[(h['name'], h['d']) for h in hs])
    h = sorted(hs, key=lambda x: (x['lvl'], x['d']))[0]; s.mark('target weakest', h=h)
    t = time.time(); s.ev("(h)=>walkTo({lat:h.lat,lng:h.lng})", h)
    p.wait_for_selector('#modal .lc3d', timeout=90000); s.mark('gate open', ms=int((time.time()-t)*1000))
    wins = None
    for attempt in range(3):
        turns = []
        for i in range(60):
            st = s.ev("battle?{cd:battle.cd,busy:battle.busy,focus:battle.focus,turn:battle.turn,you:battle.you,foe:battle.foe}:null")
            if not st: break
            if st['busy']: p.wait_for_timeout(250); continue
            act = 'special' if st['cd'] == 0 else ('strike' if st['focus'] or st['turn'] % 2 == 0 else 'guard')
            if st['you'] < 25 and s.ev("(potions().heal||0)>0"): act = 'potion'
            t = time.time()
            ok = s.ev(f"(()=>{{const b=document.querySelector('#modal [data-act={act}]');if(!b||b.disabled)return false;b.click();return true}})()")
            if not ok: p.wait_for_timeout(300); continue
            try: p.wait_for_function("!battle || !battle.busy", timeout=20000)
            except Exception: s.mark('turn stuck', i=i)
            turns.append(int((time.time()-t)*1000))
        p.wait_for_timeout(1500)
        txt = s.ev("document.getElementById('modal').hidden?'':document.getElementById('modal').innerText.slice(0,300)")
        s.mark(f'attempt {attempt}', turns=turns, txt=txt); s.shot(f'05-result-{attempt}')
        if 'NOT THIS TIME' in txt.upper():
            fa = p.query_selector('#modal [data-battle-refight], #modal button:has-text("Fight again")')
            if fa: s.timed('fight again', lambda: (fa.click(), p.wait_for_selector('#modal .lc3d', timeout=15000)))
            else: break
        else: wins = attempt; break
    s.mark('outcome', win_attempt=wins, lvl=s.ev("[state.level,state.xp,state.coins]"), imgs=s.broken_images())
    if wins is not None:
        for i in range(6):
            b = p.query_selector('#modal button.primary, #modal [data-act=close]')
            if not b or not b.is_visible(): break
            s.shot(f'05-loot-{i}'); s.mark(f'loot screen {i}', txt=s.ev("document.getElementById('modal').innerText.slice(0,250)"), imgs=s.broken_images()); b.click(); p.wait_for_timeout(1200)
        s.mark('after win', respawned=s.ev("(id)=>!FIELD.hordes.some(x=>x.id===id)", h['id']), n=s.ev("FIELD.hordes.length"), inv=s.ev("(state.inventory||[]).length"))
    s.shot('05-after')
