"""Map Bot haunts (haunts.js): deterministic triggers, payloads, cooldowns, blocks, loot claims, no strobe.
Run: /workspace/lifecraft/.venv/bin/python tests-haunts.py"""
import sys, json
from lc_testpaths import HARNESS, SHOTS
from pathlib import Path
sys.path.insert(0, HARNESS)
from harness import GeoGame, serve, SPOTS
WEB = Path(__file__).resolve().parent
P = F = 0
def ok(name, cond, info=''):
    global P, F
    if cond: P += 1; print('PASS', name)
    else: F += 1; print('FAIL', name, json.dumps(info, default=str)[:400])
with serve(WEB) as port:
    s = SPOTS['lee_ridge']
    with GeoGame(port, s['lat'], s['lng'], web_root=WEB) as g:
        pg = g.page; g.boot(); g.wait_data(60000)
        pg.evaluate("""window.__hev=[];['haunt','hauntclaimed','toofar'].forEach(t=>addEventListener('lifecraft:'+t,e=>__hev.push([t,e.detail])));
          const me=stand(),k=1/111320,kl=1/(111320*Math.cos(me.lat*Math.PI/180));
          window.__tp={chests:[],caches:[{id:'hc1',lat:me.lat+60*k,lng:me.lng}],hordes:[],ravens:[]};LifeCraftMap.mapProps=()=>__tp;
          LifeCraftMap.setScareLevel(0); setZoom(19)""")
        pg.evaluate("localStorage.removeItem('lifecraft.scares'); localStorage.setItem('lc.scareLevel','1')")
        ok('old lc.scareLevel migrates once to lifecraft.scares', pg.evaluate("LifeCraftMap.scareLevel()") == 1 and pg.evaluate("[localStorage.getItem('lifecraft.scares'), localStorage.getItem('lc.scareLevel')]") == ['1', None])
        pg.evaluate("LifeCraftMap.setScareLevel(0)")
        ok('scare level persists before 3D loads', pg.evaluate("localStorage.getItem('lifecraft.scares')") == '0' and pg.evaluate("localStorage.getItem('lc.scareLevel')") is None)
        pg.wait_for_function("gl3d.full && window.__lcHauntApi && gl3d.stats", timeout=90000, polling=500)
        pg.wait_for_timeout(2500)
        types = pg.evaluate("LifeCraftMap.hauntTypes()")
        ok('12 haunt types', len(types) == 12 and {'face','sprint','ravens','hands','eyes','rider','elevator','whisper','lantern','mimic','pumpjack','wisp'} == set(types), types)
        ok('scare level 0 = off (accessibility)', pg.evaluate("LifeCraftMap.debugHaunt('sprint')") == {'blocked': 'off'})
        pg.evaluate("LifeCraftMap.setScareLevel(2)")
        d = pg.evaluate("LifeCraftMap.debugHaunt('sprint')")
        ok('debugHaunt(sprint) payload {id,type,big,lootable,pos}', d.get('type') == 'sprint' and d.get('id') and d.get('big') is True and d.get('lootable') is False and abs(d['pos']['lat'] - s['lat']) < 0.01, d)
        ok('lifecraft:haunt event fired with same payload', pg.evaluate(f"__hev.some(e=>e[0]==='haunt'&&e[1].id==='{d.get('id')}')"))
        # no strobe: vignette fades monotonically after the scare peak
        vs = []
        for _ in range(10): vs.append(pg.evaluate("+(document.getElementById('haunt-vignette')||{style:{opacity:0}}).style.opacity||0")); pg.wait_for_timeout(200)
        pk = vs.index(max(vs)); ok('scare vignette: single fade, no flashing', max(vs) > 0.05 and all(vs[i] >= vs[i + 1] - 1e-3 for i in range(pk, len(vs) - 1)), vs)
        got = {}
        for t in ['face', 'ravens', 'hands', 'eyes', 'whisper', 'rider', 'elevator', 'pumpjack']:
            pg.evaluate("(()=>{const m=document.getElementById('modal'); if(m){ m.hidden=true; }})()")  # field-cache auto-pickup can open a modal; loot stays frozen
            got[t] = pg.evaluate(f"LifeCraftMap.debugHaunt('{t}')"); pg.wait_for_timeout(300)
            if t == 'whisper': wh = pg.evaluate("!!document.querySelector('.haunt-whisper')")  # lives 4 s; slow SwiftShader evaluates of the next haunts can outlast it
        ok('city haunts trigger (face/ravens/hands/eyes/whisper)', all(got[t].get('type') == t for t in ['ravens', 'hands', 'eyes', 'whisper']) and (got['face'].get('type') == 'face' or 'unavailable' in got['face']), got)
        ok('rural-only haunts report unavailable in the city (no error)', all(got[t].get('type') == t or 'unavailable' in got[t] for t in ['rider', 'elevator', 'pumpjack']), {t: got[t] for t in ['rider', 'elevator', 'pumpjack']})
        ok('whisper shows at the screen edge', wh)
        # loot: lantern (tap within 25 m) -> hauntclaimed; second claim refused
        pg.evaluate("(()=>{const m=document.getElementById('modal'); if(m){ m.hidden=true; }})()")
        ln = pg.evaluate("LifeCraftMap.debugHaunt('lantern')")
        ok('lantern is lootable', ln.get('lootable') is True, ln)
        c1 = pg.evaluate(f"LifeCraftMap.claimHaunt('{ln['id']}')"); c2 = pg.evaluate(f"LifeCraftMap.claimHaunt('{ln['id']}')")
        ok('lantern claim fires lifecraft:hauntclaimed once', c1 and not c2 and pg.evaluate(f"__hev.filter(e=>e[0]==='hauntclaimed'&&e[1].id==='{ln['id']}').length") == 1, [c1, c2])
        # mimic: cannot loot before it snaps; walk up -> snap -> claim
        pg.evaluate("document.getElementById('modal').hidden=true")  # the lantern claim opens its haunt info card (46ed3293); close it like a player would
        mm = pg.evaluate("LifeCraftMap.debugHaunt('mimic')")
        ok('mimic: no loot before it snaps', mm.get('lootable') and not pg.evaluate(f"LifeCraftMap.claimHaunt('{mm['id']}')"), mm)
        g.set_position(mm['pos']['lat'], mm['pos']['lng'])
        try: pg.wait_for_function(f"__hev.some(e=>e[0]==='haunt'&&e[1].id==='{mm['id']}'&&e[1].phase==='snap')", timeout=30000, polling=300)
        except Exception: pass
        ok('mimic snaps when you get close', pg.evaluate(f"__hev.some(e=>e[0]==='haunt'&&e[1].id==='{mm['id']}'&&e[1].phase==='snap')"), pg.evaluate("LifeCraftMap.hauntState().live"))
        ok('mimic loot after the snap', pg.evaluate(f"LifeCraftMap.claimHaunt('{mm['id']}')"))
        pg.evaluate("document.getElementById('modal').hidden=true")  # the mimic claim opens its info card too
        # wisp trail leads to (and reveals) a hidden cache
        wp = pg.evaluate("LifeCraftMap.debugHaunt('wisp')")
        ok('wisp trail -> hidden cache revealed', wp.get('cacheId') == 'hc1' and pg.evaluate("__lcFx.revealed.has('hc1')"), wp)
        # cooldowns: rng forced to always fire; after a big scare no other big one, and <=1 new event per small cooldown
        pg.evaluate("__lcHauntApi._setRng(()=>0.001); window.__n0=LifeCraftMap.hauntState().log.length; __lcHauntApi.HCFG.smallCooldownMs=3000; window.__tc=__lcHauntApi.HCFG.typeCooldownMs; __lcHauntApi.HCFG.typeCooldownMs=0")
        for _ in range(18):
            pg.evaluate("(()=>{const m=document.getElementById('modal'); if(m && !m.hidden){ m.hidden=true; }})()")  # auto-pickup loot popup blocks haunts; loot itself stays frozen
            pg.wait_for_timeout(500)
        log = pg.evaluate("LifeCraftMap.hauntState().log.slice(__n0)")
        auto = [e for e in log if not e.get('forced')]
        ok('scheduler fires randomly (rng forced) within cooldown limits', 1 <= len(auto) <= 4, auto)
        ok('no second BIG scare within 3 min', not any(e['big'] for e in auto), auto)
        pg.evaluate("__lcHauntApi._setRng(null); __lcHauntApi.HCFG.smallCooldownMs=25000; __lcHauntApi.HCFG.typeCooldownMs=__tc")
        # blocks: battle stage, modal
        pg.evaluate("LifeCraftMap.stageBattle({horde:{id:'x',kind:'bone',count:1}})"); pg.wait_for_function("LifeCraftMap.stage.active", timeout=15000)
        ok('no haunts while battling', pg.evaluate("LifeCraftMap.debugHaunt('sprint')") == {'blocked': 'battle'})
        pg.evaluate("LifeCraftMap.endStage()")
        pg.evaluate("const m=document.getElementById('modal'); m.hidden=false; if(!m.childElementCount) m.innerHTML='<div>x</div>'")
        ok('no haunts while a modal is open', pg.evaluate("LifeCraftMap.debugHaunt('sprint')") == {'blocked': 'modal'})
        pg.evaluate("document.getElementById('modal').hidden=true")
        ok('payload pos is lat/lng near the player', all(abs(e['pos']['lat'] - s['lat']) < 0.01 for e in pg.evaluate("LifeCraftMap.hauntState().log") if e.get('pos')))
        pg.screenshot(path=SHOTS+'haunt-lee_ridge.png')
        ok('no page errors', not g.errors and not pg.evaluate("gl3d.mod && gl3d.mod.api().R.hauntErr"), g.errors[:3])
print(f'tests-haunts.py: {P} pass / {F} fail')
sys.exit(1 if F else 0)
