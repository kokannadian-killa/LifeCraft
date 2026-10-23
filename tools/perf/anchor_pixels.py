#!/usr/bin/env python3
"""r9: check ArtBot perch_px anchors against the real atlases (trees + buildings, desktop + phone, every view / sway frame):
the feet point must sit on opaque art (alpha at/just below the point) with open air above it (a raven can stand there).
Usage: python3 tools/perf/anchor_pixels.py   -> summary + worst offenders; exit 1 if > 2 % of anchors fail."""
import json, glob, os, sys
from PIL import Image
root = os.path.join(os.path.dirname(__file__), '..', '..', 'assets', 'sprites')
tot = bad = empty = missing = 0; worst = []; kinds = {}
for fj in sorted(glob.glob(root + '/trees/*/views/*/frames.json') + glob.glob(root + '/trees/*/views/*/phone/frames.json') +
                 glob.glob(root + '/buildings/*/views/*/frames.json') + glob.glob(root + '/buildings/*/views/*/phone/frames.json')):
    j = json.load(open(fj)); rel = os.path.relpath(fj, root)
    if 'perch_px' not in j: missing += 1; continue
    if not j['perch_px']: empty += 1; continue
    a = Image.open(os.path.join(os.path.dirname(fj), j['maps']['albedo'])).convert('RGBA').split()[3]; cw, ch = j['cell']; cols = j.get('cols', 1)
    frames = j.get('perch_px_frames') or [j['perch_px']]
    sc = cw / 320 if 'trees' in rel else cw / 256; air = max(2, round(6 * sc)); sol = max(1, round(2 * sc))
    for f, pts in enumerate(frames):
        ox, oy = (f % cols) * cw, (f // cols) * ch
        for (x, y) in pts:
            xi, yi = int(round(x)), int(round(y)); tot += 1
            below = max(a.getpixel((ox + min(cw - 1, max(0, xi + dx)), oy + min(ch - 1, max(0, yi + dy)))) for dx in (-1, 0, 1) for dy in range(0, sol + 2))
            above = max(a.getpixel((ox + min(cw - 1, max(0, xi + dx)), oy + max(0, yi - air - dy))) for dx in (-1, 0, 1) for dy in (0, 1))
            ok = below >= 128 and above < 128; k = rel.split('/')[0] + ('/phone' if '/phone/' in rel else '')
            kinds.setdefault(k, [0, 0]); kinds[k][0] += 1
            if not ok: bad += 1; kinds[k][1] += 1; worst.append((rel, f, (x, y), below, above))
print(f"anchors {tot}  fail {bad}  views with [] {empty}  views without perch_px {missing}")
for k, (n, b) in sorted(kinds.items()): print(f"  {k:16s} {n:5d} anchors, {b} fail")
for w in worst[:15]: print("  FAIL", w)
sys.exit(1 if tot and bad / tot > 0.02 else 0)
