"""v56: barbarian (male) side+front walk/attack from GenerateImage key poses -> existing atlases (same cell/pivot/schema).
walk  (8): contact A, down A, passing A, up A, contact B, down B, passing B, up B   (down/up = feet-anchored squash/stretch of the keys)
attack(8): ready(sprite.png idle pose, crisp), wind-up, wind-up hold (coil), over-the-top swing, impact, follow-through settle, recover, ready(idle0)
front passing B = passing A with the leg layer (below the belt, inside the body band) mirrored about the hip: 2-D part-rig."""
import sys, os, json, numpy as np
from PIL import Image
from scipy import ndimage as nd
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import make_enemy, readability
K='/workspace/artbot_tmp/v56/keys'; MAN=json.load(open(K+'/keys.json'))
SP='/workspace/lifecraft/art/sprites/player/barbarian/views'
SCALE={'side':140/655,'front':130/663}
def hipx(A):
    """body centre: alpha centroid of the hip band after an opening that removes the thin axe haft."""
    h=A.shape[0]; S=nd.binary_opening(A>.5,iterations=12); ys=np.nonzero(S.any(1))[0]; top,bot=ys.min(),ys.max()
    band=S[int(bot-(bot-top)*.62):int(bot-(bot-top)*.45)]; return float(np.nonzero(band)[1].mean())
def load(n):
    im=Image.open(f'{K}/{n}.png').convert('RGBA'); return im
def mirror_legs(im):
    """part-rig: swap which knee is lifted by mirroring the leg layer (below the belt, right of the axe haft) about its own centre;
    the belt seam is cross-faded over 36 rows so the waist does not tear; the haft and the upper body stay untouched."""
    a=np.array(im).astype(float); A=a[...,3]>60; h,w=A.shape; belt=int(h*.44); L=0
    for y in range(int(h*.55),int(h*.85)):
        xs=np.nonzero(A[y])[0]
        if not len(xs): continue
        runs=np.split(xs,np.nonzero(np.diff(xs)>1)[0]+1)
        if len(runs)>1 and len(runs[0])<40: L=max(L,runs[0][-1]+3)       # leftmost narrow run = axe haft
    R=int(np.nonzero(A[int(h*.62):int(h*.97)].any(0))[0].max())+2   # legs extent only (the free fist hangs further out and stays put)
    out=a.copy(); sub=a[belt:,L:R][:,::-1]; seg=a[belt:,L:R]
    ramp=np.clip(np.arange(h-belt)/36.,0,1)[:,None,None]
    def over(top,bot):  # premultiplied 'top over bot'
        ta=top[...,3:]/255.; ba=bot[...,3:]/255.; oa=ta+ba*(1-ta); oc=(top[...,:3]*ta+bot[...,:3]*ba*(1-ta))/np.maximum(oa,1e-6); return np.dstack([oc,oa*255])
    keep=seg.copy(); keep[...,3:]*=(1-ramp)      # original fades out going down, mirrored legs fade in
    mir=sub.copy(); mir[...,3:]*=ramp
    out[belt:,L:R]=over(keep,mir)
    return Image.fromarray(np.clip(out,0,255).astype(np.uint8))
def tuck_axe(im,deg=28,hand=(428,295)):
    """part-rig: the trailing axe in side contact B reaches past the cell edge; rotate the axe layer (thin haft + head island
    outside the opened body mask, above/right of the grip) about the grip toward vertical, drawn behind the body."""
    a=np.array(im); A=a[...,3]>60; h,w=A.shape; O=nd.binary_opening(A,iterations=12); lb,n=nd.label(O); sz=nd.sum(O,lb,range(1,n+1))
    body=lb==1+int(np.argmax(sz)); head=O&~body
    Y,X=np.mgrid[:h,:w]; zone=(X>hand[0]-6)&(Y<hand[1]+4)
    axe=((A&~nd.binary_dilation(body,iterations=2))|nd.binary_dilation(head,iterations=3))&zone&A
    axe=nd.gaussian_filter(axe.astype(float),.8)
    lay=a.copy(); lay[...,3]=(lay[...,3]*axe).astype(np.uint8); rest=a.copy(); rest[...,3]=(rest[...,3]*(1-axe)).astype(np.uint8); rest[...,3][zone&~nd.binary_dilation(body,iterations=3)]=0   # no ghost halo where the axe was
    L=Image.fromarray(lay).rotate(deg,resample=Image.BICUBIC,center=hand); out=Image.new('RGBA',im.size,(0,0,0,0)); out.alpha_composite(L); out.alpha_composite(Image.fromarray(rest))
    return out
