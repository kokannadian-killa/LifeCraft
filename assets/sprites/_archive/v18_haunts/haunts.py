# Procedural haunt sprites/overlays via tools/fx.build. Grim but readable: cool rims, red/green spectral glows, beatable silhouettes.
import sys, math, numpy as np; sys.path.insert(0,'/workspace/lifecraft/art/sprites/tools'); from fx import *
def ell(x,y,cx,cy,rx,ry,soft=.04): return np.clip((1-np.hypot((x-cx)/rx,(y-cy)/ry))/soft*min(rx,ry),0,1)
GH=(.7,.9,1); SP=(.45,1,.75); RED=(1,.12,.06)
def window_face(t,r,S):
    x,y=grid(S); f=math.sin(t*math.pi)**1.5
    face=ell(x,y,0,.05,.42,.58)-ell(x,y,-.17,.18,.1,.13)-ell(x,y,.17,.18,.1,.13)-ell(x,y,0,-.28,.09,.15*(.6+.4*f))
    a=np.clip(face,0,1)*.55*f*(1-.2*noise(S,4))
    return mix(rgba(GH,a),rgba(RED,(ell(x,y,-.17,.18,.04,.04)+ell(x,y,.17,.18,.04,.04))*f))
def seg(x,y,p0,p1,r,soft=.02):
    px,py=x-p0[0],y-p0[1]; dx,dy=p1[0]-p0[0],p1[1]-p0[1]; h=np.clip((px*dx+py*dy)/(dx*dx+dy*dy+1e-9),0,1)
    d=np.hypot(px-dx*h,py-dy*h); return np.clip((r-d)/soft,0,1)
def runner(x,y,cx,ph):
    s=math.sin(ph*6.283); c=math.cos(ph*6.283); lean=.12
    hip=(cx,-.12+.03*abs(s)); sh=(cx+lean,.38+.03*abs(s)); hd=(cx+lean+.05,.6)
    a=ell(x,y,hd[0],hd[1],.12,.13)+seg(x,y,hip,sh,.17)+ell(x,y,cx+lean*.6,.2,.2,.3)
    a=a+seg(x,y,(hd[0]-.05,hd[1]+.05),(hd[0]-.25,hd[1]-.05),.07)   # hood tail
    for sg in (1,-1):
        kn=(hip[0]+.25*s*sg,hip[1]-.38+.06*max(0,-c*sg)); ft=(kn[0]-.12-.12*max(0,c*sg),-.92+.18*max(0,c*sg))
        a=a+seg(x,y,hip,kn,.085)+seg(x,y,kn,ft,.07)+seg(x,y,ft,(ft[0]+.1,ft[1]-.02),.045)
        el=(sh[0]-.22*s*sg,sh[1]-.28); hn=(el[0]+.12,el[1]-.2+.1*s*sg)
        a=a+seg(x,y,sh,el,.07)+seg(x,y,el,hn,.06)
    cl=0
    for k in range(5):   # tattered cloak fanning out behind, tapering strips
        tip=(cx-.35-.12*k*.5-.08*math.sin(ph*6.283+k),.25-.17*k+.04*c); cl=cl+seg(x,y,(sh[0]-.06,sh[1]-.04*k),tip,.11-.015*k)
    return np.clip(a+cl*.95,0,1)
def figure(x,y,cx,ph,s=1):
    leg=math.sin(ph*6.283)*.25
    return np.clip(ell(x,y,cx,.55*s,.11,.13)+ell(x,y,cx,.15*s,.16,.32)+ell(x,y,cx+leg,-.45,.06,.32)+ell(x,y,cx-leg,-.45,.06,.32)+ell(x,y,cx-leg*.8,.15,.05,.3),0,1)
