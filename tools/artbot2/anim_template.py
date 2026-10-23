#!/usr/bin/env python3
"""Artbot2 v16 animation template tool (reusable): GenerateImage key-pose strips -> feet-locked walk/attack tiles in the
player atlases, following the timing/bob/silhouette template measured from ArtBot's v57/v58 classes (the 'working ones').

Method (same family as ArtBot's v56/v57 pipeline, written standalone so it does not need ArtBot's untracked art/ tree):
  1. measure : read reference atlases (ArtBot's classes) -> per view/clip stats (sole y, crown bob, width, leg spread,
               IoU vs frame 0) and the derived template  (tools/artbot2/anim_template.json 'measured').
  2. keys    : cut a 1xN strip of key poses (flat grey bg, free GenerateImage) into RGBA keys; keys of one strip share
               one scale (strip_h = median crown->sole height), so the in-strip bob/knee-lift survives.
  3. pack    : for every plan entry (key, sy, sx, lean_deg, dy_px) build the tile at 2x, scale the strip so its median
               figure matches the idle tile's figure height, put the soles on the pivot row and the hip centre on the idle
               hip x, downsample, tone-match (Lab) to the idle tile, derive normal + emissive (glow + cool rim) and paste
               the tile into the full AND phone atlases (albedo/normal/emissive).  Only tiles of the listed clips change.
  4. preview : per class/view walk+attack GIFs and a contact sheet; check: feet lock, bob, IoU, lean.
usage:
  anim_template.py measure <player_root> <cls,cls,...>            -> prints + writes measured block into the template json
  anim_template.py keys <cfg.json> <class> [strip ids...]
  anim_template.py pack <cfg.json> <class> [view ...]
  anim_template.py preview <player_root> <out_dir> <suffix> <cls,...> [--ref root:cls,...]
  anim_template.py check <player_root> <cls,...>
cfg.json = {"keys_dir":..., "player_root":..., "classes":{cls:{"strips":[{"id","file","view","names":[...], "cuts":[x..]}],
            "kmul":{"view_key":f}, "plan":{view:{"walk":[[key,sy,sx,lean,dy],...x8], "attack":[...x8]}}}}}
   plan entries may use template macros: "@walk4:<c1>,<p1>,<c2>,<p2>[:sq,st]", "@side8:<k1..k8>[:sq,st]", "@attack8:<windup>,<mid>,<impact>,<recover>"."""
import sys, os, json, io, glob, numpy as np
from PIL import Image
from scipy import ndimage as nd
from skimage import color as skc
HERE=os.path.dirname(os.path.abspath(__file__)); TEMPLATE=os.path.join(HERE,'anim_template.json')
VIEWS=['front','34','side','back']

# ---------------- template ----------------
def load_template(): return json.load(open(TEMPLATE))
def expand(entry,T):
    """macro -> list of 8 [key,sy,sx,lean,dy]"""
    if not isinstance(entry,str): return [list(e)+[0]*(5-len(e)) for e in entry]
    name,args,*opt=entry[1:].split(':'); ks=args.split(','); t=T['macros'][name]
    sq,st=(float(x) for x in opt[0].split(',')) if opt and opt[0] else (t.get('sq',1),t.get('st',1))
    addlean=float(opt[1]) if len(opt)>1 else 0.0
    out=[]
    for slot,sy,sx,lean,dy in t['frames']:
        sy={'sq':sq,'st':st}.get(sy,sy) if isinstance(sy,str) else sy
        sx=(1+(1-sq)*.3) if sx=='sqx' else sx
        out.append([ks[slot] if isinstance(slot,int) else slot,float(sy),float(sx),float(lean)+(addlean if isinstance(slot,int) else 0),float(dy)])
    return out

# ---------------- matte / keys ----------------
def border_bg(a):
    e=np.concatenate([a[:6].reshape(-1,3),a[-6:].reshape(-1,3),a[:,:6].reshape(-1,3),a[:,-6:].reshape(-1,3)]); return np.median(e,0)