SHIFT=[0.]; REF=[None]
def tile_of(im,view,meta,sy=1.0,sx=1.0,lean=0.0,idle_hip=None):
    cw,ch=meta['cell']; px,py=meta['pivot_px']; k=SCALE[view]*2   # build at 2x cell, downsample at the end
    W,H=im.size; im=im.resize((max(1,int(W*k*sx)),max(1,int(H*k*sy))),Image.LANCZOS)
    if lean: im=im.rotate(lean,resample=Image.BICUBIC,expand=True,center=(im.width/2,im.height))
    A=np.array(im)[...,3]/255.; ys=np.nonzero(A.max(1)>.3)[0]; sole=ys.max(); hx=hipx(A)
    big=Image.new('RGBA',(cw*2,ch*2),(0,0,0,0)); ox=int(round(idle_hip*2-hx)); oy=int(round((py-1)*2-sole))
    xs=np.nonzero(A.max(0)>.15)[0]; l,r=ox+xs.min(),ox+xs.max()          # keep the whole silhouette (axe) inside the cell: nudge the hip the minimum needed
    if r>cw*2-4: ox-=r-(cw*2-4)
    if l<4: ox+=4-l
    SHIFT[0]=(ox-int(round(idle_hip*2-hx)))/2
    big.alpha_composite(im,(ox,oy)) if ox>=0 and oy>=0 else big.paste(im,(ox,oy),im)
    a=np.array(big); clip=(np.array(im)[...,3]>40).sum()-(a[...,3]>40).sum()
    return big,clip
import colortx
def tone_to(alb,ref):
    """match the atlas look of this view: a/b means and L mean/contrast of the existing idle tile, +1.5 L (grim, slightly brighter), contrast x1.12."""
    a=np.array(alb).astype(float); r=np.array(ref).astype(float); m=a[...,3]>200; rm=r[...,3]>200
    la=colortx.rgb2lab(a[...,:3]); lr=colortx.rgb2lab(r[...,:3])
    for c in range(3):
        x=la[...,c][m]; y=lr[...,c][rm]
        la[...,c]=((la[...,c]-x.mean())/(x.std()+1e-6)*y.std()*1.0+y.mean()+1.5) if c==0 else (la[...,c]-x.mean())+y.mean()
    a[...,:3]=np.clip(colortx.lab2rgb(la),0,255); return Image.fromarray(a.astype(np.uint8))
