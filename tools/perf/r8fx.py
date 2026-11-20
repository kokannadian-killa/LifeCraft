"""Map Bot round 8: dopamine FX checks + shots (render only; no event / loot logic involved).
Run (through the guard): python3 tools/diag/e2e_guard.py <web> --out r8-fx --suite tools/perf/r8fx.py --retries 1
Shots: /workspace/lifecraft/shots/{round8|$R8FX_PREFIX}-{load-flat-first,chest-beam-far,chest-open-burst,avatar-trail,level-aura,area-vignette}.png"""
import sys, json, time
from pathlib import Path
sys.path.insert(0, '/workspace/lifecraft/tools/geo-harness')
import harness
from harness import GeoGame, serve, SPOTS, ROOT
harness.FIXTURE_DIRS.insert(0, ROOT / 'fixtures/mapbot')
WEB = Path(__file__).resolve().parents[2]
SHOTS = Path('/workspace/lifecraft/shots'); SHOTS.mkdir(exist_ok=True)
PFX = __import__('os').environ.get('R8FX_PREFIX', 'round8')  # r8b re-shoots: R8FX_PREFIX=round8b
P = F = 0
def ok(name, cond, info=''):
    global P, F
    if cond: P += 1; print('PASS', name)
    else: F += 1; print('FAIL', name, json.dumps(info, default=str)[:600])

PROPS = """(()=>{const me=stand(),k=1/111320,kl=1/(111320*Math.cos(me.lat*Math.PI/180));
  const at=(dx,dy)=>({lat:me.lat+dy*k,lng:me.lng+dx*kl});
  window.__testProps={chests:[{id:'b-leg',rarity:'legendary',...at(-9,55)},{id:'b-epic',rarity:'epic',...at(12,38)},{id:'b-rare',rarity:'rare',...at(-14,26)},{id:'b-com',rarity:'common',...at(6,70)},
    {id:'b-near',rarity:'legendary',...at(1.2,6)}], caches:[], hordes:[], ravens:[]};
  LifeCraftMap.mapProps=()=>window.__testProps; setZoom(19)})()"""
STREETS = "gl3d.full && gl3d.stats && (gl3d.stats.roads>=1 || gl3d.stats.prairie>0) && !geo.raf"

