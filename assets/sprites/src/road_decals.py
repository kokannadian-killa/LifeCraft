# Top-down gravel road decals (tileable straight, end, puddle-rut) via fx.build; non-additive, lay flat on ground.
import sys, numpy as np; sys.path.insert(0,'/workspace/lifecraft/art/sprites/tools'); from fx import *
def ell(x,y,cx,cy,rx,ry,soft=.04): return np.clip((1-np.hypot((x-cx)/rx,(y-cy)/ry))/soft*min(rx,ry),0,1)
def road(kind):
    def f(t,r,S):
        x,y=grid(S); n=noise(S,31); g=(np.random.default_rng(4).random((S,S))>.82)*.25
        w=.62+.06*(noise(S,32)-.5)
        a=np.clip((w-np.abs(x))/.12,0,1)
        if kind=='end': a*=np.clip((y+.4)/.4,0,1)
        rut=np.exp(-((np.abs(x)-.28)/.05)**2)*.5
        c=np.dstack([.33+.1*n-g*.6-rut*.15,.3+.09*n-g*.55-rut*.15,.26+.08*n-g*.5-rut*.12])
        if kind=='puddle': p=ell(x,y,.1,0,.3,.18,.1); c=c*(1-p[...,None]*.6)+np.dstack([.15,.18,.24])*p[...,None]*.6
        return np.dstack([c,a*.95])
    return f
for k in ('straight','end','puddle'): build('props',f'gravel_road_{k}',road(k),1,1,True,256,False,clipname='decal',height=4.0,notes='top-down ground decal (lay flat, tile along y)')
