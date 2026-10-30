"""Prototype shared prop atlas: pack the single-sheet prop atlases (assets/sprites/props/**, sheets <= 512 px) into
2048 px pages per tier (full + phone), one page set per map (albedo/normal/emissive share one layout).
Each sheet gets PAD px of edge extrusion on every side (no bleeding under bilinear + the first mip levels).
Output: assets/sprites/props/_atlas/<tier>/p<N>_<map>.webp + assets/sprites/props/_atlas/atlas.json
  { format:1, page:2048, pad, tiers:{ full|phone:{ pages:[{albedo,normal,emissive}], sheets:{ "<sheet dir>/": {page, rect:[x,y,w,h], maps:[...] } } } } }
Page 0 is a small hot page with the props the map places today; the rest are grouped per prop in 2048 px pages.
Run from the repo root: python tools/perf/build_prop_atlas.py"""
import json
from pathlib import Path
import numpy as np
from PIL import Image
# HOT = the props the 3D map places today (mapsprites.js rural set + realm3d barn): one small page loaded together.
HOT = {'grain_elevator', 'grain_bins', 'ruined_barn', 'hay_bale', 'broken_fence', 'gravel_road_straight', 'gravel_road_puddle', 'gravel_road_end'}
ROOT = Path('assets/sprites/props'); OUT = ROOT / '_atlas'; PAGE = 2048; PAD = 4; MAXD = 512
def sheets():
    for f in sorted(ROOT.rglob('frames.json')):
        if {'_archive', '_png', '_atlas'} & set(f.parts): continue
        m = json.loads(f.read_text())
        if not m.get('cell') or not (m.get('maps') or {}).get('albedo'): continue
        if isinstance(m.get('views'), dict) and any(v and v.get('dir') for v in m['views'].values()): continue
        yield f, m
def prop_of(f): return f.relative_to(ROOT).parts[0]
full = [(f, m) for f, m in sheets() if 'phone' not in f.parts]
keep = {prop_of(f) for f, m in full if max(m['atlas']) <= MAXD}
keep -= {prop_of(f) for f, m in full if max(m['atlas']) > MAXD}  # a prop with any big sheet stays separate
def extrude(img, x, y, w, h, page):
    a = np.asarray(img.convert('RGBA')); a = np.pad(a, ((PAD, PAD), (PAD, PAD), (0, 0)), mode='edge')
    page[y - PAD:y + h + PAD, x - PAD:x + w + PAD] = a
idx = {'format': 1, 'page': PAGE, 'pad': PAD, 'tiers': {}}
for tier in ('full', 'phone'):
    L = [(f, m) for f, m in sheets() if ('phone' in f.parts) == (tier == 'phone') and prop_of(f) in keep]
    ph = {}
    for g, n in L: ph[prop_of(g)] = max(ph.get(prop_of(g), 0), n['atlas'][1])
    L.sort(key=lambda fm: (-ph[prop_of(fm[0])], prop_of(fm[0]), str(fm[0])))
    def pack(items, size):  # skyline bottom-left packer (tallest first) -> {f: (page, x, y, w, h)}, pages used
        place = {}; pg = 0; sky = [0] * size
        for f, m in sorted(items, key=lambda fm: (-fm[1]['atlas'][1], -fm[1]['atlas'][0], str(fm[0]))):
            w, h = m['atlas'][0] + 2 * PAD, m['atlas'][1] + 2 * PAD
            while True:
                best = None
                for x in range(0, size - w + 1, 4):
                    y = max(sky[x:x + w])
                    if y + h <= size and (best is None or y < best[1]): best = (x, y)
                if best: break
                pg += 1; sky = [0] * size
            x, y = best; sky[x:x + w] = [y + h] * w; place[f] = (pg, x + PAD, y + PAD, m['atlas'][0], m['atlas'][1])
        return place, (pg + 1 if items else 0)
    hot = [fm for fm in L if prop_of(fm[0]) in HOT]; cold = [fm for fm in L if prop_of(fm[0]) not in HOT]
    hs = 256
    while pack(hot, hs)[1] > 1: hs *= 2
    hp, _ = pack(hot, hs); cp, ncp = pack(cold, PAGE)
    place = {**hp, **{f: (q + 1, x, y, w, h) for f, (q, x, y, w, h) in cp.items()}}; sizes = [hs] + [PAGE] * ncp
    npg = len(sizes); od = OUT / tier; od.mkdir(parents=True, exist_ok=True); T = {'pages': [], 'sheets': {}}
    for p in range(npg):
        for k in ('albedo', 'normal', 'emissive'):
            fill = (128, 128, 255, 255) if k == 'normal' else (0, 0, 0, 0 if k == 'albedo' else 255)
            page = np.zeros((sizes[p], sizes[p], 4), np.uint8); page[:] = fill
            for f, m in L:
                pp, x, y, w, h = place[f]
                if pp != p or not m['maps'].get(k): continue
                im = Image.open(f.parent / m['maps'][k]); extrude(im if im.size == (w, h) else im.resize((w, h)), x, y, w, h, page)
            Image.fromarray(page, 'RGBA').save(od / f'p{p}_{k}.webp', 'WEBP', lossless=True, quality=80, method=4)
        T['pages'].append({'size': sizes[p], **{k: f'{tier}/p{p}_{k}.webp' for k in ('albedo', 'normal', 'emissive')}})
    for f, m in L:
        pp, x, y, w, h = place[f]
        T['sheets'][str(f.parent) + '/'] = {'page': pp, 'rect': [x, y, w, h], 'maps': [k for k, v in m['maps'].items() if v]}
    idx['tiers'][tier] = T; print(tier, len(L), 'sheets ->', npg, 'pages', sizes, 'hot sheets', len(hot))
(OUT / 'atlas.json').write_text(json.dumps(idx, separators=(',', ':')))
print('props packed', len(keep), 'excluded', sorted({prop_of(f) for f, m in full} - keep))
