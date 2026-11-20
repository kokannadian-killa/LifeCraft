# v65 raven clip definitions: pure python -> pose dicts per frame. Every looping clip is a function of
# phase u=i/N built only from periodic terms (sin/cos/von-Mises bumps of 2*pi*u), so frame N == frame 0 exactly.
import math, copy, os
TAU=2*math.pi; sin=math.sin; cos=math.cos
def vm(u,c,k=6.): return math.exp(k*(cos(TAU*(u-c))-1))          # periodic bump, peak 1 at u=c
def ss(x): x=min(1,max(0,x)); return x*x*(3-2*x)
def lerp(a,b,t):
    if isinstance(a,dict): return {k:lerp(a[k],b[k],t) for k in a}
    if isinstance(a,(list,tuple)): return type(a)(lerp(x,y,t) for x,y in zip(a,b))
    return a+(b-a)*t
LEG_TUCK=dict(tib=-62,tar=-38,foot=-55,ik=0.,fx=.02,gz=-.115)
LEG_PERCH=dict(tib=0,tar=0,foot=0,ik=1.,fx=.02,gz=-.115)
H_PERCH=.115  # body-centre height above the perch (feet) in the perch pose, metres
BP,NP,HP=[float(x) for x in os.environ.get('RAVEN_PERCH','48,-20,-16').split(',')]   # v65b perched posture: body pitched ~40 deg (ravens perch fairly upright), neck+head bring the head back level
# v65e: perched pose via RAVEN_PERCH (default set below after tuning); head raised so the bill axis points forward, only slightly down
def wing_fold(S='R'):
    # v65c: sweep 68.7->78 + wrist 175.7->179 lays the folded wings onto the back so the primaries cross over the tail;
    # the left hand sits a touch higher (wrist/hd_bend) so the crossing tips layer instead of intersecting
    return dict(flap=-14.9,twist=36.6,sweep=78.,elbow=159.6,el_bend=4.8,fa_twist=16.6,wrist=179.+(1.5 if S=='L' else 0),hd_bend=2.1+(1.5 if S=='L' else 0),hd_twist=-45.1,fan=0.,curl=0,ftwist=0,fold=1.,sec_curl=0,flutter=[0]*10)  # fitted by fold_opt.py
def wing_open(**k):
    w=dict(flap=4,twist=0,sweep=0,elbow=0,el_bend=0,fa_twist=0,wrist=0,hd_bend=0,hd_twist=0,fan=1.,curl=6,ftwist=0,fold=0.,sec_curl=0,flutter=[0]*10); w.update(k); return w
def base_perch():
    return dict(body=[BP,0,0],bx=0,bz=0,by=0,neck=[NP,0],head=[HP,0,0],jaw=0,hackle=.35,tail=[6,0,0,.06],slim=1.,
                wingL=wing_fold('L'),wingR=wing_fold('R'),legL=dict(LEG_PERCH),legR=dict(LEG_PERCH))
def base_flight():
    return dict(body=[4,0,0],bx=0,bz=0,by=0,neck=[-2,0],head=[-3,0,0],jaw=0,hackle=0,tail=[0,0,0,.45],slim=0.,
                wingL=wing_open(),wingR=wing_open(),legL=dict(LEG_TUCK),legR=dict(LEG_TUCK))
def both(P,**k):
    for S in 'LR': P['wing'+S].update(copy.deepcopy(k))
    return P
def wing_lift():   # fold lifted off the back, hand still closed (first stage of opening)
    w=wing_fold(); w.update(flap=6,twist=22,sweep=50,elbow=138,el_bend=3,fa_twist=10,wrist=150,hd_bend=0,hd_twist=-30,fan=.1,fold=.8); return w
def wing_half():   # arm half extended, hand half spread (balance pose)
    return wing_open(flap=34,twist=8,sweep=24,elbow=82,el_bend=0,fa_twist=4,wrist=92,hd_bend=-6,hd_twist=-14,fan=.45,curl=3,ftwist=-10,fold=.35)
def wing_path(t,end=None,S='R'):
    # smooth piecewise path fold -> lift -> half -> end (default flap top); t in [0,1]
    K=[wing_fold(S),wing_lift(),wing_half(),end if end is not None else flap_wing(0.)[0]]
    t=min(1,max(0,t))*3; j=min(2,int(t)); f=t-j
    return lerp(K[j],K[j+1],ss(f) if j in (0,) else (f if j==1 else ss(f)*.5+f*.5))
