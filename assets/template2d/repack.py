"""v49 view unifier (QA-v44 H2/H3/M1-3/M6/M11/L5/L6/L13): every view of a billboard entity gets the SAME cell w x h and the same base-centre pivot,
so the runtime (which sizes the mesh from the front cell) never stretches a 34/side/back. Per view, the pivot is re-derived from the art:
  y = feet line = lowest solid alpha row of idle frame 0; x = median x of the solid alpha in the lower 30% of the idle figure (feet/legs centroid)
so switching views no longer jumps sideways or floats. The common cell = union of every frame's alpha extent around that pivot (all views, all clips)
plus a margin (>=8 px), symmetric about the pivot (pivot_px.x = cell_w/2). Also writes "faces":"left" (ArtBot's 34/side art faces image-left).
Called by make_enemy.py after a build (so it sticks) and usable standalone on built entities: repack.py <entity_dir>... (then run phone_atlas.py)."""
import sys,os,json,math,shutil,numpy as np
from PIL import Image
MARGIN=8
def _load(d,fv):
    A=Image.open(f'{d}/{fv["maps"]["albedo"]}').convert('RGBA'); aw,ah=A.size
    aux={}
    for k in ('normal','emissive'):
        p=f'{d}/{fv["maps"].get(k,"")}'
        if k in fv['maps'] and os.path.exists(p):
            im=Image.open(p); s=im.width/aw; aux[k]=(im.convert('RGBA' if im.mode=='RGBA' else 'RGB').resize((aw,ah),Image.BILINEAR) if s!=1 else im.convert('RGBA' if im.mode=='RGBA' else 'RGB'),s)
    return A,aux
