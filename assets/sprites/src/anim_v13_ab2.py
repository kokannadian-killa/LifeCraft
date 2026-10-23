"""Artbot2 v13: distinct walk + attack clips for the player necromancer / sorcerer (M+F), baked into ArtBot's existing atlases.
usage: anim_v13_ab2.py <char> [views=front,34,side,back] [--dry]   (char = necromancer|necromancer_f|sorcerer|sorcerer_f)
Method: 2-D cut-out skinning of ArtBot's per-view sprite.png/normal.png/emissive.png (the same art the atlases were built from):
 bones from anim_v13_landmarks.json (spine, head, legs, hem, arm A + prop A (staff / book), arm B + prop B (lantern / free hand)),
 softmax distance weights, 3 layers (back arms / body / front arms; the body is inpainted where an arm was lifted off it),
 piecewise-linear warp (LinearNDInterpolator over the deformed grid), emissive spell VFX, then the result is fitted to ArtBot's
 idle frame 0 (scale, offset, colour matrix) so the cell, pivot_px, feet lock and look stay identical. Only the walk and attack
 tiles are replaced (full + phone, albedo/normal/emissive); frames.json schema, clip names/counts/fps and pivot_rule are untouched."""
import sys,os,json,math,numpy as np,cv2
from PIL import Image,ImageDraw
from scipy.interpolate import LinearNDInterpolator
from scipy import ndimage
HERE=os.path.dirname(os.path.abspath(__file__)); PL=os.path.join(HERE,'..','player')
LM=json.load(open(os.path.join(HERE,'anim_v13_landmarks.json')))
PL_,PT,PR,PB=150,170,150,16       # canvas padding (512-px space)
NF=8
def arr(p): return np.array(p,float)
def segd(X,a,b):
    a=arr(a);b=arr(b);ab=b-a;t=np.clip(((X-a)@ab)/max(ab@ab,1e-6),0,1); return np.linalg.norm(X-(a+t[:,None]*ab),axis=1)
def T(tx,ty): return np.array([[1,0,tx],[0,1,ty],[0,0,1.]])
def R(deg): c,s=math.cos(math.radians(deg)),math.sin(math.radians(deg)); return np.array([[c,-s,0],[s,c,0],[0,0,1.]])
def Sc(sx,sy): return np.diag([sx,sy,1.])
def wrap(a): return (a+180)%360-180
def ang(v): return math.degrees(math.atan2(v[1],v[0]))

