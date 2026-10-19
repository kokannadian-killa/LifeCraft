# "2.5D everything": decrepit-gothic buildings + dead trees pre-rendered in Blender from consistent views, then painted (tools/paint25d.py).
# blender -b -P build25d.py -- <out_dir> <kind> <variant_seed> [width_m]
import bpy, sys, math, os, random, json
sys.path.insert(0,'/workspace/lifecraft/art/sprites/tools'); import spritekit as K; import bhelp as B
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view
a=sys.argv[sys.argv.index('--')+1:]; out,kind,seed=a[0],a[1],int(a[2]); W=float(a[3]) if len(a)>3 else 0; random.seed(seed); R_=math.radians
RUIN=kind.endswith('_ruin'); kind=kind[:-5] if RUIN else kind
K.reset(); K.lights(key_e=3.0,fill_e=1.4,rim_e=3.4); cam=K.camera(target=(0,0,0),ortho=10,elev=16,dist=60)
sc=bpy.context.scene; sc.cycles.use_denoising=True
def sun(n,pos,e,c):   # camera-relative key so every view's facade reads (billboards: light follows the camera)
    d=bpy.data.lights.new(n,'SUN'); d.energy=e; d.color=c; o=bpy.data.objects.new(n,d); sc.collection.objects.link(o)
    o.rotation_euler=(Vector((0,0,0))-Vector(pos)).to_track_quat('-Z','Y').to_euler()
sun('camkey',(-2,-20,14),2.6,(1,.82,.62)); sun('camfill',(20,-6,6),.8,(.62,.72,1))
T=B.tex
_v=random.Random(seed*7+len(kind)); _t=lambda c: tuple(min(1,x*_v.uniform(.78,1.18)) for x in c)   # QA10: per-variant paint/wood tint so _n/_m/_w differ beyond width
plank=T('plank','plank_wall',_t((.55,.5,.45)),.5); siding=T('siding','plank_wall',_t((.5,.52,.5)),.6); shingle=T('shingle','shingle_roof',(.62,.6,.62),.5)
timber=K.mat('timber',(.06,.045,.035),rough=.85,noise=.5,noise_scale=5); thatch=K.mat('thatch',(.32,.24,.12),rough=1,noise=.8,noise_scale=22,col2=(.12,.09,.05)); slate=T('slate','shingle_roof',(.38,.42,.5),.6); char=K.mat('char',(.03,.025,.02),rough=.95,noise=.6,noise_scale=9,col2=(.12,.05,.02))
plaster=T('plaster','cracked_plaster',(.6,.58,.54),.4); stone=T('stone','mossy_stone_wall',(.8,.8,.8),.5); door=T('door','wood_door',(.7,.7,.7),1.0)
dk=K.mat('dk',(.04,.04,.05),rough=.8); trim=K.mat('trim',(.16,.14,.13),rough=.7); rust=K.mat('rust',(.3,.14,.07),rough=.8,metal=.4)
warm=K.mat('warmwin',(.8,.44,.16),emit=(1,.5,.16),es=1.3); glass=K.mat('glass',(.16,.1,.05),rough=.3,metal=.1,emit=(.6,.3,.1),es=.25)
def window(x,y,z,w,h,face='-y',lit=None,gothic=False):
    lit=random.random()<.35 if lit is None else lit
    if RUIN: lit=False
    if face=='-y': B.box((w+.16,.08,h+.16),(x,y-.02,z),trim); B.box((w,.1,h),(x,y-.04,z),warm if lit else glass)
    else: B.box((.08,w+.16,h+.16),(x+.02 if x>0 else x-.02,y,z),trim); B.box((.1,w,h),(x+.04 if x>0 else x-.04,y,z),warm if lit else glass)
    if gothic and face=='-y':   # pointed arch head
        B.box((w*.71,.1,w*.71),(x,y-.04,z+h/2),warm if lit else glass,(0,R_(45),0)); B.box((w*.71+.16,.08,w*.71+.16),(x,y-.02,z+h/2),trim,(0,R_(45),0))
    if not lit and random.random()<.4:   # boarded
        for k in (-1,1): B.box((w*1.15,.05,.12),(x,y-.1,z+k*h*.2),plank,(0,R_(random.uniform(-15,15)),0))
def corners(w,d,h,m=None):   # corner boards + gutters + downspout: breaks up flat walls
    m=m or trim
    for sx in (-1,1):
        for sy in (-1,1): B.box((.18,.18,h),(sx*(w/2+.02),sy*(d/2+.02),h/2),m)
    for sy in (-1,1): B.box((w+.3,.14,.12),(0,sy*(d/2+.08),h-.05),rust)
    B.box((.1,.1,h),(w/2+.12,-d/2-.12,h/2),rust,(R_(random.uniform(-4,4)),0,0))
def grid_windows(w,d,h,floors,cols,face='-y',gothic=False,skip=None,z0=1.5,fh=3.0):
    for f in range(floors):
        for c in range(cols):
            if skip and (f,c) in skip: continue
            x=-w/2+w*(c+.5)/cols
            if face=='-y': window(x,-d/2,z0+f*fh,.9,1.4,gothic=gothic); shutters(x,-d/2,z0+f*fh,.9,1.4)
            elif face=='+y': B.box((.9,.1,1.4),(x,d/2+.04,z0+f*fh),glass); B.box((1.06,.08,1.56),(x,d/2+.02,z0+f*fh),trim)
def shutters(x,y,z,w,h):
    if random.random()<.45:
        for k in (-1,1):
            if random.random()<.8: B.box((.38,.06,h),(x+k*(w/2+.22),y-.06,z),plank,(0,R_(random.uniform(-6,6) if random.random()<.3 else 0),0))
def sideways(w,d,h,floors,cols):
    for f in range(floors):
        for c in range(cols): window(w/2,-d/2+d*(c+.5)/cols,1.5+f*3.0,.9,1.4,face='x')
