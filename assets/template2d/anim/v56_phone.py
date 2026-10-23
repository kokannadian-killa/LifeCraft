"""re-derive views/<v>/phone/ for the given view dirs with phone_atlas.py's per-tile rule (no root/horde frames.json side effects)."""
import json, os, sys
from PIL import Image
for d in sys.argv[1:]:
    m=json.load(open(d+'/frames.json')); cw,ch=m['cell']; s=min(1,128/max(cw,ch)); ncw,nch=max(1,round(cw*s)),max(1,round(ch*s)); sx,sy=ncw/cw,nch/ch
    n=max(c['start']+c['count'] for c in m['clips'].values()); cols,rows=m['cols'],m['rows']
    m2=dict(m); m2['cell']=[ncw,nch]; m2['atlas']=[ncw*cols,nch*rows]; px,py=m.get('pivot_px') or [cw/2,ch]; m2['pivot_px']=[round(px*sx,3),round(py*sy,3)]
    for k,f in m['maps'].items():
        im=Image.open(f'{d}/{f}'); A=m['atlas']; fx_,fy_=im.width/A[0],im.height/A[1]
        mode='RGBA' if k=='albedo' else 'RGB'; im=im.convert(mode); tw,th=cw*fx_,ch*fy_; ow,oh=max(1,round(ncw*fx_)),max(1,round(nch*fy_))
        out=Image.new(mode,(ow*cols,oh*rows),(0,0,0,0) if mode=='RGBA' else ((128,128,255) if k=='normal' else (0,0,0)))
        for t in range(n):
            c_,r_=t%cols,t//cols; out.paste(im.crop((round(c_*tw),round(r_*th),round((c_+1)*tw),round((r_+1)*th))).resize((ow,oh),Image.LANCZOS),(c_*ow,r_*oh))
        q={'albedo':55,'normal':55,'emissive':45}[k]
        out.save(f'{d}/phone/{f}',quality=q,alpha_quality=45,method=6) if k=='albedo' else out.save(f'{d}/phone/{f}',quality=q,method=6)
    json.dump(m2,open(f'{d}/phone/frames.json','w'),indent=1); print(d,m2['cell'],m2['pivot_px'])