class Rig:
    def __init__(s,char,view):
        s.char,s.view=char,view; s.kind=LM[char]['kind']; L={k:(arr(v)+[PL_,PT] if isinstance(v,list) else v+PT) for k,v in LM[char][view].items()}; s.L=L
        s.fwd=-1 if view in('34','side') else 0
        d=os.path.join(PL,char,'views',view); s.dir=d
        sp=Image.open(f'{d}/sprite.png').convert('RGBA'); W,H=sp.size; w2=round(W*512/H); s.w0=w2
        def ld(f,mode):
            im=np.asarray(Image.open(f'{d}/{f}').convert(mode).resize((w2,512),Image.LANCZOS)).astype(np.float32)/255
            return np.pad(im,((PT,PB),(PL_,PR),(0,0)))
        s.S=ld('sprite.png','RGBA'); s.N=ld('normal.png','RGB'); E=ld('emissive.png','RGBA'); s.E=E[...,:3]*E[...,3:]
        s.N[s.S[...,3]<1e-3]=[.5,.5,1.]
        s.H,s.Wd=s.S.shape[:2]
        N=arr([L['H'][0],min(L['SA'][1],L['SB'][1])-8]); L['N']=N
        Wp=L['W']; hipL=arr([Wp[0]+(L['FL'][0]-Wp[0])*.4,Wp[1]+60]); hipR=arr([Wp[0]+(L['FR'][0]-Wp[0])*.4,Wp[1]+60])
        mid=(L['FL']+L['FR'])/2
        armlayer='back' if view=='back' else 'front'
        B={ 'spine':(None,Wp,[(Wp,N)],55,'body'),
            'head':('spine',N,[(N,L['H']-[0,40])],32,'body'),
            'legL':(None,hipL,[(hipL,L['FL'])],38,'body'),
            'legR':(None,hipR,[(hipR,L['FR'])],38,'body'),
            'hem':(None,Wp,[(Wp+[0,110],mid-[0,40])],46,'body'),
            'armA':('spine',L['SA'],[(L['SA'],L['HA'])],24,armlayer)}
        if s.kind=='necro':
            B['propA']=('armA',L['HA'],[(L['HA'],L['ST']),(L['HA'],L['SBt'])],10,armlayer)
            B['armB']=('spine',L['SB'],[(L['SB'],L['HB'])],26,'body'); B['propB']=('armB',L['HB'],[(L['HB'],L['LB'])],28,'body')
        else:
            B['propA']=('armA',L['HA'],[(L['HA'],L['BK'])],30,armlayer)
            B['armB']=('spine',L['SB'],[(L['SB'],L['HB'])],24,armlayer)
        s.B=B; s.names=list(B)
        yy,xx=np.mgrid[0:s.H,0:s.Wd]; X=np.stack([xx.ravel(),yy.ravel()],1).astype(float)
        s.score=s._scores(X).reshape(len(B),s.H,s.Wd)
        lay=np.array([B[n][4] for n in s.names]); am=np.argmax(s.score,0); s.layermask={k:(lay[am]==k)&(s.S[...,3]>0.02) for k in ('back','body','front')}
        s._prep_layers()
        st=6; s.st=st; gy,gx=np.mgrid[-40:s.H+40:st,-40:s.Wd+40:st]; s.gh,s.gw=gy.shape; s.G=np.stack([gx.ravel(),gy.ravel()],1).astype(float); s.Gsc=s._scores(s.G)
        s.near={}
        for k in ('back','body','front'):
            mk=s.layermask[k] if k!='body' else (s.src['body'][1]>.02)
            dm=cv2.dilate(mk.astype(np.uint8),cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(31,31)))
            gi=np.clip(s.G.astype(int),0,[s.Wd-1,s.H-1]); inside=(s.G[:,0]>=0)&(s.G[:,0]<s.Wd)&(s.G[:,1]>=0)&(s.G[:,1]<s.H)
            s.near[k]=inside&(dm[gi[:,1],gi[:,0]]>0)
    def _scores(s,X):
        out=[]
        for n in s.names:
            _,_,segs,sig,_=s.B[n]; d=np.min([segd(X,a,b) for a,b in segs],0); out.append(-.5*(d/sig)**2)
        return np.array(out)
    def _prep_layers(s):
        a=s.S[...,3]; s.src={}
        lift=s.layermask['front']|s.layermask['back']
        body=a*(~lift); hull=ndimage.binary_fill_holes(cv2.morphologyEx((body>.4).astype(np.uint8),cv2.MORPH_CLOSE,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(41,41)))>0)
        hole=lift&hull
        rgb=(np.clip(s.S[...,:3],0,1)*255).astype(np.uint8); nrm=(s.N*255).astype(np.uint8); hm=hole.astype(np.uint8)*255
        rgbf=cv2.inpaint(rgb,hm,9,cv2.INPAINT_TELEA).astype(np.float32)/255; nf=cv2.inpaint(nrm,hm,9,cv2.INPAINT_TELEA).astype(np.float32)/255
        rng=np.random.default_rng(7); noise=cv2.GaussianBlur(rng.normal(0,1,a.shape).astype(np.float32),(0,0),1.5)*.05
        rgbf[hole]=np.clip(rgbf[hole]*(.85+noise[hole,None]),0,1)    # darker + grain so the fill reads as cloth in shadow
        ba=np.where(hole,1.,body)
        s.src['body']=(rgbf,ba,nf,s.E*(~lift)[...,None])
        for k in('front','back'):
            m=s.layermask[k]; s.src[k]=(s.S[...,:3],a*m,s.N,s.E*m[...,None])
    def world(s,pose):
        M={}
        for n in s.names:
            par,j,_,_,_=s.B[n]; r,tx,ty,sx,sy=pose.get(n,(0,0,0,1,1))
            Lc=T(tx,ty)@T(*j)@R(r)@Sc(sx,sy)@T(*(-j)); M[n]=(M[par]@Lc) if par else Lc
        return M
    def pt(s,M,bone,p): q=M[bone]@np.array([p[0],p[1],1.]); return q[:2]
    def render(s,pose):
        M=s.world(pose); outs={}
        for k in ('back','body','front'):
            idx=[i for i,n in enumerate(s.names) if s.B[n][4]==k]
            if not idx or (k!='body' and not s.layermask[k].any()) or s.near[k].sum()<4: continue
            sc=s.Gsc[idx]; w=np.exp(sc-sc.max(0)); w/=w.sum(0)
            Gh=np.c_[s.G,np.ones(len(s.G))]; D=np.zeros_like(s.G)
            for wi,i in zip(w,idx): D+=wi[:,None]*(Gh@M[s.names[i]].T)[:,:2]
            keep=s.near[k]; Dk,Gk=D[keep],s.G[keep]
            ys,xs=np.mgrid[0:s.H:2,0:s.Wd:2]
            x0,y0=np.floor(Dk.min(0)).astype(int); x1,y1=np.ceil(Dk.max(0)).astype(int)
            f=LinearNDInterpolator(Dk,Gk); m=f(np.stack([xs.ravel(),ys.ravel()],1)).reshape(xs.shape+(2,)).astype(np.float32)
            m=cv2.resize(np.nan_to_num(m,nan=-999),(s.Wd,s.H),interpolation=cv2.INTER_LINEAR)
            # forward check: re-deform the looked-up source point; drop pixels whose round trip misses (bridged concavities / folds)
            Dg=D.reshape(s.gh,s.gw,2).astype(np.float32); gx=(m[...,0]+40)/s.st; gy=(m[...,1]+40)/s.st
            fw=cv2.remap(Dg,gx,gy,cv2.INTER_LINEAR,borderMode=cv2.BORDER_CONSTANT,borderValue=-9999)
            yy,xx=np.mgrid[0:s.H,0:s.Wd]; err=np.hypot(fw[...,0]-xx,fw[...,1]-yy)
            m[err>2.5]=-999
            rgb,al,nr,em=s.src[k]
            pm=np.dstack([rgb*al[...,None],al,nr*al[...,None],em]).astype(np.float32)
            outs[k]=mc(lambda x: cv2.remap(x,m[...,0],m[...,1],cv2.INTER_LINEAR,borderMode=cv2.BORDER_CONSTANT,borderValue=0),pm)
        acc=np.zeros((s.H,s.Wd,10),np.float32)
        for k in ('back','body','front'):
            if k in outs: o=outs[k]; a=o[...,3:4]; acc[...,:7]=o[...,:7]+acc[...,:7]*(1-a); acc[...,7:]=o[...,7:]+acc[...,7:]*(1-a)
        return acc,M     # premultiplied rgb(0:3) a(3) normal*a(4:7) emissive(7:10)

