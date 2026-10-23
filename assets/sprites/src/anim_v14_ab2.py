"""Artbot2 v14: bigger, readable WALK cycles for the player necromancer / sorcerer (M+F) + a small sorcerer midtone lift.
usage: anim_v14_ab2.py <char> [views=front,34,side,back] [--dry]
Reuses the v13 cut-out rig (anim_v13_ab2.Rig / FX / to_cell / write) but only rebakes the WALK tiles 6-13 (full + phone,
albedo/normal/emissive). Attack tiles 20-27 keep their v13 art; for the sorcerer they only get the same midtone lift.
Necromancer: limping plant-and-drag - staff planted ahead then dragged back (>=28 deg swing), deep hunched head bob,
  robe hem kicks open so one foot then the other shows. Sorcerer: glide - hem sway, alternating book/free-hand swing,
  rise and fall. Side-view walk silhouette IoU vs walk frame 0 (ArtBot's v57_pack metric, alpha>60) target <= 0.6."""
import sys,os,json,math,numpy as np,cv2
from PIL import Image
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import anim_v13_ab2 as B
from anim_v13_ab2 import P,NF,Rig,FX,PAL,LM,tile,mc,to_cell,unpm
LEAN={'necromancer_f':.72}
LIFT={'sorcerer':.042,'sorcerer_f':.036}
def lift(rgb,k):   # midtone lift: +k*4c(1-c) (0 at black/white, +k at 0.5)
    return np.clip(rgb+k*4*rgb*(1-rgb),0,1)

def necro_walk(rig,i):
    """limping plant-and-drag. period-8 'cos' terms (staff, hunch, rock, bob) make frame 4 the opposite of frame 0;
    'sin' terms (stride / hem kick / lantern) make frames 1,7 and 3,5 differ."""
    f=rig.fwd; v=rig.view; ph=2*math.pi*i/NF; sn,c=math.sin(ph),math.cos(ph)
    side=v in('34','side'); k=1. if v=='side' else .62
    stf=14.5*c+1.5                          # staff about the hand (+ = bottom ahead / planted, - = dragged behind) : 29 deg
    lft=max(0,math.sin(ph-math.pi*1.25))*12 # staff lifted while it swings through (frames 5-7)
    bob=7-11*c                              # + = down: deep hunch at frame 4, tall at frame 0
    pose={}
    if side:
        A=rig.ampl if hasattr(rig,'ampl') else 1.
        Ln=LEAN.get(rig.char,1.)
        pose['_G']=rock(rig,f*k*A*Ln*(3-6*c),0,0)
        pose['spine']=P(f*k*A*Ln*(9-8*c),0,bob)
        pose['head']=P(f*k*A*(5-7*Ln*c+3*sn),0,bob*.25)
        hm=float(os.environ.get('NHEM',20))*A*sn; sp_=float(os.environ.get('NSPL',28))*A*sn   # robe swings with the stride, feet split under it
        pose['hem']=P(-f*k*hm); pose['legL']=P(-f*k*(hm+sp_)); pose['legR']=P(-f*k*(hm-sp_))
        pose['armA']=P(0); pose['propA']=P(f*stf*k*-1,0,-lft)
        pose['armB']=P(f*k*8*sn); pose['propB']=P(f*k*14*math.sin(ph-1.3))
    else:
        o=1 if v=='front' else -1
        sw=o*7*sn
        pose['spine']=P(sw,0,bob*.9+4,1,1-.003*bob)
        pose['head']=P(-sw*.5+o*5*math.sin(ph-.8),0,bob*.35)
        pose['legL']=P(0,0,-18*max(0,sn)**1.3); pose['legR']=P(0,0,-18*max(0,-sn)**1.3)
        pose['hem']=P(o*7*sn,o*5*sn)
        rs=1 if rig.L['HA'][0]<rig.L['SA'][0] else -1
        pose['armA']=P(-.6*sw); pose['propA']=P(.6*sw+o*rs*.55*stf,0,-lft)
        pose['armB']=P(-.5*sw+5*math.sin(ph-.6)); pose['propB']=P(12*math.sin(ph-1.2))
    for _ in range(12):   # keep the staff top inside the cell
        if rig.pt(rig.world(pose),'propA',rig.L['ST']-[0,22])[1]>=getattr(rig,'ylim',-1e9): break
        r,tx,ty,sx,sy=pose['propA']; pose['propA']=(r*.85,tx,ty,sx,sy)
    return pose,[]

