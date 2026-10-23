"""Artbot2 v15: upright walk fix for the player necromancer / sorcerer (M+F), feet lock, necromancer_f attack ring fix.
usage: anim_v15_ab2.py <char> [views=front,34,side,back] [--dry]
Builds on anim_v13_ab2 (cut-out rig) + anim_v14_ab2 (global transform support), but:
 - no whole-body rock: the hips and legs stay upright. Only the spine (head + shoulders, pivot at the waist) bends.
   Necromancer hunch is 10-12 deg or less; sorcerer stays within about 3 deg. The motion comes from the legs, hem, staff/book and arms.
 - feet lock: every walk tile is shifted vertically so its lowest opaque row sits on idle frame 0's (= the feet pivot).
 - necromancer_f attack tiles 25-27: body feet-locked and the ground ring flattened/raised so it no longer dips below the pivot.
 - no midtone lift here (the v14 sorcerer lift is dropped); colour is matched afterwards by grade_v15_ab2.py.
Run on ungraded atlases (run_v15.sh restores the base atlases first) because the colour fit uses idle frame 0."""
import sys,os,json,math,numpy as np,cv2
from PIL import Image
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import anim_v13_ab2 as B
import anim_v14_ab2 as V          # patches Rig.world with the global '_G' transform
from anim_v13_ab2 import P,NF,Rig,FX,PAL,LM,tile,mc,to_cell
PRM=json.loads(os.environ.get('AB2_V15','{}'))
# walk parameters tuned per character (hill-climb on side-view overlap vs frame 0, lean caps 12 deg necro / 3 deg sorcerer)
TUNED={
"necromancer": {
"str": 7.77,
"hem": 16,
"lx": 60.77,
"hx": 25.7,
"lup": 0,
"stf": 36.14,
"arA": 25.48,
"arB": 47.1,
"lan": 36.4,
"bob1": 10.78,
"bob2": 3.5,
"lph": 3.48,
"sph": 4.82,
"aph": 5.06,
"bph": 1.9,
"surge": 22,
"gph": 4.6,
"sp0": 7.2,
"sp1": 2.15,
"k34": 1.0
},
"necromancer_f": {
"str": 7.77,
"hem": 16,
"lx": 60.77,
"hx": 25.7,
"lup": 0,
"stf": 36.14,
"arA": 25.48,
"arB": 47.1,
"lan": 36.4,
"bob1": 10.78,
"bob2": 3.5,
"lph": 3.48,
"sph": 4.82,
"aph": 5.06,
"bph": 1.9,
"surge": 22,
"gph": 4.6,
"sp0": 7.2,
"sp1": 2.15,
"k34": 1.0
},
"sorcerer": {
"str": 0,
"hem": 11.32,
"lx": 29.07,
"hx": 38.89,
"lup": 7.86,
"bk": 48,
"bt": 14.2,
"frf": 40,
"frm": 40,
"bob1": 7.17,
"lph": 0,
"kph": 3.91,
"fph": 3.43,
"bph": 1.21,
"gph": 4.42,
"surge": 28,
"bko": 0.3,
"sp1": 0.69,
"sp0": 0.52,
"k34": 1.0
},
"sorcerer_f": {
"str": 0.3,
"hem": 12.5,
"lx": 27.38,
"hx": 38.89,
"lup": 7.43,
"bk": 40.93,
"bt": 21.2,
"frf": 40,
"frm": 26.7,
"bob1": 5.96,
"lph": 0,
"kph": 3.9,
"fph": 2.96,
"bph": 1.11,
"gph": 4.28,
"surge": 26,
"bko": 0.3,
"sp1": 1,
"sp0": 0,
"k34": 1.0
}
}
CUR=[None]
def g(k,d): return float(PRM.get(k,TUNED.get(CUR[0],{}).get(k,d)))
HUNCH={'necromancer':1.,'necromancer_f':.9}

