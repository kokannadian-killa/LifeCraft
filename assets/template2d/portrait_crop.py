"""v46 (QA-v44 M9): bust portrait.webp (512) cropped from the front sprite for entities with no painted portrait (players, NPCs), + manifest .portrait.
usage: portrait_crop.py <manifest key>...   (key like player/sorcerer or npcs/moss)"""
import sys,os,json,numpy as np
from PIL import Image,ImageFilter
R='/workspace/lifecraft/art/sprites'; M=json.load(open(f'{R}/manifest.json'))
for k in sys.argv[1:]:
    e=M['entries'][k]; d=f'{R}/{e.get("dir",k+"/")}'; src=next(p for p in (f'{d}views/front/sprite.png',f'{d}sprite.png') if os.path.exists(p))
    im=Image.open(src).convert('RGBA'); a=np.asarray(im)[...,3]>100; ys,xs=np.nonzero(a); y0,y1=ys.min(),ys.max(); H=y1-y0
    tor=a[y0+int(H*.12):y0+int(H*.30)]; cx=int(np.median(np.nonzero(tor)[1]))   # torso centre (staffs/axes held to the side don't move it)
    band=a[:,max(0,cx-int(H*.07)):cx+int(H*.07)]; hy=np.nonzero(band.any(1))[0].min()   # head top above the torso
    s=int(H*.30); yy=max(0,hy-int(s*.10))
    x0=cx-s//2
    crop=im.crop((x0,yy,x0+s,yy+s)).resize((512,512),Image.LANCZOS)
    bg=Image.new('RGBA',(512,512)); g=np.zeros((512,512,4),np.uint8); Y,X=np.mgrid[:512,:512]; r=np.sqrt((X-256)**2+(Y-220)**2)/360
    for c,v in enumerate((58,50,48)): g[...,c]=np.clip(v*(1-r*.75),8,255)
    g[...,3]=255; bg=Image.fromarray(g); bg.alpha_composite(crop)
    bg.convert('RGB').save(f'{d}portrait.webp',quality=86); e['portrait']='portrait.webp'; print(k,'portrait',src.rsplit('/',3)[-3:])
json.dump(M,open(f'{R}/manifest.json','w'),indent=1)
