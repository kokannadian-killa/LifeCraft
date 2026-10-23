"""v57 per-class config: key scale (cell px per GenerateImage px, crown-to-sole matched to idle), per-strip multipliers, PLAN.
plan entry = (key, sy, sx, lean_deg(+ = top toward facing/left), dy_px(+ = lift)); key 'ready' = sprite.png idle pose; '@mirrorlegs' part-rig."""
BREATH=[('ready',1,1,0,0),('ready',.996,1.002,0,0),('ready',.991,1.004,0,0),('ready',.988,1.005,0,0),('ready',.991,1.004,0,0),('ready',.996,1.002,0,0)]
def walk4(sq=.965,st=1.015):   # c/p keys + feet-anchored down/up in-betweens
    return [('c1',1,1,0,0),('c1',sq,1.01,0,0),('p1',1,1,0,0),('p1',st,1,0,0),('c2',1,1,0,0),('c2',sq,1.01,0,0),('p2',1,1,0,0),('p2',st,1,0,0)]
def run6(lean=6,lift=(0,5,9),keys=('c1','p1','p1','c2','p2','p2')):
    sy=(.96,1.0,1.02); return [(k,sy[i%3],1,lean,lift[i%3]) for i,k in enumerate(keys)]
def attack(view,settle=True,recover='recover',isx=1.0):
    return [('ready',1,1,0,0),('windup',1,1,0,0),('windup',1.0,1,-3,0),('mid',1,1,0,0),('impact',1,isx,0,0),('impact',.97,isx*1.01,2 if view in('side','34') else 0,0),(recover,1,1,0,0),('ready',1,1,0,0)]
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
CFG['barbarian_f']={
  'scale':{'side':142/556,'front':142/550,'34':142/530,'back':142/572},
  'tuck':{'side_c2n':(265,265,470,370,-35)},
  'kmul':{'side_d1':1.05,'side_u1':1.05,'side_d2':1.05,'side_u2':1.05},
  'plan':{
   'side':{'idle':BREATH,'walk':[('c1',1,1,0,0),('d1',1,1,0,0),('p1n',1,1,0,0),('u1',1,1,0,0),('c2s',1,1,0,0),('c2s',.965,1.01,0,0),('p2n',1,1,0,0),('u2',1,1,0,0)],
           'run':[('c1',.96,1,6,0),('p1n',1,1,6,5),('u1',1.02,1,6,9),('c2s',.96,1,6,0),('p2n',1,1,6,5),('u2',1.02,1,6,9)],'attack':attack('side')},
   'front':{'idle':BREATH,'walk':walk4(.965,1.015),'run':run6(0),'attack':attack('front')},
   '34':{'idle':BREATH,'walk':walk4(),'run':run6(5),'attack':attack('34',recover='mid')},
   'back':{'idle':BREATH,'walk':walk4(),'run':run6(0),'attack':attack('back')}},
  'note':'v57: all 4 views from GenerateImage 4-pose strips (turnaround side/34 + modelsheet front/back refs): side walk 8 keys c1 d1 p1n u1 c2s(axe on shoulder)+down p2n u2 from 3 strips, walk/attack per view; idle = crisp sprite.png breathing; run = walk keys + lean/lift; 34 recover reuses mid (the gen switched hands)'}
CFG['assassin']={
  'scale':{'side':142/530,'front':142/530,'34':142/530,'back':142/530},
  'kmul':{},
  'plan':{},
  'note':'v57 assassin'}
_aw=[('rd1',1,1,0,0),('ru1',1,1,0,0),('q1',1,1,0,0),('q2',1,1,0,0),('rd2',1,1,-4,0),('ru2',1,1,0,0),('q3',1,1,0,0),('q4',1,1,0,0)]
CFG['assassin']={
  'scale':{'side':142/530,'front':142/515,'34':142/540,'back':142/520},
  'kmul':{**{f'front_{k}':515/490 for k in ('windup','mid','impact','recover')},**{f'34_{k}':540/510 for k in ('windup','mid','impact','recover')},**{f'back_{k}':520/500 for k in ('windup','mid','impact','recover')}},
  'plan':{
   'side':{'idle':BREATH,'walk':_aw,'run':[('rd1',.97,1,8,0),('ru1',1,1,8,4),('q1',1.01,1,8,7),('rd2',.97,1,4,0),('ru2',1,1,8,4),('q3',1.01,1,8,7)],'attack':attack('side',recover='q1',isx=.86)},
   'front':{'idle':BREATH,'walk':walk4(.965,1.015),'run':run6(0,(0,4,7)),'attack':attack('front',isx=.84)},
   '34':{'idle':BREATH,'walk':walk4(),'run':run6(7,(0,4,7)),'attack':attack('34',isx=.86)},
   'back':{'idle':BREATH,'walk':walk4(),'run':run6(0,(0,4,7)),'attack':attack('back',isx=.8)}},
  'note':'v57: low crouched prowl walk/run (side 8 keys rd1 ru1 q1 q2 rd2 ru2 q3 q4 from 2 GenerateImage strips) + double-dagger cross-slash (wind-up X over the hood, sweep through, arms flung out, recover) for all 4 views from GenerateImage 4-pose strips; idle = crisp sprite.png breathing; run = prowl keys + lean/lift'}
