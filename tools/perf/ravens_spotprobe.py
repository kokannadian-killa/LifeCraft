"""Map Bot r9: short probe for the raven shoot spot (no frames). Loads the r9 Lee Ridge Rd scene once, then for every perch
within 60 m of the player (flock list + perchesNear) projects its landed contact point with the REAL map camera for a grid of
player (camera) shifts d (the map camera follows the player, so a shift d moves every point by -d in camera terms) at a few
zooms, and ranks (shift, zoom, perch) within 28 m of the (shifted) player by |ndc| of the perch (y weighted 0.8) + 0.02 / m of
shift + 0.01 / m of distance + 0.3 for a non-tree (branch perches show the feet; roofs hide them); the unshifted top picks
also get the pixel visibility probe. Prints the ranking and a lat / lng for the best spot (feed it to ravens_r9.py via
RAVENS_SPOT=lat,lng and the chest via argv[4]).
Run: python3 tools/diag/e2e_guard.py <web> --out r9-spotprobe --suite tools/perf/ravens_spotprobe.py"""
import sys, json, time, math
sys.argv = [sys.argv[0], 'probe', '1']
from pathlib import Path
import importlib.util
spec = importlib.util.spec_from_file_location('r9', str(Path(__file__).with_name('ravens_r9.py')))
src = Path(__file__).with_name('ravens_r9.py').read_text().split('\nwith serve(WEB) as port:')[0]
G = {'__file__': str(Path(__file__).with_name('ravens_r9.py')), '__name__': 'r9mod'}; exec(compile(src, 'ravens_r9.py', 'exec'), G)
GeoGame, serve, SPOTS, WEB = G['GeoGame'], G['serve'], G['SPOTS'], G['WEB']
ANALYSE = """(async (zooms)=>{const m=await import('./realm3d.js'),R=m.api().R,T=m.api().THREE,rv=await import('./ravens3d.js'),C=__lcJuice.circ;
 const F=C.flock, par=F.birds[0].node.parent; const me=R.me, out=[];
 const per=[...F.perches.map(p=>({p,src:'flock'})), ...rv.perchesNear(R,me[0],me[1],60).filter(p=>!F.perches.some(q=>Math.hypot(q.x-p.x,q.y-p.y)<0.5)).map(p=>({p,src:'near'}))];
 for(const z of zooms){ setZoom(z); await new Promise(r=>setTimeout(r,1500)); par.updateMatrixWorld(true); R.camera.updateMatrixWorld(true);
   const cw=par.worldToLocal(R.camera.getWorldPosition(new T.Vector3()));
   for(const {p,src} of per){ const q=rv.perchContact(p,cw);
     for(let dx=-16;dx<=16;dx+=4) for(let dy=-16;dy<=16;dy+=4){ const n=par.localToWorld(new T.Vector3(q[0]-dx,q[1]-dy,q[2])).project(R.camera);
       const hd=Math.hypot(q[0]-dx-me[0],q[1]-dy-me[1]); if(hd>28) continue; // the bird must stay big enough on a phone (r9 full: ppm 38 at ~25 m)
       if(!(n.z<1)||!isFinite(n.x)||Math.abs(n.x)>0.9||Math.abs(n.y)>0.85) continue; out.push([z,dx,dy,p.kind,src,+p.x.toFixed(1),+p.y.toFixed(1),+(+p.z||0).toFixed(1),+n.x.toFixed(2),+n.y.toFixed(2),+(Math.hypot(n.x,n.y*0.8)+0.02*Math.hypot(dx,dy)+(p.kind==='tree'?0:0.3)+hd/100).toFixed(3),+hd.toFixed(1)]); } } }
 out.sort((a,b)=>a[10]-b[10]); return {me:[...me].map(v=>+(+v).toFixed(2)), centre:[F.centre.x,F.centre.y], n:per.length, kinds:[...new Set(per.map(x=>x.p.kind))], top:out.slice(0,40)};})"""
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
        pg.evaluate(G['PROPS'])
        pg.wait_for_function(G['STREETS'] + " && gl3d.stats.fx && gl3d.stats.fx.chests>=1", timeout=150000, polling=500)
        pg.wait_for_function("gl3d.stats.juice.live.circling>=1 && __lcJuice.circ.flock", timeout=60000, polling=400)
        pg.evaluate("geo.bearing=0; applyCamera()"); time.sleep(1.0)
        r = pg.evaluate(ANALYSE, [20.2, 19.6, 20.8])
        print('SPOTPROBE', json.dumps({k: r[k] for k in ('me', 'centre', 'n', 'kinds')}))
        for t in r['top'][:30]: print('SPOT', t)
        # chest offset (east, north m) in the PROPS frame -> local metres: calibrates the local axes for the lat / lng of a shift
        b = r['top'][0]; k = 1 / 111320; kl = 1 / (111320 * math.cos(math.radians(s['lat'])))
        ce = [r['centre'][0] - r['me'][0], r['centre'][1] - r['me'][1]]; chest = [float(v) for v in G['CHEST'].split(',')]
        sx = 1 if (ce[0] * chest[0] >= 0) else -1; sy = 1 if (ce[1] * chest[1] >= 0) else -1
        print('axes local->(east,north) signs', sx, sy, 'chest local', ce, 'props', chest)
        print('BEST zoom', b[0], 'shift local', b[1], b[2], 'lat,lng', round(s['lat'] + sy * b[2] * k, 7), round(s['lng'] + sx * b[1] * kl, 7), 'perch', b[3:8], 'ndc', b[8:10])
        G['ok']('spot probe ran', bool(r['top']), r)
with serve(WEB) as port:
    try: run(port)
    except Exception as e: import traceback; traceback.print_exc(); G['ok']('spotprobe ran', False, repr(e)[:500])
print(f"SPOTPROBE SUMMARY {G['P']} / {G['P'] + G['F']}")