def finish(big,meta):
    cw,ch=meta['cell']
    fig=big
    D,N,Em,Rim,glow=make_enemy.maps(fig,.22); re_=readability.rim_emissive(np.array(fig))
    e=np.array(Em).astype(float)
    if re_ is not None: e[...,:3]=np.clip(e[...,:3]+re_,0,255)
    alb=tone_to(fig.resize((cw,ch),Image.LANCZOS),REF[0]); nrm=N.resize((cw//2,ch//2),Image.LANCZOS); emi=Image.fromarray(e.astype(np.uint8),'RGBA').resize((cw//2,ch//2),Image.LANCZOS)
    n=np.array(nrm).astype(float); al=n[...,3:]/255.; n=n[...,:3]*al+np.array([128,128,255])*(1-al)
    m=np.array(emi).astype(float); m=m[...,:3]*(m[...,3:]/255.)
    return alb,Image.fromarray(n.astype(np.uint8)),Image.fromarray(m.astype(np.uint8))
PLAN={
 'side':{'walk':[('s_contact1',1,1,0),('s_contact1',.965,1.01,0),('s_pass1',1,1,0),('s_pass1',1.015,1,-1),('s_contact2',1,1,0),('s_contact2',.965,1.01,0),('s_pass2',1,1,0),('s_pass2',1.015,1,-1)],
         'attack':[('ready',1,1,0),('s_windup',1,1,0),('s_windup',1.0,1,-4),('s_mid',1,1,0),('s_impact',1,1,0),('s_impact',.97,1.01,2),('s_recover',1,1,0),('ready',1,1,0)]},
 'front':{'walk':[('f_contactA',1,1,0),('f_contactA',.965,1.02,0),('f_pass',1,1,0),('f_pass',1.015,1,0),('f_contactB',1,1,0),('f_contactB',.965,1.02,0),('f_passB',1,1,0),('f_passB',1.015,1,0)],
         'attack':[('ready',1,1,0),('f_windup',1,1,0),('f_windup',1.015,.99,0),('f_mid',1,1,0),('f_impact',1,1,0),('f_impact',.97,1.02,0),('f_mid',.99,1,0),('ready',1,1,0)]}}
if __name__=='__main__':
    keys={n:load(n) for n in MAN}; keys['f_passB']=mirror_legs(keys['f_pass']); keys['s_contact2']=tuck_axe(keys['s_contact2']); keys['s_contact2'].save(K+'/s_contact2_tuck.png'); keys['f_passB'].save(K+'/f_passB.png')
    rep={}
    for view,clips in PLAN.items():
        d=f'{SP}/{view}'; meta=json.load(open(d+'/frames.json')); cw,ch=meta['cell']; cols=meta['cols']
        AL=Image.open(d+'/atlas_albedo.webp').convert('RGBA'); NR=Image.open(d+'/atlas_normal.webp').convert('RGB'); EM=Image.open(d+'/atlas_emissive.webp').convert('RGB')
        spr=Image.open(d+'/sprite.png').convert('RGBA'); sb=spr.getchannel('A').point(lambda v:255 if v>60 else 0).getbbox(); spr=spr.crop(sb)
        ib=AL.crop((0,0,cw,ch)).getchannel('A').point(lambda v:255 if v>60 else 0).getbbox(); kk=(ib[3]-ib[1])/spr.height
        keys['ready']=spr.resize((int(spr.width*kk/SCALE[view]),int(spr.height*kk/SCALE[view])),Image.LANCZOS)   # crisp idle pose at key scale (the packed idle tiles are soft)
        REF[0]=spr.resize((max(1,int(spr.width*kk)),max(1,int(spr.height*kk))),Image.LANCZOS)   # tone target = on-model sprite at cell scale
        idle=np.array(AL.crop((0,0,cw,ch)))[...,3]/255.; ihip=hipx(np.kron(idle,np.ones((2,2))))/2
        for clip,seq in clips.items():
            c=meta['clips'][clip]; assert c['count']==len(seq)
            for j,s in enumerate(seq):
                i=c['start']+j; x,y=(i%cols)*cw,(i//cols)*ch
                if s is None:     # ready/recover = idle frame 0 (seamless hand-off to/from idle)
                    AL.paste(AL.crop((0,0,cw,ch)),(x,y)); NR.paste(NR.crop((0,0,cw//2,ch//2)),(x//2,y//2)); EM.paste(EM.crop((0,0,cw//2,ch//2)),(x//2,y//2)); continue
                n,sy,sx,lean=s; big,clip_px=tile_of(keys[n],view,meta,sy,sx,lean,ihip); a,nm,em=finish(big,meta)
                AL.paste(Image.new('RGBA',(cw,ch),(0,0,0,0)),(x,y)); AL.paste(a,(x,y)); NR.paste(nm,(x//2,y//2)); EM.paste(em,(x//2,y//2))
                rep[f'{view}/{clip}/{j}']={'key':n,'clipped_px':int(clip_px),'hip_nudge_px':SHIFT[0]}
        AL.save(d+'/atlas_albedo.webp',quality=52,alpha_quality=45,method=6); NR.save(d+'/atlas_normal.webp',quality=60,method=6); EM.save(d+'/atlas_emissive.webp',quality=45,method=6)
        meta['anim']={'v56':'walk/attack from GenerateImage key poses (turnaround refs) + feet-anchored squash/stretch in-betweens; front passing B = part-rig leg mirror; side contact B axe tucked 28deg about the grip (part-rig) to stay in the cell; ready = on-model idle pose (sprite.png) at key scale'}
        json.dump(meta,open(d+'/frames.json','w'),indent=1)
    json.dump(rep,open('/workspace/artbot_tmp/v56/pack_report.json','w'),indent=1)
    print({k:v for k,v in rep.items() if v['clipped_px']>0 or v['hip_nudge_px']} or 'no clipping')
