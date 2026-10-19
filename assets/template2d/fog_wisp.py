"""fog_walker: semi-transparent wispy body. Multiplies albedo alpha by 0.55 x drifting fbm noise that thins toward the edges/hem (all views + phone). usage: fog_wisp.py <stalker_dir>"""
import sys, glob, numpy as np
from PIL import Image, ImageFilter
rng=np.random.default_rng(13)
def fbm(h,w):
    o=np.zeros((h,w))
    for s,a in ((8,.5),(16,.3),(32,.2)):
        n=rng.random((max(2,h//s),max(2,w//s))); o+=a*np.asarray(Image.fromarray((n*255).astype(np.uint8)).resize((w,h),Image.BICUBIC))/255
    return o
for f in glob.glob(sys.argv[1]+'/views/*/**/atlas_albedo.webp',recursive=True)+glob.glob(sys.argv[1]+'/views/*/atlas_albedo.webp'):
    im=Image.open(f).convert('RGBA'); a=np.asarray(im).astype(np.float32); h,w=a.shape[:2]
    n=fbm(h,w); er=np.asarray(Image.fromarray(a[...,3].astype(np.uint8)).filter(ImageFilter.GaussianBlur(6))).astype(np.float32)/255
    side=('/views/34/' in f) or ('/views/back/' in f); k=(.6+.4*n)*(.7+.3*er)*(.85 if side else 1)   # 34/back sheets came out more solid: extra mist
    a[...,3]*=np.clip(k,0,1); m_=.3 if side else .15; a[...,:3]=a[...,:3]*(1-m_)+np.array([150,155,160])*m_
    Image.fromarray(a.clip(0,255).astype(np.uint8)).save(f,quality=60,alpha_quality=50)
print('fog_wisp ok')
