# shared Blender helpers for 2.5D buildings (extracted from src/props.py)
import random
import bpy, bmesh, math
import spritekit as K
R_=math.radians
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
def box(sz,loc,m,rot=(0,0,0)):
    bpy.ops.mesh.primitive_cube_add(size=1,location=loc,rotation=rot); o=bpy.context.object; o.scale=sz; bpy.ops.object.transform_apply(scale=True); K.obj_mat(o,m); return o
def cyl(r,d,loc,m,v=24,rot=(0,0,0),r2=None):
    if r2 is None: bpy.ops.mesh.primitive_cylinder_add(vertices=v,radius=r,depth=d,location=loc,rotation=rot)
    else: bpy.ops.mesh.primitive_cone_add(vertices=v,radius1=r,radius2=r2,depth=d,location=loc,rotation=rot)
    o=bpy.context.object; K.obj_mat(o,m); return o
def gable(w,d,h,loc,m,gambrel=False,hole=False,rz=0):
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
    md=o.modifiers.new('s','SOLIDIFY'); md.thickness=.08; K.obj_mat(o,m); o.rotation_euler=(0,0,rz); return o
def endwall(w,d,h,loc,m,gambrel=False,rz=0):
    prof=[(-d/2,0),(-d*.36,h*.62),(0,h),(d*.36,h*.62),(d/2,0)] if gambrel else [(-d/2,0),(0,h),(d/2,0)]
    for sx in (-1,1):
        me=bpy.data.meshes.new('ew'); bm=bmesh.new(); vs=[bm.verts.new((sx*w/2,y,z)) for y,z in prof]; bm.faces.new(vs); bm.to_mesh(me); bm.free()
        o=bpy.data.objects.new('ew',me); bpy.context.scene.collection.objects.link(o); o.location=loc; o.rotation_euler=(0,0,rz); md=o.modifiers.new('s','SOLIDIFY'); md.thickness=.1; K.obj_mat(o,m)