CFG['assassin_f']={
  'scale':{'side':142/465,'front':142/560,'34':142/505,'back':142/525},
  'kmul':{**{f'side_{k}':.9 for k in ('windup','mid','impact','recover')},**{f'front_{k}':560/495 for k in ('windup','mid','impact','recover')},**{f'34_{k}':505/530 for k in ('windup','mid','impact','recover')},**{f'back_{k}':525/490 for k in ('windup','mid','impact','recover')}},
  'plan':{
   'side':{'idle':BREATH,'walk':[('rd1',1,1,0,0),('ru1',1,1,6,0),('q1',1,1,-3,0),('q2',1,1,-3,0),('rd2',1,1.1,4,0),('ru2',1,1,0,0),('q3',1,1,-3,0),('q4',1,1,-3,0)],'run':[('rd1',.97,1,8,0),('ru1',1,1,8,4),('q1',1.01,1,8,7),('rd2',.97,1,4,0),('ru2',1,1,8,4),('q3',1.01,1,8,7)],'attack':attack('side',isx=.86)},
   'front':{'idle':BREATH,'walk':walk4(.965,1.015),'run':run6(0,(0,4,7)),'attack':attack('front',isx=.84)},
   '34':{'idle':BREATH,'walk':walk4(),'run':run6(7,(0,4,7)),'attack':attack('34',isx=.86)},
   'back':{'idle':BREATH,'walk':walk4(),'run':run6(0,(0,4,7)),'attack':attack('back',isx=.8)}},
  'note':'v57: low crouched prowl walk/run (side 8 keys rd1 ru1 q1 q2 rd2 ru2 q3 q4 from 2 GenerateImage strips; front = hands-together sneak) + double-dagger cross-slash for all 4 views from GenerateImage 4-pose strips; idle = crisp sprite.png breathing; run = prowl keys + lean/lift'}
_A4=('windup','mid','impact','recover')
CFG['holy_knight']={
  'scale':{'side':144/550,'front':144/605,'34':144/598,'back':144/598},
  # per-strip size match via the halo-ring diameter (side std 101 px, side d/u strip 109, attack strips 81-99)
  'kmul':{**{f'side_{k}':101/109 for k in ('d1','u1','d2','u2')},**{f'side_{k}':101/98 for k in ('s1','k1','s2','cr')},**{f'side_{k}':101/81 for k in _A4},
          **{f'34_{k}':109/82 for k in _A4},**{f'front_{k}':108/94 for k in _A4},**{f'back_{k}':120/99 for k in _A4}},
  'plan':{
   'side':{'idle':BREATH,'walk':[('s1',1,1,3,0),('c1',.985,1,0,0),('p1',1,1,0,0),('k1',1,1.1,-3,0),('c2',1,1,-3,0),('c2',.955,1.01,-5,0),('p2',1,1,0,0),('u2',1,1,0,0)],
           'run':[('c1',.97,1,4,0),('p1',1,1,4,3),('u1',1.01,1,4,6),('c2',.97,1,4,0),('p2',1,1,4,3),('u2',1.01,1,4,6)],'attack':attack('side',isx=.9)},
   'front':{'idle':BREATH,'walk':walk4(.97,1.01),'run':run6(0,(0,3,6)),'attack':attack('front')},
   '34':{'idle':BREATH,'walk':walk4(.97,1.01),'run':run6(4,(0,3,6)),'attack':attack('34',isx=.9)},
   'back':{'idle':BREATH,'walk':walk4(.97,1.01),'run':run6(0,(0,3,6)),'attack':attack('back',recover='mid')}},
  'note':'v57: upright heavy armoured march (side 8 keys c1 d1 p1 u1 c2 d2 p2 u2 from 2 GenerateImage strips, shield carried on the near arm as on-model) + shield-braced longsword attack (shield up, wind-up high, overhead diagonal slash, guard recover) for all 4 views; idle = crisp sprite.png breathing; run = march keys + small lean/lift (heavy)'}
