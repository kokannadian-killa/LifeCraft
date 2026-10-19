"""Holy Knight halo: soft emissive glow on the thin halo ring (warm bright pixels in the head zone of every cell) + faint bloom in albedo. usage: halo_glow.py <sprite_dir>"""
import sys, glob, json, numpy as np
from PIL import Image, ImageFilter
for fj in glob.glob(sys.argv[1]+'/views/*/frames.json'):
    vd=fj.rsplit('/',1)[0]; m=json.load(open(fj)); cw,ch=m['cell']
    A=Image.open(f'{vd}/atlas_albedo.webp').convert('RGBA'); a=np.asarray(A).astype(float); H,W=a.shape[:2]
    yy=(np.arange(H)%ch)[:,None]/ch; zone=(yy<.24)
    hal=(a[...,3]>110)&(a[...,:3].max(2)>150)&((a[...,0]-a[...,2])>35)&zone
    mk=Image.fromarray((hal*255).astype(np.uint8)).filter(ImageFilter.MaxFilter(3))
    glow=np.asarray(mk.filter(ImageFilter.GaussianBlur(max(2,cw/40)))).astype(float)/255; glow=np.clip(glow*2.2,0,1)
    gold=np.array([255,214,120.])
    # albedo: faint bloom (only adds alpha around the ring)
    a2=a.copy(); bl=glow*.55; a2[...,:3]=a[...,:3]*(1-bl[...,None]*.4)+gold*bl[...,None]*.4; a2[...,3]=np.maximum(a[...,3],bl*170)
    Image.fromarray(a2.clip(0,255).astype(np.uint8)).save(f'{vd}/atlas_albedo.webp',quality=52,alpha_quality=45,method=6)
    E=Image.open(f'{vd}/atlas_emissive.webp').convert('RGBA'); g2=np.asarray(Image.fromarray((glow*255).astype(np.uint8)).resize(E.size,Image.BILINEAR)).astype(float)/255
    e=np.asarray(E).astype(float); e[...,:3]=np.maximum(e[...,:3],gold*g2[...,None]); e[...,3]=np.maximum(e[...,3],g2*255)
    Image.fromarray(e.clip(0,255).astype(np.uint8)).save(f'{vd}/atlas_emissive.webp',quality=45,method=6); print(vd,int(hal.sum()))
