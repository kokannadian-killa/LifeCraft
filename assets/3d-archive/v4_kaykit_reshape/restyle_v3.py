import bpy,sys,os,json,math
from mathutils import Vector
a=sys.argv[sys.argv.index('--')+1:]; cfg=json.loads(a[0]); OUT=cfg['out']; os.makedirs(OUT,exist_ok=True)
PH='/workspace/lifecraft/art/sources/polyhaven/'
bpy.ops.wm.read_factory_settings(use_empty=True); S=bpy.context.scene
bpy.ops.import_scene.gltf(filepath=cfg['src'])
arm=next((o for o in S.objects if o.type=='ARMATURE'),None)
for w in cfg.get('weapons',[]):
    before=set(S.objects); bpy.ops.import_scene.gltf(filepath=w['file']); new=[o for o in S.objects if o not in before and o.type=='MESH']
    for o in new:
        o.parent=arm; o.parent_type='BONE'; o.parent_bone=w['bone']; o.matrix_parent_inverse.identity()
        o.location=(0,0,0); o.rotation_euler=(0,0,0)
for o in [o for o in S.objects if o.type=='EMPTY']: bpy.data.objects.remove(o)
meshes=[o for o in S.objects if o.type=='MESH']
glow=[o for o in meshes if o.name.endswith('_Eyes')]; meshes=[o for o in meshes if o not in glow]
bpy.context.view_layer.update()
# bone-parented -> skinned
for o in meshes:
    if arm and o.parent_type=='BONE':
        mw=o.matrix_world.copy(); bn=o.parent_bone; o.parent=arm; o.parent_type='OBJECT'; o.matrix_world=mw
        vg=o.vertex_groups.new(name=bn); vg.add(range(len(o.data.vertices)),1,'REPLACE')
        m=o.modifiers.new('Armature','ARMATURE'); m.object=arm

import random
random.seed(cfg.get('file','x'))
def skin_to(o,bone):
    vg=o.vertex_groups.new(name=bone); vg.add(range(len(o.data.vertices)),1,'REPLACE'); o.parent=arm; m=o.modifiers.new('Armature','ARMATURE'); m.object=arm
if arm and cfg.get('reshape'):
    bpy.context.view_layer.objects.active=arm; bpy.ops.object.mode_set(mode='EDIT')
    for eb in arm.data.edit_bones: eb.inherit_scale='NONE'
    bpy.ops.object.mode_set(mode='POSE')
    for pb in arm.pose.bones: pb.rotation_mode='XYZ'
    for bn,v in cfg['reshape'].items():
        pb=arm.pose.bones.get(bn)
        if not pb: continue
        if 's' in v: pb.scale=v['s']
        if 'r' in v: pb.rotation_euler=v['r']
    bpy.ops.object.mode_set(mode='OBJECT'); bpy.context.view_layer.update()
    for o in [o for o in S.objects if o.type=='MESH']:
        bpy.context.view_layer.objects.active=o
        for m in list(o.modifiers):
            if m.type=='ARMATURE':
                bpy.ops.object.modifier_apply(modifier=m.name); n=o.modifiers.new('Armature','ARMATURE'); n.object=arm
    bpy.context.view_layer.objects.active=arm; bpy.ops.object.mode_set(mode='POSE'); bpy.ops.pose.select_all(action='SELECT'); bpy.ops.pose.armature_apply(selected=False); bpy.ops.object.mode_set(mode='OBJECT')
    # strip scale keys so animations don't undo the new proportions
    for act in bpy.data.actions:
        for fc in [fc for fc in act.fcurves if fc.data_path.endswith('scale')]: act.fcurves.remove(fc)
    bpy.context.view_layer.update()
    # jagged spikes / broken bone shards
    mw=arm.matrix_world
    for bn,cnt,L in cfg.get('spikes',[]):
        b=arm.data.bones.get(bn)
        if not b: continue
        for i in range(cnt):
            hp=mw@b.head_local.lerp(b.tail_local,random.uniform(.3,1.0))
            d=Vector((random.uniform(-.7,.7),random.uniform(.1,.9),random.uniform(.4,1.0))).normalized()
            l=L*random.uniform(.6,1.3)
            bpy.ops.mesh.primitive_cone_add(vertices=4,radius1=l*.14,depth=l,location=hp+d*l*.45)
            c=bpy.context.object; c.rotation_mode='QUATERNION'; c.rotation_quaternion=Vector((0,0,1)).rotation_difference(d); bpy.ops.object.transform_apply(location=False,rotation=True,scale=True)
            c.data.materials.append(bpy.data.materials.new('spike')); skin_to(c,bn)
    # tattered cloth strips hanging from hips
    for i in range(cfg.get('rags',0)):
        b=arm.data.bones['hips']; hp=mw@b.head_local; a=random.uniform(0,6.28); r=.12*cfg['height']/1.8
        bpy.ops.mesh.primitive_plane_add(size=1); c=bpy.context.object; c.scale=(random.uniform(.05,.1)*cfg['height'],1,random.uniform(.2,.38)*cfg['height']); c.rotation_euler=(1.5708,0,a+1.5708)
        c.location=hp+Vector((math.cos(a)*r,math.sin(a)*r,-c.scale.z*.45)); bpy.ops.object.transform_apply(location=False,rotation=True,scale=True)
        bpy.context.view_layer.objects.active=c; bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.subdivide(number_cuts=3); bpy.ops.object.mode_set(mode='OBJECT')
        for v in c.data.vertices: v.co.x+=random.uniform(-.02,.02); v.co.y+=random.uniform(-.03,.03); v.co.z+=random.uniform(-.03,0)
        sl=c.modifiers.new('sol','SOLIDIFY'); sl.thickness=.01; bpy.ops.object.modifier_apply(modifier='sol')
        c.data.materials.append(bpy.data.materials.new('rag')); skin_to(c,'hips')
