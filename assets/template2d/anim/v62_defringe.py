"""v62: tone down the light cream hem/cape trim (and matte halo) the gens paint on robe edges, so the walk tiles match the
plain dark-edged v16 idle.  usage: v62_defringe.py <png> [band_px 7] [dl 18] [maxsat .2]
pixels within band_px of the silhouette edge, low saturation, lighter than the local opaque-median by > dl -> pulled to the median luminance"""
import sys, numpy as np
from PIL import Image
from scipy import ndimage as nd
p=sys.argv[1]; band=int(sys.argv[2]) if len(sys.argv)>2 else 7; dl=float(sys.argv[3]) if len(sys.argv)>3 else 18; ms=float(sys.argv[4]) if len(sys.argv)>4 else .2
a=np.array(Image.open(p).convert('RGBA')); f=a[...,:3].astype(float); A=a[...,3]>40
edge=A&~nd.binary_erosion(A,iterations=band)
mx=f.max(2); mn=f.min(2); sat=(mx-mn)/np.maximum(mx,1); L=f.mean(2)
inner=nd.binary_erosion(A,iterations=band)
# local median luminance of the inner body (wide window), propagated out to the edge band
Li=np.where(inner,L,np.nan); w=31
num=nd.uniform_filter(np.nan_to_num(Li),w); den=nd.uniform_filter(inner.astype(float),w); loc=np.where(den>.02,num/np.maximum(den,1e-6),np.nan)
loc=np.where(np.isnan(loc),np.nanmedian(Li),loc)
m=edge&(sat<ms)&(L>loc+dl)
k=np.clip((loc+dl*.3)/np.maximum(L,1),0,1)[...,None]
f2=np.where(m[...,None],f*k,f); a[...,:3]=f2.clip(0,255).astype(np.uint8); Image.fromarray(a).save(p); print(p,'toned',int(m.sum()))
