"""Paint + pack a build25d asset: painterly Kuwahara pass on albedo (keeps the 3D form, loses the CG look), template readability lift
(cool rim, lifted midtones), webp atlases per view, 50% phone atlases (views/<v>/phone/), manifest entry. usage: paint25d.py <asset_dir> <category> <name>"""
import sys, os, json, numpy as np, subprocess
from PIL import Image
from scipy import ndimage as nd
sys.path.insert(0,'/workspace/lifecraft/art/template2d'); import readability
R='/workspace/lifecraft/art/sprites'
def kuwahara(rgb,r=2):
    out=np.zeros_like(rgb); best=np.full(rgb.shape[:2],1e9); g=rgb.mean(2)
    for dy in (-r,0):
        for dx in (-r,0):
            k=r+1; m=nd.uniform_filter(rgb,(k,k,1)); m=np.roll(m,(-(dy+r//2+ (0 if dy else 0)),-(dx+r//2)),(0,1))
            v=nd.uniform_filter(g*g,k)-nd.uniform_filter(g,k)**2; v=np.roll(v,(-(dy+r//2),-(dx+r//2)),(0,1))
            sel=v<best; best=np.where(sel,v,best); out[sel]=m[sel]
    return out
def paint(p):
    a=np.asarray(Image.open(p).convert('RGBA')).astype(float); A=a[...,3:]/255
    rgb=a[...,:3]; k=kuwahara(rgb,2); rgb=rgb*.35+k*.65
    o=np.dstack([rgb,a[...,3]]).clip(0,255).astype(np.uint8); o=readability.apply(o,{'mid_lift':8.0,'rim':.15,'bone_boost':0.0})
    Image.fromarray(o).save(p)
d,cat,name=sys.argv[1:4]; root=json.load(open(f'{d}/frames.json')); views=list(root.get('views',{}) or {'front':0})
dirs=[f'{d}/views/{v}' for v in views]; kb=0; pk=0
for vd in dirs:
    m=json.load(open(f'{vd}/frames.json'))
    if not m.get('painted'): paint(f'{vd}/_png/atlas_albedo.png'); m['painted']=True; json.dump(m,open(f'{vd}/frames.json','w'),indent=1)
    subprocess.run([sys.executable,f'{R}/tools/pack.py',vd,cat,f'__tmp_{name}'],check=True,capture_output=True)
    # phone: 50% (cells 128 for 256 buildings, 96 for trees)
    pd=f'{vd}/phone'; os.makedirs(pd,exist_ok=True); m2=dict(m); m2['cell']=[c//2 for c in m['cell']]; m2['atlas']=[c//2 for c in m['atlas']]; m2['pivot_px']=[p/2 for p in m['pivot_px']]; m2['m_per_px']=m['m_per_px']*2
    for k_,f in m['maps'].items():
        im=Image.open(f'{vd}/{f}'); im.resize((im.width//2,im.height//2),Image.LANCZOS).save(f'{pd}/{f}',quality=62,method=6)
    json.dump(m2,open(f'{pd}/frames.json','w'),indent=1)
    kb+=sum(os.path.getsize(f'{vd}/{f}') for f in m['maps'].values())/1024; pk+=sum(os.path.getsize(f'{pd}/{f}') for f in m['maps'].values())/1024
    th=f'{vd}/thumb.webp'
root['phone']={'note':'views/<v>/phone/ = 50% atlases, same frames.json fields'}; json.dump(root,open(f'{d}/frames.json','w'),indent=1)
if os.path.exists(f'{dirs[0]}/thumb.webp'): Image.open(f'{dirs[0]}/thumb.webp').save(f'{d}/thumb.webp')
M=json.load(open(f'{R}/manifest.json')); M['entries'].pop(f'{cat}/__tmp_{name}',None)
M['entries'][f'{cat}/{name}']={'category':cat,'name':name,'dir':f'{cat}/{name}/','frames':'frames.json','clips':list(root['clips']),'additive':False,
  'views':views,'size_m':root.get('size_m'),'height_m':root.get('height_m'),'kb':round(kb,1),'phone_kb':round(pk,1),'thumb':'thumb.webp','style':'painted 2.5D (pre-rendered + paint25d)'}
json.dump(M,open(f'{R}/manifest.json','w'),indent=1); print(name,'KB',round(kb,1),'phone',round(pk,1))
