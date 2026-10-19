"""Read-only diagnosis of weak on-road spawn spots. Serves web root (default web-tb-cur), per spot:
 - OSM ways within 650 m from the fixture files (highway tag, name, min distance), water/wetland areas
 - in-page: real road feats, sparse flag, survey-grid nearest road, and 200 replays of randomWalkablePoint's
   decision path with a seeded rnd (same logic as mapwalk.js) classified by outcome.
Run: .venv/bin/python tools/diag/weak_spawns.py [web_root] [spot ...]  -> tools/diag/weak_spawns.json"""
import json, math, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parents[1] / 'geo-harness'))
from harness import GeoGame, serve, SPOTS, ROOT, cell_of
from playwright.sync_api import sync_playwright
a = sys.argv[1:]; web = Path(a[0]) if a and Path(a[0]).is_dir() else ROOT / 'web-tb-cur'
names = [x for x in a if x in SPOTS] or ['hughenden', 'rural_qe2_midpoint', 'rural_la_crete_farms', 'rural_elk_island']
def osm(s):
    dl, dg = 650 / 111320, 650 / (111320 * math.cos(math.radians(s['lat']))); kx = 111320 * math.cos(math.radians(s['lat']))
    (xa, ya), (xb, yb) = cell_of(s['lat'] + dl, s['lng'] - dg), cell_of(s['lat'] - dl, s['lng'] + dg)
    ways, water, seen = {}, [], set(); global mw; mw = []
    for x in range(xa, xb + 1):
        for y in range(ya, yb + 1):
            for d in ('fixtures/world', 'fixtures/cells'):
                p = ROOT / d / f'15_{x}_{y}.json'
                if not p.exists(): continue
                for e in json.loads(p.read_text()).get('elements', []):
                    if e.get('type') != 'way' or e['id'] in seen or not e.get('geometry'): continue
                    seen.add(e['id']); t = e.get('tags', {})
                    dm = min(math.hypot((g['lon'] - s['lng']) * kx, (g['lat'] - s['lat']) * 111320) for g in e['geometry'])
                    if dm > 650: continue
                    if t.get('highway') in ('motorway', 'motorway_link'): mw.append([(g['lat'], g['lon']) for g in e['geometry']])
                    if 'highway' in t: ways[e['id']] = {'highway': t['highway'], 'name': t.get('name', ''), 'surface': t.get('surface', ''), 'min_m': round(dm)}
                    elif t.get('natural') in ('water', 'wetland') or 'waterway' in t: water.append({'id': e['id'], 'tag': t.get('natural') or 'waterway=' + t['waterway'], 'wetland': t.get('wetland', ''), 'min_m': round(dm)})
                break
    return list(ways.values()), water
