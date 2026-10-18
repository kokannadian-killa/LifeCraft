# Chests (common/rare/epic), mimic, half-buried loot cache. blender -b -P chest.py -- <out> <variant>
import bpy, sys, math, os, random
sys.path.insert(0,'/workspace/lifecraft/art/sprites/tools'); import spritekit as K
a=sys.argv[sys.argv.index('--')+1:]; out,var=a[0],a[1]; random.seed(7)
K.reset(); K.lights(key_e=3.2,fill_e=1.4,rim_e=3.0); K.camera(target=(0,0,.38),ortho=1.9 if var!='cache' else 1.7)
R={'common':dict(band=(.09,.085,.08),bm=.9,br=.45,glow=(1,.75,.35),gem=None),
   'rare':dict(band=(.32,.42,.55),bm=.95,br=.3,glow=(.35,.65,1),gem=(.3,.6,1)),
   'epic':dict(band=(1,.72,.2),bm=1,br=.25,glow=(.85,.45,1),gem=(.8,.3,1)),
   'mimic':dict(band=(.07,.065,.06),bm=.9,br=.5,glow=(1,.25,.15),gem=None)}
wood=K.mat('wood',(.16,.09,.05),rough=.75,noise=.45,noise_scale=14,col2=(.26,.16,.09))
def emat(n,c,s): return K.mat(n,c,rough=.4,emit=c,es=s)
def keyem(m,f,v): n=m.node_tree.nodes['Principled BSDF'].inputs['Emission Strength']; n.default_value=v; n.keyframe_insert('default_value',frame=f)
clips=[]; F=[1]
def clip(name,n,loop,fps,fn):
    for i in range(n): fn(F[0]+i,i/n if loop else i/max(n-1,1))
    clips.append((name,F[0],F[0]+n-1,loop,fps)); F[0]+=n
def box(sz,loc,m,bev=.02):
    bpy.ops.mesh.primitive_cube_add(size=1,location=loc); o=bpy.context.object; o.scale=sz; bpy.ops.object.transform_apply(scale=True)
    if bev: md=o.modifiers.new('b','BEVEL'); md.width=bev; md.segments=2
    K.obj_mat(o,m); return o
