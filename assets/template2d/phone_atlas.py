# 128-px phone variants: every enemy view atlas scaled so the cell's longer side is <=128 px -> views/<v>/phone/ (+ frames.json), root frames.json gets "phone": true.
import json, glob, os
from PIL import Image
tot0=tot1=0
import sys
for fj in glob.glob(sys.argv[1] if len(sys.argv)>1 else '/workspace/lifecraft/art/sprites/hordes/*/*/views/*/frames.json'):
    # v48 (QA-v47 N2): scale every full-size TILE (no re-crop, no whole-atlas resample that drifts by the cell rounding), pivot scaled by the
    # exact per-axis factor -> normalised pivot and feet are identical to the full atlas
    d=os.path.dirname(fj); m=json.load(open(fj)); cw,ch=m['cell']; s=min(1,128/max(cw,ch)); ncw,nch=max(1,round(cw*s)),max(1,round(ch*s)); sx,sy=ncw/cw,nch/ch
    n=max(c['start']+c['count'] for c in m['clips'].values()); cols=m['cols']; rows=m['rows']
    os.makedirs(d+'/phone',exist_ok=True); m2=dict(m); m2['cell']=[ncw,nch]; m2['atlas']=[ncw*cols,nch*rows]
    px,py=m.get('pivot_px') or [cw/2,ch]; m2['pivot_px']=[round(px*sx,3),round(py*sy,3)]
    for k,f in m['maps'].items():
        im=Image.open(f'{d}/{f}'); tot0+=os.path.getsize(f'{d}/{f}'); A=m['atlas']; fx_,fy_=im.width/A[0],im.height/A[1]   # aux maps may be half-res
        mode='RGBA' if k=='albedo' else 'RGB'; im=im.convert(mode); tw,th=cw*fx_,ch*fy_; ow,oh=max(1,round(ncw*fx_)),max(1,round(nch*fy_))
        out=Image.new(mode,(ow*cols,oh*rows),(0,0,0,0) if mode=='RGBA' else ((128,128,255) if k=='normal' else (0,0,0)))
        for t in range(n):
            c_,r_=t%cols,t//cols; tile=im.crop((round(c_*tw),round(r_*th),round((c_+1)*tw),round((r_+1)*th))).resize((ow,oh),Image.LANCZOS); out.paste(tile,(c_*ow,r_*oh))
        q={'albedo':55,'normal':55,'emissive':45}.get(k,55)
        out.save(f'{d}/phone/{f}',quality=q,alpha_quality=45,method=6) if k=='albedo' else out.save(f'{d}/phone/{f}',quality=q,method=6); tot1+=os.path.getsize(f'{d}/phone/{f}')
    json.dump(m2,open(f'{d}/phone/frames.json','w'),indent=1)
for fj in glob.glob('/workspace/lifecraft/art/sprites/hordes/*/*/frames.json'):
    m=json.load(open(fj)); m['phone']={'note':'views/<v>/phone/ has the same frames.json/maps with cells <=128 px; load dir+view.dir+"phone/"'}; json.dump(m,open(fj,'w'),indent=1)
print('full MB %.1f phone MB %.1f'%(tot0/2**20,tot1/2**20))
