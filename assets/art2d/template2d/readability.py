# Readability lift (template default, Ko 2026-10-18): lift midtones/shadows, keep the deepest blacks only in ink lines,
# boost bone lightness, add a subtle cool rim so the silhouette separates from dark backgrounds. Palette/hue unchanged (LAB L only + rim).
import numpy as np
from scipy import ndimage as nd
import colortx
DEFAULT={'emissive_rim':.5,'mid_lift':11.0,'crevice_open':.35,'ink_q':.06,'bone_boost':8.0,'rim':.2,'rim_px':2,'rim_col':[175,195,230],'ink_min_px':40}
def apply(rgba,cfg=None):
    c=dict(DEFAULT,**(cfg or {}))
    if c.get('off'): return rgba
    a=rgba.astype(float); A=a[...,3]/255; m=A>.3; lab=colortx.rgb2lab(a[...,:3]); L=lab[...,0]
    ink_thr=np.quantile(L[m],c['ink_q']); ink=L<=ink_thr
    thin=ink&~nd.binary_opening(ink,iterations=2)                 # ink LINES (thin) stay black; broad black masses open up
    lb,n=nd.label(thin)
    if n and c['ink_min_px']:   # isolated dark specks are texture noise, not ink lines: lift them like the rest
        sz=nd.sum(thin,lb,range(1,n+1)); thin=np.isin(lb,1+np.where(sz>=c['ink_min_px'])[0])
    w=np.clip(1-L/70,0,1)**.8                                      # strongest in shadows/midtones, fades out by L~70
    lift=c['mid_lift']*w; lift[ink & ~thin]+=1.6*c['crevice_open']*c['mid_lift']; lift[thin]=0
    chroma=np.hypot(lab[...,1],lab[...,2]); bone=(chroma<14)&(L>22)
    lift[bone]+=c['bone_boost']*np.clip((L[bone]-22)/30,0,1)
    lab[...,0]=np.clip(L+lift*m,0,100); rgb=colortx.lab2rgb(lab).astype(float)
    if c['rim']>0:
        inner=nd.distance_transform_edt(A>.5); band=np.clip(1-(inner-1)/c['rim_px'],0,1)*(inner>0)
        gy,gx=np.gradient(nd.gaussian_filter(A,2)); up=np.clip((gy*1.0+gx*.6)/(np.hypot(gx,gy)+1e-6),0,1)  # top/left-facing edges strongest
        k=(band*(.45+.55*up)*c['rim'])[...,None]; rgb=rgb*(1-k)+np.array(c['rim_col'])*k
    red=(a[...,0]>120)&(a[...,0]>a[...,1]*1.8)&(a[...,0]>a[...,2]*1.8); rgb[red]=a[...,:3][red]   # eyes untouched
    out=a.copy(); out[...,:3]=rgb; return out.astype(np.uint8)
def rim_emissive(rgba,cfg=None):
    """cool edge glow for the emissive map so the silhouette separates in dark scenes (scene-independent)."""
    c=dict(DEFAULT,**(cfg or {})); A=rgba[...,3]/255.
    if c.get('off') or not c['emissive_rim']: return None
    inner=nd.distance_transform_edt(A>.5); band=np.clip(1-(inner-1)/(c['rim_px']+1),0,1)*(inner>0)
    gy,gx=np.gradient(nd.gaussian_filter(A,2)); up=np.clip((gy+gx*.6)/(np.hypot(gx,gy)+1e-6),0,1)
    return (band*(.35+.65*up)*c['emissive_rim'])[...,None]*np.array(c['rim_col'])
