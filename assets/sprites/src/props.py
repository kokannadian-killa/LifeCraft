# Rural props. blender -b -P props.py -- <out> <variant>
import bpy, sys, math, os, random, bmesh
sys.path.insert(0,'/workspace/lifecraft/art/sprites/tools'); import spritekit as K
a=sys.argv[sys.argv.index('--')+1:]; out,var=a[0],a[1]; random.seed(3); R_=math.radians
SC={'grain_elevator':(14,5.6,512),'ruined_barn':(8,2.2,384),'grain_bins':(5,1.6,256),'pumpjack':(5,1.5,256),'broken_fence':(3.2,.4,192),'shelterbelt_tree':(6,2.8,256),'hay_bale':(1.8,.5,128)}
ortho,tz,cell=SC[var]; K.reset(); K.lights(key_e=3.2,fill_e=1.3,rim_e=3); K.camera(target=(0,0,tz),ortho=ortho,dist=30)
TX='/workspace/lifecraft/art-drop/map-pack/textures/'
def tex(name,base,tint=(1,1,1),scale=1.0,rough=.85,metal=0.,emit=None,es=0.):
    m=bpy.data.materials.new(name); m.use_nodes=True; nt=m.node_tree; b=nt.nodes['Principled BSDF']; b.inputs['Roughness'].default_value=rough; b.inputs['Metallic'].default_value=metal
    tc=nt.nodes.new('ShaderNodeTexCoord'); mp=nt.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value=(scale,scale,scale); nt.links.new(tc.outputs['Object'],mp.inputs['Vector'])
    def img(f,col=True):
        n=nt.nodes.new('ShaderNodeTexImage'); n.image=bpy.data.images.load(TX+f); n.projection='BOX'; n.projection_blend=.25
        if not col: n.image.colorspace_settings.name='Non-Color'
        nt.links.new(mp.outputs['Vector'],n.inputs['Vector']); return n
    a=img(f'{base}_albedo.jpg'); mix=nt.nodes.new('ShaderNodeMix'); mix.data_type='RGBA'; mix.blend_type='MULTIPLY'; mix.inputs['Factor'].default_value=1
    nt.links.new(a.outputs['Color'],mix.inputs['A']); mix.inputs['B'].default_value=(*tint,1); nt.links.new(mix.outputs['Result'],b.inputs['Base Color'])
    nm=img(f'{base}_normal.jpg',False); nn=nt.nodes.new('ShaderNodeNormalMap'); nn.inputs['Strength'].default_value=.7; nt.links.new(nm.outputs['Color'],nn.inputs['Color']); nt.links.new(nn.outputs['Normal'],b.inputs['Normal'])
    if emit: b.inputs['Emission Color'].default_value=(*emit,1); b.inputs['Emission Strength'].default_value=es
    # weathering: ground grime (object z) * blotchy noise, multiplied over the albedo
    geo=nt.nodes.new('ShaderNodeNewGeometry'); sep=nt.nodes.new('ShaderNodeSeparateXYZ'); nt.links.new(tc.outputs['Object'],sep.inputs[0])
    rz=nt.nodes.new('ShaderNodeMapRange'); rz.inputs['From Min'].default_value=0; rz.inputs['From Max'].default_value=1.4; rz.inputs['To Min'].default_value=.45; rz.inputs['To Max'].default_value=1; nt.links.new(sep.outputs['Z'],rz.inputs['Value'])
    nz=nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value=3.5; nt.links.new(tc.outputs['Object'],nz.inputs['Vector'])
    rn=nt.nodes.new('ShaderNodeMapRange'); rn.inputs['From Min'].default_value=.4; rn.inputs['From Max'].default_value=.65; rn.inputs['To Min'].default_value=.6; rn.inputs['To Max'].default_value=1; nt.links.new(nz.outputs['Fac'],rn.inputs['Value'])
    mm=nt.nodes.new('ShaderNodeMath'); mm.operation='MULTIPLY'; nt.links.new(rz.outputs['Result'],mm.inputs[0]); nt.links.new(rn.outputs['Result'],mm.inputs[1])
    g2=nt.nodes.new('ShaderNodeMix'); g2.data_type='RGBA'; g2.blend_type='MULTIPLY'; g2.inputs['Factor'].default_value=1
    nt.links.new(mix.outputs['Result'],g2.inputs['A']); cv=nt.nodes.new('ShaderNodeCombineColor'); [nt.links.new(mm.outputs[0],cv.inputs[k]) for k in range(3)]; nt.links.new(cv.outputs[0],g2.inputs['B'])
    nt.links.new(g2.outputs['Result'],b.inputs['Base Color'])
    return m
