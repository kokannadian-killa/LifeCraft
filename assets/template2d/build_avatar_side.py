"""v70: add a real 90deg `side` view to player/avatar (the Wanderer) WITHOUT touching its front/34/back files.
usage: build_avatar_side.py <side_src.png> <avatar_dir> <work_dir>
- side_src: turnaround side (normalise.py --like avatar_front.png), faces image-left.
- builds views/side with make_enemy.build_view (spec = specs/char_avatar.json, front's cell_h 144) in <work_dir>,
- rescales the side tiles so the idle feet-to-head height equals the front view's (same px/m),
- repacks onto a cell of the SAME height as the other views (166) with the pivot on the same row (164);
  pivot x = stance feet (repack/stance.py), collapsed clips re-centred on the torso, width = the front's cell width (108) -- the side body is narrower; only hurt/death sparkles reach past it
  (the runtime sizes every view by its own cell aspect/pivot, sprites25d fit()),
- writes atlases (webp q46/a38, normal/emissive at half res), frames.json (faces left, v55 pivot rule) into <avatar_dir>/views/side.
Phone, sprite.webp and KTX2 are made by the caller (same settings as v48/v63, see notes v70)."""
import sys, os, json, math, shutil, numpy as np
from PIL import Image
T=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,T)
import make_enemy as ME, repack as RP
from stance import stance_cx_frame, LOCOMOTION
src,av,work=sys.argv[1],sys.argv[2].rstrip('/'),sys.argv[3].rstrip('/')
spec=json.load(open(f'{T}/specs/char_avatar.json')); spec['out']=work
ME.ATTACK_LEAN=spec.get('attack_lean',0); ME.CL={k:tuple(v) for k,v in spec['clips'].items()}; spec['_pal']=ME.palette_lut(spec)
view={'src':os.path.abspath(src),'webp_q':46,'alpha_q':38}
sd=f'{work}/views/side'; ME.build_view(spec,view,sd)
fv=json.load(open(f'{sd}/frames.json')); A,aux=RP._load(sd,fv)
ff=json.load(open(f'{av}/views/front/frames.json')); AF,_=RP._load(f'{av}/views/front',ff)
def idle_h(A,fv):   # feet-to-head of idle frame 0 (alpha>128 rows with >=2% of the widest row, like repack)
    cw,ch=fv['cell']; i0=fv['clips']['idle']['start']; t=np.asarray(A)[(i0//8)*ch:(i0//8+1)*ch,(i0%8)*cw:(i0%8+1)*cw,3]>128
    r=t.sum(1); ys=np.where(r>=max(3,r.max()*.02))[0]; return ys.max()+1-ys.min()
hf,hs=idle_h(AF,ff),idle_h(A,fv); s=hf/hs; print('idle height front',hf,'side',hs,'scale',round(s,4))
fv,A,aux=RP._rescale(fv,A,aux,s)
feet,body=RP._idle_body_and_feet(A,fv); px,yb,ext=RP._measure_with_pivot(A,fv,feet); print('side pivot x',round(px,2),'feet row',yb,'ext L R T B',[round(e,1) for e in ext])
H=ff['cell'][1]; top=ff['pivot_px'][1]; M=RP.MARGIN
assert ext[2]+M<=top+1e-6, f'side figure too tall for the {H}px cell: T {ext[2]}'
W=ff['cell'][0]; half=int(ff['pivot_px'][0])   # same cell/pivot as front/34/back; body extents checked below (FX sparkles past the edge are cut, as in front)
print('body ext excl. FX must fit',half)
cw,ch=fv['cell']; cols=fv['cols']; n=RP._nframes(fv); rows=math.ceil(n/cols); dx,dy=int(round(half-px)),int(round(top-yb))
a_arr=np.asarray(A)[...,3]; xshift=[0]*n
for cn,c in fv['clips'].items():
    if cn in LOCOMOTION or cn in ('death','die'): continue
    for i in range(c['start'],c['start']+c['count']):
        t=a_arr[(i//cols)*ch:(i//cols+1)*ch,(i%cols)*cw:(i%cols+1)*cw]
        if (t>24).any():
            sx=stance_cx_frame(t,mode='body')
            if sx is not None: xshift[i]=int(round(px-sx))
def pack(im,bg,mode):
    out=Image.new(mode,(W*cols,H*rows),bg)
    for i in range(n):
        tile=im.crop(((i%cols)*cw,(i//cols)*ch,(i%cols+1)*cw,(i//cols+1)*ch)); fr=Image.new(mode,(W,H),bg); fr.paste(tile,(dx+xshift[i],dy)); out.paste(fr,((i%cols)*W,(i//cols)*H))
    return out
import cv2
def lab_stats(t):   # opaque pixels of an RGBA uint8 array -> Lab mean/std
    m=t[...,3]>230; L=cv2.cvtColor((t[...,:3]/255).astype(np.float32),cv2.COLOR_RGB2LAB)[m]; return L.mean(0),L.std(0)
def tone(im,src,ref):  # v70: the side gen is front-lit/sharper than the backlit warden sheets -> match Lab mean/std of the figure
    (ms,ss),(mr,sr)=src,ref; a=np.array(im).astype(np.float32); L=cv2.cvtColor(a[...,:3]/255,cv2.COLOR_RGB2LAB); L=(L-ms)*(sr/np.maximum(ss,1e-3))+mr
    a[...,:3]=np.clip(cv2.cvtColor(L.astype(np.float32),cv2.COLOR_LAB2RGB)*255,0,255); return Image.fromarray(a.round().astype(np.uint8),'RGBA')
def defringe(im,r=2):  # v70: the side gen's grey studio bg leaves a light 1-2 px rim after matting -> edge RGB from the interior
    a=np.array(im).astype(np.float32); al=a[...,3]>8; inner=cv2.erode((a[...,3]>200).astype(np.uint8),np.ones((3,3),np.uint8),iterations=r).astype(np.float32)
    k=(2*r+3,2*r+3); num=cv2.blur(a[...,:3]*inner[...,None],k); den=cv2.blur(inner,k)[...,None]; edge=al&(inner<.5)&(den[...,0]>1e-3)
    fill=num/np.maximum(den,1e-3); a[...,:3][edge]=np.minimum(a[...,:3][edge],fill[edge]); return Image.fromarray(a.round().astype(np.uint8),'RGBA')
def idle_tile(im,f): w,h=f['cell']; k=f['clips']['idle']['start']; return np.array(im.crop(((k%f['cols'])*w,(k//f['cols'])*h,(k%f['cols']+1)*w,(k//f['cols']+1)*h)).convert('RGBA'))
od=f'{av}/views/side'; os.makedirs(od,exist_ok=True)
PA=defringe(pack(A,(0,0,0,0),'RGBA')); st_s=lab_stats(idle_tile(PA,dict(fv,cell=[W,H]))); st_f=lab_stats(idle_tile(Image.open(f'{av}/views/front/atlas_albedo.webp'),ff))
print('tone Lab side',np.round(st_s,2).tolist(),'-> front',np.round(st_f,2).tolist())
PA=tone(PA,st_s,st_f)
PA.save(f'{od}/atlas_albedo.webp',quality=view['webp_q'],alpha_quality=view['alpha_q'],method=6)
for k,(im,sc) in aux.items():
    bg=(128,128,255) if k=='normal' else (0,0,0)
    if im.mode=='RGBA': bg=bg+(0,)
    o=pack(im,bg,im.mode); o=o.resize((max(1,round(o.width*sc)),max(1,round(o.height*sc))),Image.LANCZOS) if sc!=1 else o
    o.save(f'{od}/atlas_{k}.webp',quality=spec.get(f'{k}_q',72 if k=='normal' else 60),method=6)
out=dict(ff); out.update(clips=fv['clips'],cols=cols,rows=rows,cell=[W,H],atlas=[W*cols,H*rows],pivot_px=[half,top],maps={'albedo':'atlas_albedo.webp','normal':'atlas_normal.webp','emissive':'atlas_emissive.webp'},faces='left')
out['pivot_rule']=ff['pivot_rule']+'; v70 side: same cell/pivot/px scale as front, built by build_avatar_side.py'
json.dump(out,open(f'{od}/frames.json','w'),indent=1)
sp_s=lab_stats(np.array(Image.open(f'{sd}/sprite.png').convert('RGBA'))); sp_f=lab_stats(np.array(Image.open(f'{av}/views/front/sprite.png').convert('RGBA')))
tone(defringe(Image.open(f'{sd}/sprite.png').convert('RGBA'),3),sp_s,sp_f).save(f'{od}/sprite.png',optimize=True)
for f in ('depth.png','normal.png','emissive.png','rim.png','rig.json'): shutil.copy(f'{sd}/{f}',f'{od}/{f}')
if os.path.isdir(f'{od}/layers'): shutil.rmtree(f'{od}/layers')
shutil.copytree(f'{sd}/layers',f'{od}/layers')
print('side ->',od,'cell',[W,H],'pivot',[half,top],'shift',dx,dy)
