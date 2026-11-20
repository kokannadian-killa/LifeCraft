"""Map Bot r10: faces QA for 2.5D building dirs (per building, image-based, no renderer).
For each dir, the 34 view's walls are split by the normal map: R = walls whose normal points image-right, L = image-left (roofs
excluded). The front facade (front view, camera-facing walls) and the side wall (side view) are then compared with R and L
(grayscale NCC after resizing to the same box). Art that faces image-RIGHT has the facade on R and the side wall on L:
  score = [ncc(front,R) + ncc(side,L)] - [ncc(front,L) + ncc(side,R)]   (> 0 => faces right, < 0 => faces left)
|score| < AMBIG means the walls look alike (symmetric buildings) and needs eyes: those go on the contact sheet first.
Run: python3 tools/qa/faces_qa.py [out_dir]  -> faces_qa.json + contact sheets (front | 34 | 34 normal | side | declared-mirror test)"""
import json, glob, os, sys
import numpy as np
from PIL import Image, ImageDraw
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'assets', 'sprites', 'buildings')
OUT = sys.argv[1] if len(sys.argv) > 1 else '/workspace/lifecraft/shots/faces-qa'
AMBIG = 0.12
def cell(d, v, m='albedo'):
    f = json.load(open(f'{d}/views/{v}/frames.json')); w, h = f['cell']
    im = Image.open(f"{d}/views/{v}/{f['maps'][m]}").convert('RGBA').crop((0, 0, w, h)); return im, f
def gray(im): a = np.asarray(im, dtype=np.float32); return (a[..., :3] @ [0.3, 0.59, 0.11]), a[..., 3] > 128
def ncc(a, b):
    a = a - a.mean(); b = b - b.mean(); d = np.sqrt((a * a).sum() * (b * b).sum()); return float((a * b).sum() / d) if d > 1e-6 else 0.0
def crop_mask(g, m):
    ys, xs = np.nonzero(m)
    if len(xs) < 200: return None
    x0, x1 = np.percentile(xs, [2, 98]).astype(int); y0, y1 = np.percentile(ys, [2, 98]).astype(int)
    if x1 - x0 < 8 or y1 - y0 < 8: return None
    return np.where(m, g, np.nan)[y0:y1 + 1, x0:x1 + 1]
def fit(a, shape):
    a = np.nan_to_num(a, nan=float(np.nanmean(a))); return np.asarray(Image.fromarray(a).resize((shape[1], shape[0]), Image.BILINEAR))
def edges(a): gx = np.abs(np.diff(a, axis=1, prepend=a[:, :1])); gy = np.abs(np.diff(a, axis=0, prepend=a[:1])); return gx + gy
def sim(a, b):
    if a is None or b is None: return 0.0
    S = (64, 64); A, B = fit(a, S), fit(b, S); return 0.5 * ncc(A, B) + 0.5 * ncc(edges(A), edges(B))
def walls(d, v):
    al, f = cell(d, v); nm, _ = cell(d, v, 'normal'); g, alpha = gray(al)
    n = np.asarray(nm, dtype=np.float32)[..., :3] / 127.5 - 1.0
    roof = n[..., 1] > 0.35
    return g, alpha, n, roof, f
def check(d):
    g34, a34, n34, roof34, f34 = walls(d, '34')
    R = crop_mask(g34, a34 & ~roof34 & (n34[..., 0] > 0.2)); L = crop_mask(g34, a34 & ~roof34 & (n34[..., 0] < -0.2))
    gf, af, nf, rooff, _ = walls(d, 'front'); F = crop_mask(gf, af & ~rooff & (np.abs(nf[..., 0]) < 0.35))
    gs, as_, ns, roofs, fs = walls(d, 'side'); S = crop_mask(gs, as_ & ~roofs & (np.abs(ns[..., 0]) < 0.35))
    fr, fl, sr, sl = sim(F, R), sim(F, L), sim(S, R), sim(S, L)
    score = (fr + sl) - (fl + sr)
    # geometry (stronger on non-square plans): projected wall widths. Right-facing 34 => wR/wL ~ facade width / side width.
    def width(m):
        c = m.sum(axis=0); return float((c >= max(6, 0.25 * c.max())).sum()) if c.max() > 0 else 0.0  # solid wall columns only (debris ignored)
    wR = width(a34 & ~roof34 & (n34[..., 0] > 0.2)); wL = width(a34 & ~roof34 & (n34[..., 0] < -0.2))
    wF = width(af & ~rooff & (np.abs(nf[..., 0]) < 0.35)); wS = width(as_ & ~roofs & (np.abs(ns[..., 0]) < 0.35))
    geo = None
    if min(wR, wL, wF, wS) > 6 and abs(np.log(wF / wS)) > 0.15:  # plan differs enough from square to tell
        geo = round(float(abs(np.log((wR / wL) / (wF / wS))) - abs(np.log((wR / wL) / (wS / wF)))), 3)  # < 0 => right-facing fits better
    # area check: in a right-facing 34 render the facade wall (R) and side wall (L) both show; one missing => can't tell
    return dict(geo=geo, w=[round(wR), round(wL), round(wF), round(wS)], score=round(score, 3), fr=round(fr, 3), fl=round(fl, 3), sr=round(sr, 3), sl=round(sl, 3), hasR=R is not None, hasL=L is not None,
                faces34=f34.get('faces'), facesSide=fs.get('faces'))
