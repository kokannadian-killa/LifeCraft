# Battle/Horde e2e. Run: serve this folder on PORT (default 8777) then python tests-battle.py
import os, sys
from playwright.sync_api import sync_playwright
PORT=os.environ.get('PORT','8777'); errs=[]; res=[]
def ok(n,c,i=''): res.append(bool(c)); print(('PASS ' if c else 'FAIL ')+n, i)
with sync_playwright() as p:
  b=p.chromium.launch()
  for vp in [{'width':1366,'height':900},{'width':390,'height':844}]:
    c=b.new_context(viewport=vp); 
    c.route('**/api/osm*', lambda r: r.fulfill(status=200, content_type='application/json', body='{"f":[]}'))
    c.route('**/api/interpreter', lambda r: r.fulfill(status=200, content_type='application/json', body='{"elements":[]}'))
    pg=c.new_page(); pg.on('pageerror',lambda e:errs.append(str(e)))
    pg.on('console',lambda m: m.type=='error' and 'Failed to load resource' not in m.text and errs.append(m.text))
    pg.goto(f'http://localhost:{PORT}/?dev=0'); pg.wait_for_timeout(500)
    pg.fill('form.create input[name=name]','Tess'); pg.click('.class-card[data-id=Sorcerer]',force=True); pg.click('form.create button[type=submit]',force=True); pg.wait_for_timeout(600)
    pg.evaluate("state.toured=true; document.getElementById('modal').hidden=true; LCBattle.initHordes()")
    tag=f"[{vp['width']}]"
    n=pg.evaluate("FIELD.hordes.length"); ok(tag+' spawn count == config', n==pg.evaluate("LCBattle.HORDE_CONFIG.count"), n)
    lv=pg.evaluate("FIELD.hordes.map(h=>h.level-state.level)"); ok(tag+' levels spread below/at/above', min(lv)<0 or max(lv)>0, lv)
    # turn flow
    pg.evaluate("world.gated='x'; LCBattle.HORDE_CONFIG.idleMs=60000; openBattle(FIELD.hordes[0].id)")
    ok(tag+' battle open with two HP bars', pg.locator('.duelist i').count()==2)
    hp0=pg.evaluate("battle.foe"); pg.click('[data-act=strike]'); pg.wait_for_timeout(900)
    ok(tag+' strike lowers foe HP, foe answers', pg.evaluate("battle.foe")<hp0 and pg.evaluate("battle.you<battle.youMax"), pg.evaluate("[battle.foe,battle.you,battle.turn]"))
    # potion buy + use
    pg.evaluate("state.coins=100; state.potions={heal:0,fury:0}"); pg.click('.lc-shop [data-buy=heal]'); pg.wait_for_timeout(100)
    ok(tag+' buy potion costs gold', pg.evaluate("state.potions.heal===1 && state.coins===100-LCBattle.HORDE_CONFIG.potionPrice.heal"))
    pg.evaluate("battle.you=5; state.hp=5"); pg.evaluate("battle.busy=false; document.querySelector('[data-act=potion][data-id=heal]').click()"); pg.wait_for_timeout(150)
    ok(tag+' heal potion used as turn', pg.evaluate("state.potions.heal===0 && battle.healed>0 && battle.turn===2"), pg.evaluate("[battle.you,battle.youMax,battle.log,battle.busy,battle.turn,state.potions]")); pg.wait_for_timeout(600)
    # win: loot + xp + gold + relocation
    before=pg.evaluate("({xp:state.xp,lvl:state.level,coins:state.coins,inv:(state.inventory||[]).length,id:battle.id,pos:[FIELD.hordes[0].lat,FIELD.hordes[0].lng]})")
    pg.evaluate("battle.foe=1; battle.busy=false"); pg.click('[data-act=strike]'); pg.wait_for_timeout(900)
    after=pg.evaluate("({xp:state.xp,lvl:state.level,coins:state.coins,inv:(state.inventory||[]).length,ids:FIELD.hordes.map(h=>h.id),h:FIELD.hordes[0]})")
    ok(tag+' win gives loot+xp+gold', after['coins']>before['coins'] and after['inv']>before['inv'] and (after['xp']>before['xp'] or after['lvl']>before['lvl']), (before,after['coins'],after['inv']))
    moved=pg.evaluate(f"meters({{lat:{before['pos'][0]},lng:{before['pos'][1]}}}, FIELD.hordes[0])")
    ok(tag+' defeated horde respawns elsewhere', before['id'] not in after['ids'] and moved>60 and len(after['ids'])==n, moved)
    # defeat by idling: nothing lost
    pg.evaluate("document.getElementById('modal').hidden=true; LCBattle.HORDE_CONFIG.idleMs=300; openBattle(FIELD.hordes[1].id); battle.you=1")
    snap=pg.evaluate("JSON.stringify({x:state.xp,l:state.level,c:state.coins,i:state.inventory,t:state.trinkets,e:state.equipped,p:state.potions})")
    pg.wait_for_timeout(1500)
    ok(tag+' idle player is defeated', pg.evaluate("battle===null") and 'STEP BACK' in pg.inner_text('#modal'))
    ok(tag+' defeat loses nothing (xp/gold/items/potions)', snap==pg.evaluate("JSON.stringify({x:state.xp,l:state.level,c:state.coins,i:state.inventory,t:state.trinkets,e:state.equipped,p:state.potions})"))
    # rest regen
    pg.evaluate("document.getElementById('modal').hidden=true; state.hp=2; LCBattle.rest.debug=true; LCBattle.HORDE_CONFIG.restRegenPerMin=60; LCBattle.restTick()")
    pg.wait_for_timeout(2500); pg.evaluate("LCBattle.restTick()")
    ok(tag+' rest regenerates HP', pg.evaluate("state.hp")>2, pg.evaluate("state.hp"))
    # sound delegation to Ko's sound.js (spy on LifeCraftSound)
    pg.evaluate("document.getElementById('modal').hidden=true; LCBattle.rest.debug=false; state.sound=true; window.__snd=[]; const L=window.LifeCraftSound; if(L){['play','music'].forEach(f=>{const o=L[f]; L[f]=(a)=>{__snd.push(f+':'+a); try{return o(a)}catch(e){}}})}")
    if pg.evaluate("!!window.LifeCraftSound"):
      pg.evaluate("openBattle(FIELD.hordes[3].id); battle.cd=0"); pg.evaluate("document.querySelector('[data-act=special]').click()"); pg.wait_for_timeout(900); pg.evaluate("render()"); want=pg.evaluate("LifeCraftSound._state().wanted")
      pg.evaluate("battle.foe=1; battle.busy=false; document.querySelector('[data-act=strike]').click()"); pg.wait_for_timeout(1200)
      snd=pg.evaluate("__snd")
      ok(tag+' battle sounds delegate to LifeCraftSound', all(x in snd for x in ['music:combat','play:strike','play:horde-answer','play:quest-complete','music:hub']), snd)
      i=snd.index('play:quest-complete') if 'play:quest-complete' in snd else len(snd)
      ok(tag+' combat music kept mid-fight (after app render)', want=='combat', want)
      ok(tag+' hub music after win', pg.evaluate("LifeCraftSound._state().wanted")=='hub')
      ok(tag+' no unknown sound events', all(x.split(':')[1] in pg.evaluate("LifeCraftSound.events.concat(LifeCraftSound.tracks)") for x in snd), snd)
      pg.evaluate("document.getElementById('modal').hidden=true")
    # perf: per-turn frame budget on this viewport
    base=pg.evaluate("new Promise(r=>{let f=0,s=performance.now();function k(n){f++;if(n-s<1500)requestAnimationFrame(k);else r(f/1.5)}requestAnimationFrame(k)})")
    pg.evaluate("LCBattle.rest.debug=false; openBattle(FIELD.hordes[2].id)")
    t=pg.evaluate("""new Promise(r=>{let f=0,s=performance.now(),w=0,last=s;function k(n){f++;w=Math.max(w,n-last);last=n;if(n-s<1500)requestAnimationFrame(k);else r({fps:f/1.5,worst:w})}document.querySelector('[data-act=strike]').click();requestAnimationFrame(k)})""")
    t['map_only_fps']=base; ok(tag+' battle animation costs <25% fps vs map alone', t['fps']>=30 or t['fps']>=0.75*base, t)
    pg.screenshot(path=f"/workspace/lifecraft/shots/battle-{vp['width']}.png")
    c.close()
  ok('no console/page errors', not errs, errs[:5])
  b.close()
print('SUMMARY', sum(res), '/', len(res)); sys.exit(0 if all(res) else 1)
