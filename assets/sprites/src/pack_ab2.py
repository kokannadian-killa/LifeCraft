"""Artbot2 packer (fork of paint25d.py): paint pass + grime, webp per view, 50% phone, entry in <worktree>/assets/sprites/manifest.json. usage: pack_ab2.py <render_dir> <category> <name>"""
import sys,os,json,shutil,numpy as np
from PIL import Image
sys.path.insert(0,'/workspace/lifecraft/art/template2d'); sys.path.insert(0,os.path.dirname(__file__))
import readability
from paint25d_k import kuwahara
SP='/workspace/lifecraft/web-artbot2/assets/sprites'
src,cat,name=sys.argv[1:4]; dst=f'{SP}/{cat}/{name}'
assert not os.path.exists(dst) or json.load(open(f'{dst}/frames.json')).get('author')=='Artbot2', 'refusing to overwrite '+dst
root=json.load(open(f'{src}/frames.json')); views=list(root.get('views') or {'front':0}); kb=pk=0
for v in views:
    vs=f'{src}/views/{v}'; vd=f'{dst}/views/{v}'; os.makedirs(vd+'/phone',exist_ok=True); m=json.load(open(f'{vs}/frames.json'))
    a=np.asarray(Image.open(f'{vs}/_png/atlas_albedo.png').convert('RGBA')).astype(float); rgb=a[...,:3]
    if not os.environ.get('AB2_NOPAINT'): rgb=rgb*.45+kuwahara(rgb,2)*.55   # lighter paint than ArtBot: user asked more realistic (skipped for v11 painted-over sheets)
    o=readability.apply(np.dstack([rgb,a[...,3]]).clip(0,255).astype(np.uint8),{'mid_lift':6.0,'rim':.12,'bone_boost':0.0})
    ims={'albedo':Image.fromarray(o),'normal':Image.open(f'{vs}/_png/atlas_normal.png').convert('RGB'),'emissive':Image.open(f'{vs}/_png/atlas_emissive.png').convert('RGB')}
    q={'albedo':int(os.environ.get('AB2_QA','72')),'normal':55,'emissive':45}  # v12: AB2_QA=80 for painted-over buildings
    for k,im in ims.items():
        f=m['maps'][k]; im.save(f'{vd}/{f}',quality=q[k],method=6,**({'alpha_quality':60} if k=='albedo' else {}))
        im.resize((im.width//2,im.height//2),Image.LANCZOS).save(f'{vd}/phone/{f}',quality=max(q[k]-10,40),method=6)
        kb+=os.path.getsize(f'{vd}/{f}')/1024; pk+=os.path.getsize(f'{vd}/phone/{f}')/1024
    m.update(painted=True,author='Artbot2'); json.dump(m,open(f'{vd}/frames.json','w'),indent=1)
    m2=dict(m); m2['cell']=[c//2 for c in m['cell']]; m2['atlas']=[c//2 for c in m['atlas']]; m2['pivot_px']=[p/2 for p in m['pivot_px']]; m2['m_per_px']=m['m_per_px']*2
    json.dump(m2,open(f'{vd}/phone/frames.json','w'),indent=1)
    if v==views[0]:
        cw,ch=m['cell']; ims['albedo'].crop((0,0,cw,ch)).save(f'{dst}/thumb.webp',quality=80)
root['maps']={k:f'views/{views[0]}/'+f for k,f in root['maps'].items()}
root['views']={v:{'dir':f'views/{v}/','cell':json.load(open(f'{dst}/views/{v}/frames.json'))['cell'],'mirror_of':None} for v in views}
m0=json.load(open(f'{dst}/views/{views[0]}/frames.json')); cell_h_m=round(m0['cell'][1]*m0['m_per_px'],3); root['object_height_m']=root.get('height_m'); root['height_m']=cell_h_m; root.update(author='Artbot2',phone={'note':'views/<v>/phone/ = 50% atlases'})
json.dump(root,open(f'{dst}/frames.json','w'),indent=1)
print(json.dumps({'key':f'{cat}/{name}','category':cat,'name':name,'dir':f'{cat}/{name}/','frames':'frames.json','clips':list(root['clips']),'additive':False,'views':views,'size_m':root.get('size_m'),'height_m':root.get('height_m'),'object_height_m':root.get('object_height_m'),'height_note':'height_m = full cell height in metres (sprites25d.js scales the whole cell to height_m)','kb':round(kb,1),'phone_kb':round(pk,1),'thumb':'thumb.webp','style':'2.5D pre-rendered, realistic-decrepit (Artbot2)','author':'Artbot2'}))
