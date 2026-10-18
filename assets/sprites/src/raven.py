# Raven (Moss's flock): stylised low-poly, glossy blue-black, amber eye glint. blender -b -P raven.py -- <out>
import bpy, sys, math, os
sys.path.insert(0,'/workspace/lifecraft/art/sprites/tools'); import spritekit as K
from mathutils import Vector
out=sys.argv[sys.argv.index('--')+1]
K.reset(); K.lights(); K.camera(target=(0,0,.24),ortho=.9)
feather=K.mat('feather',(.018,.02,.03),rough=.32,coat=.6,noise=.5,noise_scale=40,col2=(.05,.07,.12))
beakm=K.mat('beak',(.04,.035,.03),rough=.4); eye=K.mat('eye',(.9,.6,.15),emit=(1,.7,.25),es=8); legm=K.mat('leg',(.06,.05,.045),rough=.6)
root=bpy.data.objects.new('root',None); bpy.context.scene.collection.objects.link(root)
def add(o,parent=root,m=feather): o.parent=parent; K.obj_mat(o,m); return o
bpy.ops.mesh.primitive_uv_sphere_add(segments=16,ring_count=10,radius=.1,location=(0,0,.17)); body=add(K.smooth(bpy.context.object,1)); body.scale=(.68,2.1,.72)
bpy.ops.mesh.primitive_uv_sphere_add(segments=14,ring_count=9,radius=.065,location=(0,-.16,.23)); head=bpy.context.object; K.smooth(head,1)
hp=bpy.data.objects.new('headpiv',None); bpy.context.scene.collection.objects.link(hp); hp.parent=root; hp.location=(0,-.12,.21); head.parent=hp; head.location=(0,-.045,.025); K.obj_mat(head,feather)
bpy.ops.mesh.primitive_cone_add(vertices=6,radius1=.026,depth=.13,location=(0,-.13,.008),rotation=(math.radians(-80),0,0)); bk=bpy.context.object; bk.parent=hp; K.obj_mat(bk,beakm); bk.scale=(1,.75,1)
for sx in (-1,1):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=8,ring_count=6,radius=.011,location=(sx*.043,-.075,.04)); e=bpy.context.object; e.parent=hp; K.obj_mat(e,eye)
bpy.ops.mesh.primitive_cone_add(vertices=4,radius1=.075,depth=.3,location=(0,.32,.16),rotation=(math.radians(-96),0,math.radians(45))); tail=add(bpy.context.object); tail.scale=(1,.2,1)
legs=[]
for sx in (-1,1):
    bpy.ops.mesh.primitive_cylinder_add(vertices=5,radius=.008,depth=.12,location=(sx*.03,0,.06)); l=add(bpy.context.object,m=legm); legs.append(l)
    bpy.ops.mesh.primitive_cone_add(vertices=4,radius1=.012,depth=.05,location=(sx*.03,-.02,.005),rotation=(math.radians(90),0,0)); add(bpy.context.object,m=legm)
def wing(sx):
    piv=bpy.data.objects.new('wp',None); bpy.context.scene.collection.objects.link(piv); piv.parent=root; piv.location=(sx*.06,-.03,.21)
    # wing outline (span .42) with ragged primary feathers
    P=[(0,-.05),(.12,-.08),(.26,-.06),(.36,-.02),(.42,.02),(.40,.05),(.37,.03),(.35,.08),(.32,.06),(.29,.11),(.26,.09),(.22,.13),(.18,.11),(.12,.12),(.05,.09),(0,.06)]
    me=bpy.data.meshes.new('w'); me.from_pydata([(sx*x,y,0) for x,y in P],[],[list(range(len(P)))]); o=bpy.data.objects.new('wing',me); bpy.context.scene.collection.objects.link(o)
    o.parent=piv; md=o.modifiers.new('t','SOLIDIFY'); md.thickness=.012; K.obj_mat(o,feather); return piv
