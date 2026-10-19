# Free: bolder tarnished-gold halo. Finds the existing thin gold ring above the head (fitEllipse on gold pixels),
# repaints it thicker with a tarnished gradient, adds a soft bloom, and keeps the head/figure in front (rembg matte).
import sys,numpy as np,cv2
from PIL import Image
from rembg import remove,new_session
S=new_session("isnet-general-use")
def boost(p):
  a=cv2.imread(p).astype(np.float32); H,W=a.shape[:2]; b,g,r=a[...,0],a[...,1],a[...,2]
  gold=(r>150)&(g>110)&(b<g-25)&(r>b+60); gold[int(H*0.3):]=False
  ys,xs=np.where(gold)
  if len(xs)<30: print("no halo found",p); return
  (cx,cy),(MA,ma),ang=cv2.fitEllipse(np.c_[xs,ys].astype(np.float32))
  fig=np.asarray(remove(Image.open(p).convert("RGB"),session=S,only_mask=True),np.float32)/255
  fig=np.where(cv2.dilate(gold.astype(np.uint8),np.ones((9,9),np.uint8))>0,0,fig)   # the old ring isn't "figure"
  ring=np.zeros((H,W),np.float32); cv2.ellipse(ring,((cx,cy),(MA,ma),ang),1.0,14,cv2.LINE_AA)
  core=np.zeros((H,W),np.float32); cv2.ellipse(core,((cx,cy),(MA,ma),ang),1.0,5,cv2.LINE_AA)
  rng=np.random.default_rng(4); n=cv2.GaussianBlur(rng.random((H,W)).astype(np.float32),(0,0),4); n=(n-n.min())/(n.max()-n.min()+1e-6)
  tarn=np.dstack([40+60*n,110+50*n,170+45*n])                      # BGR: dull bronze-gold with darker tarnish patches
  bright=np.array([120,215,255],np.float32)
  bloom=cv2.GaussianBlur(ring,(0,0),22)*0.9; disc=np.zeros((H,W),np.float32); cv2.ellipse(disc,((cx,cy),(MA*0.95,ma*0.95),ang),1.0,-1,cv2.LINE_AA); disc=cv2.GaussianBlur(disc,(0,0),30)*0.22
  glow=np.clip(bloom+disc,0,0.85)[...,None]
  out=a*(1-glow)+np.array([90,175,235],np.float32)*glow
  rg=cv2.GaussianBlur(ring,(0,0),1.2)[...,None]; out=out*(1-rg)+tarn*rg
  cg=cv2.GaussianBlur(core,(0,0),1.5)[...,None]*0.55; out=out*(1-cg)+bright*cg
  f=fig[...,None]; out=out*(1-f)+a*f                                 # figure (head, shoulders) stays in front
  cv2.imwrite(p,np.clip(out,0,255).astype(np.uint8)); print("halo",p,(int(cx),int(cy),int(MA),int(ma)))
for p in sys.argv[1:]: boost(p)