if var in R:
    r=R[var]; band=K.mat('band',r['band'],rough=r['br'],metal=r['bm'],emit=r['band'],es=(.6 if var=='epic' else .08))
    W,D,H=.8,.5,.36
    body=box((W,D,H),(0,0,H/2),wood)
    for x in (-.3,.3): box((.06,D+.02,H+.01),(x,0,H/2),band,.01)
    glowm=emat('inner',r['glow'],0.0); inner=box((W-.08,D-.08,.01),(0,0,H-.02),glowm,0)
    hinge=bpy.data.objects.new('hinge',None); bpy.context.scene.collection.objects.link(hinge); hinge.location=(0,D/2,H)
    bpy.ops.mesh.primitive_cylinder_add(vertices=20,radius=D/2,depth=W,location=(0,0,0),rotation=(0,math.radians(90),0)); lid=bpy.context.object
    import bmesh; bm=bmesh.new(); bm.from_mesh(lid.data); bmesh.ops.delete(bm,geom=[v for v in bm.verts if v.co.x<-1e-4],context='VERTS'); bm.to_mesh(lid.data); bm.free()  # local x = world z after rotation -> keep upper half
    md=lid.modifiers.new('s','SOLIDIFY'); md.thickness=.03; K.obj_mat(lid,wood); K.smooth(lid)
    lid.parent=hinge; lid.location=(0,-D/2,0)
    for x in (-.3,.3):
        bpy.ops.mesh.primitive_cylinder_add(vertices=20,radius=D/2+.006,depth=.05,location=(x,-D/2,0),rotation=(0,math.radians(90),0)); bo=bpy.context.object
        bm=bmesh.new(); bm.from_mesh(bo.data); bmesh.ops.delete(bm,geom=[v for v in bm.verts if v.co.x<-1e-4],context='VERTS'); bm.to_mesh(bo.data); bm.free()
        md=bo.modifiers.new('s','SOLIDIFY'); md.thickness=.008; K.obj_mat(bo,band); bo.parent=hinge
    lock=box((.12,.04,.14),(0,-D/2-.02,H-.03),band,.01)
    gemm=None
    if r['gem']:
        gemm=emat('gem',r['gem'],3.0); bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1,radius=.04,location=(0,-D/2-.05,H-.03)); K.obj_mat(bpy.context.object,gemm)
    if var=='mimic':
        tooth=K.mat('tooth',(.95,.9,.75),rough=.4,emit=(1,.92,.75),es=.9); tongue=K.mat('tongue',(.45,.05,.06),rough=.35,coat=.5); eye=emat('eye',(1,.15,.08),12)
        for i in range(9):
            x=-.34+i*.085
            bpy.ops.mesh.primitive_cone_add(vertices=5,radius1=.032,depth=.15,location=(x,-D/2+.04,H+.035),rotation=(0,0,0)); K.obj_mat(bpy.context.object,tooth)
            bpy.ops.mesh.primitive_cone_add(vertices=5,radius1=.032,depth=.15,location=(x+.04,-D/2+.04,-.03),rotation=(math.pi,0,0)); t=bpy.context.object; K.obj_mat(t,tooth); t.parent=hinge; t.location=(x+.04,-D+.04,-.03)
        bpy.ops.mesh.primitive_uv_sphere_add(radius=.16,location=(0,-.05,H-.02)); tg=bpy.context.object; tg.scale=(1.3,1,.35); K.obj_mat(tg,tongue); K.smooth(tg)
        for sx in (-1,1):
            bpy.ops.mesh.primitive_uv_sphere_add(radius=.03,location=(sx*.14,-D/2-.03,.05)); e=bpy.context.object; K.obj_mat(e,eye); e.parent=hinge; e.location=(sx*.14,-D-.005,.14)
    def L(f,deg): hinge.rotation_euler=(math.radians(-deg),0,0); hinge.keyframe_insert('rotation_euler',frame=f)
    coins=[]
    if var!='mimic':
        cm=K.mat('coin',(1,.78,.3),rough=.25,metal=1,emit=(1,.7,.3),es=0.6)
        gm2=emat('loot_gem',r['gem'] or (1,.85,.4),6)
        for i in range(14):
            bpy.ops.mesh.primitive_cylinder_add(vertices=10,radius=.035,depth=.008,location=(0,0,H-.05)); c=bpy.context.object; K.obj_mat(c,cm if i%4 else gm2); c.scale=(0,0,0) if True else c.scale; coins.append((c,random.uniform(0,6.28),random.uniform(.25,.6),random.uniform(.5,1.1)))
    def coinsK(f,u):
        for c,ang,rad,hh in coins:
            on=u>0; t=u; c.location=(math.cos(ang)*rad*t,math.sin(ang)*rad*t*.6,H-.05+hh*4*t*(1-t)*.6+ (0 if t<.8 else -(t-.8)*.3))
            s=1 if 0<u<1 else 0; c.scale=(s,s,s); c.rotation_euler=(t*9+ang,t*5,0)
            c.keyframe_insert('location',frame=f); c.keyframe_insert('scale',frame=f); c.keyframe_insert('rotation_euler',frame=f)
    if var!='mimic':
        def closed(f,u): L(f,0); keyem(glowm,f,0); coinsK(f,0); (keyem(gemm,f,2+2*math.sin(6.28*u)) if gemm else None)
        def opening(f,u): e=u*u*(3-2*u); L(f,105*e); keyem(glowm,f,6*e); coinsK(f,0); (keyem(gemm,f,4) if gemm else None)
        def openl(f,u): L(f,105+2*math.sin(6.28*u)); keyem(glowm,f,6+2*math.sin(6.28*u)); coinsK(f,0)
        def burst(f,u): L(f,105); keyem(glowm,f,12*(1-u)+4); coinsK(f,max(u,.001))
        clip('closed',4,True,6,closed); clip('opening',8,False,12,opening); clip('open',6,True,8,openl); clip('loot_burst',10,False,12,burst)
    else:
        clip('idle',8,True,7,lambda f,u:L(f,3+3*math.sin(6.28*u)))
        clip('snap_open',6,False,14,lambda f,u:L(f,75*min(1,u*1.6)))
        clip('chomp',6,True,12,lambda f,u:L(f,40+35*math.cos(6.28*u)))
        clip('hit',4,False,12,lambda f,u:(L(f,8*math.sin(u*math.pi)),setattr(body,'location',(-.03*math.sin(u*math.pi),0,R and H/2)),body.keyframe_insert('location',frame=f)))
        clip('death',10,False,10,lambda f,u:(L(f,75*u),setattr(hinge,'scale',(1,1,1)),[keyem(m,f,12*(1-u)) for m in bpy.data.materials if m.name=='eye']))
