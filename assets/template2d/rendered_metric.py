"""Offline copy of tasbot's rendered mask metric (qa-tasbot.html + qa_rmask.py).

Does NOT modify tasbot files. Replicates:
  - composite atlas tile on #202226
  - opaque where |RGB-bg| > 18 (same as harness framebuffer threshold)
  - 4 cm origin-centred mask (±2.4 m, 120 cols), bottom row = feet
  - turn angles and view/mir selection matching sprites25d (faces=left/right)
  - body jump = max |IoU-best x shift| across adjacent angle pairs (qa_rmask)
  - em15 jump = max |Δ em15_m| across those pairs
"""
import json, os, math
import numpy as np
from PIL import Image

BG = np.array([0x20, 0x22, 0x26], dtype=float)
G = 0.04  # 4 cm
TURN_ANGS = [-180, -135, -90, -60, -20, 0, 20, 60, 90, 135, 180]


def _wrap(a):
    while a > math.pi:
        a -= 2 * math.pi
    while a < -math.pi:
        a += 2 * math.pi
    return a


def view_mir_for_angle(ang_deg, has_side=True, faces='left'):
    """Match qa-tasbot-sprites25d view bands. Turn mode passes rel=deg(a) as face offset
    with camera along -Y, so relative angle ≈ ang for view picking."""
    rel = math.radians(ang_deg)
    ad = abs(rel)
    if has_side:
        if ad <= 0.5:
            v = 'front'
        elif ad < 1.2:
            v = '34'
        elif ad <= 1.95:
            v = 'side'
        elif ad < 2.6:
            v = '34'
        else:
            v = 'back'
    else:
        if ad <= 1.05:
            v = 'front'
        elif ad >= 2.1:
            v = 'back'
        else:
            v = '34'
    mir = False
    if v in ('34', 'side'):
        mir = (rel < 0) if faces == 'right' else (rel > 0)
    return v, mir


