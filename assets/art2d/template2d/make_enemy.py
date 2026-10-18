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

def load_figure(spec):
    src=np.array(Image.open(P(spec['concept'])).convert('RGB'))
    l,t,r,b=spec['bbox']; crop=src[t:b,l:r]
    A=cutout.soft_alpha(crop, close=spec.get('close',8), max_hole=spec.get('max_hole',12000))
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
    rgba=np.dstack([cutout.tone(crop,spec.get('lift',1.12)),(A*255).astype(np.uint8)])
    ys,xs=np.nonzero(rgba[...,3]>8); pad=12
    bb=(max(xs.min()-pad,0),max(ys.min()-pad,0),min(xs.max()+pad,w),min(ys.max()+pad,h))
    return Image.fromarray(rgba).crop(bb)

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
    hr=spec.get('head_r',.11)*h; cy,cx=ey-hr*.15,ex
    Y,X=np.mgrid[:h,:w]; d=np.sqrt((Y-cy)**2+((X-cx)*.9)**2)
    head_m=np.clip((hr*1.25-d)/(hr*.2),0,1)
    waist=spec.get('waist',.62)*h; lower_m=np.clip((Y-waist)/(h*.06)+.5,0,1)
    upper_m=(1-lower_m)
    def lay(m): b=a.copy(); b[...,3]=(A*m*255).astype(np.uint8); return Image.fromarray(b)
    # body without head: inpaint the head disc from surrounding body colour so the head can move without a hole
    hole=head_m>.05; idx=nd.distance_transform_edt(hole,return_distances=False,return_indices=True)
    fill=a[idx[0],idx[1]].astype(float); fill[...,:3]=nd.gaussian_filter(fill[...,:3],(4,4,0))*.75  # darker = in shadow under skull
    body=a.astype(float); body[hole]=fill[hole]; body=body.astype(np.uint8)
    def layb(m): b=body.copy(); b[...,3]=(A*m*255).astype(np.uint8); return Image.fromarray(b)
    layers={'lower':(layb(lower_m),(w/2,waist)),'upper':(layb(upper_m),(w/2,waist)),'head':(lay(head_m),(cx,cy+hr*.8))}
    return layers,(cx,cy,hr,waist)

def warp(im, angle=0, pivot=(0,0), dx=0, dy=0, sx=1, sy=1):
    """rotate (deg) and scale about pivot then translate; PIL affine (inverse mapping)."""
    a=math.radians(angle); c,s=math.cos(a),math.sin(a); px,py=pivot
    # forward: p' = R*S*(p-pivot)+pivot+t ; inverse for PIL
    ia,ib,ic,id_=c/sx,s/sx,-s/sy,c/sy
    x0,y0=px+dx,py+dy
    return im.transform(im.size,Image.AFFINE,(ia,ib,px-ia*x0-ib*y0,ic,id_,py-ic*x0-id_*y0),Image.BICUBIC)

def pose(L, t, clip, k, nf, W):
    """per-layer transforms for frame k of clip. returns {layer:(angle,dx,dy,sx,sy)}, flash, dissolve"""
    u=k/max(nf-1,1); z=dict(angle=0,dx=0,dy=0,sx=1,sy=1); o={n:dict(z) for n in L}; flash=0; dis=0
    if clip=='idle':
        ph=math.sin(2*math.pi*k/nf); o['upper'].update(sy=1+.012*ph,dy=-1.5*ph); o['head'].update(dy=-3*ph,angle=1.2*math.sin(2*math.pi*k/nf+.6))
        o['lower'].update(angle=.6*ph)
    elif clip=='attack':
        # wind-up (0-.35) -> lunge (.35-.6) -> recover
        e=(-.6*math.sin(u/.35*math.pi/2) if u<.35 else (-.6+1.6*math.sin((u-.35)/.25*math.pi/2) if u<.6 else 1-(u-.6)/.4))
        for n in L: o[n].update(dx=e*W*.06, sx=1+.06*max(e,0), sy=1+.06*max(e,0))
        o['upper'].update(angle=-9*e); o['head'].update(angle=-6*e, dy=4*max(e,0)); o['lower'].update(angle=-2*e)
    elif clip=='hit':
        e=math.sin(u*math.pi)*(1-u*.3)
        for n in L: o[n].update(dx=-e*W*.05)
        o['upper'].update(angle=7*e); o['head'].update(angle=12*e, dx=-e*W*.07); flash=max(0,1-u*1.6)
    elif clip=='walk':
        ph=math.sin(2*math.pi*k/nf)
        for n in L: o[n].update(dy=-abs(ph)*6, angle=2*ph)
        o['head'].update(angle=-2*ph)
    elif clip=='death':
        e=min(u/.4,1)
        o['upper'].update(angle=10*e,dy=8*e); o['head'].update(angle=22*e,dy=20*e,dx=-W*.04*e); dis=max(0,(u-.15)/.85)
    return o,flash,dis