meshes=[o for o in S.objects if o.type=='MESH' and o not in glow]
# apply object transforms into mesh (keep armature mod)
bpy.ops.object.select_all(action='DESELECT')
for o in meshes: o.select_set(True)
bpy.context.view_layer.objects.active=meshes[0]
if len(meshes)>1: bpy.ops.object.join()
ob=bpy.context.object; ob.name=cfg['name']
gm=bpy.data.materials.new(cfg['name']+'_glow'); gm.use_nodes=True; gb=gm.node_tree.nodes['Principled BSDF']
ac=cfg.get('accent',(.35,1,.45,1)); gb.inputs['Base Color'].default_value=ac; gb.inputs['Emission Color'].default_value=ac; gb.inputs['Emission Strength'].default_value=cfg.get('glow',6)
for o in glow: o.data.materials.clear(); o.data.materials.append(gm)
# clean actions
if arm:
    keep=cfg['clips']; acts={}
    for act in list(bpy.data.actions):
        hit=[k for k,v in keep.items() if v+'_Rig'==act.name or v==act.name]
        if hit: act.name=hit[0]; acts[hit[0]]=act
        else: bpy.data.actions.remove(act)
    arm.animation_data_create(); arm.animation_data.action=None
    for tr in list(arm.animation_data.nla_tracks): arm.animation_data.nla_tracks.remove(tr)
    for k in keep:
        t=arm.animation_data.nla_tracks.new(); t.name=k; t.strips.new(k,0,acts[k]); t.mute=True
root=arm or ob
if cfg.get('jitter'):
    j=cfg['jitter']; dims=ob.dimensions
    for v in ob.data.vertices: v.co+=Vector((random.uniform(-j,j),random.uniform(-j,j),random.uniform(-j,j)))*max(dims)
if cfg.get('lean'): ob.rotation_euler.rotate_axis('X',cfg['lean']); ob.rotation_euler.rotate_axis('Y',cfg['lean']*.5)
# scale to life size, origin at base
bpy.context.view_layer.update()
def wb(o):
    pts=[o.matrix_world@Vector(c) for c in o.bound_box]; return min(p.z for p in pts),max(p.z for p in pts)
z0,z1=wb(ob); s=cfg['height']/(z1-z0)
root.scale=[x*s for x in root.scale]; bpy.context.view_layer.update(); z0,_=wb(ob); root.location.z-=z0
# ---------- restyle material, bake to new UV
mat0=ob.data.materials[0] if ob.data.materials else None
atlas=None
for m in ob.data.materials:
    for n in (m.node_tree.nodes if m and m.node_tree else []):
        if n.type=='TEX_IMAGE': atlas=n.image
olduv=ob.data.uv_layers[0].name
nu=ob.data.uv_layers.new(name='bake'); ob.data.uv_layers.active=nu
bpy.ops.object.select_all(action='DESELECT'); ob.select_set(True); bpy.context.view_layer.objects.active=ob
bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.uv.smart_project(angle_limit=1.15,island_margin=0.01); bpy.ops.object.mode_set(mode='OBJECT')
def img(name,cs='sRGB'):
    i=bpy.data.images.load(PH+name); i.colorspace_settings.name=cs; return i
