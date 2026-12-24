"""Map Bot: ArtBot 2.5D sprites wired into the 3D map. Every assets/sprites/manifest.json entry loads (desktop + phone
atlases), and the map uses them: hordes, chests, loot caches, ravens, mimic + haunts, avatar 8-direction facing while
walking, NPCs, rural props, gravel decals, offscreen disposal. Screenshots (after the streets render) for city + rural.
Run: /workspace/lifecraft/.venv/bin/python tests-sprites.py [--no-rural]"""
import sys, json, time
from lc_testpaths import HARNESS, SHOTS_DIR
from pathlib import Path
sys.path.insert(0, HARNESS)
import harness
from harness import GeoGame, serve, SPOTS, ROOT
harness.FIXTURE_DIRS.insert(0, ROOT / 'fixtures/mapbot')
WEB = Path(__file__).resolve().parent
SHOTS = Path(SHOTS_DIR); SHOTS.mkdir(exist_ok=True)
P = F = 0
def ok(name, cond, info=''):
    global P, F
    if cond: P += 1; print('PASS', name)
    else: F += 1; print('FAIL', name, json.dumps(info, default=str)[:600])

PROPS = """(()=>{const me=stand(),k=1/111320,kl=1/(111320*Math.cos(me.lat*Math.PI/180));
  const at=(dx,dy)=>({lat:me.lat+dy*k,lng:me.lng+dx*kl});
  window.__testProps={chests:[{id:'sc-1',rarity:'epic',...at(1.6,7)},{id:'sc-2',rarity:'rare',...at(-2,9)},{id:'sc-3',rarity:'common',...at(2.8,12)}],
    caches:[{id:'sk-1',...at(-1.4,5)}], hordes:[{id:'sh-1',kind:'bone',count:3,...at(0.5,17)}], ravens:[{id:'sr-1',...at(1.8,4.5)},{id:'sr-2',...at(-1.6,6)}]}; // in the portrait frame (camera faces north)
  LifeCraftMap.mapProps=()=>window.__testProps; LifeCraftMap.revealCaches(['sk-1']); setZoom(19)})()"""
STREETS = "gl3d.full && gl3d.stats && (gl3d.stats.roads>=1 || gl3d.stats.prairie>0) && !geo.raf"

def boot(g):
    pg = g.page; g.boot(); g.wait_data(90000)
    pg.evaluate("localStorage.setItem('lifecraft.scares','2')")
    pg.evaluate(PROPS)
    pg.wait_for_function("gl3d.full && gl3d.stats && !geo.raf", timeout=120000, polling=500)
    pg.evaluate("LifeCraftMap.revealCaches(['sk-1'])")
    return pg