def _nframes(fv): return max(c['start']+c['count'] for c in fv['clips'].values())
def _rescale(fv,A,aux,s):
    """per-tile resize so every view has the front's pixels-per-metre (some builders rendered 34/side/back at a smaller cell_h)."""
    cw,ch=fv['cell']; cols=fv['cols']; n=_nframes(fv); rows=math.ceil(n/cols); nw,nh=int(round(cw*s)),int(round(ch*s))
    def rt(im):
        o=Image.new(im.mode,(nw*cols,nh*rows),(128,128,255,0) if im.mode=='RGBA' else (0,0,0))
        for i in range(n): o.paste(im.crop(((i%cols)*cw,(i//cols)*ch,(i%cols+1)*cw,(i//cols+1)*ch)).resize((nw,nh),Image.LANCZOS),((i%cols)*nw,(i//cols)*nh))
        return o
    fv=dict(fv,cell=[nw,nh]); return fv,rt(A),{k:(rt(im),sc) for k,(im,sc) in aux.items()}
def _measure(A,fv):
    from stance import stance_cx_view, stance_cx_frame, LOCOMOTION
    from scipy import ndimage as nd
    cw,ch=fv['cell']; cols=fv['cols']; a=np.asarray(A)[...,3]; n=_nframes(fv)
    i0=fv['clips'].get('idle',{'start':0})['start']; t=a[(i0//cols)*ch:(i0//cols+1)*ch,(i0%cols)*cw:(i0%cols+1)*cw]>128
    rows=t.sum(1); thr=max(3,rows.max()*.02); ys=np.where(rows>=thr)[0]
    if not len(ys): return None
    yb=ys.max()+1
    # v51: locomotion pivot; non-locomotion frames are extent-measured as if already re-centred onto it
    px=stance_cx_view(a,fv)
    inj=set()
    for cn,c in fv['clips'].items():
        if cn not in LOCOMOTION and cn not in ('death','die'):
            inj|=set(range(c['start'],c['start']+c['count']))
    ext=[0,0,0,0]
    skip=set()
    for cn,c in fv['clips'].items():
        if cn in ('death','die'): skip|=set(range(c['start'],c['start']+c['count']))
    for i in range(n):
        if i in skip: continue
        f=a[(i//cols)*ch:(i//cols+1)*ch,(i%cols)*cw:(i%cols+1)*cw]>24
        if not f.any(): continue
        lab,k=nd.label(f)
        if k>1:
            sz=nd.sum(f,lab,range(1,k+1)); f=np.isin(lab,1+np.where(sz>=6)[0])
        yy,xx=np.nonzero(f)
        ref=px
        if i in inj:
            sx=stance_cx_frame(a[(i//cols)*ch:(i//cols+1)*ch,(i%cols)*cw:(i%cols+1)*cw])
            if sx is not None: ref=sx   # extent around the frame's own stance (= where it will sit after re-centre)
        ext=[max(ext[0],ref-xx.min()),max(ext[1],xx.max()+1-ref),max(ext[2],yb-yy.min()),max(ext[3],yy.max()+1-yb)]
    return px,float(yb),ext
def unify_single(ent,quality=None,margin=MARGIN,verbose=True): return unify(ent,quality,margin,verbose,single=True)
def unify(ent,quality=None,margin=MARGIN,verbose=True,single=False):
    rp=f'{ent}/frames.json'; root=json.load(open(rp)); V=root.get('views')
    if single: V={'front':{'dir':'','cell':root['cell']}}
    if not isinstance(V,dict) or not V: return None
    own={}   # dir -> [view names]
    for v,e in V.items():
        if isinstance(e,dict) and os.path.exists(f'{ent}/{e["dir"]}frames.json'): own.setdefault(e['dir'],[]).append(v)
    data={}; fd=V.get('front',{}).get('dir','views/front/') if isinstance(V.get('front'),dict) else 'views/front/'; refh=json.load(open(f'{ent}/{fd}frames.json'))['cell'][1] if os.path.exists(f'{ent}/{fd}frames.json') else None
    for d in own:
        fv=json.load(open(f'{ent}/{d}frames.json')); A,aux=_load(f'{ent}/{d}',fv)
        if refh and fv['cell'][1]!=refh: fv,A,aux=_rescale(fv,A,aux,refh/fv['cell'][1])
        m=_measure(A,fv)
        if m: data[d]=(fv,A,aux,m)
    if not data: return None
    L=max(max(m[2][0],m[2][1]) for _,_,_,m in data.values()); T=max(m[2][2] for _,_,_,m in data.values()); B=max(m[2][3] for _,_,_,m in data.values())
    half=int(math.ceil(L))+margin; W=2*half; W+=W%4 and 4-W%4; half=W//2; top=int(math.ceil(T))+margin; H=top+int(math.ceil(B))+2; H+=H%2
    q=quality or {}
    for d,(fv,A,aux,(px,py,ext)) in data.items():
        cw,ch=fv['cell']; cols=fv['cols']; n=_nframes(fv); rows=math.ceil(n/cols); dx,dy=int(round(half-px)),int(round(top-py))
        # v51: per-frame extra x shift for injured/hurt so their stance lands on the locomotion pivot
        from stance import stance_cx_frame, LOCOMOTION
        inj=set()
        for cn,c in fv['clips'].items():
            if cn in LOCOMOTION or cn in ('death','die'): continue
            inj |= set(range(c['start'], c['start']+c['count']))
        a_arr=np.asarray(A)[...,3]
        xshift=[0]*n
        for i in inj:
            t=a_arr[(i//cols)*ch:(i//cols+1)*ch,(i%cols)*cw:(i%cols+1)*cw]
            if not (t>24).any(): continue
            sx=stance_cx_frame(t)
            if sx is not None: xshift[i]=int(round(px-sx))
        def pack(src,bg,mode):
            out=Image.new(mode,(W*cols,H*rows),bg)
            for i in range(n):
                tile=src.crop(((i%cols)*cw,(i//cols)*ch,(i%cols+1)*cw,(i//cols+1)*ch))
                fr=Image.new(mode,(W,H),bg); fr.paste(tile,(dx+xshift[i],dy)); out.paste(fr,((i%cols)*W,(i//cols)*H))
            return out
        dd=f'{ent}/{d}'; A2=pack(A,(0,0,0,0),'RGBA'); A2.save(f'{dd}/{fv["maps"]["albedo"]}',quality=q.get('albedo',74),alpha_quality=q.get('alpha',62),method=6)
        for k,(im,s) in aux.items():
            bg=(128,128,255) if k=='normal' else (0,0,0)
            if im.mode=='RGBA': bg=bg+(0,)
            o=pack(im,bg,im.mode)
            if s!=1: o=o.resize((max(1,round(o.width*s)),max(1,round(o.height*s))),Image.LANCZOS)
            o.save(f'{dd}/{fv["maps"][k]}',quality=q.get(k,72 if k=='normal' else 60),method=6)
        fv.update(cell=[W,H],rows=rows,atlas=[W*cols,H*rows],pivot_px=[half,top],
                  pivot_rule='v51 repack: shared cell; pivot = stance.py (2-D band CCs, two lowest-reaching leg-like blobs, reject thin/wide cape-tail-blade; locomotion clips only; body fallback); injured frames re-centred onto that pivot; >=8 px margin')
        if any(v in ('34','side') for v in own[d]): fv['faces']='left'
        json.dump(fv,open(f'{dd}/frames.json','w'),indent=1)
        if os.path.isdir(f'{dd}/phone'): shutil.rmtree(f'{dd}/phone')   # stale: re-run phone_atlas.py
        if verbose: print(f'  {os.path.basename(ent)}/{d} cell {cw}x{ch} -> {W}x{H} pivot shift {dx:+d},{dy:+d}')
    if single: return [W,H]
    for v,e in V.items():
        if isinstance(e,dict): e['cell']=[W,H]
    f0=data.get('views/front/',next(iter(data.values())))[0]
    root.update(cell=[W,H],rows=f0['rows'],atlas=f0['atlas'],pivot_px=[half,top],pivot_rule=f0['pivot_rule'])
    if any(v in V for v in ('34','side')): root['faces']='left'; root['faces_note']='34/side art faces image-LEFT: show un-mirrored when the camera sees the character moving screen-left (mir = faces==="left" ? rel>0 : rel<0)'
    root.pop('phone',None); json.dump(root,open(rp,'w'),indent=1)
    return [W,H]
if __name__=='__main__':
    for e in sys.argv[1:]: print(e.rstrip('/'),unify(e.rstrip('/')))
