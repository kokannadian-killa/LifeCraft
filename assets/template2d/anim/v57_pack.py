"""v57: player idle/walk/run/attack for all 4 views from GenerateImage key poses (cut out by v57_keys.py) -> existing atlases
(same cell / feet pivot / clip names / maps).  usage: v57_pack.py <class>   (config: v57_cfg.CFG[class])
 idle  (6): crisp on-model sprite.png pose with a feet-anchored breathing squash (same source/sharpness as the motion clips)
 walk  (8): per-view key poses (side: 8 distinct keys c1 d1 p1 u1 c2 d2 p2 u2; other views c/p keys + squash/stretch)
 run   (6): walk keys re-timed with forward lean (side/34) and airborne lift / bob (dy)
 attack(8): ready, wind-up, wind-up hold, mid-swing, impact, impact settle, recover, ready
Helpers (hipx, mirror_legs, tuck_axe, tone_to, finish) are the v56 part-rig/tone functions."""
import sys, os, json, numpy as np
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import v56_pack as P
from v57_cfg import CFG
cls=sys.argv[1]; C=CFG[cls]; K=f'/workspace/artbot_tmp/v57/keys/{cls}'; SP=f'/workspace/lifecraft/art/sprites/player/{cls}/views'
def tile(im,meta,k,sy=1,sx=1,lean=0,dy=0,ihip=None):
    cw,ch=meta['cell']; px,py=meta['pivot_px']; k=k*2
    W,H=im.size; im=im.resize((max(1,int(W*k*sx)),max(1,int(H*k*sy))),Image.LANCZOS)
    if lean: im=im.rotate(lean,resample=Image.BICUBIC,expand=True,center=(im.width/2,im.height))
    A=np.array(im)[...,3]/255.; ys=np.nonzero(A.max(1)>.3)[0]; sole=ys.max()
    room=(py-1)*2-dy*2-3; tall=sole-np.nonzero(A.max(1)>.15)[0].min()
    if tall>room:   # raised weapon would leave the cell top: shrink this frame just enough (feet stay on the pivot)
        f=room/tall; im=im.resize((max(1,int(im.width*f)),max(1,int(im.height*f))),Image.LANCZOS); A=np.array(im)[...,3]/255.; ys=np.nonzero(A.max(1)>.3)[0]; sole=ys.max()
    xs=np.nonzero(A.max(0)>.15)[0]; wide=xs.max()-xs.min()
    if wide>cw*2-8:   # outstretched blades wider than the cell: shrink this frame just enough (feet stay on the pivot)
        f=(cw*2-8)/wide; im=im.resize((max(1,int(im.width*f)),max(1,int(im.height*f))),Image.LANCZOS); A=np.array(im)[...,3]/255.; ys=np.nonzero(A.max(1)>.3)[0]; sole=ys.max()
    hx=P.hipx(A)
    big=Image.new('RGBA',(cw*2,ch*2),(0,0,0,0)); ox=int(round(ihip*2-hx)); oy=int(round((py-1)*2-sole-dy*2)); ox0=ox
    xs=np.nonzero(A.max(0)>.15)[0]; l,r=ox+xs.min(),ox+xs.max()
    if r>cw*2-4: ox-=r-(cw*2-4)
    if l<4: ox+=4-l
    top=oy+ys.min()
    pad=Image.new('RGBA',(cw*2+2*im.width,ch*2+2*im.height),(0,0,0,0)); pad.alpha_composite(im,(ox+im.width,oy+im.height)); big=pad.crop((im.width,im.height,im.width+cw*2,im.height+ch*2))
    a=np.array(big); clip=(np.array(im)[...,3]>40).sum()-(a[...,3]>40).sum()
    return big,int(clip),(ox-ox0)/2