def sorc_walk(rig,i):
    """glide: hem sway + stride under the robe (sin), book/free hand swing alternating (cos / sin), rise & fall (2x per cycle)"""
    f=rig.fwd; v=rig.view; ph=2*math.pi*i/NF; sn,c=math.sin(ph),math.cos(ph); side=v in('34','side'); k=1. if v=='side' else .62
    rise=-7*math.cos(2*ph)-2
    free=rig.char.endswith('_f') or v=='back'
    A=rig.ampl if hasattr(rig,'ampl') else 1.
    pose={}
    if side:
        pose['_G']=rock(rig,f*k*A*(float(os.environ.get('SRK0',2.5))+float(os.environ.get('SRK1',1.0))*c),f*k*A*float(os.environ.get('SSRG',10))*c)   # glide: lean + small surge ahead at frame 0, settling back by frame 4
        pose['spine']=P(f*k*A*(3+2*c-float(os.environ.get('SSP',4))*sn),0,rise)
        pose['head']=P(f*k*(-2*sn),0,0)
        hm=float(os.environ.get('SHEM',40))*A*sn; sp_=float(os.environ.get('SSPL',24))*A*sn
        pose['hem']=P(-f*k*hm); pose['legL']=P(-f*k*(.5*hm+sp_),0,rise*.4); pose['legR']=P(-f*k*(.5*hm-sp_),0,rise*.4)
        bA=float(os.environ.get('SBK',26))
        pose['armA']=P(-f*k*A*(bA*.45-bA*.7*c)); pose['propA']=P(f*k*A*float(os.environ.get('SBT',12))*sn)     # book lifts forward on one step, drops to the hip on the other, tilting as it goes
        pose['armB']=P(f*k*A*(30 if free else 18)*(.3-c))
    else:
        o=1 if v=='front' else -1
        pose['spine']=P(o*4*math.sin(ph-.4),0,rise)
        pose['head']=P(-o*2*math.sin(ph-.4))
        pose['legL']=P(0,-3*sn,-10*max(0,sn)); pose['legR']=P(0,-3*sn,-10*max(0,-sn))
        pose['hem']=P(o*11*math.sin(ph-.9),o*6*math.sin(ph-.9))
        pose['armA']=P(7*c); pose['propA']=P(-4*c,0,5*sn)
        pose['armB']=P((16 if free else 7)*math.sin(ph+math.pi)*o)
    return pose,[]
WALK={'necro':necro_walk,'sorc':sorc_walk}
def _world(s,pose):
    M={}; g=pose.get('_G')
    if g:
        deg,cx,cy,tx,ty=g; Gm=B.T(tx,ty)@B.T(cx,cy)@B.R(deg)@B.T(-cx,-cy)
    else: Gm=np.eye(3)
    for n in s.names:
        par,j,_,_,_=s.B[n]; r,tx,ty,sx,sy=pose.get(n,(0,0,0,1,1))
        Lc=B.T(tx,ty)@B.T(*j)@B.R(r)@B.Sc(sx,sy)@B.T(*(-j)); M[n]=(M[par]@Lc) if par else Gm@Lc
    return M
Rig.world=_world
def rock(rig,deg,tx=0,ty=0):
    L=rig.L; return (deg,(L['FL'][0]+L['FR'][0])/2,L['G']+0.,tx,ty)

