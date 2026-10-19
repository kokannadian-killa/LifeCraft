"""clutter set (New TaskBot GenerateImage sheets, art-drop/modelsheets/clutter/<id>/{front,34}.png, MAPPING.md) -> art/sprites/props/clutter_<id>/
canonical frames.json: front + 34 painted; side = 34 mirrored-x, back = front mirrored-x (no sheets for those; low ground clutter).
Front and 34 share one scale and the common sheet baseline y=708 (MAPPING: 1340 px character = 1.8 m); m_per_px from MAPPING real h / sheet h.
albedo (readability lift) + normal (painted luminance) + emissive (ember/candle accent), phone/ at 50%, thumb, manifest entries[props/clutter_<id>].
beam_pile_b 34 = flagged mirror placeholder (accepted: low pile; flagged in frames.json + manifest). *_v2.png sheets win when present. usage: build_clutter.py [id...]"""
import sys,os,json,re,numpy as np
from PIL import Image
from scipy import ndimage as nd
from rembg import remove,new_session
sys.path.insert(0,os.path.dirname(__file__)); import readability
ROOT='/workspace/lifecraft'; SD=f'{ROOT}/art-drop/modelsheets/clutter'; OUT=f'{ROOT}/art/sprites/props'
S=new_session('isnet-general-use'); BASE=708
def cut(p):
    im=Image.open(p).convert('RGB'); m=np.asarray(remove(im,session=S,only_mask=True),np.float32)/255
    a=np.asarray(im,np.float32); bg=np.median(np.concatenate([a[:40,:40],a[:40,-40:],a[-40:,:40],a[-40:,-40:]]).reshape(-1,3),0)
    dif=nd.gaussian_filter((np.abs(a-bg).sum(2)>34).astype(np.float32),1.2)   # flat-grey sheets: bg difference keeps what rembg drops (mill body)
    m=np.maximum(m,np.clip(dif*1.6-.3,0,1))
    m=nd.binary_fill_holes(m>.5)*1.0*np.clip(m*1.3,0,1)+0; lab,n=nd.label(m>.5)
    if n>1: sz=nd.sum(m>.5,lab,range(1,n+1)); keep=np.isin(lab,1+np.where(sz>=sz.max()*.004)[0]); m=m*nd.binary_dilation(keep,iterations=3)
    return np.asarray(im,np.float32),m
def view(rgb,m,xs):
    ys,xs_=np.where(m>.5); y0,y1,x0,x1=ys.min(),ys.max()+1,xs_.min(),xs_.max()+1
    rgba=np.dstack([rgb,m*255])[y0:y1,x0:x1]; im=Image.fromarray(rgba.clip(0,255).astype(np.uint8),'RGBA')
    if xs!=1: im=im.resize((max(1,round(im.width*xs)),im.height),Image.LANCZOS)
    s=min((CELL-12)/im.height,(CELL-12)/im.width); im=im.resize((max(1,round(im.width*s)),max(1,round(im.height*s))),Image.LANCZOS)
    can=Image.new('RGBA',(CELL,CELL)); ox=(CELL-im.width)//2; oy=CELL-6-im.height; can.paste(im,(ox,oy)); return np.asarray(can).astype(np.float32),im.height,oy+im.height
def maps(a):
    A=a[...,3]/255; rgb=a[...,:3]
    warm=(rgb[...,0]>135)&(rgb[...,0]-rgb[...,2]>65)&(rgb[...,1]>60)&(rgb[...,0]>nd.uniform_filter(rgb[...,0],9)+12)&(A>.5)
    w=nd.gaussian_filter(warm.astype(np.float32),1.0); w=np.clip(w*2.2,0,1)
    em=np.zeros_like(a); em[...,:3]=np.array([255,150,55])*w[...,None]; em[...,3]=a[...,3]
    halo=np.clip(nd.gaussian_filter(w,4)*1.4,0,1)*.6; em[...,:3]=np.maximum(em[...,:3],np.array([230,110,35])*halo[...,None]*A[...,None])
    lit=readability.apply(a.astype(np.uint8).copy(),{'rim':.12,'mid_lift':9.0}).astype(np.float32)
    L=nd.gaussian_filter(rgb.mean(2)/255,1.2)*A; gy,gx=np.gradient(L); k=6.0
    n=np.dstack([-gx*k,gy*k,np.ones_like(L)]); n/=np.linalg.norm(n,axis=2,keepdims=True)
    return lit,np.dstack([(n*.5+.5)*255,a[...,3]]),em
def save(arr,p,q): Image.fromarray(arr.clip(0,255).astype(np.uint8),'RGBA').save(p,quality=q,method=6)
MAP={}
for ln in open(f'{SD}/MAPPING.md'):
    c=[x.strip() for x in ln.split('|')]
    if len(c)>10 and re.match(r'^[a-z_]+$',c[1] or '-') and c[1]!='id': MAP[c[1]]={'design':c[2],'warm':c[3],'h':float(c[4]),'sheet_h':float(c[5]),'v34':c[8],'notes':c[9]}