# v58: side view re-keyed so the shield is carried FORWARD in front of the torso (as in 34/front): shield-less GenerateImage side keys
# (361c58f2 walk, 9984cf80 stride/knee-up, 0fa68207 one-handed attack) + the on-model kite shield composited by v58_shield.py
CFG['holy_knight']['kmul'].update({**{f'side_h{k}':101/102 for k in ('n0','na','nb','nc','nd')},**{f'side_h{k}':101/98 for k in ('ns1','nk1','ns2','nk2')},
                                   **{f'side_h{k}':101/91 for k in ('nwindup','nmid','nimpact','nrecover')}})
_hkf_halo={'side':(98,{'windup':74,'mid':76,'impact':78,'recover':82}),'34':(100,{'windup':87,'mid':85,'impact':87,'recover':85}),
           'front':(109.5,{'windup':97,'mid':98,'impact':98,'recover':98}),'back':(118.5,{'windup':93,'mid':88,'impact':92,'recover':104})}
def _tk(seq): return [(n+'@tuck',)+tuple(r) if n=='impact' else (n,)+tuple(r) for n,*r in seq]
CFG['holy_knight_f']={
  'scale':{'side':145/565,'front':145/585,'34':145/600,'back':145/608},
  # per-key size match via the halo-ring diameter vs the view's walk strip
  'kmul':{f'{v}_{k}':w/h for v,(w,d) in _hkf_halo.items() for k,h in d.items()},
  # impact blades reach past the 96px cell: swing them toward the ground (tuck about the grip) so the lunge keeps ~90% size instead of the 63% width-fit
  'tuck':{'side_impact':(112,182,2,262,32),'back_impact':(265,225,395,375,-20)},
  'plan':{
   'side':{'idle':BREATH,'walk':[('s1',1,1,4,0),('c1',.985,1,0,0),('p1',1,1,-2,0),('k1',1,1.1,-4,0),('c2',1,1,0,0),('c2',.965,1.01,-3,0),('p2',1,1,0,0),('k2',1,1.1,8,0)],
           'run':[('s1',.97,1,5,0),('k1',1,1,5,3),('p1',1.01,1,5,6),('c2',.97,1,5,0),('k2',1,1,5,3),('p2',1.01,1,5,6)],'attack':_tk(attack('side',isx=.9))},
   'front':{'idle':BREATH,'walk':walk4(.97,1.01),'run':run6(0,(0,3,6)),'attack':attack('front',isx=.9)},
   '34':{'idle':BREATH,'walk':walk4(.97,1.01),'run':run6(4,(0,3,6)),'attack':attack('34',isx=.9)},
   'back':{'idle':BREATH,'walk':walk4(.97,1.01),'run':run6(0,(0,3,6)),'attack':_tk(attack('back',isx=.95))}},
  'note':'v57: upright armoured march (side 8 keys s1 c1 p1 k1 c2 c2-squash p2 k2 from 2 GenerateImage strips, bare-headed with hair swing, shield carried forward) + shield-braced longsword attack for all 4 views; halo glow cleared to the on-model ring; impact blades tucked toward the ground so the lunge fits the 96px cell; idle = crisp sprite.png breathing; run = march keys + lean/lift'}
# v58 holy_knight side plan (shield forward): walk/run/attack from the composited h* keys; idle (and the attack 'ready' bookends) stay the on-model
# sprite.png pose (shield resting on the near arm, like the 34/front idle), so the shield is raised forward as he sets off / braces
CFG['holy_knight']['plan']['side']={'idle':BREATH,
  'walk':[('hns1',1,1,5,0),('hnb',1,1,0,0),('hnk1',1,1,0,0),('hnd',1,1,0,0),('hna',1,1,0,0),('hnk2',1,1,3,0),('hnc',.985,1,0,0),('hn0',1,1,0,0)],
  'run':[('hns1',.97,1,6,0),('hnk1',1,1,4,4),('hnd',1.01,1,4,7),('hna',.97,1,4,0),('hnk2',1,1,5,4),('hnc',1.01,1,4,7)],
  'attack':[('ready',1,1,0,0),('hnwindup',1,1,0,0),('hnwindup',1.0,1,-3,0),('hnmid',1,1,0,0),('hnimpact',1,.9,0,0),('hnimpact',.97,.91,2,0),('hnrecover',1,1,0,0),('ready',1,1,0,0)]}
