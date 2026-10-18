# blender -b -P build.py -- specs/<name>.json   (normally via ./make_character.sh)
import bpy, sys, os, json, math, random
from mathutils import Vector
HERE=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,HERE+'/lib')
import rigs, anims, parts, materials
spec=json.load(open(sys.argv[sys.argv.index('--')+1])); OUT=os.path.join(HERE,'out',spec['id']); os.makedirs(OUT,exist_ok=True)
random.seed(spec['id']); bpy.ops.wm.read_factory_settings(use_empty=True); S=bpy.context.scene
H=spec['height_m']; body=spec.get('body','humanoid'); prop=spec.get('proportions',{})
import retarget
UAL=spec.get('rig')=='ual'
if UAL: rig,J=retarget.use_ual(spec.get('clips'),prop.get('head_ratio',1/7.5),H); arm=rig.data
else: J={k:(x*H,y*H,z*H,p) for k,(x,y,z,p) in rigs.RIGS[body](prop).items()}
class C: pass
c=C(); c.H=H; c.J=J; c.hr=prop.get('head_ratio',1/7.5); c.P=lambda n: Vector(J[n][:3])
# ---------- rig
if not UAL:
  arm=bpy.data.armatures.new('rig')  ; rig=bpy.data.objects.new(spec['id']+'_rig',arm); S.collection.objects.link(rig)
  bpy.context.view_layer.objects.active=rig; bpy.ops.object.mode_set(mode='EDIT'); EB={}
  kids={k:[q for q in J if J[q][3]==k] for k in J}
  for k in J:
      b=arm.edit_bones.new(k); b.head=c.P(k)
      ch=[q for q in kids[k] if not q.endswith('.r') or k.endswith('.r')] or kids[k]
      if k=='root': b.tail=b.head+Vector((0,0,.1*H))
      elif ch and k not in('chest',): b.tail=c.P(ch[0]) if (c.P(ch[0])-b.head).length>1e-3 else b.head+Vector((0,0,.05*H))
      elif k=='chest': b.tail=c.P('neck') if 'neck' in J else b.head+Vector((0,0,.1*H))
      else: b.tail=b.head+((b.head-c.P(J[k][3])).normalized()*.05*H if J[k][3] else Vector((0,0,.05*H)))
      EB[k]=b
  for k in J:
      if J[k][3]: EB[k].parent=EB[J[k][3]]
  bpy.ops.object.mode_set(mode='OBJECT')
# ---------- parts
objs=[]
for pdef in spec['parts']:
    pdef=dict(pdef); fn=parts.REG[pdef.pop('part')]; objs+=fn(c,**pdef)
# ---------- materials
mats={}
def M(key,dmg=0):
    if key=='glow': return materials.glow(tuple(spec['eye_glow']),spec.get('glow_strength',14))
    if key=='socket': return materials.make('cloth',dmg,dict(dark=(.005,.004,.004),mid=(.01,.008,.008),light=(.02,.015,.015)))
    return materials.make(key,dmg,spec.get('materials',{}).get(key))
body_o=[o for o in objs if o['mat']!='glow']; glow_o=[o for o in objs if o['mat']=='glow']
keys=sorted({o['mat'] for o in body_o})
for o in objs:
    bn=retarget.NAME_MAP.get(o['bone'],o['bone']) if UAL else o['bone']
    vg=o.vertex_groups.new(name=bn); vg.add(range(len(o.data.vertices)),1,'REPLACE')
    o.data.materials.clear()
    if o['mat']!='glow': o.data.materials.append(bpy.data.materials.get('slot_'+o['mat']) or bpy.data.materials.new('slot_'+o['mat']))
def join(lst,name):
    bpy.ops.object.select_all(action='DESELECT')
    for o in lst: o.select_set(True)
    bpy.context.view_layer.objects.active=lst[0]; bpy.ops.object.join(); o=bpy.context.object; o.name=name; return o
B=join(body_o,spec['name']); E=join(glow_o,spec['name']+'_eyes') if glow_o else None
for o in [B]+([E] if E else []):
    o.parent=rig; m=o.modifiers.new('Armature','ARMATURE'); m.object=rig
bpy.context.view_layer.objects.active=B; B.select_set(True)
try: bpy.ops.object.shade_smooth_by_angle(angle=0.6)
except Exception: bpy.ops.object.shade_smooth()
wn=B.modifiers.new('wn','WEIGHTED_NORMAL'); wn.keep_sharp=True
bpy.ops.object.modifier_move_to_index(modifier='wn',index=0); bpy.ops.object.modifier_apply(modifier='wn')
# ---------- bake
bpy.ops.object.select_all(action='DESELECT'); B.select_set(True); bpy.context.view_layer.objects.active=B
bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.uv.smart_project(angle_limit=1.15,island_margin=.01); bpy.ops.object.mode_set(mode='OBJECT')
S.render.engine='CYCLES'; S.cycles.samples=24; S.render.bake.margin=4; R=spec.get('tex_res',512)
def set_mats(dmg):
    for i,slot in enumerate(B.material_slots):
        k=slot.material.name.replace('slot_','').split('.')[0] if slot.material.name.startswith('slot_') else slot.material['key']
        m=M(k,dmg); m['key']=k; B.material_slots[i].material=m
