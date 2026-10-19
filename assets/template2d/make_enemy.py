#!/usr/bin/env python3
"""2.5D enemy builder: concept crop -> cutout, depth, normal, emissive, puppet layers, animated atlases + JSON.
usage: make_enemy.py specs/<horde>_<role>.json      (see README.md)"""
import sys, os, json, math, numpy as np
from PIL import Image, ImageFilter, ImageChops
from scipy import ndimage as nd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cutout, split_concept
ROOT='/workspace/lifecraft'
def P(p): return p if p.startswith('/') else os.path.join(ROOT,p)

def palette_lut(spec):
    """luminance->colour LUT + luminance distribution sampled from the concept crop (so model-sheet line art is re-toned to the concept's rust/bone)."""
    if 'palette_from' not in spec: return None
    pf=spec['palette_from']; src=np.array(Image.open(P(pf['image'])).convert('RGB')); l,t,r,b=pf['bbox']; c=src[t:b,l:r]
    A=cutout.soft_alpha(c,close=14,max_hole=40000)>.6; px=c[A].astype(float); L=px.mean(1)
    edges=np.quantile(L,np.linspace(0,1,33)); lut=np.array([px[(L>=edges[i])&(L<=edges[i+1])].mean(0) for i in range(32)])
    return {'q':np.quantile(L,np.linspace(0,1,101)),'lut':lut,'edges':edges}
def lut_tone(rgb,A,pal,lift=1.0,keep_red=True):
    a=rgb.astype(float); L=a.mean(2); m=A>.5
    qv=np.quantile(L[m],np.linspace(0,1,101)); Lm=np.interp(L,qv,pal['q'])              # histogram-match luminance
    i=np.clip(np.searchsorted(pal['edges'],Lm)-1,0,31); out=pal['lut'][i]
    out=out*(Lm/np.maximum(pal['lut'][i].mean(-1),1))[...,None]                           # keep fine tone inside a bin
    if keep_red:
        r,g,b=a[...,0],a[...,1],a[...,2]; red=(r>120)&(r>g*1.8)&(r>b*1.8); out[red]=a[red]
    return np.clip(255*(np.clip(out,0,255)/255)**(1/lift),0,255).astype(np.uint8)
def load_figure(spec, view=None):
    v=view or {}; raw=Image.open(P(v.get('src',spec['concept']))); img=raw.convert('RGB'); src=np.array(img)
    rawA=np.array(raw.convert('RGBA'))[...,3] if raw.mode in ('RGBA','LA','P') else None
    if rawA is not None and (rawA<10).mean()<.02: rawA=None          # alpha channel present but unused
    l,t,r,b=v.get('bbox',spec.get('bbox',[0,0,img.width,img.height])); crop=src[t:b,l:r]; spec=dict(spec,**{k:x for k,x in v.items() if k not in('src','bbox')})
    A=(rawA[t:b,l:r]/255.) if rawA is not None else (cutout.matte(crop,spec['matting']) if spec.get('matting') else None)
    if A is None: A=cutout.soft_alpha(crop, lo=spec.get('alpha_lo'), hi=spec.get('alpha_hi'), close=spec.get('close',8), max_hole=spec.get('max_hole',12000), bg_field=spec.get('bg_field',False))
    if spec.get('fill_holes'):   # rembg leaves pin-holes in dark cloth -> fill enclosed holes
        from scipy.ndimage import binary_fill_holes, label, sum as nsum
        S_=A>.5; H_=binary_fill_holes(S_)&~S_; lb,n=label(H_)
        if n:
            sz=nsum(H_,lb,range(1,n+1)); small=np.isin(lb,1+np.where(sz<S_.sum()*.004)[0])
            A=np.where(small,1.,A)
    if spec.get('floor_cut'): A[int(A.shape[0]*spec['floor_cut']):]=0
    # neighbour figures overlap the bbox: keep only our side of min-alpha seams
    h,w=A.shape; X=np.arange(w)[None]; keep=np.ones_like(A)
    for side,gx in spec.get('seams',{}).items():
        s=np.array(split_concept.seams((A*255).astype(np.uint8),[gx-l],band=spec.get('seam_band',70))[0])
        keep*= (X>=s[:,None]) if side=='left' else (X<s[:,None])
    keep=nd.gaussian_filter(keep.astype(float),1.2); A=A*keep
    lab,n=nd.label(A>.5)                                  # drop islands not attached to the main body
    if n>1:
        sz=nd.sum(A>.5,lab,range(1,n+1)); big=1+np.nonzero(sz>=sz.max()*spec.get('island_frac',.04))[0]
        near=nd.binary_dilation(np.isin(lab,big),iterations=5); A=A*near
    # crop is cut off at waist/thighs: fade the bottom into ground mist (the game draws mist there)
    fade=spec.get('mist_fade',.18); ys=np.linspace(0,1,h)[:,None]
    A=A*np.clip((1-ys)/fade,0,1)**1.3 if fade else A
    pal=spec.get('_pal')
    if spec.get('color_transfer'):
        import colortx; ct=spec['color_transfer']; cimg=np.array(Image.open(P(ct['image'])).convert('RGB')); cl,ctp,cr,cb=ct['bbox']; cc=cimg[ctp:cb,cl:cr]
        cA=cutout.soft_alpha(cc,close=14,max_hole=40000)
        col,rep=colortx.transfer(crop,A,cc,cA,spec['regions'],line_w=ct.get('line_w',.75),ao_w=ct.get('ao_w',.6),tex_w=ct.get('tex_w',.7))
        v['_ct_report']=rep
    elif pal: col=lut_tone(crop,A,pal,spec.get('lift',1.1))
    else: col=cutout.tone(crop,spec.get('lift',1.12))
    rgba=np.dstack([col,(A*255).astype(np.uint8)])
    ys,xs=np.nonzero(rgba[...,3]>8); pad=12
    bb=(max(xs.min()-pad,0),max(ys.min()-pad,0),min(xs.max()+pad,w),min(ys.max()+pad,h))
    return Image.fromarray(rgba).crop(bb),(l+bb[0],t+bb[1])