# ---------------- VFX (drawn in canvas space, premultiplied into acc) ----------------
PAL={'necro':dict(core=(225,255,215),mid=(95,225,110),outer=(28,70,40),smoke=(30,22,38),emc=(200,255,190),emm=(60,200,80)),
     'sorc':dict(core=(240,244,255),mid=(130,150,255),outer=(70,50,180),smoke=(40,30,80),emc=(225,230,255),emm=(110,120,255))}
class FX:
    def __init__(s,H,W,pal): s.A=Image.new('RGBA',(W,H),(0,0,0,0)); s.Em=Image.new('RGB',(W,H),(0,0,0)); s.da=ImageDraw.Draw(s.A); s.de=ImageDraw.Draw(s.Em); s.p=pal
    def orb(s,c,r,smoke=True,glow=1.):
        x,y=c; p=s.p
        if smoke: s.da.ellipse([x-r*1.35,y-r*1.35,x+r*1.35,y+r*1.35],fill=p['smoke']+(210,))
        s.da.ellipse([x-r,y-r,x+r,y+r],fill=p['mid']+(255,)); s.da.ellipse([x-r*.55,y-r*.55,x+r*.55,y+r*.55],fill=p['core']+(255,))
        s.de.ellipse([x-r*1.1,y-r*1.1,x+r*1.1,y+r*1.1],fill=tuple(int(v*.55*glow) for v in p['emm'])); s.de.ellipse([x-r,y-r,x+r,y+r],fill=tuple(int(v*glow) for v in p['emm'])); s.de.ellipse([x-r*.55,y-r*.55,x+r*.55,y+r*.55],fill=tuple(int(v*glow) for v in p['emc']))
    def bolt(s,a,b,w,seed,jag=10,glow=1.):
        rng=np.random.default_rng(seed); a=arr(a);b=arr(b); n=max(3,int(np.linalg.norm(b-a)/18)); pts=[a+(b-a)*t for t in np.linspace(0,1,n)]
        nv=np.array([-(b-a)[1],(b-a)[0]])/max(np.linalg.norm(b-a),1); pts=[p+nv*rng.uniform(-jag,jag)*(0<i<n-1) for i,p in enumerate(pts)]; pts=[tuple(p) for p in pts]
        s.da.line(pts,fill=s.p['mid']+(255,),width=int(w)); s.da.line(pts,fill=s.p['core']+(255,),width=max(2,int(w*.45)))
        s.de.line(pts,fill=tuple(int(v*glow) for v in s.p['emm']),width=int(w+2)); s.de.line(pts,fill=tuple(int(v*glow) for v in s.p['emc']),width=max(2,int(w*.45)))
    def ring(s,c,rx,ry,w,glow=1.):
        x,y=c; s.da.ellipse([x-rx-w,y-ry-w*.6,x+rx+w,y+ry+w*.6],outline=s.p['smoke']+(200,),width=int(w*1.6))
        s.da.ellipse([x-rx,y-ry,x+rx,y+ry],outline=s.p['mid']+(255,),width=int(w)); s.de.ellipse([x-rx,y-ry,x+rx,y+ry],outline=tuple(int(v*glow) for v in s.p['emm']),width=int(w))
    def streak(s,a,b,r,glow=1.):
        a=arr(a);b=arr(b); d=b-a; L=np.linalg.norm(d)
        if L<1: return
        nv=np.array([-d[1],d[0]])/L; poly=[tuple(a+nv*r),tuple(a-nv*r),tuple(b)]
        s.da.polygon(poly,fill=s.p['mid']+(235,)); s.de.polygon(poly,fill=tuple(int(v*.8*glow) for v in s.p['emm']))
        poly2=[tuple(a+nv*r*.45),tuple(a-nv*r*.45),tuple(a+(b-a)*.7)]; s.da.polygon(poly2,fill=s.p['core']+(255,)); s.de.polygon(poly2,fill=tuple(int(v*glow) for v in s.p['emc']))
    def apply(s,acc):
        A=np.asarray(s.A).astype(np.float32)/255; a=A[...,3:4]; E=np.asarray(s.Em).astype(np.float32)/255
        acc[...,:3]=A[...,:3]*a+acc[...,:3]*(1-a); acc[...,3:4]=a+acc[...,3:4]*(1-a); acc[...,4:7]=np.array([.5,.5,1.])*a+acc[...,4:7]*(1-a)
        acc[...,7:]=np.maximum(acc[...,7:],E); return acc

