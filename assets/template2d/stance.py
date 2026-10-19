"""v52 (QA-v51 N-f): shared stance-centre for repack pivot x.

Foot blobs are labelled in 2-D (connected components on the bottom-band alpha),
not a column projection. Thin tips and very-wide horizontal strips (cape hem /
tail / blade) are rejected. When ≥2 clean leg-like blobs remain (bipeds and
quadrupeds), stance prefers the foot mid (outermost of up to four lowest-
reaching). Torso fallback is reserved for occluded / cape-tail-blade merges.
When clean feet and torso disagree by more than ~0.12 of figure width (~0.15 m),
blend them, weighted toward the feet.

Per-clip = median over that clip's frames. Per-view pivot (stance_cx_view) =
median of locomotion clips only (idle/walk/run) — injured is measured with its
own per-clip median and re-centred onto the view pivot during unify.
"""
import numpy as np
from scipy import ndimage as nd

BAND_FRAC = 0.15
ALPHA = 102  # runtime alphaTest 0.4
LOCOMOTION = ('idle', 'walk', 'run')
# disagree threshold as fraction of figure opaque width (~0.15 m on typical chars)
DISAGREE_FW = 0.08
# blend weights when feet and body disagree (prefer feet)
W_FEET, W_BODY = 0.75, 0.25
# body-heavy blend when cape/tail/blade contamination was detected
W_FEET_CONT, W_BODY_CONT = 0.30, 0.70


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
        # cape hem / tail / blade: flat and spanning a large fraction of the figure
        return b['asp'] >= 3.0 and b['span'] >= int(0.35 * Fw)

    def is_contam(b):
        # mass above the foot contact pulls the blob centre (cape draped over a boot)
        return (abs(b['cx_all'] - b['cx']) > 0.06 * Fw
                and b['span'] >= int(0.45 * Fw))

    had_wide = any(is_wide(b) for b in blobs)
    had_contam = any(is_contam(b) for b in blobs if not is_thin(b))
    merged = had_wide or had_contam

    legs = [b for b in blobs if not is_thin(b) and not is_wide(b)]
    if not legs:
        # only wide / empty → torso (feet occluded or merged)
        return _body_cx(on, top, bot, h)

    # lowest-reaching first; keep up to 4 for quadrupeds
    legs.sort(key=lambda b: (-b['lowest'], -b['area']))
    body = _body_cx(on, top, bot, h)

    # drop tiny leftovers after a mega was removed (weapon tip alone)
    if had_wide and max(c['area'] for c in legs) < max(20, int(0.06 * Fw * nb)):
        return body

    keep = legs[:min(4, len(legs))]
    if len(keep) == 1:
        mid = keep[0]['cx']
        n_feet = 1
    else:
        a, b = keep[0], keep[1]
        # second much higher and much smaller → single planted foot
        if (a['lowest'] - b['lowest']) > max(6, int(0.08 * h)) and b['area'] < 0.35 * a['area']:
            mid = a['cx']
            n_feet = 1
        else:
            # outermost of the kept lowest-reaching blobs
            L = min(keep, key=lambda c: c['cx'])
            R = max(keep, key=lambda c: c['cx'])
            span_lr = max(c['hi'] for c in keep) - min(c['lo'] for c in keep)
            mid = (L['cx'] + R['cx']) / 2
            n_feet = len(keep)
            # extreme span with a merge flag: still keep mid but mark merged for body-heavy blend
            if span_lr >= 0.70 * Fw and merged:
                pass  # mid kept; merged already True → body-heavy blend below

    delta = abs(mid - body)
    thr = DISAGREE_FW * Fw

    # No clean pair and a wide strip was seen → torso (feet occluded)
    if n_feet < 2 and had_wide:
        return body

    # Clean feet (or a solid single plant) close to torso → feet
    if delta <= thr:
        return mid

    # Disagree: blend. Wide cape/tail/blade merges lean on the torso so
    # cross-view body IoU stays tight (Leviathan / Belial / Beelzebub).
    # Mild contamination and clean feet lean on the feet.
    if had_wide:
        return W_FEET_CONT * mid + W_BODY_CONT * body
    if had_contam:
        return 0.55 * mid + 0.45 * body
    return W_FEET * mid + W_BODY * body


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
