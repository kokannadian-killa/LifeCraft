"""Build 50% phone atlases (<sheet>/phone/) for every sprite sheet that lacks one (ArtBot format: same frames.json
fields, cell/atlas/pivot_px halved, m_per_px doubled). Normal maps are renormalised after the downscale.
Run from the repo root: python tools/perf/build_phone_atlases.py [--dry]"""
import json, sys
from pathlib import Path
import numpy as np
from PIL import Image
ROOT = Path('assets/sprites'); DRY = '--dry' in sys.argv
def sheets():
    for f in sorted(ROOT.rglob('frames.json')):
        if {'_archive', 'phone', '_png'} & set(f.parts): continue
        m = json.loads(f.read_text())
        if not m.get('cell') or not (m.get('maps') or {}).get('albedo'): continue
        views = m.get('views') if isinstance(m.get('views'), dict) else {}
        if any(v and v.get('dir') for v in views.values()): continue  # root of a multi-view def: its views are the sheets
        if not all((f.parent / p).exists() for p in m['maps'].values() if p): print('  ! missing maps', f); continue
        yield f, m
def half(img, normal=False):
    w, h = img.size; img = img.convert('RGBA'); r = img.resize((w // 2, h // 2), Image.LANCZOS)
    if not normal: return r
    a = np.asarray(r).astype(np.float32); v = a[..., :3] / 127.5 - 1; n = np.linalg.norm(v, axis=-1, keepdims=True); n[n < 1e-6] = 1
    a[..., :3] = np.clip((v / n + 1) * 127.5, 0, 255); return Image.fromarray(a.round().astype(np.uint8), 'RGBA')
built = 0
for f, m in sheets():
    pd = f.parent / 'phone'
    if (pd / 'frames.json').exists(): continue
    if m['cell'][0] % 2 or m['cell'][1] % 2: print('  ! odd cell', f, m['cell']); continue
    print('build', pd, m['atlas'], '->', [m['atlas'][0] // 2, m['atlas'][1] // 2]); built += 1
    if DRY: continue
    pd.mkdir(exist_ok=True); pm = dict(m)
    pm['cell'] = [m['cell'][0] // 2, m['cell'][1] // 2]; pm['atlas'] = [m['atlas'][0] // 2, m['atlas'][1] // 2]
    if m.get('pivot_px'): pm['pivot_px'] = [round(x / 2, 2) for x in m['pivot_px']]
    if m.get('m_per_px'): pm['m_per_px'] = m['m_per_px'] * 2
    maps = {}
    for k, p in m['maps'].items():
        if not p: maps[k] = p; continue
        name = Path(p).name; im = Image.open(f.parent / p); half(im, k == 'normal').save(pd / name, 'WEBP', quality=88 if k != 'normal' else 92, method=6)
        maps[k] = name
    pm['maps'] = maps; pm['phone_note'] = 'nn-perf: 50% phone atlas (tools/perf/build_phone_atlases.py)'
    (pd / 'frames.json').write_text(json.dumps(pm, indent=1))
print('sheets needing phone:', built, '(dry)' if DRY else '')