# ---------------- poses ----------------
def P(r=0,tx=0,ty=0,sx=1,sy=1): return (r,tx,ty,sx,sy)
def arm_delta(rig,S,Hd,target):   # rotation (deg) taking the rest arm direction to target direction
    return wrap(ang(target)-ang(rig.L[Hd]-rig.L[S]))
def necro_walk(rig,i):
    f=rig.fwd; ph=2*math.pi*i/NF; sn=math.sin(ph); lurch=max(0,sn)**1.5; drag=max(0,-sn)
    pose={}; side=rig.view in('34','side'); k=1. if rig.view=='side' else .75
    if side:
        sp=f*k*(17+7*lurch); pose['spine']=P(sp,0,16*lurch+4*drag); pose['head']=P(f*(7+4*math.sin(ph-.8)))
        pose['legL']=P(-f*20*sn); pose['legR']=P(-f*(-12+4*math.cos(ph))); pose['hem']=P(-f*4*math.sin(ph-.7))
    else:
        sw=9*sn*(1 if rig.view=='front' else -1); sp=sw
        pose['spine']=P(sw,0,14*lurch+3*drag+6,1,.93-.035*lurch); pose['head']=P(-11*math.sin(ph-.8),0,9)
        pose['legL']=P(0,0,-14*max(0,sn)**2); pose['legR']=P(0,6*sn*(1 if rig.view=='front' else -1),0); pose['hem']=P(3*math.sin(ph-.7))
    pose['armA']=P(-.8*sp+2*sn); pose['propA']=P(3*sn)                    # staff planted like a crutch
    pose['armB']=P(-.5*sp+4*math.sin(ph-.6)); pose['propB']=P(10*math.sin(ph-1.2))   # lantern swings behind the lurch
    return pose,[]
