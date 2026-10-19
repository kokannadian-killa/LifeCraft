"""Free 3/4 deepening: re-project a built 3/4 sprite through its own depth map as a heightfield, rotating it a further `deg` about the vertical axis (z-buffered forward splat + small hole fill).
usage: reproject34.py <view_dir_with_sprite+depth> <out.png> <deg>  (sign picks the turn direction)"""
import sys, numpy as np
from PIL import Image
from scipy import ndimage as nd
vd,out,deg=sys.argv[1],sys.argv[2],float(sys.argv[3])
S=np.asarray(Image.open(f'{vd}/sprite.png').convert('RGBA')).astype(float); D=np.asarray(Image.open(f'{vd}/depth.png').convert('L')).astype(float)/255
h,w=D.shape; A=S[...,3]>20
ys,xs=np.nonzero(A); cx=xs.mean(); th=np.radians(deg)
thick=.42*(xs.max()-xs.min())   # body depth ~ 0.42 x silhouette width
z=(D-.5)*thick
xn=(xs-cx)*np.cos(th)-z[ys,xs]*np.sin(th)+cx; zn=(xs-cx)*np.sin(th)+z[ys,xs]*np.cos(th)
W2=w; O=np.zeros((h,W2,4)); Z=np.full((h,W2),-1e9)
xi=np.round(xn).astype(int); ok=(xi>=0)&(xi<W2)
order=np.argsort(zn[ok]); yy,xx,zz=ys[ok][order],xi[ok][order],zn[ok][order]; src=S[ys[ok][order],xs[ok][order]]
O[yy,xx]=src; Z[yy,xx]=zz   # later (nearer) overwrite
hole=O[...,3]<1; fill=nd.binary_closing(~hole,iterations=2)&hole
idx=nd.distance_transform_edt(hole,return_distances=False,return_indices=True); O[fill]=O[idx[0],idx[1]][fill]
Image.fromarray(O.clip(0,255).astype(np.uint8)).save(out)
