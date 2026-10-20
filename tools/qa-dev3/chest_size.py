"""Chest on-map size vs nearest building, Pixel 7, Lee Ridge (top-down z16/z17 + third-person z19.5). Local qa tree."""
import json, os, sys, time
sys.path.insert(0, str(__import__('pathlib').Path(__file__).resolve().parent))
from localsess import local
from pathlib import Path
SHOT = Path('/workspace/lifecraft/qa/qa-shots/chest-size'); SHOT.mkdir(parents=True, exist_ok=True)
LEE = (53.46739, -113.44159)
out = []
def note(k, **d):
    row = {'what': k, **d}; out.append(row); print(json.dumps(row)[:600], flush=True); json.dump(out, open(SHOT / f'measure-{os.getpid()}.json', 'w'), indent=1)
MEASURE = r"""() => {
  const F = window.__lcFx; if (!F || !F.R || !F.s) return {err: 'no realm'};
  const R = F.R, v = R.camera.position.clone(), W = F.s.W, H = F.s.H;
  R.world.updateMatrixWorld(true);
  const sc = (x, y, z) => { v.set(x, y, z).applyMatrix4(R.world.matrix).project(R.camera); if (v.z > 1 || v.z < -1) return null; return [(v.x + 1) / 2 * W, (1 - v.y) / 2 * H]; };
  const me = R.camW ? null : null;
  // perpendicular to camera at a point, for widths
  const cam = R.camW || [0, 0];
  const box = (x, y, w, h) => { const a = Math.atan2(cam[1] - y, cam[0] - x) + Math.PI / 2, dx = Math.cos(a) * w / 2, dy = Math.sin(a) * w / 2;
    const b = sc(x, y, 0), t = sc(x, y, h), l = sc(x - dx, y - dy, 0), r = sc(x + dx, y + dy, 0);
    if (!b || !t || !l || !r) return null; return { base: b.map(Math.round), hPx: +Math.hypot(t[0] - b[0], t[1] - b[1]).toFixed(1), wPx: +Math.hypot(r[0] - l[0], r[1] - l[1]).toFixed(1) }; };
  const on = (p) => p && p.base[0] > 0 && p.base[0] < W && p.base[1] > 0 && p.base[1] < H;
  const chests = [];
  for (const o of F.chests.values()) {
    const sp = o.sp, def = sp && (sp.def || sp.d || null); if (!chests.length) chests.keys = Object.keys(o).join(',') + ' | sp:' + (sp ? Object.keys(sp).join(',') : 'none'); const hM = def ? (o.rarity === 'epic' || o.rarity === 'legendary' ? 1.2 : 1.1) : null; // worldfx buildChest 'want'
    // sprite frame: cell aspect
    const cell = def && def.meta && def.meta.cell; const wM = cell && hM ? hM * cell[0] / cell[1] : 1;
    const p = box(o.x, o.y, wM, hM || 1.1); if (!on(p)) continue;
    chests.push({ id: o.id, rarity: o.rarity, x: +o.x.toFixed(1), y: +o.y.toFixed(1), frameH_m: hM && +hM.toFixed(2), frameW_m: +wM.toFixed(2), cell, art: def && def.dir, ...p, dist: +Math.hypot(o.x - cam[0], o.y - cam[1]).toFixed(1) });
  }
  const g = []; R.world.traverse((n) => { if (n.name === 'buildings25d' && n.userData.items) g.push(n); });
  const bl = [];
  for (const grp of g) for (const it of grp.userData.items) {
    const sh = (it.def.views && it.def.views.front) || it.def.sheet || { meta: it.def.meta }; const m = sh.meta || {}; const c = m.cell || [256, 256], mpp = m.m_per_px || 0.05;
    const Wm = c[0] * mpp * it.sx, Hm = c[1] * mpp * it.sy; const p = box(it.x, it.y, Wm, Hm); if (!on(p)) continue;
    bl.push({ name: it.name, type: it.type, x: +it.x.toFixed(1), y: +it.y.toFixed(1), frameW_m: +Wm.toFixed(1), frameH_m: +Hm.toFixed(1), cell: c, sx: +it.sx.toFixed(2), sy: +it.sy.toFixed(2), dir: it.def.dir, ...p });
  }
  return { keys: chests.keys, W, H, zoom: world.zoom, third: !!geo.third, u: F.s.u, chests, buildings: bl, nChests: F.chests.size };
}"""
TD = r"""() => {
  const W = innerWidth, H = innerHeight, ctr = (r) => [(r.left + r.right) / 2, (r.top + r.bottom) / 2];
  const ch = [...document.querySelectorAll('#world .field-cache')].filter((n) => !n.hidden && n.offsetParent !== null).map((n) => { const img = n.querySelector('img'), r = (img || n).getBoundingClientRect();
    return { cls: n.className, label: (n.querySelector('small') || {}).innerText || '', src: img && img.getAttribute('src'), nat: img && [img.naturalWidth, img.naturalHeight], rect: [r.left, r.top, r.width, r.height].map((v) => +v.toFixed(1)), c: ctr(r) }; })
    .filter((c) => c.c[0] > 0 && c.c[0] < W && c.c[1] > 0 && c.c[1] < H);
  const me = ctr((document.querySelector('#world [data-pin]') || document.body).getBoundingClientRect());
  ch.forEach((c) => c.dMe = Math.hypot(c.c[0] - me[0], c.c[1] - me[1]));
  ch.sort((a, b) => a.dMe - b.dMe);
  const bs = [...document.querySelectorAll('#world .rbs path:not(.rb-shadow), #world .rbs polygon')].map((n) => { const r = n.getBoundingClientRect(); return { cls: n.getAttribute('class'), rect: [r.left, r.top, r.width, r.height].map((v) => +v.toFixed(1)), c: ctr(r) }; }).filter((b) => b.rect[2] > 1 && b.rect[2] < 200);
  const pairs = ch.slice(0, 5).map((c) => { let best = null; for (const b of bs) { const d = Math.hypot(b.c[0] - c.c[0], b.c[1] - c.c[1]); if (!best || d < best.d) best = { d: +d.toFixed(1), b }; } return { chest: c, near: best }; });
  const cs = document.querySelector('#world .field-cache img'), u = getComputedStyle(document.getElementById('world')).getPropertyValue('--u');
  return { zoom: world.zoom, third: !!geo.third, u, mpp: typeof realmMpp === 'function' ? realmMpp() : null, nChests: ch.length, nB: bs.length, pairs };
}"""
def pair(m):
    if not m.get('chests') or not m.get('buildings'): return None
    best = None
    for c in m['chests']:
        for b in m['buildings']:
            d = ((c['x'] - b['x'])**2 + (c['y'] - b['y'])**2) ** .5
            if best is None or d < best[0]: best = (d, c, b)
    return best
