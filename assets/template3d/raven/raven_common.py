# shared numpy helpers for packing / QA (plain python3, no Blender)
import numpy as np
from PIL import Image
EXPOSURE=1.70
# per-view exposure: the back view sees the broad key-lit mantle + folded wing tops and read ~1.4x brighter
# (grey 'statue') than side/34/front; pack-time gain brings its mean luminance in line (~0.21 vs 0.18-0.20)
VIEW_EXPOSURE={}   # v65b: removed (near-black albedo + spec-only gloss keeps the back view in range)
# per clip+view exposure (pack-time, constant over the whole clip so no in-clip flicker): the camera-fixed key light
# hits the banked wing tops full-on in side/34 bank_left (wings read silver-grey, mean luma .27 vs glide .14) and
# misses them in bank_right (.11); these gains keep every clip of a view inside ~.13-.22 mean luma
CLIP_EXPOSURE={}   # v65b: removed (see v65 notes for the old bank gains)
def exposure_for(view,clip): return CLIP_EXPOSURE.get((view,clip),VIEW_EXPOSURE.get(view,EXPOSURE))
def tone(I,exp=EXPOSURE):
    """Cycles linear premultiplied RGBA -> straight sRGB RGBA float (soft shoulder; slightly brightened grim look)"""
    a=I[...,3:4].astype(np.float32); c=I[...,:3].astype(np.float32)/np.maximum(a,1e-4)*exp
    c=np.clip(c,0,None); c=c/(1+.25*c)*1.25; c=np.clip(c,0,1)
    s=np.where(c<=.0031308,c*12.92,1.055*np.power(c,1/2.4)-.055); return np.dstack([s,np.clip(a,0,1)])
def resize_premul(rgba,size):
    """area-correct premultiplied downsample of straight RGBA float -> straight RGBA float"""
    a=rgba[...,3:4]; pm=np.dstack([rgba[...,:3]*a,a]); out=[]
    for k in range(4): out.append(np.array(Image.fromarray(pm[...,k].astype(np.float32),'F').resize(size,Image.LANCZOS)))
    o=np.clip(np.dstack(out),0,1); A=o[...,3:4]; return np.dstack([np.where(A>1e-4,o[...,:3]/np.maximum(A,1e-4),0),A])
def emissive(E):
    e=np.clip(E.astype(np.float32),0,None)*.6; s=np.clip(e,0,1); s=np.where(s<=.0031308,s*12.92,1.055*np.power(s,1/2.4)-.055)
    return np.dstack([s,np.clip(E.astype(np.float32).max(2,keepdims=True)*2,0,1)])
def normal_rgba(N,A):
    n=N.astype(np.float32); l=np.linalg.norm(n,axis=2,keepdims=True); n=np.where(l>1e-6,n/np.maximum(l,1e-6),np.array([0,0,1.],np.float32))
    o=np.dstack([n*.5+.5,A]); o[A[...,0]<.01,:3]=(.5,.5,1.); return o
def to8(x): return (np.clip(x,0,1)*255+.5).astype(np.uint8)
def over(rgba,bg):
    a=rgba[...,3:4]; return rgba[...,:3]*a+np.array(bg,np.float32)*(1-a)