# --------------------------------------------------------------------------- flight
def flap_wing(u,amp=1.):
    p=TAU*u; ps=p+.45*sin(p)                 # downstroke slightly longer than upstroke
    up=((1-sin(ps))/2)**1.3                  # 0 mid-downstroke .. 1 mid-upstroke (wing flex)
    dn=(1+sin(ps))/2
    return dict(flap=10+50*amp*cos(ps),twist=7*sin(ps)-4,sweep=-7*sin(ps)+3*up,elbow=42*up*amp,el_bend=-6*up+4*dn,fa_twist=-4*up,
                wrist=58*up*amp,hd_bend=-14*up+8*dn,hd_twist=-18*up+6*dn,fan=1-.68*up,curl=4+12*dn-6*up,ftwist=-26*up,fold=0.,sec_curl=3*up,flutter=[0]*10),ps,up
def flap(u):
    P=base_flight(); w,ps,up=flap_wing(u); P['wingL']=w; P['wingR']=copy.deepcopy(w)
    P['bz']=-.016*cos(ps); P['body']=[4+2.5*sin(ps),0,0]; P['neck']=[-2-2.5*sin(ps),0]; P['head']=[-3-1.0*sin(ps),0,0]
    P['tail']=[2*sin(ps+.8),0,0,.55+.08*cos(ps)]; return P
def glide(u,roll=0.,trim=1.):
    P=base_flight(); p=TAU*u
    for S,s in (('L',1),('R',-1)):
        low=(roll*s<0)   # the lowered wing in a bank
        fl=[ (1.6+.35*i)*sin(2*p+.75*i)*trim for i in range(10)]
        P['wing'+S]=wing_open(flap=5+1.2*sin(p)+(-3 if low else 2)*abs(roll)/32, twist=-1.5+(1.5 if low else -1)*abs(roll)/32, sweep=1+1.2*sin(p+1),
            elbow=(6 if low else 0)*abs(roll)/32+1.5*(1+sin(p))/2, wrist=(10 if low else -2)*abs(roll)/32+2*(1+sin(p+.5))/2,
            hd_bend=3+1.5*sin(p+s*.6), curl=8+2*sin(2*p), fan=.97, flutter=fl, ftwist=-2*sin(2*p))
    P['body']=[3+.8*sin(p),roll+1.2*sin(p),-.25*roll+.8*sin(p+1)]; P['bz']=.004*sin(p)
    P['head']=[-2,(-.55*roll),.0]; P['neck']=[-1,.2*roll]; P['head']=[-2,.2*roll,-.6*roll]
    P['tail']=[1.5*sin(p+.4),3.5*sin(p)+.3*roll,1.5*sin(p+1.2)-.1*roll,.78+.06*sin(p+2)]
    return P
def bank_left(u): return glide(u,roll=-32)
def bank_right(u): return glide(u,roll=32)
# --------------------------------------------------------------------------- perched
RL_LAG=float(os.environ.get('RAVEN_RL_LAG',0.)); RL_P=float(os.environ.get('RAVEN_RL_P',.5)); RL_K=float(os.environ.get('RAVEN_RL_K',1.5)); TL_A=float(os.environ.get('RAVEN_TL_A',1.)); TL_LAG=int(os.environ.get('RAVEN_TL_LAG',0)); RL_F=float(os.environ.get('RAVEN_RL_F',9)); RH=float(os.environ.get('RAVEN_RH',6)); LK=float(os.environ.get('RAVEN_LK',2.)); LY=float(os.environ.get('RAVEN_LY',18))
def perch_idle(u):
    P=base_perch(); p=TAU*u
    look=math.tanh(LK*sin(p))/math.tanh(LK)          # holds at each side, smooth swing between (v65d: 2.4->1.5, no snap; v65f: k 2, yaw 24->18 deg: the nape gloss no longer pops in side view)
    r=vm(u,.62,1.8)                                       # ruffle bump (v65d: k 5->1.8 = eased in/out over ~3-4 frames each way)
    P['neck'][1]=14*look*LY/24; P['head']=[HP+4*sin(2*p)-RH*r,LY*look,3*sin(p+.5)]
    P['body']=[BP+1.2*sin(p)-2*r,0,0]
    P['hackle']=.35+.6*r
    # v65f: the hand/primaries move less (flap 10->9, twist 6->4, wrist/sweep/elbow amplitudes halved, RL_P) so the crossed primary tips over
    # the tail pop less; the tail ruffle is a bit larger so the ruffle still reads. A phase lag (RL_LAG) was tried and MEASURED WORSE in the
    # back view (the lagging primary edges slide over the tail), so it defaults to 0. Perched gloss damping on M_FLIGHT does the rest.
    rl=vm(u,.62+RL_LAG,RL_K)
    for S,s in (('L',1),('R',-1)):
        w=wing_fold(S); w['flap']+=RL_F*rl; w['twist']+=4*rl; w['sweep']-=RL_P*4*rl; w['wrist']-=RL_P*10*rl; w['elbow']-=RL_P*6*rl; P['wing'+S]=w
    rt=rl if TL_LAG else r
    P['tail']=[6+TL_A*5*rt,0,TL_A*2.5*rt*sin(p*1),.06+TL_A*.22*rt]   # v65f: tail ruffle a bit larger (TL_A) so the ruffle reads while the primaries move less
    return P
