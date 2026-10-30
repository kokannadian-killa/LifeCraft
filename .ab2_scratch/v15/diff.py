import sys,numpy as np
from PIL import Image
out=sys.argv[1]; rows=[]
for r in sys.argv[2:]:
    T=np.load(f'dbg/{r}.npy'); a0=T[0][...,3]>.24; ims=[]
    for t in T:
        a=t[...,3]>.24; im=np.full(a.shape+(3,),60,np.uint8); im[a&a0]=(150,150,150); im[a0&~a]=(230,60,60); im[a&~a0]=(60,220,90); ims.append(im)
    rows.append(np.concatenate(ims,1))
w=max(r.shape[1] for r in rows); rows=[np.pad(r,((0,0),(0,w-r.shape[1]),(0,0))) for r in rows]
Image.fromarray(np.concatenate(rows,0)).resize((w*3,sum(r.shape[0] for r in rows)*3),Image.NEAREST).save(out)
