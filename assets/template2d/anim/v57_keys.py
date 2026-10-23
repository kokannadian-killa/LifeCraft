"""v57 step A: matte GenerateImage key-pose gens (single pose or a 1xN strip of poses on flat grey) -> per-pose RGBA cut-outs,
colour-matched to the view's sprite.png.  usage: v57_keys.py <class> <cfg.json>
cfg: [{"file":"<attachment hash prefix>","view":"34","names":["c1","p1","c2","p2"]}, ...]   (names left->right, "-" = skip)"""
import sys, os, glob, json, numpy as np
from PIL import Image
from scipy import ndimage as nd
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import cutout, colortx
ATT='/cursor/stores/store-6c8bddf0-4d2e-4fb5-800c-ff728d282904/grok-bot/agents/708c908a-dd50-449c-8d7d-4202405e2ce6/attachments'
cls,cfgf=sys.argv[1],sys.argv[2]; cfg=json.load(open(cfgf))
OUT=f'/workspace/artbot_tmp/v57/keys/{cls}'; os.makedirs(OUT,exist_ok=True)
SP=f'/workspace/lifecraft/art/sprites/player/{cls}/views'
man=json.load(open(OUT+'/keys.json')) if os.path.exists(OUT+'/keys.json') else {}
def match(rgb,A,ref):
    m=A>.5; R=np.array(ref).astype(float); rm=R[...,3]>128
    la=colortx.rgb2lab(rgb.astype(float)); lr=colortx.rgb2lab(R[...,:3])
    for c in range(3):
        a=la[...,c][m]; b=lr[...,c][rm]; la[...,c]=(la[...,c]-a.mean())/(a.std()+1e-6)*b.std()+b.mean() if c==0 else la[...,c]-a.mean()+b.mean()
    return np.clip(colortx.lab2rgb(la),0,255)
only=sys.argv[3:] 
for e in cfg:
    if only and e['file'] not in only: continue
    f=glob.glob(f"{ATT}/{e['file']}*.jpg")[0]; names=e['names']; N=len(names)
    rgb=np.array(Image.open(f).convert('RGB'))
    if e.get('flip'): rgb=np.ascontiguousarray(rgb[:,::-1])   # mirrored gen (shield on the wrong arm): names still left->right after the flip
    A=cutout.matte(rgb)
    S=A>.5; H=nd.binary_fill_holes(S)&~S; lb,k=nd.label(H)
    if k:
        sz=nd.sum(H,lb,range(1,k+1)); small=sz<S.sum()*.004/N
        if e.get('keep_bg_holes'):   # halo-ring interiors: a small hole whose colour is the flat backdrop stays transparent
            bg=np.median(np.concatenate([rgb[:8].reshape(-1,3),rgb[-8:].reshape(-1,3)]),0)
            for i in np.where(small)[0]:
                if np.abs(rgb[lb==i+1].astype(float).mean(0)-bg).max()<22: small[i]=False
        A=np.where(np.isin(lb,1+np.where(small)[0]),1.,A)
    if e.get('halo_hollow'):   # the gen paints the halo as a warm glow DISC; the on-model halo is a hollow ring -> clear the glow inside each ring ellipse
        fr=rgb.astype(float); R,G,B=fr[...,0],fr[...,1],fr[...,2]; L=(R+G+B)/3
        ring=(R>165)&(R-B>70)&(G>110); rl,rk=nd.label(nd.binary_dilation(ring,iterations=2)); yy,xx=np.mgrid[:A.shape[0],:A.shape[1]]
        glow=(L>135)&(R-B>12)&(R-B<=70)&(np.abs(R-G)<45)
        for sl in nd.find_objects(rl):
            h,w=sl[0].stop-sl[0].start,sl[1].stop-sl[1].start
            if h<30 or w<30: continue
            cy,cx,ry,rx=(sl[0].start+sl[0].stop)/2,(sl[1].start+sl[1].stop)/2,h/2*.93,w/2*.93
            cl=(((yy-cy)/ry)**2+((xx-cx)/rx)**2<1)&glow&~ring; gl,gk=nd.label(cl)
            if gk: gs=nd.sum(cl,gl,range(1,gk+1)); A=np.where(np.isin(gl,1+np.where(gs>=150)[0]),0.,A)   # small glints on the helmet stay
    lb,k=nd.label(A>.5); W=A.shape[1]
    if e.get('cuts'):   # touching figures: split components at the given x lines (1280-px gen coords)
        band=np.searchsorted(np.array(e['cuts']),np.arange(W))[None,:]; lb=np.where(lb>0,lb*(len(e['cuts'])+1)+band,0); _,lb=np.unique(lb,return_inverse=True); lb=lb.reshape(A.shape); k=lb.max()
    sz=nd.sum(A>.5,lb,range(1,k+1))
    order=np.argsort(-sz); bodies=list(order[:N]+1)
    cx={i:np.nonzero(lb==i)[1].mean() for i in range(1,k+1) if sz[i-1]>=sz.max()*.01}
    bodies=sorted(bodies,key=lambda i:cx[i]); own={b:[b] for b in bodies}
    for i in cx:
        if i in bodies: continue
        own[min(bodies,key=lambda b:abs(cx[b]-cx[i]))].append(i)
    ref=Image.open(f"{SP}/{e['view']}/sprite.png").convert('RGBA')
    for n,b in zip(names,bodies):
        if n=='-': continue
        M=nd.binary_dilation(np.isin(lb,own[b]),iterations=4); a=A*M
        col=match(rgb,a,ref); rgba=np.dstack([col,a*255]).astype(np.uint8); ys,xs=np.nonzero(rgba[...,3]>20)
        Image.fromarray(rgba).crop((xs.min(),ys.min(),xs.max()+1,ys.max()+1)).save(f"{OUT}/{e['view']}_{n}.png")
        man[f"{e['view']}_{n}"]={'src':os.path.basename(f),'bbox':[int(xs.min()),int(ys.min()),int(xs.max()),int(ys.max())]}
        print(e['view'],n,man[f"{e['view']}_{n}"]['bbox'],flush=True)
json.dump(man,open(OUT+'/keys.json','w'),indent=1)