def matte(rgb,lo=9,hi=26):
    a=rgb.astype(float); bg=border_bg(a)
    # smooth background field (gens have a slight vignette): estimate from pixels close to bg
    d0=np.sqrt(((a-bg)**2).sum(2)); keep=(d0<lo*1.5).astype(float); sig=40
    field=np.dstack([nd.gaussian_filter(a[...,i]*keep,sig) for i in range(3)])/(nd.gaussian_filter(keep,sig)[...,None]+1e-6)
    field=np.where(nd.gaussian_filter(keep,sig)[...,None]>.05,field,bg)
    d=nd.median_filter(np.sqrt(((a-field)**2).sum(2)),3)
    core=nd.binary_closing(d>hi,iterations=3)
    holes=nd.binary_fill_holes(core)&~core; lb,n=nd.label(holes)
    if n: sz=nd.sum(holes,lb,range(1,n+1)); core|=np.isin(lb,1+np.nonzero(sz<1500)[0])
    lb,n=nd.label(core)
    if n: sz=nd.sum(core,lb,range(1,n+1)); core=np.isin(lb,1+np.nonzero(sz>=150)[0])
    t=np.clip((d-lo)/(hi-lo),0,1); fr=t*t*(3-2*t); near=nd.binary_dilation(core,iterations=3)
    A=np.maximum(core.astype(float),fr*near)
    # decontaminate the fringe: un-mix the background colour
    al=np.clip(A,1e-3,1)[...,None]; fg=np.clip((a-field*(1-al))/al,0,255); rgbo=np.where(A[...,None]>.98,a,fg)
    return rgbo,A
def cut_strip(path,names,cuts=None,flip=False):
    rgb=np.array(Image.open(path).convert('RGB'))
    if flip: rgb=np.ascontiguousarray(rgb[:,::-1])
    rgbo,A=matte(rgb); N=len(names); S=A>.5; W=A.shape[1]
    lb,k=nd.label(nd.binary_dilation(S,iterations=2))   # component mode (ArtBot v57_keys): N biggest blobs = figures, the rest joins the nearest
    if cuts:   # touching figures: split components at the given x lines (gen px)
        band=np.searchsorted(np.array(cuts),np.arange(W))[None,:]; lb=np.where(lb>0,lb*(len(cuts)+1)+band,0); _,lb=np.unique(lb,return_inverse=True); lb=lb.reshape(S.shape); k=lb.max()
    sz=nd.sum(S,lb,range(1,k+1)); bodies=list(1+np.argsort(-sz)[:N])
    cxs={i:np.nonzero(lb==i)[1].mean() for i in range(1,k+1) if sz[i-1]>=20}
    bodies=sorted(bodies,key=lambda i:cxs[i]); own={b:[b] for b in bodies}
    for i,cx in cxs.items():
        if i in bodies: continue
        ys,xs=np.nonzero(lb==i)
        # nearest figure by distance to its pixels (sampled), so a flying skull / staff tip goes to the figure it is closest to
        best=min(bodies,key=lambda b:np.min(np.abs(np.nonzero(lb==b)[1][::50][:,None]-xs[::20][None,:]))+abs(cxs[b]-cx)*.2)
        own[best].append(i)
    out=[]
    for n,b in zip(names,bodies):
        M=np.isin(lb,own[b]); a=A*nd.binary_dilation(M,iterations=2)
        ys,xs=np.nonzero(a>.08)
        rgba=np.dstack([rgbo,a*255]).astype(np.uint8)[ys.min():ys.max()+1,xs.min():xs.max()+1]
        out.append((n,Image.fromarray(rgba),(int(xs.min()),int(ys.min()),int(xs.max()),int(ys.max()))))
    return out
def fig_h(im):
    A=np.array(im)[...,3]>100; ys=np.nonzero(A.any(1))[0]; return ys.max()-ys.min()+1
