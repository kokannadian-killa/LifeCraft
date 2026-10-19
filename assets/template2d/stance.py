"""v49 (QA-v48 N-a): shared stance-centre measure for repack (pivot x) and any QA/height helper.
Robust both-feet centre: bottom BAND_FRAC (15%) of the figure, then the mid of the outer edges of the
largest contact blobs (area >= RATIO of the biggest), so a cape hem tip, a flaming sword tip or a lone
hind foot does not own the pivot. Per-clip = median over that clip's frames; per-view pivot = median of
the per-clip medians across all non-death clips (one pivot, consistent across clips)."""
import numpy as np
from scipy import ndimage as nd
BAND_FRAC = 0.15
RATIO = 0.35
ALPHA = 102   # runtime alphaTest 0.4
def stance_cx_frame(tile, frac=BAND_FRAC, ratio=RATIO):
    """tile: HxW bool or uint8/float alpha. Returns stance x in tile coords, or None."""
    on = tile if tile.dtype == bool else tile >= ALPHA
    ys = np.nonzero(on.any(1))[0]
    if not len(ys): return None
    top, bot = int(ys.min()), int(ys.max())
    h = bot - top + 1
    nb = max(3, int(frac * h))
    band = on[bot - nb:bot + 1]
    cols = band.any(0)
    lab, k = nd.label(cols)
    if k == 0: return None
    blobs = []
    for i in range(1, k + 1):
        xs = np.nonzero(lab == i)[0]
        if xs.size < 2: continue
        blobs.append((int(xs.min()), int(xs.max()), int(band[:, xs].sum())))
    if not blobs:
        fx = np.nonzero(cols)[0]
        return float((fx.min() + fx.max() + 1) / 2)
    blobs.sort(key=lambda b: -b[2])
    big = [b for b in blobs if b[2] >= blobs[0][2] * ratio]
    if len(big) >= 2:
        L = min(big, key=lambda b: b[0]); R = max(big, key=lambda b: b[1])
        return float((L[0] + R[1] + 1) / 2)
    return float((big[0][0] + big[0][1] + 1) / 2)
def stance_cx_clip(alpha, fv, clip_name, frac=BAND_FRAC, ratio=RATIO):
    """Median stance x over the frames of one clip. alpha = full atlas HxW alpha uint8/bool."""
    cw, ch = fv['cell']; cols = fv['cols']
    cl = fv['clips'].get(clip_name)
    if not cl: return None
    a = alpha if alpha.dtype == bool else alpha >= ALPHA
    xs = []
    for i in range(cl['start'], cl['start'] + cl.get('count', 1)):
        t = a[(i // cols) * ch:(i // cols + 1) * ch, (i % cols) * cw:(i % cols + 1) * cw]
        if not t.any(): continue
        x = stance_cx_frame(t, frac, ratio)
        if x is not None: xs.append(x)
    return float(np.median(xs)) if xs else None
def stance_cx_view(alpha, fv, frac=BAND_FRAC, ratio=RATIO, skip=('death', 'die')):
    """One pivot x for the view: median of per-clip medians over all non-skipped clips."""
    mids = []
    for cn in fv.get('clips', {}):
        if cn in skip: continue
        x = stance_cx_clip(alpha, fv, cn, frac, ratio)
        if x is not None: mids.append(x)
    if not mids:
        # fall back to idle-only or cell centre
        x = stance_cx_clip(alpha, fv, 'idle', frac, ratio) if 'idle' in fv.get('clips', {}) else None
        return x if x is not None else fv['cell'][0] / 2
    return float(np.median(mids))
