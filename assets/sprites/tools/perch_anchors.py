#!/usr/bin/env python3
"""perch_anchors.py - derive raven perch anchors (perch_px) from sprite alpha masks.

perch_px: per view, list of [x, y] in FULL-RES cell pixels (same space as pivot_px),
y = top surface of a branch/ridge where a raven's feet sit. Sorted top-down.
Phone frames.json gets the same field scaled by 0.5 (exactly like pivot_px).
Animated (sway) sprites also get perch_px_frames[frame][i] = [x, y] tracked per frame
(perch_px == perch_px_frames[0]) and perch_sway_px = max |offset| over frames.

usage: perch_anchors.py detect <sprite_dir> [--kind tree|building] -> prints JSON
"""
import json, sys, os, math
import numpy as np
from PIL import Image
from scipy import ndimage as ndi

def load_alpha(view_dir, cell, cols, rows, frame=0):
    im = Image.open(os.path.join(view_dir, 'atlas_albedo.webp')).convert('RGBA')
    a = np.asarray(im)[:, :, 3].astype(np.float32) / 255.0
    cw, ch = cell
    c, r = frame % cols, frame // cols
    return a[r*ch:(r+1)*ch, c*cw:(c+1)*cw]

CAM_ELEV_DEG = 35.0

def load_updot(view_dir, cell, cols, rows, frame=0):
    """normal map is camera space (+X right,+Y up,+Z to camera), camera elev 35deg:
    world-up in camera space = (0, cos35, sin35). returns n . up per pixel"""
    p = os.path.join(view_dir, 'atlas_normal.webp')
    if not os.path.exists(p):
        return None
    n = np.asarray(Image.open(p).convert('RGB')).astype(np.float32) / 127.5 - 1.0
    cw, ch = cell
    c, r = frame % cols, frame // cols
    n = n[r*ch:(r+1)*ch, c*cw:(c+1)*cw]
    e = math.radians(CAM_ELEV_DEG)
    nn = np.linalg.norm(n, axis=2) + 1e-6
    return (n[:, :, 1] * math.cos(e) + n[:, :, 2] * math.sin(e)) / nn

def top_surface(a, thr=0.5):
    s = a > thr
    up = np.zeros_like(s); up[1:] = s[:-1]
    up2 = np.zeros_like(s); up2[2:] = s[:-2]
    return s & ~up & ~up2, s

def subpix_y(a, x, y):
    # feet line: top edge of first solid row, refined by coverage of the row above
    above = a[y-1, x] if y > 0 else 0.0
    return float(y) - float(min(1.0, above / 0.5)) * 0.5

