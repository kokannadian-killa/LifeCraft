"""buildings_v2 (New TaskBot GenerateImage sheets, art-drop/modelsheets/buildings_v2/<id>/{front,34,side}.png) -> art/sprites/buildings/<id>_{n,m,w}/
canonical building frames.json (front/34/side/back; back = mirror of front), albedo (readability lift) + normal (from painted luminance) + emissive (amber
window/lamp glow), phone/ at 50%, thumb, manifest entries[buildings/<id>_<w>]. usage: build_bldg_v2.py [id...]"""
import sys,os,json,numpy as np
from PIL import Image,ImageFilter
from scipy import ndimage as nd
from rembg import remove,new_session
sys.path.insert(0,os.path.dirname(__file__)); import readability
ROOT='/workspace/lifecraft'; OUT=f'{ROOT}/art/sprites/buildings'
A_=sys.argv[1:]; SET='buildings_v2'; GS=1.0; ONLY=None
if '--set' in A_: i=A_.index('--set'); SET=A_[i+1]; del A_[i:i+2]
if '--scale' in A_: i=A_.index('--scale'); GS=float(A_[i+1]); del A_[i:i+2]   # game scale on the real sizes (v47 landmarks: 0.5)
if '--variants' in A_: i=A_.index('--variants'); ONLY=A_[i+1].split(','); del A_[i:i+2]
SD=f'{ROOT}/art-drop/modelsheets/{SET}'
S=new_session('isnet-general-use'); CELL=320
SIZE={'collapsed_chapel':(9,13,18),'burned_tavern':(13,10,8),'sagging_watchtower':(5,17,5),'rotted_mill':(12,10,9),'plague_house':(7,10,7)}   # W,H,D metres (medium)
if SET!='buildings_v2':   # sizes from MAPPING.md "h x w x d (m)"
    import re; SIZE={}
    for ln in open(f'{SD}/MAPPING.md'):
        c=[x.strip() for x in ln.split('|')]
        if len(c)>5 and re.match(r'^[a-z_]+$',c[1]) and re.match(r'^[0-9.]+ x [0-9.]+ x [0-9.]+$',c[4]): h,w,d=[float(x) for x in c[4].split(' x ')]; SIZE[c[1]]=(w,h,d)
WID={'n':.86,'m':1.0,'w':1.18};
if ONLY: WID={k:WID[k] for k in ONLY}
# v48 (QA-v47 N1): painted sheets differ per building; set by eye. default left
FACES={(b,'34'):'right' for b in ('collapsed_chapel','collapsed_church','burned_manor','ruined_gatehouse','plague_house','burned_tavern','tithe_barn','gallows_square')}  # v50: bell_tower 34/side = left (v3 sheets: front window on image-left, stair on right); sagging_watchtower 34 = left
XS={'front':1.0,'34':.55,'side':0.0}   # how much of the width change shows in each view
def cut(p):
    im=Image.open(p).convert('RGB'); m=np.asarray(remove(im,session=S,only_mask=True),np.float32)/255
    a=np.asarray(im,np.float32); bg=np.median(np.concatenate([a[:40,:40],a[:40,-40:],a[-40:,:40],a[-40:,-40:]]).reshape(-1,3),0)
    dif=nd.gaussian_filter((np.abs(a-bg).sum(2)>34).astype(np.float32),1.2)   # flat-grey sheets: bg difference keeps what rembg drops (mill body)
    m=np.maximum(m,np.clip(dif*1.6-.3,0,1))
    m=nd.binary_fill_holes(m>.5)*1.0*np.clip(m*1.3,0,1)+0; lab,n=nd.label(m>.5)
    if n>1: sz=nd.sum(m>.5,lab,range(1,n+1)); keep=np.isin(lab,1+np.where(sz>=sz.max()*.02)[0]); m=m*nd.binary_dilation(keep,iterations=3)
    return np.asarray(im,np.float32),m
