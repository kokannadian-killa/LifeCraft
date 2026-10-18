"""Bone File SMALL-DETAIL pass from KIT_PARTS.jpg (Ko's kit; painted sheets stay the base, grunt_front.png canonical).
Only touches eye glow: samples the kit's 'Glowing red eyes' colour and adds it to the emissive map where the
painted albedo already has small, saturated red specks (eyes). Large red areas (skirts, capes) are left alone.
Front/34 only, head band (top 30% of each cell). Originals archived to hordes/bone_file/_archive/pre_kit_detail/."""
import numpy as np, glob, os, shutil, json
from PIL import Image
from scipy import ndimage as nd
K=np.asarray(Image.open('/workspace/lifecraft/art-drop/modelsheets/bone/KIT_PARTS.jpg').convert('RGB')).astype(float)/255
h,w=K.shape[:2]; eye=K[int(h*150/929):int(h*230/929),int(w*560/1024):int(w*720/1024)].reshape(-1,3); m=(eye[:,0]>.5)&(eye[:,0]>eye[:,1]*2.2); EYE=eye[m].mean(0); EYE=EYE/EYE.max()
print('kit eye colour',EYE.round(3),'from',m.sum(),'px')
B='/workspace/lifecraft/art/sprites/hordes/bone_file'; ARC=f'{B}/_archive/pre_kit_detail'; log={}
for alb in sorted(glob.glob(f'{B}/*/views/*/atlas_albedo.webp')+glob.glob(f'{B}/*/views/*/phone/atlas_albedo.webp')):
    d=os.path.dirname(alb); em=f'{d}/atlas_emissive.webp'
    if not os.path.exists(em): continue
    if '/views/back' in alb:   # no eyes visible from behind: keep original
        rel=os.path.relpath(d,B); a_=f'{ARC}/{rel}/atlas_emissive.webp'
        if os.path.exists(a_): shutil.copy(a_,em)
        continue
    rel=os.path.relpath(d,B); os.makedirs(f'{ARC}/{rel}',exist_ok=True)
    if not os.path.exists(f'{ARC}/{rel}/atlas_emissive.webp'): shutil.copy(em,f'{ARC}/{rel}/atlas_emissive.webp')
    A=np.asarray(Image.open(alb).convert('RGBA')).astype(float)/255; E=np.asarray(Image.open(f'{ARC}/{rel}/atlas_emissive.webp').convert('RGB')).astype(float)/255
    r,g,b,a=A.transpose(2,0,1); red=(r>.3)&(r>g*1.9)&(r>b*1.9)&(a>.5)
    rows=json.load(open(f"{B}/{rel.split('/')[0]}/frames.json"))['rows']; ch=A.shape[0]/rows
    yy=(np.arange(A.shape[0])%ch)/ch; red&=(yy<.3)[:,None]
    lab,n=nd.label(red); sizes=nd.sum(red,lab,range(1,n+1)); cell=A.shape[1]/8
    lim=max(3,(cell/40)**2*6); keep=np.isin(lab,1+np.where(sizes<=lim)[0])&red
    glow=nd.gaussian_filter(keep.astype(float),max(.6,cell/160))*2.2; glow=np.clip(glow,0,1)
    glow=np.asarray(Image.fromarray((glow*255).astype(np.uint8)).resize(E.shape[1::-1],Image.BILINEAR)).astype(float)/255*1.4
    E2=np.clip(E+glow[...,None]*EYE*1.0,0,1)
    Image.fromarray((E2*255).astype(np.uint8)).save(em,quality=70); log[rel]=int(keep.sum())
json.dump({'eye_rgb':EYE.round(3).tolist(),'eye_px_per_atlas':log},open(f'{B}/_kit_detail.json','w'),indent=1); print(log)