def necro_attack(rig,i):
    f=rig.fwd; L=rig.L; side=rig.view in('34','side'); k=1. if rig.view=='side' else .8
    lean=[4,-6,-10,-12,12,22,17,7][i]; dip=[5,0,-3,-4,4,12,9,3][i]
    rs=1 if L['HA'][0]<L['SA'][0] else -1
    if side:
        arm=[-5,35,58,66,12,-12,-8,0][i]; tilt=[0,-22,-32,-36,18,26,16,5][i]
        sp=f*k*lean; pose={'spine':P(sp,0,dip),'head':P(f*.5*lean),'legL':P(-f*[2,0,-2,-3,6,10,8,3][i]),'legR':P(f*[2,0,1,1,-4,-6,-5,-2][i]),'hem':P(-f*[2,-2,-4,-4,5,9,6,2][i])}
        ws=f*tilt
    else:
        arm=[-3,22,38,44,6,-10,-6,0][i]; out=-1 if L['HA'][0]<L['W'][0] else 1
        sp=0; pose={'spine':P(0,0,dip+2,1,[.98,1.,1.01,1.01,.95,.9,.92,.97][i]),'head':P(0,0,[2,-2,-3,-3,4,9,7,2][i]),'legL':P(),'legR':P(),'hem':P()}
        ws=out*[0,4,7,8,-2,-4,-2,0][i]
    for _ in range(14):                     # keep the staff head inside the cell's top margin
        pose['armA']=P(rs*arm); pose['propA']=P(ws-sp-rs*arm)
        if rig.pt(rig.world(pose),'propA',L['ST']-[0,22])[1]>=getattr(rig,'ylim',-1e9): break
        arm*=.85; ws*=1.08
    pose['armB']=P([0,-4,-6,-6,8,12,8,2][i]*(f if side else 1)); pose['propB']=P([0,6,9,9,-12,-16,-8,-2][i]*(f if side else 1))
    def fx(acc,M,F):
        top=rig.pt(M,'propA',L['ST']); bot=rig.pt(M,'propA',L['SBt']); g=L['G']
        if i in(1,2,3): F.orb(top,[0,7,12,15][i]); 
        if i==3:
            for j in range(3): F.bolt(top,top+np.array([math.cos(j*2.1+.3),math.sin(j*2.1+.3)])*30,4,seed=j+30,jag=6)
        if i==4: F.orb(top,11); F.bolt(top,top+(top-bot)*.25,4,seed=44,jag=5)
        if i in(5,6,7):
            c=np.array([bot[0] if side else bot[0]*.55+L['W'][0]*.45,g-4]); rx=[60,92,110][i-5]; F.ring(c,rx,rx*.26,[9,6,3][i-5],glow=[1,.75,.4][i-5])
            if i<7:
                for j in range(5 if i==5 else 3): a=-math.pi*(.15+.7*j/4); F.bolt(c,c+np.array([math.cos(a)*(40+20*(i-5)),math.sin(a)*(55+25*(i-5))]),5 if i==5 else 3,seed=j+10*i,jag=8,glow=1 if i==5 else .7)
            if i==5: F.orb(c+[0,-6],13)
    return pose,fx
