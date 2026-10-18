"""Procedural FX atlases (numpy). python fx.py <category> <name>... writes art/sprites/<cat>/<name>/ + manifest.
Each effect fn(t, rng, S) -> RGBA float (S,S,4) straight alpha. Additive effects: emissive = rgb*a."""
import numpy as np, json, os, sys, math
from PIL import Image
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
def grid(S): y,x=np.mgrid[0:S,0:S]/(S-1)*2-1; return x,-y
def blob(x,y,cx,cy,r): return np.exp(-((x-cx)**2+(y-cy)**2)/(r*r))
def star(x,y,cx,cy,r,w=.08):
    dx,dy=np.abs(x-cx),np.abs(y-cy); return np.clip(np.exp(-dx/ (w*r))*np.exp(-dy/r)+np.exp(-dy/(w*r))*np.exp(-dx/r),0,1)+blob(x,y,cx,cy,r*.25)
def noise(S,seed,oct=4):
    r=np.random.default_rng(seed); out=np.zeros((S,S))
    for o in range(oct):
        n=2**(o+2); g=r.random((n+1,n+1)); im=np.array(Image.fromarray((g*255).astype(np.uint8)).resize((S,S),Image.BICUBIC))/255
        out+=im/2**o
    return out/1.9
def rgba(col,a): a=np.clip(a,0,1); return np.dstack([np.ones_like(a)*col[0],np.ones_like(a)*col[1],np.ones_like(a)*col[2],a])
def mix(*layers):
    rgb=sum(l[...,:3]*l[...,3:] for l in layers); a=np.clip(sum(l[...,3] for l in layers),0,1)
    return np.dstack([rgb/np.maximum(a[...,None],1e-4),a])
GOLD=(1,.8,.35); WHITE=(1,.97,.85)
def loot_sparkle(t,r,S):
    x,y=grid(S); a=0
    for i in range(6):
        ph=(t+i/6)%1; cx,cy=math.cos(i*2.1)*.55,math.sin(i*1.7)*.55; a=a+star(x,y,cx,cy,.13*math.sin(ph*math.pi)**2+.02)*.7
    return mix(rgba(GOLD,a*.9),rgba(WHITE,a**3))
def hit_spark(t,r,S):
    x,y=grid(S); ang=np.arctan2(y,x); rad=np.hypot(x,y); a=0
    for k in range(9):
        th=k*0.698+.3; d=np.abs(np.angle(np.exp(1j*(ang-th)))); L=.25+.7*t
        a=a+np.exp(-d/.04)*((rad<L)&(rad>L*.4*t+.05))*(1-t)
    a=a+blob(x,y,0,0,.14*(1-t)+.02)*1.2
    return mix(rgba(GOLD,a),rgba(WHITE,a**2))
def blood_splat(t,r,S):
    x,y=grid(S); rr=np.random.default_rng(3); a=0
    for i in range(14):
        th=rr.uniform(0,6.28); sp=rr.uniform(.3,.85); px,py=math.cos(th)*sp*t,math.sin(th)*sp*t-.6*t*t
        a=a+np.clip((blob(x,y,px,py,.08*(1-.4*t)+.02)-.35)*4,0,1)
    a=np.clip(a,0,1)*(1 if t<.7 else (1-t)/.3)
    return rgba((.42,.03,.04),a)
def ember(t,r,S):
    x,y=grid(S); rr=np.random.default_rng(5); a=0
    for i in range(12):
        ph=(t+rr.random())%1; px=rr.uniform(-.6,.6)+.12*math.sin(ph*9+i); py=-.9+1.8*ph
        a=a+blob(x,y,px,py,.035)*math.sin(ph*math.pi)
    return mix(rgba((1,.42,.1),a*1.4),rgba((1,.85,.5),a**2))
def tnoise(S,seed,oct=4):   # horizontally tileable fBm (wraps in x) so np.roll loops seamlessly
    r=np.random.default_rng(seed); out=np.zeros((S,S))
    for o in range(oct):
        n=2**(o+2); g=r.random((n+1,n)); g3=np.hstack([g,g,g]); im=np.array(Image.fromarray((g3*255).astype(np.uint8)).resize((3*S,S),Image.BICUBIC))/255
        out+=im[:,S:2*S]/2**o
    return out/1.9