def tile_rgba(view_dir, clip='idle', frame=0):
    fv = json.load(open(f'{view_dir}/frames.json'))
    cw, ch = fv['cell']; cols = fv['cols']
    cl = fv['clips'].get(clip)
    if not cl:
        return None, fv
    i = cl['start'] + min(frame, cl['count'] - 1)
    im = np.asarray(Image.open(f"{view_dir}/{fv['maps']['albedo']}").convert('RGBA')).astype(float)
    tile = im[(i // cols) * ch:(i // cols + 1) * ch, (i % cols) * cw:(i % cols + 1) * cw]
    return tile, fv


def mask_from_tile(tile, fv, hm, pivot_x=None, mirror=False):
    """Build qa_rmask-compatible boolean mask (rows × 120) for one view placement."""
    if tile is None:
        return None
    a = tile[..., 3:4] / 255.0
    rgb = tile[..., :3] * a + BG * (1 - a)
    on = np.abs(rgb - BG).sum(-1) > 18
    cw, ch = fv['cell']
    px = float(fv['pivot_px'][0] if pivot_x is None else pivot_x)
    py = float(fv['pivot_px'][1])
    mpp = hm / ch
    ys, xs = np.nonzero(on)
    if not len(ys):
        return None
    top = int(ys.min())
    rows = max(int(math.ceil((py - top) * mpp / G)) + 5, 10)
    M = np.zeros((rows, 120), bool)
    for yy, xx in zip(ys, xs):
        wx = (px - xx) * mpp if mirror else (xx - px) * mpp
        wz = (py - yy) * mpp
        gx = int(math.floor(wx / G + 60))
        gy = int(math.floor(wz / G))
        if 0 <= gx < 120 and 0 <= gy < rows:
            M[gy, gx] = True
    return M


def em15_from_tile(tile, fv, hm, pivot_x=None, mirror=False):
    """Extent-mid of bottom 15% in metres from pivot (harness em15_m)."""
    if tile is None:
        return 0.0
    a = tile[..., 3:4] / 255.0
    rgb = tile[..., :3] * a + BG * (1 - a)
    on = np.abs(rgb - BG).sum(-1) > 18
    px = float(fv['pivot_px'][0] if pivot_x is None else pivot_x)
    py = float(fv['pivot_px'][1])
    mpp = hm / ch if (ch := fv['cell'][1]) else 1.0
    ys = np.nonzero(on.any(1))[0]
    if not len(ys):
        return 0.0
    top, bot = int(ys.min()), int(ys.max())
    h = bot - top + 1
    nb = max(2, int(0.15 * h))
    band = on[bot - nb + 1:bot + 1]
    xs = np.nonzero(band.any(0))[0]
    if not len(xs):
        return 0.0
    mid = 0.5 * (xs.min() + xs.max())
    if mirror:
        return (px - mid) * mpp
    return (mid - px) * mpp


def measure_entity(ent_dir, clip='idle', pivots=None, hm=None):
    """Return dict max_body, max_em15, pairs — same shape spirit as qa_rmask.

    pivots: optional dict view_dir -> pivot_x override (pre-unify search).
    """
    root = json.load(open(f'{ent_dir}/frames.json'))
    if hm is None:
        hm = root.get('height_m') or 1.8
    faces = root.get('faces') or 'left'
    views = {}
    has_side = False
    for v, vv in (root.get('views') or {}).items():
        if isinstance(vv, dict) and not vv.get('mirror_of') and os.path.isfile(f"{ent_dir}/{vv['dir']}frames.json"):
            views[v] = vv['dir']
            if v == 'side':
                has_side = True
            # per-view faces
            fv = json.load(open(f"{ent_dir}/{vv['dir']}frames.json"))
            if fv.get('faces'):
                faces = fv['faces']

    tiles = {}
    fvs = {}
    for v, d in views.items():
        tile, fv = tile_rgba(f'{ent_dir}/{d}', clip)
        tiles[v] = tile
        fvs[v] = fv

    cells = []
    for ang in TURN_ANGS:
        v, mir = view_mir_for_angle(ang, has_side=has_side and 'side' in views, faces=faces)
        if v not in tiles or tiles[v] is None:
            # fallback
            v = 'front' if 'front' in tiles else next(iter(tiles))
            mir = False
        piv = None
        if pivots is not None:
            d = views.get(v)
            piv = pivots.get(d) if d else None
        M = mask_from_tile(tiles[v], fvs[v], hm, pivot_x=piv, mirror=mir)
        em = em15_from_tile(tiles[v], fvs[v], hm, pivot_x=piv, mirror=mir)
        cells.append({'ang': ang, 'view': v, 'mir': mir, 'mask': M, 'em15_m': em})

    rows = []
    for a, b in zip(cells, cells[1:]):
        if (a['view'], a['mir']) == (b['view'], b['mir']):
            continue
        A, B = a['mask'], b['mask']
        if A is None or B is None:
            continue
        h = min(len(A), len(B))
        A, B = A[:h], B[:h]
        sc = [((A & np.roll(B, s, 1)).sum() / max(1, (A | np.roll(B, s, 1)).sum()), s)
              for s in range(-25, 26)]
        i0 = (A & B).sum() / max(1, (A | B).sum())
        _, s = max(sc)
        rows.append({
            'pair': f"{a['view']}{'m' if a['mir'] else ''}@{a['ang']}>{b['view']}{'m' if b['mir'] else ''}@{b['ang']}",
            'body_shift_m': round(s * G, 2),
            'd_em15': round(b['em15_m'] - a['em15_m'], 3),
            'iou0': round(float(i0), 3),
        })
    if not rows:
        return {'max_body': 0.0, 'max_em15': 0.0, 'pairs': []}
    return {
        'max_body': max(abs(x['body_shift_m']) for x in rows),
        'max_em15': max(abs(x['d_em15']) for x in rows),
        'pairs': rows,
        'min_iou0': min(x['iou0'] for x in rows),
    }


def max_body_em15(ent_dir, clip='idle', pivots=None, hm=None):
    r = measure_entity(ent_dir, clip, pivots=pivots, hm=hm)
    return r['max_body'], r['max_em15']


def _opaque_coords(tile):
    a = tile[..., 3:4] / 255.0
    rgb = tile[..., :3] * a + BG * (1 - a)
    on = np.abs(rgb - BG).sum(-1) > 18
    ys, xs = np.nonzero(on)
    return ys, xs, on


def mask_from_coords(ys, xs, ch, px, py, hm, mirror=False, rows=None):
    if len(ys) == 0:
        return None
    mpp = hm / ch
    top = int(ys.min())
    if rows is None:
        rows = max(int(np.ceil((py - top) * mpp / G)) + 5, 10)
    M = np.zeros((rows, 120), bool)
    for yy, xx in zip(ys, xs):
        wx = (px - xx) * mpp if mirror else (xx - px) * mpp
        wz = (py - yy) * mpp
        gx = int(np.floor(wx / G + 60))
        gy = int(np.floor(wz / G))
        if 0 <= gx < 120 and 0 <= gy < rows:
            M[gy, gx] = True
    return M


def em15_from_coords(ys, xs, on, ch, px, py, hm, mirror=False):
    if len(ys) == 0:
        return 0.0
    mpp = hm / ch
    top, bot = int(ys.min()), int(ys.max())
    h = bot - top + 1
    nb = max(2, int(0.15 * h))
    band = on[bot - nb + 1:bot + 1]
    bx = np.nonzero(band.any(0))[0]
    if not len(bx):
        return 0.0
    mid = 0.5 * (bx.min() + bx.max())
    return ((px - mid) if mirror else (mid - px)) * mpp


def make_pivot_scorer(ent_dir, clips=('idle', 'walk'), hm=None):
    """Return score_fn(pivots_by_dir) -> (max_body, max_em15) with cached opaques."""
    root = json.load(open(f'{ent_dir}/frames.json'))
    if hm is None:
        hm = root.get('height_m') or 1.8
    faces = root.get('faces') or 'left'
    views = {}
    has_side = False
    for v, vv in (root.get('views') or {}).items():
        if isinstance(vv, dict) and not vv.get('mirror_of') and os.path.isfile(f"{ent_dir}/{vv['dir']}frames.json"):
            views[v] = vv['dir']
            if v == 'side':
                has_side = True
            fv = json.load(open(f"{ent_dir}/{vv['dir']}frames.json"))
            if fv.get('faces'):
                faces = fv['faces']

    # cache per (view, clip): ys,xs,on,fv
    cache = {}
    avail_clips = []
    for clip in clips:
        ok = False
        for v, d in views.items():
            tile, fv = tile_rgba(f'{ent_dir}/{d}', clip)
            if tile is None:
                continue
            ok = True
            ys, xs, on = _opaque_coords(tile)
            cache[(v, clip)] = (ys, xs, on, fv)
        if ok:
            avail_clips.append(clip)
    has_side = has_side and 'side' in views

    ang_slots = []
    for ang in TURN_ANGS:
        v, mir = view_mir_for_angle(ang, has_side=has_side, faces=faces)
        if v not in views:
            v = 'front' if 'front' in views else next(iter(views))
            mir = False
        ang_slots.append((ang, v, mir, views[v]))

    def score_fn(piv):
        # piv: dir -> pivot_x
        max_body = 0.0
        max_em = 0.0
        for clip in avail_clips:
            cells = []
            for ang, v, mir, d in ang_slots:
                if (v, clip) not in cache:
                    cells.append(None)
                    continue
                ys, xs, on, fv = cache[(v, clip)]
                px = piv.get(d, fv['pivot_px'][0])
                py = fv['pivot_px'][1]
                ch = fv['cell'][1]
                M = mask_from_coords(ys, xs, ch, px, py, hm, mirror=mir)
                em = em15_from_coords(ys, xs, on, ch, px, py, hm, mirror=mir)
                cells.append({'view': v, 'mir': mir, 'mask': M, 'em15_m': em, 'ang': ang})
            for a, b in zip(cells, cells[1:]):
                if a is None or b is None:
                    continue
                if (a['view'], a['mir']) == (b['view'], b['mir']):
                    continue
                A, B = a['mask'], b['mask']
                if A is None or B is None:
                    continue
                h = min(len(A), len(B))
                A, B = A[:h], B[:h]
                sc = [((A & np.roll(B, s, 1)).sum() / max(1, (A | np.roll(B, s, 1)).sum()), s)
                      for s in range(-25, 26)]
                s = max(sc)[1] * G
                max_body = max(max_body, abs(s))
                max_em = max(max_em, abs(b['em15_m'] - a['em15_m']))
        return max_body, max_em

    return score_fn