def grim(damage):
    m=bpy.data.materials.new('grim'); m.use_nodes=True; N=m.node_tree.nodes; L=m.node_tree.links; b=N['Principled BSDF']
    uv=N.new('ShaderNodeUVMap'); uv.uv_map=olduv; at=N.new('ShaderNodeTexImage'); at.image=atlas; L.new(uv.outputs[0],at.inputs[0])
    hsv=N.new('ShaderNodeHueSaturation'); hsv.inputs['Saturation'].default_value=cfg.get('sat',.45); hsv.inputs['Value'].default_value=cfg.get('val',.75); L.new(at.outputs[0],hsv.inputs['Color'])
    tint=N.new('ShaderNodeMix'); tint.data_type='RGBA'; tint.blend_type='MULTIPLY'; tint.inputs[0].default_value=1; L.new(hsv.outputs[0],tint.inputs[6]); tint.inputs[7].default_value=cfg.get('tint',(1,.93,.82,1))
    tc=N.new('ShaderNodeTexCoord'); mp=N.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value=[cfg.get('gscale',1.5)]*3; L.new(tc.outputs['Object'],mp.inputs[0])
    gt=N.new('ShaderNodeTexImage'); gt.image=img(cfg['grime']); gt.projection='BOX'; gt.projection_blend=.3; L.new(mp.outputs[0],gt.inputs[0])
    ov=N.new('ShaderNodeMix'); ov.data_type='RGBA'; ov.blend_type='OVERLAY'; ov.inputs[0].default_value=.55+.3*damage; L.new(tint.outputs[2],ov.inputs[6]); L.new(gt.outputs[0],ov.inputs[7])
    ao=N.new('ShaderNodeAmbientOcclusion'); ao.inputs['Distance'].default_value=.15*cfg['height']/1.8; ao.samples=16
    ao.only_local=False
    aom=N.new('ShaderNodeMix'); aom.data_type='RGBA'; aom.blend_type='MULTIPLY'; aom.inputs[0].default_value=.85; L.new(ov.outputs[2],aom.inputs[6]); L.new(ao.outputs['AO'],aom.inputs[7])
    # edge wear (pointiness) lightens, cavities dirt
    geo=N.new('ShaderNodeNewGeometry'); er=N.new('ShaderNodeMapRange'); er.inputs[1].default_value=.52; er.inputs[2].default_value=.6; L.new(geo.outputs['Pointiness'],er.inputs[0])
    ew=N.new('ShaderNodeMix'); ew.data_type='RGBA'; ew.blend_type='SCREEN'; L.new(er.outputs[0],ew.inputs[0]); L.new(aom.outputs[2],ew.inputs[6]); ew.inputs[7].default_value=(.25,.22,.18,1)
    # base dirt/moss gradient + damage soot noise
    sep=N.new('ShaderNodeSeparateXYZ'); L.new(tc.outputs['Object'],sep.inputs[0]); ht=N.new('ShaderNodeMapRange'); ht.inputs[1].default_value=0; ht.inputs[2].default_value=cfg.get('dirt_h',.35); ht.inputs[3].default_value=.7; ht.inputs[4].default_value=0
    gz=N.new('ShaderNodeVectorTransform') ; L.new(sep.outputs[2],ht.inputs[0])
    nz=N.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value=4; nz.inputs['Detail'].default_value=10; L.new(tc.outputs['Object'],nz.inputs[0])
    dm=N.new('ShaderNodeMapRange'); dm.inputs[1].default_value=.55-.12*damage; dm.inputs[2].default_value=.62-.12*damage; L.new(nz.outputs[0],dm.inputs[0])
    mx=N.new('ShaderNodeMath'); mx.operation='MAXIMUM'; L.new(ht.outputs[0],mx.inputs[0]); dmm=N.new('ShaderNodeMath'); dmm.operation='MULTIPLY'; dmm.inputs[1].default_value=.25+.6*damage; L.new(dm.outputs[0],dmm.inputs[0]); L.new(dmm.outputs[0],mx.inputs[1])
    dirt=N.new('ShaderNodeMix'); dirt.data_type='RGBA'; L.new(mx.outputs[0],dirt.inputs[0]); L.new(ew.outputs[2],dirt.inputs[6]); dirt.inputs[7].default_value=cfg.get('dirt',(.045,.04,.03,1))
    fin=dirt.outputs[2]
    if cfg.get('thatch'):
        ng=N.new('ShaderNodeNewGeometry'); ns=N.new('ShaderNodeSeparateXYZ'); L.new(ng.outputs['Normal'],ns.inputs[0])
        nz=N.new('ShaderNodeMapRange'); nz.inputs[1].default_value=.25; nz.inputs[2].default_value=.4; L.new(ns.outputs[2],nz.inputs[0])
        pz=N.new('ShaderNodeSeparateXYZ'); L.new(ng.outputs['Position'],pz.inputs[0]); hz=N.new('ShaderNodeMapRange'); hz.inputs[1].default_value=cfg['thatch_z']; hz.inputs[2].default_value=cfg['thatch_z']+.05; L.new(pz.outputs[2],hz.inputs[0])
        mk=N.new('ShaderNodeMath'); mk.operation='MULTIPLY'; L.new(nz.outputs[0],mk.inputs[0]); L.new(hz.outputs[0],mk.inputs[1])
        th=N.new('ShaderNodeTexImage'); th.image=img(cfg['thatch']); th.projection='BOX'; th.projection_blend=.3; mp2=N.new('ShaderNodeMapping'); mp2.inputs['Scale'].default_value=[1.2]*3; L.new(tc.outputs['Object'],mp2.inputs[0]); L.new(mp2.outputs[0],th.inputs[0])
        thd=N.new('ShaderNodeHueSaturation'); thd.inputs['Value'].default_value=.7; L.new(th.outputs[0],thd.inputs['Color'])
        tm=N.new('ShaderNodeMix'); tm.data_type='RGBA'; L.new(mk.outputs[0],tm.inputs[0]); L.new(fin,tm.inputs[6]); L.new(thd.outputs[0],tm.inputs[7]); fin=tm.outputs[2]
    L.new(fin,b.inputs['Base Color'])
    nt=N.new('ShaderNodeTexImage'); nt.image=img(cfg['grime'].replace('Diffuse','nor_gl'),'Non-Color'); nt.projection='BOX'; nt.projection_blend=.3; L.new(mp.outputs[0],nt.inputs[0])
    nm=N.new('ShaderNodeNormalMap'); nm.inputs['Strength'].default_value=.8; L.new(nt.outputs[0],nm.inputs['Color']); L.new(nm.outputs[0],b.inputs['Normal'])
    return m