def fog_wisp(t,r,S):
    x,y=grid(S); n=np.roll(tnoise(S,11),int(round(t*S)),1)*.6+np.roll(tnoise(S,12),-int(round(t*S))*2%S,1)*.4
    a=np.clip((n-.3)*1.8,0,1)*np.exp(-(y/.5)**2)*np.exp(-(x/.85)**4)
    return rgba((.62,.68,.78),a*.45)
def shrine_glow(t,r,S):
    x,y=grid(S); p=.8+.2*math.sin(t*6.283)
    col=np.exp(-(x/.12)**2)*np.clip((y+.8)/1.6,0,1)**.5*(y>-.8)*np.exp(-np.clip(y-.6,0,9)*4)*.55
    ring=np.exp(-((np.hypot(x/1,(y+.75)/.3)-.5)/.06)**2)
    motes=0
    for i in range(8):
        ph=(t+i/8)%1; motes=motes+blob(x,y,.25*math.sin(i*2.3+ph*4),-.7+1.4*ph,.03)*math.sin(ph*math.pi)
    return mix(rgba(GOLD,col*p*.8+ring*p*.9),rgba(WHITE,motes+col**3*.6))
FX={'loot_sparkle':(loot_sparkle,12,10,True,128,True),'hit_spark':(hit_spark,8,16,False,128,True),'blood_splat':(blood_splat,8,14,False,128,False),
    'ember':(ember,16,10,True,128,True),'fog_wisp':(fog_wisp,16,6,True,256,True),'shrine_glow':(shrine_glow,12,8,True,192,True)}
def build(cat,name,fn,n,fps,loop,S,add,clipname=None,height=1.0,notes='',emis=None,cell=None):
    d=f'{ROOT}/{cat}/{name}'; os.makedirs(d,exist_ok=True); cols=min(n,8); rows=math.ceil(n/cols)
    A=np.zeros((rows*S,cols*S,4)); EM=np.zeros((rows*S,cols*S,3))
    for i in range(n):
        u=i/n if loop else i/max(n-1,1); f=fn(u,None,S); r_,c=divmod(i,cols); A[r_*S:(r_+1)*S,c*S:(c+1)*S]=f
        if emis: EM[r_*S:(r_+1)*S,c*S:(c+1)*S]=emis(u,S)
    if add: A[...,:3]*=A[...,3:]
    a8=(A*255).clip(0,255).astype(np.uint8); Image.fromarray(a8).save(f'{d}/atlas_albedo.webp',quality=70,method=6); os.makedirs(f'{d}/_png',exist_ok=True); Image.fromarray(a8).save(f'{d}/_png/atlas_albedo.png')
    em=A[...,:3] if add else EM
    Image.fromarray((em*255).astype(np.uint8)).save(f'{d}/atlas_emissive.webp',quality=70); Image.fromarray((em*255).astype(np.uint8)).save(f'{d}/_png/atlas_emissive.png')
    nm=np.zeros_like(a8[...,:3]); nm[...]=(128,128,255); Image.fromarray(nm).save(f'{d}/atlas_normal.webp',quality=40)
    Image.fromarray(a8[:S,:S]).save(f'{d}/thumb.webp')
    cn=clipname or name
    fr={'clips':{cn:{'start':0,'count':n,'fps':fps,'loop':loop}},'cell':[S,S],'cols':cols,'rows':rows,'atlas':[cols*S,rows*S],'pivot_px':[S/2,S/2],
        'maps':{'albedo':'atlas_albedo.webp','normal':'atlas_normal.webp','emissive':'atlas_emissive.webp'},'additive':add,'height_m':height,'thumb_clip':cn,'notes':notes or 'procedural tools/fx.py'}
    json.dump(fr,open(f'{d}/frames.json','w'),indent=1)
    kb=sum(os.path.getsize(f'{d}/{f}') for f in os.listdir(d) if f.endswith('.webp'))/1024
    mp=f'{ROOT}/manifest.json'; m=json.load(open(mp)); 
    m['entries'][f'{cat}/{name}']={'category':cat,'name':name,'dir':f'{cat}/{name}/','frames':'frames.json','clips':[cn],'additive':add,'height_m':height,'kb':round(kb,1),'thumb':'thumb.webp'}
    json.dump(m,open(mp,'w'),indent=1); print(name,'KB',round(kb,1))
if __name__=='__main__':
    for k,(fn,n,fps,loop,S,add) in FX.items(): build('fx',k,fn,n,fps,loop,S,add)
