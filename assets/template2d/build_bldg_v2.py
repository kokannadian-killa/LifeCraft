"""buildings_v2 (New TaskBot GenerateImage sheets, art-drop/modelsheets/buildings_v2/<id>/{front,34,side}.png) -> art/sprites/buildings/<id>_{n,m,w}/
canonical building frames.json (front/34/side/back; back = mirror of front), albedo (readability lift) + normal (from painted luminance) + emissive (amber
window/lamp glow), phone/ at 50%, thumb, manifest entries[buildings/<id>_<w>]. usage: build_bldg_v2.py [id...]"""
import sys,os,json,numpy as np
from PIL import Image,ImageFilter
from scipy import ndimage as nd
from rembg import remove,new_session
sys.path.insert(0,os.path.dirname(__file__)); import readability
ROOT='/workspace/lifecraft'; SD=f'{ROOT}/art-drop/modelsheets/buildings_v2'; OUT=f'{ROOT}/art/sprites/buildings'
S=new_session('isnet-general-use'); CELL=320
SIZE={'collapsed_chapel':(9,13,18),'burned_tavern':(13,10,8),'sagging_watchtower':(5,17,5),'rotted_mill':(12,10,9),'plague_house':(7,10,7)}   # W,H,D metres (medium)
WID={'n':.86,'m':1.0,'w':1.18}; XS={'front':1.0,'34':.55,'side':0.0}   # how much of the width change shows in each view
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
    warm=(rgb[...,0]>135)&(rgb[...,0]-rgb[...,2]>65)&(rgb[...,1]>60)&(rgb[...,0]>nd.uniform_filter(rgb[...,0],15)+12)&(A>.5)
    w=nd.gaussian_filter(warm.astype(np.float32),1.2); w=np.clip(w*2.2,0,1)
    em=np.zeros_like(a); em[...,:3]=np.array([255,160,62])*w[...,None]; em[...,3]=a[...,3]
    halo=np.clip(nd.gaussian_filter(w,6)*1.4,0,1)*.7; em[...,:3]=np.maximum(em[...,:3],np.array([230,120,40])*halo[...,None]*A[...,None])   # soft spill
    lit=readability.apply(a.astype(np.uint8).copy(),{'rim':.12,'mid_lift':9.0}).astype(np.float32)
    lit[...,:3]=lit[...,:3]*(1-w[...,None]*.5)+np.array([255,190,110])*w[...,None]*.5   # warm glass in the albedo too
    L=nd.gaussian_filter(rgb.mean(2)/255,1.5)*A; gy,gx=np.gradient(L); k=6.0
    n=np.dstack([-gx*k,gy*k,np.ones_like(L)]); n/=np.linalg.norm(n,axis=2,keepdims=True)
    nm=np.dstack([(n*.5+.5)*255,a[...,3]]); return lit,nm,em
def save(arr,p,q): Image.fromarray(arr.clip(0,255).astype(np.uint8),'RGBA').save(p,quality=q,method=6)
M=json.load(open(f'{ROOT}/art/sprites/manifest.json')); E=M.setdefault('entries',{})
for b in (sys.argv[1:] or list(SIZE)):
    src={v:cut(f'{SD}/{b}/{v}.png') for v in ('front','34','side')}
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
                'notes':'painted concept sheet (GenerateImage, New TaskBot buildings_v2), rembg isnet cutout, readability lift; normal from painted luminance (camera space); amber glow in emissive'}
            json.dump(vf,open(f'{d}/frames.json','w'),indent=1)
            ph=dict(vf,cell=[CELL//2,CELL//2],atlas=[CELL//2,CELL//2],pivot_px=[CELL/4,base/2],m_per_px=px*2); json.dump(ph,open(f'{d}/phone/frames.json','w'),indent=1)
            views[v]={'dir':f'views/{v}/','cell':[CELL,CELL],'mirror_of':None}
        views['back']={'dir':'views/front/','cell':[CELL,CELL],'mirror_of':'front'}
        fr=json.load(open(f'{o}/views/front/frames.json'))
        top=dict(fr,maps={k:f'views/front/{f}' for k,f in fr['maps'].items()},views=views,kind=b,variant=wk,size_m=[round(W0*ws,2),H,D],height_m=H,
                 pivot_note='pivot_px = base centre (world origin) in each view',view_rule='front |a|<=30, 34 30-70 (mirror x for the other side), side 70-110 (mirror x), back >110 (mirror of front: no back sheet)',
                 phone={'note':'views/<v>/phone/ = 50% atlases, same frames.json fields'},source=f'art-drop/modelsheets/buildings_v2/{b}/')
        json.dump(top,open(f'{o}/frames.json','w'),indent=1)
        Image.open(f'{o}/views/34/thumb.webp').save(f'{o}/thumb.webp')
        E[f'buildings/{nm}']={'category':'buildings','name':nm,'dir':f'buildings/{nm}/','frames':'frames.json','clips':['idle'],'additive':False,'views':['front','34','side','back'],
            'size_m':top['size_m'],'height_m':H,'kb':round(kb,1),'phone_kb':round(pkb,1),'thumb':'thumb.webp','style':'painted 2.5D (concept sheet, buildings_v2)','kind':b}
        print(nm,'kb',round(kb,1),'phone',round(pkb,1))
json.dump(M,open(f'{ROOT}/art/sprites/manifest.json','w'),indent=1)