CAW_ANT=float(os.environ.get('RAVEN_CAW_ANT',0.))   # v65i: anticipation tested and OFF by default - ANT 1/.5 raised caw flicker64 in every view (34s d2p99 .031 -> .047), see notes
def caw(u):
    P=base_perch(); p=TAU*u
    a=vm(u,.5,1.4)                     # whole-body pump (lean forward, neck out); wide so the loop never stalls
    o=vm(u,.5,4.)                      # beak open
    b=CAW_ANT*vm(u,.1,8.)              # v65i: anticipation - head/neck pull back + body a touch more upright over frames 0-1 (peak f1), gone by f2
    P['body']=[BP-18*a+4*b,0,0]; P['neck']=[NP+24*a-12*b,9*sin(p)]; P['head']=[HP-4*a+10*o+5*b,16*sin(p),3*sin(p+.6)]; P['bx']=.012*a-.008*b
    # the sin(p) head sweep keeps moving through frame 0 so the loop seam never stalls on the rest pose
    P['jaw']=40*o; P['hackle']=.35+.65*a**.7
    P['tail']=[6+16*o-4*a,0,-5*sin(p),.06+.15*a]   # v65e: less fan (tail tips no longer stick out sideways in the front view)
    for S in 'LR':
        w=wing_fold(S); w['flap']+=4*a; w['twist']+=6*a; w['wrist']-=8*a; w['sweep']-=4*a; P['wing'+S]=w
    return P
HOP_FAN=float(os.environ.get('RAVEN_HOP_FAN',.9)); HOP_CURL=float(os.environ.get('RAVEN_HOP_CURL',10.)); HOP_COV=float(os.environ.get('RAVEN_HOP_COV',1.))
def hop(u):
    P=base_perch(); p=TAU*u
    air=max(0.,sin(math.pi*(u-.15)/.7))**1.7 # ballistic-ish arc, feet leave at u=.2 and touch at u=.8
    crouch=vm(u,0.,5.)                 # landing absorb flows straight into the next anticipation (deepest at frame 0)
    P['bz']=.06*air-.02*crouch
    for S in 'LR':                     # wings lift to a half-open balance pose along the fold->open path
        P['leg'+S]['gz']=-H_PERCH+.045*air**1.5
        b=vm(u,.5,2.); w=wing_path(.55*b,S=S)
        # v65f: the half-open balance wings get camber + a spread feather fan with separated tips (like the flight wings), not flat planks
        w['fan']=max(w['fan'],HOP_FAN*b); w['hopcov']=HOP_COV*b; w['curl']+=HOP_CURL*b; w['sec_curl']+=4*b; w['hd_bend']-=8*b; w['ftwist']-=10*b
        w['flutter']=[w['flutter'][k]+(1.5+.6*k)*b*sin(TAU*u*2+.7*k) for k in range(10)]
        P['wing'+S]=w
    P['body']=[BP-12*crouch+5*air,0,0]; P['neck']=[NP+6*crouch-2*air,0]; P['head']=[HP+6*crouch-5*air,0,0]
    P['tail']=[6+12*air-6*crouch,0,-4*sin(p),.06+.35*air]; P['hackle']=.35+.2*air
    P['neck'][1]=6*sin(p); P['head'][1]=9*sin(p)      # look-around sweep through the loop (no stall at the seam)
    return P
# --------------------------------------------------------------------------- transitions (non-loop)
NT=8    # takeoff: frames 0..NT-1 crouch + wings open along wing_path; NT.. flap cycle
def takeoff(i,n=27):   # v65c: 27 frames (stroke 19 instead of 14) - the 34-view downstroke step now matches flap's
    P0=perch_idle(0.)
    if i==0: return P0,(0.,0.,H_PERCH)
    if i<NT:
        t=i/(NT-1); P=copy.deepcopy(P0); F=flap(0.)
        for S in 'LR': P['wing'+S]=wing_path(ss(t)*.6+t*.4,S=S)
        c=sin(math.pi*min(1,i/(NT-.5)))   # crouch dip
        P['body']=[BP-14*t-6*c,0,0]; P['neck']=[NP+4*c+8*t,0]; P['head']=[HP+10*t,0,0]
        P['tail']=lerp(P0['tail'],[-4,0,0,.6],ss(t)); P['hackle']=.35-.25*t
        P['slim']=1-ss(t)   # v65e perched body shape (slim key + tucked wings) eases back to the flight shape as the wings open
        for S in 'LR': P['leg'+S]['gz']=-H_PERCH+.024*c
        return P,(0.,0.,H_PERCH-.024*c)
    # flap cycle from the top of the stroke (u=0) to u=15/16 so the next frame is flap frame 0
    j=i-(NT-1); m=n-NT; u=j/m*15/16; P=flap(u)
    for S in 'LR':
        P['leg'+S]=lerp(dict(LEG_PERCH,gz=-H_PERCH),dict(LEG_TUCK),ss(j/5.))
    e=1-ss(j/9.)
    P['body'][0]+=(BP-18)*e; P['tail'][3]=.45+.15*e; P['tail'][0]-=6*e
    k=j/m; root=(.75*k**1.5,0.,H_PERCH+.5*k**1.25)
    return P,root