def view(rgb,m,xs):
    ys,xs_=np.where(m>.5); y0,y1,x0,x1=ys.min(),ys.max()+1,xs_.min(),xs_.max()+1
    rgba=np.dstack([rgb,m*255])[y0:y1,x0:x1]; im=Image.fromarray(rgba.clip(0,255).astype(np.uint8),'RGBA')
    if xs!=1: im=im.resize((max(1,round(im.width*xs)),im.height),Image.LANCZOS)
    s=min((CELL-12)/im.height,(CELL-12)/im.width); im=im.resize((max(1,round(im.width*s)),max(1,round(im.height*s))),Image.LANCZOS)
    can=Image.new('RGBA',(CELL,CELL)); ox=(CELL-im.width)//2; oy=CELL-6-im.height; can.paste(im,(ox,oy)); return np.asarray(can).astype(np.float32),im.height,oy+im.height
def maps(a):
    A=a[...,3]/255; rgb=a[...,:3]
    for r0,db,lc in ((135,65,12),(115,50,8),(100,38,5)):   # v46 (QA M8): relax until every view finds its lit windows/embers
        warm=(rgb[...,0]>r0)&(rgb[...,0]-rgb[...,2]>db)&(rgb[...,1]>50)&(rgb[...,0]>nd.uniform_filter(rgb[...,0],15)+lc)&(A>.5)
        if warm.sum()>=max(12,A.sum()*.0008): break
    w=nd.gaussian_filter(warm.astype(np.float32),1.2); w=np.clip(w*2.2,0,1)
    if w.max()>0: w=np.clip(w/w.max(),0,1)   # peak glow 1.0 in every view (no pop on rotation)
    em=np.zeros_like(a); em[...,:3]=np.array([255,160,62])*w[...,None]; em[...,3]=a[...,3]
    halo=np.clip(nd.gaussian_filter(w,6)*1.4,0,1)*.7; em[...,:3]=np.maximum(em[...,:3],np.array([230,120,40])*halo[...,None]*A[...,None])   # soft spill
    lit=readability.apply(a.astype(np.uint8).copy(),{'rim':.12,'mid_lift':9.0}).astype(np.float32)
    lit[...,:3]=lit[...,:3]*(1-w[...,None]*.5)+np.array([255,190,110])*w[...,None]*.5   # warm glass in the albedo too
    L=nd.gaussian_filter(rgb.mean(2)/255,1.5)*A; gy,gx=np.gradient(L); k=6.0
    n=np.dstack([-gx*k,gy*k,np.ones_like(L)]); n/=np.linalg.norm(n,axis=2,keepdims=True)
    nm=np.dstack([(n*.5+.5)*255,a[...,3]]); return lit,nm,em
def save(arr,p,q): Image.fromarray(arr.clip(0,255).astype(np.uint8),'RGBA').save(p,quality=q,method=6)
M=json.load(open(f'{ROOT}/art/sprites/manifest.json')); E=M.setdefault('entries',{})
def sheet_path(b,v):
    for tag in ('_v3','_v2',''):
        pth=f'{SD}/{b}/{v}{tag}.png'
        if os.path.exists(pth): return pth
    raise FileNotFoundError(f'{SD}/{b}/{v}*.png')
