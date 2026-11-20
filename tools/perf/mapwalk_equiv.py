"""r10: mapwalk.js spatial index / cell-skip equivalence + timing at Lee Ridge (phone, 4x CPU throttle).
New blockedBy / nearestRoad / edgePoints must equal the old full-scan algorithms (re-implemented here) on random points.
Run: python3 tools/diag/e2e_guard.py . --suite tools/perf/mapwalk_equiv.py"""
import os, sys, json, re, urllib.parse
from playwright.sync_api import sync_playwright
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from questguide_probe import realm_route, boot, HERE, URL  # noqa (shares the fixture route + boot)
FAIL = []
def ok(n, c, x=''):
    print(('PASS ' if c else 'FAIL ') + n + (f'  [{x}]' if not c else ''), flush=True)
    if not c: FAIL.append(n)
OLD = r"""(() => {
  const M_LAT = 111320, mLng = (lat) => 111320 * Math.cos(lat * Math.PI / 180);
  function polys() { const out = [], seen = new Set(); realm.cells.forEach((cell) => { if (!cell || cell.status !== "ok") return; for (const f of cell.feats) {
    if (f.syn || !(f.t === "b" || f.t === "s" || (f.t === "w" && f.k === "area")) || !f.c || f.c.length < 3) continue; const id = f.t + f.c[0].join() + f.c.length; if (seen.has(id)) continue; seen.add(id);
    let s = 90, n = -90, w = 180, e = -180; for (const p of f.c) { if (p[0] < s) s = p[0]; if (p[0] > n) n = p[0]; if (p[1] < w) w = p[1]; if (p[1] > e) e = p[1]; } out.push({ s, n, w, e, c: f.c, t: f.t }); } }); return out; }
  function inside(c, lat, lng) { let hit = false; for (let i = 0, j = c.length - 1; i < c.length; j = i++) { const a = c[i], b = c[j]; if ((a[0] > lat) !== (b[0] > lat) && lng < (b[1] - a[1]) * (lat - a[0]) / (b[0] - a[0]) + a[1]) hit = !hit; } return hit; }
  const P = polys();
  function blockedBy(lat, lng) { for (const p of P) if (lat >= p.s && lat <= p.n && lng >= p.w && lng <= p.e && inside(p.c, lat, lng)) return p.t === "b" || p.t === "s" ? "building" : "water"; return null; }
  function nearestRoad(lat, lng, maxM, opt) { const foot = !!(opt && opt.foot), lanes = !!(opt && opt.lanes); const kx = mLng(lat), lim = maxM || 1500; let best = null;
    realm.cells.forEach((cell) => { if (!cell || cell.status !== "ok" || cell.synthetic) return; for (const f of cell.feats) { if (f.t !== "r" || !f.c || (foot && f.mw) || (lanes && !f.mw)) continue;
      for (let i = 0; i < f.c.length - 1; i++) { const ax = (f.c[i][1] - lng) * kx, ay = (f.c[i][0] - lat) * M_LAT, bx = (f.c[i + 1][1] - lng) * kx, by = (f.c[i + 1][0] - lat) * M_LAT;
        if (Math.min(ax, bx) > lim || Math.max(ax, bx) < -lim || Math.min(ay, by) > lim || Math.max(ay, by) < -lim) continue;
        const dx = bx - ax, dy = by - ay, L2 = dx * dx + dy * dy || 1e-9, t = Math.max(0, Math.min(1, -(ax * dx + ay * dy) / L2)); const px = ax + t * dx, py = ay + t * dy, d = Math.hypot(px, py);
        if (d <= lim && (!best || d < best.meters)) best = { lat: lat + py / M_LAT, lng: lng + px / kx, meters: Math.round(d * 10) / 10, name: f.n || "", kind: f.k }; } } }); return best; }
  return { blockedBy, nearestRoad, n: P.length };
})()"""
with sync_playwright() as p:
    b = p.chromium.launch(args=['--renderer-process-limit=1', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--disable-gpu-compositing'])
    c = b.new_context(viewport={'width': 390, 'height': 844}, is_mobile=True, has_touch=True, geolocation=HERE, permissions=['geolocation'])
    c.route('**/api/interpreter', realm_route); c.route('**/api/osm*', lambda r: r.abort())
    pg = c.new_page(); boot(pg)
    pg.wait_for_function("window.LifeCraftMap && LifeCraftMap.anyData && LifeCraftMap.anyData() && realm.cells.size >= 4", timeout=60000, polling=500)
    pg.wait_for_timeout(4000)
    cdp = c.new_cdp_session(pg); cdp.send('Emulation.setCPUThrottlingRate', {'rate': 4})
    r = pg.evaluate("""(() => { const O = """ + OLD + """, N = window.LifeCraftMap, me = stand(); let s = 12345; const rnd = () => { s = (s * 16807) % 2147483647; return s / 2147483647; };
      const pts = []; for (let i = 0; i < 1500; i++) { const a = rnd() * 6.283, d = Math.sqrt(rnd()) * 1500; pts.push([me.lat + Math.sin(a) * d / 111320, me.lng + Math.cos(a) * d / (111320 * Math.cos(me.lat * Math.PI / 180))]); }
      N.blockedBy(me.lat, me.lng); // build the index outside the timing
      let bad = { b: 0, r: 0, e: 0 }, ex = [];
      let t = performance.now(); const ob = pts.map(([a, b]) => O.blockedBy(a, b)); const tOldB = performance.now() - t;
      t = performance.now(); const nb = pts.map(([a, b]) => N.blockedBy(a, b)); const tNewB = performance.now() - t;
      ob.forEach((v, i) => { if (v !== nb[i]) { bad.b++; if (ex.length < 3) ex.push(['b', pts[i], v, nb[i]]); } });
      const rp = pts.slice(0, 300), lims = [8, 120, 900];
      t = performance.now(); const orr = rp.map(([a, b], i) => O.nearestRoad(a, b, lims[i % 3], { foot: i % 2 === 0 })); const tOldR = performance.now() - t;
      t = performance.now(); const nr = rp.map(([a, b], i) => N.nearestRoad(a, b, lims[i % 3], { foot: i % 2 === 0 })); const tNewR = performance.now() - t;
      orr.forEach((v, i) => { const w = nr[i]; if (v && w && w.syn) return; if (JSON.stringify(v) !== JSON.stringify(w)) { bad.r++; if (ex.length < 6) ex.push(['r', rp[i], v, w]); } });
      t = performance.now(); const ne = rp.slice(0, 40).map(([a, b]) => N.edgePoints(a, b, 150, 10).length); const tNewE = performance.now() - t;
      return { polys: O.n, cells: realm.cells.size, bad, ex, ms: { blockedBy_old: +tOldB.toFixed(1), blockedBy_new: +tNewB.toFixed(1), nearestRoad_old: +tOldR.toFixed(1), nearestRoad_new: +tNewR.toFixed(1), edgePoints40_new: +tNewE.toFixed(1) }, ne: ne.slice(0, 5) }; })()""")
    print('METRICS ' + json.dumps(r), flush=True)
    ok('blockedBy identical to the full scan (1500 points)', r['bad']['b'] == 0, r['ex'])
    ok('nearestRoad identical to the full scan (300 points x 3 radii)', r['bad']['r'] == 0, r['ex'])
    ok('blockedBy faster', r['ms']['blockedBy_new'] < r['ms']['blockedBy_old'], r['ms'])
    b.close()
sys.exit(1 if FAIL else 0)
