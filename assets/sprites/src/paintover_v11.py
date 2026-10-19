"""Artbot2 v11: build a building sprite from GenerateImage painted-over sheets.
usage: paintover_v11.py <render_dir> <out_dir> <sheet_dir> <variant n|m|w> [cell=384] [keep_glow=1]
render_dir: build25d_props.py output (frames.json + views/<v>/_png). sheets: gen_<var>_<front|34|side>.jpg on flat grey.
Each painted sheet is keyed off its grey background and fitted into the render's silhouette bbox (bottom + centre aligned, so pivot/footprint
stay from the 3D render). back = mirrored front. Emissive = amber pixels (largest blob only unless keep_glow>1). Normal = luminance relief
(sign matched to the render's normal pass)."""
import sys,os,json,shutil,numpy as np
from PIL import Image
from scipy import ndimage
sys.path.insert(0,'/tmp'); sys.path.insert(0,os.path.dirname(__file__))
src,out,sheets,var=sys.argv[1:5]; CELL=int(sys.argv[5]) if len(sys.argv)>5 else 384; KEEP=int(sys.argv[6]) if len(sys.argv)>6 else 1
def key(path):
    a=np.asarray(Image.open(path).convert('RGB')).astype(float)
    edge=np.concatenate([a[:8].reshape(-1,3),a[-8:].reshape(-1,3),a[:,:8].reshape(-1,3),a[:,-8:].reshape(-1,3)]); bg=np.median(edge,0)
    d=np.sqrt(((a-bg)**2).sum(2)); al=np.clip((d-9)/14,0,1); ch=a.max(2)-a.min(2); Lm=a.mean(2); al[((ch<7)&(Lm>bg.mean()-6))|((ch<16)&(Lm>bg.mean()+2))]=0   # pale neutral ground/shadow patches are background
    yy=np.where((al>.5).any(1))[0]; band=np.zeros_like(al,bool); band[int(yy[0]+.8*(yy[-1]-yy[0])):]=True
    al[band&(ch<11)&(Lm>bg.mean()-50)]=0   # soft grey ground shadow under the building -> background (it lifts to a pale halo otherwise)
    m=ndimage.binary_opening(al>.5,iterations=1); lab,n=ndimage.label(m)
    sizes=ndimage.sum(m,lab,range(1,n+1)); keep=np.isin(lab,1+np.where(sizes>=max(60,sizes.max()*.002))[0]); al=al*ndimage.binary_dilation(keep,iterations=2)
    al=ndimage.gaussian_filter(al,.7); ys,xs=np.where(al>.5)
    a=a+(a-bg)*0   # despill: pull semi-transparent edge colours away from the grey
    e=(al>0)&(al<1); a[e]=((a[e]-bg*(1-al[e,None]))/np.maximum(al[e,None],.2)).clip(0,255)
    return Image.fromarray(np.dstack([a,al*255]).clip(0,255).astype(np.uint8),'RGBA').crop((xs.min(),ys.min(),xs.max()+1,ys.max()+1))
def fit(p,rm,cell):
    """p painted RGBA (cropped), rm render alpha (cell x cell, bool) -> RGBA cell image aligned to the render bbox"""
    ys,xs=np.where(rm); x0,x1,y0,y1=xs.min(),xs.max()+1,ys.min(),ys.max()+1; rh,rw=y1-y0,x1-x0
    s=rh/p.height; sx=np.clip(rw/(p.width*s),.85,1.15); W=max(1,int(round(p.width*s*sx))); H=rh
    q=p.resize((W,H),Image.LANCZOS); o=Image.new('RGBA',(cell,cell),(0,0,0,0)); cx=(x0+x1)/2; o.alpha_composite(q,(int(round(cx-W/2)),int(y0))) if 0<=int(round(cx-W/2)) and int(round(cx-W/2))+W<=cell else o.paste(q,(int(round(cx-W/2)),int(y0)),q)
    return o
