"""v58: clear enclosed flat-backdrop holes (gen background seen between arm/sword and body) that the matte kept opaque.
usage: v58_bghole.py <png> [r,g,b] [tol] [minpx]  -- flat (5x5 std<5), low-chroma pixels within tol of the backdrop colour, components >= minpx"""
import sys, numpy as np
from PIL import Image
from scipy import ndimage as nd
p=sys.argv[1]; bg=np.array([float(v) for v in (sys.argv[2] if len(sys.argv)>2 else '158,156,151').split(',')]); tol=float(sys.argv[3]) if len(sys.argv)>3 else 14; mn=int(sys.argv[4]) if len(sys.argv)>4 else 40
a=np.array(Image.open(p).convert('RGBA')); f=a[...,:3].astype(float); L=f.mean(2)
sd=np.sqrt(np.maximum(nd.uniform_filter(L*L,5)-nd.uniform_filter(L,5)**2,0))
m=(np.abs(f-bg).max(2)<tol)&(sd<5)&(a[...,3]>0)
lb,n=nd.label(m); sz=nd.sum(m,lb,range(1,n+1)); keep=np.isin(lb,1+np.where(sz>=mn)[0])
keep=nd.binary_dilation(keep,iterations=1)&(np.abs(f-bg).max(2)<tol*2.2)|keep   # eat the anti-aliased rim
a[...,3]=np.where(keep,0,a[...,3]); Image.fromarray(a).save(p); print(p,'cleared',int(keep.sum()),'px in',int((sz>=mn).sum()),'holes')
