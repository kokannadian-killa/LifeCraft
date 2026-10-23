"""Artbot2 v15: colour grade for the player necromancer / sorcerer (M+F) so they sit with the other classes in the lineup.
Per character, in Lab (straight colour, opaque pixels, glow excluded):
  * L: monotone PCHIP curve mapping this character's idle L percentiles (10/25/50/75/90) onto the reference average of
    barbarian / assassin / holy_knight (male refs for male chars, _f refs for _f chars), measured from ArtBot's e52dfb41 atlases.
  * a/b: shift toward the reference means (removes the green cast), faded in with L so blacks stay neutral.
  * glow protected: pixels lit in the emissive atlas and strongly green pixels (necro magic) keep their colour.
Applied to every tile of every clip (full + phone albedo), from a freshly baked atlas (run_v15.sh restores first; never run twice).
usage: python grade_v15_ab2.py [--dry] char [char ...]"""
import sys,os,io,json,numpy as np,cv2
from PIL import Image
from scipy.interpolate import PchipInterpolator
HERE=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,HERE)
import anim_v13_ab2 as B
PL=os.path.normpath(os.path.join(HERE,'..','player')); VIEWS=('front','34','side','back'); PCT=(10,25,50,75,90)
# reference = mean of barbarian, assassin, holy_knight (idle, 4 views, opaque, emissive<25) in artbot e52dfb41
REF={'m':dict(L=[19.3,22.0,26.2,31.9,41.7],a=3.27,b=7.48),'f':dict(L=[19.6,22.5,26.8,32.9,43.0],a=2.62,b=6.98)}
def ss(e0,e1,x): t=np.clip((x-e0)/(e1-e0),0,1); return t*t*(3-2*t)
def lab(rgb): return cv2.cvtColor(rgb.astype(np.float32),cv2.COLOR_RGB2LAB)
def rgb(l): return np.clip(cv2.cvtColor(l.astype(np.float32),cv2.COLOR_LAB2RGB),0,1)
def load(d,sub):
    A=np.asarray(Image.open(f'{d}/{sub}atlas_albedo.webp').convert('RGBA')).astype(np.float32)/255
    E=np.asarray(Image.open(f'{d}/{sub}atlas_emissive.webp').convert('RGB')).max(2)
    E=cv2.resize(E,(A.shape[1],A.shape[0]),interpolation=cv2.INTER_LINEAR).astype(np.float32); return A,E
def protect(Lab,E): return np.maximum(ss(20,80,E),ss(8,20,-Lab[...,1])*ss(25,45,Lab[...,0]))   # 1 = keep (glow / green magic)
def measure(char):
    px=[]
    for v in VIEWS:
        d=f'{PL}/{char}/views/{v}'; m=json.load(open(f'{d}/frames.json')); cw,ch=m['cell']; cols=m['cols']; A,E=load(d,'')
        c=m['clips']['idle']
        for i in range(c['start'],c['start']+c['count']):
            sl=np.s_[(i//cols)*ch:(i//cols+1)*ch,(i%cols)*cw:(i%cols+1)*cw]; k=(A[sl][...,3]>200/255)&(E[sl]<25); px.append(A[sl][...,:3][k])
    l=lab(np.concatenate(px)[None])[0]; return dict(L=[float(np.percentile(l[:,0],p)) for p in PCT],a=float(l[:,1].mean()),b=float(l[:,2].mean()),lab=l)
def params(char):
    st=measure(char); ref=REF['f' if char.endswith('_f') else 'm']
    x=[0.]+st['L']+[100.]; y=[0.]+ref['L']+[100.]
    curve=PchipInterpolator(x,y)
    w=ss(5,25,st['lab'][:,0]); mw=float(w.mean())   # shift chosen so the weighted shift moves the plain mean exactly onto the ref
    return dict(curve=curve,da=(ref['a']-st['a'])/mw,db=(ref['b']-st['b'])/mw,before={k:st[k] for k in('L','a','b')})
def grade_rgba(A,E,p):
    a=A[...,3:4]; op=a[...,0]>0; Lb=lab(A[...,:3]); keep=protect(Lb,E)
    L=Lb[...,0]; w=(1-keep)
    Ln=p['curve'](np.clip(L,0,100)); wl=ss(5,25,Ln)
    out=Lb.copy(); out[...,0]=L+w*(Ln-L); out[...,1]+=w*wl*p['da']; out[...,2]+=w*wl*p['db']
    R=A.copy(); R[...,:3]=np.where(op[...,None],rgb(out),A[...,:3]); return R
def grade(char,dry=False):
    p=params(char); rep=dict(before=p['before'],da=round(p['da'],2),db=round(p['db'],2))
    for v in VIEWS:
        d=f'{PL}/{char}/views/{v}'
        for sub in ('','phone/'):
            A,E=load(d,sub); R=grade_rgba(A,E,p)
            if dry: continue
            B.save_like(f'{d}/{sub}atlas_albedo.webp',Image.fromarray((R*255+.5).astype(np.uint8),'RGBA'),*B.QA['albedo'])
    if not dry: st=measure(char); rep['after']={k:st[k] for k in('L','a','b')}
    return rep
if __name__=='__main__':
    dry='--dry' in sys.argv
    for c in [x for x in sys.argv[1:] if not x.startswith('--')]: print(c,json.dumps(grade(c,dry),default=lambda o:round(o,2)))
    print(json.dumps(B.QLOG))
