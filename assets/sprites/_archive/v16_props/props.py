# Rural props. blender -b -P props.py -- <out> <variant>
import bpy, sys, math, os, random, bmesh
sys.path.insert(0,'/workspace/lifecraft/art/sprites/tools'); import spritekit as K
a=sys.argv[sys.argv.index('--')+1:]; out,var=a[0],a[1]; random.seed(3); R_=math.radians
SC={'grain_elevator':(13.5,6,512),'ruined_barn':(7,2,384),'grain_bins':(5,1.6,256),'pumpjack':(5,1.5,256),'broken_fence':(3.2,.4,192),'shelterbelt_tree':(6,2.8,256),'hay_bale':(1.8,.5,128)}
ortho,tz,cell=SC[var]; K.reset(); K.lights(key_e=3.2,fill_e=1.3,rim_e=3); K.camera(target=(0,0,tz),ortho=ortho,dist=30)
weath=K.mat('weath',(.32,.28,.24),rough=.9,noise=.5,noise_scale=6,col2=(.18,.15,.13)); red=K.mat('barnred',(.3,.08,.06),rough=.85,noise=.5,noise_scale=5,col2=(.16,.06,.05))
tin=K.mat('tin',(.42,.44,.46),rough=.45,metal=.8,noise=.4,noise_scale=4,col2=(.3,.22,.16)); dk=K.mat('dk',(.05,.05,.06),rough=.8)
warm=K.mat('warmwin',(1,.7,.3),emit=(1,.62,.28),es=5); rust=K.mat('rust',(.3,.14,.07),rough=.8,metal=.4)
def box(sz,loc,m,rot=(0,0,0)):
    bpy.ops.mesh.primitive_cube_add(size=1,location=loc,rotation=rot); o=bpy.context.object; o.scale=sz; bpy.ops.object.transform_apply(scale=True); K.obj_mat(o,m); return o
def cyl(r,d,loc,m,v=24,rot=(0,0,0),r2=None):
    if r2 is None: bpy.ops.mesh.primitive_cylinder_add(vertices=v,radius=r,depth=d,location=loc,rotation=rot)
    else: bpy.ops.mesh.primitive_cone_add(vertices=v,radius1=r,radius2=r2,depth=d,location=loc,rotation=rot)
    o=bpy.context.object; K.obj_mat(o,m); return o
def roof(w,d,h,loc,m):
    bpy.ops.mesh.primitive_cone_add(vertices=4,radius1=1,depth=1,location=loc,rotation=(0,0,R_(45))); o=bpy.context.object; o.scale=(w*.72,d*.72,h); K.obj_mat(o,m); return o
clips=[('idle',1,1,True,1)]
if var=='grain_elevator':
    box((2.2,2.2,7),(0,0,3.5),weath); box((1.4,1.8,2),(0,0,8),weath); roof(1.6,2,2.4,(0,0,10.2),tin); cyl(.04,1.5,(0,0,11.8),rust,6)
    box((3.4,1.6,2.2),(2.5,0,1.1),weath); roof(3.6,1.8,.9,(2.5,0,2.65),tin)
    for z in (2,4,6): box((.25,.05,.6),(.5,-1.13,z),dk); box((.25,.05,.6),(-.5,-1.13,z),dk)
    box((.3,.05,.5),(0,-.91,8.2),warm); cyl(.06,9,(-1.4,-1.2,4.5),rust,8,(R_(8),0,0))
elif var=='ruined_barn':
    box((4,3,2.6),(0,0,1.3),red); 
    bpy.ops.mesh.primitive_cone_add(vertices=4,radius1=1,depth=1,location=(0,0,3.3)); r=bpy.context.object; r.scale=(2.9,2.2,1.4); r.rotation_euler=(0,0,R_(45)); K.obj_mat(r,tin)
    bm=bmesh.new(); bm.from_mesh(r.data); bmesh.ops.delete(bm,geom=[f for f in bm.faces if f.calc_center_median().x>.2 and f.calc_center_median().y>-.2],context='FACES'); bm.to_mesh(r.data); bm.free()
    box((1.2,.06,1.8),(0,-1.52,.9),dk); box((1.4,.08,.12),(0,-1.55,.9),weath,(0,R_(40),0)); box((.4,.06,.4),(1.2,-1.52,2.1),warm)
    for i in range(5): box((.12,.05,1.6),(1.6+i*.05,-1.6-i*.15,.4),weath,(R_(70+i*4),0,R_(random.uniform(-30,30))))