size=[0,0,0]; clips=[('idle',1,1,True,1)]; views=['front','34','side','back']; cell=256
if kind=='house':   # one-storey bungalow, decrepit gothic: steep front-facing gable, pointed windows, sagging stoop, chimney
    w=W or 8; d=10; h=3.0; rh=w*.55
    B.box((w,d,h),(0,0,h/2),siding); B.box((w+.1,d+.1,.4),(0,0,.2),stone)
    B.gable(d+.6,w+.7,rh,(0,0,h),shingle,rz=R_(90)); B.endwall(d,w,rh-.05,(0,0,h),siding,rz=R_(90))
    B.box((.7,.7,2.0),(w*.22,1.5,h+rh*.85),stone)
    n=2 if w<9 else 3; xs=[-w/2+w*(i+1)/(n+1) for i in range(n)]
    for i,x in enumerate(xs):
        if i==n//2: B.box((1.0,.12,2.1),(x,-d/2-.05,1.05),door); B.box((1.6,1.2,.15),(x,-d/2-.6,.3),plank,(R_(3),R_(2),0))
        else: window(x,-d/2,1.6,.9,1.5,gothic=True)
    window(0,-d/2-.35,h+rh*.38,.6,.9,gothic=True,lit=random.random()<.5)   # attic lancet
    for y in (-2.5,0.5,3): window(w/2,y,1.6,.9,1.4,face='x')
    corners(w,d,h)
    for x in xs:
        if x!=xs[n//2]: shutters(x,-d/2,1.6,.9,1.5)
    B.box((w*.9,.05,.16),(0,-d/2-.03,h-.3),trim)   # fascia band
    for y in (-2,2): window(-w/2,y,1.6,.9,1.4,face='x')
    for x in (-w*.25,w*.25): B.box((.9,.1,1.3),(x,d/2+.04,1.6),glass); B.box((1.06,.08,1.46),(x,d/2+.02,1.6),trim)
    B.box((.08,.08,1.2),(0,-d/2-.4,h+rh+.4),rust); B.box((.5,.05,.06),(0,-d/2-.4,h+rh+.75),rust)   # iron finial cross-bar
    size=[w,h+rh+1,d]
elif kind=='garage':
    w=W or 4.5; d=6.5; h=2.6
    B.box((w,d,h),(0,0,h/2),plank); B.gable(d+.4,w+.4,1.6,(0,0,h),shingle,rz=R_(90)); B.endwall(d,w,1.55,(0,0,h),plank,rz=R_(90))
    dw=w*.75; B.box((dw,.1,2.1),(0,-d/2-.03,1.05),dk)
    for k in range(5): B.box((dw,.06,.05),(0,-d/2-.09,.25+k*.42),plank,(0,R_(random.uniform(-3,3)),0))
    B.box((dw*.5,.07,.7),(random.choice((-1,1))*dw*.22,-d/2-.1,1.4),plank,(0,R_(random.uniform(-25,25)),0))
    window(w/2,1.0,1.5,.8,.7,face='x'); B.box((.12,.12,.9),(w/2+.2,-d/2-.2,.45),rust)
    corners(w,d,h)
    for sx in (-1,1): B.box((.08,d+.5,.28),(sx*(w/2+.22),0,h+.02),plank)   # QA15: textured fascia boards along the eaves
    B.box((w+.4,.08,.22),(0,-d/2-.22,h+.05),plank)
    size=[w,h+1.6,d]
elif kind=='two_storey':
    w=W or 9; d=9; h=6.0; rh=w*.5
    B.box((w,d,h),(0,0,h/2),siding); B.box((w+.1,d+.1,.5),(0,0,.25),stone); B.box((w+.2,d+.2,.18),(0,0,3.0),trim)
    B.gable(d+.6,w+.7,rh,(0,0,h),shingle,rz=R_(90)); B.endwall(d,w,rh-.05,(0,0,h),siding,rz=R_(90))
    c=max(2,int(w//3)); grid_windows(w,d,h,2,c,gothic=True,skip={(0,c//2)}); B.box((1.0,.12,2.2),(-w/2+w*(c//2+.5)/c,-d/2-.05,1.1),door)
    window(0,-d/2-.35,h+rh*.35,.6,1.0,gothic=True); sideways(w,d,h,2,3); grid_windows(w,d,h,2,c,face='+y'); corners(w,d,h)
    B.box((.8,.8,3),(w*.25,0,h+rh*.6),stone); size=[w,h+rh+.8,d]
elif kind=='shed':
    w=W or 3; d=3.5; h=2.3
    B.box((w,d,h),(0,0,h/2),plank); B.gable(d+.3,w+.3,1.0,(0,0,h),shingle,rz=R_(90)); B.endwall(d,w,.98,(0,0,h),plank,rz=R_(90))
    B.box((1.0,.1,1.9),(0,-d/2-.03,.95),door,(0,R_(4),0)); B.box((.2,.2,.2),(0,-d/2-.12,1.0),rust); size=[w,h+1,d]
elif kind=='apartment':   # 3-storey walk-up block, flat roof, parapet, iron fire escape
    w=W or 18; d=12; h=9.6
    B.box((w,d,h),(0,0,h/2),plaster); B.box((w+.3,d+.3,.5),(0,0,h+.25),stone); B.box((w+.1,d+.1,.6),(0,0,.3),stone)
    c=int(w//2.4); grid_windows(w,d,h,3,c,skip={(0,c//2)},fh=3.1); B.box((1.6,.12,2.3),(-w/2+w*(c//2+.5)/c,-d/2-.05,1.15),door)
    B.box((1.8,.15,.15),(-w/2+w*(c//2+.5)/c,-d/2-.6,2.5),trim); sideways(w,d,h,3,4); grid_windows(w,d,h,3,c,face='+y',fh=3.1)
    for f in range(1,3): B.box((2.4,1.0,.08),(w/2-2,-d/2-.6,f*3.1+.1),rust); B.box((2.4,.04,.9),(w/2-2,-d/2-1.08,f*3.1+.55),rust)
    B.box((.08,.08,6.5),(w/2-3.1,-d/2-1.0,4.6),rust,(R_(18),0,0)); B.box((1.2,1.2,1.4),(-w*.3,0,h+1.2),plaster)
    size=[w,h+1.9,d+1.2]
elif kind=='shop':   # strip-mall unit row: flat roof, big boarded / lit storefront glass, sign band
    w=W or 14; d=10; h=4.2
    B.box((w,d,h),(0,0,h/2),plaster); B.box((w+.3,d+.3,1.1),(0,0,h+.3),stone)
    units=max(1,int(w//6))
    for u in range(units):
        x=-w/2+w*(u+.5)/units; uw=w/units*.8
        lit=random.random()<.4; B.box((uw*.75,.1,2.3),(x-uw*.1,-d/2-.04,1.4),warm if lit else glass); B.box((uw*.75+.2,.08,2.5),(x-uw*.1,-d/2-.02,1.4),trim)
        B.box((.9,.12,2.2),(x+uw*.42,-d/2-.05,1.1),door)
        if not lit and random.random()<.6:
            for k in range(3): B.box((uw*.7,.05,.25),(x-uw*.1,-d/2-.1,.8+k*.6),plank,(0,R_(random.uniform(-6,6)),0))
        B.box((uw*.9,.12,.7),(x,-d/2-.08,h-.3),K.mat(f'sign{u}',(.22+random.random()*.2,.12,.09),rough=.6,emit=(1,.35,.2) if random.random()<.3 else None,es=1.5))
    B.box((w+.4,1.6,.12),(0,-d/2-.8,3.1),trim,(R_(-6),0,0)); size=[w,h+.9,d+1.6]
elif kind=='chapel':   # small gothic stone chapel with spire, lancet windows, rose window glow
    w=W or 7; d=14; h=6.5; rh=w*.95
    B.box((w,d,h),(0,0,h/2),stone); B.gable(d+.5,w+.6,rh,(0,0,h),shingle,rz=R_(90)); B.endwall(d,w,rh-.05,(0,0,h),stone,rz=R_(90))
    B.box((3,3,h+5),(0,-d/2-1.2,(h+5)/2),stone); bpy.ops.mesh.primitive_cone_add(vertices=4,radius1=2.3,depth=9,location=(0,-d/2-1.2,h+5+4.5),rotation=(0,0,R_(45))); K.obj_mat(bpy.context.object,shingle)
    B.box((.12,.12,1.6),(0,-d/2-1.2,h+5+9.6),rust); B.box((.8,.12,.12),(0,-d/2-1.2,h+5+9.9),rust); window(0,-d/2-2.72,h+3,.7,1.4,gothic=True,lit=True)
    B.box((1.4,.12,2.6),(0,-d/2-2.75,1.3),door); window(0,-d/2-2.7,4.6,.9,1.6,gothic=True,lit=True)
    for i in range(4): window(w/2,-d/2+2+i*3.2,2.8,.8,2.4,face='x',lit=random.random()<.6)
    for i in range(3): bpy.ops.mesh.primitive_cone_add(vertices=4,radius1=.25,depth=1.0,location=(sx:=random.choice((-1,1))*w/2,-d/2+3+i*4,h+.5)); K.obj_mat(bpy.context.object,stone)
    for i in range(5): B.box((.5,.15,.9),(random.uniform(-w,w)*1.2,-d/2-5-random.uniform(0,3),.45),stone,(R_(random.uniform(-12,12)),0,0))   # gravestones
    size=[w*2.4,h+5+10.6,d+8]
elif kind=='school':   # one-storey prairie school: long brick wing, bell cupola, row of tall windows
    w=W or 24; d=12; h=4.4
    brick=T('brick','plank_wall',(1.1,.55,.42),.7)
    B.box((w,d,h),(0,0,h/2),brick); B.box((w+.4,d+.4,.6),(0,0,h+.3),stone)
    c=int(w//2.6); grid_windows(w,d,h,1,c,skip={(0,c//2)},z0=2.2); B.box((2.0,.12,2.6),(-w/2+w*(c//2+.5)/c,-d/2-.05,1.3),door)
    B.box((3,3,h+5),(0,-d/2-1.0,(h+5)/2),brick); B.box((2.4,2.4,2),(0,-d/2-1.0,h+6),plank); B.box((1,.1,1.4),(0,-d/2-2.25,h+6),dk); bpy.ops.mesh.primitive_cone_add(vertices=4,radius1=2.2,depth=4,location=(0,-d/2-1.0,h+9),rotation=(0,0,R_(45))); K.obj_mat(bpy.context.object,shingle); B.box((.1,.1,1.4),(0,-d/2-1.0,h+11.6),rust); sideways(w,d,h,1,3)
    B.box((.1,.1,7),(w/2+2,-d/2-2,3.5),rust); B.box((1.4,.03,.9),(w/2+2.7,-d/2-2,6.4),K.mat('flag',(.2,.05,.05),rough=.9),(0,R_(-8),0))
    size=[w+4,h+12.3,d+5]
elif kind=='farmhouse':   # two-storey prairie farmhouse with wrap porch and lean
    w=W or 9; d=8; h=5.8; rh=3.6
    B.box((w,d,h),(0,0,h/2),siding); B.gable(w+.6,d+.7,rh,(0,0,h),shingle); B.endwall(w,d,rh-.05,(0,0,h),siding)
    grid_windows(w,d,h,2,3,gothic=False,skip={(0,1)}); B.box((1.0,.12,2.2),(0,-d/2-.05,1.1),door); sideways(w,d,h,2,2); corners(w,d,h)
    B.box((w+.4,2.4,.2),(0,-d/2-1.2,.35),plank,(R_(2),0,0)); B.gable(w+.6,2.6,.9,(0,-d/2-1.2,2.8),shingle) 
    for x in (-w/2,-w/4,w/4,w/2): B.box((.18,.18,2.5),(x,-d/2-2.3,1.55),plank,(0,R_(random.uniform(-5,5)),0))
    B.box((.8,.8,2.4),(-w*.3,0,h+rh*.7),stone); size=[w+.6,h+rh+.9,d+2.6]
elif kind=='warehouse':   # corrugated industrial shed, roll doors, rust, one lit office window
    w=W or 20; d=14; h=6.5
    B.box((w,d,h),(0,0,h/2),K.mat('corr',(.32,.32,.33),rough=.55,metal=.7,noise=.8,noise_scale=1.6,col2=(.3,.15,.07)))
    B.gable(w+.4,d+.4,1.6,(0,0,h),K.mat('corrroof',(.25,.24,.24),rough=.6,metal=.6,noise=.8,noise_scale=1.2,col2=(.28,.13,.06)))
    for i in range(int(w//7)): x=-w/2+3.5+i*7; B.box((4,.12,4.5),(x,-d/2-.05,2.25),dk); [B.box((4,.06,.05),(x,-d/2-.12,.3+k*.5),rust) for k in range(9)]
    window(w/2-1.5,-d/2,2.0,1.6,1.0,lit=True); B.box((.6,.6,4),(-w/2+1,d/2-1,h+2),rust); size=[w,h+1.6+2,d]
elif kind=='barn':
    w=W or 12; d=9; h=4.5
    barnred=T('barnplank','plank_wall',(1.25,.42,.32),.5)
    B.box((w,d,h),(0,0,h/2),barnred); B.gable(w+.5,d+.6,4,(0,0,h),shingle,gambrel=True,hole=True); B.endwall(w,d,3.95,(0,0,h),barnred,gambrel=True)
    B.box((w-.2,d-.2,.05),(0,0,h-.02),dk)
    for x in (-w*.3,-w*.05,w*.2): B.box((.12,2.4,.12),(x,-d*.27,h+2.9),plank,(R_(-62),0,0))
    for x in (-w/2-.02,w/2+.02):
        B.box((.06,3,3.6),(x,0,1.8),dk)
        for a_ in (40,-40): B.box((.08,4.2,.14),(x*1.01,0,1.8),K.mat('wt',(.6,.57,.52),rough=.8),(R_(a_),0,0))
    for k in range(4): B.box((.24,.07,random.uniform(1,2.5)),(random.uniform(-w/2,w/2),-d/2-.03,random.uniform(1,2.5)),dk)
    B.box((1,.06,.9),(0,-d/2-.03,h+1.4),warm); size=[w+.5,h+4.1,d+.6]
elif kind=='grain_bins':
    tin=K.mat('tin',(.42,.44,.46),rough=.88,metal=.25,noise=.7,noise_scale=2.5,col2=(.32,.17,.08))
    n=int(W or 3)
    for i in range(n):
        x=-(n-1)*2.6/2+i*2.6; y=random.uniform(-.4,.4); B.cyl(1.2,3.6,(x,y,1.8),tin,28); B.cyl(1.25,1.0,(x,y,4.1),tin,28,r2=.2)
        for z in (.9,1.8,2.7): B.cyl(1.215,.06,(x,y,z),rust,28)
        B.box((.5,.06,.8),(x,y-1.22,.5),dk)
    size=[n*2.6,4.6,2.6]
elif kind=='elevator':
    w=5; d=5
    B.box((w,d,16),(0,0,8),plank); B.box((3.4,4.2,3.8),(0,0,17.9),plank); B.gable(3.6,4.6,3.2,(0,0,19.8),shingle); B.endwall(3.4,4.2,3.15,(0,0,19.8),plank)
    B.box((.12,.12,3),(0,0,24.4),rust); bpy.ops.mesh.primitive_cone_add(vertices=4,radius1=.45,depth=1.8,location=(0,0,23.6)); K.obj_mat(bpy.context.object,dk)
    B.box((7,3.8,5),(5.8,0,2.5),plank); B.gable(7.2,4.2,1.6,(5.8,0,5),shingle); B.endwall(7,3.8,1.58,(5.8,0,5),plank)
    for z in (4,8,12): [B.box((.6,.1,1.4),(xx,-d/2-.03,z),dk) for xx in (-1.2,1.2)]
    window(0,-2.1,18.3,.8,1.1,lit=True); window(5.8,-1.9,2.2,1.0,1.2,lit=True)
    B.box((4.2,.12,.8),(0,-d/2-.06,15),K.mat('sign',(.7,.63,.48),rough=.8,noise=.5,noise_scale=9,col2=(.38,.33,.24)))
    B.cyl(.15,18,(-3,-2.6,8.6),rust,8,(R_(10),0,0)); size=[13,25,d]
elif kind=='cottage_timber':   # medieval timber-frame / wattle-and-daub cottage, steep thatch
    w=W or 7; d=6; h=3.2; rh=w*.75
    B.box((w,d,h),(0,0,h/2),plaster); B.box((w+.1,d+.1,.5),(0,0,.25),stone)
    for x in [-w/2+w*i/4 for i in range(5)]: B.box((.22,.14,h),(x,-d/2-.05,h/2),timber); B.box((.14,.22,h),(w/2+.05 if x>0 else -w/2-.05,x*d/w,h/2),timber)
    B.box((w,.14,.22),(0,-d/2-.05,h-.1),timber); B.box((w,.14,.2),(0,-d/2-.05,1.0),timber)
    for x in (-w*.375,w*.125): B.box((.16,.12,h*1.1),(x,-d/2-.06,h/2),timber,(0,R_(35),0))
    B.gable(w+.9,d+1.2,rh,(0,0,h),thatch); B.endwall(w,d,rh-.05,(0,0,h),plaster)
    window(-w*.25,-d/2,1.7,.7,.9); window(w*.3,-d/2,1.7,.7,.9); B.box((1.0,.12,2.0),(w*.03,-d/2-.05,1.0),door); sideways(w,d,h,1,1)
    B.box((.8,.8,2),(w*.3,0,h+rh*.8),stone); size=[w+.9,h+rh+1.2,d+1.2]
elif kind=='cottage_stone':   # rubble-stone cottage, slate roof
    w=W or 7; d=6; h=3.0; rh=w*.6
    B.box((w,d,h),(0,0,h/2),stone); B.gable(w+.6,d+.8,rh,(0,0,h),slate); B.endwall(w,d,rh-.05,(0,0,h),stone)
    window(-w*.28,-d/2,1.6,.7,.9); window(w*.28,-d/2,1.6,.7,.9,gothic=True); B.box((1.0,.12,2.0),(0,-d/2-.05,1.0),door); B.box((1.6,.4,.15),(0,-d/2-.2,2.2),slate)
    sideways(w,d,h,1,2); B.box((.9,.9,2.4),(-w/2+.5,0,h+rh*.6),stone); size=[w+.6,h+rh+1,d+.8]
elif kind=='tavern':   # two-storey jettied timber tavern, hanging sign, lit windows
    w=W or 12; d=9; h1=3.2; h2=3.0; rh=4.5
    B.box((w,d,h1),(0,0,h1/2),stone); B.box((w+.8,d+.8,h2),(0,0,h1+h2/2),plaster)
    for x in [-(w+.8)/2+(w+.8)*i/6 for i in range(7)]: B.box((.22,.14,h2),(x,-(d+.8)/2-.05,h1+h2/2),timber)
    B.box((w+.8,.16,.24),(0,-(d+.8)/2-.05,h1+.1),timber); B.box((w+.8,.16,.24),(0,-(d+.8)/2-.05,h1+h2-.1),timber)
    B.gable(w+1.6,d+1.8,rh,(0,0,h1+h2),slate); B.endwall(w+.8,d+.8,rh-.05,(0,0,h1+h2),plaster)
    for i,x in enumerate([-w*.35,-w*.12,w*.12,w*.35]):
        if i==1: B.box((1.4,.12,2.3),(x,-d/2-.05,1.15),door)
        else: window(x,-d/2,1.7,1.0,1.1,lit=True if not RUIN else False)
        window(x*1.05,-(d+.8)/2,h1+1.6,.8,1.1,lit=random.random()<.6)
    B.box((1.6,.1,.1),(w/2-.5,-d/2-1.2,h1-.3),timber); B.box((1.0,.06,.8),(w/2-.5,-d/2-1.9,h1-.85),K.mat('tsign',(.35,.2,.1),rough=.7,emit=None if RUIN else (1,.5,.15),es=.6))
    for x in (-w*.3,w*.25): B.box((.9,.9,2.6),(x,d*.2,h1+h2+rh*.7),stone)
    sideways(w,d,h1,1,2); size=[w+1.6,h1+h2+rh+1.6,d+2.6]
elif kind=='watchtower':   # square stone watchtower, crenellations, lit top
    w=W or 5; h=14
    B.box((w,w,h),(0,0,h/2),stone); B.box((w+.8,w+.8,.6),(0,0,h+.3),stone)
    for i in range(4):
        for sx,sy in ((i/1.5-1,-1),(i/1.5-1,1),(-1,i/1.5-1),(1,i/1.5-1)): B.box((.6,.6,.9),(sx*(w/2+.1),sy*(w/2+.1),h+1.05),stone)
    bpy.ops.mesh.primitive_cone_add(vertices=4,radius1=w*.6,depth=4,location=(0,0,h+2.6),rotation=(0,0,R_(45))); K.obj_mat(bpy.context.object,slate)
    for z in (4,8): window(0,-w/2,z,.4,1.2,gothic=True,lit=False)
    window(0,-w/2,h-1.4,.8,1.4,gothic=True,lit=True); window(w/2,0,h-1.4,.8,1.4,face='x',lit=True)
    B.box((1.3,.12,2.3),(0,-w/2-.05,1.15),door); B.box((w+.6,w+.6,.8),(0,0,.4),stone); size=[w+1,h+4.6,w+1]
elif kind=='manor':   # gothic stone manor: central block, two wings, tall chimneys, lancet windows
    w=W or 20; d=10; h=7; rh=5
    B.box((w*.5,d,h),(0,0,h/2),stone); B.gable(w*.5+.6,d+.8,rh,(0,0,h),slate); B.endwall(w*.5,d,rh-.05,(0,0,h),stone)
    for sx in (-1,1):
        B.box((w*.25,d*.8,h*.8),(sx*w*.375,d*.05,h*.4),stone); B.gable(d*.8+.6,w*.25+.6,rh*.9,(sx*w*.375,d*.05,h*.8),slate,rz=R_(90)); B.endwall(d*.8,w*.25,rh*.9-.05,(sx*w*.375,d*.05,h*.8),stone,rz=R_(90))
        B.box((.9,.9,4),(sx*w*.2,d*.25,h+rh*.7),stone)
        for z in (1.8,4.3): window(sx*w*.375,-d*.35,z,.8,1.5,gothic=True)
    for x in (-w*.17,0,w*.17):
        for z in (1.8,4.6): 
            if not(x==0 and z<3): window(x,-d/2,z,.9,1.6,gothic=True)
    B.box((1.6,.14,2.8),(0,-d/2-.05,1.4),door); window(0,-d/2-.3,h+rh*.4,1.0,1.0,gothic=True,lit=not RUIN)
    sideways(w*.5,d,h,2,2); size=[w+.6,h+rh+2.5,d+.8]
elif kind=='rubble':   # collapsed house: just a rubble heap, charred beams, one standing chimney
    w=W or 8; d=w*.9
    for k in range(int(w*9)):
        r=random.random(); B.box((random.uniform(.3,1.4),random.uniform(.3,1.2),random.uniform(.2,.6)),(random.gauss(0,w/4),random.gauss(0,d/4),random.uniform(0,1.5)*(1-r*.6)),random.choice((stone,plank,shingle,char)),(R_(random.uniform(-40,40)),R_(random.uniform(-40,40)),R_(random.uniform(0,90))))
    for k in range(int(w)): B.box((.22,.22,random.uniform(2,5)),(random.gauss(0,w/4),random.gauss(0,d/4),1),char,(R_(random.uniform(-70,70)),R_(random.uniform(-70,70)),0))
    B.box((.9,.9,4.5),(w*.25,d*.15,2.25),stone); size=[w+1,4.6,d+1]
elif kind.startswith('tree_') or kind in('shrub','stump'):
    views=['front']; cell=320
    bark=T('barkt','tree_bark',(.85,.78,.7),1.2)   # QA1: lifted bark so dead trees read on dark ground
    birchm=K.mat('birch',(.72,.7,.66),rough=.8,noise=.8,noise_scale=6,col2=(.08,.07,.06))
    needles=K.mat('needles',(.07,.06,.04),rough=.95,noise=.7,noise_scale=14,col2=(.13,.1,.05))
    piv=bpy.data.objects.new('sway',None); sc.collection.objects.link(piv)
    def limb(p0,dirv,L,r,m,depth,up=.3,spread=35,kids=3):
        d=Vector(dirv).normalized(); p1=Vector(p0)+d*L
        bpy.ops.mesh.primitive_cone_add(vertices=8,radius1=r,radius2=r*.62,depth=L,location=(Vector(p0)+p1)/2)
        o=bpy.context.object; o.rotation_euler=d.to_track_quat('Z','Y').to_euler(); K.obj_mat(o,m); o.parent=piv
        if depth>0:
            for k in range(kids):
                ang=random.uniform(0,6.28); q=Vector((math.cos(ang),math.sin(ang),0))*math.sin(R_(spread))+d*math.cos(R_(spread))
                q=(q+Vector((0,0,up))).normalized(); limb(p1-d*random.uniform(0,L*.3),q,L*random.uniform(.55,.75),r*.6,m,depth-1,up,spread,kids)
        return p1
    if kind=='tree_spruce':
        Ht=7+random.uniform(-1,2); limb((0,0,0),(random.uniform(-.05,.05),0,1),Ht,.22,bark,0)
        for i in range(14):   # drooping dead whorls, sparse brown needle clumps near the top
            z=1.2+i*(Ht-1.6)/14; L=(1-z/Ht)*2.4+.3
            for k in range(random.randint(2,4)):
                ang=random.uniform(0,6.28); e=limb((0,0,z),(math.cos(ang),math.sin(ang),-.35),L,.05,bark,1,up=-.3,spread=40,kids=3)
                if False:
                    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2,radius=L*.22,location=e); c=bpy.context.object; c.scale=(1.3,1.3,.35); d_=c.modifiers.new('d','DISPLACE'); tx=bpy.data.textures.new('n','CLOUDS'); tx.noise_scale=.15; d_.texture=tx; d_.strength=.12; K.obj_mat(c,needles); c.parent=piv
        size=[4,Ht,4]
    elif kind=='tree_poplar':
        Ht=10+random.uniform(-1,2); limb((0,0,0),(random.uniform(-.04,.04),0,1),Ht,.3,bark,0)
        for i in range(16):   # narrow upward-sweeping dead crown (poplar/aspen)
            z=Ht*(.3+.65*i/16); ang=random.uniform(0,6.28); L=(1.2+2.2*(1-abs(i/16-.45)))*.8
            limb((0,0,z),(math.cos(ang)*.5,math.sin(ang)*.5,1),L,.07,bark,2,up=1.2,spread=25,kids=2)
        size=[3.5,Ht,3.5]
    elif kind=='tree_birch':
        Ht=8+random.uniform(-1,1.5)
        bark2=birchm
        for k in range(random.choice((1,2,3))):
            ang=random.uniform(0,6.28); limb((math.cos(ang)*.2*k,math.sin(ang)*.2*k,0),(math.cos(ang)*.12*k,math.sin(ang)*.12*k,1),Ht,.16,birchm,0)
            for i in range(9):
                z=Ht*(.35+.6*i/9); a2=random.uniform(0,6.28)
                limb((math.cos(ang)*.12*k*z/Ht,math.sin(ang)*.12*k*z/Ht,z),(math.cos(a2),math.sin(a2),.6),1.4+1.2*(1-i/9),.05,birchm,2,up=.4,spread=35,kids=2)
        size=[4,Ht,4]
    elif kind=='shrub':
        for k in range(18):
            ang=random.uniform(0,6.28); limb((0,0,0),(math.cos(ang)*.6,math.sin(ang)*.6,1),random.uniform(.8,1.4),.03,bark,2,up=.6,spread=30,kids=2)
        size=[2,1.6,2]
    elif kind=='stump':
        r=random.uniform(.3,.45); B.cyl(r,.6,(0,0,.3),bark,12,r2=r*.9)
        for k in range(5): 
            ang=k*1.25+random.uniform(-.3,.3); limb((math.cos(ang)*r*.8,math.sin(ang)*r*.8,.15),(math.cos(ang),math.sin(ang),-.7),.5,.1,bark,0)
        for k in range(6): bpy.ops.mesh.primitive_cone_add(vertices=4,radius1=.07,depth=random.uniform(.15,.35),location=(math.cos(k)*r*.6,math.sin(k)*r*.6,.65)); K.obj_mat(bpy.context.object,bark); bpy.context.object.parent=piv
        size=[1.2,.9,1.2]
    if kind!='stump':
        for f in range(1,7): piv.rotation_euler=(R_(.9*math.sin(f/6*6.283)),R_(.5*math.cos(f/6*6.283)),0); piv.keyframe_insert('rotation_euler',frame=f)
        clips=[('sway',1,6,True,5)]
# decay pass (Ko: more realistic + decrepit): sag/lean, grime streaks + water stains + ground damp, vines, base debris, AO-ish sky
if views!=['front'] and kind!='rubble':
    H=size[1]; Wd=size[0]; D=size[2]
    sc.world.node_tree.nodes['Background'].inputs[1].default_value=1.6
    for o in list(sc.objects):
        if o.type!='MESH': continue
        big=max(o.dimensions)>2.5
        if big:
            ss=o.modifiers.new('sub','SUBSURF'); ss.subdivision_type='SIMPLE'; ss.levels=ss.render_levels=3
            dp=o.modifiers.new('sag','DISPLACE'); tx=bpy.data.textures.new('sag','CLOUDS'); tx.noise_scale=3.5; dp.texture=tx; dp.strength=.18 if o.name.startswith('roof') else .07; dp.mid_level=.5
    lean=random.uniform(-1.6,1.6)
    for m_ in list(bpy.data.materials):
        if not m_.use_nodes or m_.name.startswith(('warmwin','glass','char')): continue
        nt=m_.node_tree; b=nt.nodes.get('Principled BSDF')
        if not b: continue
        src=b.inputs['Base Color'].links[0].from_socket if b.inputs['Base Color'].links else None
        tc=nt.nodes.new('ShaderNodeTexCoord'); mp=nt.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value=(7,7,.35); nt.links.new(tc.outputs['Object'],mp.inputs[0])
        nz=nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value=2.2; nz.inputs['Detail'].default_value=8; nt.links.new(mp.outputs[0],nz.inputs[0])
        rp=nt.nodes.new('ShaderNodeValToRGB'); rp.color_ramp.elements[0].position=.42; rp.color_ramp.elements[1].position=.62
        rp.color_ramp.elements[0].color=(.42,.38,.33,1); rp.color_ramp.elements[1].color=(1,1,1,1); nt.links.new(nz.outputs['Fac'],rp.inputs[0])
        sx=nt.nodes.new('ShaderNodeSeparateXYZ'); nt.links.new(tc.outputs['Generated'],sx.inputs[0])
        gr=nt.nodes.new('ShaderNodeMapRange'); gr.inputs[1].default_value=0; gr.inputs[2].default_value=.35; gr.inputs[3].default_value=.45; gr.inputs[4].default_value=1; nt.links.new(sx.outputs['Z'],gr.inputs[0])
        m1=nt.nodes.new('ShaderNodeMix'); m1.data_type='RGBA'; m1.blend_type='MULTIPLY'; m1.inputs[0].default_value=1
        if src: nt.links.new(src,m1.inputs[6])
        else: m1.inputs[6].default_value=b.inputs['Base Color'].default_value
        nt.links.new(rp.outputs[0],m1.inputs[7])
        m2=nt.nodes.new('ShaderNodeMix'); m2.data_type='RGBA'; m2.blend_type='MULTIPLY'; nt.links.new(gr.outputs[0],m2.inputs[0]); m2.inputs[0].default_value=1
        nt.links.new(m1.outputs[2],m2.inputs[6]); m2.inputs[7].default_value=(1,1,1,1)
        dm=nt.nodes.new('ShaderNodeMix'); dm.data_type='RGBA'; nt.links.new(gr.outputs[0],dm.inputs[0]); dm.inputs[6].default_value=(.35,.36,.28,1); dm.inputs[7].default_value=(1,1,1,1)
        m3=nt.nodes.new('ShaderNodeMix'); m3.data_type='RGBA'; m3.blend_type='MULTIPLY'; m3.inputs[0].default_value=1; nt.links.new(m1.outputs[2],m3.inputs[6]); nt.links.new(dm.outputs[2],m3.inputs[7])
        last=m3.outputs[2]; nm=m_.name
        if any(t in nm for t in ('plank','siding','trim','door','barnplank','timber')):   # peeling paint: pale flaking patches over dark wood
            pn=nt.nodes.new('ShaderNodeTexNoise'); pn.inputs['Scale'].default_value=3.5; pn.inputs['Detail'].default_value=10; pn.inputs['Roughness'].default_value=.75; nt.links.new(tc.outputs['Object'],pn.inputs[0])
            pr=nt.nodes.new('ShaderNodeMapRange'); pr.inputs[1].default_value=.6; pr.inputs[2].default_value=.63; nt.links.new(pn.outputs['Fac'],pr.inputs[0])
            pm=nt.nodes.new('ShaderNodeMix'); pm.data_type='RGBA'; nt.links.new(pr.outputs[0],pm.inputs[0]); nt.links.new(last,pm.inputs[6]); pm.inputs[7].default_value=(.5,.49,.44,1); last=pm.outputs[2]
        if b.inputs['Metallic'].default_value>.2 or any(t in nm for t in ('rust','tin','corr')):   # rust runs: vertical orange-brown streaks
            mp2=nt.nodes.new('ShaderNodeMapping'); mp2.inputs['Scale'].default_value=(14,14,.6); nt.links.new(tc.outputs['Object'],mp2.inputs[0])
            rn=nt.nodes.new('ShaderNodeTexNoise'); rn.inputs['Scale'].default_value=3; rn.inputs['Detail'].default_value=6; nt.links.new(mp2.outputs[0],rn.inputs[0])
            rr=nt.nodes.new('ShaderNodeMapRange'); rr.inputs[1].default_value=.5; rr.inputs[2].default_value=.62; nt.links.new(rn.outputs['Fac'],rr.inputs[0])
            rm=nt.nodes.new('ShaderNodeMix'); rm.data_type='RGBA'; nt.links.new(rr.outputs[0],rm.inputs[0]); nt.links.new(last,rm.inputs[6]); rm.inputs[7].default_value=(.16,.06,.025,1); last=rm.outputs[2]
            b.inputs['Metallic'].default_value*=.5
        nt.links.new(last,b.inputs['Base Color'])
        b.inputs['Roughness'].default_value=min(1,b.inputs['Roughness'].default_value+.15)
    ivy=K.mat('ivy',(.05,.06,.035),rough=.95,noise=.6,noise_scale=20,col2=(.14,.11,.06))
    for k in range(random.randint(2,5)):   # dead ivy runs climbing a wall
        x=random.uniform(-Wd*.4,Wd*.4); y=-D/2-.12; z=.3; xx=x
        for s_ in range(random.randint(6,14)):
            L=random.uniform(.5,.9); a_=random.uniform(-35,35); B.box((.07,.07,L),(xx,y if abs(y)>D/2-.01 else y,z+L/2),ivy,(0,R_(a_),0)); xx+=math.sin(R_(a_))*L; z+=math.cos(R_(a_))*L*.95
            if random.random()<.5: B.box((.35,.05,.3),(xx+random.uniform(-.2,.2),y-.02,z),ivy,(0,R_(random.uniform(0,90)),0))
            hit,loc_,nrm,_,_,_=sc.ray_cast(bpy.context.evaluated_depsgraph_get(),Vector((xx,y-3 if y<0 else y,z)),Vector((0,1,0)) if y<0 else Vector((1,0,0)))
            if (not hit) or (loc_.y-(y-3))>3.6 or abs(nrm.z)>.5: break
    for k in range(int(Wd*2.5)):   # debris at base: planks, shingles, stones, a bucket of rot
        side=random.choice((-1,1)); B.box((random.uniform(.15,1.6),random.uniform(.1,.4),random.uniform(.04,.25)),(random.uniform(-Wd*.55,Wd*.55),side*(D/2+random.uniform(.1,1.4)) if random.random()<.75 else random.uniform(-D/2,D/2),.05),random.choice((plank,stone,shingle,dk,rust)),(R_(random.uniform(-15,15)),R_(random.uniform(-15,15)),R_(random.uniform(0,180))))
    for k in range(int(Wd)):   # missing / slipped shingle patches + roof holes read as dark
        B.box((random.uniform(.4,1.1),.06,random.uniform(.3,.6)),(random.uniform(-Wd*.35,Wd*.35),-D/2+random.uniform(.2,1.4),H*random.uniform(.6,.85)),dk,(R_(random.uniform(30,55)),0,R_(random.uniform(-10,10))))
# ruin pass: punch collapsed roof/wall holes, char materials, scatter rubble + fallen beams
if RUIN and views!=['front']:
    cut=bpy.data.collections.new('cut'); sc.collection.children.link(cut); H=size[1]; Wd=size[0]; D=size[2]
    for k in range(random.randint(3,5)):
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2,radius=random.uniform(.22,.32)*min(max(Wd,H),1.6*min(Wd,H)),location=(random.uniform(-Wd*.4,Wd*.4),random.uniform(-D*.5,D*.3),random.uniform(H*.6,H*1.0) if k else H*.55))
        c=bpy.context.object; m_=c.modifiers.new('d','DISPLACE'); tx=bpy.data.textures.new('j','CLOUDS'); tx.noise_scale=.6; m_.texture=tx; m_.strength=1.2
        sc.collection.objects.unlink(c); cut.objects.link(c); c.hide_render=True
    if kind=='chapel':
        for c in cut.objects: c.location.y=max(c.location.y,-D*.15+2)
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2,radius=3.2,location=(.6,-d/2-1.2,h+5+8.5)); c=bpy.context.object; m_=c.modifiers.new('d','DISPLACE'); tx=bpy.data.textures.new('j2','CLOUDS'); tx.noise_scale=.5; m_.texture=tx; m_.strength=1.0
        sc.collection.objects.unlink(c); cut.objects.link(c); c.hide_render=True
    for o in list(sc.objects):
        if o.type=='MESH' and o.users_collection[0]!=cut:
            bo=o.modifiers.new('ruin','BOOLEAN'); bo.operation='DIFFERENCE'; bo.operand_type='COLLECTION'; bo.collection=cut; bo.solver='FAST'
    for m_ in bpy.data.materials:
        if not m_.use_nodes or m_.name in('char',): continue
        nt=m_.node_tree; b=nt.nodes.get('Principled BSDF')
        if not b: continue
        b.inputs['Emission Strength'].default_value=0
        src=b.inputs['Base Color'].links[0].from_socket if b.inputs['Base Color'].links else None
        mx=nt.nodes.new('ShaderNodeMix'); mx.data_type='RGBA'; mx.blend_type='MULTIPLY'; mx.inputs[0].default_value=1
        nz=nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value=1.5; rp=nt.nodes.new('ShaderNodeValToRGB'); rp.color_ramp.elements[0].color=(.12,.09,.07,1); rp.color_ramp.elements[1].color=(.8,.75,.7,1); rp.color_ramp.elements[0].position=.4; rp.color_ramp.elements[1].position=.6
        nt.links.new(nz.outputs['Fac'],rp.inputs[0]); nt.links.new(rp.outputs[0],mx.inputs[7])
        if src: nt.links.new(src,mx.inputs[6])
        else: mx.inputs[6].default_value=b.inputs['Base Color'].default_value
        nt.links.new(mx.outputs[2],b.inputs['Base Color'])
    for k in range(int(Wd*5)):
        B.box((random.uniform(.3,1.1),random.uniform(.3,.9),random.uniform(.2,.5)),(max(-Wd*.55,min(Wd*.55,random.gauss(0,Wd/3.5))),max(-D*.7,min(D*.5,random.gauss(-D*.2,D/3.5))),random.uniform(0,.6)),random.choice((stone,char,plank)),(R_(random.uniform(-40,40)),0,R_(random.uniform(0,90))))
    for k in range(int(Wd/2)): B.box((.2,.2,random.uniform(2,4.5)),(max(-Wd*.5,min(Wd*.5,random.gauss(0,Wd/4))),max(-D*.5,min(D*.5,random.gauss(0,D/4))),H*random.uniform(.2,.5)),char,(R_(random.uniform(-60,60)),R_(random.uniform(-60,60)),0))
# root for view yaw
root=bpy.data.objects.new('root',None); sc.collection.objects.link(root); root.rotation_mode='XYZ'
LEAN=R_(random.uniform(-1.4,1.4)) if views!=['front'] else 0
for o in list(sc.objects):
    if o.type in('MESH','EMPTY') and o not in(root,) and o.parent is None and o.name!='cam': o.parent=root
YAW={'front':45,'34':90,'side':135,'back':225}
def fit():
    m=0; ext=[]
    for v in views:
        root.rotation_euler=(0,0,R_(YAW[v])); bpy.context.view_layer.update(); iw=cam.matrix_world.inverted(); xs=[];ys=[]
        for o in sc.objects:
            if o.type!='MESH' or o.hide_render: continue
            for c in o.bound_box:
                p=iw@(o.matrix_world@Vector(c)); xs.append(p.x); ys.append(p.y)
        ext.append((min(xs),max(xs),min(ys),max(ys)))
    return ext
E=fit(); cx=max(max(abs(e[0]),abs(e[1])) for e in E); cy0=min(e[2] for e in E); cy1=max(e[3] for e in E)
span=max(2*cx,cy1-cy0)*1.06; cam.data.ortho_scale=span; cam.data.shift_y=((cy0+cy1)/2)/span
if len(views)>1 and max(size)>14: cell=384
nfr=sum(c[2]-c[1]+1 for c in clips); meta_v={}
for v in views:
    root.rotation_euler=(0,0,R_(YAW[v])); bpy.context.view_layer.update()
    m=K.render_clips(clips,f'{out}/views/{v}',cell=cell,cols=min(8,nfr),extra={'view':v})
    u=world_to_camera_view(sc,cam,Vector((0,0,0))); m['pivot_px']=[round(u.x*cell,1),round((1-u.y)*cell,1)]
    m['m_per_px']=span/cell; json.dump(m,open(f'{out}/views/{v}/frames.json','w'),indent=1); meta_v[v]=m
root_m=dict(meta_v['front']); root_m['maps']={k:'views/front/'+f for k,f in root_m['maps'].items()}
root_m['views']={v:{'dir':f'views/{v}/','cell':meta_v[v]['cell'],'mirror_of':None} for v in views} if len(views)>1 else None
if root_m['views'] is None: root_m.pop('views')
root_m.update(kind=kind+('_ruin' if RUIN else ''),seed=seed,size_m=[round(x,2) for x in size],height_m=round(size[1],2),pivot_note='pivot_px = base centre (world origin) in each view',
  view_rule='front |a|<=30, 34 30-70 (mirror x for the other side), side 70-110 (mirror x), back >110' if len(views)>1 else 'single view (radially symmetric)',
  notes='pre-rendered decrepit-gothic Blender model, consistent views, painted post (tools/paint25d.py); lit windows in emissive')
json.dump(root_m,open(f'{out}/frames.json','w'),indent=1); print('B25 DONE',kind,seed,size)