for b in (A_ or list(SIZE)):
    src={v:cut(sheet_path(b,v)) for v in ('front','34','side')}   # *_v3 > *_v2 > base
    W0,H,D=SIZE[b]
    for wk,ws in WID.items():
        nm=f'{b}_{wk}'; o=f'{OUT}/{nm}'; os.makedirs(o,exist_ok=True); views={}; kb=pkb=0; mpp=None
        for v,(rgb,m) in src.items():
            a,fh,base=view(rgb,m,1+(ws-1)*XS[v]); lit,nmap,em=maps(a); d=f'{o}/views/{v}'; os.makedirs(f'{d}/phone',exist_ok=True)
            px=H/fh; mpp=mpp or px
            for k,arr,q in (('albedo',lit,82),('normal',nmap,60),('emissive',em,60)):
                save(arr,f'{d}/atlas_{k}.webp',q); kb+=os.path.getsize(f'{d}/atlas_{k}.webp')/1024
                ph=Image.fromarray(arr.clip(0,255).astype(np.uint8),'RGBA').resize((CELL//2,CELL//2),Image.LANCZOS); ph.save(f'{d}/phone/atlas_{k}.webp',quality=q,method=6); pkb+=os.path.getsize(f'{d}/phone/atlas_{k}.webp')/1024
            Image.fromarray(lit.clip(0,255).astype(np.uint8),'RGBA').resize((96,96),Image.LANCZOS).save(f'{d}/thumb.webp',quality=70)
            vf={'clips':{'idle':{'start':0,'count':1,'fps':1,'loop':True}},'cell':[CELL,CELL],'cols':1,'rows':1,'atlas':[CELL,CELL],'pivot_px':[CELL/2,float(base)],
                'maps':{'albedo':'atlas_albedo.webp','normal':'atlas_normal.webp','emissive':'atlas_emissive.webp'},'view':v,'m_per_px':px,'painted':True,
                'faces':FACES.get((b,v),'left'),'notes':f'painted concept sheet (GenerateImage, New TaskBot {SET}), rembg isnet cutout, readability lift; normal from painted luminance (camera space); amber glow in emissive'}
            json.dump(vf,open(f'{d}/frames.json','w'),indent=1)
            ph=dict(vf,cell=[CELL//2,CELL//2],atlas=[CELL//2,CELL//2],pivot_px=[CELL/4,base/2],m_per_px=px*2); json.dump(ph,open(f'{d}/phone/frames.json','w'),indent=1)
            views[v]={'dir':f'views/{v}/','cell':[CELL,CELL],'mirror_of':None}
        views['back']={'dir':'views/front/','cell':[CELL,CELL],'mirror_of':'front'}
        def artw(v):   # opaque art width in metres (QA M7: size_m must match what the runtime draws)
            al=np.asarray(Image.open(f'{o}/views/{v}/atlas_albedo.webp'))[...,3]>128; xs=np.nonzero(al.any(0))[0]; fv=json.load(open(f'{o}/views/{v}/frames.json')); return round((xs.max()+1-xs.min())*fv['m_per_px'],2)
        fr=json.load(open(f'{o}/views/front/frames.json'))
        Hg=round(H*GS,2); real=[round(W0*ws,2),H,D]; sm=[artw('front'),Hg,artw('side')]
        if GS!=1:   # m_per_px scaled to the game size
            for v in src:
                for pth in (f'{o}/views/{v}/frames.json',f'{o}/views/{v}/phone/frames.json'):
                    fv=json.load(open(pth)); fv['m_per_px']*=GS; json.dump(fv,open(pth,'w'),indent=1)
            sm=[artw('front'),Hg,artw('side')]
        fr=json.load(open(f'{o}/views/front/frames.json'))
        top=dict(fr,maps={k:f'views/front/{f}' for k,f in fr['maps'].items()},views=views,kind=b,variant=wk,size_m=sm,height_m=Hg,faces=FACES.get((b,'34'),'left'),
                 faces_note='per-view: views/<v>/frames.json "faces" = image side the front facade turns to in that painted view (v48/v50: checked by eye per sheet); root = the 34 value',size_note='size_m = opaque art width (front) x height x opaque art width (side), in game metres',
                 real_size_m=real,game_scale=GS,
                 pivot_note='pivot_px = base centre (world origin) in each view',view_rule='front |a|<=30, 34 30-70 (mirror x for the other side), side 70-110 (mirror x), back >110 (mirror of front: no back sheet)',
                 phone={'note':'views/<v>/phone/ = 50% atlases, same frames.json fields'},source=f'art-drop/modelsheets/{SET}/{b}/')
        json.dump(top,open(f'{o}/frames.json','w'),indent=1)
        Image.open(f'{o}/views/34/thumb.webp').save(f'{o}/thumb.webp')
        E[f'buildings/{nm}']={'category':'buildings','name':nm,'dir':f'buildings/{nm}/','frames':'frames.json','clips':['idle'],'additive':False,'views':['front','34','side','back'],
            'size_m':top['size_m'],'height_m':Hg,'real_size_m':real,'kb':round(kb,1),'phone_kb':round(pkb,1),'thumb':'thumb.webp','style':f'painted 2.5D (concept sheet, {SET})','kind':b}
        print(nm,'kb',round(kb,1),'phone',round(pkb,1))
json.dump(M,open(f'{ROOT}/art/sprites/manifest.json','w'),indent=1)
