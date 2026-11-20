"""Independent check of spawn points (probe-spawns.json) against raw OSM (Overpass JSON, same query as _worker.js realmQuery).
Classifies every point: inside a building / water area / wetland, on a road (<=6 m from a highway centreline), near a path,
inside park/grass/landuse open ground, or other. Usage: python3 spawn_osm_check.py probe-spawns.json overpass.json"""
import json, math, sys
P = json.load(open(sys.argv[1])); O = json.load(open(sys.argv[2]))['elements']
kx = 111320 * math.cos(math.radians(53.467)); ky = 111320
def xy(lat, lng): return (lng * kx, lat * ky)
polys = []; lines = []
for e in O:
    g = e.get('geometry'); t = e.get('tags', {})
    if e['type'] != 'way' or not g: continue
    pts = [xy(q['lat'], q['lon']) for q in g]
    closed = len(pts) > 3 and pts[0] == pts[-1]
    if 'highway' in t: lines.append((t['highway'], pts, t.get('name', '')))
    if not closed: continue
    k = 'building' if 'building' in t else 'water' if t.get('natural') == 'water' else 'wetland' if t.get('natural') == 'wetland' else \
        'park' if t.get('leisure') in ('park', 'garden', 'playground', 'pitch', 'nature_reserve') else \
        ('landuse:' + t['landuse']) if 'landuse' in t else ('natural:' + t['natural']) if 'natural' in t else ('highway-area:' + t['highway']) if 'highway' in t else None
    if k:
        xs = [p[0] for p in pts]; ys = [p[1] for p in pts]
        polys.append((k, pts, min(xs), max(xs), min(ys), max(ys)))
def inside(pts, x, y):
    h = False
    for i in range(len(pts)):
        (x1, y1), (x2, y2) = pts[i], pts[i - 1]
        if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1) + x1: h = not h
    return h
def segd(px, py, a, b):
    dx, dy = b[0] - a[0], b[1] - a[1]; L = dx * dx + dy * dy or 1e-9; t = max(0, min(1, ((px - a[0]) * dx + (py - a[1]) * dy) / L))
    return math.hypot(px - a[0] - t * dx, py - a[1] - t * dy)
FOOT = {'footway', 'path', 'pedestrian', 'cycleway', 'steps', 'track', 'bridleway'}
def classify(p):
    x, y = xy(p['lat'], p['lng'])
    hits = [k for k, pts, x0, x1, y0, y1 in polys if x0 <= x <= x1 and y0 <= y <= y1 and inside(pts, x, y)]
    best = (1e9, None, '')
    for hw, pts, nm in lines:
        for i in range(len(pts) - 1):
            d = segd(x, y, pts[i], pts[i + 1])
            if d < best[0]: best = (d, hw, nm)
    cls = 'BUILDING' if 'building' in hits else 'WATER' if 'water' in hits else 'wetland' if 'wetland' in hits else \
          ('MOTORWAY' if best[1] in ('motorway', 'motorway_link', 'trunk') and best[0] <= 8 else 'street' if best[0] <= 6 and best[1] not in FOOT else 'path' if best[0] <= 4 else
           'park/green' if any(h == 'park' or h.split(':')[-1] in ('grass', 'meadow', 'recreation_ground', 'forest', 'wood', 'scrub', 'grassland', 'cemetery') for h in hits) else
           'parking/area' if any(h.startswith('highway-area') or h == 'landuse:parking' for h in hits) else 'open (near road)' if best[0] <= 30 else 'open ground')
    return cls, round(best[0], 1), best[1], hits
out = {}
for key in ('live', 'planned'):
    pts = P[key] if key == 'live' else P['planned']['pts']
    tally = {}; bad = []
    for p in pts:
        cls, d, hw, hits = classify(p); p['osm'] = cls; p['osm_road_m'] = d; p['osm_hw'] = hw; p['osm_in'] = hits
        tally[cls] = tally.get(cls, 0) + 1
        if cls in ('BUILDING', 'WATER', 'MOTORWAY') or p.get('walk') is False: bad.append(p)
    out[key] = {'n': len(pts), 'tally': dict(sorted(tally.items(), key=lambda kv: -kv[1])), 'bad': bad[:30], 'n_bad': len(bad),
                'game_unwalkable': sum(1 for p in pts if p.get('walk') is False), 'game_lane': sum(1 for p in pts if p.get('lane'))}
print(json.dumps(out, indent=1))