CFG['holy_knight']['note']+=' | v58: side walk/run/attack re-keyed with the shield carried FORWARD in front of the torso (shield-less GenerateImage keys + on-model shield composited by v58_shield.py, weapon kept in front where the slash crosses)'
# v58b: holy_knight side idle + attack 'ready' bookends use the shield-forward composite hn0 (no shield pop idle->walk/attack);
# hurt/victory/death side clips rebuilt from the same composite keys with opt-in tile fx (flash/tint, gold glow, ember dissolve) -> no pop either
_HN=lambda seq:[('hn0',)+tuple(r[1:]) if r[0]=='ready' else r for r in seq]
_sd=CFG['holy_knight']['plan']['side']
_sd['idle']=_HN(BREATH); _sd['attack']=_HN(_sd['attack'])
_sd['hurt']=[('hn0',1,1,-5,0,{'tint':(255,245,230,.45)}),('hn0',.985,1,-9,0,{'tint':(200,40,30,.22)}),('hn0',.99,1,-6,0,{'tint':(200,40,30,.1)}),('hn0',1,1,-2,0)]
_sd['victory']=[('hn0',1,1,0,0),('hn0',1.01,1,0,0),('hnrecover',1,1,0,0),('hnrecover',1.01,1,0,0,{'tint':(255,210,120,.08),'sparks':(3,1)}),
                ('hnrecover',1.015,1,0,0,{'tint':(255,210,120,.14),'sparks':(5,2)}),('hnrecover',1.01,1,0,0,{'tint':(255,210,120,.1),'sparks':(4,3)}),
                ('hnrecover',1.005,1,0,0,{'tint':(255,210,120,.06),'sparks':(3,4)}),('hnrecover',1,1,0,0,{'sparks':(2,5)})]
_sd['death']=[('hn0',1,1,-3,0,{'tint':(200,40,30,.2)}),('hn0',.97,1.01,-6,0),('hn0',.94,1.02,-8,0,{'dissolve':(.06,7)}),('hn0',.91,1.03,-9,0,{'dissolve':(.14,7)}),
              ('hn0',.89,1.03,-9,0,{'dissolve':(.24,7),'sparks':(3,11)}),('hn0',.88,1.03,-9,0,{'dissolve':(.36,7),'sparks':(5,12)}),('hn0',.87,1.03,-9,0,{'dissolve':(.48,7),'sparks':(6,13)}),
              ('hn0',.87,1.03,-9,0,{'dissolve':(.6,7),'sparks':(7,14)}),('hn0',.87,1.03,-9,0,{'dissolve':(.72,7),'sparks':(7,15)}),('hn0',.87,1.03,-9,0,{'dissolve':(.84,7),'sparks':(6,16)}),
              ('hn0',.87,1.03,-9,0,{'dissolve':(.94,7),'sparks':(5,17)}),('hn0',.87,1.03,-9,0,{'dissolve':(1.01,7),'sparks':(2,18)})]
CFG['holy_knight']['note']+=' | v58b: side idle/attack ready + hurt/victory/death rebuilt from the shield-forward composite (no shield pop)'
# ---- v62: necromancer/sorcerer (+_f) walk + run rebuilt (8 distinct GenerateImage keys per view); Artbot2 v16 idle/attack/hurt/victory/death tiles kept (not in plan) ----
def run6k(keys,lean=6,lift=(0,5,9)):
    sy=(.96,1.0,1.02); return [(k,sy[i%3],1,lean,lift[i%3]) for i,k in enumerate(keys)]
def walk8(keys,leans=None):
    leans=leans or [0]*8; return [(k,1,1,l,0) for k,l in zip(keys,leans)]
