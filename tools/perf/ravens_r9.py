"""Map Bot r9: raven v65 shoot. Follows one raven of the flock around a legendary chest (crop tracks the bird, EMA-smoothed)
through flight, banking, landing, perch idle / hop / caw and takeoff; also a flock-wide crop, an MP4 and close-up stills.
Run (through the guard): python3 tools/diag/e2e_guard.py <web> --out r9-ravens --suite tools/perf/ravens_r9.py -- [probe|full] [frames]
Out: /workspace/lifecraft/shots/round9-ravens-*.gif / .mp4 / .png (+ round9-ravens.json per-frame log)."""
import sys, json, time, io, subprocess
from pathlib import Path
sys.path.insert(0, '/workspace/lifecraft/tools/geo-harness')
import harness
from harness import GeoGame, serve, SPOTS, ROOT
from PIL import Image, ImageDraw
harness.FIXTURE_DIRS.insert(0, ROOT / 'fixtures/mapbot')
WEB = Path(__file__).resolve().parents[2]
SHOTS = Path('/workspace/lifecraft/shots'); SHOTS.mkdir(exist_ok=True)
MODE = sys.argv[1] if len(sys.argv) > 1 else 'probe'; NF = int(sys.argv[2]) if len(sys.argv) > 2 else (24 if MODE == 'probe' else 300)
ZOOM = float(sys.argv[3]) if len(sys.argv) > 3 else 20.2
P = F = 0
def ok(name, cond, info=''):
    global P, F
    if cond: P += 1; print('PASS', name)
    else: F += 1; print('FAIL', name, json.dumps(info, default=str)[:900])
PROPS = """(()=>{const me=stand(),k=1/111320,kl=1/(111320*Math.cos(me.lat*Math.PI/180));
  const at=(dx,dy)=>({lat:me.lat+dy*k,lng:me.lng+dx*kl});
  window.__testProps={chests:[{id:'rv-leg',rarity:'legendary',...at(6,11)}], caches:[], hordes:[], ravens:[]};
  LifeCraftMap.mapProps=()=>window.__testProps; setZoom(%s)})()""" % ZOOM
STREETS = "gl3d.full && gl3d.stats && (gl3d.stats.roads>=1 || gl3d.stats.prairie>0) && !geo.raf"
SAMPLE = """(async()=>{const m=await import('./realm3d.js'),R=m.api().R,T=m.api().THREE,C=__lcJuice.circ; if(!C||!C.flock) return null;
  const v=new T.Vector3(), W=innerWidth, H=innerHeight;
  const sp=(p)=>{v.set(p[0],p[1],p[2]);R.world.localToWorld(v);v.project(R.camera);return [(v.x+1)/2*W,(1-v.y)/2*H]};
  const birds=C.flock.birds.map(B=>{const c=B.b.clip, f=c?B.b.index()-c.start:-1, up=[B.pos[0],B.pos[1],B.pos[2]+0.6], a=sp(B.pos), b=sp(up);
    return {sx:a, ppm:Math.hypot(a[0]-b[0],a[1]-b[1])/0.6, vis:B.node.visible, mode:B.mode, clip:B.b.curAnim, f, rate:+(B.b.rate||1).toFixed(2), view:B.b.view, mir:B.b.isMirrored?B.b.isMirrored():null,
      roll:+(B.roll||0).toFixed(3), bank:+B.bank.toFixed(3), vz:+B.vz.toFixed(2), v:+B.v.toFixed(2), pos:B.pos.map(x=>+x.toFixed(3)), head:+B.head.toFixed(3), sc:[+B.b.mesh.scale.x.toFixed(3),+B.b.mesh.scale.z.toFixed(3)], mp:[+B.b.mesh.position.x.toFixed(3),+B.b.mesh.position.z.toFixed(3)], perch:B.perch&&B.perch.kind}});
  return {t:performance.now(), birds, calls:gl3d.stats.calls, tex:(window.__lcGLStats?__lcGLStats().texMB:null), perches:C.flock.perches.length, kinds:[...new Set(C.flock.perches.map(p=>p.kind))]};})()"""

