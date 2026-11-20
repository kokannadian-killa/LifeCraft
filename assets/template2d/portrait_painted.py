"""v70: haunt-card portrait from a PAINTED gen (mimic, ravens): rembg isnet matte, v48 crop rule (content bbox x1.18 + 4, centred),
composited on the v48 dark radial portrait bg (portrait_haunt.py), 512 webp q86. usage: portrait_painted.py gen.jpg out.webp [gain] [saturation]"""
def bg(S):
    y,x=np.mgrid[:S,:S]; r=np.hypot(x-S/2,y-S*.45)/(S*.75); v=(1-r.clip(0,1))**1.5
    return np.stack([18+30*v,16+26*v,20+30*v],-1)
import sys,numpy as np
from PIL import Image, ImageEnhance
from rembg import remove,new_session
im=Image.open(sys.argv[1]).convert('RGB'); g=float(sys.argv[3]) if len(sys.argv)>3 else 1; sat=float(sys.argv[4]) if len(sys.argv)>4 else 1
m=np.asarray(remove(im,session=new_session('isnet-general-use'),only_mask=True)).astype(float)/255
im=ImageEnhance.Color(im).enhance(sat); rgb=np.asarray(im).astype(float)*g
ys,xs=np.nonzero(m>.06); x0,x1,y0,y1=xs.min(),xs.max()+1,ys.min(),ys.max()+1; s=int(max(x1-x0,y1-y0)*1.18)+4; cx,cy=(x0+x1)/2,(y0+y1)/2
def sq(a,mode):
    i=Image.fromarray(a.clip(0,255).astype(np.uint8),mode); W=s; c=Image.new(mode,(W,W),0 if mode=='L' else (0,0,0)); c.paste(i,(int(W/2-cx),int(W/2-cy))); return np.asarray(c.resize((512,512),Image.LANCZOS)).astype(float)
a=sq(m*255,'L')[...,None]/255; c=sq(rgb,'RGB'); o=bg(512)*(1-a)+c*a
Image.fromarray(o.clip(0,255).astype(np.uint8)).save(sys.argv[2],quality=86,method=6); print(sys.argv[2],'bbox',x0,y0,x1,y1,'s',s)