CFG['necromancer']={
  'scale':{'side':142/422,'front':0.297,'34':0.297,'back':0.297},
  'kmul':{},'tone_ref':'idle',
  'plan':{
   'side':{'walk':[('b4',1.05,1,6,0),('a4',1,1,0,0),('b1',1,1,0,0),('a3',1,1,0,0),('a2',1,1,0,0),('b2',1,1,-2,0),('b3',1,1,-3,0),('a1',1,1,0,0)],
           'run':run6k(['a4','b1','a3','b2','b3','a1'],5)},
   'front':{'walk':[('fa1',1,1,-3,0),('fa4',1,1,-1,1),('fb2',1,1,2,2),('fb4',1,1,0,0),('fa3',1,1,3,0),('fb1',1,1,1,1),('fa2f',1,1,-2,2),('fb3',1,1,0,0)],
            'run':run6k(['fa1','fb2','fa4','fa3','fa2f','fb4'],0)},
   '34':{'walk':[('ta1',1,1,3,0),('tb3',1,1,2,0),('ta3',1,1,3,2),('tc4',1,1,4,1),('ta2',1,1,3,0),('tb4',1,1,2,0),('ta4',1,1,3,2),('tb1',1,1,4,1)],
         'run':run6k(['ta1','ta3','tc4','ta2','ta4','tb1'],5)},
   'back':{'walk':[('ba1',1,1,2,0),('ba4',1.08,1,0,0),('ba2',1,1,-2,2),('ba3',1,1,0,1),('bb1',1,1,-2,0),('bb2',1,1,0,0),('bb3',1,1,2,2),('bb4',1,1,0,1)],
           'run':run6k(['ba1','ba2','bb3','bb1','bb2','bb4'],0)}},
  'note':'v62: walk+run rebuilt (ArtBot) as a hunched staff-crutch shamble from 8 distinct GenerateImage key poses per view (2 side, 2 front, 2 back, 3 34 strips; v16 frames + turnarounds as refs); v58_bghole cleared backdrop holes (staff ring / arm gaps); colour-matched to the kept Artbot2 v16 idle; idle/attack/hurt/victory/death = Artbot2 v16'}
CFG['necromancer_f']={
  'scale':{'side':142/474,'front':142/498,'34':142/505,'back':142/508},
  'kmul':{'back_bb1':1.08,'back_bb2':1.08,'back_bb3':1.08},'tone_ref':'idle',
  'plan':{
   'side':{'walk':[('b1',1,1,0,0),('a3',1,1,0,0),('a4',1,1,0,0),('b3',1,1,0,0),('b2',1,.92,-5,0),('b4',1,1,0,0),('a2',1,1,-2,0),('a1',1,1,0,0)],
           'run':run6k(['a1','a3','a4','b3','b4','a2'],5)},
   'front':{'walk':[('fb1',1,1,2,1),('fb2',1,1,-2,0),('fa2',1,1,0,1),('fb3',1,1,-1,0),('fa1',1,1,3,0),('fb4',1,1,0,1),('fa4',1,1,-2,1),('fa3',1,1,-2,0)],
            'run':run6k(['fb1','fb2','fa2','fb3','fa1','fb4'],0)},
   '34':{'walk':[('ta1',1,1,3,0),('tb1',1,1,2,0),('ta3',1,1,3,2),('tb4',1,1,4,1),('ta2',1,1,3,0),('tb2',1,1,2,0),('ta4',1,1,3,2),('tb3',1,1,4,1)],
         'run':run6k(['ta1','ta3','tb4','ta2','tb2','tb3'],5)},
   'back':{'walk':[('ba1',1,1,2,0),('bb1',1,1,0,0),('bb2',1,1,-2,2),('ba4',1,1,0,1),('ba2',1,1,-2,0),('bb3',1,1,0,0),('bc2',1,1,2,2),('ba3',1,1,0,1)],
           'run':run6k(['ba1','bb2','ba4','ba2','bb3','bc2'],0)}},
  'note':'v62: walk+run rebuilt (ArtBot) as a hunched staff-crutch shamble from 8 GenerateImage key poses per view (2 side, 2 front, 3 back, 2 34 strips; v16 frames + turnarounds as refs; front fa1/fa3 are near-twin gens told apart by shoulder tilt); v58_bghole + v62_defringe; colour-matched to the kept Artbot2 v16 idle; idle/attack/hurt/victory/death = Artbot2 v16'}