def drop_specks(im,frac):
    """remove detached alpha islands smaller than frac x the largest one (neighbour FX sliced off by `cuts`)."""
    a=np.array(im); A=a[...,3]>24; lb,n=nd.label(nd.binary_dilation(A,iterations=3))
    if n<2: return im
    sz=nd.sum(A,lb,range(1,n+1)); bad=[i+1 for i,v in enumerate(sz) if v<frac*sz.max()]
    a[...,3]=np.where(np.isin(lb,bad),0,a[...,3]); return Image.fromarray(a)
def cmd_keys(cfgf,cls,only):
    cfg=json.load(open(cfgf)); C=cfg['classes'][cls]; K=os.path.join(cfg['keys_dir'],cls); os.makedirs(K,exist_ok=True)
    man=json.load(open(K+'/keys.json')) if os.path.exists(K+'/keys.json') else {}
    for s in C['strips']:
        if only and s['id'] not in only: continue
        res=cut_strip(os.path.join(os.path.dirname(cfgf),s['file']) if not s['file'].startswith('/') else s['file'],s['names'],s.get('cuts'),s.get('flip',False))
        hs=[fig_h(im) for n,im,_ in res if n!='-' and n not in s.get('exclude_h',[]) and (not s.get('scale_from') or n in s['scale_from'])]
        if s.get('strip_h'): hs=[s['strip_h']]   # explicit (e.g. measured on a standing pose of another strip)
        for n,im,bb in res:
            if n=='-': continue
            if s.get('drop_specks'): im=drop_specks(im,s['drop_specks'])
            im.save(f"{K}/{s['view']}_{n}.png"); man[f"{s['view']}_{n}"]={'strip':s['id'],'strip_h':float(np.median(hs)),'h':int(fig_h(im)),'bbox':bb}
            print(s['view'],n,bb,'h',fig_h(im),'strip_h',np.median(hs))
    json.dump(man,open(K+'/keys.json','w'),indent=1)

# ---------------- tile build ----------------
def hipx(A):
    S=nd.binary_opening(A>.5,iterations=max(3,int(A.shape[0]/50))); ys=np.nonzero(S.any(1))[0]
    if not len(ys): S=A>.5; ys=np.nonzero(S.any(1))[0]
    top,bot=ys.min(),ys.max(); band=S[int(bot-(bot-top)*.62):int(bot-(bot-top)*.40)]
    xs=np.nonzero(band)[1]; return float(xs.mean()) if len(xs) else A.shape[1]/2
def lab(rgb): return skc.rgb2lab(np.clip(rgb,0,255)/255.)
def unlab(L): return np.clip(skc.lab2rgb(L)*255,0,255)
def tone_to(rgba,ref,lift=0.0,glow=None):
    """Lab match to the idle reference. Stats use only near-neutral body pixels (saturated FX such as necrotic smoke
    or arcane light would otherwise drag the hue, e.g. green smoke -> magenta cast); chroma shift clamped to +-5."""
    a=rgba.astype(float); r=ref.astype(float); m=a[...,3]>200; rm=r[...,3]>200
    if m.sum()<20 or rm.sum()<20: return rgba
    la=lab(a[...,:3]); lr=lab(r[...,:3]); keep=glow if glow is not None else np.zeros(m.shape,bool)
    ca=np.hypot(la[...,1],la[...,2]); cr=np.hypot(lr[...,1],lr[...,2])
    mm=m&~keep&(ca<15); rr=rm&(lr[...,0]<=80)&(cr<15)
    if mm.sum()<20: mm=m&~keep
    if rr.sum()<20: rr=rm
    fx=keep|(ca>=20)
    for c in range(3):
        x=la[...,c][mm]; y=lr[...,c][rr]
        if c==0: la[...,c]=np.where(keep,la[...,c],(la[...,c]-x.mean())/(x.std()+1e-6)*y.std()+y.mean()+lift)
        else: la[...,c]=np.where(fx,la[...,c],la[...,c]+np.clip(np.median(y)-np.median(x),-4,4))
    a[...,:3]=unlab(la); return a.astype(np.uint8)
