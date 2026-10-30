import sys,numpy as np
from PIL import Image
# strip.py out.png char_view [char_view ...] : rows of 8 walk frames from dbg npy, plus frame-0 outline onion
rows=sys.argv[2:]; ims=[]
for r in rows:
    T=np.load(f'dbg/{r}.npy'); n,h,w,_=T.shape; row=Image.new('RGBA',(w*n*2,h*2),(70,72,80,255))
    for i,t in enumerate(T):
        a=np.clip(t[...,3:4],0,1); rgb=np.clip(t[...,:3]/np.maximum(a,1e-4),0,1)
        im=Image.fromarray((np.dstack([rgb,a])*255).astype(np.uint8),'RGBA')
        bg=Image.new('RGBA',(w,h),(70,72,80,255)); a0=T[0][...,3]>.24
        import cv2; e=cv2.morphologyEx(a0.astype(np.uint8),cv2.MORPH_GRADIENT,np.ones((3,3)))>0
        ov=np.zeros((h,w,4),np.uint8); ov[e]=(255,80,80,160); bg.alpha_composite(im); bg.alpha_composite(Image.fromarray(ov,'RGBA'))
        row.paste(bg.resize((w*2,h*2),Image.NEAREST),(i*w*2,0))
    ims.append(row)
W=max(i.width for i in ims); out=Image.new('RGBA',(W,sum(i.height for i in ims)))
y=0
for i in ims: out.paste(i,(0,y)); y+=i.height
out.convert('RGB').save(sys.argv[1])