def run(port):
    s = SPOTS['lee_ridge']
    with GeoGame(port, s['lat'], s['lng'], web_root=WEB, viewport=(540, 960)) as g:
        pg = g.page
        pg.goto(f'http://127.0.0.1:{port}/'); pg.wait_for_timeout(300)
        pg.fill('form.create input[name=name]', 'Ko'); pg.click('.class-card[data-id=Sorcerer]', force=True)
        pg.click('form.create button[type=submit]', force=True); pg.wait_for_timeout(300)
        pg.evaluate("state.toured=true;save();document.getElementById('modal').hidden=true;const k=document.getElementById('coach');if(k)k.hidden=true;sheetOpen(false)")
        pg.reload(); pg.wait_for_timeout(500)
        pg.evaluate("document.getElementById('modal').hidden=true;const k=document.getElementById('coach');if(k)k.hidden=true; if (typeof startGps==='function') startGps(); if (typeof HORDE_CONFIG!=='undefined') HORDE_CONFIG.triggerRange=-1")
        g.wait_data(120000)
        # bird 0: perches early and runs a fixed act list so one clip shows landing, idle, caw, hop, hop, takeoff
        pg.evaluate("import('./ravens3d.js').then(m=>{m.RCFG.perchAfter=[2.5,3.5];m.RCFG.perchFor=[9,10];m.RCFG.actPlan={0:['caw','hop','idle','hop','caw'],1:['hop','caw'],2:['caw','hop']}})")
        pg.evaluate(PROPS)
        pg.wait_for_function(STREETS + " && gl3d.stats.fx && gl3d.stats.fx.chests>=1", timeout=150000, polling=500)
        try: pg.wait_for_function("gl3d.stats.juice.live.circling>=1 && __lcJuice.circ.flock", timeout=60000, polling=400)
        except Exception: pass
        pg.evaluate("geo.bearing=0; applyCamera()"); time.sleep(1.0)
        s0 = pg.evaluate(SAMPLE)
        ok('raven v65 flock is flying', bool(s0 and s0['birds']), s0 or pg.evaluate("(async()=>{const s=await import('./sprites25d.js');const d=s.peek('ravens','raven_v65');return {d:d===null?'null':d?'ok':'undef', j:gl3d.stats.juice}})()"))
        if not s0: return
        print('perches:', s0['perches'], s0['kinds'], 'calls', s0['calls'], 'texMB', s0['tex'])
        STEP = 1000 / 12
        pg.evaluate("(()=>{const rn=performance.now.bind(performance); window.__vt=rn(); performance.now=()=>(window.__vt+=0.02);})()")
        follow, flock, log = [], [], []; fc = None; gc = None; t0 = time.time()
        best_perch = None
        while len(log) < NF and time.time() - t0 < 2400:
            pg.evaluate("new Promise(r=>{__vt+=%f; requestAnimationFrame(()=>requestAnimationFrame(()=>r()))})" % STEP)
            smp = pg.evaluate(SAMPLE)
            if not smp: break
            png = pg.screenshot(type='png', animations='allow'); im = Image.open(io.BytesIO(png)).convert('RGB'); W, H = im.size
            b0 = smp['birds'][0]; x, y = b0['sx']
            fc = [x, y] if fc is None else [fc[0] * 0.75 + x * 0.25, fc[1] * 0.75 + y * 0.25]
            cw, ch = 240, 180
            x0 = int(max(0, min(W - cw, fc[0] - cw / 2))); y0 = int(max(0, min(H - ch, fc[1] - ch / 2)))
            follow.append(im.crop((x0, y0, x0 + cw, y0 + ch)).resize((720, 540), Image.LANCZOS))
            pts = [b['sx'] for b in smp['birds'] if b['vis'] and 0 <= b['sx'][0] < W and 0 <= b['sx'][1] < H] or [[x, y]]
            mx, my = sum(p[0] for p in pts) / len(pts), sum(p[1] for p in pts) / len(pts)
            gc = [mx, my] if gc is None else [gc[0] * 0.85 + mx * 0.15, gc[1] * 0.85 + my * 0.15]
            gw, gh = 400, 300; gx = int(max(0, min(W - gw, gc[0] - gw / 2))); gy = int(max(0, min(H - gh, gc[1] - gh / 2)))
            flock.append(im.crop((gx, gy, gx + gw, gy + gh)).resize((640, 480), Image.LANCZOS))
            if b0['mode'] == 'perched' and (best_perch is None or b0['clip'] == 'perch_idle'): best_perch = (im.copy(), x, y, b0)
            log.append(smp)
            if MODE == 'probe' or len(log) % 30 == 0:
                print(len(log), 'b0', b0['mode'], b0['clip'], b0['f'], b0['view'], 'mir', b0['mir'], 'roll', b0['roll'], 'bank', b0['bank'], 'ppm %.0f' % b0['ppm'], 'calls', smp['calls'], 'real s', int(time.time() - t0), flush=True)
        pre = 'round9-ravens' if MODE == 'full' else 'round9-probe'
        d = [int(STEP)] * len(follow)
        follow[0].save(SHOTS / f'{pre}-follow.gif', save_all=True, append_images=follow[1:], duration=d, loop=0, optimize=True)
        flock[0].save(SHOTS / f'{pre}-flock.gif', save_all=True, append_images=flock[1:], duration=d, loop=0, optimize=True)
        fd = SHOTS / f'{pre}-frames'; fd.mkdir(exist_ok=True)
        for i, f in enumerate(follow): f.save(fd / f'{i:04d}.png')
        subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-framerate', '12', '-i', str(fd / '%04d.png'), '-vf', 'scale=1440:1080:flags=lanczos,format=yuv420p', '-c:v', 'libx264', '-crf', '17', '-r', '24', str(SHOTS / f'{pre}.mp4')], check=False)
        if best_perch:
            im, x, y, b = best_perch; c = im.crop((int(x - 70), int(y - 80), int(x + 70), int(y + 25))).resize((840, 630), Image.LANCZOS); c.save(SHOTS / f'{pre}-perched-closeup.png')
        (SHOTS / f'{pre}.json').write_text(json.dumps(log))
        modes = {b['mode'] for l in log for b in l['birds']}; clips = {b['clip'] for l in log for b in l['birds']}; views = {b['view'] for l in log for b in l['birds']}
        print('modes', sorted(modes), 'clips', sorted(clips), 'views', sorted(views))
        mx = max(l['calls'] for l in log); ok(f'draw calls with flock <= 60 ({mx})', mx <= 60, mx)
        ok('no page errors', not g.errors, g.errors[:5])
with serve(WEB) as port:
    try: run(port)
    except Exception as e: import traceback; traceback.print_exc(); ok('ravens ran', False, repr(e)[:500])
print(f'RAVENS9 SUMMARY {P} / {P + F}')
sys.exit(1 if F else 0)