def city(port):
    s = SPOTS['lee_ridge']
    with GeoGame(port, s['lat'], s['lng'], web_root=WEB) as g:
        pg = boot(g)
        # 1. every manifest entry loads (frames + atlases decode) - desktop atlases
        r = pg.evaluate("""(async()=>{const m=await import('./sprites25d.js'); await m.manifest(); const E=m.entries(), out={}, bad=[], withV=[], noV=[];
          for (const k of Object.keys(E)) { const [c,...n]=k.split('/'); const d=await m.spriteFor(c,n.join('/'));
            const ok=!!(d && d.sheet && d.sheet.maps.albedo && d.sheet.maps.albedo.e.t.image && d.sheet.maps.albedo.e.t.image.width>0);
            out[k]=ok; if(!ok) bad.push(k); if (d) (Object.keys(d.views||{}).length ? withV.push(k) : noV.push(k));
            if (d && !!d.additive !== !!E[k].additive) bad.push(k+':additive');
            if (['hordes','player','npcs'].includes(E[k].category) && d && Object.keys(d.views).length+Object.keys(d.lazy||{}).length<3) bad.push(k+':views'); }
          return {n:Object.keys(E).length, bad, withViews:withV.length, noViews:noV.length, cats:[...new Set(Object.values(E).map(e=>e.category))]}})()""")
        ok(f"manifest: all {r['n']} entries load (frames.json + atlases), additive flag respected", r['n'] >= 60 and not r['bad'], r)
        # Lily perf: billboard-only categories load the front view up front and the rest on demand (def.want)
        lz = pg.evaluate("""(async()=>{const m=await import('./sprites25d.js'); const E=m.entries(); const k=Object.keys(E).find(k=>E[k].category==='hordes'); const [c,...n]=k.split('/');
          const d=await m.spriteFor(c,n.join('/')); const lazy0=Object.keys(d.lazy||{}); const v=lazy0[0]; if (v) d.want(v);
          for (let i=0;i<100 && v && !d.views[v];i++) await new Promise(r=>setTimeout(r,100)); return {k, front:!!d.views.front, lazy0, got:v?!!d.views[v]:null}})()""")
        ok("lazy views: horde loads front first, want() pulls a lazy view in", lz['front'] and lz['lazy0'] and lz['got'], lz)
        ok(f"manifest: entries load with views ({r['withViews']}) and without views ({r['noViews']})", r['withViews'] >= 30 and r['noViews'] >= 20 and r['withViews'] + r['noViews'] == r['n'], r)
        ok('manifest: categories hordes/ravens/chests/fx/haunts/player/npcs/props', set(['hordes','ravens','chests','fx','haunts','player','npcs','props']) <= set(r['cats']), r['cats'])
        # 2. map features drawn with sprites
        time.sleep(2)
        try: pg.wait_for_function("(()=>{const s=gl3d.stats.fx.sprites;return s&&s.chests>=4&&s.ravens>=1&&s.hordes>=1})()", timeout=60000, polling=500)
        except Exception: pass
        sp = pg.evaluate("gl3d.stats.fx.sprites")
        ok('chests + loot cache use ArtBot sprites', sp['chests'] >= 4, sp)
        ok('ravens use ArtBot sprites', sp['ravens'] >= 1, sp)
        ok('horde (bone_file) uses ArtBot billboards', sp['hordes'] >= 1, sp)
        pg.evaluate("(()=>{const m=document.getElementById('modal'); if(m){ m.hidden=false; if(!m.childElementCount) m.innerHTML='<div></div>'; }})()")  # hold auto-pickup so the revealed cache stays on found/found_loop; loot stays frozen
        try: pg.wait_for_function("(()=>{const c=__lcFx.caches.get('sk-1'); const a=c&&c.v&&c.v.sp&&c.v.sp.curAnim; return a==='found'||a==='found_loop'})()", timeout=8000, polling=200)
        except Exception: pass
        cl = pg.evaluate("(()=>{const F=__lcFx,c=F.caches.get('sk-1'),e=F.chests.get('sc-1'),r=F.ravens.get('sr-1');return {cache:c&&c.v.sp&&c.v.sp.curAnim, chest:e&&e.v.sp&&e.v.sp.curAnim, raven:r&&r.m.sp&&r.m.sp.curAnim, hv:[...F.hordes.values()][0]?.crs[0]?.view}})()")
        ok('clips: chest closed, revealed cache found/found_loop, raven perch/fly', cl['chest'] == 'closed' and cl['cache'] in ('found', 'found_loop') and cl['raven'] in ('perch_idle', 'peck', 'fly', 'glide', 'land', 'take_off'), cl)
        pg.evaluate("(()=>{const m=document.getElementById('modal'); if(m){ m.hidden=true; m.innerHTML=''; }})()")
        # avatar
        try: pg.wait_for_function("gl3d.stats.avatar3d===true && getComputedStyle(document.querySelector('.hero3d')).opacity==='0'", timeout=30000, polling=400)  # 0.25 s fade
        except Exception: pass
        ok('avatar: ArtBot 3D avatar drawn, DOM hero art hidden', pg.evaluate("gl3d.stats.avatar3d===true && getComputedStyle(document.querySelector('.hero3d')).opacity==='0'"), pg.evaluate("[gl3d.stats.avatar3d, gl3d.stats.sprites]"))
        dirs = {}
        for rel in (0, 90, 180, -90, 45):
            pg.evaluate(f"geo.walk=true; geo.moveHeading=geo.bearing*-1+{rel}; geo.movedAt=performance.now(); applyCamera()")
            pg.evaluate("geo.moveHeading=(-geo.bearing+%d+360)%%360" % rel)
            time.sleep(0.5); pg.evaluate("geo.movedAt=performance.now(); applyCamera()"); time.sleep(0.25)
            dirs[rel] = pg.evaluate("__lcMapSprites.stats.avatar")
        ok('avatar: walk clip while moving, 8-direction facing (views front/34/back; away=N, toward=S, sides 34 mirrored E/W)', dirs[0]['clip'] == 'walk' and dirs[0]['dir'] == 'N' and dirs[180]['dir'] == 'S' and {dirs[90]['dir'], dirs[-90]['dir']} == {'E', 'W'} and dirs[45]['dir'] in ('N', 'NE', 'NW', 'E', 'W'), dirs)
        pg.evaluate("geo.walk=false; geo.keys={}; geo.movedAt=0"); time.sleep(1.2); pg.evaluate("applyCamera()"); time.sleep(0.3)
        ok('avatar: idle when not moving', pg.evaluate("__lcMapSprites.stats.avatar.clip") == 'idle', pg.evaluate("__lcMapSprites.stats.avatar"))
        # haunt: mimic sprite
        pg.evaluate("LifeCraftMap._hauntCd&&0; (()=>{const H=__lcHaunt; H.lastBig=-1e12; H.lastAny=-1e12; H.lastType={};})()")
        hr = pg.evaluate("LifeCraftMap.debugHaunt('mimic')")
        try: pg.wait_for_function("__lcHaunt.live.some(e=>e.type==='mimic' && e.root && (e.root.userData.sprite||e.root.children.some(c=>c.userData&&c.userData.sprite)))", timeout=20000, polling=300)
        except Exception: pass
        ok('haunt: mimic uses chests/mimic sprite', pg.evaluate("__lcHaunt.live.some(e=>e.type==='mimic' && e.root && (e.root.userData.sprite||e.root.children.some(c=>c.userData&&c.userData.sprite)))"), hr)
        pg.evaluate("applyCamera()"); time.sleep(1.5); pg.wait_for_function(STREETS, timeout=30000, polling=300)
        pg.screenshot(path=str(SHOTS / 'sprites-city-lee_ridge.png'))
        hr2 = pg.evaluate("(()=>{const H=__lcHaunt; H.lastBig=-1e12; H.lastAny=-1e12; H.lastType={}; return LifeCraftMap.debugHaunt('sprint')})()")
        try: pg.wait_for_function("__lcHaunt.live.some(e=>e.type==='sprint' && (e.root.userData.sprite||e.root.children.some(c=>c.userData&&c.userData.sprite)))", timeout=15000, polling=200)
        except Exception: pass
        ok('haunt: shadow sprint uses haunts/shadow_runner', pg.evaluate("__lcHaunt.live.some(e=>e.type==='sprint' && (e.root.userData.sprite||e.root.children.some(c=>c.userData&&c.userData.sprite)))"), hr2)
        time.sleep(0.4); pg.screenshot(path=str(SHOTS / 'sprites-city-haunt-lee_ridge.png'))
        # battle stage: avatar hero + horde billboards + fx
        pg.evaluate("(()=>{const h=__testProps.hordes[0]; window.__st=LifeCraftMap.stageBattle({horde:h});})()")
        try: pg.wait_for_function("gl3d.stats.fx.sprites.hero===true && __lcFx.stage && __lcFx.stage.crs.every(c=>c.sprite)", timeout=20000, polling=300)  # horde sheets come through the r8 load queue now
        except Exception: pass
        pg.evaluate("__st.hit({crit:true})"); time.sleep(0.25)
        ok('battle stage: ArtBot avatar hero + horde billboards + hit_spark fx', pg.evaluate("gl3d.stats.fx.sprites.hero===true && __lcFx.stage.crs.every(c=>c.sprite)"), pg.evaluate("gl3d.stats.fx.sprites"))
        time.sleep(0.6); pg.screenshot(path=str(SHOTS / 'sprites-battle-lee_ridge.png'))
        pg.evaluate("LifeCraftMap.endStage()")
        # 3. memory: offscreen hordes release their billboards and the def is disposed by the sweep
        pg.evaluate("__testProps.hordes=[]"); time.sleep(1.0)
        d = pg.evaluate("(async()=>{const m=await import('./sprites25d.js'); const before=m.sprites.defs.size; m._sweepNow(); return {before, after:m.sprites.defs.size, disposed:m.sprites.disposed}})()")
        ok('memory: offscreen horde defs disposed by the sweep', d['disposed'] >= 1 and d['after'] < d['before'], d)
        # phone atlases (128 px) for hordes
        ph = pg.evaluate("""(async()=>{const m=await import('./sprites25d.js'); m.setPhone(true); const d=await m.spriteFor('hordes','ash_walkers/grunt'); m.setPhone(false);
          return d && {cell:d.meta.cell, url:d.sheet.maps.albedo.url}})()""")
        ok('phone: hordes load views/<v>/phone/ atlases (<=128 px cells)', ph and '/phone/' in ph['url'] and max(ph['cell']) <= 128, ph)
        errs = [e for e in g.errors if 'sprite' in str(e).lower() or 'texture' in str(e).lower()] if hasattr(g, 'errors') else []
        ok('no sprite/texture errors', not errs, errs)