with local('chestsz') as s:
    p = s.page
    s.ev("HORDE_CONFIG.triggerRange=-1")
    s.ev("""(ll)=>{geo.gps={lat:ll[0],lng:ll[1],acc:5}; HERE.lat=ll[0]; HERE.lng=ll[1]; geo.pos={lat:ll[0],lng:ll[1]}; world.follow=true; geoKick(); paintWorld()}""", list(LEE))
    p.wait_for_timeout(4000)
    try: p.wait_for_function("window.__lcFx && __lcFx.R && __lcFx.s && __lcFx.chests.size > 0", timeout=15000, polling=500)
    except Exception as e: note('fx-wait', err=str(e)[:120])
    for tag, z in [('topdown-z16', 16), ('topdown-z17', 17)]:
        s.ev(f'setZoom({z})'); p.wait_for_timeout(4000)
        m = s.ev(TD); g = s.ev(MEASURE); pr = pair(g)
        note(tag, full=s.ev('gl3d.full'), dom=m, gl={k: g.get(k) for k in ('zoom', 'u', 'nChests', 'err', 'keys')}, glChests=(g.get('chests') or [])[:4], pair=pr and {'gap_m': round(pr[0], 1), 'chest': pr[1], 'building': pr[2]})
        p.screenshot(path=str(SHOT / f'{tag}.png'))
    # third person: stand ~10 m south of the nearest chest, camera facing north
    ch = s.ev("(()=>{const me=stand(); return (LifeCraftMap.mapProps().chests||[]).map(c=>({...c,d:meters(me,c)})).sort((a,b)=>a.d-b.d).slice(0,6)})()")
    note('chests-near', list=ch)
    s.ev('setZoom(19.5)')
    try: p.wait_for_function("gl3d.stats && gl3d.stats.avatar3d", timeout=90000, polling=500)
    except Exception as e: note('3d-wait', err=str(e)[:120])
    got = 0
    for i, c in enumerate(ch):
        for back in (9,):
            lat = c['lat'] - back / 111320.0; lng = c['lng'] + 2.2 / (111320.0 * 0.5955)
            s.ev("""(ll)=>{geo.gps={lat:ll[0],lng:ll[1],acc:5}; HERE.lat=ll[0]; HERE.lng=ll[1]; geo.pos={lat:ll[0],lng:ll[1]}; world.follow=true; geo.manualBearing=0; geo.bearing=0; geoKick(); paintWorld()}""", [lat, lng])
            p.wait_for_timeout(6000)
            m = s.ev(MEASURE); pr = pair(m)
            note(f'third-{i}-{back}m', zoom=m.get('zoom'), third=m.get('third'), u=m.get('u'), nOn=len(m.get('chests') or []), nB=len(m.get('buildings') or []), err=m.get('err'),
                 pair=pr and {'gap_m': round(pr[0], 1), 'chest': pr[1], 'building': pr[2]}, chests=(m.get('chests') or [])[:4], buildings=sorted(m.get('buildings') or [], key=lambda b: b['hPx'])[-3:])
            if pr and pr[0] < 40:
                p.screenshot(path=str(SHOT / f'third-{i}-{back}m.png')); got += 1; break
        if got >= 2 or i >= 3: break
    # top-down again next to the same chest for a like-for-like top-down number
    s.ev('setZoom(17)'); p.wait_for_timeout(4000); m = s.ev(TD); g = s.ev(MEASURE); pr = pair(g); note('topdown-z17-atchest', dom=m, glChests=(g.get('chests') or [])[:4], pair=pr and {'gap_m': round(pr[0], 1), 'chest': pr[1], 'building': pr[2]}); p.screenshot(path=str(SHOT / 'topdown-z17-atchest.png'))
json.dump(out, open(SHOT / f'measure-{os.getpid()}.json', 'w'), indent=1)
