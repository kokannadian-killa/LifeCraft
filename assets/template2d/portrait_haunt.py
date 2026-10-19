"""v48: bestiary portraits for the haunts (FX-style atlases). Best frame = most visible (alpha x (albedo luma + emissive)) over all clips; composited
on the dark radial portrait bg (normal blend, or additive for additive haunts; emissive added), cropped to content, 512 webp; sets manifest .portrait."""
import json,os,sys,numpy as np
from PIL import Image
R='/workspace/lifecraft/art/sprites/'
def bg(S):
    y,x=np.mgrid[:S,:S]; r=np.hypot(x-S/2,y-S*.45)/(S*.75); v=(1-r.clip(0,1))**1.5
    return np.stack([18+30*v,16+26*v,20+30*v],-1)
def load(d,m,k):
    p=f'{d}_png/atlas_{k}.png'; f=m['maps'].get(k)
    im=Image.open(p) if os.path.exists(p) else (Image.open(d+f) if f else None)
    if im is None: return None
    im=im.convert('RGBA'); return np.asarray(im.resize(tuple(m['atlas']),Image.LANCZOS) if im.size!=tuple(m['atlas']) else im).astype(float)
M=json.load(open(R+'manifest.json'))
for k,e in M['entries'].items():
    if not k.startswith('haunts/'): continue
    d=R+e['dir']; m=json.load(open(d+'frames.json')); cw,ch=m['cell']; A=load(d,m,'albedo'); E=load(d,m,'emissive')
    n=max(c['start']+c['count'] for c in m['clips'].values()); best=None
    for t in range(n):
        c,r=t%m['cols'],t//m['cols']; sl=np.s_[r*ch:(r+1)*ch,c*cw:(c+1)*cw]; a=A[sl][...,3]/255
        sc=(a*(A[sl][...,:3].mean(-1)+(E[sl][...,:3].mean(-1) if E is not None else 0))).sum()
        if best is None or sc>best[0]: best=(sc,sl)
    sl=best[1]; al=A[sl]; a=al[...,3:]/255; em=E[sl][...,:3] if E is not None else 0
    ys,xs=np.nonzero(a[...,0]>.06); x0,x1,y0,y1=xs.min(),xs.max()+1,ys.min(),ys.max()+1; s=int(max(x1-x0,y1-y0)*1.18)+4; cx,cy=(x0+x1)/2,(y0+y1)/2
    S=512; B=bg(S)
    def sq(arr):
        im=Image.fromarray(arr.clip(0,255).astype(np.uint8)); im=im.crop((int(cx-s/2),int(cy-s/2),int(cx-s/2)+s,int(cy-s/2)+s)); return np.asarray(im.resize((S,S),Image.LANCZOS)).astype(float)
    rgba=sq(al); a2=rgba[...,3:]/255; rgb=rgba[...,:3]
    out=B+rgb*a2 if m.get('additive') or e.get('additive') else B*(1-a2)+rgb*a2
    if E is not None: out=out+sq(np.concatenate([em,np.full(em.shape[:2]+(1,),255.)],-1))[...,:3]*.8
    Image.fromarray(out.clip(0,255).astype(np.uint8)).save(d+'portrait.webp',quality=86,method=6); e['portrait']='portrait.webp'; print(k,s)
json.dump(M,open(R+'manifest.json','w'),indent=1)