def main():
    dirs = [l.strip() for l in open('/tmp/faces_right_dirs.txt')] if os.path.exists('/tmp/faces_right_dirs.txt') else None
    allv = sorted(os.path.basename(p[:-1]) for p in glob.glob(f'{ROOT}/*/'))
    os.makedirs(OUT, exist_ok=True); res = {}
    for name in allv:
        d = f'{ROOT}/{name}'
        if not all(os.path.exists(f'{d}/views/{v}/frames.json') for v in ('front', '34', 'side')): continue
        try: r = json.load(open(f'{d}/frames.json'))
        except Exception: r = {}
        try: res[name] = {**check(d), 'root': r.get('faces'), 'blender': 'Blender' in (r.get('notes') or ''), 'author': r.get('author')}
        except Exception as e: res[name] = {'error': str(e)[:120]}
    for k, v in res.items():
        if 'error' in v: v['verdict'] = 'error'; continue
        decl = v['faces34'] or v['root'] or 'default(right)'
        g = v.get('geo')
        art = ('right' if g < -0.2 else 'left' if g > 0.2 else None) if g is not None else None
        if art is None: art = 'right' if v['score'] > AMBIG else 'left' if v['score'] < -AMBIG else 'ambiguous'
        v['art'] = art; v['verdict'] = 'ok' if art == 'ambiguous' or decl.startswith(art) or (decl == 'default(right)' and art == 'right') else 'MISMATCH'
        if art == 'ambiguous': v['verdict'] = 'look'
    json.dump(res, open(f'{OUT}/faces_qa.json', 'w'), indent=1)
    # contact sheets: 8 buildings per sheet, MISMATCH / look first
    order = sorted(res, key=lambda k: ({'MISMATCH': 0, 'error': 1, 'look': 2, 'ok': 3}[res[k]['verdict']], k))
    T = 150
    for si in range(0, len(order), 8):
        rows = order[si:si + 8]; sheet = Image.new('RGB', (T * 5 + 230, T * len(rows)), (24, 22, 26)); dr = ImageDraw.Draw(sheet)
        for ri, k in enumerate(rows):
            d = f'{ROOT}/{k}'
            try:
                ims = [cell(d, 'front')[0], cell(d, '34')[0], cell(d, '34', 'normal')[0], cell(d, 'side')[0], cell(d, '34')[0].transpose(Image.FLIP_LEFT_RIGHT)]
                for ci, im in enumerate(ims):
                    t = im.copy(); t.thumbnail((T, T)); bg = Image.new('RGBA', (T, T), (40, 38, 44, 255)); bg.alpha_composite(t, ((T - t.width) // 2, (T - t.height) // 2)); sheet.paste(bg.convert('RGB'), (ci * T, ri * T))
            except Exception: pass
            v = res[k]; dr.text((T * 5 + 6, ri * T + 6), k, fill=(240, 220, 170))
            dr.text((T * 5 + 6, ri * T + 24), f"{v.get('verdict')} art={v.get('art')} decl34={v.get('faces34')}", fill=(255, 120, 100) if v.get('verdict') != 'ok' else (160, 220, 160))
            dr.text((T * 5 + 6, ri * T + 42), f"geo {v.get('geo')} ncc {v.get('score')} side={v.get('facesSide')}", fill=(200, 200, 200))
            dr.text((T * 5 + 6, ri * T + 60), "front | 34 | 34 normal | side | 34 mirrored", fill=(140, 140, 150))
        sheet.save(f'{OUT}/sheet-{si // 8:02d}.png')
    from collections import Counter
    print(Counter(v['verdict'] for v in res.values()), len(res))
    for k in order:
        if res[k]['verdict'] != 'ok': print(k, res[k])
main()
