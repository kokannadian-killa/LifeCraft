"""v57 per-class config: key scale (cell px per GenerateImage px, crown-to-sole matched to idle), per-strip multipliers, PLAN.
plan entry = (key, sy, sx, lean_deg(+ = top toward facing/left), dy_px(+ = lift)); key 'ready' = sprite.png idle pose; '@mirrorlegs' part-rig."""
BREATH=[('ready',1,1,0,0),('ready',.996,1.002,0,0),('ready',.991,1.004,0,0),('ready',.988,1.005,0,0),('ready',.991,1.004,0,0),('ready',.996,1.002,0,0)]
def walk4(sq=.965,st=1.015):   # c/p keys + feet-anchored down/up in-betweens
    return [('c1',1,1,0,0),('c1',sq,1.01,0,0),('p1',1,1,0,0),('p1',st,1,0,0),('c2',1,1,0,0),('c2',sq,1.01,0,0),('p2',1,1,0,0),('p2',st,1,0,0)]
def run6(lean=6,lift=(0,5,9),keys=('c1','p1','p1','c2','p2','p2')):
    sy=(.96,1.0,1.02); return [(k,sy[i%3],1,lean,lift[i%3]) for i,k in enumerate(keys)]
def attack(view,settle=True,recover='recover'):
    return [('ready',1,1,0,0),('windup',1,1,0,0),('windup',1.0,1,-3,0),('mid',1,1,0,0),('impact',1,1,0,0),('impact',.97,1.01,2 if view in('side','34') else 0,0),(recover,1,1,0,0),('ready',1,1,0,0)]
CFG={
 'barbarian':{
  'scale':{'side':140/655,'front':130/663,'34':142/551,'back':142/493},
  'kmul':{},
  'plan':{
   'side':{'idle':BREATH,'walk':[('c1',1,1,0,0),('d1',1,1,0,0),('p1',1,1,0,0),('u1',1,1,0,0),('c2',1,1,0,0),('c2',.965,1.01,0,0),('p2',1,1.08,0,0),('u2',1,1,0,0)],
           'run':[('c1',.96,1,6,0),('p1',1,1,6,5),('u1',1.02,1,6,9),('c2',.96,1,6,0),('p2',1,1.08,6,5),('u2',1.02,1,6,9)],'attack':attack('side')},
   'front':{'idle':BREATH,'walk':walk4(.965,1.015),'run':run6(0),'attack':attack('front',recover='mid')},
   '34':{'idle':BREATH,'walk':walk4(),'run':run6(5),'attack':attack('34')},
   'back':{'idle':BREATH,'walk':walk4(),'run':run6(0),'attack':attack('back')}},
  'note':'v57: idle rebuilt from the crisp on-model sprite.png (breathing squash) so idle/walk/run/attack share one source sharpness; side walk = 8 distinct GenerateImage keys (v56 c1/p1/c2-tucked + v57 d1/u1/d2/p2/u2); 34/back walk+attack from v57 GenerateImage 4-pose strips (turnaround/modelsheet refs); run = walk keys + lean/lift; front/side attack = v56 keys'},
}