def necro_walk(rig,i):
    """hunched shuffle: staff planted ahead then dragged (40 deg swing), long stride under the robe, lantern swinging.
    The spine pivots at the waist: lean = 6..10 deg (head/shoulders only), the hips/legs are never rotated as a whole."""
    CUR[0]=rig.char; f=rig.fwd; v=rig.view; ph=2*math.pi*i/NF; sn,c=math.sin(ph),math.cos(ph)
    side=v in('34','side'); k=1. if v=='side' else g('k34',.75)
    stf=g('stf',20)*c+2
    def q(name,d): return math.cos(ph-g(name,d))
    lft=max(0,math.sin(ph-g('sph',0)-math.pi*1.25))*g('lft',14)
    bob=g('bob0',3)-g('bob1',6)*q('bph',0)+g('bob2',0)*math.cos(2*ph)
    pose={}
    if side:
        h=HUNCH.get(rig.char,1.)
        pose['spine']=P(f*k*h*(g('sp0',8)-g('sp1',2)*q('bph',0)),0,bob)
        pose['head']=P(f*k*h*(g('hd0',1)-g('hd1',1.5)*q('bph',0)+g('hd2',1.5)*sn),0,bob*.2)
        lq=q('lph',0); ls=math.sin(ph-g('lph',0))
        st=g('str',14)*lq; hm=g('hem',8)*lq; lx=g('lx',30)*lq; hx=g('hx',16)*lq; up=g('lup',14)   # feet slide along the ground (translation), the swinging foot lifts a little
        pose['hem']=P(-f*k*hm,f*k*hx,0)
        pose['legL']=P(-f*k*st,f*k*lx,-up*max(0,ls)); pose['legR']=P(f*k*st,-f*k*lx,-up*max(0,-ls))
        sq=q('sph',0); aq=q('aph',0)
        pose['armA']=P(f*k*g('arA',10)*sq); pose['propA']=P(-f*k*g('stf',20)*sq-f*k*g('arA',10)*sq-f*k*2,0,-lft)
        pose['armB']=P(-f*k*g('arB',16)*aq); pose['propB']=P(f*k*g('lan',16)*q('aph',0)*0+f*k*g('lan',16)*math.cos(ph-g('aph',0)-1.3))
        pose['_G']=(0,0,0,f*k*g('surge',0)*q('gph',0),0)
    else:
        o=1 if v=='front' else -1
        sw=o*g('fsw',5)*sn
        pose['spine']=P(sw,0,bob*.9+2,1,1-.003*bob)
        pose['head']=P(-sw*.5+o*4*math.sin(ph-.8),0,bob*.3)
        pose['legL']=P(0,0,-g('flift',16)*max(0,sn)**1.3); pose['legR']=P(0,0,-g('flift',16)*max(0,-sn)**1.3)
        pose['hem']=P(o*7*sn,o*5*sn)
        rs=1 if rig.L['HA'][0]<rig.L['SA'][0] else -1
        pose['armA']=P(-.6*sw); pose['propA']=P(.6*sw+o*rs*.55*stf,0,-lft)
        pose['armB']=P(-.5*sw+6*math.sin(ph-.6)); pose['propB']=P(14*math.sin(ph-1.2))
    for _ in range(12):
        if rig.pt(rig.world(pose),'propA',rig.L['ST']-[0,22])[1]>=getattr(rig,'ylim',-1e9): break
        r,tx,ty,sx,sy=pose['propA']; pose['propA']=(r*.85,tx,ty,sx,sy)
    return pose,[]

