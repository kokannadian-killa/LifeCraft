# v65 raven QA pass 1: slice the packed atlases (lossless _png) per view/clip, measure seams / pops / jitter /
# silhouette IoU, write looping GIFs + contact sheet + game-size strips.
# python3 raven_qa.py <sprite_dir> <preview_dir> <scratch_dir> [render_meta.json]
# v65d: with the render meta, perched clips are checked for feet planting: the measured perch contact (toe/tarsus vertices
# touching the perch, per frame, projected) must sit within 1 px of frames.json pivot_px in every view (hop: frames on the perch)
import sys, os, json, numpy as np
from PIL import Image
sp,pv,scr=sys.argv[1:4]; os.makedirs(pv,exist_ok=True); os.makedirs(scr,exist_ok=True)
MAXN=27
VIEWS=['side','34','34s','front','back','below']; BG=np.array([58,60,70],np.float32)
def frames(v):
    fj=json.load(open(f'{sp}/views/{v}/frames.json')); A=np.array(Image.open(f'{sp}/_png/{v}/atlas_albedo.png').convert('RGBA'),np.float32)/255
    E=np.array(Image.open(f'{sp}/_png/{v}/atlas_emissive.png').convert('RGBA'),np.float32)/255
    cw,ch=fj['cell']; out={}
    for c,m in fj['clips'].items():
        fr=[]
        for k in range(m['start'],m['start']+m['count']):
            r,q=divmod(k,fj['cols']); fr.append((A[r*ch:(r+1)*ch,q*cw:(q+1)*cw],E[r*ch:(r+1)*ch,q*cw:(q+1)*cw]))
        out[c]=(fr,m)
    return fj,out
def comp(a,e=None):
    rgb=a[...,:3]*a[...,3:]*255+BG*(1-a[...,3:])
    if e is not None: rgb=rgb+e[...,:3]*e[...,3:]*255*.6
    return np.clip(rgb,0,255)
def d(x,y): return float(np.abs(x[...,:3]*x[...,3:]-y[...,:3]*y[...,3:]).mean()*255+np.abs(x[...,3]-y[...,3]).mean()*255)
def iou(x,y): a=x[...,3]>.5; b=y[...,3]>.5; return float((a&b).sum()/max(1,(a|b).sum()))
def eye(e):
    w=e[...,3]*e[...,:3].max(2); s=w.sum()
    if s<1e-3: return None
    ys,xs=np.mgrid[:w.shape[0],:w.shape[1]]; return np.array([(xs*w).sum()/s,(ys*w).sum()/s])
def cen(x): ys,xs=np.nonzero(x[...,3]>.5); return np.array([xs.mean(),ys.mean()]) if len(xs) else np.zeros(2)
MET=json.load(open(sys.argv[4])) if len(sys.argv)>4 else None
R={}; sheet=[]
for v in VIEWS:
    fj,cl=frames(v)
    for c,(fr,m) in cl.items():
        A=[f[0] for f in fr]; n=len(A)
        st=[d(A[i],A[i+1]) for i in range(n-1)]; ious=[iou(A[i],A[i+1]) for i in range(n-1)]
        C=np.array([cen(a) for a in A]); 
        if m['loop']:
            seam=d(A[-1],A[0]); st_all=st+[seam]; C2=np.vstack([C[-1:],C,C[:1]])
        else:
            seam=None; st_all=st; C2=C
        acc=np.linalg.norm(C2[2:]-2*C2[1:-1]+C2[:-2],axis=1)          # centroid 2nd difference = jitter
        mean=float(np.mean(st_all))
        E=[eye(f[1]) for f in fr]; ej=None
        if all(e is not None for e in E):     # eye glint track = head position; 2nd difference = head jitter
            E=np.array(E); E2=np.vstack([E[-1:],E,E[:1]]) if m['loop'] else E
            ej=round(float(np.linalg.norm(E2[2:]-2*E2[1:-1]+E2[:-2],axis=1).max()),2)
        nb=None if seam is None else round(seam/((st[-1]+st[0])/2),3)   # seam vs its two neighbouring steps (pop >>1, hold <<1)
        R[f'{c}/{v}']=dict(n=n,seam_vs_nb=nb,steps=[round(x,2) for x in st_all],loop=m['loop'],mean_step=round(mean,3),seam=None if seam is None else round(seam,3),
            seam_ratio=None if seam is None else round(seam/mean,3),max_step_ratio=round(max(st_all)/mean,3),
            min_iou=round(min(ious+([iou(A[-1],A[0])] if m['loop'] else [])),3),seam_iou=round(iou(A[-1],A[0]),3) if m['loop'] else None,
            jitter_px=round(float(acc.max()),2),eye_jitter_px=ej,jitter_mean_px=round(float(acc.mean()),2))
        if MET and c in ('perch_idle','hop','caw'):
            K=fj['cell'][0]/MET['res']; px,py=m['pivot_px']; cp=[q for q in MET['clips'][c]['contact_px'][v] if q is not None]
            R[f'{c}/{v}']['feet_dx_dy_px']=[round(max(abs(q[0]*K-px) for q in cp),2),round(max(abs(q[1]*K-py) for q in cp),2),len(cp)]
        # GIF at game cell (192) composited, emissive added
        ims=[Image.fromarray(comp(a,e).astype(np.uint8)) for a,e in fr]
        dur=int(1000/m['fps']); durs=[dur]*n
        if not m['loop']: durs[-1]=dur*6
        ims[0].save(f'{pv}/v65_raven_{c}_{v}.gif',save_all=True,append_images=ims[1:],duration=durs,loop=0,optimize=True)
        sheet.append(np.hstack([np.array(im.resize((96,96),Image.LANCZOS)) for im in ims]+[np.full((96,96*(MAXN-n),3),20,np.uint8)]))
        # game-size strips 64 + 128
        for gs in (64,128):
            st_=np.hstack([np.array(im.resize((gs,gs),Image.LANCZOS)) for im in ims]); Image.fromarray(st_).save(f'{scr}/g{gs}_{v}_{c}.png')
S=np.vstack(sheet); Image.fromarray(S).save(f'{pv}/v65_raven_sheet.jpg',quality=88)
json.dump(R,open(f'{scr}/qa1.json','w'),indent=1)
print(f"{'clip/view':22s} n  loop  mean  seam  seam/mean maxstep/mean minIoU jitter(max/mean px) eye_jit seam/nb")
for k,r in R.items(): print(f"{k:22s} {r['n']:2d} {str(r['loop'])[0]} {r['mean_step']:6.2f} {str(r['seam']):>6s} {str(r['seam_ratio']):>6s} {r['max_step_ratio']:6.2f} {r['min_iou']:5.2f} {r['jitter_px']:5.2f}/{r['jitter_mean_px']:4.2f} {r['eye_jitter_px']} {r['seam_vs_nb']} {r.get('feet_dx_dy_px','')}")
