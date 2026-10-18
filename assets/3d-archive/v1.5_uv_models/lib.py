import numpy as np, trimesh, json, os
from PIL import Image
from trimesh.creation import box, cylinder, cone, icosphere
R=np.random.default_rng(7); N=512
def pnoise(scale,n=N):  # periodic noise via FFT filter -> seamless
    f=np.fft.fftfreq(n)[:,None]**2+np.fft.fftfreq(n)[None,:]**2
    s=np.fft.ifft2(np.fft.fft2(R.standard_normal((n,n)))*np.exp(-f*(scale**2))).real
    return (s-s.min())/(np.ptp(s)+1e-9)
def cells(k,n=N):  # periodic voronoi distance -> stones
    pts=R.random((k,2))*n; y,x=np.mgrid[0:n,0:n]; d1=np.full((n,n),1e9); d2=d1.copy()
    for px,py in pts:
        for ox in(-n,0,n):
            for oy in(-n,0,n):
                d=np.hypot(x-px-ox,y-py-oy); m=d<d1; d2=np.where(m,d1,np.minimum(d2,d)); d1=np.where(m,d,d1)
    return d2-d1
def rows(h,brick,off=True,n=N):
    y,x=np.mgrid[0:n,0:n]; r=y//h; xs=(x+(r%2)*brick//2*off)%brick; return np.minimum(np.minimum(y%h,h-y%h),np.minimum(xs,brick-xs))
def colorize(h,c0,c1):
    c0,c1=np.array(c0),np.array(c1); return (c0+(c1-c0)*h[...,None]).clip(0,255).astype(np.uint8)
def normal(h,s=4):
    dx=(np.roll(h,-1,1)-np.roll(h,1,1))*s; dy=(np.roll(h,-1,0)-np.roll(h,1,0))*s
    v=np.dstack([-dx,-dy,np.ones_like(h)]); v/=np.linalg.norm(v,axis=2,keepdims=True); return ((v*.5+.5)*255).astype(np.uint8)