def rural(port):
    s = SPOTS['rural_farm_road']
    with GeoGame(port, s['lat'], s['lng'], web_root=WEB) as g:
        pg = boot(g)
        # stand on the nearest gravel range/township road (survey grid; may be ~800 m away) so decals are in view
        rd = pg.evaluate("""(async()=>{const R=await import('./rural3d.js'), me=stand(), fs=R.prairie(me, realmFeatures()).filter(f=>f.gravel);
          let best=null; for (const f of fs) for (const [la,ln] of f.c) { const d=Math.hypot(la-me.lat,(ln-me.lng)*Math.cos(me.lat*Math.PI/180)); if(!best||d<best.d) best={d,lat:la,lng:ln,n:f.n}; }
          const real=realmFeatures().filter(f=>f.t==='r'&&f.gravel); for (const f of real) for (const [la,ln] of f.c) { const d=Math.hypot(la-me.lat,(ln-me.lng)*Math.cos(me.lat*Math.PI/180)); if(!best||d<best.d) best={d,lat:la,lng:ln,n:f.n||'osm gravel'}; }
          return best})()""")
        if rd:
            g.set_position(rd['lat'] + 0.00012, rd['lng'] + 0.00005); time.sleep(4); pg.evaluate(PROPS)
            pg.wait_for_function(STREETS, timeout=120000, polling=500)
        print('rural road', rd)
        try: pg.wait_for_function("gl3d.stats.sprites && gl3d.stats.sprites.props>=3", timeout=60000, polling=500)
        except Exception: pass
        st = pg.evaluate("({sp:gl3d.stats.sprites, rural:gl3d.stats.rural, prairie:gl3d.stats.prairie})")
        ok('rural: ArtBot props placed (elevator/barn/bins/pumpjack/fence/belt/hay)', (st['sp'] or {}).get('props', 0) >= 3, st)
        ok('rural: gravel road decals', (st['sp'] or {}).get('decals', 0) >= 5, st)
        try: pg.wait_for_function("gl3d.stats.fx.sprites.hordes>=1 && gl3d.stats.avatar3d", timeout=40000, polling=500)
        except Exception: pass
        H = "(()=>{const H=__lcHaunt; H.lastBig=-1e12; H.lastAny=-1e12; H.lastType={}; return LifeCraftMap.debugHaunt('%s')})()"
        r = pg.evaluate(H % 'lantern'); time.sleep(1.2)
        pg.wait_for_function(STREETS, timeout=30000, polling=300)
        pg.screenshot(path=str(SHOTS / 'sprites-rural-farm_road.png'))
        ok('rural: haunt (cursed lantern) live for the shot', bool(pg.evaluate("__lcHaunt.live.length")), r)
        pg.evaluate("geo.bearing=(geo.bearing+150)%360; applyCamera()"); time.sleep(1.5)
        pg.screenshot(path=str(SHOTS / 'sprites-rural-farm_road-2.png'))

with serve(WEB) as port:
    for fn in [city] + ([] if '--no-rural' in sys.argv else [rural]):
        try: fn(port)
        except Exception as e: ok(fn.__name__ + ' ran', False, repr(e)[:500])
print(f'SPRITES SUMMARY {P} / {P + F}')
sys.exit(1 if F else 0)