def glow_mask(rgb,A):
    L=lab(rgb.astype(float)); ch=np.hypot(L[...,1],L[...,2])
    g=(L[...,0]>58)&(ch>28)&(A>.5)
    return nd.binary_opening(g,iterations=1)
def normals(rgba):
    a=rgba.astype(float)/255; A=a[...,3]; lum=a[...,:3].mean(2)
    dt=nd.distance_transform_edt(A>.35); dt=np.sqrt(dt/(dt.max()+1e-6))
    det=nd.gaussian_filter(lum,1)-nd.gaussian_filter(lum,6)
    D=np.clip(nd.gaussian_filter(dt,3)+det*.88,0,None)*A; D/=D.max()+1e-6
    gy,gx=np.gradient(nd.gaussian_filter(D,1.0)*60*100/max(A.shape))
    n=np.dstack([-gx,gy,np.ones_like(D)]); n/=np.linalg.norm(n,axis=2,keepdims=True); n=(n*.5+.5)*255
    return np.where(A[...,None]>.02,n,[128,128,255])
def emissive(rgba,glow):
    a=rgba.astype(float); A=a[...,3]/255.; E=nd.gaussian_filter(glow.astype(float),1.0); E=np.clip(E*1.5,0,1)
    em=a[...,:3]*E[...,None]*1.25
    inner=nd.distance_transform_edt(A>.5); band=np.clip(1-(inner-1)/3,0,1)*(inner>0)
    gy,gx=np.gradient(nd.gaussian_filter(A,2)); up=np.clip((gy+gx*.6)/(np.hypot(gx,gy)+1e-6),0,1)
    em+=(band*(.35+.65*up)*.5)[...,None]*np.array([175,195,230])*.35
    return np.clip(em*A[...,None],0,255)
def place(im,k,sy,sx,lean,dy,cell,pivot,ihip2):
    """im (key RGBA) scaled by k (already 2x), squash sy/sx about the soles, lean (deg, + = top toward facing/left) about the
    soles, soles on the pivot row, hip centre on the idle hip x (2x). Returns the 2x canvas + clip report."""
    cw,ch=cell; px,py=pivot; W,H=im.size
    im=im.resize((max(1,int(W*k*sx)),max(1,int(H*k*sy))),Image.LANCZOS)
    if lean: im=im.rotate(lean,resample=Image.BICUBIC,expand=True,center=(im.width/2,im.height))
    A=np.array(im)[...,3]/255.; ys=np.nonzero(A.max(1)>.3)[0]; sole=ys.max()
    room=(py-1)*2-dy*2-4; tall=sole-np.nonzero(A.max(1)>.1)[0].min()
    if tall>room: f=room/tall; im=im.resize((max(1,int(im.width*f)),max(1,int(im.height*f))),Image.LANCZOS); A=np.array(im)[...,3]/255.; ys=np.nonzero(A.max(1)>.3)[0]; sole=ys.max()
    xs=np.nonzero(A.max(0)>.1)[0]; wide=xs.max()-xs.min()
    if wide>cw*2-6: f=(cw*2-6)/wide; im=im.resize((max(1,int(im.width*f)),max(1,int(im.height*f))),Image.LANCZOS); A=np.array(im)[...,3]/255.; ys=np.nonzero(A.max(1)>.3)[0]; sole=ys.max()
    hx=hipx(A); ox=int(round(ihip2-hx)); oy=int(round((py-1)*2+1-sole-dy*2)); ox0=ox
    xs=np.nonzero(A.max(0)>.1)[0]; l,r=ox+xs.min(),ox+xs.max()
    if r>cw*2-3: ox-=r-(cw*2-3)
    if l<3: ox+=3-l
    pad=Image.new('RGBA',(cw*2+2*im.width,ch*2+2*im.height),(0,0,0,0)); pad.alpha_composite(im,(ox+im.width,oy+im.height))
    big=pad.crop((im.width,im.height,im.width+cw*2,im.height+ch*2))
    return big,(ox-ox0)/2