def shadow_runner(t,r,S):
    x,y=grid(S); a=runner(x,y,-.25+.5*t,t*2)
    rim=np.clip(a-np.roll(np.roll(a,-3,1),3,0),0,1)
    eye=ell(x,y,-.25+.5*t+.2,.62,.025,.015)
    return mix(rgba((.03,.03,.05),a*.94),rgba((.5,.62,.9),rim*.9),rgba((1,.15,.08),eye))
def ground_hands(t,r,S):
    x,y=grid(S); a=0; e=min(1,t*1.4)
    for cx,ph in ((-.4,0),(.15,.3),(.5,.15)):
        h=min(1,max(0,e-ph)*1.3); top=-.95+h*.95; wr=(cx,top-.1)   # forearm from the soil up to the wrist
        a=a+seg(x,y,(cx-.03,-1.1),wr,.075)+ell(x,y,cx,top+.04,.13,.12)       # palm overlaps wrist
        for k in range(4):
            fx=cx-.1+k*.066; ln=(.3 if k in(1,2) else .25)*(.8+.2*math.sin(t*9+k+ph*5)); cur=.04*math.sin(t*7+k)
            a=a+seg(x,y,(fx,top+.02),(fx+cur*.5-.02*(1.5-k),top+ln*.6),.036)+seg(x,y,(fx+cur*.5-.02*(1.5-k),top+ln*.6),(fx+cur-.04*(1.5-k),top+ln),.03)
        a=a+seg(x,y,(cx+.1,top),(cx+.24,top+.13),.035)   # thumb
    a=np.clip(a,0,1)*(y>-.95); rim=np.clip(a-np.roll(a,-3,0),0,1)
    dirt=np.clip(1-np.abs(y+.95)/.05,0,1)*np.exp(-(x/.8)**2)*.8
    return mix(rgba((.07,.055,.05),a),rgba((.55,.65,.85),rim*.9),rgba((.16,.12,.09),dirt))
def red_eyes(t,r,S):
    x,y=grid(S); a=0; rr=np.random.default_rng(2)
    for i in range(4):
        cx,cy,ph=rr.uniform(-.6,.5),rr.uniform(-.4,.5),rr.random(); open_=np.clip(math.sin(((t+ph)%1)*6.283)*3,0,1)
        a=a+(ell(x,y,cx,cy,.05,.025*open_+.001)+ell(x,y,cx+.14,cy,.05,.025*open_+.001))
    return mix(rgba(RED,a*1.2+blur_(a)*.6),rgba((1,.7,.4),a**3))
def blur_(a): from scipy.ndimage import gaussian_filter as g; return g(a,4)*2
def headless_rider(t,r,S):
    x,y=grid(S); b=.03*math.sin(t*12.566)
    horse=ell(x,y,0,-.1+b,.55,.2)+ell(x,y,.55,.12+b,.12,.22)+ell(x,y,.68,.3+b,.15,.07)
    for k,ph in enumerate((0,.5,.25,.75)): horse=horse+ell(x,y,-.4+k*.27+.08*math.sin((t+ph)*6.283),-.5,.04,.28)
    rider=ell(x,y,-.05,.32+b,.13,.28)+ell(x,y,.05,.5+b,.16,.06)
    a=np.clip(horse+rider,0,1)*.6*(.7+.3*noise(S,9))
    return mix(rgba(SP,a),rgba(SP,np.clip(ell(x,y,.05,.62+b,.1,.06),0,1)*.8))
def ghost_wagon(t,r,S):
    x,y=grid(S); b=.02*math.sin(t*12.566)
    a=ell(x,y,0,.05+b,.7,.25,.02)+ell(x,y,0,.35+b,.6,.2)
    for cx in (-.45,.45):
        rr_=np.hypot(x-cx,y+.35); a=a+np.clip(1-np.abs(rr_-.22)/.03,0,1)
        th=np.arctan2(y+.35,x-cx)+t*6.283; a=a+np.clip(1-np.abs(np.sin(th*3))*rr_/.02,0,1)*(rr_<.22)*.6
    a=np.clip(a,0,1)*.55; lamp=ell(x,y,.72,.3,.06,.08)
    return mix(rgba(SP,a),rgba((.8,1,.6),lamp*(0.7+.3*math.sin(t*25))))