CLIPS={'idle':(8,True,8),'walk':(8,True,10),'attack':(8,False,12),'hit':(4,False,12),'death':(12,False,10)}   # frames, loop, fps

def render(spec, base, D, N, Em, layers, piv, out, cell_h):
    sc=cell_h/base.height; cw=int(math.ceil(base.width*sc/4)*4)+int(cell_h*.16); ch=cell_h+int(cell_h*.06)
    ox=(cw-base.width*sc)/2; oy=ch-base.height*sc
    def prep(im): return im.resize((int(base.width*sc),int(base.height*sc)),Image.LANCZOS)
    # each layer gets colour / normal / emissive versions (normals & emissive cut with the same alpha)
    def cutlike(src,lay):
        s=src.convert('RGBA'); s.putalpha(lay.getchannel('A')); return s
    LS={n:(prep(im),prep(cutlike(N,im)),prep(cutlike(Em,im)),((pv[0]*sc),(pv[1]*sc))) for n,(im,pv) in layers.items()}
    order=['lower','upper','head']; frames={}; tiles=[]
    rng=np.random.default_rng(spec.get('seed',3)); noise=None
    for clip,(nf,loop,fps) in CLIPS.items():
        frames[clip]={'start':len(tiles),'count':nf,'fps':fps,'loop':loop}
        for k in range(nf):
            o,flash,dis=pose(order,0,clip,k,nf,cw)
            cols=[]
            for ch_i in range(3):
                canvas=Image.new('RGBA',(cw,ch),(128,128,255,0) if ch_i==1 else (0,0,0,0))
                for n in order:
                    im=LS[n][ch_i]; pv=LS[n][3]; t=o[n]
                    layer=Image.new('RGBA',(cw,ch),(0,0,0,0)); layer.paste(im,(int(ox),int(oy)))
                    layer=warp(layer,t['angle'],(pv[0]+ox,pv[1]+oy),t['dx'],t['dy'],t['sx'],t['sy'])
                    canvas=Image.alpha_composite(canvas,layer)
                cols.append(canvas)
            col,nrm,emi=cols
            if flash:
                a=np.array(col).astype(float); a[...,:3]=a[...,:3]*(1-flash*.7)+np.array([255,235,225])*flash*.7; col=Image.fromarray(a.astype(np.uint8))
            if dis:
                if noise is None: noise=nd.gaussian_filter(rng.random((ch,cw)),2.5); noise=(noise-noise.min())/(np.ptp(noise)+1e-6)
                yy=np.linspace(1,0,ch)[:,None]*.35                                    # crumbles from the feet up
                thr=dis*1.4-.2; v=noise*.65+yy; gone=v<thr; edge=(v<thr+.07)&~gone
                ca=np.array(col); ea=np.array(emi); na=np.array(nrm)
                for arr in (ca,ea,na): arr[...,3][gone]=0
                ca[...,:3][edge]=(ca[...,:3][edge]*.4+np.array([200,190,170])*.6).astype(np.uint8)  # ash/bone-dust rim
                ea[...,:3][edge]=np.array([255,70,30]); ea[...,3][edge]=np.maximum(ea[...,3][edge],ca[...,3][edge])
                # dust motes drifting up
                m=int(60*dis); px=rng.integers(0,cw,m); py=(rng.integers(0,ch,m)*(1-dis*.5)).astype(int)
                for x,y in zip(px,py): ca[max(y-1,0):y+1,max(x-1,0):x+1]=[180,170,150,int(200*(1-dis))]
                col,emi,nrm=Image.fromarray(ca),Image.fromarray(ea),Image.fromarray(na)
            tiles.append((col,nrm,emi))
    cols_n=8; rows=math.ceil(len(tiles)/cols_n); aw,ah=cw*cols_n,ch*rows
    atl=[Image.new('RGBA',(aw,ah),(128,128,255,0) if i==1 else (0,0,0,0)) for i in range(3)]
    for i,tile in enumerate(tiles):
        for j in range(3): atl[j].paste(tile[j],((i%cols_n)*cw,(i//cols_n)*ch))
    q=spec.get('webp_q',72)
    atl[0].save(f'{out}/atlas_albedo.webp',quality=q,method=6)
    atl[1].convert('RGB').save(f'{out}/atlas_normal.webp',quality=72,method=6)
    em=atl[2].convert('RGB'); em.save(f'{out}/atlas_emissive.webp',quality=60,method=6)
    meta={'cell':[cw,ch],'cols':cols_n,'rows':rows,'atlas':[aw,ah],'pivot_px':[cw/2,ch],'clips':frames,
          'maps':{'albedo':'atlas_albedo.webp','normal':'atlas_normal.webp','emissive':'atlas_emissive.webp'},
          'notes':'normal is tangent-space +Y up (OpenGL); alpha is in albedo; pivot = feet (bottom-centre of cell)'}
    json.dump(meta,open(f'{out}/frames.json','w'),indent=1)
    return tiles

def main(spec_path):
    spec=json.load(open(spec_path)); out=P(spec['out']); os.makedirs(out+'/layers',exist_ok=True)
    fig=load_figure(spec)
    fig=cutout.upscale(fig,spec.get('upscale',2)) if spec.get('upscale',2)>1 else fig
    mh=spec.get('max_h',1024)
    if fig.height>mh: fig=fig.resize((int(fig.width*mh/fig.height),mh),Image.LANCZOS)
    fig.save(f'{out}/sprite.png',optimize=True)
    D,N,Em,Rim,glow=maps(fig,spec.get('depth_detail',.22))
    D.save(f'{out}/depth.png'); N.save(f'{out}/normal.png'); Em.save(f'{out}/emissive.png'); Rim.save(f'{out}/rim.png')
    layers,(cx,cy,hr,waist)=puppet(fig,glow,spec)
    rig={'size':fig.size,'layers':[]}
    for n,(im,pv) in layers.items():
        bb=im.getchannel('A').getbbox(); im.crop(bb).save(f'{out}/layers/{n}.png',optimize=True)
        rig['layers'].append({'name':n,'file':f'layers/{n}.png','offset':bb[:2],'pivot':[pv[0],pv[1]]})
    rig['draw_order']=['lower','upper','head']; rig['head']={'cx':cx,'cy':cy,'r':hr}; rig['waist_y']=waist
    json.dump(rig,open(f'{out}/rig.json','w'),indent=1)
    tiles=render(spec,fig,D,N,Em,layers,None,out,spec.get('cell_h',256))
    th=fig.copy(); th.thumbnail((256,256)); th.save(f'{out}/thumb.webp',quality=85)
    info={k:spec[k] for k in ('horde','creature','name','height_m') if k in spec}
    info.update(sprite='sprite.png',atlas='frames.json',rig='rig.json',clips=list(CLIPS),
                vfx=spec.get('vfx',{}),source={'concept':spec['concept'],'bbox':spec['bbox']},
                views={v:p for v,p in spec.get('views',{}).items() if os.path.exists(P(p))})
    json.dump(info,open(f'{out}/info.json','w'),indent=1)
    # contact sheet: sprite | depth | normal | emissive | layers | 6 frames
    W=200; ims=[fig,D.convert('RGBA'),N,Em]+[layers[n][0] for n in ('head','upper','lower')]
    picks=[0,10,19,20,28,35]; ims+= [tiles[i][0] for i in picks if i<len(tiles)]
    sheet=Image.new('RGB',(W*len(ims),int(W*1.3)),(38,36,42))
    for i,im in enumerate(ims):
        t=im.convert('RGBA'); t.thumbnail((W-6,int(W*1.3)-6)); sheet.paste(t,(i*W+3,3),t)
    sheet.save(f'{out}/sheet.png'); print('ok',out,fig.size)
if __name__=='__main__': main(sys.argv[1])