def maps(img, depth_detail=.22, bulge=1.0, nstrength=3.0):
    a=np.array(img).astype(float)/255; A=a[...,3]; lum=a[...,:3].mean(2)
    dt=nd.distance_transform_edt(A>.35); dt=np.sqrt(dt/(dt.max()+1e-6))*bulge          # body volume
    det=nd.gaussian_filter(lum,1)-nd.gaussian_filter(lum,6)                              # carved relief from shading
    D=np.clip(nd.gaussian_filter(dt,3)+det*depth_detail*4,0,None)*A; D/=D.max()+1e-6
    gy,gx=np.gradient(nd.gaussian_filter(D,1.0)*nstrength*20/ max(A.shape)*100)
    n=np.dstack([-gx,gy,np.ones_like(D)]); n/=np.linalg.norm(n,axis=2,keepdims=True)
    N=np.dstack([((n*.5+.5)*255).astype(np.uint8),(A*255).astype(np.uint8)])
    r,g,b=[a[...,i] for i in range(3)]
    glow=(r>.55)&(r>g*1.9)&(r>b*1.9)                                                    # red eye/soul glow
    glow=nd.binary_opening(glow,iterations=1); E=nd.gaussian_filter(glow.astype(float),1.5); E=np.clip(E*1.6,0,1)
    em=np.dstack([np.clip(a[...,:3]*E[...,None]*1.3,0,1)*255,A*255]).astype(np.uint8)
    rim=nd.distance_transform_edt(A>.35); rim=np.clip(1-rim/6,0,1)*A
    return (Image.fromarray((D*255).astype(np.uint8)),Image.fromarray(N,'RGBA'),Image.fromarray(em,'RGBA'),
            Image.fromarray((rim*255).astype(np.uint8)),glow)