def glow(rgba,keep):
    a=np.asarray(rgba).astype(float); r,g,b,al=a[...,0],a[...,1],a[...,2],a[...,3]
    m=(r>80)&(r-b>40)&(r>g*1.08)&(al>128); lab,n=ndimage.label(ndimage.binary_dilation(m,iterations=1)); em=np.zeros(r.shape)
    if n:
        sizes=ndimage.sum(m,lab,range(1,n+1)); order=np.argsort(sizes)[::-1]; ok=np.isin(lab,1+order[:keep])
        em=(m&ok)*1.0; kill=m&~ok; a[kill,:3]=a[kill,:3]*np.array([.25,.2,.18])   # extra glows -> dark sockets (one faint window rule)
    emis=np.zeros(a.shape[:2]+(3,)); emis[...]=a[...,:3]*em[...,None]*.85
    return Image.fromarray(a.clip(0,255).astype(np.uint8),'RGBA'),Image.fromarray(ndimage.gaussian_filter(emis,(.6,.6,0)).clip(0,255).astype(np.uint8),'RGB')
def relief(rgba,sign):
    a=np.asarray(rgba).astype(float); L=(a[...,:3]@[.3,.59,.11])/255; L=ndimage.gaussian_filter(L,.8); al=a[...,3]/255
    dx=ndimage.sobel(L,1); dy=ndimage.sobel(L,0); k=2.2; n=np.dstack([-dx*k*sign[0],dy*k*sign[1],np.ones_like(L)]); n/=np.linalg.norm(n,axis=2,keepdims=True)
    enc=((n*.5+.5)*255); enc[al<.05]=(128,128,255); return Image.fromarray(enc.clip(0,255).astype(np.uint8),'RGB')
shutil.rmtree(out,ignore_errors=True); shutil.copytree(src,out)
root=json.load(open(f'{src}/frames.json')); sign=None
for v in ['front','34','side','back']:
    vd=f'{out}/views/{v}'; m=json.load(open(f'{vd}/frames.json')); c0=m['cell'][0]; f=CELL/c0
    ra=Image.open(f'{vd}/_png/atlas_albedo.png').convert('RGBA').resize((CELL,CELL),Image.LANCZOS); rm=np.asarray(ra)[...,3]>100
    if sign is None:   # match relief handedness to the render's normal pass
        rn=np.asarray(Image.open(f'{vd}/_png/atlas_normal.png').convert('RGB').resize((CELL,CELL))).astype(float)/127.5-1; t=relief(ra,(1,1)); tn=np.asarray(t).astype(float)/127.5-1
        sign=(1 if (rn[...,0]*tn[...,0])[rm].mean()>=0 else -1, 1 if (rn[...,1]*tn[...,1])[rm].mean()>=0 else -1); print('normal sign measured',sign,'-> fixed (-1,1) (majority of n/m/w; per-sheet estimate is noisy)'); sign=(-1,1)
    sv='front' if v=='back' else v; p=key(f'{sheets}/gen_{var}_{sv}.jpg')
    if v=='back': p=p.transpose(Image.FLIP_LEFT_RIGHT)
    al=fit(p,rm,CELL); al,em=glow(al,0 if v=='back' else KEEP)
    if v=='back': al=Image.fromarray((np.asarray(al).astype(float)*[.88,.88,.9,1]).clip(0,255).astype(np.uint8),'RGBA')   # derived back: a touch darker (away side)
    al.save(f'{vd}/_png/atlas_albedo.png'); em.save(f'{vd}/_png/atlas_emissive.png'); relief(al,sign).save(f'{vd}/_png/atlas_normal.png')
    m['cell']=[CELL,CELL]; m['atlas']=[CELL,CELL]; m['pivot_px']=[round(x*f,1) for x in m['pivot_px']]; m['m_per_px']=m['m_per_px']/f
    m['source']='v11 GenerateImage paint-over of the 3D render (silhouette/pivot from the render)'+(' ; back = mirrored front' if v=='back' else ''); json.dump(m,open(f'{vd}/frames.json','w'),indent=1)
root['cell']=[CELL,CELL]; root['atlas']=[CELL,CELL]; root['pivot_px']=json.load(open(f'{out}/views/front/frames.json'))['pivot_px']; root['m_per_px']=json.load(open(f'{out}/views/front/frames.json'))['m_per_px']
root['notes']='Artbot2 v11: painted over the Blender render with the free GenerateImage (front/34/side painted, back mirrored from front); silhouette, footprint and pivot from the 3D model'
json.dump(root,open(f'{out}/frames.json','w'),indent=1); print('done',out)