def bake(kind,name,cs='sRGB'):
    img=bpy.data.images.new(name,R,R); img.colorspace_settings.name=cs
    for slot in B.material_slots:
        n=slot.material.node_tree.nodes.new('ShaderNodeTexImage'); n.image=img; slot.material.node_tree.nodes.active=n
    S.render.bake.use_pass_direct=S.render.bake.use_pass_indirect=False; S.render.bake.use_pass_color=True
    bpy.ops.object.bake(type=kind); return img
import detail
set_mats(0); alb=bake('DIFFUSE','albedo'); emi=bake('EMIT','emissive')
if spec.get('high_detail'):
    for m in list(B.modifiers): m.show_render=m.show_viewport=False
    hi=detail.make_high(B,H,spec['high_detail']); print('HIGH tris',sum(len(p.vertices)-2 for p in hi.data.polygons))
    bpy.ops.object.select_all(action='DESELECT'); hi.select_set(True); B.select_set(True); bpy.context.view_layer.objects.active=B
    S.render.bake.use_selected_to_active=True; S.render.bake.use_cage=False; S.render.bake.cage_extrusion=.012*H; S.render.bake.max_ray_distance=.04*H
    nrm=bake('NORMAL','normal','Non-Color'); aoi=bake('AO','ao')
    S.render.bake.use_selected_to_active=False; bpy.data.objects.remove(hi)
    for m in B.modifiers: m.show_render=m.show_viewport=True
    import numpy as np
    cav,edge=detail.cavity_from_normal(nrm,spec['high_detail'].get('cavity',3))
    A=np.array(alb.pixels[:]).reshape(R,R,4); O=np.array(aoi.pixels[:]).reshape(R,R,4)[...,0]
    g=spec['high_detail'].get('grime',(.03,.018,.012)); A[...,:3]*= (.25+.75*O)[...,None]
    A[...,:3]=A[...,:3]*(1-cav[...,None]*.8)+np.array(g)*cav[...,None]*.8
    A[...,:3]=np.clip(A[...,:3]+edge[...,None]*np.array(spec['high_detail'].get('edge',(.25,.2,.17))),0,1)
    alb.pixels[:]=A.ravel()
else: nrm=bake('NORMAL','normal','Non-Color')
set_mats(1); dalb=bake('DIFFUSE','albedo_damaged'); demi=bake('EMIT','emissive_damaged')
S.render.image_settings.quality=80
for im in (dalb,demi): im.filepath_raw=f'{OUT}/{im.name}.webp'; im.file_format='WEBP'; im.save()
fm=bpy.data.materials.new(spec['name']); fm.use_nodes=True; N=fm.node_tree.nodes; L=fm.node_tree.links; b=N['Principled BSDF']; b.inputs['Roughness'].default_value=.8
t=N.new('ShaderNodeTexImage'); t.image=alb; L.new(t.outputs[0],b.inputs['Base Color'])
tn=N.new('ShaderNodeTexImage'); tn.image=nrm; nm=N.new('ShaderNodeNormalMap'); L.new(tn.outputs[0],nm.inputs['Color']); L.new(nm.outputs[0],b.inputs['Normal'])
if any(materials.LIB.get(k,{}).get('emit') for k in keys):
    te=N.new('ShaderNodeTexImage'); te.image=emi; L.new(te.outputs[0],b.inputs['Emission Color']); b.inputs['Emission Strength'].default_value=2
B.data.materials.clear(); B.data.materials.append(fm)
if E: E.data.materials.clear(); E.data.materials.append(M('glow'))
# ---------- animations (shared set for body type)
PB=rig.pose.bones
if not UAL:
  rig.animation_data_create()
  for pb in PB: pb.rotation_mode='XYZ'
fn=anims.SETS[body]; style=dict(attack=spec.get('attack_style','slash'),aggression=spec.get('aggression',1.0))
for clip,(n,loop) in ({} if UAL else anims.CLIPS).items():
    act=bpy.data.actions.new(clip); act.use_fake_user=True; rig.animation_data.action=act
    step=4
    for f in list(range(0,n+1,step)):
        rot,loc=fn(clip,f/n,style)
        for pb in PB:
            pb.rotation_euler=rot.get(pb.name,(0,0,0)); pb.location=(0,0,0)
        PB['hips'].location=(loc[0]*H,loc[2]*H,-loc[1]*H) if 'hips' in PB else (0,0,0)
        for pb in PB: pb.keyframe_insert('rotation_euler',frame=f); 
        PB['hips'].keyframe_insert('location',frame=f)
    tr=rig.animation_data.nla_tracks.new(); tr.name=clip; tr.strips.new(clip,0,act); tr.mute=True
