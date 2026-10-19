# Concept on a flat background (black page or grey model sheet) -> RGBA figure with a solid core and soft wispy fringe.
import numpy as np
from PIL import Image, ImageFilter
from scipy import ndimage as nd
def _bg(a):
    e=np.concatenate([a[:4].reshape(-1,3),a[-4:].reshape(-1,3),a[:,:4].reshape(-1,3),a[:,-4:].reshape(-1,3)]); return np.median(e,0)
def soft_alpha(rgb, lo=None, hi=None, close=8, max_hole=12000, min_blob=800, bg=None, bg_field=False):
    """alpha 0..1 vs a flat background (black page or grey studio sheet; bg estimated from border).
    solid core = thresholded+closed, small holes filled (big enclosed bg pockets stay open);
    soft fringe = smoothstep of colour distance, so smoke/rag wisps stay semi-transparent."""
    a=rgb.astype(float); bg=_bg(a) if bg is None else np.array(bg,float)
    d=nd.median_filter(np.sqrt(((a-bg)**2).sum(2)),3)
    if bg_field:   # painted sheets: vignetted/gradient backdrop -> estimate a smooth background field from non-figure pixels
        for _ in range(3):
            keep=(d<(lo or 8)*1.6).astype(float); sig=max(a.shape[:2])/14
            num=np.dstack([nd.gaussian_filter(a[...,i]*keep,sig) for i in range(3)]); den=nd.gaussian_filter(keep,sig)[...,None]+1e-6
            field=num/den; d=nd.median_filter(np.sqrt(((a-field)**2).sum(2)),3)
        bg=field.reshape(-1,3).mean(0)
    dark=np.mean(bg)<40; lo=lo or (8 if dark else 10); hi=hi or (34 if dark else 30)
    disk=lambda r: (np.add.outer(np.arange(-r,r+1)**2,np.arange(-r,r+1)**2)<=r*r)
    core=nd.binary_closing(d>hi,disk(close))
    holes=nd.binary_fill_holes(core)&~core; lab,n=nd.label(holes)
    if n: sz=nd.sum(holes,lab,range(1,n+1)); core|=np.isin(lab,1+np.nonzero(sz<max_hole)[0])
    lab,n=nd.label(core)
    if n: sz=nd.sum(core,lab,range(1,n+1)); core=np.isin(lab,1+np.nonzero(sz>=min_blob)[0])
    t=np.clip((d-lo)/(hi-lo),0,1); fr=t*t*(3-2*t)
    near=nd.binary_dilation(core,disk(6))                 # fringe only near a solid body (kills stray background specks)
    return np.maximum(core.astype(float),fr*near)
def tone(rgb, lift=1.12):
    # concept is lit for a black page; lift mid-tones slightly so the sprite isn't muddy under scene lights
    a=rgb.astype(float)/255; return np.clip((a**(1/lift))*255,0,255).astype(np.uint8)
def upscale(img, k=2):
    up=img.resize((img.width*k,img.height*k),Image.LANCZOS)
    rgb=up.convert('RGB').filter(ImageFilter.UnsharpMask(radius=2,percent=80,threshold=2))
    out=rgb.convert('RGBA'); out.putalpha(up.getchannel('A')); return out
def cut(rgb, region_mask=None, feather=0.8):
    m=soft_alpha(rgb)
    if region_mask is not None: m=m*region_mask
    alpha=Image.fromarray((m*255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(feather))
    out=Image.fromarray(tone(rgb)).convert('RGBA'); out.putalpha(alpha); return out

_SESS={}
def matte(rgb, model='isnet-general-use'):
    """learned matting (rembg, CPU onnx; model cached in ~/.rembg). Much better than colour keys for dark-on-dark painted sheets."""
    from rembg import remove, new_session
    if model not in _SESS: _SESS[model]=new_session(model)
    o=remove(Image.fromarray(rgb),session=_SESS[model],post_process_mask=True)
    return np.array(o)[...,3]/255.