def tuck_line(im,hand,tip,deg,width=42):
    """part-rig: rotate the weapon (pixels within `width` of the grip->tip line, outside the opened body mask, beyond the grip)
    about the grip by deg (PIL sign: + = counter-clockwise on screen), drawn behind the body; clears the old weapon pixels."""
    from scipy import ndimage as nd
    a=np.array(im); A=a[...,3]>60; h,w=A.shape; O=nd.binary_opening(A,iterations=10); lb,n=nd.label(O); sz=nd.sum(O,lb,range(1,n+1)); body=lb==1+int(np.argmax(sz))
    Y,X=np.mgrid[:h,:w]; hx,hy=hand; tx,ty=tip; dx,dy=tx-hx,ty-hy; L=np.hypot(dx,dy); t=((X-hx)*dx+(Y-hy)*dy)/L; dist=np.abs((X-hx)*dy-(Y-hy)*dx)/L
    band=(dist<width)&(t>12)&(t<L+60); axe=band&A&~nd.binary_dilation(body&~(band&(t>40)),iterations=2)
    axe=nd.gaussian_filter(axe.astype(float),.8)
    lay=a.copy(); lay[...,3]=(lay[...,3]*axe).astype(np.uint8); rest=a.copy(); rest[...,3]=(rest[...,3]*(1-axe)).astype(np.uint8); rest[...,3][band&(t>40)&~nd.binary_dilation(body,iterations=3)]=0   # no ghost fringe where the weapon was
    pad=max(h,w); big=Image.new('RGBA',(w+2*pad,h+2*pad),(0,0,0,0)); big.paste(Image.fromarray(lay),(pad,pad))
    big=big.rotate(deg,resample=Image.BICUBIC,center=(hx+pad,hy+pad)); out=Image.new('RGBA',big.size,(0,0,0,0)); out.alpha_composite(big); out.alpha_composite(Image.fromarray(rest),(pad,pad))
    bb=out.getchannel('A').point(lambda v:255 if v>10 else 0).getbbox(); return out.crop(bb)
