import numpy as np,sys,time
from PIL import Image
sc=int(sys.argv[1]); rows=[]
for spec in sys.argv[2:]:
  f,part=spec.split(':'); t=np.load(f); t=t[:8] if part=='w' else t[8:]
  fr=[]
  for x in t:
    a=x[...,3:4]; rgb=np.clip(x[...,:3]+(1-a)*0.42+np.clip(x[...,7:10],0,1)*0.6,0,1); fr.append((rgb*255).astype(np.uint8))
  rows.append(np.concatenate(fr,1))
W=max(r.shape[1] for r in rows); im=np.concatenate([np.pad(r,((0,0),(0,W-r.shape[1]),(0,0)),constant_values=100) for r in rows],0)
n=f'v1_{int(time.time()*1000)}.png'; Image.fromarray(im).resize((im.shape[1]*sc,im.shape[0]*sc),Image.LANCZOS).save(n); print(n)