PAGE = r"""(c) => { const M = 111320, kx = M * Math.cos(c.lat * Math.PI / 180); let seed = 12345; const rnd = () => (seed = (seed * 16807) % 2147483647) / 2147483647;
  let feats = { r: 0, rMajor: 0, w: 0, b: 0 }; realm.cells.forEach((cell) => { if (!cell || cell.status !== 'ok' || cell.synthetic) return; for (const f of cell.feats) { if (!f.c) continue;
    const near = f.c.some(p => Math.hypot((p[1] - c.lng) * kx, (p[0] - c.lat) * M) < 650); if (!near) continue; if (f.t === 'r') { feats.r++; if (f.k === 'major') feats.rMajor++; } if (f.t === 'w' && f.k === 'area') feats.w++; if (f.t === 'b') feats.b++; } });
  const nr = LifeCraftMap.nearestRoad(c.lat, c.lng, 5000), out = { unwalkable_raw: 0, bias_skipped: 0, no_road_in_lim: 0, road_outside_ring: 0, road_unwalkable: 0, snapped: 0, snapped_major: 0, snapped_syn: 0, raw_within30: 0 };
  const lo = 50, hi = 600;
  for (let n = 0; n < 200; n++) { let done = false;
    for (let i = 0; i < 60 && !done; i++) { const a = rnd() * Math.PI * 2, d = Math.sqrt(lo * lo + rnd() * (hi * hi - lo * lo)); const p = { lat: c.lat + Math.sin(a) * d / M, lng: c.lng + Math.cos(a) * d / kx };
      if (!LifeCraftMap.isWalkable(p.lat, p.lng)) { out.unwalkable_raw++; continue; } done = true;
      if (rnd() >= 0.72) { out.bias_skipped++; if (LifeCraftMap.nearestRoad(p.lat, p.lng, 30)) out.raw_within30++; break; }
      const r9 = LifeCraftMap.nearestRoad(p.lat, p.lng, 900), r1 = LifeCraftMap.nearestRoad(p.lat, p.lng, 150), rd = (r9 && r9.syn) ? r9 : r1;
      if (!rd) { out.no_road_in_lim++; if (LifeCraftMap.nearestRoad(p.lat, p.lng, 30)) out.raw_within30++; break; }
      const dd = Math.hypot((rd.lat - c.lat) * M, (rd.lng - c.lng) * kx);
      if (dd < lo || dd > hi) { out.road_outside_ring++; break; } if (!LifeCraftMap.isWalkable(rd.lat, rd.lng)) { out.road_unwalkable++; break; }
      out.snapped++; if (rd.kind === 'major') out.snapped_major++; if (rd.syn) out.snapped_syn++; } }
  let seed2 = 999; const rnd2 = () => (seed2 = (seed2 * 16807) % 2147483647) / 2147483647; const pts = [];
  for (let n = 0; n < 200; n++) { const q = LifeCraftMap.randomWalkablePoint(c, 50, 600, rnd2); if (q) pts.push([q.lat, q.lng, !!LifeCraftMap.nearestRoad(q.lat, q.lng, 30)]); }
  return { actual_pts: pts, feats, nearest_road_from_center: nr, sparse_center: !!(LifeCraftMap.nearestRoad(c.lat, c.lng, 900) || {}).syn, grid_from_center: LifeCraftMap.nearestRoad(c.lat, c.lng, 900), replay_200: out }; }"""
res = {}
with serve(web) as port, sync_playwright() as pw:
    br = pw.chromium.launch(args=['--js-flags=--max-old-space-size=512'])
    for n in names:
        s = SPOTS[n]; w, wat = osm(s); r = {'spot': n, **s, 'osm_ways': sorted(w, key=lambda x: x['min_m']), 'osm_water': wat}
        g = GeoGame(port, s['lat'], s['lng'], web_root=web, browser=br)
        try:
            g.boot(); g.wait_data(90000); g.page.wait_for_timeout(1000); r.update(g.page.evaluate(PAGE, s))
        except Exception as e: r['error'] = str(e)[:200]
        g.close()
        def lane_m(la, lo):  # distance to the nearest motorway centreline (m)
            kx = 111320 * math.cos(math.radians(la)); best = 1e9
            for line in mw:
                for (a1, b1), (a2, b2) in zip(line, line[1:]):
                    ax, ay, bx, by = (b1 - lo) * kx, (a1 - la) * 111320, (b2 - lo) * kx, (a2 - la) * 111320; dx, dy = bx - ax, by - ay
                    t = max(0, min(1, -(ax * dx + ay * dy) / ((dx * dx + dy * dy) or 1e-9))); best = min(best, math.hypot(ax + t * dx, ay + t * dy))
            return best
        P = r.pop('actual_pts', []) or []
        r['actual_200'] = {'returned': len(P), 'on_road_30m': sum(1 for p in P if p[2]), 'on_motorway_lane_8m': sum(1 for p in P if lane_m(p[0], p[1]) <= 8),
                           'on_road_per20': round(sum(1 for p in P if p[2]) / max(1, len(P)) * 20, 1)}
        res[n] = r; print(json.dumps({k: v for k, v in r.items() if k not in ('osm_ways', 'osm_water')}), '\n  ways:', [(x['highway'], x['min_m']) for x in r['osm_ways']][:15], '\n  water:', len(wat), [(x['tag'], x['min_m']) for x in wat][:6], flush=True)
    br.close()
(Path(__file__).parent / (next((x.split('=',1)[1] for x in a if x.startswith('--out=')), 'weak_spawns.json'))).write_text(json.dumps(res, indent=1))
