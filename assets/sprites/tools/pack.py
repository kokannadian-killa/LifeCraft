# artvenv side: _png atlases -> webp (phone-light), thumb, manifest entry. usage: pack.py <asset_dir> <category> <name> [q]
import sys, os, json
from PIL import Image
d,cat,name=sys.argv[1:4]; q=int(sys.argv[4]) if len(sys.argv)>4 else 70
m=json.load(open(f'{d}/frames.json')); sizes={}
for k,f in m['maps'].items():
    p=f"{d}/_png/{f.replace('.webp','.png')}"
    if not os.path.exists(p): continue
    im=Image.open(p)
    if k=='albedo': im.save(f'{d}/{f}',quality=q,alpha_quality=60,method=6)
    elif k=='normal': im.convert('RGB').save(f'{d}/{f}',quality=max(q-10,50),method=6)
    else:
        im=im.convert('RGBA')
        if m.get('additive'): bg=Image.new('RGBA',im.size,(0,0,0,255)); bg.alpha_composite(im); im=bg.convert('RGB')
        else: im=im.convert('RGB')
        im.save(f'{d}/{f}',quality=max(q-15,45),method=6)
    sizes[k]=os.path.getsize(f'{d}/{f}')
a=Image.open(f"{d}/_png/{m['maps']['albedo'].replace('.webp','.png')}").convert('RGBA'); cw,ch=m['cell']
c0=m['clips'][m.get('thumb_clip',list(m['clips'])[0])]['start']; r,c=divmod(c0,m['cols'])
a.crop((c*cw,r*ch,(c+1)*cw,(r+1)*ch)).save(f'{d}/thumb.webp',quality=85)
man='/workspace/lifecraft/art/sprites/manifest.json'; M=json.load(open(man)) if os.path.exists(man) else {'format':'frames.json v1 (see art/sprites/README.md)','entries':{}}
M['entries'][f'{cat}/{name}']={'category':cat,'name':name,'dir':f'{cat}/{name}/','frames':'frames.json','clips':list(m['clips']),
  'additive':bool(m.get('additive')),'views':m.get('views',{'34':'default'}),'height_m':m.get('height_m'),'kb':round(sum(sizes.values())/1024,1),'thumb':'thumb.webp'}
json.dump(M,open(man,'w'),indent=1); print(name,'KB',round(sum(sizes.values())/1024,1))