S.render.engine='CYCLES'; S.cycles.samples=24; S.render.bake.margin=4
R=cfg.get('res',512)
def bake(m,kind,name,cs='sRGB'):
    ob.data.materials.clear(); ob.data.materials.append(m)
    i=bpy.data.images.new(name,R,R); i.colorspace_settings.name=cs; n=m.node_tree.nodes.new('ShaderNodeTexImage'); n.image=i; m.node_tree.nodes.active=n
    S.render.bake.use_pass_direct=False; S.render.bake.use_pass_indirect=False; S.render.bake.use_pass_color=True
    bpy.ops.object.bake(type=kind,uv_layer='bake'); m.node_tree.nodes.remove(n); return i
g0=grim(0); alb=bake(g0,'DIFFUSE','albedo'); nrm=bake(g0,'NORMAL','normal','Non-Color')
g1=grim(1); dalb=bake(g1,'DIFFUSE','albedo_damaged')
S.render.image_settings.quality=80
for i in (dalb,): i.filepath_raw=f'{OUT}/{i.name}.webp'; i.file_format='WEBP'; i.save()
# final material
fm=bpy.data.materials.new(cfg['name']); fm.use_nodes=True; N=fm.node_tree.nodes; L=fm.node_tree.links; b=N['Principled BSDF']; b.inputs['Roughness'].default_value=.85
t=N.new('ShaderNodeTexImage'); t.image=alb; L.new(t.outputs[0],b.inputs['Base Color'])
tn=N.new('ShaderNodeTexImage'); tn.image=nrm; nm=N.new('ShaderNodeNormalMap'); L.new(tn.outputs[0],nm.inputs['Color']); L.new(nm.outputs[0],b.inputs['Normal'])
if cfg.get('emis'):
    b.inputs['Emission Color'].default_value=cfg['emis']; b.inputs['Emission Strength'].default_value=0
ob.data.materials.clear(); ob.data.materials.append(fm)
ob.data.uv_layers.remove(ob.data.uv_layers[olduv])
# export
bpy.ops.object.select_all(action='DESELECT'); ob.select_set(True)
for o in glow: o.select_set(True)
if arm: arm.select_set(True)
glb=f"{OUT}/{cfg['file']}.glb"
bpy.ops.export_scene.gltf(filepath=glb,use_selection=True,export_format='GLB',export_draco_mesh_compression_enable=True,export_draco_mesh_compression_level=7,
  export_animations=bool(arm),export_animation_mode='NLA_TRACKS',export_image_format='WEBP',export_image_quality=cfg.get('q',70),export_yup=True,export_def_bones=True,export_optimize_animation_size=True)
