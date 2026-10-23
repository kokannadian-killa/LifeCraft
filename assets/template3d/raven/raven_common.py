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
    e=np.clip(E.astype(np.float32),0,None)*EYE_GAIN; s=np.clip(e,0,1); s=np.where(s<=.0031308,s*12.92,1.055*np.power(s,1/2.4)-.055)
    return np.dstack([s,np.clip(E.astype(np.float32).max(2,keepdims=True)*2,0,1)])
def normal_rgba(N,A):
    n=N.astype(np.float32); l=np.linalg.norm(n,axis=2,keepdims=True); n=np.where(l>1e-6,n/np.maximum(l,1e-6),np.array([0,0,1.],np.float32))
    o=np.dstack([n*.5+.5,A]); o[A[...,0]<.01,:3]=(.5,.5,1.); return o
def to8(x): return (np.clip(x,0,1)*255+.5).astype(np.uint8)
def over(rgba,bg):
    a=rgba[...,3:4]; return rgba[...,:3]*a+np.array(bg,np.float32)*(1-a)
# v65h night readability: thin blue-black rim sheen baked into the albedo at pack time (before tone), from the render's camera-space
# normal + alpha: weight = silhouette band (distance to the alpha edge <= RIM_PX render px, soft) x fresnel (1-n.z) x up-bias (top edges
# lit, bottom edges ~0.15, like a cool sky rim) -> the outline reads on dark night ground; the inside of the plumage stays glossy black.
import os as _os
# v65i: rim halved (RIM_K .10 -> .05) and TOP edges only (up = smoothstep of n.y from RIM_UP0 to RIM_UP1, 0 under the wings / belly)
RIM_K=float(_os.environ.get('RAVEN_RIM_K',.05)); RIM_PX=float(_os.environ.get('RAVEN_RIM_PX',5.)); RIM_COL=np.array([.30,.42,.85],np.float32)
# per view k (<= half of v65h's .10) so the 2 px edge band stays <= ~1.22x the interior luminance (halo_fast.py on the renders; the back view's
# Cycles rim light alone already gives 1.19x, so its baked rim is nearly off)
RIM_K_V={'front':.05,'side':.05,'below':.03,'34':.022,'34s':.03,'back':.005}
def rim_k(view): return RIM_K_V.get(view,RIM_K)*float(_os.environ.get('RAVEN_RIM_SCALE',1.))
RIM_UP0=float(_os.environ.get('RAVEN_RIM_UP0',.1)); RIM_UP1=float(_os.environ.get('RAVEN_RIM_UP1',.7))
def rim_sheen(I,N,k=None):
    from scipy.ndimage import distance_transform_edt
    k=RIM_K if k is None else k
    if k<=0: return I
    I=I.astype(np.float32).copy(); a=np.clip(I[...,3],0,1); d=distance_transform_edt(a>.5)
    band=np.clip(1-(d-1)/RIM_PX,0,1)**1.5
    n=N.astype(np.float32); fres=np.clip(1-np.abs(n[...,2]),0,1)**1.2; u=np.clip((n[...,1]-RIM_UP0)/(RIM_UP1-RIM_UP0),0,1); up=u*u*(3-2*u)
    w=band*fres*up*a; I[...,:3]+=w[...,None]*RIM_COL*k; return I
# v65i: straight-alpha RGB bleed: every texel with alpha < BLEED_A (semi-alpha edge AND fully transparent) gets the colour diffused out of
# the opaque interior (normalised gaussian fill, finest scale that reaches it) -> no light matte fringe / halo under bilinear+mip filtering
BLEED_A=float(_os.environ.get('RAVEN_BLEED_A',.95))
def bleed(I):
    from scipy.ndimage import gaussian_filter
    I=I.astype(np.float32).copy(); a=I[...,3]; w=(a>=BLEED_A).astype(np.float32)
    if w.sum()==0 or BLEED_A<=0: return I
    out=I[...,:3].copy(); todo=w<1
    for sg in (.7,1.5,3,6,12,24,48):
        den=gaussian_filter(w,sg,mode='constant'); ok=todo&(den>1e-3)
        if ok.any():
            for q in range(3): out[...,q][ok]=gaussian_filter(I[...,q]*w,sg,mode='constant')[ok]/den[ok]
            todo&=~ok
        if not todo.any(): break
    I[...,:3]=out; return I
# v65h: ember eye a little stronger: the core is already saturated, so add a soft halo (gaussian, EYE_HALO_PX render px) to the emissive map
EYE_GAIN=float(_os.environ.get('RAVEN_EYE_GAIN',.9)); EYE_HALO=float(_os.environ.get('RAVEN_EYE_HALO',.3)); EYE_HALO_PX=2.5
def eye_emit(E):
    E=np.clip(E.astype(np.float32),0,None)
    if EYE_HALO>0:
        from scipy.ndimage import gaussian_filter
        E=E+EYE_HALO*np.dstack([gaussian_filter(E[...,q],EYE_HALO_PX) for q in range(3)])*EYE_HALO_PX**2
    return E
