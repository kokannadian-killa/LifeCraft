import numpy as np,sys,glob,time
from PIL import Image
rows=[]
for f in sys.argv[2:]:
  t=np.load(f); fr=[]
  for x in t:
    a=x[...,3:4]; rgb=x[...,:3]+(1-a)*0.42; e=np.clip(x[...,7:10],0,1)
    rgb=np.clip(rgb+e*0.6,0,1)  # preview emissive add
    fr.append((rgb*255).astype(np.uint8))
  rows.append(np.concatenate(fr[:8],1)); rows.append(np.concatenate(fr[8:],1))
W=max(r.shape[1] for r in rows); im=np.concatenate([np.pad(r,((0,0),(0,W-r.shape[1]),(0,0)),constant_values=100) for r in rows],0)
Image.fromarray(im).resize((im.shape[1]*int(sys.argv[1]),im.shape[0]*int(sys.argv[1])),Image.NEAREST).save(f'view_{int(time.time()*1000)}.png'); print('ok')