rig.animation_data.action=None
# ---------- export
bpy.ops.object.select_all(action='DESELECT'); B.select_set(True); rig.select_set(True)
if E: E.select_set(True)
bpy.ops.export_scene.gltf(filepath=f'{OUT}/{spec["id"]}.glb',use_selection=True,export_format='GLB',export_animations=True,export_animation_mode='NLA_TRACKS',
  export_image_format='WEBP',export_image_quality=75,export_yup=True,export_draco_mesh_compression_enable=True)
# ---------- concept-lit render (thumb) in idle pose
rig.animation_data.action=bpy.data.actions['idle']; S.frame_set(12)
S.render.engine='BLENDER_EEVEE_NEXT'; S.eevee.taa_render_samples=64; S.render.resolution_x=640; S.render.resolution_y=800
lt=spec.get('lighting',{}); w=bpy.data.worlds.new('w'); S.world=w; w.use_nodes=True; w.node_tree.nodes['Background'].inputs[0].default_value=tuple(lt.get('bg',(.012,.012,.016)))+(1,)
vol=w.node_tree.nodes.new('ShaderNodeVolumePrincipled'); vol.inputs['Density'].default_value=.004/H; w.node_tree.links.new(vol.outputs[0],w.node_tree.nodes['World Output'].inputs['Volume'])
bpy.ops.mesh.primitive_plane_add(size=12*H); fl=bpy.context.object; fmat=materials.make('wood',0,dict(dark=(.01,.01,.012),mid=(.025,.024,.026),light=(.05,.048,.05))); fl.data.materials.append(fmat)
def light(nm,e,loc,col,size):
    l=bpy.data.lights.new(nm,'AREA'); l.energy=e*H*H; l.color=col; l.size=size*H; o=bpy.data.objects.new(nm,l); S.collection.objects.link(o); o.location=Vector(loc)*H
    o.rotation_mode='QUATERNION'; o.rotation_quaternion=(Vector((0,0,.5*H))-o.location).to_track_quat('-Z','Y')
light('key',lt.get('key_e',45),(1.3,-1.5,1.6),tuple(lt.get('key',(1,.85,.7))),.15); light('fill',lt.get('fill_e',18),(-2,-1.2,1.2),tuple(lt.get('fill',(.5,.6,.9))),1.5)
light('rim',lt.get('rim_e',160),(-.5,1.4,2.4),tuple(lt.get('rim',(1,.2,.1))),.4)
if E:
    pl=bpy.data.lights.new('eyes','POINT'); pl.energy=.5*H; pl.color=spec['eye_glow']; po=bpy.data.objects.new('eyes',pl); S.collection.objects.link(po); po.location=c.P('head')+Vector((0,-c.hr*H*.7,0))
cam=bpy.data.cameras.new('c'); cam.lens=50; co=bpy.data.objects.new('cam',cam); S.collection.objects.link(co); S.camera=co
co.location=(.9*H,-2.4*H,.55*H); co.rotation_mode='QUATERNION'; co.rotation_quaternion=(Vector((0,0,.48*H))-co.location).to_track_quat('-Z','Y')
S.view_settings.view_transform='AgX'; S.view_settings.look='AgX - Medium High Contrast'
S.render.filepath=f'{OUT}/thumb.png'; bpy.ops.render.render(write_still=True)
rig.animation_data.action=bpy.data.actions['idle']; S.frame_set(10)
import math as _m
def shot(name,ang,el=.55,lens=50,dist=2.5,res=(480,600),look=.48,film=False):
    co.location=(_m.sin(ang)*dist*H,-_m.cos(ang)*dist*H,el*H); cam.lens=lens; co.rotation_quaternion=(Vector((0,0,look*H))-co.location).to_track_quat('-Z','Y')
    S.render.resolution_x,S.render.resolution_y=res; S.render.film_transparent=film; fl.hide_render=film; S.render.filepath=f'{OUT}/{name}.png'; bpy.ops.render.render(write_still=True)
shot('view_front',0); shot('view_34',.7); shot('view_back',_m.pi)
ov=spec.get('overlay',{}); shot('overlay',ov.get('yaw',.25),ov.get('el',.6),ov.get('lens',45),ov.get('dist',1.3),tuple(ov.get('res',(475,810))),ov.get('look',.72),True)
S.eevee.taa_render_samples=16
for i in range(spec.get('turntable',12)): shot(f'tt_{i:02d}',i/spec.get('turntable',12)*2*_m.pi,res=(240,300))
bpy.context.view_layer.update()
json.dump({'tris':sum(len(p.vertices)-2 for p in B.data.polygons),'height_m':round(H,2)},open(f'{OUT}/info.json','w'))