# preview render (Eevee, three-point, fog, contact shadows)
if arm: arm.animation_data.action=bpy.data.actions.get('idle'); S.frame_set(8)
S.render.engine='BLENDER_EEVEE_NEXT'; S.eevee.taa_render_samples=64; S.render.resolution_x=640; S.render.resolution_y=800
try: S.eevee.use_shadows=True; S.eevee.use_raytracing=True
except: pass
H=cfg['height']; 
w=bpy.data.worlds.new('w'); S.world=w; w.use_nodes=True; w.node_tree.nodes['Background'].inputs[0].default_value=(.012,.016,.028,1); w.node_tree.nodes['Background'].inputs[1].default_value=1
vol=w.node_tree.nodes.new('ShaderNodeVolumePrincipled'); vol.inputs['Density'].default_value=.02/H; w.node_tree.links.new(vol.outputs[0],w.node_tree.nodes['World Output'].inputs['Volume'])
bpy.ops.mesh.primitive_plane_add(size=12*H); fl=bpy.context.object
fmat=bpy.data.materials.new('floor'); fmat.use_nodes=True; FN=fmat.node_tree.nodes; ft=FN.new('ShaderNodeTexImage'); ft.image=img('cobblestone_floor_04_Diffuse.jpg')
fmp=FN.new('ShaderNodeMapping'); fmp.inputs['Scale'].default_value=(4*H,4*H,1); ftc=FN.new('ShaderNodeTexCoord'); fmat.node_tree.links.new(ftc.outputs['UV'],fmp.inputs[0]); fmat.node_tree.links.new(fmp.outputs[0],ft.inputs[0])
fh=FN.new('ShaderNodeHueSaturation'); fh.inputs['Value'].default_value=.35; fh.inputs['Saturation'].default_value=.6; fmat.node_tree.links.new(ft.outputs[0],fh.inputs['Color']); fmat.node_tree.links.new(fh.outputs[0],FN['Principled BSDF'].inputs['Base Color']); fl.data.materials.append(fmat)
def light(nm,e,loc,col,size):
    l=bpy.data.lights.new(nm,'AREA'); l.energy=e*H*H; l.color=col; l.size=size*H; l.use_shadow=True; o=bpy.data.objects.new(nm,l); S.collection.objects.link(o); o.location=loc
    o.rotation_mode='QUATERNION'; o.rotation_quaternion=(Vector((0,0,.5*H))-Vector(loc)).to_track_quat('-Z','Y')
light('key',38,(1.5*H,-1.4*H,1.3*H),(1,.62,.3),.3); light('fill',40,(-2.2*H,-1.5*H,2.4*H),(.45,.58,1),2.0); light('rim',140,(-.8*H,1.8*H,1.8*H),(.55,.7,1),.5); light('blood',25,(.9*H,1.2*H,.4*H),(1,.15,.08),.6)
cam=bpy.data.cameras.new('c'); cam.lens=55; co=bpy.data.objects.new('cam',cam); S.collection.objects.link(co); S.camera=co
d=cfg.get('camd',2.6); co.location=(1.1*H*d/2.6,-2.4*H*d/2.6,.8*H); co.rotation_mode='QUATERNION'; co.rotation_quaternion=(Vector((0,0,.45*H))-co.location).to_track_quat('-Z','Y')
S.view_settings.view_transform='AgX'; S.view_settings.look='AgX - Medium High Contrast'
for o in glow:
    pl=bpy.data.lights.new('soul','POINT'); pl.energy=.6*H; pl.color=ac[:3]; plo=bpy.data.objects.new('soul',pl); S.collection.objects.link(plo)
    pts=[o.matrix_world@Vector(c) for c in o.bound_box]; plo.location=sum(pts,Vector())/8+Vector((0,-.12*H,0))
S.render.filepath=f'{OUT}/thumb.png'; bpy.ops.render.render(write_still=True)
dims=[round(x*s,2) for x in ob.dimensions] 
bpy.context.view_layer.update(); pts=[ob.matrix_world@Vector(c) for c in ob.bound_box]
json.dump({'name':cfg['name'],'height_m':round(max(p.z for p in pts)-min(p.z for p in pts),2),'tris':sum(len(p.vertices)-2 for p in ob.data.polygons),'clips':list(cfg.get('clips',{}))},open(f'{OUT}/info.json','w'))
