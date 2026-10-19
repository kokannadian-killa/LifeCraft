"""v51 (QA-v50 N-a / L5): shared stance-centre for repack pivot x.

Foot blobs are labelled in 2-D (connected components on the bottom-band alpha),
not a column projection, so tails / capes / weapon tips that only touch a foot
in a 1-D projection do not merge with it. The two lowest-reaching leg-like
blobs are kept; thin tips and very-wide horizontal strips (tail, cape hem,
blade) are rejected. Stance = mid of those two (foot-weighted). If the mid
lands far from the torso mass (25–70% of figure height), fall back to the
torso centre so cross-view body IoU stays tight.

Per-clip = median over that clip's frames. Per-view pivot (stance_cx_view) =
median of locomotion clips only (idle/walk/run) — injured is measured with its
own per-clip median and re-centred onto the view pivot during unify.
"""
import numpy as np
from scipy import ndimage as nd

BAND_FRAC = 0.15
ALPHA = 102  # runtime alphaTest 0.4
LOCOMOTION = ('idle', 'walk', 'run')


def _body_cx(on, top, bot, h):
    ys, xs = np.nonzero(on)
    sel = (ys >= bot - 0.70 * h) & (ys <= bot - 0.25 * h)
    return float(xs[sel].mean()) + 0.5 if sel.any() else float(xs.mean()) + 0.5


def stance_cx_frame(tile, frac=BAND_FRAC):
    """tile: HxW bool or alpha. Returns stance x in tile coords, or None."""
    on = tile if tile.dtype == bool else tile >= ALPHA
    ys = np.nonzero(on.any(1))[0]
    if not len(ys):
        return None
    top, bot = int(ys.min()), int(ys.max())
    H, W = on.shape
    h = bot - top + 1
    # thresholds use the figure's opaque width, not the cell width (cell grows in repack)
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
        # foot-weighted cx: mean x of pixels in the blob's lowest 30% of its height
        y_cut = yy.max() - max(1, int(0.30 * ht))
        foot_x = xx[yy >= y_cut]
        cx = float(foot_x.mean()) + 0.5
        blobs.append(dict(
            cx=cx, lo=lo, hi=hi, span=span, ht=ht, area=area, asp=asp, lowest=lowest))
    if not blobs:
        return _body_cx(on, top, bot, h)

    def is_thin(b):
        return b['area'] < max(20, int(0.015 * Fw * nb)) or b['span'] <= 2

    def is_wide(b):
        # cape hem / tail / blade: flat and spanning a large fraction of the figure
        return b['asp'] >= 3.2 and b['span'] >= int(0.35 * Fw)

    legs = [b for b in blobs if not is_thin(b) and not is_wide(b)]
    if not legs:
        legs = [b for b in blobs if not is_wide(b)] or blobs
    # two lowest-reaching (highest lowest-y), break ties by area
    legs.sort(key=lambda b: (-b['lowest'], -b['area']))
    body = _body_cx(on, top, bot, h)
    if len(legs) == 1:
        mid = legs[0]['cx']
    else:
        a, b = legs[0], legs[1]
        # second much higher and much smaller → single planted foot
        if (a['lowest'] - b['lowest']) > max(6, int(0.08 * h)) and b['area'] < 0.35 * a['area']:
            mid = a['cx']
        elif (max(a['hi'], b['hi']) - min(a['lo'], b['lo'])) >= 0.55 * Fw:
            # pair spans most of the figure (foot + far tip / tail residue)
            return body
        else:
            mid = (a['cx'] + b['cx']) / 2
    # mid far from torso (weapon / cape residue still pulling) → torso
    if abs(mid - body) > 0.05 * Fw:
        return body
    return mid


def stance_cx_clip(alpha, fv, clip_name, frac=BAND_FRAC):
    """Median stance x over the frames of one clip."""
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
        x = stance_cx_frame(t, frac)
        if x is not None:
            xs.append(x)
    return float(np.median(xs)) if xs else None


def stance_cx_view(alpha, fv, frac=BAND_FRAC, skip=None):
    """One pivot x for the view: median of locomotion-clip medians (idle/walk/run).
    Injured/attack/hit are excluded so a collapsed pose does not pull the pivot;
    unify re-centres those frames onto this pivot separately."""
    if skip is None:
        skip = tuple(cn for cn in fv.get('clips', {}) if cn not in LOCOMOTION)
    mids = []
    for cn in fv.get('clips', {}):
        if cn in skip:
            continue
        x = stance_cx_clip(alpha, fv, cn, frac)
        if x is not None:
            mids.append(x)
    if not mids:
        x = stance_cx_clip(alpha, fv, 'idle', frac) if 'idle' in fv.get('clips', {}) else None
        return x if x is not None else fv['cell'][0] / 2
    return float(np.median(mids))
