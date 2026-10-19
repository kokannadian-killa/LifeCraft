"""Free warm rim-light pass (matches the painted player sheets' warm gold rim from the image-left side).
usage: rim_light.py <view.png> [...] [--strength .55] [--width 16]  (in place; keeps a copy as <view>_norim.png once)"""
import sys,os,numpy as np,cv2
from PIL import Image
from rembg import remove,new_session
S=new_session('isnet-general-use')
args=sys.argv[1:]; st=float(args[args.index('--strength')+1]) if '--strength' in args else 1.1; wd=float(args[args.index('--width')+1]) if '--width' in args else 20
paths=[a for i,a in enumerate(args) if not a.startswith('--') and (i==0 or not args[i-1].startswith('--'))]
WARM=np.array([255,196,120],np.float32)/255
for p in paths:
    keep=p[:-4]+'_norim.png'
    if not os.path.exists(keep): Image.open(p).save(keep)
    im=Image.open(keep).convert('RGB'); a=np.asarray(im,np.float32)/255
    m=(np.asarray(remove(im,session=S,only_mask=True),np.float32)/255>.5).astype(np.uint8)
    d=cv2.distanceTransform(m,cv2.DIST_L2,5); band=np.clip(1-d/wd,0,1)**1.6*m
    b=cv2.GaussianBlur(m.astype(np.float32),(0,0),wd*.8); gx=cv2.Sobel(b,cv2.CV_32F,1,0,ksize=5); gy=cv2.Sobel(b,cv2.CV_32F,0,1,ksize=5)
    n=np.sqrt(gx**2+gy**2)+1e-6; facing=np.clip((gx/n)*.85+(gy/n)*.35,0,1)     # edges whose outward normal points image-left / up
    H=a.shape[0]; yfall=np.clip(1.15-np.linspace(0,1,H),.35,1)[:,None]      # stronger on the upper body
    k=(band*facing*yfall*st)[...,None]
    out=1-(1-a)*(1-WARM*k)
    Image.fromarray((out.clip(0,1)*255).astype(np.uint8)).save(p); print('rim',p)
