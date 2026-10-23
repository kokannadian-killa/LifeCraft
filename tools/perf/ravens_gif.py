"""Map Bot r8b: capture the raven flock around a legendary chest as a GIF for review + a per-frame flight log.
Run (through the guard): python3 tools/diag/e2e_guard.py <web> --out r8b-ravens --suite tools/perf/ravens_gif.py --retries 1
Out: /workspace/lifecraft/shots/round8b-ravens.gif (+ round8b-ravens-wide.gif, round8b-ravens.json)."""
import sys, json, time, io
from pathlib import Path
sys.path.insert(0, '/workspace/lifecraft/tools/geo-harness')
import harness
from harness import GeoGame, serve, SPOTS, ROOT
from PIL import Image
harness.FIXTURE_DIRS.insert(0, ROOT / 'fixtures/mapbot')
WEB = Path(__file__).resolve().parents[2]
SHOTS = Path('/workspace/lifecraft/shots'); SHOTS.mkdir(exist_ok=True)
P = F = 0
def ok(name, cond, info=''):
    global P, F
    if cond: P += 1; print('PASS', name)
    else: F += 1; print('FAIL', name, json.dumps(info, default=str)[:900])

PROPS = """(()=>{const me=stand(),k=1/111320,kl=1/(111320*Math.cos(me.lat*Math.PI/180));
  const at=(dx,dy)=>({lat:me.lat+dy*k,lng:me.lng+dx*kl});
  window.__testProps={chests:[{id:'rv-leg',rarity:'legendary',...at(7,13)}], caches:[], hordes:[], ravens:[]};
  LifeCraftMap.mapProps=()=>window.__testProps; setZoom(19.6)})()"""
STREETS = "gl3d.full && gl3d.stats && (gl3d.stats.roads>=1 || gl3d.stats.prairie>0) && !geo.raf"
SAMPLE = """(async()=>{const m=await import('./realm3d.js'),R=m.api().R,T=m.api().THREE,C=__lcJuice.circ; if(!C||!C.flock) return null;
  const v=new T.Vector3(), W=innerWidth, H=innerHeight, o=C.o; v.set(o.x,o.y,3.2); R.world.localToWorld(v); v.project(R.camera); const ccx=(v.x+1)/2*W, ccy=(1-v.y)/2*H;
  const sp=(p)=>{v.set(p[0],p[1],p[2]);R.world.localToWorld(v);v.project(R.camera);return [Math.round((v.x+1)/2*W),Math.round((1-v.y)/2*H)]};
  const birds=C.flock.birds.map(B=>({sx:sp(B.pos), vis:B.node.visible, mode:B.mode, clip:B.b.curAnim, rate:+(B.b.rate||1).toFixed(2), view:B.b.view, dir:B.b.dir, roll:+(B.roll||0).toFixed(2), bank:+B.bank.toFixed(2), vz:+B.vz.toFixed(2), v:+B.v.toFixed(2), z:+B.pos[2].toFixed(2), perch:B.perch&&B.perch.kind}));
  return {t:performance.now(), cx:ccx, cy:ccy, birds, calls:gl3d.stats.calls, perches:C.flock.perches.length, kinds:[...new Set(C.flock.perches.map(p=>p.kind))]};})()"""
CALLS = """(async()=>{const m=await import('./realm3d.js'),R=m.api().R,o={};R.scene.traverseVisible(x=>{if((x.isMesh||x.isPoints||x.isLine||x.isSprite)&&x.material){let p=x,n=x.name;while(!n&&p.parent){p=p.parent;n=p.name}const k=(x.isInstancedMesh?'inst:':x.isPoints?'pts:':'')+(n||x.type);o[k]=(o[k]||0)+1}});return o})()"""