def sorc_walk(rig,i):
    """upright glide: stride + hem sway under the robe, book arm and free arm swinging in opposition, small rise and fall.
    Spine lean stays within about 3 deg."""
    CUR[0]=rig.char; f=rig.fwd; v=rig.view; ph=2*math.pi*i/NF; sn,c=math.sin(ph),math.cos(ph); side=v in('34','side'); k=1. if v=='side' else g('k34',.75)
    rise=-g('rise',3)*math.cos(2*ph)
    free=rig.char.endswith('_f') or v=='back'
    pose={}
    if side:
        def q(name,d): return math.cos(ph-g(name,d))
        bq=q('bph',0)
        pose['spine']=P(f*k*(g('sp0',1.5)-g('sp1',1.)*bq),0,rise-g('bob1',3)*bq)
        pose['head']=P(f*k*(-g('hd',2)*sn),0,0)
        lq=q('lph',0); ls=math.sin(ph-g('lph',0))
        st=g('str',6)*lq; hm=g('hem',10)*lq; lx=g('lx',40)*lq; hx=g('hx',20)*lq; up=g('lup',4)
        pose['hem']=P(-f*k*hm,f*k*hx,0)
        pose['legL']=P(-f*k*st,f*k*lx,-up*max(0,ls)); pose['legR']=P(f*k*st,-f*k*lx,-up*max(0,-ls))
        bq2=q('kph',0)
        pose['armA']=P(-f*k*g('bk',30)*(g('bko',.2)-bq2)); pose['propA']=P(f*k*g('bt',14)*math.sin(ph-g('kph',0)))
        pose['armB']=P(f*k*(g('frf',34) if free else g('frm',24))*(.2-q('fph',0)))
        pose['_G']=(0,0,0,f*k*g('surge',0)*q('gph',0),0)
    else:
        o=1 if v=='front' else -1
        pose['spine']=P(o*3*math.sin(ph-.4),0,rise)
        pose['head']=P(-o*2*math.sin(ph-.4))
        pose['legL']=P(0,-3*sn,-g('flift',10)*max(0,sn)); pose['legR']=P(0,-3*sn,-g('flift',10)*max(0,-sn))
        pose['hem']=P(o*11*math.sin(ph-.9),o*6*math.sin(ph-.9))
        pose['armA']=P(9*c); pose['propA']=P(-5*c,0,5*sn)
        pose['armB']=P((18 if free else 9)*math.sin(ph+math.pi)*o)
    return pose,[]
WALK={'necro':necro_walk,'sorc':sorc_walk}

class FXg(FX):
    """ground ring sitting ON the ground line (flatter, centre raised so the near edge stops at the feet pivot)"""
    def ring(s,c,rx,ry,w,glow=1.):
        ry=rx*.18; x=c[0]; cy=s.gnd-ry-w*.6-1
        FX.ring(s,(x,cy),rx,ry,w,glow)

def bottom(a):
    rows=np.where((a>.5).sum(1)>=2)[0]; return int(rows.max()) if len(rows) else -1
def iou(a,b): a=a>60/255; b=b>60/255; return float((a&b).sum()/max(1,(a|b).sum()))
def lean(rig,pose):
    """rig-space lean of the body parts vs rest, + = forward (degrees). trunk = waist->neck, head = waist->head top,
    hips = waist->mid feet (0 = upright: the lower body is never rotated as a whole)."""
    M=rig.world(pose); L=rig.L; W=L['W']; fwd=rig.fwd if rig.fwd else 1
    def a(bone,p,base):
        q=rig.pt(M,bone,p)-rig.pt(M,'spine' if base=='W' else bone,W); r=np.array(p,float)-W
        return fwd*-(math.degrees(math.atan2(q[0],-q[1]))-math.degrees(math.atan2(r[0],-r[1])))
    gm=M['legL']; mid=(L['FL']+L['FR'])/2
    return dict(trunk=round(a('spine',L['N'],'W'),1),head=round(a('head',L['H'],'W'),1))

def fit(rig,m,d):
    cw,ch=m['cell']; cols=m['cols']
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
    return s,ox,oy,CM,ek,bottom(ref[...,3]),float(best[0])