def puppet(img, glow, spec):
    """head / upper body / lower body layers with the hidden area under the head inpainted (nearest-colour fill + blur)."""
    a=np.array(img); h,w=a.shape[:2]; A=a[...,3]/255
    lab,n=nd.label(nd.binary_dilation(glow,iterations=4))
    if n: sz=nd.sum(glow,lab,range(1,n+1)); k=1+int(np.argmax(sz)); ey,ex=[c.mean() for c in np.nonzero(lab==k)]
    else: ey,ex=h*.2,w*.5
    if spec.get('head_frac'): ex,ey=spec['head_frac'][0]*w,spec['head_frac'][1]*h   # hand-placed head cut
    hr=spec.get('head_r',.11)*h; cy,cx=ey-hr*.15,ex
    Y,X=np.mgrid[:h,:w]; d=np.sqrt((Y-cy)**2+((X-cx)*.9)**2)
    head_m=np.clip((hr*1.25-d)/(hr*.2),0,1)
    waist=spec.get('waist',.62)*h; lower_m=np.clip((Y-waist)/(h*.06)+.5,0,1)
    upper_m=(1-lower_m)
    lower_d=np.clip((Y-waist)/(h*.06)+1.5,0,1)   # v35: lower layer stays opaque under the soft upper edge (no see-through band at the waist seam)
    def lay(m): b=a.copy(); b[...,3]=(A*m*255).astype(np.uint8); return Image.fromarray(b)
    # body without head: inpaint the head disc from surrounding body colour so the head can move without a hole
    hole=head_m>.05; src_ok=(~hole)&(A>.6)          # fill only from opaque body pixels (never the transparent backdrop)
    idx=nd.distance_transform_edt(~src_ok,return_distances=False,return_indices=True)
    fill=a[idx[0],idx[1]].astype(float); fill[...,:3]=nd.gaussian_filter(fill[...,:3],(6,6,0))*.9
    body=a.astype(float); body[hole]=fill[hole]; body=body.astype(np.uint8)
    def layb(m): b=body.copy(); b[...,3]=(A*m*255).astype(np.uint8); return Image.fromarray(b)
    layers={'lower':(layb(lower_d),(w/2,waist)),'upper':(layb(upper_m),(w/2,waist)),'head':(lay(head_m),(cx,cy+hr*.8))}
    if spec.get('_weapon_poly'):
        from PIL import ImageDraw
        wm=Image.new('L',(w,h),0); ImageDraw.Draw(wm).polygon([tuple(p) for p in spec['_weapon_poly']],fill=255)
        g_=int(spec.get('weapon_grow',0))
        if g_: wm=wm.filter(ImageFilter.MaxFilter(2*g_+1))
        wm=np.array(wm.filter(ImageFilter.GaussianBlur(2)))/255.
        whole=np.maximum(head_m,0); hole2=(wm>.05)
        idx=nd.distance_transform_edt(~((~hole2)&(A>.6)),return_distances=False,return_indices=True)
        b2=body.astype(float); f2=b2[idx[0],idx[1]]; f2[...,:3]=nd.gaussian_filter(f2[...,:3],(5,5,0))*.92
        # behind the arm: only fill where the body silhouette continues (don't invent a slab where the arm sticks out)
        inside=nd.binary_closing(A>.5,iterations=10)&hole2&(nd.distance_transform_edt(~hole2)<1)
        body2=body.copy(); body2[hole2]=f2[hole2].astype(np.uint8)
        A2=A*(1-wm)+A*wm*nd.gaussian_filter(inside.astype(float),2)
        def layc(m): b=body2.copy(); b[...,3]=(np.clip(A2*m,0,1)*255).astype(np.uint8); return Image.fromarray(b)
        layers['lower']=(layc(lower_d),(w/2,waist)); layers['upper']=(layc(upper_m),(w/2,waist))
        layers['weapon']=(lay(wm),tuple(spec['_weapon_pivot']))
    return layers,(cx,cy,hr,waist)

def warp(im, angle=0, pivot=(0,0), dx=0, dy=0, sx=1, sy=1):
    """rotate (deg) and scale about pivot then translate; PIL affine (inverse mapping)."""
    a=math.radians(angle); c,s=math.cos(a),math.sin(a); px,py=pivot
    # forward: p' = R*S*(p-pivot)+pivot+t ; inverse for PIL
    ia,ib,ic,id_=c/sx,s/sx,-s/sy,c/sy
    x0,y0=px+dx,py+dy
    return im.transform(im.size,Image.AFFINE,(ia,ib,px-ia*x0-ib*y0,ic,id_,py-ic*x0-id_*y0),Image.BICUBIC)