def run(port):
    s = SPOTS['lee_ridge']
    with GeoGame(port, s['lat'], s['lng'], web_root=WEB) as g:
        pg = g.page
        pg.goto(f'http://127.0.0.1:{port}/'); pg.wait_for_timeout(300)
        pg.fill('form.create input[name=name]', 'Ko'); pg.click('.class-card[data-id=Sorcerer]', force=True)
        pg.click('form.create button[type=submit]', force=True); pg.wait_for_timeout(300)
        pg.evaluate("state.toured=true;save();document.getElementById('modal').hidden=true;const k=document.getElementById('coach');if(k)k.hidden=true;sheetOpen(false)")
        pg.reload(); pg.wait_for_timeout(500)
        pg.evaluate("document.getElementById('modal').hidden=true;const k=document.getElementById('coach');if(k)k.hidden=true; if (typeof startGps==='function') startGps(); if (typeof HORDE_CONFIG!=='undefined') HORDE_CONFIG.triggerRange=-1")
        g.wait_data(120000)
        # short perch timers so a 14 s clip shows a landing, perch idle / hop / caw and a takeoff
        pg.evaluate("import('./ravens3d.js').then(m=>{m.RCFG.perchAfter=[1.5,4];m.RCFG.perchFor=[3,5]})")
        pg.evaluate(PROPS)
        pg.wait_for_function(STREETS + " && gl3d.stats.fx && gl3d.stats.fx.chests>=1", timeout=150000, polling=500)
        try: pg.wait_for_function("gl3d.stats.juice.live.circling>=1 && __lcJuice.circ.flock", timeout=40000, polling=400)
        except Exception: pass
        pg.evaluate("geo.bearing=0; applyCamera()"); time.sleep(1.0)
        s0 = pg.evaluate(SAMPLE)
        if not s0:
            dbg = pg.evaluate("""(async()=>{const s=await import('./sprites25d.js'),C=__lcJuice.circ,F=__lcFx;return {circ:C?Object.keys(C):null, art:!!(C&&C.art), def:(()=>{const d=s.peek('ravens','raven');return d===null?'null':d?'ok':'undef'})(), chests:F?[...F.chests.values()].map(o=>[o.id,o.rarity,Math.round(o.x),Math.round(o.y)]):null, me:gl3d&&gl3d.stats&&gl3d.stats.juice}})()""")
            print('DEBUG', json.dumps(dbg)); print('errors', g.errors[:5])
        ok('raven flock is flying (ravens3d)', bool(s0 and s0['birds']), s0)
        if not s0: return
        print('perches near chest:', s0['perches'], s0['kinds']); print('draws by object:', json.dumps(pg.evaluate(CALLS)))
        frames, log, wide = [], [], []
        # stepped virtual clock (creeps 0.02 ms per read so time-sliced loops still exit): software GL renders this zoom at well under 1 fps, so freeze performance.now and advance
        # it 1/12 s per captured frame -> the GIF plays at true flight speed no matter how slow the box renders.
        STEP = 1000 / 12
        pg.evaluate("(()=>{const rn=performance.now.bind(performance); window.__vt=rn(); performance.now=()=>(window.__vt+=0.02);})()")
        t_real = time.time() + 1300
        while time.time() < t_real and len(frames) < 168:
            pg.evaluate("new Promise(r=>{__vt+=%f; requestAnimationFrame(()=>requestAnimationFrame(()=>r()))})" % STEP)
            smp = pg.evaluate(SAMPLE)
            if not smp: break
            png = pg.screenshot(type='png', animations='allow')
            im = Image.open(io.BytesIO(png)).convert('RGB'); W, H = im.size
            # crop follows the flock centroid (EMA-smoothed so the frame doesn't jitter), falls back to the chest
            pts = [b['sx'] for b in smp['birds'] if b['vis'] and 0 <= b['sx'][0] < W and 0 <= b['sx'][1] < H] or [[smp['cx'], smp['cy']]]
            mx_, my_ = sum(p[0] for p in pts) / len(pts), sum(p[1] for p in pts) / len(pts)
            fc = [mx_, my_] if not log else [fc[0] * 0.8 + mx_ * 0.2, fc[1] * 0.8 + my_ * 0.2]
            cx, cy = int(fc[0]), int(fc[1] + 30); cw, ch = min(380, W), min(285, H)
            x0 = max(0, min(W - cw, cx - cw // 2)); y0 = max(0, min(H - ch, cy - ch // 2 - 30))
            frames.append(im.crop((x0, y0, x0 + cw, y0 + ch)).resize((600, 450), Image.LANCZOS)); wide.append(im.resize((W // 2, H // 2)))
            log.append(smp)
            if len(frames) % 24 == 0: print('captured', len(frames), 'frames, real s', int(time.time() - t_real + 1300), flush=True)
        ts = [l['t'] for l in log]; durs = [int(STEP)] * len(ts)
        frames[0].save(SHOTS / 'round8b-ravens.gif', save_all=True, append_images=frames[1:], duration=durs, loop=0, optimize=True)
        wide[0].save(SHOTS / 'round8b-ravens-wide.gif', save_all=True, append_images=wide[1:], duration=durs, loop=0, optimize=True)
        (SHOTS / 'round8b-ravens.json').write_text(json.dumps(log, indent=0))
        modes = {b['mode'] for l in log for b in l['birds']}; clips = {b['clip'] for l in log for b in l['birds']}; views = {str(b['view']) + ('m' if False else '') for l in log for b in l['birds']}
        fps = len(log) / max(0.001, (ts[-1] - ts[0]) / 1000)
        print('frames', len(frames), 'capture fps %.1f' % fps, 'modes', modes, 'clips', clips, 'views', views)
        ok('flock uses several flight states (loop / toPerch / land / perched / takeoff)', len(modes) >= 3, sorted(modes))
        ok('flap and glide both used', any(c in clips for c in ('fly', 'flap')) and 'glide' in clips, sorted(clips))
        ok('banking: roll follows turns', max(abs(b['roll']) for l in log for b in l['birds']) > 0.08, None)
        mx = max(l['calls'] for l in log)
        ok(f'draw calls with flock <= 60 ({mx})', mx <= 60, mx)
        ok('no page errors', not g.errors, g.errors[:5])

with serve(WEB) as port:
    try: run(port)
    except Exception as e: ok('ravens ran', False, repr(e)[:500])
print(f'RAVENS SUMMARY {P} / {P + F}')
sys.exit(1 if F else 0)