plank=tex('plank','plank_wall',(.62,.56,.5),.5); barnred=tex('barnplank','plank_wall',(1.25,.42,.32),.5); shingle=tex('shingle','shingle_roof',(.8,.8,.82),.5)
bark=tex('barkt','tree_bark',(1,1,1),1.0); hedge=tex('hedget','hedge',(.8,.85,.7),1.2); thatch=tex('thatcht','thatch_roof',(1.1,1,.8),1.4); stonew=tex('stonew','mossy_stone_wall',(1,1,1),.6)
weath=K.mat('weath',(.32,.28,.24),rough=.9,noise=.5,noise_scale=6,col2=(.18,.15,.13)); red=K.mat('barnred',(.3,.08,.06),rough=.85,noise=.5,noise_scale=5,col2=(.16,.06,.05))
tin=K.mat('tin',(.42,.44,.46),rough=.5,metal=.75,noise=.7,noise_scale=2.5,col2=(.32,.17,.08)); dk=K.mat('dk',(.05,.05,.06),rough=.8)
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
def gable(w,d,h,loc,m,gambrel=False,hole=False):
    # prism roof along x: ridge at top; gambrel = prairie barn double-pitch profile
    prof=[(-d/2,0),(-d*.36,h*.62),(0,h),(d*.36,h*.62),(d/2,0)] if gambrel else [(-d/2,0),(0,h),(d/2,0)]
    me=bpy.data.meshes.new('roof'); bm=bmesh.new(); L=[bm.verts.new((-w/2,y,z)) for y,z in prof]; Rr=[bm.verts.new((w/2,y,z)) for y,z in prof]
    hs=1 if gambrel else 0   # caved-in segment: the FRONT upper slope (faces the default camera)
    for i in range(len(prof)-1):
        if hole and i==hs: continue
        bm.faces.new((L[i],L[i+1],Rr[i+1],Rr[i]))
    if hole:   # ragged remains: left 40% intact, a jagged tongue, right end strip
        i=hs; P0,P1=prof[i],prof[i+1]
        def V(x,f): return bm.verts.new((x,P0[0]+(P1[0]-P0[0])*f,P0[1]+(P1[1]-P0[1])*f))
        a0,a1,a2,a3=V(-w/2,0),V(-w/2,1),V(-w*.1,1),V(-w*.18,.15); bm.faces.new((a0,a3,a2,a1))
        b0,b1,b2,b3=V(w*.32,0),V(w*.38,1),V(w/2,1),V(w/2,0); bm.faces.new((b0,b3,b2,b1))
        t0,t1,t2=V(-w*.18,.15),V(w*.05,.0),V(-.0,.55); bm.faces.new((t0,t1,t2))
    bm.to_mesh(me); bm.free(); o=bpy.data.objects.new('roof',me); bpy.context.scene.collection.objects.link(o); o.location=loc
    md=o.modifiers.new('s','SOLIDIFY'); md.thickness=.08; K.obj_mat(o,m); return o
def endwall(w,d,h,loc,m,gambrel=False):
    prof=[(-d/2,0),(-d*.36,h*.62),(0,h),(d*.36,h*.62),(d/2,0)] if gambrel else [(-d/2,0),(0,h),(d/2,0)]
    for sx in (-1,1):
        me=bpy.data.meshes.new('ew'); bm=bmesh.new(); vs=[bm.verts.new((sx*w/2,y,z)) for y,z in prof]; bm.faces.new(vs); bm.to_mesh(me); bm.free()
        o=bpy.data.objects.new('ew',me); bpy.context.scene.collection.objects.link(o); o.location=loc; md=o.modifiers.new('s','SOLIDIFY'); md.thickness=.1; K.obj_mat(o,m)
if var=='grain_elevator':
    # prairie wooden elevator turned gothic: tall shaft, gabled headhouse with spire and one warm window, annex, leg, rusted spout
    box((2.4,2.4,7.5),(0,0,3.75),plank); box((1.6,2.0,1.8),(0,0,8.4),plank); gable(1.75,2.2,1.6,(0,0,9.3),shingle); endwall(1.6,2.0,1.55,(0,0,9.3),plank)
    cyl(.05,1.6,(0,0,11.3),rust,6); bpy.ops.mesh.primitive_cone_add(vertices=4,radius1=.22,depth=.9,location=(0,0,11.0)); K.obj_mat(bpy.context.object,dk)
    box((3.2,1.8,2.4),(2.7,0,1.2),plank); gable(3.4,2.0,.8,(2.7,0,2.4),shingle); endwall(3.2,1.8,.78,(2.7,0,2.4),plank)
    for z in (2.2,4.2,6.2): 
        for xx in (-.55,.55): box((.3,.06,.7),(xx,-1.23,z),dk)
    box((.36,.06,.55),(0,-1.03,8.6),warm); box((.5,.06,.6),(2.7,-.93,1.0),warm)
    box((2.0,.06,.35),(0,-1.24,7.0),K.mat('sign',(.75,.68,.5),rough=.8,noise=.5,noise_scale=9,col2=(.4,.35,.25)))
    cyl(.07,8.5,(-1.45,-1.3,4.2),rust,8,(R_(10),0,0)); box((.12,.12,7.6),(1.25,-1.25,3.8),plank)
    for i in range(6): box((.6,.04,.05),(1.25,-1.3,1+i*1.2),plank,(0,R_(20),0))
