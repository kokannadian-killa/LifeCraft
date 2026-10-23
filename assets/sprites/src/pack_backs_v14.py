"""Artbot2 v14 (= pack_backs_v13 + per-name source override, args name or name=path):
Artbot2 v13: pack New TaskBot's real building back views (art-drop/building-backs/<name>_back.png, 384x384 RGBA fitted to the
back render) into buildings/<name>/views/back/, replacing the mirrored front. Same treatment as the old derived back: x0.88 darkening
(away side), relief normals with sign (-1,1), black emissive, readability pass as in pack_ab2.py, albedo webp q80, phone 50%.
pivot_px / m_per_px / cell are kept from the existing back frames.json. usage: pack_backs_v13.py [name ...] (default: all 24)"""
import sys,os,json,glob,numpy as np
from PIL import Image
from scipy import ndimage
sys.path.insert(0,'/workspace/lifecraft/art/template2d'); sys.path.insert(0,os.path.dirname(__file__))
import readability
SP='/workspace/lifecraft/web-artbot2/assets/sprites'; SRC='/workspace/lifecraft/art-drop/building-backs'
def relief(rgba,sign):   # = paintover_v11.relief
    a=np.asarray(rgba).astype(float); L=(a[...,:3]@[.3,.59,.11])/255; L=ndimage.gaussian_filter(L,.8); al=a[...,3]/255
    dx=ndimage.sobel(L,1); dy=ndimage.sobel(L,0); k=2.2; n=np.dstack([-dx*k*sign[0],dy*k*sign[1],np.ones_like(L)]); n/=np.linalg.norm(n,axis=2,keepdims=True)
    enc=((n*.5+.5)*255); enc[al<.05]=(128,128,255); return Image.fromarray(enc.clip(0,255).astype(np.uint8),'RGB')
args=sys.argv[1:] or sorted(os.path.basename(f)[:-9] for f in glob.glob(f'{SRC}/*_back.png'))
PATH={a.split('=',1)[0]:(a.split('=',1)[1] if '=' in a else f'{SRC}/{a}_back.png') for a in args}; names=list(PATH)
man=json.load(open(f'{SP}/manifest.json')); out={}
for n in names:
    vd=f'{SP}/buildings/{n}/views/back'; m=json.load(open(f'{vd}/frames.json')); assert m.get('author')=='Artbot2',n
    im=Image.open(PATH[n]).convert('RGBA'); assert im.size==tuple(m['cell']),(n,im.size,m['cell'])
    a=np.asarray(im).astype(float)*[.88,.88,.9,1]; al=Image.fromarray(a.clip(0,255).astype(np.uint8),'RGBA')
    nr=relief(al,(-1,1)); em=Image.new('RGB',im.size,(0,0,0))
    alb=Image.fromarray(readability.apply(np.asarray(al),{'mid_lift':6.0,'rim':.12,'bone_boost':0.0}))
    q={'albedo':80,'normal':55,'emissive':45}
    for k,x in (('albedo',alb),('normal',nr),('emissive',em)):
        f=m['maps'][k]; x.save(f'{vd}/{f}',quality=q[k],method=6,**({'alpha_quality':60} if k=='albedo' else {}))
        x.resize((x.width//2,x.height//2),Image.LANCZOS).save(f'{vd}/phone/{f}',quality=max(q[k]-10,40),method=6)
    src='v14 real back view: '+os.path.relpath(PATH[n],'/workspace/lifecraft')+' (GenerateImage paint-over of the Blender back render, fitted to it), packed by Artbot2'
    for f in (f'{vd}/frames.json',f'{vd}/phone/frames.json'):
        j=json.load(open(f)); j['source']=src; json.dump(j,open(f,'w'),indent=1)
    d=f'{SP}/buildings/{n}'; kb=sum(os.path.getsize(p) for p in glob.glob(f'{d}/views/*/*.webp'))/1024; pk=sum(os.path.getsize(p) for p in glob.glob(f'{d}/views/*/phone/*.webp'))/1024
    e=man['entries'].get(f'buildings/{n}')
    if e: e['kb']=round(kb,1); e['phone_kb']=round(pk,1); e['back_note']='views/back = real painted back (v14: '+os.path.basename(PATH[n])+'), not the mirrored front'
    out[n]=(round(kb,1),round(pk,1))
json.dump(man,open(f'{SP}/manifest.json','w'),indent=1); print(json.dumps(out))