def tile_xy(i,cols,cw,ch): return (i%cols)*cw,(i//cols)*ch
def save_webp(f,im,q,aq=None):
    b=io.BytesIO(); im.save(b,'WEBP',quality=q,method=6,**({'alpha_quality':aq} if aq else {})); open(f,'wb').write(b.getvalue())
def cmd_pack(cfgf,cls,views):
    cfg=json.load(open(cfgf)); T=load_template(); C=cfg['classes'][cls]; K=os.path.join(cfg['keys_dir'],cls); man=json.load(open(K+'/keys.json'))
    root=cfg['player_root']; rep={}
    for view,clips in C['plan'].items():
        if views and view not in views: continue
        d=f'{root}/{cls}/views/{view}'; m=json.load(open(d+'/frames.json')); cw,ch=m['cell']; cols=m['cols']; px,py=m['pivot_px']
        pm=json.load(open(d+'/phone/frames.json')); pw,ph=pm['cell']
        AL=Image.open(d+'/atlas_albedo.webp').convert('RGBA'); NR=Image.open(d+'/atlas_normal.webp').convert('RGB'); EM=Image.open(d+'/atlas_emissive.webp').convert('RGB')
        pAL=Image.open(d+'/phone/atlas_albedo.webp').convert('RGBA'); pNR=Image.open(d+'/phone/atlas_normal.webp').convert('RGB'); pEM=Image.open(d+'/phone/atlas_emissive.webp').convert('RGB')
        nw,nh=NR.width//cols,NR.height//m['rows']; pnw,pnh=pNR.width//cols,pNR.height//m['rows']
        i0=m['clips']['idle']['start']; x,y=tile_xy(i0,cols,cw,ch); idle=np.array(AL.crop((x,y,x+cw,y+ch)))
        rf=cfg.get('ref_idle','').format(cls=cls,view=view)
        if rf and os.path.exists(rf): idle=np.array(Image.open(rf).convert('RGBA'))   # fixed tone/scale reference (pre-v16 idle tile), stable across re-runs
        IA=idle[...,3]/255.; iys=np.nonzero(IA.max(1)>.3)[0]; idle_h=(iys.max()-iys.min()+1)*2
        ihip2=hipx(np.kron(IA,np.ones((2,2))))
        fit=C.get('fit',{}).get(view,1.0)
        for clip,seq in clips.items():
            seq=expand(seq,T); c=m['clips'][clip]; assert c['count']==len(seq),(view,clip,len(seq))
            for j,(n,sy,sx,lean,dy) in enumerate(seq):
                i=c['start']+j; x,y=tile_xy(i,cols,cw,ch)
                if n=='=idle':   # bookend: copy the idle tile (all maps, full + phone) so attack starts/ends exactly on idle
                    for A_,cw_,ch_ in ((AL,cw,ch),(pAL,pw,ph)):
                        x0,y0=tile_xy(i0,cols,cw_,ch_); x1,y1=tile_xy(i,cols,cw_,ch_); t_=A_.crop((x0,y0,x0+cw_,y0+ch_)); A_.paste(Image.new('RGBA',(cw_,ch_),(0,0,0,0)),(x1,y1)); A_.paste(t_,(x1,y1))
                    for A_,w_,h_ in ((NR,nw,nh),(EM,nw,nh),(pNR,pnw,pnh),(pEM,pnw,pnh)):
                        A_.paste(A_.crop((i0%cols*w_,i0//cols*h_,(i0%cols+1)*w_,(i0//cols+1)*h_)),(i%cols*w_,i//cols*h_))
                    rep[f'{view}/{clip}/{j}']={'key':n,'hip_nudge_px':0}; continue
                kn=f'{view}_{n}'
                if n=='=sprite':   # the crisp on-model standing pose this view was built from (views/<v>/sprite.png)
                    im=Image.open(d+'/sprite.png').convert('RGBA'); im=im.crop(im.getchannel('A').point(lambda v:255 if v>60 else 0).getbbox()); meta={'strip_h':fig_h(im)}
                else: im=Image.open(f'{K}/{kn}.png').convert('RGBA'); meta=man[kn]
                if C.get('flip',{}).get(kn): im=im.transpose(Image.FLIP_LEFT_RIGHT)
                k=idle_h/meta['strip_h']*fit*C.get('kmul',{}).get(kn,1.0)*(C.get('sprite_fit',{}).get(view,1.0) if n=='=sprite' else 1.0)
                big,nud=place(im,k,sy,sx,lean,dy,(cw,ch),(px,py),ihip2)
                t=big.resize((cw,ch),Image.LANCZOS); ta=np.array(t)
                g=glow_mask(ta[...,:3],ta[...,3]/255.)
                ta=tone_to(ta,idle,lift=C.get('lift',0.0),glow=g)
                nm=normals(ta); em=emissive(ta,g)
                AL.paste(Image.new('RGBA',(cw,ch),(0,0,0,0)),(x,y)); AL.paste(Image.fromarray(ta),(x,y))
                nmI=Image.fromarray(nm.astype(np.uint8)); emI=Image.fromarray(em.astype(np.uint8))
                NR.paste(nmI.resize((nw,nh),Image.LANCZOS),(i%cols*nw,i//cols*nh)); EM.paste(emI.resize((nw,nh),Image.LANCZOS),(i%cols*nw,i//cols*nh))
                pt=Image.fromarray(ta).resize((pw,ph),Image.LANCZOS); px_,py_=tile_xy(i,cols,pw,ph)
                pAL.paste(Image.new('RGBA',(pw,ph),(0,0,0,0)),(px_,py_)); pAL.paste(pt,(px_,py_))
                pNR.paste(nmI.resize((pnw,pnh),Image.LANCZOS),(i%cols*pnw,i//cols*pnh)); pEM.paste(emI.resize((pnw,pnh),Image.LANCZOS),(i%cols*pnw,i//cols*pnh))
                rep[f'{view}/{clip}/{j}']={'key':n,'hip_nudge_px':nud}
        save_webp(d+'/atlas_albedo.webp',AL,80,40); save_webp(d+'/atlas_normal.webp',NR,70); save_webp(d+'/atlas_emissive.webp',EM,70)
        save_webp(d+'/phone/atlas_albedo.webp',pAL,72,40); save_webp(d+'/phone/atlas_normal.webp',pNR,60); save_webp(d+'/phone/atlas_emissive.webp',pEM,60)
        m.setdefault('anim',{})['artbot2_v16']=C.get('note','v16 GenerateImage key poses via tools/artbot2/anim_template.py'); json.dump(m,open(d+'/frames.json','w'),indent=1)
        print(view,'packed',sum(1 for k in rep if k.startswith(view+'/')),'tiles; nudges',{k:v['hip_nudge_px'] for k,v in rep.items() if k.startswith(view+'/') and abs(v['hip_nudge_px'])>2})
    return rep

# ---------------- measure / check / preview ----------------
def clip_tiles(d,clip,phone=False):
    m=json.load(open(d+('/phone' if phone else '')+'/frames.json')); cw,ch=m['cell']; c=m['clips'][clip]
    A=Image.open(d+('/phone' if phone else '')+'/atlas_albedo.webp').convert('RGBA')
    return m,[A.crop(((i%m['cols'])*cw,(i//m['cols'])*ch,(i%m['cols']+1)*cw,(i//m['cols']+1)*ch)) for i in range(c['start'],c['start']+c['count'])]
def stats(tiles,pivot_y):
    T=[np.array(t)[...,3]>60 for t in tiles]; r={'sole_off':[],'crown':[],'w':[],'legspread':[],'iou_f0':[],'lean':[]}
    for t in T:
        ys=np.nonzero(t.any(1))[0]; xs=np.nonzero(t.any(0))[0]; top,so=ys.min(),ys.max()
        r['sole_off'].append(int(so-(pivot_y-1))); r['crown'].append(int(top)); r['w'].append(int(np.ptp(xs)))
        band=t[int(so-(so-top)*.2):so+1]; bx=np.nonzero(band.any(0))[0]; r['legspread'].append(int(np.ptp(bx)) if len(bx) else 0)
        r['iou_f0'].append(round(float((T[0]&t).sum()/max(1,(T[0]|t).sum())),3))
        S=nd.binary_opening(t,iterations=3); yy=np.nonzero(S.any(1))[0]
        if len(yy)>10:   # body axis lean: x centre of the upper torso band vs hip band (deg, + = top toward image-left)
            h=yy.max()-yy.min(); up=S[yy.min()+int(h*.18):yy.min()+int(h*.38)]; lo=S[yy.min()+int(h*.5):yy.min()+int(h*.65)]
            ux=np.nonzero(up)[1].mean(); lx=np.nonzero(lo)[1].mean(); r['lean'].append(round(float(np.degrees(np.arctan2(lx-ux,h*.4))),1))
        else: r['lean'].append(0)
    r['bob_px']=int(max(r['crown'])-min(r['crown'])); return r
def cmd_measure(root,classes,write=True):
    out={}
    for cls in classes:
        for v in VIEWS:
            d=f'{root}/{cls}/views/{v}'
            if not os.path.exists(d): continue
            for clip in ('walk','attack'):
                m,t=clip_tiles(d,clip); s=stats(t,m['pivot_px'][1]); out[f'{cls}/{v}/{clip}']=s
                print(f'{cls:14s}{v:6s}{clip:7s} bob {s["bob_px"]:3d} crown {s["crown"]} sole {s["sole_off"]} legs {s["legspread"]} iou {s["iou_f0"]} lean {s["lean"]}')
    if write:
        T=load_template(); agg={}
        for v in VIEWS:
            for clip in ('walk','attack'):
                rows=[s for k,s in out.items() if k.endswith(f'/{v}/{clip}')]
                if not rows: continue
                agg[f'{v}/{clip}']={'bob_px_median':float(np.median([r['bob_px'] for r in rows])),'iou_f0_min_median':float(np.median([min(r['iou_f0'][1:]) for r in rows])),
                    'iou_f0_mean_median':float(np.median([np.mean(r['iou_f0'][1:]) for r in rows])),'crown_rel_median':[float(x) for x in np.median([np.array(r['crown'])-r['crown'][0] for r in rows],0)],
                    'legspread_range_median':float(np.median([max(r['legspread'])-min(r['legspread']) for r in rows])),'sole_off_max':int(max(max(abs(x) for x in r['sole_off']) for r in rows))}
        T['measured']={'from':classes,'root':root,'per_view_clip':agg}; json.dump(T,open(TEMPLATE,'w'),indent=1); print('template measured block updated')
    return out
def cmd_check(root,classes):
    T=load_template(); thr=T['thresholds']; bad=0
    for cls,s in cmd_measure(root,classes,write=False).items():
        v,clip=cls.split('/')[1:]
        if max(abs(x) for x in s['sole_off'])>thr['sole_off_px']: print('  FAIL feet',cls,s['sole_off']); bad+=1
        if clip=='walk' and v=='side' and min(s['iou_f0'][1:])>thr['side_walk_iou_min_max']: print('  WARN side walk too static',cls); bad+=1
        if clip=='walk' and max(abs(l-s['lean'][0]) for l in s['lean'])>thr['walk_lean_delta_deg']: print('  WARN lean swing',cls,s['lean'])
    print('check:',bad,'fails'); return bad
def cmd_preview(root,outdir,suffix,classes,refs=()):
    os.makedirs(outdir,exist_ok=True); BG=(92,96,104)
    def strip_frames(r,cls,v,clip,scale=2,H=None):
        d=f'{r}/{cls}/views/{v}'; m,t=clip_tiles(d,clip); cw,ch=m['cell']; py=m['pivot_px'][1]; fr=[]
        for tl in t:
            c=Image.new('RGBA',(cw,ch),BG+(255,)); c.alpha_composite(tl)
            from PIL import ImageDraw; ImageDraw.Draw(c).line([(0,py),(cw,py)],fill=(60,60,64,255)); fr.append(c.resize((cw*scale,ch*scale),Image.NEAREST))
        return fr,m
    for cls in classes:
        for v in VIEWS:
            for clip in ('walk','attack'):
                fr,m=strip_frames(root,cls,v,clip,3); fps=m['clips'][clip]['fps']
                fr[0].convert('RGB').save(f'{outdir}/{cls}_{v}_{clip}_{suffix}.gif',save_all=True,append_images=[f.convert('RGB') for f in fr[1:]],duration=int(1000/fps),loop=0)
    # contact sheet: rows = class/view, walk 8 | attack 8, mine + reference classes, common cell height
    rows=[(root,c) for c in classes]+[(r,c) for r,cs in refs for c in cs]
    tiles=[]; 
    for r,cls in rows:
        for v in VIEWS:
            w,_=strip_frames(r,cls,v,'walk',1); a,m=strip_frames(r,cls,v,'attack',1); tiles.append((f'{cls}/{v}',w,a))
    CW=150; CH=176; W=16*CW+30+110; H=len(tiles)*CH; S=Image.new('RGB',(W,H),(50,52,58))
    from PIL import ImageDraw; dr=ImageDraw.Draw(S)
    for ri,(name,w,a) in enumerate(tiles):
        dr.text((4,ri*CH+80),name,fill=(255,230,120))
        for j,f in enumerate(w+a):
            x=110+j*CW+(30 if j>=8 else 0); S.paste(f.convert('RGB'),(x+(CW-f.width)//2,ri*CH+CH-f.height))
    S.save(f'{outdir}/walk_attack_contact_{suffix}.png'); print('preview ->',outdir)
    # animated lineup: every class side+34 walking together
    frames=[]
    for j in range(8):
        cells=[]
        for r,cls in rows:
            for v in ('front','34','side','back'):
                fr,_=strip_frames(r,cls,v,'walk',2); cells.append(fr[j])
        cwm=max(c.width for c in cells); chm=max(c.height for c in cells); per=4; nrow=len(rows)
        F=Image.new('RGB',(cwm*per,chm*nrow),BG)
        for k,c in enumerate(cells): F.paste(c.convert('RGB'),((k%per)*cwm+(cwm-c.width)//2,(k//per)*chm+chm-c.height))
        frames.append(F)
    frames[0].save(f'{outdir}/lineup_walk_{suffix}.gif',save_all=True,append_images=frames[1:],duration=100,loop=0)
if __name__=='__main__':
    a=sys.argv[1:]
    if a[0]=='measure': cmd_measure(a[1],a[2].split(','))
    elif a[0]=='keys': cmd_keys(a[1],a[2],a[3:])
    elif a[0]=='pack': r=cmd_pack(a[1],a[2],a[3:])
    elif a[0]=='check': sys.exit(1 if cmd_check(a[1],a[2].split(',')) else 0)
    elif a[0]=='preview':
        refs=[]
        if '--ref' in a: i=a.index('--ref'); rr,cs=a[i+1].split(':'); refs=[(rr,cs.split(','))]; a=a[:i]
        cmd_preview(a[1],a[2],a[3],a[4].split(','),refs)
