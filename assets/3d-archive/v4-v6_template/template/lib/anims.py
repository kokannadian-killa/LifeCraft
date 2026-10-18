# Shared animation sets per body type: idle, walk, attack, hit, death. Each fn(t 0..1, style) -> {bone:(rx,ry,rz)}, root offset
import math
s=math.sin; P=math.pi
def ease(x): x=max(0,min(1,x)); return x*x*(3-2*x)
def humanoid(clip,t,st):
    R={}; loc=(0,0,0); aggr=st.get('aggression',1.0); w=st.get('attack','slash')
    if clip=='idle':
        a=t*2*P; R.update({'spine':(.05*s(a),0,0),'chest':(.04*s(a+.6),0,.03*s(a*.5)),'head':(.06*s(a+1),0,.12*s(a*.5)),
          'upperarm.r':(-.5*aggr,0,.15),'lowerarm.r':(-.6*aggr,0,0),'upperarm.l':(.1+.05*s(a),0,-.1),'lowerarm.l':(-.3,0,0),
          'upperleg.l':(-.45,0,.1),'upperleg.r':(.25,0,-.1),'lowerleg.l':(.6,0,0),'lowerleg.r':(.45,0,0),'chest':(.15+.04*s(a+.6),0,.03*s(a*.5))}); loc=(0,0,-.06-.008*s(2*a))
    if clip=='walk':
        a=t*2*P; R.update({'upperleg.l':(.5*s(a),0,0),'upperleg.r':(-.5*s(a),0,0),'lowerleg.l':(.5*max(0,-s(a+1.4)),0,0),'lowerleg.r':(.5*max(0,s(a+1.4)),0,0),
          'upperarm.l':(-.35*s(a),0,0),'upperarm.r':(-.5*aggr,0,.1),'lowerarm.r':(-.6,0,0),'spine':(0,.06*s(a),.07*s(a))}); loc=(0,0,.02*abs(s(a)))
    if clip=='attack':
        k=ease(t/.45); e=ease((t-.45)/.12); back=1-ease((t-.7)/.3); wind=k*(1-e); strike=e*back
        lag=ease((t-.52)/.15)*back
        if w=='thrust': R.update({'upperarm.r':(-1.2*wind-1.4*strike,0,0),'lowerarm.r':(-1.5*wind,0,0),'chest':(-.15*wind+.35*strike,0,.3*wind)})
        elif w=='shoot': R.update({'upperarm.l':(-1.5*(k*back),0,-.2),'upperarm.r':(-1.4*(k*back),0,.3),'lowerarm.r':(-1.2*k*back,0,0),'chest':(0,0,.5*k*back)})
        else: R.update({'upperarm.r':(-2.6*wind+.4*strike,0,.3*wind),'lowerarm.r':(-.7*wind,0,0),'chest':(-.2*wind+.4*strike,0,.5*wind-.4*strike),'spine':(.25*strike,0,.2*wind-.15*lag),'head':(-.15*wind+.2*lag,0,-.3*wind+.2*lag),'upperarm.l':(-.4*wind+.3*lag,0,-.3)})
        R['upperleg.l']=(-.4,0,0); R['lowerleg.l']=(.5,0,0)
    if clip=='hit':
        e=s(min(1,t)*P); R.update({'chest':(-.4*e,0,.15*e),'head':(-.5*e,0,0),'spine':(-.15*e,0,0),'upperarm.l':(.5*e,0,0),'upperarm.r':(.5*e,0,0)}); loc=(0,.05*e,0)
    if clip=='death':
        e=ease(t*1.3); k2=ease(t*2.2); R.update({'lowerleg.r':(1.1*k2*(1-e),0,0),'root':(1.45*e,0,.3*e),'spine':(.3*e,0,0),'head':(.6*e,0,.4*e),'upperarm.l':(-1.2*e,0,0),'upperarm.r':(-.6*e,0,.5*e),'upperleg.l':(-.5*e,0,0),'lowerleg.l':(.9*e,0,0)})
    return R,loc
def quadruped(clip,t,st):
    R={}; loc=(0,0,0); a=t*2*P
    if clip=='idle': R.update({'chest':(.05*s(a),0,0),'neck':(-.15+.05*s(a+1),0,0),'head':(.1*s(a),0,.1*s(a*.5)),'tail1':(0,0,.3*s(a)),'tail2':(0,0,.4*s(a+1))}); loc=(0,0,-.02)
    if clip=='walk': R.update({'upperleg.l':(.5*s(a),0,0),'upperleg.r':(-.5*s(a),0,0),'upperarm.l':(-.5*s(a),0,0),'upperarm.r':(.5*s(a),0,0),'spine':(0,0,.08*s(a)),'tail1':(0,0,.4*s(a))}); loc=(0,0,.02*abs(s(a)))
    if clip=='attack':
        k=s(min(1,t)*P); R.update({'chest':(-.4*k,0,0),'neck':(.6*k,0,0),'head':(.4*k,0,0)}); loc=(0,-.15*k,0)
    if clip=='hit': e=s(min(1,t)*P); R.update({'chest':(.3*e,0,.2*e),'head':(.5*e,0,0)})
    if clip=='death': e=ease(t*1.3); k2=ease(t*2.2); R.update({'lowerleg.r':(1.1*k2*(1-e),0,0),'root':(0,1.5*e,0),'neck':(.5*e,0,0)})
    return R,loc
def flyer(clip,t,st):
    R,loc=humanoid(clip,t,st); a=t*2*P
    for sd,sg in(('.l',1),('.r',-1)): R['wing1'+sd]=(0,.5*sg*s(a*2),0); R['wing2'+sd]=(0,.3*sg*s(a*2+.5),0)
    if clip!='death': loc=(loc[0],loc[1],loc[2]+.05*s(a))
    return R,loc
SETS={'humanoid':humanoid,'large_elite':humanoid,'quadruped':quadruped,'flyer':flyer}
CLIPS={'idle':(48,True),'walk':(28,True),'attack':(30,False),'hit':(16,False),'death':(40,False)}
