# Preview sheet: concept | 3D render, palette swatches and objective critique numbers -> out/<id>/sheet.png + critique.md
import json,sys,os,numpy as np,pygltflib as G
from PIL import Image,ImageDraw
HERE=os.path.dirname(os.path.abspath(__file__)); spec=json.load(open(sys.argv[1])); OUT=f"{HERE}/out/{spec['id']}"
th=Image.open(f'{OUT}/thumb.png').convert('RGB'); th.save(f'{OUT}/thumb.webp',quality=82)
con=Image.open(spec['concept']).convert('RGBA'); bg=Image.new('RGBA',con.size,(12,12,16,255)); bg.alpha_composite(con); con=bg.convert('RGB'); con.thumbnail((900,800))
def pal(im,mask=None):
    a=np.asarray(im.resize((128,128))).reshape(-1,3).astype(float); a=a[a.sum(1)>40]
    q=Image.fromarray(a.reshape(1,-1,3).astype(np.uint8)).quantize(5); p=q.getpalette()[:15]; cnt=sorted(q.getcolors(),reverse=True); return [tuple(p[i*3:i*3+3]) for _,i in cnt]
pc,pt=pal(con),pal(th)
def stats(im):
    a=np.asarray(im.convert('L')).astype(float); fg=a>25; return dict(brightness=round(a[fg].mean(),1),contrast=round(a[fg].std(),1),saturation=round(np.asarray(im.convert('HSV'))[...,1][fg].mean(),1))
sc,st=stats(con),stats(th)
W=con.width+th.width+40; sh=Image.new('RGB',(W,max(con.height,th.height)+170),(10,10,14)); d=ImageDraw.Draw(sh)
sh.paste(con,(10,10)); sh.paste(th,(con.width+30,10)); y=max(con.height,th.height)+20
for i,(p,lab) in enumerate(((pc,'concept'),(pt,'3D'))):
    d.text((10,y+i*50),lab,fill=(220,220,220))
    for j,col in enumerate(p): d.rectangle([80+j*60,y+i*50,130+j*60,y+i*50+40],fill=col)
g=G.GLTF2().load(f"{OUT}/{spec['id']}.glb"); kb=os.path.getsize(f"{OUT}/{spec['id']}.glb")//1024; info=json.load(open(f'{OUT}/info.json'))
txt=f"{spec['name']} | {spec['height_m']} m | {info['tris']} tris | {kb} KB | clips {[a.name for a in g.animations]}"
d.text((420,y+5),txt,fill=(230,200,150)); d.text((420,y+30),f"concept {sc}",fill=(180,180,180)); d.text((420,y+55),f"3D      {st}",fill=(180,180,180))
sh.save(f'{OUT}/sheet.png')
ok=lambda c:'PASS' if c else 'FAIL'
crit=f"""# Concept-match critique: {spec['name']}
Automatic checks
- size {kb} KB < 300: {ok(kb<300)}
- clips {[a.name for a in g.animations]}: {ok(set(a.name for a in g.animations)>={'idle','walk','attack','hit','death'})}
- brightness concept {sc['brightness']} vs 3D {st['brightness']} (aim within 25): {ok(abs(sc['brightness']-st['brightness'])<25)}
- saturation concept {sc['saturation']} vs 3D {st['saturation']} (aim within 30): {ok(abs(sc['saturation']-st['saturation'])<30)}
- contrast concept {sc['contrast']} vs 3D {st['contrast']}
Manual checks (fill in after viewing sheet.png side by side): silhouette | proportions (head ~1/7.5) | key shapes (crown, weapon, cloth) | palette & accent | eye glow | grime/wear | pose attitude
"""
open(f'{OUT}/critique.md','w').write(crit); print(txt); print(crit)