def finish(acc,s,ox,oy,cw,ch):
    full=to_cell(acc,s,ox,oy,cw,ch); half=to_cell(acc,s,ox,oy,cw,ch,.5)
    full=mc(lambda x: cv2.GaussianBlur(x,(0,0),.45),full)
    mg=np.ones((ch,cw),np.float32); mg[:8]=0; mg[:,:8]=0; mg[:,cw-8:]=0; mg=cv2.GaussianBlur(mg,(5,5),1.2); full*=mg[...,None]
    mh=cv2.resize(mg,(cw//2,ch//2),interpolation=cv2.INTER_AREA); half*=mh[...,None]
    return full,half
def locked(acc,body_a,s,ox,oy,cw,ch,ref_bot):
    """feet lock: shift so the body's lowest opaque row = idle frame 0's lowest row"""
    dy=0.
    for _ in range(3):
        b=bottom(np.clip(to_cell(body_a[...,None],s,ox,oy+dy,cw,ch)[...,0],0,1))
        if b==ref_bot: break
        dy+=ref_bot-b
    return finish(acc,s,ox,oy+dy,cw,ch),dy
def bake(char,views,dry=False,outdbg=None,attack_fix=None):
    kind=LM[char]['kind']; rep={}
    for v in views:
        rig=Rig(char,v); d=rig.dir; m=json.load(open(f'{d}/frames.json')); cw,ch=m['cell']
        s,ox,oy,CM,ek,rb,fi=fit(rig,m,d); rig.ylim=(10-oy)/s
        def col(acc):
            acc[...,7:]*=ek; acc[...,:3]=np.clip(np.einsum('hwc,cd->hwd',np.dstack([acc[...,:3],acc[...,3:4]]),CM),0,None); return acc
        tiles={}; cm=m['clips']['walk']; assert cm['count']==NF; ln=[]; shifts=[]
        for i in range(NF):
            pose,_=WALK[kind](rig,i); acc,M=rig.render(pose); acc=col(acc)
            (full,half),dy=locked(acc,acc[...,3],s,ox,oy,cw,ch,rb); tiles[cm['start']+i]=(full,half); shifts.append(round(dy,1))
            ln.append(lean(rig,pose))
        ks=sorted(tiles); al=[np.clip(tiles[k][0][...,3],0,1) for k in ks]; r=[round(iou(al[0],a),3) for a in al]
        rep[v]=dict(fit_iou=round(fi,3),walk_iou_vs_f0=r,max=max(r[1:]),mean=round(float(np.mean(r[1:])),3),
                    feet_off=[(m['pivot_px'][1]-bottom(a)) for a in al],ref_off=m['pivot_px'][1]-rb,lock_dy=shifts,
                    trunk_lean=[x['trunk'] for x in ln],head_lean=[x['head'] for x in ln])
        if attack_fix:
            ca=m['clips']['attack']
            for i in attack_fix:
                pose,fx=B.necro_attack(rig,i); acc,M=rig.render(pose); body=acc[...,3].copy()
                F=FXg(rig.H,rig.Wd,PAL[kind]); F.gnd=rig.L['G']; fx(acc,M,F); acc=F.apply(acc); acc=col(acc)
                (full,half),dy=locked(acc,body,s,ox,oy,cw,ch,rb); tiles[ca['start']+i]=(full,half)
                rep[v].setdefault('attack_fix',{})[ca['start']+i]=dict(lock_dy=round(dy,1),off=m['pivot_px'][1]-bottom(np.clip(full[...,3],0,1)))
        if outdbg: np.save(f'{outdbg}/{char}_{v}.npy',np.array([tiles[k][0] for k in ks]))
        if dry: continue
        B.write(d,m,tiles)
    return rep
if __name__=='__main__':
    a=[x for x in sys.argv[1:] if not x.startswith('--')]; char=a[0]; views=(a[1] if len(a)>1 else 'front,34,side,back').split(',')
    af=[5,6,7] if (char=='necromancer_f' and '--no-attack' not in sys.argv) else None
    print(json.dumps(bake(char,views,'--dry' in sys.argv,os.environ.get('AB2_DBG'),af)))
