"""Lily perf: re-encode oversized terrain WebPs (assets/terrain/**) as lossy WebP at the same path (no code change).
terrain/extra was lossless (bark/hedge/fence normals 2.6-3 MB each at 1024 px); the main sets used near-lossless quality.
Albedo q86, normal q90 (renormalised RGB stays within the lossy error a lit tiling ground hides), alpha kept lossless.
Only replaces a file when the new one is >= 30 % smaller. Run from the web root: python tools/perf/recompress_terrain.py [--dry]"""
import io, sys
from pathlib import Path
from PIL import Image
DRY = '--dry' in sys.argv; tot0 = tot1 = 0
for p in sorted(Path('assets/terrain').rglob('*.webp')):
    b0 = p.read_bytes(); im = Image.open(io.BytesIO(b0)); im.load()
    q = 90 if 'normal' in p.name else 86
    out = io.BytesIO(); kw = dict(quality=q, method=6)
    if im.mode == 'RGBA': kw.update(alpha_quality=100, exact=True)
    else: im = im.convert('RGB')
    im.save(out, 'WEBP', **kw); b1 = out.getvalue()
    keep = len(b1) <= 0.7 * len(b0)
    print(f"{'re' if keep else '--'} {p} {im.size} {len(b0)//1024}K -> {len(b1)//1024}K")
    if keep: tot0 += len(b0); tot1 += len(b1); (None if DRY else p.write_bytes(b1))
print(f'total {tot0/1048576:.1f} MB -> {tot1/1048576:.1f} MB', '(dry)' if DRY else '')
