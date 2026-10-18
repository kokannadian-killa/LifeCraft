# Shared base rigs. Joints in units of height (Z-up, front=-Y). joint:(x,y,z,parent)
def humanoid(p):
    hr=p.get('head_ratio',1/7.5); hunch=p.get('hunch',.0); L=p.get('limb_len',1.0); sh=p.get('shoulder_w',.11)
    top=1.0; head_c=top-hr*.5; neck=top-hr*1.05; chest=neck-.12; spine=chest-.12; pelvis=.50
    J={'root':(0,0,0,None),'hips':(0,0,pelvis,'root'),'spine':(0,-hunch*.3,spine,'hips'),'chest':(0,-hunch,chest,'spine'),
       'neck':(0,-hunch*1.3,neck,'chest'),'head':(0,-hunch*1.5,head_c,'neck'),
       'upperarm.l':(sh,-hunch,chest+.03,'chest'),'lowerarm.l':(sh+.03,-hunch-.02,chest+.03-.17*L,'upperarm.l'),'hand.l':(sh+.04,-hunch-.06,chest+.03-.33*L,'lowerarm.l'),'handtip.l':(sh+.04,-hunch-.08,chest+.03-.40*L,'hand.l'),
       'upperleg.l':(.06,0,pelvis-.02,'hips'),'lowerleg.l':(.065,-.01,.27,'upperleg.l'),'foot.l':(.065,0,.04,'lowerleg.l'),'toe.l':(.065,-.08,.01,'foot.l')}
    return mirror(J)
def large_elite(p):
    p=dict(p); p.setdefault('shoulder_w',.15); p.setdefault('limb_len',1.15); return humanoid(p)
def quadruped(p):
    J={'root':(0,0,0,None),'hips':(0,.45,.62,'root'),'spine':(0,.15,.66,'hips'),'chest':(0,-.18,.70,'spine'),'neck':(0,-.38,.82,'chest'),'head':(0,-.55,.86,'neck'),
       'tail1':(0,.70,.70,'hips'),'tail2':(0,.95,.62,'tail1'),
       'upperarm.l':(.12,-.22,.42,'chest'),'lowerarm.l':(.12,-.20,.18,'upperarm.l'),'hand.l':(.12,-.26,.02,'lowerarm.l'),
       'upperleg.l':(.12,.48,.40,'hips'),'lowerleg.l':(.12,.58,.18,'upperleg.l'),'foot.l':(.12,.50,.02,'lowerleg.l')}
    return mirror(J)
def flyer(p):
    J=humanoid(p); 
    J.update({'wing1.l':(.08,.06,.80,'chest'),'wing2.l':(.45,.12,.95,'wing1.l'),'wing3.l':(.85,.15,.75,'wing2.l')}); return mirror(J)
def mirror(J):
    for k in list(J):
        if k.endswith('.l'):
            x,y,z,par=J[k]; J[k[:-2]+'.r']=(-x,y,z,par[:-2]+'.r' if par and par.endswith('.l') else par)
    return J
RIGS={'humanoid':humanoid,'large_elite':large_elite,'quadruped':quadruped,'flyer':flyer}