def sorc_walk(rig,i):
    f=rig.fwd; ph=2*math.pi*i/NF; sn=math.sin(ph); side=rig.view in('34','side')
    pose={'spine':P(-f*2 if side else 0,0,2*math.cos(2*ph)),'head':P(1*sn)}
    if side: pose['legL']=P(-f*11*sn); pose['legR']=P(f*11*sn)
    else: pose['legL']=P(0,-3*sn,-6*max(0,sn)); pose['legR']=P(0,-3*sn,-6*max(0,-sn))
    pose['hem']=P(9*math.sin(ph-.9)*(-f if side else 1))
    pose['spine']=P((-f*2 if side else 2.5*math.sin(ph-.4)),0,2*math.cos(2*ph))
    pose['armA']=P(1.5*sn); pose['propA']=P(-1*sn)
    free=rig.char.endswith('_f') or rig.view=='back'
    pose['armB']=P((10 if free else 2)*math.sin(ph+math.pi)*(-f if side else 1))
    return pose,[]
def sorc_attack(rig,i):
    f=rig.fwd; L=rig.L; v=rig.view; side=v in('34','side')
    wu=[-.12,.55,.9,1.,.45,0,0,0][i]; wf=[0,0,0,0,.55,1.,.6,.2][i]
    def tgt(S,Hd):
        if side: up=(f*.35,-1.); fw=(f*1.,-.08)
        elif v=='front': o=-1 if L[S][0]<L['W'][0] else 1; up=(o*.42,-1.); fw=(-o*.55,.6)
        else: o=-1 if L[S][0]<L['W'][0] else 1; up=(o*.3,-1.); fw=(-o*.5,-1.)
        du=arm_delta(rig,S,Hd,up); dfw=arm_delta(rig,S,Hd,fw)
        pref=-f if side else (-1 if L[S][0]>L['W'][0] else 1)     # swing the hand out/forward, never across the face
        if np.sign(du)!=pref and abs(du)>25: du-=360*np.sign(du)
        if np.sign(dfw)!=pref and abs(dfw)>25 and side: dfw-=360*np.sign(dfw)
        return wu*du+wf*dfw if wu>=0 else wu*abs(du)*np.sign(du)
    lean=[3,-5,-8,-9,6,12,8,3][i]; pose={'spine':P(f*lean if side else 0,0,[4,0,-2,-2,2,5,4,1][i],1,1 if side else [.98,1,1.01,1.01,.99,.97,.98,.99][i]),
          'head':P(f*.6*lean if side else 0,0,0 if side else [1,-2,-3,-3,1,3,2,0][i]),'legL':P(),'legR':P(),'hem':P(-f*[1,-2,-3,-3,3,5,3,1][i] if side else 0)}
    a=tgt('SA','HA'); b=tgt('SB','HB'); pose['armA']=P(a); pose['propA']=P(-.6*a); pose['armB']=P(b)
    def fx(acc,M,F):
        ha=rig.pt(M,'armA',L['HA']); hb=rig.pt(M,'armB',L['HB']); c=(ha+hb)/2
        if i in(1,2,3,4):
            r=[0,8,14,19,17][i]; off=np.array([0,-r*1.1]) if i<4 else np.array([(f if side else 0)*14,0])
            q=c+off; q[1]=max(q[1],getattr(rig,'ylim',-1e9)+r+6); F.orb(q,r,smoke=False); off=q-c
            if i==3:
                for j in range(4): a_=j*1.57+.4; F.bolt(c+off,c+off+np.array([math.cos(a_),math.sin(a_)])*(r+16),3,seed=j+50,jag=5)
        if i in(5,6):
            if side: o=c+np.array([f*[0,0,0,0,0,70,140][i],-6]); F.streak(c,o,[12,8][i-5],glow=1); F.orb(o,[16,11][i-5],smoke=False)
            elif v=='front': o=c+np.array([0,10]); F.orb(o,[30,20][i-5],smoke=False,glow=[1.,.6][i-5])
            else: o=c+np.array([0,-[30,55][i-5]]); F.orb(o,[12,7][i-5],smoke=False)
            if i==5:
                for j in range(6): a_=j*1.05; F.bolt(c,c+np.array([math.cos(a_),math.sin(a_)])*22,3,seed=j+70,jag=4)
        if i==7: F.orb(c,5,smoke=False,glow=.5)
    return pose,fx
CLIPS={'necro':{'walk':necro_walk,'attack':necro_attack},'sorc':{'walk':sorc_walk,'attack':sorc_attack}}

