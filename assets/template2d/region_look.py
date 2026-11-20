"""v70c: per-region look match of a view atlas to a reference view (the Wanderer side -> 34).
Regions are bands of each cell's own opaque figure height (hood 0-.22, cloak .22-.80, legs/boots .80-1), blended with soft
weights (+-.05). Per region: L, a, b quantile maps (2-98 pct; outside: L clamped to the ref's 0.5/99.5 pct so pale outliers
- boot toes, glove/hilt patch - drop to the ref's highlight level, a/b clamped to the ref's 1/99 pct) fitted on the idle cells
(alpha > 40) of both views. FX pixels (keep mask) are left untouched."""
import numpy as np, cv2
REG=(('hood',0.0,0.22),('cloak',0.22,0.80),('legs',0.80,1.01)); SOFT=0.05
def lab_of(t): return cv2.cvtColor((t[...,:3]/255).astype(np.float32),cv2.COLOR_RGB2LAB)
def yfrac(t,thr=40):
    al=t[...,3]>thr; ys=np.where(al.any(1))[0]
    if len(ys)<4: return None
    y0,y1=ys.min(),ys.max(); return (np.arange(t.shape[0])-y0)/max(y1-y0,1)
def weights(yy):
    w=[]
    for _,a0,a1 in REG:
        lo=np.clip((yy-(a0-SOFT))/(2*SOFT),0,1) if a0>0 else np.ones_like(yy)
        hi=np.clip(((a1+SOFT)-yy)/(2*SOFT),0,1) if a1<1 else np.ones_like(yy)
        w.append(lo*hi)
    w=np.array(w); return w/np.maximum(w.sum(0),1e-6)
def samples(tiles,thr=40):
    S=[[] for _ in REG]
    for t in tiles:
        yy=yfrac(t,thr)
        if yy is None: continue
        L=lab_of(t); m=t[...,3]>thr
        for r,(_,a0,a1) in enumerate(REG):
            band=((yy>=a0)&(yy<a1))[:,None]&m; S[r].append(L[band])
    return [np.concatenate(s) for s in S]
Q=np.linspace(2,98,49)
CAP=(90,90,85); KNEE=0.25   # per region: L above the ref's CAP pct is compressed x KNEE (pale boot toes / glove+hilt patch)
def fit(src_tiles,ref_tiles,ab_tiles=None):
    """ab_tiles: reference for the chroma (a, b) maps; default ref_tiles. The Wanderer side uses 34+back so it is never warmer/greener than them."""
    S,R=samples(src_tiles),samples(ref_tiles); RA=samples(ab_tiles) if ab_tiles else R; maps=[]
    for ri,(s,r,ra) in enumerate(zip(S,R,RA)):
        mp=[]
        for c in range(3):
            if c>0: r=ra
            sq=np.maximum.accumulate(np.percentile(s[:,c],Q)+np.arange(len(Q))*1e-4); rq=np.percentile(r[:,c],Q)
            lo,hi=(np.percentile(r[:,c],.5),np.percentile(r[:,c],99.5)) if c==0 else (np.percentile(r[:,c],1),np.percentile(r[:,c],99))
            if c==0: hi=min(hi,np.percentile(r[:,0],CAP[ri]))
            mp.append((sq,rq,lo,hi))
        maps.append(mp)
    return maps
def apply_tile(t,maps,keep=None,shift=None):
    yy=yfrac(t,8)
    if yy is None: return t
    W=weights(yy); L=lab_of(t); out=np.zeros_like(L)
    for r,mp in enumerate(maps):
        o=np.empty_like(L)
        for c,(sq,rq,lo,hi) in enumerate(mp):
            x=L[...,c]; y=np.interp(x,sq,rq)
            y=np.where(x<sq[0],np.maximum(rq[0]+(x-sq[0]),lo),y); y=np.where(x>sq[-1],rq[-1]+(x-sq[-1])*.5,y)
            if c==0: y=np.where(y>hi,hi+(y-hi)*KNEE,y)
            else: y=np.clip(y,lo,hi)
            o[...,c]=y
        if shift is not None: o=o+np.asarray(shift[r],np.float32)
        out+=o*W[r][:,None,None]
    rgb=np.clip(cv2.cvtColor(out.astype(np.float32),cv2.COLOR_LAB2RGB)*255,0,255)
    t=t.copy().astype(np.float32)
    if keep is not None: rgb[keep]=t[...,:3][keep]
    t[...,:3]=rgb; return t.round().astype(np.uint8)
def region_stats(tiles):
    return {nm:np.round(np.median(s,0),2).tolist()+[round(float(np.percentile(s[:,0],90)),1),round(float(np.median(np.hypot(s[:,1],s[:,2]))),2)] for (nm,_,_),s in zip(REG,samples(tiles))}
def target_medians(ref_tiles,ab_tiles):
    R,RA=samples(ref_tiles),samples(ab_tiles); return [np.array([np.median(r[:,0]),np.median(ra[:,1]),np.median(ra[:,2])]) for r,ra in zip(R,RA)]
def medians(tiles): return [np.median(s,0) for s in samples(tiles)]