M=json.load(open(f'{ROOT}/art/sprites/manifest.json')); E=M.setdefault('entries',{})
for b in (sys.argv[1:] or list(MAP)):
    info=MAP[b]; mpp_sheet=info['h']/info['sheet_h']; flagged='FLAGGED' in info['notes']; mirror34='MIRROR' in info['v34']
    src={v:cut(f'{SD}/{b}/{v}_v2.png' if os.path.exists(f'{SD}/{b}/{v}_v2.png') else f'{SD}/{b}/{v}.png') for v in ('front','34')}   # prefer TaskBot's _v2 fixes
    bb={}
    for v,(rgb,m) in src.items():
        ys,xs=np.where(m>.5); bb[v]=(ys.min(),min(ys.max()+1,BASE+8),xs.min(),xs.max()+1)
    hmax=max(BASE-y0 for y0,_,_,_ in bb.values()); wmax=max(x1-x0 for _,_,x0,x1 in bb.values())
    CELL=768 if info['h']>=2 else 512
    s=min((CELL-14)/hmax,(CELL-10)/wmax,1.0)   # one scale for both views (shared sheet scale)
    nm=f'clutter_{b}'; o=f'{OUT}/{nm}'; os.makedirs(o,exist_ok=True); views={}; kb=pkb=0
    for v,(rgb,m) in src.items():
        y0,y1,x0,x1=bb[v]; cx=(x0+x1)/2
        rgba=np.dstack([rgb,m*255])[y0:y1,x0:x1]; im=Image.fromarray(rgba.clip(0,255).astype(np.uint8),'RGBA')
        im=im.resize((max(1,round(im.width*s)),max(1,round(im.height*s))),Image.LANCZOS)
        can=Image.new('RGBA',(CELL,CELL)); base=CELL-6; oy=round(base-(BASE-y0)*s); ox=round(CELL/2-(cx-x0)*s); can.paste(im,(ox,oy),im)
        a=np.asarray(can).astype(np.float32); lit,nmap,em=maps(a); d=f'{o}/views/{v}'; os.makedirs(f'{d}/phone',exist_ok=True); px=mpp_sheet/s
        for k,arr,q in (('albedo',lit,84),('normal',nmap,60),('emissive',em,60)):
            save(arr,f'{d}/atlas_{k}.webp',q); kb+=os.path.getsize(f'{d}/atlas_{k}.webp')/1024
            Image.fromarray(arr.clip(0,255).astype(np.uint8),'RGBA').resize((CELL//2,CELL//2),Image.LANCZOS).save(f'{d}/phone/atlas_{k}.webp',quality=q,method=6); pkb+=os.path.getsize(f'{d}/phone/atlas_{k}.webp')/1024
        Image.fromarray(lit.clip(0,255).astype(np.uint8),'RGBA').resize((96,96),Image.LANCZOS).save(f'{d}/thumb.webp',quality=70)
        note='painted concept sheet (GenerateImage, New TaskBot clutter set), rembg isnet + bg-difference cutout, readability lift; normal from painted luminance; warm accent in emissive'
        if v=='34' and mirror34: note+='; 34 = MIRROR of the front'+(' (flagged placeholder, accepted for this low pile; replace if a real 3/4 ever lands)' if flagged else ' (low/flat prop)')
        vf={'clips':{'idle':{'start':0,'count':1,'fps':1,'loop':True}},'cell':[CELL,CELL],'cols':1,'rows':1,'atlas':[CELL,CELL],'pivot_px':[CELL/2,float(base)],
            'maps':{'albedo':'atlas_albedo.webp','normal':'atlas_normal.webp','emissive':'atlas_emissive.webp'},'view':v,'m_per_px':px,'painted':True,'notes':note}
        if v=='34' and flagged: vf['placeholder']=True
        json.dump(vf,open(f'{d}/frames.json','w'),indent=1)
        json.dump(dict(vf,cell=[CELL//2,CELL//2],atlas=[CELL//2,CELL//2],pivot_px=[CELL/4,base/2],m_per_px=px*2),open(f'{d}/phone/frames.json','w'),indent=1)
        views[v]={'dir':f'views/{v}/','cell':[CELL,CELL],'mirror_of':None}
    views['side']={'dir':'views/34/','cell':[CELL,CELL],'mirror_of':'34'}; views['back']={'dir':'views/front/','cell':[CELL,CELL],'mirror_of':'front'}
    views={k:views[k] for k in ('front','34','side','back')}
    W=round(wmax*mpp_sheet,2); fr=json.load(open(f'{o}/views/front/frames.json'))
    top=dict(fr,maps={k:f'views/front/{f}' for k,f in fr['maps'].items()},views=views,kind='clutter',size_m=[W,info['h'],round(W*.8,2)],height_m=info['h'],
             pivot_note='pivot_px = base centre (world origin, common sheet baseline y=708) in each view',
             view_rule='front |a|<=30, 34 30-70 (mirror x for the other side), side 70-110 = 34 mirrored-x (no side sheet), back >110 = front mirrored-x (no back sheet)',
             phone={'note':'views/<v>/phone/ = 50% atlases, same frames.json fields'},source=f'art-drop/modelsheets/clutter/{b}/',design=info['design'])
    if flagged: top['flag']='34 is a mirror placeholder of the front (TaskBot gen tries failed); accepted for this low pile, replace if a real 3/4 lands'
    json.dump(top,open(f'{o}/frames.json','w'),indent=1)
    Image.open(f'{o}/views/34/thumb.webp').save(f'{o}/thumb.webp')
    e={'category':'props','name':nm,'dir':f'props/{nm}/','frames':'frames.json','clips':['idle'],'additive':False,'views':['front','34','side','back'],
       'size_m':top['size_m'],'height_m':info['h'],'kb':round(kb,1),'phone_kb':round(pkb,1),'thumb':'thumb.webp','style':'painted 2.5D (concept sheet, clutter set)','kind':'clutter','author':'ArtBot'}
    if flagged: e['flag']=top['flag']
    E[f'props/{nm}']=e; print(nm,'cell',CELL,'scale',round(s,3),'kb',round(kb,1),'phone',round(pkb,1),'flag' if flagged else '')
json.dump(M,open(f'{ROOT}/art/sprites/manifest.json','w'),indent=1)
