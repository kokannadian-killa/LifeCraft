"""v46 QA fixes on built atlases. usage: post46.py defringe <entity_dir> [view...] | colormatch <entity_dir> <view> [ref=front]
defringe (QA M5): soft-edge pixels (alpha<250) take the RGB of the nearest solid pixel, so no grey sheet-matte rim shows after alphaTest.
colormatch (QA L2): per-channel mean/std of the opaque pixels of <view> matched to the reference view (all frames, albedo only)."""
import sys,json,os,numpy as np
from PIL import Image
from scipy import ndimage as nd
def _views(ent,want=None):
    r=json.load(open(f'{ent}/frames.json')); out={}
    for v,e in r['views'].items():
        if isinstance(e,dict) and (not want or v in want) and os.path.exists(f'{ent}/{e["dir"]}frames.json'): out.setdefault(e['dir'],v)
    return out
def _q(ent): return 58 if '/lords/' in ent else 54 if '/stalkers/' in ent else 52
def defringe(ent,want=None):
    for d in _views(ent,want):
        fv=json.load(open(f'{ent}/{d}frames.json')); p=f'{ent}/{d}{fv["maps"]["albedo"]}'; a=np.array(Image.open(p).convert('RGBA'))
        solid=a[...,3]>=250; idx=nd.distance_transform_edt(~solid,return_distances=False,return_indices=True)
        soft=~solid; a[...,:3][soft]=a[...,:3][idx[0][soft],idx[1][soft]]
        Image.fromarray(a).save(p,quality=_q(ent),alpha_quality=50,method=6); print('defringed',ent,d)
def colormatch(ent,view,ref='front'):
    r=json.load(open(f'{ent}/frames.json')); g=lambda v: (lambda fv:(f'{ent}/{r["views"][v]["dir"]}{fv["maps"]["albedo"]}'))(json.load(open(f'{ent}/{r["views"][v]["dir"]}frames.json')))
    A=np.array(Image.open(g(view)).convert('RGBA')).astype(np.float32); B=np.array(Image.open(g(ref)).convert('RGBA')).astype(np.float32)
    ma,mb=A[...,3]>128,B[...,3]>128
    for c in range(3):
        x=A[...,c][ma]; y=B[...,c][mb]; A[...,c]=np.where(A[...,3]>0,(A[...,c]-x.mean())/(x.std()+1e-6)*y.std()+y.mean(),A[...,c])
    Image.fromarray(np.clip(A,0,255).astype(np.uint8)).save(g(view),quality=_q(ent),alpha_quality=50,method=6); print('colormatched',ent,view,'->',ref)
if __name__=='__main__':
    if sys.argv[1]=='defringe': defringe(sys.argv[2],sys.argv[3:] or None)
    else: colormatch(sys.argv[2],sys.argv[3],*(sys.argv[4:5] or []))