# ---------------- fit to ArtBot's cell + bake ----------------
def tile(img,fr,cw,ch,cols): return img[(fr//cols)*ch:(fr//cols+1)*ch,(fr%cols)*cw:(fr%cols+1)*cw]
def mc(fn,a):   # apply a cv2 op to an N-channel float image in <=4-channel chunks
    out=[]
    for i in range(0,a.shape[2],4):
        r=fn(np.ascontiguousarray(a[...,i:i+4])); out.append(r.reshape(r.shape[0],r.shape[1],-1))
    return np.concatenate(out,2)
def to_cell(acc,s,ox,oy,cw,ch,scale=1.):
    k=s*scale; W,H=round(cw*scale),round(ch*scale)
    pre=mc(lambda x: cv2.resize(x,(max(1,round(acc.shape[1]*k)),max(1,round(acc.shape[0]*k))),interpolation=cv2.INTER_AREA),acc)
    kx=pre.shape[1]/acc.shape[1]; ky=pre.shape[0]/acc.shape[0]
    M=np.array([[k/kx,0,ox*scale],[0,k/ky,oy*scale]],np.float32)
    return mc(lambda x: cv2.warpAffine(x,M,(W,H),flags=cv2.INTER_LINEAR,borderValue=0),pre)
def bake(char,views,dry=False,outdbg=None):
    root=os.path.join(PL,char); kind=LM[char]['kind']; rep={}
    for v in views:
        rig=Rig(char,v); d=rig.dir; m=json.load(open(f'{d}/frames.json')); cw,ch=m['cell']; cols=m['cols']
        Aat=np.asarray(Image.open(f'{d}/atlas_albedo.webp').convert('RGBA')).astype(np.float32)/255
        ref=tile(Aat,m['clips']['idle']['start'],cw,ch,cols)
        rest,_=rig.render({}); ra=rest[...,3]
        ys,xs=np.where(ra>.5); ry,rx=np.where(ref[...,3]>.5)
        s=(ry.max()-ry.min()+1)/(ys.max()-ys.min()+1); ox=rx.min()-xs.min()*s; oy=ry.max()+1-(ys.max()+1)*s
        best=None
        for dx in np.arange(-2,2.01,.5):
            for dy in np.arange(-1.5,1.51,.5):
                c=to_cell(rest,s,ox+dx,oy+dy,cw,ch); iou=((c[...,3]>.5)&(ref[...,3]>.5)).sum()/max(((c[...,3]>.5)|(ref[...,3]>.5)).sum(),1)
                if best is None or iou>best[0]: best=(iou,dx,dy)
        ox+=best[1]; oy+=best[2]; c=to_cell(rest,s,ox,oy,cw,ch)
        mk=(c[...,3]>.9)&(ref[...,3]>.9); X=np.c_[c[mk][:,:3]/c[mk][:,3:4],np.ones(mk.sum())]; Y=ref[mk][:,:3]
        CM=np.linalg.lstsq(X,Y,rcond=None)[0]
        Eat=np.asarray(Image.open(f'{d}/atlas_emissive.webp').convert('RGB')).astype(np.float32)/255; eref=tile(Eat,m['clips']['idle']['start'],cw//2,ch//2,cols)
        ce=to_cell(rest,s,ox,oy,cw,ch,.5)[...,7:10]; ek=float(np.percentile(eref,99.5)/max(np.percentile(ce,99.5),1e-6)); ek=min(ek,1.)
        rig.ylim=(10-oy)/s
        rep[v]=dict(scale=round(s,4),iou=round(float(best[0]),3),emk=round(ek,3))
        tiles={}
        for clip in ('walk','attack'):
            fn=CLIPS[kind][clip]; cm=m['clips'][clip]; assert cm['count']==NF,(clip,cm)
            for i in range(NF):
                pose,fx=fn(rig,i); acc,M=rig.render(pose)
                acc[...,7:]*=ek
                if fx:
                    F=FX(rig.H,rig.Wd,PAL[kind]); fx(acc,M,F); acc=F.apply(acc)
                acc[...,:3]=np.clip(np.einsum('hwc,cd->hwd',np.dstack([acc[...,:3],acc[...,3:4]]),CM),0,None)*(1 if True else 0)
                full=to_cell(acc,s,ox,oy,cw,ch); half=to_cell(acc,s,ox,oy,cw,ch,.5)
                full=mc(lambda x: cv2.GaussianBlur(x,(0,0),.45),full)   # ArtBot's tiles are a touch softer
                mg=np.ones((ch,cw),np.float32); mg[:8]=0; mg[:,:8]=0; mg[:,cw-8:]=0; mg=cv2.GaussianBlur(mg,(5,5),1.2); full*=mg[...,None]
                mh=cv2.resize(mg,(cw//2,ch//2),interpolation=cv2.INTER_AREA); half*=mh[...,None]
                tiles[cm['start']+i]=(full,half)
        if outdbg: np.save(f'{outdbg}/{char}_{v}.npy',np.array([tiles[k][0] for k in sorted(tiles)]))
        if dry: continue
        write(d,m,tiles)
    return rep
def unpm(t):
    a=t[...,3:4]; return np.dstack([np.clip(t[...,:3]/np.maximum(a,1e-4),0,1),a])
def write(d,m,tiles):
    cw,ch=m['cell']; cols=m['cols']
    pm=json.load(open(f'{d}/phone/frames.json')); pw,ph=pm['cell']
    for sub,cell,scl in (('',(cw,ch),1),('phone/',(pw,ph),pw/cw)):
        A=np.asarray(Image.open(f'{d}/{sub}atlas_albedo.webp').convert('RGBA')).copy(); Nn=np.asarray(Image.open(f'{d}/{sub}atlas_normal.webp').convert('RGB')).copy(); Ee=np.asarray(Image.open(f'{d}/{sub}atlas_emissive.webp').convert('RGB')).copy()
        cW,cH=cell; nW,nH=Nn.shape[1]//cols,Nn.shape[0]//m['rows']
        for fr,(full,half) in tiles.items():
            t=full if scl==1 else mc(lambda x: cv2.resize(x,(cW,cH),interpolation=cv2.INTER_AREA),full)
            u=unpm(t); r,c=fr//cols,fr%cols
            A[r*cH:(r+1)*cH,c*cW:(c+1)*cW]=(u*255+.5).astype(np.uint8)
            h=mc(lambda x: cv2.resize(x,(nW,nH),interpolation=cv2.INTER_AREA),half) if half.shape[:2]!=(nH,nW) else half
            a=h[...,3:4]; nn=h[...,4:7]/np.maximum(a,1e-4)*(a>1e-3)+np.array([.5,.5,1.])*(a<=1e-3)
            Nn[r*nH:(r+1)*nH,c*nW:(c+1)*nW]=(np.clip(nn,0,1)*255+.5).astype(np.uint8); Ee[r*nH:(r+1)*nH,c*nW:(c+1)*nW]=(np.clip(h[...,7:10],0,1)*255+.5).astype(np.uint8)
        for f,im,(qs,aq) in ((f'{d}/{sub}atlas_albedo.webp',Image.fromarray(A,'RGBA'),QA['albedo']),(f'{d}/{sub}atlas_normal.webp',Image.fromarray(Nn),QA['aux']),(f'{d}/{sub}atlas_emissive.webp',Image.fromarray(Ee),QA['aux'])):
            save_like(f,im,qs,aq)
QA={'albedo':([92,88,84,80,76,72,68,64,60],30),'aux':([90,85,80,75,70,65,60,55,50],None)}
def save_like(f,im,qs,aq):
    """re-encode at the highest quality whose size stays within ~8% of ArtBot's original file (keeps the per-view byte budget)"""
    import io
    orig=os.path.getsize(f); best=None
    for q in qs:
        b=io.BytesIO(); im.save(b,'WEBP',quality=q,method=6,**({'alpha_quality':aq} if aq else {}))
        best=(q,b.getvalue())
        if len(best[1])<=orig*1.08: break
    open(f,'wb').write(best[1]); QLOG.append((os.path.relpath(f,PL),orig,len(best[1]),best[0]))
QLOG=[]
if __name__=='__main__':
    a=[x for x in sys.argv[1:] if not x.startswith('--')]; char=a[0]; views=(a[1] if len(a)>1 else 'front,34,side,back').split(',')
    dbg=os.environ.get('AB2_DBG'); print(json.dumps(bake(char,views,'--dry' in sys.argv,dbg))); print(json.dumps(QLOG))
