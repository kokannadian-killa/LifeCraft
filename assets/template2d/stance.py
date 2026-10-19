"""v53 (QA-v52 M6 / N-d): shared stance-centre for repack pivot x.

Locomotion (idle/walk/run): keep v52 foot-mid — 2-D band CCs, prefer clean
leg blobs, torso only on cape/tail/blade merge, blend on disagree.

Collapsed clips (injured/hurt/hit) and force-torso entities (chain_lady): use
the v51-style torso/body centre (25–70% of figure height). A collapsed pose
has no clean upright stance; the body is what the eye tracks.

Cross-view guard (applied in repack.unify): after choosing feet vs body per
view, the body-offset jump between any two locomotion views must stay
≤ BODY_JUMP_M (0.15 m). If the feet choice violates that, that view falls
back to the torso.

Per-clip = median over frames. Per-view pivot = median of locomotion clips;
collapsed clips are re-centred onto that pivot during unify using body stance.
"""
import numpy as np
from scipy import ndimage as nd

BAND_FRAC = 0.15
ALPHA = 102  # runtime alphaTest 0.4
LOCOMOTION = ('idle', 'walk', 'run')
COLLAPSED = ('injured', 'hurt', 'hit')
# entities whose locomotion pivot should be torso (dangling chains / no clean feet)
TORSO_ENTITIES = ('chain_lady',)
BODY_JUMP_M = 0.15  # max |body_off_a - body_off_b| across loco views
DISAGREE_FW = 0.08
W_FEET, W_BODY = 0.75, 0.25
W_FEET_CONT, W_BODY_CONT = 0.30, 0.70


def _body_cx(on, top, bot, h):
    ys, xs = np.nonzero(on)
    sel = (ys >= bot - 0.70 * h) & (ys <= bot - 0.25 * h)
    return float(xs[sel].mean()) + 0.5 if sel.any() else float(xs.mean()) + 0.5


def force_torso_entity(ent_path):
    name = ent_path.rstrip('/').replace('\\', '/').split('/')[-1].lower()
    return name in TORSO_ENTITIES


def is_collapsed_clip(clip_name):
    cn = (clip_name or '').lower()
    return cn in COLLAPSED or any(k in cn for k in COLLAPSED)


def stance_cx_frame(tile, frac=BAND_FRAC, mode='auto'):
    """tile: HxW bool or alpha. mode: 'auto'|'feet' (v52) or 'body' (v51 torso)."""
    on = tile if tile.dtype == bool else tile >= ALPHA
    ys = np.nonzero(on.any(1))[0]
    if not len(ys):
        return None
    top, bot = int(ys.min()), int(ys.max())
    H, W = on.shape
    h = bot - top + 1
    if mode == 'body':
        return _body_cx(on, top, bot, h)

    xs_all = np.nonzero(on.any(0))[0]
    Fw = int(xs_all.max() - xs_all.min() + 1) if len(xs_all) else W
    nb = max(4, int(frac * h))
    band = on[bot - nb:bot + 1]
    lab, k = nd.label(band)
    blobs = []
    for i in range(1, k + 1):
        yy, xx = np.nonzero(lab == i)
        if xx.size < 4:
            continue
        lo, hi = int(xx.min()), int(xx.max())
        span = hi - lo + 1
        ht = int(yy.max() - yy.min()) + 1
        area = int(xx.size)
        asp = span / max(1, ht)
        lowest = bot - nb + int(yy.max())
        y_cut = yy.max() - max(1, int(0.30 * ht))
        foot_x = xx[yy >= y_cut]
        cx = float(foot_x.mean()) + 0.5
        cx_all = float(xx.mean()) + 0.5
        blobs.append(dict(
            cx=cx, cx_all=cx_all, lo=lo, hi=hi, span=span, ht=ht,
            area=area, asp=asp, lowest=lowest))
    if not blobs:
        return _body_cx(on, top, bot, h)

    def is_thin(b):
        return b['area'] < max(20, int(0.015 * Fw * nb)) or b['span'] <= 2

    def is_wide(b):
        return b['asp'] >= 3.0 and b['span'] >= int(0.35 * Fw)

    def is_contam(b):
        return (abs(b['cx_all'] - b['cx']) > 0.06 * Fw
                and b['span'] >= int(0.45 * Fw))

    had_wide = any(is_wide(b) for b in blobs)
    had_contam = any(is_contam(b) for b in blobs if not is_thin(b))
    merged = had_wide or had_contam

    legs = [b for b in blobs if not is_thin(b) and not is_wide(b)]
    if not legs:
        return _body_cx(on, top, bot, h)

    legs.sort(key=lambda b: (-b['lowest'], -b['area']))
    body = _body_cx(on, top, bot, h)

    if had_wide and max(c['area'] for c in legs) < max(20, int(0.06 * Fw * nb)):
        return body

    keep = legs[:min(4, len(legs))]
    if len(keep) == 1:
        mid = keep[0]['cx']
        n_feet = 1
    else:
        a, b = keep[0], keep[1]
        if (a['lowest'] - b['lowest']) > max(6, int(0.08 * h)) and b['area'] < 0.35 * a['area']:
            mid = a['cx']
            n_feet = 1
        else:
            L = min(keep, key=lambda c: c['cx'])
            R = max(keep, key=lambda c: c['cx'])
            mid = (L['cx'] + R['cx']) / 2
            n_feet = len(keep)

    delta = abs(mid - body)
    thr = DISAGREE_FW * Fw

    if n_feet < 2 and had_wide:
        return body
    if delta <= thr:
        return mid
    if had_wide:
        return W_FEET_CONT * mid + W_BODY_CONT * body
    if had_contam:
        return 0.55 * mid + 0.45 * body
    return W_FEET * mid + W_BODY * body