def detect(a, m_per_px, pivot, P, updot=None):
    """P: params dict. returns list of (x, y, score, width, free)"""
    H, W = a.shape
    ts, s = top_surface(a)
    # blocking pixels for the raven-body clearance box: solid and not an up-facing surface
    blk = s if updot is None else (s & (updot < P.get('face_dot', 0.8)))
    ppm = 1.0 / m_per_px
    win = max(int(P['min_w_px']), int(round(P['foot_m'] * ppm)))
    clear_h = max(6, int(round(P['clear_h_m'] * ppm)))
    clear_hw = max(3, int(round(P['clear_hw_m'] * ppm)))
    min_above_ground = P['min_h_m'] * ppm
    # chain top-surface pixels into near-horizontal runs
    lab, n = ndi.label(ts, structure=np.ones((3, 3)))
    cands = []
    for i in range(1, n + 1):
        ys, xs = np.nonzero(lab == i)
        if xs.max() - xs.min() + 1 < win:
            continue
        # per x, topmost y of this component
        prof = {}
        for x, y in zip(xs, ys):
            if x not in prof or y < prof[x]:
                prof[x] = y
        xr = sorted(prof)
        # split into contiguous x runs
        runs, cur = [], [xr[0]]
        for x in xr[1:]:
            if x == cur[-1] + 1 and abs(prof[x] - prof[cur[-1]]) <= 1:
                cur.append(x)
            else:
                runs.append(cur); cur = [x]
        runs.append(cur)
        for run in runs:
            if len(run) < win:
                continue
            yv = np.array([prof[x] for x in run])
            for k in range(0, len(run) - win + 1):
                seg = yv[k:k+win]
                if seg.max() - seg.min() > P['max_dy_px']:
                    continue
                xc = run[k + win // 2]
                yc = int(round(np.median(seg)))
                if pivot[1] - yc < min_above_ground:
                    continue
                # support thickness under the feet
                thick = np.mean([s[yc:yc+P['min_thick'], x].all() for x in run[k:k+win]])
                if thick < 0.8:
                    continue
                # clearance box above (raven body), must be empty
                y0 = max(0, yc - clear_h); x0 = max(0, xc - clear_hw); x1 = min(W, xc + clear_hw + 1)
                if yc - clear_h < 0:
                    continue
                # profile-aware: the supporting branch itself (prof) may rise inside the box
                fill = 0; tot = 0
                for cx in range(x0, x1):
                    ylim = min(yc, prof.get(cx, yc)) - 1
                    if ylim > y0:
                        col = blk[y0:ylim, cx]; fill += int(col.sum()); tot += col.size
                if tot == 0 or fill / tot > P['max_box_fill']:
                    continue
                # extra open sky: free height above in this column band (prominence)
                band = s[:max(0, seg.min() - 1), x0:x1].any(axis=1)
                hits = np.nonzero(band)[0]
                free = (seg.min() - 1 - (hits.max() + 1)) if len(hits) else seg.min()
                score = len(run) * 0.5 + min(free, 4 * clear_h) / clear_h * 4 + (seg.max() == seg.min()) * 2
                cands.append((float(xc), subpix_y(a, xc, yc), score, len(run), int(free)))
    # up-facing faces (stump tops, broken snag tops, wall tops): feet inside the face
    if updot is not None and P.get('faces', True):
        face = s & (updot >= P.get('face_dot', 0.8))
        rad = max(2, int(round(P['foot_m'] * ppm / 2)) + 1)
        core = ndi.binary_erosion(face, structure=np.ones((2*rad+1, 2*rad+1)))
        flab, fn = ndi.label(core)
        for i in range(1, fn + 1):
            ys, xs = np.nonzero(flab == i)
            if xs.max() - xs.min() + 1 < max(2, win - 2*rad):
                continue
            # sample face points on a grid, keep those with clearance
            for yc in range(ys.min(), ys.max() + 1, 2):
                for xc in range(xs.min(), xs.max() + 1, 2):
                    if not core[yc, xc] or pivot[1] - yc < min_above_ground or yc - clear_h < 0:
                        continue
                    y0 = yc - clear_h; x0 = max(0, xc - clear_hw); x1 = min(W, xc + clear_hw + 1)
                    box = blk[y0:yc, x0:x1]
                    if box.mean() > P['max_box_fill']:
                        continue
                    # prefer the face centre (depth-wise middle of the top face)
                    cy = ys.mean(); cx = xs.mean()
                    score = 30 - math.hypot((xc - cx) / 3.0, yc - cy) * 0.5 + len(xs) ** 0.5 * 0.2
                    cands.append((float(xc), float(yc), score, int(len(xs)), -1))
    # crown tips: top of a near-vertical leader/twig with open sky above (raven on a snag top)
    if P.get('tips'):
        thw = max(2, int(round(P.get('tip_hw_m', 0.12) * ppm)))
        min_stem = max(2, int(round(P.get('tip_stem_m', 0.03) * ppm)))
        tys, txs = np.nonzero(ts)
        for x, y in zip(txs, tys):
            if pivot[1] - y < min_above_ground or y - clear_h < 0:
                continue
            x0 = max(0, x - thw); x1 = min(W, x + thw + 1)
            if s[y - clear_h:y, x0:x1].any():
                continue
            # stem under the tip: thickness measured 3..6 px below
            ok = True
            for dy in range(3, 7):
                if y + dy >= H:
                    ok = False; break
                row = s[y + dy, x0:x1]
                if row.sum() < min_stem or row.sum() > 4 * min_stem + 4:
                    ok = False; break
            if not ok:
                continue
            fy = float(y) + 1.5
            cands.append((float(x), fy, 5.0 + (pivot[1] - y) / ppm, 0, -2))
    sep = max(P['min_sep_px'], P['sep_m'] * ppm)
    # NMS by spacing, prefer score
    cands.sort(key=lambda c: -c[2])
    keep = []
    for c in cands:
        if all(math.hypot(c[0] - k[0], c[1] - k[1]) >= sep for k in keep):
            keep.append(c)
        if len(keep) >= P['max_n']:
            break
    keep.sort(key=lambda c: c[1])
    return keep

def track(a0, a1, pt, r=10, search=8):
    """track point pt from frame a0 to a1 by alpha patch SSD, then snap to top surface"""
    H, W = a0.shape
    x, y = int(round(pt[0])), int(round(pt[1]))
    pad = r + search + 2
    A0 = np.pad(a0, pad); A1 = np.pad(a1, pad)
    X, Y = x + pad, y + pad
    tpl = A0[Y-r:Y+r+1, X-r:X+r+1]
    best = (1e18, 0, 0)
    for dy in range(-search, search + 1):
        for dx in range(-search, search + 1):
            p = A1[Y+dy-r:Y+dy+r+1, X+dx-r:X+dx+r+1]
            d = float(((p - tpl) ** 2).sum()) + 0.002 * (dx*dx + dy*dy)
            if d < best[0]:
                best = (d, dx, dy)
    nx, ny = x + best[1], y + best[2]
    # snap: nearest top-surface pixel in the column within +-3
    ts, s = top_surface(a1)
    if 0 <= nx < W:
        col = [yy for yy in range(max(1, ny-3), min(H, ny+4)) if ts[yy, nx]]
        if col:
            ny = min(col, key=lambda yy: abs(yy - ny))
            return [float(nx) + (pt[0] - x), subpix_y(a1, nx, ny)]
    return [float(nx) + (pt[0] - x), float(ny) + (pt[1] - y)]

TREE_P = dict(min_w_px=6, foot_m=0.10, max_dy_px=3, min_thick=2, clear_h_m=0.40, clear_hw_m=0.18,
              max_box_fill=0.0, min_h_m=0.45, min_sep_px=14, sep_m=0.55, max_n=8)
BLD_P = dict(min_w_px=6, foot_m=0.10, max_dy_px=1, min_thick=2, clear_h_m=0.9, clear_hw_m=0.25,
             max_box_fill=0.0, min_h_m=1.5, min_sep_px=14, sep_m=1.2, max_n=5, min_h_frac=0.4)

TREE_P_RELAX = dict(TREE_P, max_dy_px=4, clear_hw_m=0.12, max_box_fill=0.10, sep_m=0.5)
TREE_P_C = dict(TREE_P, min_w_px=4, foot_m=0.05, max_dy_px=3, clear_h_m=0.30, clear_hw_m=0.08, max_box_fill=0.35, sep_m=0.4)

def detect_tiered(a, m_per_px, pivot, P, P2, want=3, updot=None, P3=None):
    pts = detect(a, m_per_px, pivot, P, updot)
    for PX in (P2, P3):
        if PX is None or len(pts) >= want:
            continue
        pts = _merge(pts, detect(a, m_per_px, pivot, PX, updot), PX, m_per_px)
    return pts

def _merge(pts, extra, P2, m_per_px):
    sep = max(P2['min_sep_px'], P2['sep_m'] / m_per_px)
    for c in sorted(extra, key=lambda c: -c[2]):
        if len(pts) >= P2['max_n']:
            break
        if all(math.hypot(c[0] - k[0], c[1] - k[1]) >= sep for k in pts):
            pts.append(c)
    pts.sort(key=lambda c: c[1])
    return pts

PERCH_NOTE = ("perch_px = raven perch anchors for this view: [[x,y],...] in cell pixels (same space/res as pivot_px; "
              "phone/frames.json values are pre-scaled x0.5 like pivot_px), y = top surface where the feet sit "
              "(put the raven feet pivot here), sorted top-down. Mirrored views: x' = cell_w - x. "
              "perch_px_frames[f][i] (animated sprites) = point i in clip frame f (perch_px == frame 0); "
              "perch_sway_px = max per-axis offset over the clip. Empty list = no valid perch on this sprite. "
              "Generated by tools/perch_anchors.py (alpha top-surface + normal-map up-faces), visually checked.")

def _r(v):
    return round(float(v), 1)

def _fields(entry, scale):
    d = {'perch_px': [[_r(x * scale), _r(y * scale)] for x, y in entry['pts']]}
    if entry.get('frames'):
        d['perch_px_frames'] = [[[_r(x * scale), _r(y * scale)] for x, y in fr] for fr in entry['frames']]
        d['perch_sway_px'] = _r(entry['amp'] * scale)
    return d

def _dump(path, obj):
    with open(path, 'w') as fh:
        fh.write(json.dumps(obj, indent=1))   # repo format: indent 1, no trailing newline

def apply(sprite_dir, per_view, front_view='front'):
    """per_view: {view: {'pts': [[x,y]..], 'frames': [[[x,y]..]..] or None, 'amp': float}}
    additive only: adds perch_* keys, never touches existing keys."""
    changed = []
    top_p = os.path.join(sprite_dir, 'frames.json')
    top = json.load(open(top_p))
    for v, e in per_view.items():
        for sub, sc in (('', 1.0), ('phone', 0.5)):
            p = os.path.join(sprite_dir, 'views', v, sub, 'frames.json')
            if not os.path.exists(p):
                continue
            d = json.load(open(p))
            old = dict(d)
            d.update(_fields(e, sc)); d['perch_note'] = PERCH_NOTE
            assert all(d[k] == old[k] for k in old if not k.startswith('perch_'))
            _dump(p, d); changed.append(p)
        if 'views' in top and v in top['views']:
            top['views'][v]['perch_px'] = _fields(e, 1.0)['perch_px']
    tv = top.get('view', front_view)
    if tv in per_view:
        top.update(_fields(per_view[tv], 1.0))
    top['perch_note'] = PERCH_NOTE + " Top level = the '%s' view (like pivot_px); views.<v>.perch_px for each view." % tv
    _dump(top_p, top); changed.append(top_p)
    return changed

def detect_ridge(a, m_per_px, pivot, P=None):
    """building roofs: points on the silhouette's upper envelope (topmost opaque pixel per column)
    where it is near-horizontal (ridges, flat roof edges, chimney caps, beams)."""
    P = P or BLD_P
    H, W = a.shape
    s = a > 0.5
    ppm = 1.0 / m_per_px
    win = max(int(P['min_w_px']), int(round(P['foot_m'] * ppm)))
    anyc = s.any(axis=0)
    ytop = np.where(anyc, s.argmax(axis=0), H)
    min_thick = max(P['min_thick'], int(round(P.get('min_thick_m', 0.2) * ppm)))
    # only the main body (drop floating debris / smoke / detached planks)
    so = ndi.binary_opening(s, structure=np.ones((3, 3)))   # break 1-px bridges to debris
    lab, n = ndi.label(so, structure=np.ones((3, 3)))
    if n:
        areas = ndi.sum(so, lab, range(1, n + 1))
        main = np.isin(lab, 1 + np.nonzero(areas >= 0.25 * areas.max())[0])
        main = ndi.binary_dilation(main, iterations=1) & s
    else:
        main = s
    sil_top = ytop.min() if anyc.any() else 0
    min_y_frac = P.get('min_h_frac', 0.4)
    cands = []
    for x0 in range(0, W - win + 1):
        seg = ytop[x0:x0 + win]
        if (seg >= H).any() or seg.max() - seg.min() > P['max_dy_px']:
            continue
        xc = x0 + win // 2
        yc = int(round(np.median(seg)))
        if pivot[1] - yc < P['min_h_m'] * ppm:
            continue
        if pivot[1] - yc < min_y_frac * (pivot[1] - sil_top):
            continue
        if not main[min(H - 1, yc + 1), xc]:
            continue
        # solid mass under the feet (not a pole/wire/cross arm)
        if np.mean([s[y:y + min_thick, x].all() for x, y in zip(range(x0, x0 + win), seg)]) < 0.8:
            continue
        # how flat around: extend run
        l = x0; r = x0 + win - 1
        while l > 0 and ytop[l - 1] < H and abs(int(ytop[l - 1]) - yc) <= P['max_dy_px']: l -= 1
        while r < W - 1 and ytop[r + 1] < H and abs(int(ytop[r + 1]) - yc) <= P['max_dy_px']: r += 1
        if (r - l + 1) < max(win, P.get('min_run_m', 0.6) * ppm):
            continue
        score = (r - l + 1) + (pivot[1] - yc) / ppm * 0.5
        cands.append((float(xc), subpix_y(a, xc, yc), score, r - l + 1, 0))
    cands.sort(key=lambda c: -c[2])
    sep = max(P['min_sep_px'], P['sep_m'] * ppm)
    keep = []
    for c in cands:
        if all(math.hypot(c[0] - k[0], c[1] - k[1]) >= sep for k in keep):
            keep.append(c)
        if len(keep) >= P['max_n']:
            break
    keep.sort(key=lambda c: c[1])
    return keep