WL,WR=wing(-1),wing(1)
def W(f,flap,fold=0,pitch=0):   # flap deg (+ up), fold deg (sweep back along body)
    for p,sx in ((WL,-1),(WR,1)):
        p.rotation_euler=(math.radians(pitch),math.radians(-sx*flap),math.radians(sx*fold)); p.keyframe_insert('rotation_euler',frame=f)
def B(f,z=0,rx=0,rz=0,y=0,head_yaw=0,head_pitch=0,legs=1.0):
    root.location=(0,y,z); root.rotation_euler=(math.radians(rx),0,math.radians(rz)); root.keyframe_insert('location',frame=f); root.keyframe_insert('rotation_euler',frame=f)
    hp.rotation_euler=(math.radians(head_pitch),0,math.radians(head_yaw)); hp.keyframe_insert('rotation_euler',frame=f)
    for l in legs_: l.scale=(1,1,legs); l.keyframe_insert('scale',frame=f)
legs_=legs; FOLD=dict(flap=-18,fold=86,pitch=-6)
clips=[]; f=1
def clip(name,n,loop,fps,fn):
    global f
    for i in range(n): fn(f+i,i/n if loop else i/max(n-1,1))
    clips.append((name,f,f+n-1,loop,fps)); f+=n
s=math.sin; t2=2*math.pi
clip('fly',8,True,14,lambda fr,u:(W(fr,48*s(t2*u)+8),B(fr,z=.18+.03*s(t2*u+1.6),rx=-6,legs=.3)))
clip('glide',6,True,8,lambda fr,u:(W(fr,10+4*s(t2*u)),B(fr,z=.2+.015*s(t2*u),rx=-4,rz=6*s(t2*u),legs=.3)))
clip('land',8,False,12,lambda fr,u:(W(fr,(60*s(u*math.pi*3)+20)*(1-u)+(-18*max(0,u-.6)/.4),fold=80*max(0,u-.6)/.4,pitch=-12*u),B(fr,z=.22*(1-u)**1.5,rx=-6+20*s(u*math.pi)*(1-u),legs=.3+.7*u)))
clip('perch_idle',8,True,6,lambda fr,u:(W(fr,**{**FOLD,'flap':-18+2*s(t2*u)}),B(fr,z=.003*s(t2*u),head_yaw=35*s(t2*u),head_pitch=5*s(t2*u*2))))
clip('peck',6,True,10,lambda fr,u:(W(fr,**FOLD),B(fr,rx=-28*max(0,s(t2*u)),head_pitch=-35*max(0,s(t2*u)))))
clip('take_off',8,False,14,lambda fr,u:(W(fr,(55*s(t2*u*2)+15) if u>.15 else -18,fold=80*max(0,.15-u)/.15),B(fr,z=.25*max(0,(u-.15)/.85)**1.2,rx=-15*s(u*math.pi),legs=1-.7*u)))
clip('injured',6,True,8,lambda fr,u:(  # hop, left wing drooping, head low: reads as wounded but recoverable
    [ (setattr(WL,'rotation_euler',(math.radians(-5),math.radians(35),math.radians(-30))),WL.keyframe_insert('rotation_euler',frame=fr)),
      (setattr(WR,'rotation_euler',(math.radians(-10),math.radians(18),math.radians(86))),WR.keyframe_insert('rotation_euler',frame=fr))],
    B(fr,z=.04*max(0,s(t2*u)),rz=-8,rx=8,head_pitch=-15+8*s(t2*u))))
for fc in (root.animation_data.action.fcurves if root.animation_data else []):
    for k in fc.keyframe_points: k.interpolation='LINEAR'
K.render_clips(clips,out,cell=int(os.environ.get('SK_CELL',128)),extra={'height_m':.45,'views':{'34':'default (mirror x for the other side)'},'thumb_clip':'perch_idle'})
print('RAVEN DONE')