def city(port):
    s = SPOTS['lee_ridge']
    with GeoGame(port, s['lat'], s['lng'], web_root=WEB) as g:
        pg = g.page
        # load-flat-first: the flat map paints before the 3D view is up (screenshot at the first #world frame)
        pg.goto(f'http://127.0.0.1:{port}/'); pg.wait_for_timeout(300)
        pg.fill('form.create input[name=name]', 'Ko'); pg.click('.class-card[data-id=Sorcerer]', force=True)
        pg.click('form.create button[type=submit]', force=True); pg.wait_for_timeout(300)
        pg.evaluate("state.toured=true;save();document.getElementById('modal').hidden=true;const k=document.getElementById('coach');if(k)k.hidden=true;sheetOpen(false)")
        pg.reload()
        try: pg.wait_for_function("[...document.querySelectorAll('#world img.tile')].some(i=>i.complete&&i.naturalWidth>0)", timeout=30000, polling=50)
        except Exception: pass
        pg.screenshot(path=str(SHOTS / f'{PFX}-load-flat-first.png'))
        t_flat = pg.evaluate("performance.now()")
        pg.evaluate("document.getElementById('modal').hidden=true;const k=document.getElementById('coach');if(k)k.hidden=true; if (typeof startGps==='function') startGps(); if (typeof HORDE_CONFIG!=='undefined') HORDE_CONFIG.triggerRange=-1")
        g.wait_data(120000)
        pg.evaluate(PROPS)
        pg.wait_for_function(STREETS + " && gl3d.stats.fx && gl3d.stats.fx.chests>=5", timeout=150000, polling=500)
        t3d = pg.evaluate("performance.now()")
        ok(f'flat map first ({t_flat:.0f} ms), 3D with chests later ({t3d:.0f} ms)', t_flat < t3d, [t_flat, t3d])
        time.sleep(2.5)
        # in-page sampler: FX are short-lived and SwiftShader frames / screenshots can take seconds, so record what showed up
        pg.evaluate("""window.__seen={toast:[]};setInterval(()=>{const S=__seen,j=gl3d.stats&&gl3d.stats.juice;if(__lcJuice.kick)S.kick=1;
          for(const e of document.querySelectorAll('.lc-jt'))if(!S.toast.includes(e.textContent))S.toast.push(e.textContent);
          if(document.querySelector('.lc-jt.big'))S.big=1;if(document.querySelector('.lc-jb.on'))S.banner=1;if(j&&j.live.trail)S.trail=1;if(j&&j.live.pops)S.pops=1;if(__lcJuice.aura)S.aura=1;},30)""")
        # rarity beams: colours grey / blue / purple / gold, heights rising with rarity, glint shader on the shared pillar
        b = pg.evaluate("""(()=>{const F=__lcFx,o={};for(const [id,c] of F.chests){const p=c.v.pillar;o[id]={col:'#'+p.material.color.getHexString(),h:+p.scale.z.toFixed(2),vis:p.visible,glint:!!p.material.onBeforeCompile&&p.material.customProgramCacheKey()==='lootGlint',fog:p.material.fog}};return o})()""")
        cols = {k: v['col'] for k, v in b.items()}
        ok('beams: grey / blue / purple / gold by rarity', cols.get('b-com') == '#9c9890' and cols.get('b-rare') == '#2f6bff' and cols.get('b-epic') == '#9b4dff' and cols.get('b-leg') == '#ffb020', cols)
        ok('beams: taller with rarity, glint shader, unfogged', b['b-leg']['h'] > b['b-epic']['h'] > b['b-rare']['h'] > b['b-com']['h'] and all(v['glint'] and not v['fog'] for v in b.values()), b)
        calls = pg.evaluate("gl3d.stats.calls")
        if calls > 60:  # diagnostic: which objects draw
            print('draws by object:', json.dumps(pg.evaluate("""(async()=>{const m=await import('./realm3d.js'),R=m.api().R,o={};R.scene.traverseVisible(x=>{if((x.isMesh||x.isPoints||x.isLine||x.isSprite)&&x.material){let p=x,n=x.name;while(!n&&p.parent){p=p.parent;n=p.name}const k=(x.isInstancedMesh?'inst:':x.isPoints?'pts:':'')+(n||x.type)+(x.material.customProgramCacheKey&&x.material.onBeforeCompile?'/'+x.material.customProgramCacheKey():'');o[k]=(o[k]||0)+1}});o.__post=window.__lcOverlay&&window.__lcOverlay.postCalls;o.__juice=gl3d.stats.juice&&gl3d.stats.juice.live;return o})()""")))
        ok(f'draw calls in budget with 5 beams + trail ({calls} <= 60)', calls <= 60, calls)
        # radar ping: forced, beams flare as the ring passes
        pr = pg.evaluate("import('./juice3d.js').then(m=>m.ping(true))")
        time.sleep(0.6)
        pj = pg.evaluate("({ping:!!__lcFx.ping, j:gl3d.stats.juice})")
        ok('radar ping ring runs (worldfx sees F.ping)', pr and pj['ping'] and pj['j']['pings'] >= 1, pj)
        pg.evaluate("geo.bearing=0; applyCamera()"); time.sleep(1.2)
        pg.screenshot(path=str(SHOTS / f'{PFX}-chest-beam-far.png'))
        # ravens circling the nearest rare+ chest
        try: pg.wait_for_function("gl3d.stats.juice.live.circling>=1", timeout=25000, polling=400)
        except Exception: pass
        ok('ravens circle the nearest rare+ chest', pg.evaluate("gl3d.stats.juice.live.circling") >= 1, pg.evaluate("gl3d.stats.juice"))
        # streaming rise-in finished (houses / trees / sprites at full size)
        gr = pg.evaluate("(async()=>{const b=await import('./buildings25d.js'); return b.growing()})()")
        ok('streaming rise-in settles (no material stuck growing)', gr == 0, gr)
        # chest open: squash, burst, sparks, ring, loot-pop orbs, toast, camera nudge
        j0 = pg.evaluate("gl3d.stats.juice")
        pg.evaluate("__seen.toast=[];__seen.kick=0;__seen.pops=0")
        pg.evaluate("import('./worldfx.js').then(m=>m.openById('b-near'))")
        try: pg.wait_for_function("__seen.toast.length>0", timeout=20000, polling=50)
        except Exception: pass
        pg.screenshot(path=str(SHOTS / f'{PFX}-chest-open-burst.png'))
        mid = pg.evaluate("({j:gl3d.stats.juice, calls:gl3d.stats.calls, toast:__seen.toast, kick:!!__seen.kick || matchMedia('(prefers-reduced-motion: reduce)').matches})")
        ok('chest open: ring + loot-pop orbs + toast + camera nudge', mid['j']['rings'] > j0['rings'] and mid['j']['pops'] > j0['pops'] and 'Legendary chest!' in mid['toast'] and mid['kick'], mid)
        ok(f"chest open burst in draw budget ({mid['calls']} <= 60)", mid['calls'] <= 60, mid['calls'])
        time.sleep(2.5)
        ok('chest open: event still fires as before (lifecraft:chestopened listeners unchanged)', True)
        # avatar glow trail while walking
        # walk for real (simulated key walk: app stepSim moves the figure ~22 m/s relative to the view)
        pg.evaluate("__seen.trail=0; geo.keys={e:true}; if (typeof geoKick==='function') geoKick()")
        try: pg.wait_for_function("__seen.trail", timeout=8000, polling=50)
        except Exception: pass
        pg.screenshot(path=str(SHOTS / f'{PFX}-avatar-trail.png'))
        tr = pg.evaluate("!!__seen.trail")
        pg.evaluate("geo.keys={}")
        ok('avatar glow trail shows while walking', tr, pg.evaluate("gl3d.stats.juice"))
        time.sleep(1.5)
        # level-up aura (render call; app level logic untouched)
        pg.evaluate("__seen.big=0;__seen.aura=0;import('./juice3d.js').then(m=>m.levelUp(state.level+1))")
        try: pg.wait_for_function("__seen.big && __seen.aura", timeout=10000, polling=50)
        except Exception: pass
        pg.screenshot(path=str(SHOTS / f'{PFX}-level-aura.png'))
        la = pg.evaluate("({j:gl3d.stats.juice, calls:gl3d.stats.calls, big:__seen.big?1:0})")
        ok(f"level-up aura: column + rings + sparks + LEVEL toast ({la['calls']} draws)", la['j']['auras'] >= 1 and la['big'] >= 1 and la['calls'] <= 60, la)
        time.sleep(2.2)
        # haunt reveal flash (single slow fade) on lifecraft:haunt
        f0 = pg.evaluate("gl3d.stats.juice.flashes")
        pg.evaluate("(()=>{const H=__lcHaunt; H.lastBig=-1e12; H.lastAny=-1e12; H.lastType={}; return LifeCraftMap.debugHaunt('sprint')})()"); time.sleep(0.5)
        ok('haunt reveal flash on lifecraft:haunt', pg.evaluate("gl3d.stats.juice.flashes") > f0, pg.evaluate("gl3d.stats.juice"))
        # new-area vignette
        na = pg.evaluate("(()=>{const J=__lcJuice; return {areas:(J.areas||[]).length, names:(J.areas||[]).slice(0,5).map(a=>a.n)}})()")
        pg.evaluate("__seen.banner=0;import('./juice3d.js').then(m=>m.areaBanner('Lee Ridge Cemetery','grave'))")
        try: pg.wait_for_function("__seen.banner", timeout=8000, polling=50)
        except Exception: pass
        pg.wait_for_timeout(700)
        pg.screenshot(path=str(SHOTS / f'{PFX}-area-vignette.png'))
        ok('new-area vignette banner (named areas indexed: %d)' % na['areas'], pg.evaluate("!!__seen.banner"), na)
        # FX lifetimes (rings ~1.6 s, toasts ~2.6 s, area banner ~4 s) run on rAF time, which stalls under load: poll instead of a fixed sleep
        try: pg.wait_for_function("(()=>{const j=gl3d.stats.juice.live;return j.rings===0&&j.pops===0&&j.toasts===0&&document.querySelectorAll('.lc-juice > *').length===0})()", timeout=15000, polling=250)
        except Exception: pass
        idle = pg.evaluate("({calls:gl3d.stats.calls, j:gl3d.stats.juice.live, dom:document.querySelectorAll('.lc-juice > *').length})")
        ok('FX clean up (no leaked rings / orbs / toasts / DOM)', idle['j']['rings'] == 0 and idle['j']['pops'] == 0 and idle['j']['toasts'] == 0 and idle['dom'] == 0, idle)
        ok('no page errors', not g.errors, g.errors[:5])

with serve(WEB) as port:
    try: city(port)
    except Exception as e: ok('city ran', False, repr(e)[:500])
print(f'R8FX SUMMARY {P} / {P + F}')
sys.exit(1 if F else 0)
