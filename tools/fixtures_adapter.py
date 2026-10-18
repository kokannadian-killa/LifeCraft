"""One source for Overpass fixtures: fixtures/world/15_x_y.json (raw Overpass JSON per z15 cell).

tests-e2e-map.py reads fixtures/overpass-<name>.json; this adapter derives those files from the cells.
  seed   : split fixtures/overpass-*.json into any missing world cells (element centroid -> cell, the same rule
           the test's realm_route uses), so no data is lost. Never overwrites an existing cell.
  build  : rebuild (pinned to the legacy element ids; add --full for every element in the bbox)
           rebuild fixtures/overpass-<name>.json from the cells covering its bbox (dedup by type/id).
           The previous file is kept once as fixtures/legacy/overpass-<name>.json.
  check  : report, per region, elements/cells and whether the built file matches the current one.
Usage (from /workspace/lifecraft): python3 tools/fixtures_adapter.py seed|build|check
"""
import json, math, shutil, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]; FX = ROOT / 'fixtures'; WORLD = FX / 'world'; SRC = [WORLD, FX / 'cells']
REGIONS = {'leeridge': (53.4519, -113.4676, 53.4848, -113.4228), 'london': (51.5069, -0.1319, 51.5151, -0.1186)}
Z = 15
def cell(lat, lng):
    n = 2 ** Z; s = math.sin(math.radians(lat))
    return int((lng + 180) / 360 * n), int((0.5 - math.log((1 + s) / (1 - s)) / (4 * math.pi)) * n)
def centroid(el):
    g = [q for q in (el.get('geometry') or [{'lat': el.get('lat'), 'lon': el.get('lon')}]) if q and q.get('lat') is not None]
    return (sum(q['lat'] for q in g) / len(g), sum(q['lon'] for q in g) / len(g)) if g else None
def cells_for(bb):
    s, w, n, e = bb; x0, y0 = cell(n, w); x1, y1 = cell(s, e)
    return [(x, y) for x in range(x0, x1 + 1) for y in range(y0, y1 + 1)]
def find(x, y):
    for d in SRC:
        p = d / f'{Z}_{x}_{y}.json'
        if p.exists(): return p
def legacy(name):
    lp = FX / 'legacy' / f'overpass-{name}.json'
    return lp if lp.exists() else FX / f'overpass-{name}.json'
def seed():
    for name in REGIONS:
        src = json.loads(legacy(name).read_text()); buckets = {}
        for el in src['elements']:
            c = centroid(el)
            if c: buckets.setdefault(cell(*c), []).append(el)
        for (x, y), els in buckets.items():
            if find(x, y): continue
            out = dict(src, elements=els, lifecraft_note=f'seeded from overpass-{name}.json (partial cell)')
            (WORLD / f'{Z}_{x}_{y}.json').write_text(json.dumps(out)); print('seeded', name, x, y, len(els))
def pinned(name):
    # Element membership pinned per region (fixtures/regions/<name>.ids.json, from the legacy file) so the e2e
    # thresholds (draw calls etc.) keep meaning the same; element bodies still come from the world cells.
    p = FX / 'regions' / f'{name}.ids.json'
    if not p.exists():
        p.parent.mkdir(exist_ok=True)
        p.write_text(json.dumps(sorted([e['type'], e['id']] for e in json.loads(legacy(name).read_text())['elements'])))
    return {tuple(x) for x in json.loads(p.read_text())}
def merged(name, pin=True):
    els, seen, used, miss = [], set(), [], []
    keep = pinned(name) if pin else None
    for x, y in cells_for(REGIONS[name]):
        p = find(x, y)
        if not p: miss.append((x, y)); continue
        used.append(p.name)
        for el in json.loads(p.read_text())['elements']:
            k = (el.get('type'), el.get('id')); c = centroid(el); S, W, N, E = REGIONS[name]
            if c and S <= c[0] <= N and W <= c[1] <= E and k not in seen and (keep is None or k in keep): seen.add(k); els.append(el)
    return {'version': 0.6, 'generator': 'tools/fixtures_adapter.py', 'lifecraft_cells': used, 'elements': els}, miss
def build():
    (FX / 'legacy').mkdir(exist_ok=True)
    for name in REGIONS:
        d, miss = merged(name, pin='--full' not in sys.argv)
        if miss: print(name, 'missing cells', miss, '-> run seed first; not written'); continue
        cur = FX / f'overpass-{name}.json'; lp = FX / 'legacy' / cur.name
        if cur.exists() and not lp.exists(): shutil.copy2(cur, lp)
        cur.write_text(json.dumps(d)); print('built', cur.name, len(d['elements']), 'elements from', len(d['lifecraft_cells']), 'cells')
def check():
    for name in REGIONS:
        d, miss = merged(name); cur = json.loads((FX / f'overpass-{name}.json').read_text())
        ids = lambda e: {(x.get('type'), x.get('id')) for x in e}
        a, b = ids(d['elements']), ids(cur['elements'])
        print(f"{name}: cells={len(d['lifecraft_cells'])} missing={miss} built={len(a)} current={len(b)} current_not_in_cells={len(b - a)}")
if __name__ == '__main__':
    {'seed': seed, 'build': build, 'check': check}[sys.argv[1] if len(sys.argv) > 1 else 'check']()
