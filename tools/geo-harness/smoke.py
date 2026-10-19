"""Smoke + density test per spot.
Checks LifeCraftMap.dataReady (waits up to 90 s), randomWalkablePoint within 650 m; screenshot 2 s after dataReady to shots/<spot>.png.
Density metrics (650 m disc): walkable ways (highway features), road metres, walkable-area estimate (40 m grid points that are
isWalkable AND within 30 m of a road/path), spawns = non-null randomWalkablePoint(pos, 50, 600) out of 20, and how many of those
land within 30 m of a road/path. Spots below 70% of Lee Ridge on ways, area or road-side spawns are flagged.
Run: .venv/bin/python tools/geo-harness/smoke.py [web_root] [spot ...] [--only-prefix=rural_]  -> also writes shots/smoke-results.json"""
import json, math, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from harness import GeoGame, serve, SPOTS, ROOT, meters, cell_of, fixture_body
from playwright.sync_api import sync_playwright

args = sys.argv[1:]
web = Path(args[0]) if args and Path(args[0]).is_dir() else ROOT / 'web'
pref = next((a.split('=', 1)[1] for a in args if a.startswith('--only-prefix=')), None)
names = [a for a in args if a in SPOTS] or [n for n in SPOTS if not pref or n.startswith(pref)]
if 'lee_ridge' not in names: names.insert(0, 'lee_ridge')
(ROOT / 'shots').mkdir(exist_ok=True)
METRICS = r"""(c) => { const R = 650, M = 111320, kx = M * Math.cos(c.lat * Math.PI / 180), seen = new Set(); let ways = 0, roadM = 0;
  realm.cells.forEach((cell) => { if (!cell || cell.status !== 'ok' || cell.synthetic) return; for (const f of cell.feats) { if (f.t !== 'r' || !f.c) continue;
    const key = f.c[0] + '|' + f.c[f.c.length - 1]; let inside = false;
    for (let i = 0; i < f.c.length; i++) { const x = (f.c[i][1] - c.lng) * kx, y = (f.c[i][0] - c.lat) * M; if (Math.hypot(x, y) <= R) { inside = true; if (i) { const px = (f.c[i-1][1] - c.lng) * kx, py = (f.c[i-1][0] - c.lat) * M; roadM += Math.hypot(x - px, y - py); } } }
    if (inside && !seen.has(key)) { seen.add(key); ways++; } } });
  let tot = 0, walk = 0; const G = 40;
  for (let x = -R; x <= R; x += G) for (let y = -R; y <= R; y += G) { if (Math.hypot(x, y) > R) continue; tot++;
    const la = c.lat + y / M, lo = c.lng + x / kx; if (LifeCraftMap.isWalkable(la, lo) && LifeCraftMap.nearestRoad(la, lo, 30)) walk++; }
  const pts = Array.from({ length: 20 }, () => LifeCraftMap.randomWalkablePoint(c, 50, 600));
  const ok = pts.filter(Boolean), road = ok.filter((p) => LifeCraftMap.nearestRoad(p.lat, p.lng, 30));
  const far = Math.max(0, ...ok.map((p) => Math.hypot((p.lng - c.lng) * kx, (p.lat - c.lat) * M)));
  const cov = LifeCraftMap.coverage ? LifeCraftMap.coverage() : null;
  return { ways, road_m: Math.round(roadM), area_ha: Math.round(walk / tot * Math.PI * R * R / 1e4 * 10) / 10, spawns: ok.length, spawns_road: road.length, max_m: Math.round(far),
           coverage: cov && { need: cov.need, real: cov.real, synthetic: cov.synthetic, loading: cov.loading }, source: realm.source }; }"""
results = []
with serve(web) as port, sync_playwright() as pw:
    browser = pw.chromium.launch(args=['--js-flags=--max-old-space-size=512'])
    print(f'serving {web} on 127.0.0.1:{port}, {len(names)} spots', flush=True)
    for name in names:
        s = SPOTS[name]; r = {'spot': name}
        # cells the 650 m coverage needs; spots with no cached cells are reported, not run (no Overpass in tests)
        dl, dg = 650 / 111320, 650 / (111320 * math.cos(math.radians(s['lat'])))
        (xa, ya), (xb, yb) = cell_of(s['lat'] + dl, s['lng'] - dg), cell_of(s['lat'] - dl, s['lng'] + dg)
        need = [(x, y) for x in range(xa, xb + 1) for y in range(ya, yb + 1)]
        have = sum(1 for x, y in need if fixture_body(x, y, web)[0] is not None)
        r['fixture_cells'] = f'{have}/{len(need)}'
        if have < len(need):
            r.update(pass_=None, skipped='missing fixtures', flags=[]); results.append(r); print('SKIP ' + json.dumps(r), flush=True); continue
        g = GeoGame(port, s['lat'], s['lng'], web_root=web, browser=browser)
        try:
            g.boot()
            try: g.wait_data(90000)
            except Exception: r['note'] = 'dataReady timeout'
            g.page.wait_for_timeout(2000)
            r['ready'] = g.page.evaluate('LifeCraftMap.dataReady')
            pos = g.stand(); r['pos_err_m'] = round(meters(pos, s), 1)
            r.update(g.page.evaluate(METRICS, pos))
            g.page.screenshot(path=str(ROOT / 'shots' / f'{name}.png'))
        except Exception as e:
            r['error'] = f'{type(e).__name__}: {str(e)[:160]}'
        r.update(missing_cells=len(set(g.missing)), blocked=len(g.blocked), page_errors=g.errors[:2])
        r['pass'] = bool(r.get('ready')) and r.get('spawns', 0) > 0 and r.get('max_m', 999) <= 650 and r.get('pos_err_m', 99) < 30 and (not g.blocked or ((r.get('coverage') or {}).get('real', 0) >= (r.get('coverage') or {}).get('need', 1))) and 'error' not in r  # blocked = prefetch outside the 650 m coverage; ok if coverage is all real
        g.close(); results.append(r)
        print(('PASS ' if r['pass'] else 'FAIL ') + json.dumps(r), flush=True)
base = next(r for r in results if r['spot'] == 'lee_ridge')
for r in results:
    if r.get('skipped'): continue
    r['flags'] = [k for k in ('ways', 'area_ha', 'spawns_road') if base.get(k) and r.get(k, 0) < 0.7 * base[k]]
(ROOT / 'shots' / 'smoke-results.json').write_text(json.dumps({'web': str(web), 'baseline': base, 'spots': results}, indent=1))
ran = [r for r in results if not r.get('skipped')]
print(f"{sum(r['pass'] for r in ran)}/{len(ran)} passed, {len(results) - len(ran)} skipped (missing fixtures); flagged <70% of Lee Ridge: {sum(1 for r in results if r['flags'])}")
sys.exit(0 if all(r['pass'] for r in ran) else 1)
