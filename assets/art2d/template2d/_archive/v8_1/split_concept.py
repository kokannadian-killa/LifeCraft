# Split a multi-figure concept (transparent bg) into N figures with min-alpha vertical seams (DP seam carving).
import sys, json, numpy as np
from PIL import Image
def seams(alpha, guesses, band=120):
    h,w=alpha.shape; cost=alpha.astype(float)/255; out=[]
    for g in guesses:
        lo,hi=max(0,g-band),min(w,g+band); c=cost[:,lo:hi].copy(); W=hi-lo
        # bias toward guess
        c+= (np.abs(np.arange(W)-(g-lo))/band*0.15)[None]
        D=c.copy(); B=np.zeros_like(c,int)
        for y in range(1,h):
            p=np.stack([np.r_[np.inf,D[y-1,:-1]],D[y-1],np.r_[D[y-1,1:],np.inf]]); k=p.argmin(0)
            D[y]+=p[k,np.arange(W)]; B[y]=k-1
        x=int(D[-1].argmin()); path=[0]*h
        for y in range(h-1,-1,-1): path[y]=x+lo; x+=B[y,x]
        out.append(path)
    return out
if __name__=='__main__':
    src,outdir,gs=sys.argv[1],sys.argv[2],[int(v) for v in sys.argv[3].split(',')]
    names=sys.argv[4].split(',')
    im=Image.open(src).convert('RGBA'); a=np.array(im); h,w=a.shape[:2]
    S=seams(a[...,3],gs); X=np.arange(w)[None]
    bounds=[np.zeros(h,int)]+[np.array(s) for s in S]+[np.full(h,w)]
    for i,n in enumerate(names):
        m=(X>=bounds[i][:,None])&(X<bounds[i+1][:,None]); b=a.copy(); b[...,3]=np.where(m,b[...,3],0)
        ys,xs=np.nonzero(b[...,3]>20); bb=(xs.min(),ys.min(),xs.max()+1,ys.max()+1)
        Image.fromarray(b).crop(bb).save(f'{outdir}/{n}_raw.png'); print(n,bb)
