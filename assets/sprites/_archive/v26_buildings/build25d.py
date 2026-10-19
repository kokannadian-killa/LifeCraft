# "2.5D everything": decrepit-gothic buildings + dead trees pre-rendered in Blender from consistent views, then painted (tools/paint25d.py).
# blender -b -P build25d.py -- <out_dir> <kind> <variant_seed> [width_m]
import bpy, sys, math, os, random, json
sys.path.insert(0,'/workspace/lifecraft/art/sprites/tools'); import spritekit as K; import bhelp as B
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view
a=sys.argv[sys.argv.index('--')+1:]; out,kind,seed=a[0],a[1],int(a[2]); W=float(a[3]) if len(a)>3 else 0; random.seed(seed); R_=math.radians
K.reset(); K.lights(key_e=3.0,fill_e=1.4,rim_e=3.4); cam=K.camera(target=(0,0,0),ortho=10,elev=16,dist=60)
sc=bpy.context.scene; sc.cycles.use_denoising=True
def sun(n,pos,e,c):   # camera-relative key so every view's facade reads (billboards: light follows the camera)
    d=bpy.data.lights.new(n,'SUN'); d.energy=e; d.color=c; o=bpy.data.objects.new(n,d); sc.collection.objects.link(o)
    o.rotation_euler=(Vector((0,0,0))-Vector(pos)).to_track_quat('-Z','Y').to_euler()
sun('camkey',(-2,-20,14),2.6,(1,.82,.62)); sun('camfill',(20,-6,6),.8,(.62,.72,1))
T=B.tex
plank=T('plank','plank_wall',(.55,.5,.45),.5); siding=T('siding','plank_wall',(.5,.52,.5),.6); shingle=T('shingle','shingle_roof',(.62,.6,.62),.5)
plaster=T('plaster','cracked_plaster',(.6,.58,.54),.4); stone=T('stone','mossy_stone_wall',(.8,.8,.8),.5); door=T('door','wood_door',(.7,.7,.7),1.0)
dk=K.mat('dk',(.04,.04,.05),rough=.8); trim=K.mat('trim',(.16,.14,.13),rough=.7); rust=K.mat('rust',(.3,.14,.07),rough=.8,metal=.4)
warm=K.mat('warmwin',(1,.7,.32),emit=(1,.6,.26),es=6); glass=K.mat('glass',(.05,.06,.08),rough=.15,metal=.3)
def window(x,y,z,w,h,face='-y',lit=None,gothic=False):
    lit=random.random()<.35 if lit is None else lit
    if face=='-y': B.box((w+.16,.08,h+.16),(x,y-.02,z),trim); B.box((w,.1,h),(x,y-.04,z),warm if lit else glass)
    else: B.box((.08,w+.16,h+.16),(x+.02 if x>0 else x-.02,y,z),trim); B.box((.1,w,h),(x+.04 if x>0 else x-.04,y,z),warm if lit else glass)
    if gothic and face=='-y':   # pointed arch head
        B.box((w*.71,.1,w*.71),(x,y-.04,z+h/2),warm if lit else glass,(0,R_(45),0)); B.box((w*.71+.16,.08,w*.71+.16),(x,y-.02,z+h/2),trim,(0,R_(45),0))
    if not lit and random.random()<.4:   # boarded
        for k in (-1,1): B.box((w*1.15,.05,.12),(x,y-.1,z+k*h*.2),plank,(0,R_(random.uniform(-15,15)),0))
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
    size=[w,h+1.6,d]
elif kind.startswith('tree_') or kind in('shrub','stump'):
    views=['front']; cell=192
    bark=T('barkt','tree_bark',(.6,.55,.5),1.2)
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
                if random.random()<.12+z/Ht*.2:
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
# root for view yaw
root=bpy.data.objects.new('root',None); sc.collection.objects.link(root)
for o in list(sc.objects):
    if o.type in('MESH','EMPTY') and o not in(root,) and o.parent is None and o.name!='cam': o.parent=root
YAW={'front':45,'34':90,'side':135,'back':225}
def fit():
    m=0; ext=[]
    for v in views:
        root.rotation_euler=(0,0,R_(YAW[v])); bpy.context.view_layer.update(); iw=cam.matrix_world.inverted(); xs=[];ys=[]
        for o in sc.objects:
            if o.type!='MESH': continue
            for c in o.bound_box:
                p=iw@(o.matrix_world@Vector(c)); xs.append(p.x); ys.append(p.y)
        ext.append((min(xs),max(xs),min(ys),max(ys)))
    return ext
E=fit(); cx=max(max(abs(e[0]),abs(e[1])) for e in E); cy0=min(e[2] for e in E); cy1=max(e[3] for e in E)
span=max(2*cx,cy1-cy0)*1.06; cam.data.ortho_scale=span; cam.data.shift_y=((cy0+cy1)/2)/span
nfr=sum(c[2]-c[1]+1 for c in clips); meta_v={}
for v in views:
    root.rotation_euler=(0,0,R_(YAW[v])); bpy.context.view_layer.update()
    m=K.render_clips(clips,f'{out}/views/{v}',cell=cell,cols=min(8,nfr),extra={'view':v})
    u=world_to_camera_view(sc,cam,Vector((0,0,0))); m['pivot_px']=[round(u.x*cell,1),round((1-u.y)*cell,1)]
    m['m_per_px']=span/cell; json.dump(m,open(f'{out}/views/{v}/frames.json','w'),indent=1); meta_v[v]=m
root_m=dict(meta_v['front']); root_m['maps']={k:'views/front/'+f for k,f in root_m['maps'].items()}
root_m['views']={v:{'dir':f'views/{v}/','cell':meta_v[v]['cell'],'mirror_of':None} for v in views} if len(views)>1 else None
if root_m['views'] is None: root_m.pop('views')
root_m.update(kind=kind,seed=seed,size_m=[round(x,2) for x in size],height_m=round(size[1],2),pivot_note='pivot_px = base centre (world origin) in each view',
  view_rule='front |a|<=30, 34 30-70 (mirror x for the other side), side 70-110 (mirror x), back >110' if len(views)>1 else 'single view (radially symmetric)',
  notes='pre-rendered decrepit-gothic Blender model, consistent views, painted post (tools/paint25d.py); lit windows in emissive')
json.dump(root_m,open(f'{out}/frames.json','w'),indent=1); print('B25 DONE',kind,seed,size)