elif var=='ruined_barn':
    # gambrel prairie barn, long axis x, gable end faces -x/-y diagonal toward camera; back slope partly caved in
    box((4.2,3,2.4),(0,0,1.2),barnred); gable(4.5,3.3,2.0,(0,0,2.4),shingle,gambrel=True,hole=True); endwall(4.2,3.0,1.95,(0,0,2.4),barnred,gambrel=True)
    box((4.1,2.9,.05),(0,0,2.38),dk)   # dark loft floor seen through the hole
    for x in (-.6,-.1,.4,.9,1.4):   # exposed rafters across the hole
        box((.09,1.2,.09),(x,-.82,3.55),plank,(R_(-62),0,R_(random.uniform(-4,4))))
    for i in range(5): box((.5,.05,.04),(random.uniform(-.5,1.5),-1.55-random.uniform(0,.4),.03),shingle,(0,0,R_(random.uniform(0,180))))  # fallen shingles
    for x in (-1.6,-.4,.7): box((.18,.07,random.uniform(.5,1.4)),(x,-1.53,random.uniform(.6,1.6)),dk)   # missing wall planks
    hayb=thatch; cyl(.42,.75,(-1.1,-2.0,.42),hayb,20,(0,R_(90),R_(15)))
    for x in (-2.12,2.12):   # white X-braced doors on the end walls
        box((.06,1.3,1.7),(x,0,.85),dk); 
        for a_ in (40,-40): box((.08,1.6,.1),(x*1.01,0,.85),K.mat('whitetrim',(.7,.66,.6),rough=.8),(R_(a_),0,0))
        box((.06,.6,.6),(x*1.005,0,2.95),dk); box((.07,.3,.3),(x*1.01,0,2.95),warm)
    box((.5,.06,.45),(-1.2,-1.52,1.5),dk); box((.5,.06,.45),(1.2,-1.52,1.5),warm)
    cyl(.05,1.0,(0,0,4.85),rust,6); box((.5,.04,.12),(0,0,5.25),rust,(0,0,R_(30)))   # weathervane
    for i in range(5): box((.12,.05,1.6),(1.6+i*.05,-1.6-i*.15,.4),weath,(R_(70+i*4),0,R_(random.uniform(-30,30))))
elif var=='grain_bins':
    for x,y in ((-1.1,0),(1,.4),(0,-1.4)):
        cyl(.85,2.4,(x,y,1.2),tin,28); cyl(.88,.7,(x,y,2.75),tin,28,r2=.15)
        for z in (.6,1.2,1.8): cyl(.865,.04,(x,y,z),rust,28)
elif var=='broken_fence':
    for i in range(5):
        tilt=random.uniform(-12,12) if i!=3 else 35; box((.1,.1,1.1),(-1.2+i*.6,0,.5),plank,(R_(tilt),0,0))
    for z in (.35,.75):
        for i in range(4):
            if (i,z)==(2,.75): box((.6,.04,.1),(-.9+i*.6,-.3,.05),weath,(0,0,R_(25))); continue
            box((.62,.04,.1),(-.9+i*.6,-.06,z),plank,(0,R_(random.uniform(-6,6)),0))
elif var=='hay_bale':
    hay=thatch; cyl(.6,1.1,(0,0,.6),hay,24,(0,R_(90),R_(20)))
    o=bpy.context.object; md=o.modifiers.new('b','BEVEL'); md.width=.12; md.segments=3; K.smooth(o)
elif var=='shelterbelt_tree':
    leaf=hedge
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
bpy.context.scene.cycles.use_denoising=True; bpy.context.scene.cycles.denoiser='OPENIMAGEDENOISE'
nfr=sum(c[2]-c[1]+1 for c in clips); K.render_clips(clips,out,cell=cell,cols=min(8,nfr),extra={'height_m':ortho*.8,'thumb_clip':clips[0][0],'view_note':'single pre-rendered 3/4 view; mirror x for the other side'})
print('PROP DONE',var)