def iou(a,b): a=a>60/255; b=b>60/255; return float((a&b).sum()/max(1,(a|b).sum()))
def bake(char,views,dry=False,outdbg=None):
    kind=LM[char]['kind']; rep={}; k_l=LIFT.get(char,0)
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
                c=to_cell(rest,s,ox+dx,oy+dy,cw,ch); io=((c[...,3]>.5)&(ref[...,3]>.5)).sum()/max(((c[...,3]>.5)|(ref[...,3]>.5)).sum(),1)
                if best is None or io>best[0]: best=(io,dx,dy)
        ox+=best[1]; oy+=best[2]; c=to_cell(rest,s,ox,oy,cw,ch)
        mk=(c[...,3]>.9)&(ref[...,3]>.9); X=np.c_[c[mk][:,:3]/c[mk][:,3:4],np.ones(mk.sum())]; Y=ref[mk][:,:3]
        CM=np.linalg.lstsq(X,Y,rcond=None)[0]
        Eat=np.asarray(Image.open(f'{d}/atlas_emissive.webp').convert('RGB')).astype(np.float32)/255; eref=tile(Eat,m['clips']['idle']['start'],cw//2,ch//2,cols)
        ce=to_cell(rest,s,ox,oy,cw,ch,.5)[...,7:10]; ek=min(float(np.percentile(eref,99.5)/max(np.percentile(ce,99.5),1e-6)),1.)
        rig.ylim=(10-oy)/s
        tiles={}; cm=m['clips']['walk']; assert cm['count']==NF
        for i in range(NF):
            pose,_=WALK[kind](rig,i); acc,M=rig.render(pose); acc[...,7:]*=ek
            acc[...,:3]=np.clip(np.einsum('hwc,cd->hwd',np.dstack([acc[...,:3],acc[...,3:4]]),CM),0,None)
            if k_l:   # lift on straight (un-premultiplied) colour
                a=acc[...,3:4]; acc[...,:3]=lift(acc[...,:3]/np.maximum(a,1e-4),k_l)*a
            full=to_cell(acc,s,ox,oy,cw,ch); half=to_cell(acc,s,ox,oy,cw,ch,.5)
            full=mc(lambda x: cv2.GaussianBlur(x,(0,0),.45),full)
            mg=np.ones((ch,cw),np.float32); mg[:8]=0; mg[:,:8]=0; mg[:,cw-8:]=0; mg=cv2.GaussianBlur(mg,(5,5),1.2); full*=mg[...,None]
            mh=cv2.resize(mg,(cw//2,ch//2),interpolation=cv2.INTER_AREA); half*=mh[...,None]
            tiles[cm['start']+i]=(full,half)
        ks=sorted(tiles); al=[np.clip(tiles[k][0][...,3],0,1) for k in ks]
        r=[round(iou(al[0],a),3) for a in al]
        rep[v]=dict(fit_iou=round(float(best[0]),3),walk_iou_vs_f0=r,max=max(r[1:]),mean=round(float(np.mean(r[1:])),3))
        if outdbg: np.save(f'{outdbg}/{char}_{v}.npy',np.array([tiles[k][0] for k in ks]))
        if dry: continue
        if k_l: tiles.update(lift_existing(d,m,'attack',k_l))
        B.write(d,m,tiles)
    return rep
def lift_existing(d,m,clip,k):
    """re-read the current (v13) attack tiles from the full-res atlases and return them lifted, in write()'s tile format"""
    import subprocess,io
    cw,ch=m['cell']; cols=m['cols']; ref=os.environ.get('AB2_ATTACK_REF','1e07a6a')   # always lift the committed v13 tiles (never compound on re-runs)
    rel=os.path.relpath(d,os.path.join(B.HERE,'..','..','..'))
    def ld(f,mode): return np.asarray(Image.open(io.BytesIO(subprocess.run(['git','show',f'{ref}:{rel}/{f}'],capture_output=True,check=True,cwd=B.HERE).stdout)).convert(mode)).astype(np.float32)/255
    A=ld('atlas_albedo.webp','RGBA'); N=ld('atlas_normal.webp','RGB'); E=ld('atlas_emissive.webp','RGB')
    out={}; c=m['clips'][clip]
    for fr in range(c['start'],c['start']+c['count']):
        t=tile(A,fr,cw,ch,cols).copy(); a=t[...,3:4]; rgb=lift(t[...,:3],k)*a
        n=tile(N,fr,cw//2,ch//2,cols); e=tile(E,fr,cw//2,ch//2,cols)
        ah=cv2.resize(t[...,3],(cw//2,ch//2),interpolation=cv2.INTER_AREA)[...,None]
        full=np.dstack([rgb,a,np.zeros((ch,cw,6),np.float32)])
        half=np.dstack([np.zeros((ch//2,cw//2,3),np.float32),ah,n*ah,e])
        out[fr]=(full,half)
    return out
if __name__=='__main__':
    a=[x for x in sys.argv[1:] if not x.startswith('--')]; char=a[0]; views=(a[1] if len(a)>1 else 'front,34,side,back').split(',')
    print(json.dumps(bake(char,views,'--dry' in sys.argv,os.environ.get('AB2_DBG')))); print(json.dumps(B.QLOG))