ATTACK_LEAN=0
def pose(L, t, clip, k, nf, W):
    """per-layer transforms for frame k of clip. returns {layer:(angle,dx,dy,sx,sy)}, flash, dissolve"""
    u=k/max(nf-1,1); z=dict(angle=0,dx=0,dy=0,sx=1,sy=1); o={n:dict(z) for n in L}; flash=0; dis=0
    if clip=='idle':
        ph=math.sin(2*math.pi*k/nf); o['upper'].update(sy=1+.012*ph,dy=-1.5*ph); o['head'].update(dy=-3*ph,angle=1.2*math.sin(2*math.pi*k/nf+.6))
        o['lower'].update(angle=.6*ph)
        if 'weapon' in o: o['weapon'].update(angle=3*math.sin(2*math.pi*k/nf+1.2), dy=-1.5*ph)
    elif clip=='attack':
        # wind-up (0-.35) -> lunge (.35-.6) -> recover
        e=(-.6*math.sin(u/.35*math.pi/2) if u<.35 else (-.6+1.6*math.sin((u-.35)/.25*math.pi/2) if u<.6 else 1-(u-.6)/.4))
        for n in L: o[n].update(dx=e*W*.06, sx=1+.06*max(e,0), sy=1+.06*max(e,0))
        o['upper'].update(angle=-9*e); o['head'].update(angle=-6*e, dy=4*max(e,0)); o['lower'].update(angle=-2*e)
        if ATTACK_LEAN:   # spec attack_lean: deep bend-down at the waist on the lunge (e.g. the Long Man)
            le=max(e,0); o['upper']['angle']-=ATTACK_LEAN*le
        if 'weapon' in o:   # real swing about the shoulder: raise back (-), then arc down and across (+), recover
            sw=(-45*math.sin(u/.35*math.pi/2) if u<.35 else (-45+130*math.sin((u-.35)/.2*math.pi/2) if u<.55 else 85*(1-(u-.55)/.45)))
            o['weapon'].update(angle=sw+o['upper']['angle'], dx=o['upper']['dx'], sx=o['upper']['sx'], sy=o['upper']['sy'])
    elif clip in('hit','hurt'):
        e=math.sin(u*math.pi)*(1-u*.3)
        for n in L: o[n].update(dx=-e*W*.05)
        o['upper'].update(angle=7*e); o['head'].update(angle=12*e, dx=-e*W*.07); flash=max(0,1-u*1.3)
        if 'weapon' in o: o['weapon'].update(angle=18*e, dx=-e*W*.05)
    elif clip=='injured':   # slumped, slow laboured breathing, head drooping: hurt but still dangerous
        ph=math.sin(2*math.pi*k/nf)
        for n in L: o[n].update(angle=-5, dy=6, dx=-W*.01)
        o['upper'].update(angle=-9+1.5*ph, dy=8-2.5*ph, sy=1+.02*ph); o['head'].update(angle=-14+3*ph, dy=14-3*ph)
        if 'weapon' in o: o['weapon'].update(angle=22+2*ph, dy=10)
    elif clip=='walk':
        ph=math.sin(2*math.pi*k/nf)
        for n in L: o[n].update(dy=-abs(ph)*6, angle=2*ph)
        if 'weapon' in o: o['weapon'].update(angle=2*ph+6*math.sin(2*math.pi*k/nf+.5))
        o['head'].update(angle=-2*ph)
    elif clip=='run':
        ph=math.sin(2*math.pi*k/nf)
        for n in L: o[n].update(dy=-abs(ph)*11, angle=4+3*ph, dx=W*.01)
        o['upper'].update(angle=6+2*ph); o['head'].update(angle=-3*ph)
        if 'weapon' in o: o['weapon'].update(angle=10+8*math.sin(2*math.pi*k/nf+.5))
    elif clip=='talk':   # NPC: gentle nods and shoulder gesture
        ph=math.sin(2*math.pi*k/nf); ph2=math.sin(4*math.pi*k/nf)
        o['head'].update(angle=3*ph2, dy=-2*abs(ph2)); o['upper'].update(angle=1.5*ph, sy=1+.01*ph)
        if 'weapon' in o: o['weapon'].update(angle=2*ph)
    elif clip=='victory':   # rises tall, chest out, weapon up
        e=math.sin(min(u/.5,1)*math.pi/2)
        for n in L: o[n].update(dy=-8*e*(1-.3*math.sin(u*math.pi*3)))
        o['upper'].update(angle=-3*e, sy=1+.03*e); o['head'].update(angle=-6*e, dy=-10*e)
        if 'weapon' in o: o['weapon'].update(angle=-70*e, dy=-14*e)
    elif clip=='death':
        e=min(u/.4,1)
        o['upper'].update(angle=10*e,dy=8*e); o['head'].update(angle=22*e,dy=20*e,dx=-W*.04*e); dis=max(0,(u-.15)/.85)
        if 'weapon' in o: o['weapon'].update(angle=-60*e, dy=30*e, dx=-W*.06*e)   # scythe drops away
    return o,flash,dis