else:   # half-buried loot cache: dirt mound + rune slab
    dirt=K.mat('dirt',(.14,.1,.07),rough=.95,noise=.5,noise_scale=10,col2=(.22,.17,.11)); stone=K.mat('stone',(.3,.3,.32),rough=.8,noise=.35,noise_scale=12)
    rune=emat('rune',(1,.75,.35),0)
    bpy.ops.mesh.primitive_uv_sphere_add(segments=24,ring_count=12,radius=.55,location=(0,0,-.32)); m_=bpy.context.object; m_.scale=(1.2,1,.75); K.obj_mat(m_,dirt)
    d=m_.modifiers.new('d','DISPLACE'); tx=bpy.data.textures.new('n','CLOUDS'); tx.noise_scale=.25; d.texture=tx; d.strength=.08; K.smooth(m_,1)
    slab=box((.55,.12,.4),(0,-.1,.12),stone,.02); slab.rotation_euler=(math.radians(-25),0,math.radians(8))
    bpy.ops.mesh.primitive_torus_add(major_radius=.12,minor_radius=.012,location=(0,-.17,.15),rotation=(math.radians(65),0,math.radians(8))); ring=bpy.context.object; K.obj_mat(ring,rune)
    for i in range(6):
        a_=i/6*6.28; bpy.ops.mesh.primitive_cube_add(size=.025,location=(math.cos(a_)*.17,-.2+math.sin(a_)*.07,.15+math.sin(a_)*.15)); K.obj_mat(bpy.context.object,rune)
    motes=[]
    for i in range(10):
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1,radius=.012,location=(0,0,0)); o=bpy.context.object; K.obj_mat(o,rune); motes.append((o,random.uniform(0,6.28),random.uniform(.05,.35)))
    def mot(f,u,on):
        for o,a_,r_ in motes:
            o.location=(math.cos(a_+u*3)*r_,-.2+math.sin(a_+u*3)*r_*.4,.15+u*.5); s=1 if on else 0; o.scale=(s,s,s); o.keyframe_insert('location',frame=f); o.keyframe_insert('scale',frame=f)
    def sl(f,z): slab.location=(0,-.1,z); slab.keyframe_insert('location',frame=f); ring.location=(0,-.17,z+.03); ring.keyframe_insert('location',frame=f)
    clip('hidden',4,True,4,lambda f,u:(keyem(rune,f,.3+.2*math.sin(6.28*u)),mot(f,0,False),sl(f,.12)))
    clip('found',8,False,10,lambda f,u:(keyem(rune,f,.5+9*u),mot(f,u,u>.2),sl(f,.12+.03*u)))
    clip('found_loop',6,True,8,lambda f,u:(keyem(rune,f,8+3*math.sin(6.28*u)),mot(f,u,True),sl(f,.15)))
    clip('sealing',8,False,10,lambda f,u:(keyem(rune,f,9*(1-u)),mot(f,u*.3,u<.5),sl(f,.15-.12*u)))
for o in bpy.data.objects:
    if o.animation_data and o.animation_data.action:
        for fc in o.animation_data.action.fcurves:
            for k in fc.keyframe_points: k.interpolation='LINEAR'
K.render_clips(clips,out,cell=int(os.environ.get('SK_CELL',160)),extra={'height_m':.6 if var!='cache' else .5,'view_note':'single pre-rendered 3/4 view; mirror x for the other side','thumb_clip':clips[0][0]})
print('CHEST DONE',var)
