"""v56 step A: matte GenerateImage key poses (store attachments, picked by mtime + checked by eye) -> RGBA cut-outs, colour-matched to the view's sprite.png."""
import sys, os, glob, json, numpy as np
from PIL import Image
from scipy import ndimage as nd
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import cutout, colortx
ATT='/cursor/stores/store-6c8bddf0-4d2e-4fb5-800c-ff728d282904/grok-bot/agents/708c908a-dd50-449c-8d7d-4202405e2ce6/attachments'
OUT='/workspace/artbot_tmp/v56/keys'; os.makedirs(OUT,exist_ok=True)
SP='/workspace/lifecraft/art/sprites/player/barbarian/views'
fs=sorted(glob.glob(ATT+'/*.jpg'),key=os.path.getmtime)[-17:]
NAMES=['s_contact1','s_pass1','s_windup','s_impact_wide','s_contact2','s_mid','f_contactA','s_contact2b','f_contactB','f_windup','f_impact','s_pass2','f_pass','f_mid','s_recover_wide','s_impact','s_recover']
man={}
def match(rgb,A,ref):
    m=A>.5; R=np.array(ref).astype(float); rm=R[...,3]>128
    la=colortx.rgb2lab(rgb.astype(float)); lr=colortx.rgb2lab(R[...,:3])
    for c in range(3):
        a=la[...,c][m]; b=lr[...,c][rm]; la[...,c]=(la[...,c]-a.mean())/(a.std()+1e-6)*b.std()+b.mean() if c==0 else la[...,c]-a.mean()+b.mean()
    return np.clip(colortx.lab2rgb(la),0,255)
for n,f in zip(NAMES,fs):
    if n.endswith('_wide') or n=='s_contact2b': continue
    rgb=np.array(Image.open(f).convert('RGB')); A=cutout.matte(rgb)
    S=A>.5; H=nd.binary_fill_holes(S)&~S; lb,k=nd.label(H)
    if k:
        sz=nd.sum(H,lb,range(1,k+1)); A=np.where(np.isin(lb,1+np.where(sz<S.sum()*.004)[0]),1.,A)
    lb,k=nd.label(A>.5)
    if k>1:
        sz=nd.sum(A>.5,lb,range(1,k+1)); big=1+np.nonzero(sz>=sz.max()*.03)[0]; A=A*nd.binary_dilation(np.isin(lb,big),iterations=4)
    ref=Image.open(f'{SP}/{"side" if n[0]=="s" else "front"}/sprite.png').convert('RGBA')
    col=match(rgb,A,ref)
    rgba=np.dstack([col,A*255]).astype(np.uint8); ys,xs=np.nonzero(rgba[...,3]>20)
    Image.fromarray(rgba).crop((xs.min(),ys.min(),xs.max()+1,ys.max()+1)).save(f'{OUT}/{n}.png')
    man[n]={'src':f,'bbox':[int(xs.min()),int(ys.min()),int(xs.max()),int(ys.max())]}; print(n,os.path.basename(f)[:10],man[n]['bbox'],flush=True)
json.dump(man,open(OUT+'/keys.json','w'),indent=1)