CL=None
CLIPS={'idle':(6,True,7),'walk':(6,True,9),'attack':(8,False,12),'hit':(4,False,12),'injured':(6,True,6),'death':(12,False,10)}   # frames, loop, fps
GOLD=np.array([255,205,110]); SOUL=np.array([150,230,255])

def _spark(arr,x,y,r,col,a=255):
    h,w=arr.shape[:2]; x0,x1,y0,y1=max(int(x-r),0),min(int(x+r)+1,w),max(int(y-r),0),min(int(y+r)+1,h)
    if x0>=x1 or y0>=y1: return
    Y,X=np.mgrid[y0:y1,x0:x1]; d=np.sqrt((X-x)**2+(Y-y)**2); f=np.clip(1-d/max(r,1e-3),0,1)**2
    star=np.maximum(np.clip(1-np.abs(X-x)/1.2,0,1)*np.clip(1-np.abs(Y-y)/(r*1.6),0,1),np.clip(1-np.abs(Y-y)/1.2,0,1)*np.clip(1-np.abs(X-x)/(r*1.6),0,1))
    f=np.maximum(f,star*.9)[...,None]; seg=arr[y0:y1,x0:x1].astype(float)
    seg[...,:3]=seg[...,:3]*(1-f)+col*f; seg[...,3:]=np.maximum(seg[...,3:],f*a); arr[y0:y1,x0:x1]=seg.astype(np.uint8)

