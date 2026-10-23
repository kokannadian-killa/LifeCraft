"""v62: swap which boot leads in a front/back robe key by mirroring the lower body (coat skirt + boots) below `top` (fraction of height)
about the boots' centre; upper body (book hand, free hand) untouched; seam cross-faded over `fade` rows. usage: in out [top .56] [fade 24]"""
import sys, numpy as np
from PIL import Image
src,dst=sys.argv[1],sys.argv[2]; top=float(sys.argv[3]) if len(sys.argv)>3 else .56; fade=int(sys.argv[4]) if len(sys.argv)>4 else 24
im=Image.open(src).convert('RGBA'); a=np.array(im).astype(float); h,w=a.shape[:2]; A=a[...,3]>60
y0=int(h*top); yb=int(h*.88); xs=np.nonzero(A[yb:].any(0))[0]; cx=(xs.min()+xs.max())/2.
pad=int(w*.5); P=np.zeros((h,w+2*pad,4)); P[:,pad:pad+w]=a; c=int(round(cx+pad))
half=min(c,P.shape[1]-c)-1; seg=P[y0:,c-half:c+half+1]; mir=seg[:,::-1]
pm=lambda x: np.concatenate([x[...,:3]*x[...,3:]/255.,x[...,3:]],-1)
r=np.clip(np.arange(h-y0)/float(fade),0,1)[:,None,None]
S,M=pm(seg),pm(mir); band=(np.arange(h-y0)<fade)[:,None,None]
Mr=M*r; un=Mr+S*(1-Mr[...,3:]/255.)
o=np.where(band,un,M); al=o[...,3:]; rgb=np.where(al>0,o[...,:3]*255./np.maximum(al,1e-6),0)
P[y0:,c-half:c+half+1]=np.concatenate([rgb,al],-1)
P=P[:,pad:pad+w] if True else P
Image.fromarray(np.clip(P,0,255).astype(np.uint8)).save(dst)
