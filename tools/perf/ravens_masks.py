# Map Bot r9: 64x64 alpha masks of every raven_v65 atlas cell -> /tmp/rmask.{bin,json} (for ravens_xfprobe.mjs)
import json, numpy as np
from PIL import Image
d = '/workspace/lifecraft/web-mapbot/assets/sprites/ravens/raven_v65/views/'
out, buf, off = {}, [], 0
for v in ['front', '34', 'side', 'back', 'below']:
    m = json.load(open(d + v + '/frames.json')); A = np.array(Image.open(d + v + '/atlas_albedo.webp').convert('RGBA'))[..., 3]
    n = max(c['start'] + c['count'] for c in m['clips'].values()); out[v] = {'off': off, 'n': n}
    for i in range(n):
        x = (i % m['cols']) * 192; y = (i // m['cols']) * 192
        buf.append(np.packbits((A[y:y + 192, x:x + 192] > 100).reshape(64, 3, 64, 3).any(axis=(1, 3)).flatten()))
    off += n
np.concatenate(buf).tofile('/tmp/rmask.bin'); json.dump(out, open('/tmp/rmask.json', 'w'))