def cursed_lantern(t,r,S):
    x,y=grid(S); fl=.85+.15*math.sin(t*6.283*3)
    cage=np.clip(ell(x,y,0,-.1,.28,.42,.02)-ell(x,y,0,-.1,.24,.38,.02),0,1)+np.clip(1-np.abs(x)/.02,0,1)*(np.abs(y+.1)<.4)*.8
    flame=ell(x,y,0,-.2+.04*math.sin(t*12.6),.12*fl,.22*fl)
    return mix(rgba((.12,.1,.08),cage),rgba(SP,flame*1.2+blob(x,y,0,-.2,.5)*.35*fl),rgba((1,1,.8),flame**3))
def wisp_trail(t,r,S):
    x,y=grid(S); a=0
    for k in range(10):
        tt=t-k*.03; cx,cy=-.6+1.2*(tt%1),.25*math.sin(tt*12.6); a=a+blob(x,y,cx,cy,.12-k*.01)*(1-k/10)
    return mix(rgba((.4,.85,1),a),rgba((1,1,1),a**4))
def elevator_scream(t,r,S):
    x,y=grid(S); s=math.sin(t*math.pi); w=1+.08*math.sin(t*40)*s
    face=ell(x,y,0,0,.5*w,.8)*.25-0; mouth=ell(x,y,0,-.3,.18*w,.35*s+.02); eyes=ell(x,y,-.2,.25,.1,.16)+ell(x,y,.2,.25,.1,.16)
    a=np.clip(face+mouth*.9+eyes*.9,0,1)*s
    return mix(rgba((.9,.25,.2),mouth*s+eyes*s),rgba(GH,face*s*1.2))
def pumpjack_lurch(t,r,S):
    x,y=grid(S); a=0; rr=np.random.default_rng(8)
    for i in range(10):
        th=rr.uniform(2.6,6.8); sp=rr.uniform(.3,.7)*t; a=a+blob(x,y,math.cos(th)*sp,-.6+abs(math.sin(th))*sp*.5,.15+.2*t)*(1-t)*.5
    glow=blob(x,y,0,-.55,.3)*math.sin(t*math.pi)
    return mix(rgba((.45,.38,.3),a),rgba(RED,glow*.8))
def whisper_vignette(t,r,S):
    x,y=grid(S); p=.5+.5*math.sin(t*6.283); d=np.clip((np.hypot(x,y*1.1)-.55)/.5,0,1)**1.6
    n=noise(S,21); n=np.roll(n,int(t*S/4),0)
    return rgba((.02,.02,.05),d*(.65+.25*p)*(.75+.35*n))
H={'window_face':(window_face,12,8,True,128,True,1.0),'shadow_runner':(shadow_runner,12,14,False,128,False,1.8),'ground_hands':(ground_hands,10,10,False,128,False,1.0),
 'red_eyes':(red_eyes,16,8,True,128,True,1.0),'headless_rider':(headless_rider,8,10,True,192,True,2.4),'ghost_wagon':(ghost_wagon,8,10,True,192,True,2.2),
 'cursed_lantern':(cursed_lantern,8,10,True,96,True,.6),'wisp_trail':(wisp_trail,16,12,True,128,True,1.0),'elevator_scream':(elevator_scream,12,10,False,256,True,6.0),
 'pumpjack_lurch':(pumpjack_lurch,10,12,False,160,True,2.0),'whisper_vignette':(whisper_vignette,12,6,True,256,False,0)}
for k,(fn,n,fps,loop,S,add,hm) in H.items(): build('haunts',k,fn,n,fps,loop,S,add,height=hm,notes='procedural src/haunts.py'+('; screen overlay, stretch to viewport' if k=='whisper_vignette' else ''))