CFG['sorcerer']={
  'scale':{'side':142/495,'front':142/534,'34':142/531,'back':142/518},
  'kmul':{'back_bb2':1.04,'back_bb2m':1.04,'back_bb3':1.03,'back_bb4':1.05},'tone_ref':'idle',
  'plan':{
   'side':{'walk':[('b2',1,.9,-3,0),('a1',1,1.1,-4,0),('b1',1,1,0,0),('b3',1,1,2,2),('b4',1,1,0,1),('a4',1,1,0,0),('a2',1,1,2,0),('a3',1,1,3,2)],
           'run':run6k(['a1','b1','b3','a4','a2','a3'],3)},
   'front':{'walk':[('fb2',1,1,2,0),('fb3',1,1,2,0),('fa2',1,1,0,2),('fc1m',1,1,-1,2),('fc2m',1,1,-2,0),('fb3m',1,1,-2,0),('fa3',1,1,0,2),('fc1',1,1,1,2)],
            'run':run6k(['fb2','fb3','fc1m','fc2m','fb3m','fc1'],0)},
   '34':{'walk':[('ta1',1,1,1,0),('ta2',1,1,1,0),('ta3',1,1,0,2),('tb4',1,1,0,1),('tb3',1,1,1,0),('tb2',1,1,1,0),('ta4',1,1,0,2),('tb1',1,1,0,1)],
         'run':run6k(['ta1','ta2','tb4','tb3','tb2','tb1'],3)},
   'back':{'walk':[('bb2',1,1,-1,0),('ba2',1,1,-1,0),('ba1',1,1,0,2),('bb4',1,1,1,2),('bb2m',1,1,1,0),('ba2m',1,1,1,0),('ba4',1,1,0,2),('bb3',1,1,-1,2)],
           'run':run6k(['bb2','ba2','bb4','bb2m','ba2m','bb3'],0)}},
  'note':'v62: walk+run rebuilt (ArtBot) as an upright book-reading glide with a swaying coat from 8 GenerateImage key poses per view (2 side, 4 front, 2 back, 2 34 strips; v16 frames + turnarounds as refs); the gens favour one leading boot in front/back so the other leg half is a lower-body mirror (v62_mirlow: coat+boots below 58% mirrored, book hand untouched); v58_bghole + v62_defringe; colour-matched to the kept Artbot2 v16 idle; idle/attack/hurt/victory/death = Artbot2 v16'}
CFG['sorcerer_f']={
  'scale':{'side':142/500,'front':142/557,'34':142/546,'back':142/552},
  'kmul':{'side_a1':1.04,'side_a2':1.04,'side_b2':1.04,'side_b3':1.03,'side_c1':1.07,'side_c2':1.04,'front_fb2':1.05,'front_fb2m':1.05,'back_bb1':1.04,'back_bb2':1.04,'back_bb3':1.04,'back_bb4':1.04},'tone_ref':'idle',
  'plan':{
   'side':{'walk':[('a4',1,1,0,2),('b4',1,1,0,1),('b2',1,1,-1,0),('c1',1,1,1,0),('b3',1,1,0,2),('c2',1,1,0,1),('a1',1,1,-1,0),('a2',1,1,1,0)],
           'run':run6k(['b4','b2','c1','b3','a1','a2'],3)},
   'front':{'walk':[('fb2',1,1,-1,2),('fa1m',1,1,-2,0),('fa2m',1,1,-1,0),('fa3m',1,1,0,2),('fb2m',1,1,1,2),('fa1',1,1,2,0),('fa2',1,1,1,0),('fa3',1,1,0,2)],
            'run':run6k(['fb2','fa1m','fa2m','fb2m','fa1','fa2'],0)},
   '34':{'walk':[('ta1',1,1,1,0),('ta2',1,1,1,0),('ta3',1,1,0,2),('ta4',1,1,0,1),('td2',1,1,1,0),('tc2',1,1,1,0),('tc3',1,1,0,2),('td3',1,1,0,1)],
         'run':run6k(['ta1','ta2','ta3','td2','tc2','tc3'],3)},
   'back':{'walk':[('ba4',1,1,0,2),('bb4',1,1,1,1),('ba2',1,1,1,0),('bb2',1,1,1,0),('ba3',1,1,0,2),('bb1',1,1,-1,1),('ba1',1,1,-1,0),('bb3',1,1,-1,0)],
           'run':run6k(['bb4','ba2','bb2','ba3','bb1','ba1'],0)}},
  'note':'v62: walk+run rebuilt (ArtBot) as an upright book-reading glide with a swaying coat from GenerateImage key poses (3 side, 2 front, 2 back, 3 34 strips; v16 frames + turnarounds as refs); front other-leg half via v62_mirlow lower-body mirror; 34 uses 3 strips to avoid near-twin gens; side stride keys scaled +4% (c1 +7%) so the glide keeps its height; v58_bghole + v62_defringe; colour-matched to the kept Artbot2 v16 idle; idle/attack/hurt/victory/death = Artbot2 v16'}