def render(spec, base, D, N, Em, layers, out, cell_h):
    sc=cell_h/base.height; cw0=int(math.ceil(base.width*sc*1.25/4)*4); ch0=int(cell_h*1.12)
    padx=int(cell_h*.45) if spec.get('repack',True) else 0; padt=int(cell_h*.25) if spec.get('repack',True) else 0   # v46: generous render canvas (lunges/swings never hit the edge); repack.unify crops to the shared cell
    cw=cw0+2*padx; ch=ch0+padt+(8 if padt else 0)
    ox=(cw-base.width*sc)/2; oy=padt+ch0-base.height*sc
    def prep(im): return im.resize((max(1,int(base.width*sc)),max(1,int(base.height*sc))),Image.LANCZOS)
    def cutlike(src,lay): s=src.convert('RGBA'); s.putalpha(lay.getchannel('A')); return s
    LS={n:(prep(im),prep(cutlike(N,im)),prep(cutlike(Em,im)),(pv[0]*sc,pv[1]*sc)) for n,(im,pv) in layers.items()}
    order=[n for n in ['lower','upper','head','weapon'] if n in LS]
    if spec.get('weapon_behind'): order=['weapon']+[n for n in order if n!='weapon']
    frames={}; tiles=[]; rng=np.random.default_rng(spec.get('seed',3)); noise=None; reward=spec.get('reward',True)
    sparks=[(rng.uniform(.15,.85),rng.uniform(.25,.9),rng.uniform(0,6.28),rng.uniform(.6,1.4)) for _ in range(26)]
    for clip,(nf,loop,fps) in CL.items():
        frames[clip]={'start':len(tiles),'count':nf,'fps':fps,'loop':loop}
        for k in range(nf):
            u=k/max(nf-1,1); o,flash,dis=pose(order,0,clip,k,nf,cw0); cols=[]
            for ci in range(3):
                canvas=Image.new('RGBA',(cw,ch),(128,128,255,0) if ci==1 else (0,0,0,0))
                for n in order:
                    im=LS[n][ci]; pv=LS[n][3]; t=o[n]
                    layer=Image.new('RGBA',(cw,ch),(0,0,0,0)); layer.paste(im,(int(ox),int(oy)))
                    if spec.get('head_follow') and n=='head' and 'upper' in o:   # head rides rigidly on the upper body (rotates with it about the waist)
                        tu=o['upper']; pu=LS['upper'][3]; au=math.radians(tu['angle']); cu,su_=math.cos(au),math.sin(au)
                        Mi=np.array([[cu/tu['sx'],su_/tu['sx']],[-su_/tu['sy'],cu/tu['sy']]]); Mf=np.linalg.inv(Mi)
                        hp=np.array([pv[0]-pu[0],pv[1]-pu[1]]); hp2=Mf@hp+np.array(pu)+np.array([tu['dx'],tu['dy']])
                        t=dict(t,dx=t['dx']+hp2[0]-pv[0],dy=t['dy']+hp2[1]-pv[1],angle=t['angle']+tu['angle'])
                    layer=warp(layer,t['angle'],(pv[0]+ox,pv[1]+oy),t['dx'],t['dy'],t['sx'],t['sy'])
                    canvas=Image.alpha_composite(canvas,layer)
                cols.append(canvas)
            ca,na,ea=[np.array(c) for c in cols]
            if clip=='attack' and 'weapon' in LS and .35<=u<=.6 and reward:      # swing smear: warm arc glow on the blade frames
                wa=np.array(Image.fromarray(ca).getchannel('A')).astype(float)
            if flash:   # satisfying hit flash: warm gold-white body + bright emissive edge
                f=flash; ca=ca.astype(float); ca[...,:3]=ca[...,:3]*(1-f*.2)+np.array([250,240,225])*f*.2; ca=ca.astype(np.uint8)
                A=ca[...,3]>40; edge=A&~nd.binary_erosion(A,iterations=3)
                ea[...,:3][edge]=(np.array([255,225,170])*f*.6).astype(np.uint8); ea[...,3][edge]=255
                ea[...,:3][A]=np.maximum(ea[...,:3][A],(np.array([255,180,90])*f*.18).astype(np.uint8))
                for _ in range(3):  # impact sparks
                    x,y=cw*.5+rng.normal(0,cw*.12),ch*.45+rng.normal(0,ch*.1); _spark(ca,x,y,3+4*f,np.array([255,240,200])); _spark(ea,x,y,3+4*f,GOLD)
            if dis:
                if noise is None: noise=nd.gaussian_filter(rng.random((ch,cw)),2.0); noise=(noise-noise.min())/(np.ptp(noise)+1e-6)
                yy=np.linspace(1,0,ch)[:,None]*.35; thr=dis*1.4-.2; v=noise*.65+yy; gone=v<thr; edge=(v<thr+.06)&~gone&(ca[...,3]>20)
                for arr in (ca,ea,na): arr[...,3][gone]=0
                rim=GOLD if reward else np.array([255,70,30])
                ca[...,:3][edge]=(ca[...,:3][edge]*.3+rim*.7).astype(np.uint8); ea[...,:3][edge]=rim; ea[...,3][edge]=255
                if reward:   # triumphant burst: gold sparkle ring, rising soul orb, loot glint at the feet
                    cx,cy=cw*.5,ch*.5
                    for (sx_,sy_,ph,sz) in sparks:
                        r=min(dis*1.6,1); x=cw*sx_+math.cos(ph)*cw*.25*r; y=ch*sy_-ch*.35*dis*sz
                        a=int(255*max(0,1-abs(dis-.45)*1.6)); 
                        if a>10: _spark(ca,x,y,2+2.5*sz,np.array([255,236,170]),a); _spark(ea,x,y,2+2.5*sz,GOLD,a)
                    if dis>.35:
                        q=(dis-.35)/.65; x,y=cx,ch*(.5-.35*q); r=cw*.05*(1+q)
                        _spark(ca,x,y,r,np.array([220,245,255]),int(255*(1-q*.5))); _spark(ea,x,y,r,SOUL,int(255*(1-q*.4)))
                    if dis>.6:
                        q=(dis-.6)/.4; _spark(ca,cx,ch*.95,cw*.035*(1+q),np.array([255,215,120])); _spark(ea,cx,ch*.95,cw*.05*(.5+q),GOLD)
                else:
                    m=int(60*dis); px=rng.integers(0,cw,m); py=(rng.integers(0,ch,m)*(1-dis*.5)).astype(int)
                    for x,y in zip(px,py): ca[max(y-1,0):y+1,max(x-1,0):x+1]=[180,170,150,int(200*(1-dis))]
            tiles.append((Image.fromarray(ca),Image.fromarray(na),Image.fromarray(ea)))
    cols_n=8; rows=math.ceil(len(tiles)/cols_n); aw,ah=cw*cols_n,ch*rows
    atl=[Image.new('RGBA',(aw,ah),(128,128,255,0) if i==1 else (0,0,0,0)) for i in range(3)]
    for i,tile in enumerate(tiles):
        for j in range(3): atl[j].paste(tile[j],((i%cols_n)*cw,(i//cols_n)*ch))
    q=spec.get('webp_q',72); hs=spec.get('aux_scale',1.0)   # normal/emissive can be half-res: they're low-frequency
    LL=dict(lossless=True,quality=60,method=2) if spec.get('repack',True) else None   # intermediate (repack re-encodes at the real quality)
    atl[0].save(f'{out}/atlas_albedo.webp',**(LL or dict(quality=q,alpha_quality=spec.get('alpha_q',60),method=6)))
    nrm=atl[1].convert('RGB'); emi=atl[2].convert('RGB')
    if hs!=1: nrm=nrm.resize((int(aw*hs),int(ah*hs)),Image.LANCZOS); emi=emi.resize((int(aw*hs),int(ah*hs)),Image.LANCZOS)
    nrm.save(f'{out}/atlas_normal.webp',**(LL or dict(quality=spec.get('normal_q',72),method=6))); emi.save(f'{out}/atlas_emissive.webp',**(LL or dict(quality=spec.get('emissive_q',60),method=6)))
    meta={'cell':[cw,ch],'cols':cols_n,'rows':rows,'atlas':[aw,ah],'pivot_px':[cw/2,ch],'clips':frames,
          'maps':{'albedo':'atlas_albedo.webp','normal':'atlas_normal.webp','emissive':'atlas_emissive.webp'},
          'notes':'normal is tangent-space +Y up (OpenGL); alpha is in albedo; pivot = feet (bottom-centre of cell); normal/emissive may be lower-res than albedo (same UV layout)'}
    json.dump(meta,open(f'{out}/frames.json','w'),indent=1)
    return tiles,meta

def build_view(spec, view, out):
    os.makedirs(out+'/layers',exist_ok=True)
    fig,(ox0,oy0)=load_figure(spec,view); k=view.get('upscale',spec.get('upscale',2))
    if k>1: fig=cutout.upscale(fig,k)
    mh=view.get('max_h',spec.get('max_h',1024)); s2=1.0
    if fig.height>mh: s2=mh/fig.height; fig=fig.resize((int(fig.width*s2),mh),Image.LANCZOS)
    tf=lambda p: ((p[0]-ox0)*k*s2,(p[1]-oy0)*k*s2)
    vs=dict(spec,**{a:b for a,b in view.items() if a not in('src','bbox')})
    vs['_ct_report']=view.get('_ct_report')
    if 'weapon_poly' in view:
        vs['_weapon_poly']=[tf(p) for p in view['weapon_poly']]; vs['_weapon_pivot']=tf(view['weapon_pivot'])
        bx=view.get('body_x',[0,1e9]); a,b=tf((bx[0],0))[0],tf((bx[1],0))[0]; vs['_body_cx']=(a+b)/2; vs['_body_hw']=(b-a)/2
    if vs.get('levels'):
        lv=vs['levels']; a_=np.array(fig).astype(float); a_[...,:3]=np.clip((a_[...,:3]/255)**(1/lv.get('gamma',1))*lv.get('gain',1)*255,0,255); fig=Image.fromarray(a_.astype(np.uint8))
    import readability; fig=Image.fromarray(readability.apply(np.array(fig.convert('RGBA')),vs.get('readability')))   # template default lift
    fig.save(f'{out}/sprite.png',optimize=True)
    if vs.get('_ct_report'): json.dump(vs['_ct_report'],open(f'{out}/color_report.json','w'),indent=1)
    D,N,Em,Rim,glow=maps(fig,vs.get('depth_detail',.22))
    re_=readability.rim_emissive(np.array(fig),vs.get('readability'))
    if re_ is not None:
        e=np.array(Em).astype(float); e[...,:3]=np.clip(e[...,:3]+re_,0,255); Em=Image.fromarray(e.astype(np.uint8),'RGBA')
    D.save(f'{out}/depth.png'); N.save(f'{out}/normal.png'); Em.save(f'{out}/emissive.png'); Rim.save(f'{out}/rim.png')
    layers,(cx,cy,hr,waist)=puppet(fig,glow,vs)
    rig={'size':fig.size,'layers':[]}
    for n,(im,pv) in layers.items():
        bb=im.getchannel('A').getbbox(); im.crop(bb).save(f'{out}/layers/{n}.png',optimize=True)
        rig['layers'].append({'name':n,'file':f'layers/{n}.png','offset':bb[:2],'pivot':[pv[0],pv[1]]})
    rig['draw_order']=[n for n in ['lower','upper','head','weapon'] if n in layers]; rig['head']={'cx':cx,'cy':cy,'r':hr}; rig['waist_y']=waist
    json.dump(rig,open(f'{out}/rig.json','w'),indent=1)
    tiles,meta=render(vs,fig,D,N,Em,layers,out,vs.get('cell_h',256))
    return fig,D,N,Em,layers,tiles,meta

def main(spec_path):
    global CL
    spec=json.load(open(spec_path)); globals()['ATTACK_LEAN']=spec.get('attack_lean',0); CL={k:tuple(v) for k,v in spec['clips'].items()} if spec.get('clips') else dict(CLIPS); out=P(spec['out']); os.makedirs(out,exist_ok=True)
    spec['_pal']=palette_lut(spec)
    views=spec.get('angle_views')    # {'front':{src,bbox,...}, 'back':{...}, '34':{...}}
    if not views: views={'front':{}}
    res={}
    if len(views)>1 and os.path.isdir(f'{out}/views'):   # v46: drop stale view dirs (a view removed from the accept list must not linger on disk)
        import shutil
        for d in os.listdir(f'{out}/views'):
            if d not in views: shutil.rmtree(f'{out}/views/{d}')
    for v,vd in views.items():
        d=out if v=='front' and len(views)==1 else f'{out}/views/{v}'
        res[v]=build_view(spec,vd,d); print('view',v,res[v][0].size)
    fig,D,N,Em,layers,tiles,meta=res['front']
    if len(views)>1:   # root frames.json = front + the view table the runtime switches on
        root=dict(meta); root['maps']={a:f'views/front/{b}' for a,b in meta['maps'].items()}
        root['views']={v:{'dir':f'views/{v}/','cell':r[6]['cell'],'mirror_of':views[v].get('mirror_of')} for v,r in res.items()}
        root['view_rule']='angle = camera direction relative to the enemy facing (+Z): |a|<=60 front, 60-120 34 (mirror x for the other side), >120 back; missing views fall back to the nearest'
        json.dump(root,open(f'{out}/frames.json','w'),indent=1)
    if spec.get('repack',True):   # v46: one shared cell + art-derived base-centre pivot for every view, faces:"left" (QA-v44 H1/H2/H3)
        import repack
        if len(views)>1: repack.unify(out,quality=dict(albedo=spec.get('webp_q',72),alpha=spec.get('alpha_q',60),normal=spec.get('normal_q',72),emissive=spec.get('emissive_q',60)))
        else: repack.unify_single(out,quality=dict(albedo=spec.get('webp_q',72),alpha=spec.get('alpha_q',60),normal=spec.get('normal_q',72),emissive=spec.get('emissive_q',60)))
        meta=json.load(open(f'{out}/views/front/frames.json' if len(views)>1 else f'{out}/frames.json'))
    th=fig.copy(); th.thumbnail((256,256)); th.save(f'{out}/thumb.webp',quality=85)
    sz={v:sum(os.path.getsize(os.path.join(r,f)) for r,_,fs in os.walk(out if (v=='front' and len(views)==1) else f'{out}/views/{v}') for f in fs if f.startswith('atlas_')) for v in res}
    info={k:spec[k] for k in ('horde','creature','name','height_m') if k in spec}
    info.update(sprite=('views/front/' if len(views)>1 else '')+'sprite.png',atlas='frames.json',clips=list(CL),vfx=spec.get('vfx',{}),
                views=list(res),atlas_bytes=sz,atlas_total_kb=round(sum(sz.values())/1024,1),
                source={'concept':spec.get('concept'),'views':{v:vd.get('src') for v,vd in views.items()}})
    json.dump(info,open(f'{out}/info.json','w'),indent=1)
    W=180; ims=[]
    for v,r in res.items(): ims+=[r[0]]
    ims+=[D.convert('RGBA'),N,Em]+[layers[n][0] for n in layers]
    mc=meta['clips']; ims+=[tiles[mc[c]['start']+min(o_,mc[c]['count']-1)][0] for c,o_ in (('idle',0),('attack',2),('attack',4),('hit',0),('death',5),('death',9),('talk',2),('run',2),('victory',4)) if c in mc]
    sheet=Image.new('RGB',(W*len(ims),int(W*1.4)),(38,36,42))
    for i,im in enumerate(ims):
        t=im.convert('RGBA'); t.thumbnail((W-6,int(W*1.4)-6)); sheet.paste(t,(i*W+3,3),t)
    sheet.save(f'{out}/sheet.png'); print('ok',out,'atlas KB',info['atlas_total_kb'])
if __name__=='__main__': main(sys.argv[1])