NL=9    # land: 0..NL-1 approach + flare, NL.. fold & settle
def land(i,n=16):
    G=glide(0.); Pend=perch_idle(0.)
    if i<NL:
        t=i/(NL-1); P=copy.deepcopy(G); s1=ss(t)
        for S in 'LR':
            br=max(0,sin(math.pi*min(1,max(0,(t-.4)/.6))))  # one braking stroke in the last part of the flare
            P['wing'+S]=wing_open(flap=5+38*ss(t*1.4)-40*br, sweep=-16*ss(t*1.4), twist=-12*ss(t*1.3), elbow=6*s1+10*br,
                                  wrist=6*s1+8*br, fan=1., curl=6+10*s1, ftwist=-4*br, hd_bend=-6*s1)
            P['leg'+S]=lerp(dict(LEG_TUCK),dict(tib=34,tar=8,foot=12,ik=0.,fx=.02,gz=-H_PERCH),ss(t*1.5))
        P['body']=[3+(BP+4)*s1,0,0]; P['neck']=[-1+(NP+1)*s1,0]; P['head']=[-2+(HP-6)*s1,0,0]
        P['tail']=[-24*ss(t*1.4),0,0,.78+.22*ss(t*1.4)]
        root=(-.8*(1-s1)**1.3,0.,H_PERCH+.38*(1-s1)**1.4)
        if i==NL-1:
            for S in 'LR': P['leg'+S]=dict(LEG_PERCH,ik=.9)
        return P,root
    # fold & settle: wings run back along wing_path from the flare pose to fold; ends on perch_idle frame 0
    PL,_=land(NL-1,n); m=n-NL; t=(i-NL+1)/m
    P=lerp(PL,Pend,ss(t))
    for S in 'LR':
        P['wing'+S]=wing_path(1-t, end=PL['wingL'],S=S); P['leg'+S]=dict(LEG_PERCH); P['leg'+S]['gz']=-H_PERCH+.02*sin(math.pi*min(1,t*1.6))
    root=(0.,0.,H_PERCH-.02*sin(math.pi*min(1,t*1.6)))
    return P,root
LOOPS={'flap':(16,flap,12),'glide':(8,glide,8),'bank_left':(8,bank_left,8),'bank_right':(8,bank_right,8),
       'perch_idle':(12,perch_idle,6),'hop':(10,hop,12),'caw':(8,caw,9)}
ONCE={'takeoff':(27,takeoff,14),'land':(16,land,12)}
ORDER=['flap','glide','bank_left','bank_right','takeoff','land','perch_idle','hop','caw']
LIGHT_ROLL={'bank_left':-32.,'bank_right':32.}   # body roll of the banks (raven_scene.set_view rolls the light rig with it)
# v65i: per-view bank roll (deg) so the on-screen wing-line tilt is a symmetric pair in the elevated 3/4 views (Map Bot artroll metric:
# bank minus glide principal axis); the elevated camera makes a symmetric physical roll read asymmetric. Other views keep LIGHT_ROLL.
BANK_ROLL_V={'34':{'bank_left':-48.,'bank_right':27.},'34s':{'bank_left':-58.,'bank_right':29.6}}   # tuned with the artroll metric: 34 -> +-47, 34s -> +-56
for _t in os.environ.get('RAVEN_BANK_V','').split(';'):
    if _t: _v,_l,_r=_t.split(':'); BANK_ROLL_V[_v]={'bank_left':float(_l),'bank_right':float(_r)}
def bank_roll(c,v): return BANK_ROLL_V.get(v,{}).get(c,LIGHT_ROLL.get(c,0.))
def bank_frames(c,v):
    n,_,_=LOOPS[c]; r=bank_roll(c,v); return [(glide(i/n,roll=r),None) for i in range(n)]
FLIGHT={'flap','glide','bank_left','bank_right','takeoff','land'}
def frames(name):
    if name in LOOPS:
        n,f,fps=LOOPS[name]; return [(f(i/n),None) for i in range(n)],fps,True
    n,f,fps=ONCE[name]; return [f(i,n) for i in range(n)],fps,False
