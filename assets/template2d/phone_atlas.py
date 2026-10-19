# 128-px phone variants: every enemy view atlas scaled so the cell's longer side is <=128 px -> views/<v>/phone/ (+ frames.json), root frames.json gets "phone": true.
import json, glob, os
from PIL import Image
tot0=tot1=0
import sys
for fj in glob.glob(sys.argv[1] if len(sys.argv)>1 else '/workspace/lifecraft/art/sprites/hordes/*/*/views/*/frames.json'):
    d=os.path.dirname(fj); m=json.load(open(fj)); cw,ch=m['cell']; s=min(1,128/max(cw,ch))
    os.makedirs(d+'/phone',exist_ok=True); m2=dict(m); m2['cell']=[round(cw*s),round(ch*s)]; m2['atlas']=[m2['cell'][0]*m['cols'],m2['cell'][1]*m['rows']]; m2['pivot_px']=[round(m['pivot_px'][0]*s,2),round(m['pivot_px'][1]*s,2)] if m.get('pivot_px') else [m2['cell'][0]/2,m2['cell'][1]]   # v46: keep the real (repacked) pivot
    for k,f in m['maps'].items():
        im=Image.open(f'{d}/{f}'); tot0+=os.path.getsize(f'{d}/{f}')
        w,h=m2['atlas'] if k=='albedo' else (max(1,int(m2['atlas'][0]*im.width/m['atlas'][0])),max(1,int(m2['atlas'][1]*im.height/m['atlas'][1])))
        im=im.resize((w,h),Image.LANCZOS); q={'albedo':55,'normal':55,'emissive':45}[k]
        im.save(f'{d}/phone/{f}',quality=q,alpha_quality=45,method=6) if k=='albedo' else im.convert('RGB').save(f'{d}/phone/{f}',quality=q,method=6); tot1+=os.path.getsize(f'{d}/phone/{f}')
    json.dump(m2,open(f'{d}/phone/frames.json','w'),indent=1)
for fj in glob.glob('/workspace/lifecraft/art/sprites/hordes/*/*/frames.json'):
    m=json.load(open(fj)); m['phone']={'note':'views/<v>/phone/ has the same frames.json/maps with cells <=128 px; load dir+view.dir+"phone/"'}; json.dump(m,open(fj,'w'),indent=1)
print('full MB %.1f phone MB %.1f'%(tot0/2**20,tot1/2**20))
