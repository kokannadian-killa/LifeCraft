#!/usr/bin/env python3
# usage: ravens_highlight.py <r9 run dir> <out stem> [take] [ingame]
# ingame: frames from round9-ravens-ingame.gif (the real map screen, cropped around the flock; the shoot screenshots it every 3rd
# sample in flight, every sample while perched) instead of the chase lens
# ~10 s highlight from a r9 full run: bank -> landing on a branch -> caw -> takeoff (chase-lens frames = the map camera's own view, cropped)
import json, sys, subprocess, shutil
from pathlib import Path
from PIL import Image, ImageDraw
R = Path(sys.argv[1]); out = Path(sys.argv[2]); L = json.load(open(R / 'round9-ravens.json')); F = R / 'round9-ravens-frames'
b = [s['birds'][0] for s in L]; n = len(b)
def runs(pred):
    out, i = [], 0
    while i < n:
        if pred(i):
            j = i
            while j + 1 < n and pred(j + 1): j += 1
            out.append((i, j)); i = j + 1
        else: i += 1
    return out
land = [r for r in runs(lambda i: b[i]['mode'] == 'land')]
caw = [r for r in runs(lambda i: b[i]['mode'] == 'perched' and b[i]['clip'] == 'caw')]
tko = [r for r in runs(lambda i: b[i]['mode'] == 'takeoff')]
bank = [r for r in runs(lambda i: b[i]['mode'] != 'perched' and abs(b[i]['bank'] or 0) > 0.2) if r[1] - r[0] >= 6]
print('land', land, 'caw', caw, 'takeoff', tko, 'bank', bank[:8])
segs = []
l0 = land[0]; bk = [r for r in bank if r[1] < l0[0]] or bank
B = max(bk, key=lambda r: r[1] - r[0]); m = (B[0] + B[1]) // 2; segs.append(('bank', max(0, m - 13), m + 13))
segs.append(('landing on a branch', l0[0] - 8, l0[1] + 8))
c = [r for r in caw if r[0] > l0[1]][0]; segs.append(('caw', c[0] - 3, c[1] + 3))
t = [r for r in tko if r[0] > c[1]][0]; segs.append(('takeoff', t[0] - 4, min(n - 1, t[1] + 24)))
# take mode (argv[3] == 'take'): ONE contiguous range, no edit cuts - from the last bank before the landing to the climb-out
# after the takeoff (every r9 sample is 1/12 s of game time, so 12 fps plays it in real time); the caption names the beat
if len(sys.argv) > 3 and sys.argv[3] == 'take':
    s0 = max(0, bk[-1][0] - 2); e0 = min(n - 1, t[1] + 30)
    def beat(i):
        m, c = b[i]['mode'], b[i]['clip']
        return 'landing on a branch' if m == 'land' else c if m == 'perched' and c in ('caw', 'hop') else 'perched' if m == 'perched' else 'takeoff' if m == 'takeoff' else 'bank' if abs(b[i]['bank'] or 0) > 0.2 else 'climb-out' if m == 'climb' else 'flight'
    segs = [(None, s0, e0)]
print(segs, 'frames', sum(e - s + 1 for _, s, e in segs))
IG = None
if 'ingame' in sys.argv[3:]:
    from PIL import ImageSequence
    IG = [f.convert('RGB') for f in ImageSequence.Iterator(Image.open(R / 'round9-ravens-ingame.gif'))]
tmp = out.parent / (out.stem + '-tmp'); shutil.rmtree(tmp, ignore_errors=True); tmp.mkdir(parents=True)
k = 0; ims = []
for name, s, e in segs:
    for i in range(s, e + 1):
        im = (IG[i].copy() if IG else Image.open(F / f'{i:04d}.png').convert('RGB')); d = ImageDraw.Draw(im)
        d.text((14, 12), name if name is not None else beat(i) + '  (one continuous take, real time)', fill=(200, 196, 188)); im.save(tmp / f'{k:04d}.png'); ims.append(im.resize((640, 480), Image.LANCZOS)); k += 1
subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-framerate', '12', '-i', str(tmp / '%04d.png'), '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-crf', '18', str(out.with_suffix('.mp4'))], check=True)
ims[0].save(out.with_suffix('.gif'), save_all=True, append_images=ims[1:], duration=83, loop=0, optimize=True)
shutil.rmtree(tmp); print('wrote', out.with_suffix('.mp4'), out.with_suffix('.gif'), k, 'frames', '%.1f s' % (k / 12))
