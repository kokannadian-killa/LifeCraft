"""v70b/v70c: add a real 90deg `side` view to player/avatar (the Wanderer) WITHOUT touching its front/34/back files.
usage: build_avatar_side.py <side_src.png> <avatar_dir> <work_dir> [stride.json]
1. make_enemy.build_view (spec char_avatar.json, cell_h 144 like front) -> every clip from the template puppet.
2. walk/run REPLACED by a real profile stride (stride.json, tile px of the pre-pack canvas): the legs below the cloak hem are cut out,
   duplicated (far leg darker, drawn first) and swung about the hip; the stance foot sweeps back at exactly the runtime ground speed
   (walk 0.14 m/frame = 1.4 m/s @10 fps, run 0.2286 m/frame = 3.2 m/s @14 fps, mapsprites stride sync; 81.13 px/m = cell 166 px / height_m 2.046),
   the hip drops L-sqrt(L^2-x^2) so the stance foot stays on the ground, the swing foot lifts, the cloak below the waist shears (hem swing/drag), run leans.
3. idle feet-to-head matched to front (same px/m), packed onto the SAME 108x166 cell / pivot [54,164] as front/34/back (stance-feet pivot x,
   collapsed clips re-centred on torso); detached FX (hurt/death sparkles) pulled >= 3 px inside the cell.
4. look matched to the 34 view's cells: 2 px defringe, Gaussian blur of premultiplied RGB (sigma searched so the opaque-pixel Laplacian
   variance equals 34's), then Lab mean/std match of L, a, b on opaque pixels to all 34 idle cells (FX pixels kept, hurt flash undone/re-applied); histogram
   distance to 34 reported. sprite.png matched to 34's the same way.
Phone, sprite.webp and KTX2 are made by the caller (v48/v63 settings, see notes v70)."""
import sys, os, json, math, shutil, numpy as np, cv2
from PIL import Image
from scipy import ndimage as nd
T=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,T)
import make_enemy as ME, repack as RP
from stance import stance_cx_frame, LOCOMOTION
src,av,work=sys.argv[1],sys.argv[2].rstrip('/'),sys.argv[3].rstrip('/'); SJ=json.load(open(sys.argv[4])) if len(sys.argv)>4 else None
spec=json.load(open(f'{T}/specs/char_avatar.json')); spec['out']=work
ME.ATTACK_LEAN=spec.get('attack_lean',0); ME.CL={k:tuple(v) for k,v in spec['clips'].items()}; spec['_pal']=ME.palette_lut(spec)
view={'src':os.path.abspath(src),'webp_q':46,'alpha_q':38}
sd=f'{work}/views/side'; ME.build_view(spec,view,sd)
fv=json.load(open(f'{sd}/frames.json')); A,aux=RP._load(sd,fv)
ff=json.load(open(f'{av}/views/front/frames.json')); AF,_=RP._load(f'{av}/views/front',ff)
cols=fv['cols']
def tile_box(i,f): w,h=f['cell']; return ((i%f['cols'])*w,(i//f['cols'])*h,(i%f['cols']+1)*w,(i//f['cols']+1)*h)

# ---------- 2. real stride ----------
def idle_h(A,fv):
    cw,ch=fv['cell']; i0=fv['clips']['idle']['start']; t=np.asarray(A.crop(tile_box(i0,fv)))[...,3]>128
    r=t.sum(1); ys=np.where(r>=max(3,r.max()*.02))[0]; return ys.max()+1-ys.min()
S_PRE=idle_h(AF,ff)/idle_h(A,fv)
PX_M=166/2.046/S_PRE   # px per metre in the pre-pack canvas (the pack rescales by S_PRE)
def rot(im,phi,pivot,dx=0,dy=0):
    """rotate by phi (rad, + swings the part below the pivot towards +x) about pivot, then translate."""
    c,s=math.cos(phi),math.sin(phi); px,py=pivot
    # forward: x'=px+c(x-px)+s(y-py)+dx ; y'=py-s(x-px)+c(y-py)+dy  -> inverse for PIL
    X0,Y0=px+dx,py+dy
    return im.transform(im.size,Image.AFFINE,(c,-s,px-c*X0+s*Y0,s,c,py-s*X0-c*Y0),Image.BICUBIC)
def shear_rows(im,y0,y1,amp):
    a=np.array(im); out=a.copy(); h=a.shape[0]
    for y in range(int(y0),h):
        f=min(max((y-y0)/max(y1-y0,1),0),1.3)**1.5; d=amp*f
        if abs(d)<.05: continue
        xs=np.arange(a.shape[1])-d; x0=np.floor(xs).astype(int); t=(xs-x0)[:,None]
        ok0=(x0>=0)&(x0<a.shape[1]); ok1=(x0+1>=0)&(x0+1<a.shape[1])
        r0=np.where(ok0[:,None],a[y,np.clip(x0,0,a.shape[1]-1)],0).astype(float); r1=np.where(ok1[:,None],a[y,np.clip(x0+1,0,a.shape[1]-1)],0).astype(float)
        out[y]=(r0*(1-t)+r1*t).round().astype(a.dtype)
    return Image.fromarray(out)
def stride(clip,nf):
    S=SJ; i0=fv['clips']['idle']['start']; box=tile_box(i0,fv)
    base=[A.crop(box)]+[aux[k][0].crop(box) for k in ('normal','emissive')]
    al=np.array(base[0])[...,3]; H,W=al.shape; Y,X=np.mgrid[:H,:W]
    lx0,lx1=S['legs_x']; ly0=S['legs_y0']; feet=S['feet_y']; hip=tuple(S['hip']); L=feet-hip[1]
    legm=(X>=lx0)&(X<=lx1)&(Y>=ly0)&(al>0)
    ext=S.get('leg_extend',14)
    def leg_layer(im,dark):
        a=np.array(im.convert('RGBA')).astype(float); o=np.zeros_like(a); o[legm]=a[legm]
        band=o[ly0:ly0+3].copy()                       # extend the leg up under the cloak so a swung leg never shows its cut top
        for y in range(ly0-ext,ly0): o[y]=np.where(band[0][...,3:]>0,band[0],o[y])
        if dark is not None: o[...,:3]*=dark
        return Image.fromarray(o.clip(0,255).astype(np.uint8))
    BL=S.get('blade'); bladem=np.zeros_like(legm)
    if BL:   # the point-down sword: thin alpha (removed by a 5x5 opening) inside BL.region -> own layer, tilted forward about the hand
        x0,y0,x1,y1=BL['region']; al8=(al>40).astype(np.uint8); thick=cv2.dilate(cv2.morphologyEx(al8,cv2.MORPH_OPEN,np.ones((5,5),np.uint8)),np.ones((3,3),np.uint8))
        bladem=(al>0)&(thick==0)&(X>=x0)&(X<=x1)&(Y>=y0)&(Y<=y1)&~legm; bladem=nd.binary_dilation(bladem,iterations=1)&(al>0)&~legm&(X<=x1)
    KY=int(round(hip[1]+L*S.get('knee_frac',.55))); kr=np.where(legm[KY])[0]; KX=float(kr.mean()) if len(kr) else float(hip[0])
    def knee(lay,phi):
        if abs(phi)<1e-3: return lay
        a=np.array(lay); up=a.copy(); up[KY:,...,3]=0; lo=a.copy(); lo[:KY-3,...,3]=0   # lower overlaps 3 rows so the joint never opens
        return Image.alpha_composite(rot(Image.fromarray(lo),phi,(KX,KY)),Image.fromarray(up))
    def blade_layer(im):
        a=np.array(im.convert('RGBA')).copy(); a[~bladem,3]=0; return Image.fromarray(a)
    def body_layer(im):
        a=np.array(im.convert('RGBA')).copy(); a[legm|bladem,3]=0; return Image.fromarray(a)
    mode=['RGBA','RGB','RGB']; bgc=[(0,0,0,0),(128,128,255),(0,0,0)]
    P=S[clip]; Xs=P['speed_m_per_frame']*PX_M*(nf*P.get('stance',.5))/2*S.get('sweep_gain',1)   # sweep_gain: the boot sole rolls as the leg swings, so the measured contact moves ~12% less than the hip-arc point   # stance sweep half-width: foot moves speed px/frame while planted
    out=[]; dbg=[]
    for k in range(nf):
        p=k/nf; feetpos=[]
        feetphase=(p,(p+.5)%1)
        for ph in feetphase:                       # near, far
            st=P.get('stance',.5)
            if ph<st: x=-Xs+2*Xs*ph/st; lift=0
            else: q=(ph-st)/(1-st); x=Xs*math.cos(math.pi*q); lift=P['lift']*math.sin(math.pi*q)
            feetpos.append((x,lift))
        xs_st=[x for x,l in feetpos if l==0] or [0]; drop=max(L-math.sqrt(max(L*L-x*x,1)) for x in xs_st)
        lean=math.radians(P.get('lean_deg',0)); sw=math.sin(2*math.pi*p+P.get('hem_phase',0))
        tiles=[]
        for ci,im in enumerate(base):
            can=Image.new('RGBA',im.size,(0,0,0,0) if ci==0 else bgc[ci]+(0,))
            for j,(x,lift) in reversed(list(enumerate(feetpos))):   # far leg first
                lay=leg_layer(im,(S.get('far_dark',.6) if (j==1 and ci==0) else None))
                if lift>0 and P.get('knee_deg',0):   # v70c: swing-leg knee bend, peaks at the passing pose (shin folds back, foot towards +x)
                    ph=feetphase[j]; q=(ph-P.get('stance',.5))/(1-P.get('stance',.5)); lay=knee(lay,math.radians(P['knee_deg'])*math.sin(math.pi*q)**2)
                phi=math.asin(max(-.95,min(.95,x/L)))
                can=Image.alpha_composite(can,rot(lay,phi,hip,0,drop-lift))
            b=body_layer(im); b=shear_rows(b,S['waist_y'],S['hem_y'],P['hem_drag']+P['hem_swing']*sw)
            b=rot(b,lean,(hip[0],feet),0,drop)                 # lean the body forward (top towards -x) about the feet line
            can=Image.alpha_composite(can,b)
            if BL:   # sword: tip swung forward (ahead of the leading foot) + a small arm swing, then the same lean/drop as the body
                bd=blade_layer(im); bd=rot(bd,-math.radians(P.get('blade_deg',0)+BL.get('swing_deg',0)*math.sin(2*math.pi*p+math.pi)),tuple(BL['hand']))
                bd=rot(bd,lean,(hip[0],feet),0,drop); can=Image.alpha_composite(can,bd)
            if ci>0:   # aux maps: fill transparent with the map's bg so repack sees the same layout
                bgim=Image.new('RGB',im.size,bgc[ci]); bgim.paste(can.convert('RGB'),mask=can.getchannel('A')); can=bgim
            tiles.append(can)
        out.append(tiles); dbg.append([round(x,2) for x,_ in feetpos]+[round(drop,2)])
    return out,dbg
if SJ:
    rep={}
    for clip in ('walk','run'):
        c=fv['clips'][clip]; fr,dbg=stride(clip,c['count']); rep[clip]=dbg
        for j,(ta,tn,te) in enumerate(fr):
            b=tile_box(c['start']+j,fv); A.paste(ta,b[:2]); aux['normal'][0].paste(tn,b[:2]); aux['emissive'][0].paste(te,b[:2])
    json.dump(rep,open(f'{work}/stride_feet.json','w'),indent=1); A.save(f'{work}/after_stride.png'); print('stride feet x/drop per frame',rep)

# ---------- 3. scale + pack on the front's cell ----------
hf,hs=idle_h(AF,ff),idle_h(A,fv); s=hf/hs; print('idle height front',hf,'side',hs,'scale',round(s,4))
fv,A,aux=RP._rescale(fv,A,aux,s)
feet,body=RP._idle_body_and_feet(A,fv)
from stance import stance_cx_clip
feet=stance_cx_clip(np.asarray(A)[...,3],fv,'idle')   # v70b: idle stance only (the real stride's wide walk/run feet would pull the median off the idle feet)
px,yb,ext=RP._measure_with_pivot(A,fv,feet); print('side pivot x',round(px,2),'feet row',yb)
H=ff['cell'][1]; top=ff['pivot_px'][1]; W=ff['cell'][0]; half=int(ff['pivot_px'][0]); FXM=5   # 3 px + the 2 px the look blur adds
cw,ch=fv['cell']; n=RP._nframes(fv); rows=math.ceil(n/cols); dx,dy=int(round(half-px)),int(round(top-yb))
a_arr=np.asarray(A)[...,3]; xshift=[0]*n
for cn,c in fv['clips'].items():
    if cn in LOCOMOTION or cn in ('death','die'): continue
    for i in range(c['start'],c['start']+c['count']):
        t=a_arr[(i//cols)*ch:(i//cols+1)*ch,(i%cols)*cw:(i%cols+1)*cw]
        if (t>24).any():
            sx=stance_cx_frame(t,mode='body')
            if sx is not None: xshift[i]=int(round(px-sx))
# FX: connected alpha components that are not the body, moved so they sit >= FXM px inside the cell (same move on every map)
PAD=80
def placed(im,i,bg):
    big=Image.new(im.mode,(W+2*PAD,H+2*PAD),bg); big.paste(im.crop(((i%cols)*cw,(i//cols)*ch,(i%cols+1)*cw,(i//cols+1)*ch)),(PAD+dx+xshift[i],PAD+dy)); return big
fxmoves={}
for i in range(n):
    a=np.array(placed(A,i,(0,0,0,0)))[...,3]>8; lab,k=nd.label(a,structure=np.ones((3,3)))
    if k<2: continue
    sz=nd.sum(a,lab,range(1,k+1)); main=1+int(np.argmax(sz)); mv=[]
    fx_clip=any(c['start']<=i<c['start']+c['count'] for cn,c in fv['clips'].items() if cn in ('hurt','death'))
    for j,sl in enumerate(nd.find_objects(lab),1):
        grounded=sl[0].stop-PAD>=top-10          # touches the feet line = the body (in late death the biggest blob is the rising sparkle cloud)
        if (j==main and not fx_clip) or (fx_clip and grounded): continue
        y0,y1,x0,x1=sl[0].start-PAD,sl[0].stop-PAD,sl[1].start-PAD,sl[1].stop-PAD
        mx=(FXM-x0 if x0<FXM else 0)+(W-FXM-x1 if x1>W-FXM else 0); my=(FXM-y0 if y0<FXM else 0)+(H-FXM-y1 if y1>H-FXM else 0)
        if mx or my: mv.append((j,mx,my))
    if mv: fxmoves[i]=(lab,mv)
def pack(im,bg,mode):
    out=Image.new(mode,(W*cols,H*rows),bg)
    for i in range(n):
        big=placed(im,i,bg)
        if i in fxmoves:
            lab,mv=fxmoves[i]; arr=np.array(big); src=arr.copy(); bgv=np.array(bg[:arr.shape[2]] if isinstance(bg,tuple) else bg)
            for j,mx,my in mv:
                m=nd.binary_dilation(lab==j,iterations=2); arr[m]=bgv
            for j,mx,my in mv:
                m=nd.binary_dilation(lab==j,iterations=2); ys,xs=np.nonzero(m); arr[ys+my,xs+mx]=src[ys,xs]
            big=Image.fromarray(arr)
        out.paste(big.crop((PAD,PAD,PAD+W,PAD+H)),((i%cols)*W,(i//cols)*H))
    return out
print('FX components moved inside the cell in frames',sorted(fxmoves))

# ---------- 4. look: match the 34 view ----------
def defringe(im,r=2):
    a=np.array(im).astype(np.float32); al=a[...,3]>8; inner=cv2.erode((a[...,3]>200).astype(np.uint8),np.ones((3,3),np.uint8),iterations=r).astype(np.float32)
    k=(2*r+3,2*r+3); num=cv2.blur(a[...,:3]*inner[...,None],k); den=cv2.blur(inner,k)[...,None]; edge=al&(inner<.5)&(den[...,0]>1e-3)
    fill=num/np.maximum(den,1e-3); a[...,:3][edge]=np.minimum(a[...,:3][edge],fill[edge]); return Image.fromarray(a.round().astype(np.uint8),'RGBA')
def cells(im,f,clip):
    c=f['clips'][clip]; return [np.array(im.crop(tile_box(i,f)).convert('RGBA')) for i in range(c['start'],c['start']+c['count'])]
def lapvar(ts):
    v=[]
    for t in ts:
        m=t[...,3]>230; g=cv2.cvtColor(t[...,:3],cv2.COLOR_RGB2GRAY).astype(float); v.append(cv2.Laplacian(g,cv2.CV_64F)[m].var())
    return float(np.mean(v))
def blur(im,sig):   # per cell (a whole-atlas blur bleeds the feet of one row into the top of the next)
    if sig<=0: return im
    out=Image.new('RGBA',im.size,(0,0,0,0))
    for i in range(n):
        b=tile_box(i,dict(fv,cell=[W,H],cols=cols)); out.paste(_blur(im.crop(b),sig),b[:2])
    return out
def _blur(im,sig):
    a=np.array(im).astype(np.float32); al=a[...,3:]/255; pm=a[...,:3]*al
    pm=cv2.GaussianBlur(pm,(0,0),sig); al2=cv2.GaussianBlur(al[...,0],(0,0),sig*.6)[...,None]
    rgb=np.where(al2>1e-3,pm/np.maximum(cv2.GaussianBlur(al[...,0],(0,0),sig)[...,None],1e-3),0)
    return Image.fromarray(np.dstack([rgb.clip(0,255),al2*255]).round().astype(np.uint8),'RGBA')
def lab_of(t): return cv2.cvtColor((t[...,:3]/255).astype(np.float32),cv2.COLOR_RGB2LAB)
def lab_stats(ts):
    X=np.concatenate([lab_of(t)[t[...,3]>230] for t in ts]); return X.mean(0),X.std(0)
def look_map(im,src_tiles,ref_tiles,keep=None,flash=None,lq=True,shift=None):
    """Lab moment match (mean/std of L, a, b on opaque pixels) -> ref. A quantile map was tried: the side figure's narrow
    dark range made it amplify noise (green cast, white blade, near-white hurt flash). keep = FX pixels (emissive) left as is;
    flash = {frame_index: f}: make_enemy's hurt flash (rgb*(1-.2f)+white*.2f) is undone before the map and re-applied after."""
    (ms,ss),(mr,sr)=lab_stats(src_tiles),lab_stats(ref_tiles); a=np.array(im).astype(np.float32); rgb=a[...,:3]
    FW=np.array([250,240,225],np.float32); fmap=np.zeros(a.shape[:2],np.float32)
    for i,f in (flash or {}).items():
        x0,y0,x1,y1=tile_box(i,fo); fmap[y0:y1,x0:x1]=f
    g=fmap[...,None]*.2; rgb=(rgb-FW*g)/np.maximum(1-g,1e-3)
    L=lab_of(np.dstack([rgb.clip(0,255),a[...,3:]])); L0=L[...,0].copy(); L=(L-ms)*(sr/np.maximum(ss,1e-3))+mr+(shift if shift is not None else 0)
    if lq:   # luma: quantile map inside the 2-98th percentiles, linear (moment slope) outside -> histogram shape of 34, no noise blow-up
        S=np.concatenate([lab_of(t)[t[...,3]>230][:,0] for t in src_tiles]); R=np.concatenate([lab_of(t)[t[...,3]>230][:,0] for t in ref_tiles])
        q=np.linspace(2,98,49); sq=np.maximum.accumulate(np.percentile(S,q)+np.arange(49)*1e-4); rq=np.percentile(R,q); k=sr[0]/max(ss[0],1e-3)
        Lq=np.interp(L0,sq,rq); Lq=np.where(L0<sq[0],rq[0]+(L0-sq[0])*k,Lq); Lq=np.where(L0>sq[-1],rq[-1]+(L0-sq[-1])*k,Lq)
        L[...,0]=Lq+(shift[0] if shift is not None else 0)
    out=np.clip(cv2.cvtColor(L.astype(np.float32),cv2.COLOR_LAB2RGB)*255,0,255); out=out*(1-g)+FW*g
    if keep is not None: out[keep]=a[...,:3][keep]
    a[...,:3]=out; return Image.fromarray(a.round().astype(np.uint8),'RGBA')
def hist_dist(ts,rs):   # per-channel 1-D Wasserstein (Lab units) between opaque-pixel histograms
    S=np.concatenate([lab_of(t)[t[...,3]>230] for t in ts]); R=np.concatenate([lab_of(t)[t[...,3]>230] for t in rs]); q=np.linspace(0,100,101)
    return [round(float(np.abs(np.percentile(S[:,c],q)-np.percentile(R[:,c],q)).mean()),2) for c in range(3)]
f34=json.load(open(f'{av}/views/34/frames.json')); A34=Image.open(f'{av}/views/34/atlas_albedo.webp').convert('RGBA')
ref=cells(A34,f34,'idle'); lv_ref=lapvar(ref)
fo=dict(fv,cell=[W,H],cols=cols)
PE=pack(aux['emissive'][0],(0,0,0),'RGB'); keep=np.array(PE).astype(np.float32).max(2)>40
fxm=np.zeros_like(keep)   # FX pixels only in hurt/death cells (elsewhere bright emissive = readability rim, which must be matched too)
for cn in ('hurt','death'):
    c=fv['clips'].get(cn)
    for i in (range(c['start'],c['start']+c['count']) if c else []):
        x0,y0,x1,y1=tile_box(i,dict(fv,cell=[W,H])); fxm[y0:y1,x0:x1]=True
keep&=fxm
hc=fv['clips'].get('hurt'); FL={hc['start']+k:max(0,1-(k/max(hc['count']-1,1))*1.3) for k in range(hc['count'])} if hc else {}
PA0=defringe(pack(A,(0,0,0,0),'RGBA'))
best=None
for sig in np.arange(0,2.51,.1):
    PB=blur(PA0,sig); PA=look_map(PB,cells(PB,fo,'idle'),ref,keep,FL); lv=lapvar(cells(PA,fo,'idle'))
    if best is None or abs(lv-lv_ref)<best[0]: best=(abs(lv-lv_ref),sig,lv,PA)
_,sig,lv,PA=best
PB=blur(PA0,sig)
for it in range(2):   # WebP 4:2:0 chroma + quantisation shift the means a little: measure on the decoded atlas, correct, re-map
    import io; bio=io.BytesIO(); PA.save(bio,'WEBP',quality=view['webp_q'],alpha_quality=view['alpha_q'],method=6); D=Image.open(bio).convert('RGBA')
    (md,_),(mr_,_)=lab_stats(cells(D,fo,'idle')),lab_stats(ref); sh=(mr_-md) if it==0 else sh+(mr_-md); print('decoded Lab mean error',np.round(mr_-md,2).tolist())
    PA=look_map(PB,cells(PB,fo,'idle'),ref,keep,FL,shift=sh)
def thin_tame(im,keep,ref_tiles,r=2):
    """thin parts (the blade: alpha that a (2r+1) opening removes) read as bright jagged dashes after the rim lift + blur -> clamp their
    luma to the 34 cells' 75th percentile and halve their chroma (34/front blades read dark)."""
    a=np.array(im).astype(np.float32); al=(a[...,3]>60).astype(np.uint8); body=cv2.dilate(cv2.morphologyEx(al,cv2.MORPH_OPEN,np.ones((2*r+1,2*r+1),np.uint8)),np.ones((3,3),np.uint8))
    thin=(al>0)&(body==0)
    if keep is not None: thin&=~keep
    R=np.concatenate([lab_of(t)[t[...,3]>230][:,0] for t in ref_tiles]); cap=float(np.percentile(R,75))
    L=lab_of(a); L[...,0]=np.where(thin,np.minimum(L[...,0],cap),L[...,0]); L[...,1:]=np.where(thin[...,None],L[...,1:]*.5,L[...,1:])
    a[...,:3]=np.where(thin[...,None],np.clip(cv2.cvtColor(L.astype(np.float32),cv2.COLOR_LAB2RGB)*255,0,255),a[...,:3]); print('thin px',int(thin.sum()),'luma cap',round(cap,1))
    return Image.fromarray(a.round().astype(np.uint8),'RGBA')
PA=thin_tame(PA,keep,ref)
# v70c: per-region match (hood / cloak / legs+boots) to 34; chroma to 34+back so the side is never warmer/greener; pale boot toes + glove/hilt compressed
import region_look as RL
fb=json.load(open(f'{av}/views/back/frames.json')); refb=cells(Image.open(f'{av}/views/back/atlas_albedo.webp').convert('RGBA'),fb,'idle')
RM=RL.fit(cells(PA,fo,'idle'),ref,ref+refb); TM=RL.target_medians(ref,ref+refb); P0=np.array(PA); kk=keep; RSH=[np.zeros(3)]*3; BEST=None
import io
for it in range(4):   # WebP 4:2:0 chroma shifts the region medians (a went greener): measure decoded, correct, re-apply
    pa=P0.copy()
    for i in range(n):
        x0,y0,x1,y1=tile_box(i,fo); pa[y0:y1,x0:x1]=RL.apply_tile(P0[y0:y1,x0:x1],RM,kk[y0:y1,x0:x1],RSH)
    PA=Image.fromarray(pa,'RGBA'); bio=io.BytesIO(); PA.save(bio,'WEBP',quality=view['webp_q'],alpha_quality=view['alpha_q'],method=6); D=Image.open(bio).convert('RGBA')
    err=[t-m for t,m in zip(TM,RL.medians(cells(D,fo,'idle')))]; print('region decoded median error',[np.round(e,2).tolist() for e in err]); sc=sum(float(np.abs(e).sum()) for e in err)
    if BEST is None or sc<BEST[0]: BEST=(sc,PA,D)
    RSH=[r+e for r,e in zip(RSH,err)]
_,PA,D=BEST
print('region look (decoded) side',RL.region_stats(cells(D,fo,'idle')),'| 34',RL.region_stats(ref),'| back',RL.region_stats(refb))
print('blur sigma',round(float(sig),2),'lapvar side',round(lv,1),'34',round(lv_ref,1),'| hist W1 Lab side-34',hist_dist(cells(PA,fo,'idle'),ref),'front-34',hist_dist(cells(Image.open(f'{av}/views/front/atlas_albedo.webp').convert('RGBA'),ff,'idle'),ref),'back-34',hist_dist(cells(Image.open(f'{av}/views/back/atlas_albedo.webp').convert('RGBA'),ff,'idle'),ref))
od=f'{av}/views/side'; os.makedirs(od,exist_ok=True)
PA.save(f'{od}/atlas_albedo.webp',quality=view['webp_q'],alpha_quality=view['alpha_q'],method=6)
for k,(im,sc) in aux.items():
    bg=(128,128,255) if k=='normal' else (0,0,0)
    if im.mode=='RGBA': bg=bg+(0,)
    o=pack(im,bg,im.mode); o=o.resize((max(1,round(o.width*sc)),max(1,round(o.height*sc))),Image.LANCZOS) if sc!=1 else o
    o.save(f'{od}/atlas_{k}.webp',quality=spec.get(f'{k}_q',72 if k=='normal' else 60),method=6)
out=dict(ff); out.update(clips=fv['clips'],cols=cols,rows=rows,cell=[W,H],atlas=[W*cols,H*rows],pivot_px=[half,top],maps={'albedo':'atlas_albedo.webp','normal':'atlas_normal.webp','emissive':'atlas_emissive.webp'},faces='left')
out['pivot_rule']=ff['pivot_rule']+'; v70 side: same cell/pivot/px scale as front, built by build_avatar_side.py'
if SJ: out['anim_note']='v70b side walk/run: real profile stride, stance foot planted at runtime ground speed (walk 0.14 m/frame, run 0.2286 m/frame)'
json.dump(out,open(f'{od}/frames.json','w'),indent=1)
s34=np.array(Image.open(f'{av}/views/34/sprite.png').convert('RGBA')); ssd=defringe(Image.open(f'{sd}/sprite.png').convert('RGBA'),3)
ssm=np.array(look_map(ssd,[np.array(ssd)],[s34])); sbk=np.array(Image.open(f'{av}/views/back/sprite.png').convert('RGBA'))
Image.fromarray(RL.apply_tile(ssm,RL.fit([ssm],[s34],[s34,sbk])),'RGBA').save(f'{od}/sprite.png',optimize=True)
for f in ('depth.png','normal.png','emissive.png','rim.png','rig.json'): shutil.copy(f'{sd}/{f}',f'{od}/{f}')
if os.path.isdir(f'{od}/layers'): shutil.rmtree(f'{od}/layers')
shutil.copytree(f'{sd}/layers',f'{od}/layers')
print('side ->',od,'cell',[W,H],'pivot',[half,top],'shift',dx,dy)
