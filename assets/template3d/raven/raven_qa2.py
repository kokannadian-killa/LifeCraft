# v65 raven QA pass 2 (independent of pass 1): decodes the SHIPPED WebP atlases (full + phone) using only frames.json,
# re-renders the preview GIFs + contact sheet from them, re-measures with different metrics:
#   luminance RMS of the composite over a game-like background (seam / step), alpha>0.25 silhouette IoU,
#   bbox-area jump, feet-planting check for perched clips, and phone vs full consistency.
# v65d: + flicker at 64 px game size on perched clips: per-pixel temporal 2nd difference of luma |L_t-(L_t-1+L_t+1)/2| on
#   static-ish pixels (opaque in 3 consecutive frames, shipped normal map within ~3.6 deg), neighbours motion-compensated
#   by their alpha centroid when that matches better; reports d1 (mean |dL|), d2p99 and % pixels popping > .08
# python3 raven_qa2.py <sprite_dir> <preview_dir> <scratch_dir>
import sys, os, json, numpy as np
from PIL import Image
sp,pv,scr=sys.argv[1:4]; os.makedirs(scr,exist_ok=True)
MAXN=27
VIEWS=['side','34','34s','front','back','below']; BG=np.array([46,44,52],np.float32)   # warmer/darker than pass 1
def load(v,sub=''):
    fj=json.load(open(f'{sp}/views/{v}/{sub}frames.json'))
    A=np.array(Image.open(f'{sp}/views/{v}/{sub}'+fj['maps']['albedo']).convert('RGBA'),np.float32)/255
    Nm=np.array(Image.open(f'{sp}/views/{v}/{sub}'+fj['maps']['normal']).convert('RGB'),np.float32)/255*2-1
    E=np.array(Image.open(f'{sp}/views/{v}/{sub}'+fj['maps']['emissive']).convert('RGBA'),np.float32)/255
    cw,ch=fj['cell']; cut=lambda M,k:M[(k//fj['cols'])*ch:(k//fj['cols']+1)*ch,(k%fj['cols'])*cw:(k%fj['cols']+1)*cw]
    return fj,{c:([(cut(A,k),cut(E,k),cut(Nm,k)) for k in range(m['start'],m['start']+m['count'])],m) for c,m in fj['clips'].items()}
def g64(x): return np.array([np.array(Image.fromarray(x[...,k].astype(np.float32),'F').resize((64,64),Image.BOX)) for k in range(x.shape[2])]).transpose(1,2,0)
def flicker(fr):
    # fr: [(albedo, emissive, normal)] at 192 -> metrics at 64
    def cen(a): w=a[...,3]; ys,xs=np.mgrid[:w.shape[0],:w.shape[1]]; return (ys*w).sum()/w.sum(),(xs*w).sum()/w.sum()
    C=[cen(a) for a,_,_ in fr]; n=len(fr); d1=[];d2=[]
    def get(j,i):
        cand=[(0,0),(int(round(C[i][0]-C[j][0])),int(round(C[i][1]-C[j][1])))]
        sh=min(cand,key=lambda q:np.abs(np.roll(fr[j][0][...,3],q,(0,1))-fr[i][0][...,3]).sum())
        a=np.roll(fr[j][0],sh,(0,1)); nn=np.roll(fr[j][2],sh,(0,1))
        pm=np.dstack([a[...,:3]*a[...,3:],a[...,3:]]); g=g64(pm); A=g[...,3]; L=(g[...,:3]/np.maximum(A[...,None],1e-4))@np.array([.2126,.7152,.0722])
        N=g64(nn); N/=np.maximum(np.linalg.norm(N,axis=2,keepdims=True),1e-6); return L,A,N
    for i in range(n):
        (L0,A0,n0),(L1,A1,n1),(L2,A2,n2)=get((i-1)%n,i),get(i,i),get((i+1)%n,i)
        m=(A0>.95)&(A1>.95)&(A2>.95)&((n0*n1).sum(2)>.998)&((n2*n1).sum(2)>.998)
        if m.sum()<3: continue
        d1.append(np.abs(L1-L0)[m]); d2.append(np.abs(L1-(L0+L2)/2)[m])
    if not d1: return None
    d1=np.concatenate(d1); d2=np.concatenate(d2)
    return dict(d1=round(float(d1.mean()),4),d2p99=round(float(np.percentile(d2,99)),4),pops_pct=round(float((d2>.08).mean()*100),2),static_px=int(len(d2)/n))
def comp(a,e): return np.clip(a[...,:3]*a[...,3:]*255+BG*(1-a[...,3:])+e[...,:3]*e[...,3:]*150,0,255)
def lum(x): return x@np.array([.2126,.7152,.0722],np.float32)
def rms(x,y): return float(np.sqrt(((lum(x)-lum(y))**2).mean()))
def sil(a): return a[...,3]>.25
def iou(a,b): return float((a&b).sum()/max(1,(a|b).sum()))
def bba(a):
    ys,xs=np.nonzero(a); return (np.ptp(xs)+1)*(np.ptp(ys)+1) if len(xs) else 0
R={}; sheet=[]
for v in VIEWS:
    fj,cl=load(v); fjp,clp=load(v,'phone/')
    for c,(fr,m) in cl.items():
        n=len(fr); C=[comp(a,e) for a,e,_ in fr]; S=[sil(a) for a,_,_ in fr]
        idx=list(range(n-1))+([n-1] if m['loop'] else []); nx=lambda i:(i+1)%n
        st=[rms(C[i],C[nx(i)]) for i in idx]; io=[iou(S[i],S[nx(i)]) for i in idx]; ba=[bba(s) for s in S]
        bj=[abs(ba[nx(i)]-ba[i])/max(1,(ba[i]+ba[nx(i)])/2) for i in idx]
        r=dict(n=n,loop=m['loop'],fps=m['fps'],mean_rms=round(float(np.mean(st)),3),max_rms_ratio=round(max(st)/np.mean(st),2),
               min_iou=round(min(io),3),max_bbox_jump=round(max(bj),3))
        if m['loop']: r.update(seam_rms=round(st[-1],3),seam_ratio=round(st[-1]/np.mean(st),3),seam_iou=round(io[-1],3))
        if c in ('perch_idle','caw','hop'):        # feet planted at pivot: lowest opaque row under the pivot column band
            px,py=m['pivot_px']; low=[]
            for a,_,_ in fr:
                band=a[:,int(px)-14:int(px)+14,3]>.5; rows=np.nonzero(band.any(1))[0]; low.append(int(rows.max()) if len(rows) else -1)
            r['feet_row']=low; r['pivot_y']=py
            r['feet_gap_px']=[round(x+1-py,2) for x in low]   # v65f: bottom EDGE of the lowest opaque row (row index+1) minus pivot_y (pivot is an edge coordinate)
        if c in ('perch_idle','hop','caw'): r['flicker64']=flicker(fr)
        # phone vs full: downsampled full alpha vs phone alpha
        ph=clp[c][0]; r['phone_alpha_err']=round(float(np.mean([np.abs(np.array(Image.fromarray((a[...,3]*255).astype(np.uint8)).resize(p[0].shape[1::-1],Image.BILINEAR),np.float32)/255-p[0][...,3]).mean() for (a,_,_),p in zip(fr,ph)])),4)
        R[f'{c}/{v}']=r
        ims=[Image.fromarray(x.astype(np.uint8)) for x in C]; d=int(1000/m['fps']); durs=[d]*n
        if not m['loop']: durs[-1]=d*6
        ims[0].save(f'{pv}/v65_raven_{c}_{v}.gif',save_all=True,append_images=ims[1:],duration=durs,loop=0,optimize=True)
        sheet.append(np.hstack([np.array(im.resize((96,96),Image.LANCZOS)) for im in ims]+[np.full((96,96*(MAXN-n),3),20,np.uint8)]))
        for gs in (64,128):   # game size strips straight from the phone atlas (64) and full atlas (128)
            src=[comp(p[0],p[1]) for p in ph] if gs==64 else C
            Image.fromarray(np.hstack([np.array(Image.fromarray(x.astype(np.uint8)).resize((gs,gs),Image.LANCZOS)) for x in src])).save(f'{scr}/g{gs}_{v}_{c}.png')
Image.fromarray(np.vstack(sheet)).save(f'{pv}/v65_raven_sheet.jpg',quality=88)
json.dump(R,open(f'{scr}/qa2.json','w'),indent=1)
print(f"{'clip/view':20s} n  mean_rms seam_ratio max/mean minIoU bboxjump phoneErr feet")
for k,r in R.items():
    ft='' if 'feet_row' not in r else f"rows {min(r['feet_row'])}-{max(r['feet_row'])} pivot_y {r['pivot_y']} edge-gap {r['feet_gap_px'][0]:+.2f} (|max| {max(abs(g) for g in r['feet_gap_px']):.2f})"
    fl='' if not r.get('flicker64') else ' flicker64 d1 %(d1).4f d2p99 %(d2p99).4f pops %(pops_pct).2f%% static_px %(static_px)d'%r['flicker64']
    print(f"{k:20s} {r['n']:2d} {r['mean_rms']:7.2f} {str(r.get('seam_ratio','-')):>8s} {r['max_rms_ratio']:6.2f} {r['min_iou']:6.2f} {r['max_bbox_jump']:6.2f} {r['phone_alpha_err']:7.4f} {ft}{fl}")
