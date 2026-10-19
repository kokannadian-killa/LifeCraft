import numpy as np
from scipy import ndimage as nd
def kuwahara(rgb,r=2):
    out=np.zeros_like(rgb); best=np.full(rgb.shape[:2],1e9); g=rgb.mean(2)
    for dy in (-r,0):
        for dx in (-r,0):
            k=r+1; m=nd.uniform_filter(rgb,(k,k,1)); m=np.roll(m,(-(dy+r//2+ (0 if dy else 0)),-(dx+r//2)),(0,1))
            v=nd.uniform_filter(g*g,k)-nd.uniform_filter(g,k)**2; v=np.roll(v,(-(dy+r//2),-(dx+r//2)),(0,1))
            sel=v<best; best=np.where(sel,v,best); out[sel]=m[sel]
    return out