def apply_fx(a,nm,em,fx):
    """v58 opt-in per-tile effects for hurt/victory/death (6th plan element, a dict), applied after tone-matching:
    tint=(r,g,b,amt) colour flash; dissolve=(amt,seed) noise burn-away with a gold ember edge; sparks=(n,seed) gold specks around the figure."""
    from scipy import ndimage as nd
    A=np.array(a).astype(float); E=np.array(em).astype(float); h,w=A.shape[:2]; al=A[...,3]>0
    if 'tint' in fx:
        r,g,b,t=fx['tint']; A[...,:3]=np.where(al[...,None],A[...,:3]*(1-t)+np.array([r,g,b])*t,A[...,:3])
    ys,xs=np.nonzero(A[...,3]>60); bb=(xs.min(),ys.min(),xs.max(),ys.max()) if len(xs) else (w//3,h//3,2*w//3,h-8)
    if 'dissolve' in fx:
        amt,seed=fx['dissolve']; rng=np.random.default_rng(seed); nz=nd.gaussian_filter(rng.random((h,w)),2.2); nz=nd.rank_filter(nz,rank=0,size=1).argsort(axis=None).argsort().reshape(h,w)/float(h*w-1)   # uniform: amt = burned fraction
        nz=.65*nz+.35*(1-np.linspace(0,1,h))[:,None]          # burns from the top down a little faster
        gone=nz<amt; edge=(nz>=amt)&(nz<amt+.06)&al
        A[...,3]=np.where(gone,0,A[...,3]); A[edge,:3]=A[edge,:3]*.3+np.array([255,196,90])*.7
        e2=np.zeros((h,w,3)); e2[edge]=[255,180,70]; E=np.maximum(E,np.array(Image.fromarray(e2.astype(np.uint8)).resize((w//2,h//2),Image.BILINEAR)).astype(float))
        n_=np.array(nm).astype(float); m2=np.array(Image.fromarray((gone*255).astype(np.uint8)).resize((w//2,h//2)))>127; n_[m2]=[128,128,255]; nm=Image.fromarray(n_.astype(np.uint8))
        E[m2]=0
    if 'sparks' in fx:
        k,seed=fx['sparks']; rng=np.random.default_rng(seed); x0,y0,x1,y1=bb
        for _ in range(k):
            x=int(np.clip(rng.uniform(x0-6,x1+6),1,w-2)); y=int(np.clip(rng.uniform(y0-8,y1),1,h-2)); c=np.array([255,230,150])
            A[y,x,:3]=c; A[y,x,3]=255
            for dx,dy in ((1,0),(-1,0),(0,1),(0,-1)):
                if A[y+dy,x+dx,3]<120: A[y+dy,x+dx,:3]=c*.8; A[y+dy,x+dx,3]=150
            E[min(y//2,h//2-1),min(x//2,w//2-1)]=[255,210,120]
    return Image.fromarray(A.clip(0,255).astype(np.uint8)),nm,Image.fromarray(E.clip(0,255).astype(np.uint8))
def iou(a,b):
    a=a>60; b=b>60; return float((a&b).sum()/max(1,(a|b).sum()))
if __name__=='__main__':
    rep={}
    for view,clips in C['plan'].items():
        d=f'{SP}/{view}'; meta=json.load(open(d+'/frames.json')); cw,ch=meta['cell']; cols=meta['cols']; sc=C['scale'][view]
        AL=Image.open(d+'/atlas_albedo.webp').convert('RGBA'); NR=Image.open(d+'/atlas_normal.webp').convert('RGB'); EM=Image.open(d+'/atlas_emissive.webp').convert('RGB')
        spr=Image.open(d+'/sprite.png').convert('RGBA'); sb=spr.getchannel('A').point(lambda v:255 if v>60 else 0).getbbox(); spr=spr.crop(sb)
        ib=AL.crop((0,0,cw,ch)).getchannel('A').point(lambda v:255 if v>60 else 0).getbbox(); kk=(ib[3]-ib[1])/spr.height
        P.REF[0]=spr.resize((max(1,int(spr.width*kk)),max(1,int(spr.height*kk))),Image.LANCZOS)
        idle=np.array(AL.crop((0,0,cw,ch)))[...,3]/255.; ihip=P.hipx(np.kron(idle,np.ones((2,2))))/2
        if C.get('tone_ref')=='idle': P.REF[0]=AL.crop((0,0,cw,ch))   # v62: colour-match the new tiles to the kept (Artbot2 v16) idle tile
        keys={'ready':(spr,kk)}
        for clip,seq in clips.items():
            c=meta['clips'][clip]; assert c['count']==len(seq),(view,clip)
            for j,s in enumerate(seq):
                s=list(s); fx=s[5] if len(s)>5 else None; n,sy,sx,lean,dy=(s+[0]*5)[:5]
                if n not in keys:
                    im=Image.open(f'{K}/{view}_{n.split("@")[0]}.png').convert('RGBA')
                    for op in n.split('@')[1:]:
                        if op=='mirrorlegs': im=P.mirror_legs(im)
                        if op=='flip': im=im.transpose(Image.FLIP_LEFT_RIGHT)
                        if op.startswith('tuck'): hx,hy,tx,ty,dg=C['tuck'][f'{view}_{n.split("@")[0]}']; im=tuck_line(im,(hx,hy),(tx,ty),dg)
                    keys[n]=(im,sc*C.get('kmul',{}).get(f'{view}_{n.split("@")[0]}',1.0))
                im,k=keys[n]; i=c['start']+j; x,y=(i%cols)*cw,(i//cols)*ch
                big,clip_px,nud=tile(im,meta,k,sy,sx,lean,dy,ihip); a,nm,em=P.finish(big,meta)
                if fx: a,nm,em=apply_fx(a,nm,em,fx)
                AL.paste(Image.new('RGBA',(cw,ch),(0,0,0,0)),(x,y)); AL.paste(a,(x,y)); NR.paste(nm,(x//2,y//2)); EM.paste(em,(x//2,y//2))
                rep[f'{view}/{clip}/{j}']={'key':n,'clipped_px':clip_px,'hip_nudge_px':nud}
        for clip in ('walk','attack','run'):
            c=meta['clips'][clip]; T=[np.array(AL.crop(((i%cols)*cw,(i//cols)*ch,(i%cols+1)*cw,(i//cols+1)*ch)))[...,3] for i in range(c['start'],c['start']+c['count'])]
            rep[f'{view}/{clip}/iou_vs_f0']=[round(iou(T[0],t),3) for t in T]
        AL.save(d+'/atlas_albedo.webp',quality=52,alpha_quality=45,method=6); NR.save(d+'/atlas_normal.webp',quality=60,method=6); EM.save(d+'/atlas_emissive.webp',quality=45,method=6)
        meta['anim']=dict(meta.get('anim',{})); meta['anim']['v57']=C['note'][view] if isinstance(C['note'],dict) else C['note']
        json.dump(meta,open(d+'/frames.json','w'),indent=1)
    json.dump(rep,open(f'/workspace/artbot_tmp/v57/pack_{cls}.json','w'),indent=1)
    print('nudge/clip:',{k:v for k,v in rep.items() if isinstance(v,dict) and (v['clipped_px']>0 or abs(v['hip_nudge_px'])>2)} or 'none')
    for k,v in rep.items():
        if 'iou' in k: print(k,v)
