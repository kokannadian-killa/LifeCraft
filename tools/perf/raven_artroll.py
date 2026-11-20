"""Map Bot r9: measured screen roll of the raven bank clips per view (alpha-mask principal axis of bank_* minus glide, same frame).
Prints roll-unit values for ravens3d RCFG.artRollV (= minus the atlas CCW angle: the billboard draws the atlas mirrored).
Run: python3 tools/perf/raven_artroll.py"""
import json, numpy as np
from PIL import Image
import os; os.chdir(os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../assets/sprites/ravens/raven_v65/views'))
for v in ['front','34','side','back']:
    m=json.load(open(f'{v}/frames.json')); A=np.array(Image.open(f'{v}/atlas_albedo.webp').convert('RGBA'))[...,3]
    cw,ch=m['cell']; cols=m['cols']
    def ang(i):
        r,c=divmod(i,cols); a=A[r*ch:(r+1)*ch, c*cw:(c+1)*cw]>128; ys,xs=np.nonzero(a)
        x=xs-xs.mean(); y=-(ys-ys.mean()); C=np.cov(np.vstack([x,y])); w,V=np.linalg.eigh(C); e=V[:,1]; t=np.arctan2(e[1],e[0])
        if t>np.pi/2: t-=np.pi
        if t<-np.pi/2: t+=np.pi
        return t, w[1]/max(w[0],1e-6)
    cl=m['clips']; out={}
    for k in ['bank_left','bank_right']:
        d=[]; 
        for f in range(8):
            g,_=ang(cl['glide']['start']+f); b,el=ang(cl[k]['start']+f); dd=(b-g+np.pi/2)%np.pi-np.pi/2; d.append(dd)
        out[k]=(round(-float(np.mean(d)),3), 'sd', round(float(np.std(d)),3))
    print(v, m.get('faces'), out)