elif var=='grain_bins':
    for x,y in ((-1.1,0),(1,.4),(0,-1.4)):
        cyl(.85,2.4,(x,y,1.2),tin,28); cyl(.88,.7,(x,y,2.75),tin,28,r2=.15)
        for z in (.6,1.2,1.8): cyl(.865,.04,(x,y,z),rust,28)
elif var=='broken_fence':
    for i in range(5):
        tilt=random.uniform(-12,12) if i!=3 else 35; box((.1,.1,1.1),(-1.2+i*.6,0,.5),weath,(R_(tilt),0,0))
    for z in (.35,.75):
        for i in range(4):
            if (i,z)==(2,.75): box((.6,.04,.1),(-.9+i*.6,-.3,.05),weath,(0,0,R_(25))); continue
            box((.62,.04,.1),(-.9+i*.6,-.06,z),weath,(0,R_(random.uniform(-6,6)),0))
elif var=='hay_bale':
    hay=K.mat('hay',(.55,.42,.2),rough=.95,noise=.6,noise_scale=30,col2=(.35,.26,.12)); cyl(.6,1.1,(0,0,.6),hay,24,(0,R_(90),R_(20)))
    o=bpy.context.object; md=o.modifiers.new('b','BEVEL'); md.width=.12; md.segments=3; K.smooth(o)
elif var=='shelterbelt_tree':
    bark=K.mat('bark',(.12,.09,.07),rough=.9); leaf=K.mat('leaf',(.09,.13,.07),rough=.85,noise=.6,noise_scale=12,col2=(.18,.2,.09))
    cyl(.15,3,(0,0,1.5),bark,10,r2=.06); crowns=[]
    for i in range(6):
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2,radius=random.uniform(.6,1),location=(random.uniform(-.6,.6),random.uniform(-.5,.5),2.4+i*.45)); c=bpy.context.object; K.obj_mat(c,leaf)
        d=c.modifiers.new('d','DISPLACE'); tx=bpy.data.textures.new('c','CLOUDS'); tx.noise_scale=.4; d.texture=tx; d.strength=.35; crowns.append(c)
    piv=bpy.data.objects.new('piv',None); bpy.context.scene.collection.objects.link(piv)
    for c in crowns: c.parent=piv
    for f in range(1,9): piv.rotation_euler=(0,R_(2*math.sin(f/8*6.283)),0); piv.keyframe_insert('rotation_euler',frame=f)
    clips=[('sway',1,8,True,6)]
elif var=='pumpjack':
    box((3.4,.8,.15),(0,0,.08),dk); 
    for s in (-1,1): box((.1,.1,2.2),(0,s*.3,1.1),rust,(0,R_(s*0),0))
    piv=bpy.data.objects.new('piv',None); bpy.context.scene.collection.objects.link(piv); piv.location=(0,0,2.2)
    beam=box((3.2,.2,.25),(0,0,0),rust); beam.parent=piv; beam.location=(.2,0,0)
    head=box((.3,.4,.9),(0,0,0),rust); head.parent=piv; head.location=(-1.5,0,-.2)
    cw=cyl(.5,.2,(0,0,0),dk,20,(R_(90),0,0)); cw.location=(1.3,0,.7); cw.parent=None
    eye=K.mat('pjeye',(1,.15,.08),emit=(1,.15,.06),es=0); b=box((.12,.42,.12),(0,0,0),eye); b.parent=piv; b.location=(-1.5,0,.15)
    for f in range(1,13):
        u=f/12; piv.rotation_euler=(0,R_(14*math.sin(u*6.283)),0); piv.keyframe_insert('rotation_euler',frame=f)
        n=eye.node_tree.nodes['Principled BSDF'].inputs['Emission Strength']; n.default_value=0; n.keyframe_insert('default_value',frame=f)
    for f in range(13,21):  # lurch: haunted jerk + red eye
        u=(f-13)/7; piv.rotation_euler=(0,R_(-28*math.sin(u*math.pi)+4*math.sin(u*40)),0); piv.keyframe_insert('rotation_euler',frame=f)
        n=eye.node_tree.nodes['Principled BSDF'].inputs['Emission Strength']; n.default_value=10*math.sin(u*math.pi); n.keyframe_insert('default_value',frame=f)
    clips=[('pump',1,12,True,8),('lurch',13,20,False,12)]
K.render_clips(clips,out,cell=cell,extra={'height_m':ortho*.8,'thumb_clip':clips[0][0],'views':{'34':'default (mirror x)'}})
print('PROP DONE',var)
