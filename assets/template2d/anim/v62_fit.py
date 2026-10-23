"""v62: for an ordered 8-key walk, find the smallest lean / sx / sy tweak per frame (frame 0 fixed) that brings alpha-IoU vs frame 0
under the target, using the exact v57_pack.tile alignment.  usage: v62_fit.py <class> <view> <scale> k0,k1,...,k7 [target=.58] [maxlean=8]
prints a plan list [(key,sy,sx,lean,0),...] ready for v57_cfg."""
import sys, os, json, itertools, numpy as np
from PIL import Image
cls,view,sc,ks=sys.argv[1],sys.argv[2],float(eval(sys.argv[3])),sys.argv[4].split(','); tgt=float(sys.argv[5]) if len(sys.argv)>5 else .58; ml=float(sys.argv[6]) if len(sys.argv)>6 else 8
kmul=json.loads(sys.argv[7]) if len(sys.argv)>7 else {}
sys.argv=[sys.argv[0],'barbarian']; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import v57_pack as V
K=f'/workspace/artbot_tmp/v57/keys/{cls}'; d=f'/workspace/lifecraft/art/sprites/player/{cls}/views/{view}'
meta=json.load(open(d+'/frames.json')); cw,ch=meta['cell']
AL=Image.open(d+'/atlas_albedo.webp').convert('RGBA'); idle=np.array(AL.crop((0,0,cw,ch)))[...,3]/255.; ihip=V.P.hipx(np.kron(idle,np.ones((2,2))))/2
def al(n,sy,sx,lean):
    im=Image.open(f'{K}/{view}_{n}.png').convert('RGBA'); big,_,_=V.tile(im,meta,sc*kmul.get(n,1),sy,sx,lean,0,ihip); return np.array(big)[...,3][::2,::2]>60
iou=lambda a,b:(a&b).sum()/max(1,(a|b).sum())
f0=al(ks[0],1,1,0); out=[(ks[0],1,1,0,0)]; res=[1.0]
L=[l for l in (0,2,-2,3,-3,4,5,-4,6,7,8,10,12) if abs(l)<=ml]
for n in ks[1:]:
    best=None
    for lean in L:
        for sx,sy in ((1,1),(1.05,1),(.95,1),(1,.97),(1.08,1),(1.05,.97)):
            v=iou(f0,al(n,sy,sx,lean))
            if best is None or v<best[0]: best=(v,sy,sx,lean)
            if v<=tgt: break
        if best[0]<=tgt: break
    v,sy,sx,lean=best; out.append((n,sy,sx,lean,0)); res.append(round(v,3))
print(out); print('iou',res)