def stance_cx_clip(alpha, fv, clip_name, frac=BAND_FRAC, mode='auto'):
    """Median stance x over the frames of one clip."""
    if mode == 'auto' and is_collapsed_clip(clip_name):
        mode = 'body'
    cw, ch = fv['cell']
    cols = fv['cols']
    cl = fv['clips'].get(clip_name)
    if not cl:
        return None
    a = alpha if alpha.dtype == bool else alpha >= ALPHA
    xs = []
    for i in range(cl['start'], cl['start'] + cl.get('count', 1)):
        t = a[(i // cols) * ch:(i // cols + 1) * ch, (i % cols) * cw:(i % cols + 1) * cw]
        if not t.any():
            continue
        x = stance_cx_frame(t, frac, mode=mode)
        if x is not None:
            xs.append(x)
    return float(np.median(xs)) if xs else None


def stance_cx_view(alpha, fv, frac=BAND_FRAC, skip=None, mode='auto'):
    """One pivot x for the view: median of locomotion-clip medians."""
    if skip is None:
        skip = tuple(cn for cn in fv.get('clips', {}) if cn not in LOCOMOTION)
    mids = []
    for cn in fv.get('clips', {}):
        if cn in skip:
            continue
        x = stance_cx_clip(alpha, fv, cn, frac, mode=mode)
        if x is not None:
            mids.append(x)
    if not mids:
        x = stance_cx_clip(alpha, fv, 'idle', frac, mode=mode) if 'idle' in fv.get('clips', {}) else None
        return x if x is not None else fv['cell'][0] / 2
    return float(np.median(mids))


def body_cx_clip(alpha, fv, clip_name='idle'):
    """Median torso centre over a clip (for the cross-view guard)."""
    return stance_cx_clip(alpha, fv, clip_name, mode='body')


def choose_view_pivots(view_data, mpp, force_body=False, jump_max=BODY_JUMP_M):
    """Pick per-view pivot x with the body-jump guard.

    view_data: dict view_key -> (feet_x, body_x) in the view's current tile coords.
    Returns dict view_key -> chosen pivot x.

    Prefer feet; if max pairwise |body_off| across views exceeds jump_max metres,
    switch the largest-|off| views to torso until the jump is within budget.
    """
    keys = list(view_data.keys())
    if not keys:
        return {}
    if force_body:
        return {k: view_data[k][1] for k in keys}

    choice = {k: 'feet' for k in keys}

    def offs():
        o = {}
        for k in keys:
            feet_x, body_x = view_data[k]
            piv = body_x if choice[k] == 'body' else feet_x
            o[k] = (body_x - piv) * mpp
        return o

    def max_jump(o):
        vs = list(o)
        if len(vs) < 2:
            return 0.0
        return max(abs(o[a] - o[b]) for a in vs for b in vs)

    o = offs()
    # Prefer dropping median-outlier feet views (asymmetric poses), then shrink
    # the remaining |off| range so clustered good-feet views (bone skirm back)
    # survive.
    OUTLIER_M = 0.08
    for _ in range(len(keys)):
        if max_jump(o) <= jump_max:
            break
        feet_keys = [k for k in keys if choice[k] == 'feet']
        if not feet_keys:
            break
        med = float(np.median([o[k] for k in feet_keys]))
        outliers = [k for k in feet_keys if abs(o[k] - med) > OUTLIER_M]
        if outliers:
            worst = max(outliers, key=lambda k: abs(o[k] - med))
        else:
            worst = max(feet_keys, key=lambda k: abs(o[k]))
        choice[worst] = 'body'
        o = offs()

    return {k: (view_data[k][1] if choice[k] == 'body' else view_data[k][0]) for k in keys}
