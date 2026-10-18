import bpy, bmesh, math, sys, json, os, random
from mathutils import Vector
argv=sys.argv[sys.argv.index('--')+1:]; KEY=argv[0]; OUT=argv[1]
os.makedirs(OUT,exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
S=bpy.context.scene
# ---------- skeleton specs (Blender Z-up, front = -Y) : joint:(x,y,z,radius,parent)
def biped(h,bulk=1.0,hunch=0.0,armlen=1.0,robe=False):
    J={'root':(0,0,0,0,None),'pelvis':(0,0,.53,.12*bulk,'root'),'spine':(0,-.02-hunch*.3,.68,.11*bulk,'pelvis'),'chest':(0,-.04-hunch,.80,.14*bulk,'spine'),
       'neck':(0,-.06-hunch*1.4,.88,.045*bulk,'chest'),'head':(0,-.09-hunch*1.6,.95,.085*bulk,'neck'),
       'shoulder_l':(.13*bulk,-.04-hunch,.84,.06*bulk,'chest'),'upperarm_l':(.20*bulk,-.04-hunch,.70-.0*armlen,.05*bulk,'shoulder_l'),'forearm_l':(.23*bulk,-.08-hunch,.55-.07*(armlen-1),.04*bulk,'upperarm_l'),'hand_l':(.24*bulk,-.10-hunch,.44-.12*(armlen-1),.045*bulk,'forearm_l'),
       'thigh_l':(.08,0,.48,.07*bulk,'pelvis'),'shin_l':(.09,-.02,.27,.05*bulk,'thigh_l'),'foot_l':(.09,0,.03,.04*bulk,'shin_l'),'toe_l':(.09,-.08,.01,.03*bulk,'foot_l')}
    for k in list(J):
        if k.endswith('_l'):
            x,y,z,r,p=J[k]; J[k[:-2]+'_r']=(-x,y,z,r,p[:-2]+'_r' if p.endswith('_l') else p)
    if robe:
        for s in('_l','_r'):
            x,y,z,r,p=J['shin'+s]; J['shin'+s]=(x*1.6,y,z,.13,p); x,y,z,r,p=J['foot'+s]; J['foot'+s]=(x*1.9,y,z+.03,.17,p)
    return {k:(x*h,y*h,z*h,r*h,p) for k,(x,y,z,r,p) in J.items()}
def quad(h):
    J={'root':(0,0,0,0,None),'pelvis':(0,.45,.62,.13,'root'),'spine':(0,.15,.66,.15,'pelvis'),'chest':(0,-.18,.70,.18,'spine'),'neck':(0,-.38,.82,.09,'chest'),'head':(0,-.55,.86,.10,'neck'),'jaw':(0,-.78,.80,.05,'head'),
       'tail1':(0,.70,.70,.05,'pelvis'),'tail2':(0,.95,.62,.03,'tail1'),
       'upperarm_l':(.12,-.22,.42,.07,'chest'),'forearm_l':(.12,-.20,.18,.045,'upperarm_l'),'hand_l':(.12,-.26,.02,.04,'forearm_l'),
       'thigh_l':(.12,.48,.40,.09,'pelvis'),'shin_l':(.12,.58,.18,.045,'thigh_l'),'foot_l':(.12,.50,.02,.04,'shin_l')}
    for k in list(J):
        if k.endswith('_l'):
            x,y,z,r,p=J[k]; J[k[:-2]+'_r']=(-x,y,z,r,p[:-2]+'_r' if p.endswith('_l') else p)
    return {k:(x*h,y*h,z*h,r*h,p) for k,(x,y,z,r,p) in J.items()}
SPEC={'grunt':dict(name='Cinder Husk',h=1.8,j=biped(1.8,.9,.06),kind='biped'),
      'caster':dict(name='Ash Witch',h=1.75,j=biped(1.75,.8,.08,1.1,robe=True),kind='biped',staff=True),
      'skirmisher':dict(name='Ember Hound',h=1.0,j=quad(1.0),kind='quad'),
      'elite':dict(name='Pyre Brute',h=2.7,j=biped(2.7,1.45,.10,1.3),kind='biped')}[KEY]
J=SPEC['j']; H=SPEC['h']
# ---------- skin mesh
names=[k for k in J if k!='root']; idx={k:i for i,k in enumerate(names)}
me=bpy.data.meshes.new('body'); ob=bpy.data.objects.new(SPEC['name'],me); S.collection.objects.link(ob)
verts=[J[k][:3] for k in names]; edges=[(idx[k],idx[J[k][4]]) for k in names if J[k][4] not in(None,'root')]
me.from_pydata(verts,edges,[]); me.update()
sk=ob.modifiers.new('skin','SKIN'); sk.use_smooth_shade=True
for k in names:
    r=J[k][3]; me.skin_vertices[0].data[idx[k]].radius=(r,r*0.9)
me.skin_vertices[0].data[idx['pelvis']].use_root=True
ob.modifiers.new('sub','SUBSURF').levels=2
bpy.context.view_layer.objects.active=ob; ob.select_set(True)
for m in list(ob.modifiers): bpy.ops.object.modifier_apply(modifier=m.name)
# organic displacement: lumpy ash crust
tex=bpy.data.textures.new('crust','VORONOI'); tex.noise_scale=0.06*H/1.8
d=ob.modifiers.new('disp','DISPLACE'); d.texture=tex; d.strength=0.025*H/1.8; d.mid_level=0.6
tex2=bpy.data.textures.new('lumps','CLOUDS'); tex2.noise_scale=0.15*H/1.8
d2=ob.modifiers.new('disp2','DISPLACE'); d2.texture=tex2; d2.strength=0.03*H/1.8
bpy.ops.object.modifier_apply(modifier='disp'); bpy.ops.object.modifier_apply(modifier='disp2')
# spikes / horns of slag on shoulders & spine
def spike(p,dirv,L,r):
    bpy.ops.mesh.primitive_cone_add(vertices=6,radius1=r,depth=L,location=Vector(p)+Vector(dirv).normalized()*L*.4)
    c=bpy.context.object; c.rotation_mode='QUATERNION'; c.rotation_quaternion=Vector((0,0,1)).rotation_difference(Vector(dirv)); return c
extras=[]
random.seed(KEY)
for k in ('chest','spine','shoulder_l','shoulder_r','head') if SPEC['kind']=='biped' else ('chest','spine','pelvis','neck'):
    if k not in J: continue
    x,y,z,r,_=J[k]
    for i in range(2 if KEY!='elite' else 4):
        dv=Vector((x*2+random.uniform(-.3,.3),.6+random.uniform(0,.4),.5+random.uniform(0,.6)))
        extras.append(spike((x,y+r*.6,z),dv,r*random.uniform(1.0,2.2),r*.35))
if SPEC.get('staff'):
    hx,hy,hz,_,_=J['hand_r']; bpy.ops.mesh.primitive_cylinder_add(vertices=6,radius=.02*H,depth=1.05*H,location=(hx,hy-.04,hz+.0)); st=bpy.context.object
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1,radius=.06*H,location=(hx,hy-.04,hz+.52*H)); orb=bpy.context.object; extras+=[st,orb]
for e in extras: e.select_set(True)
ob.select_set(True); bpy.context.view_layer.objects.active=ob; bpy.ops.object.join()
bpy.ops.object.transform_apply(rotation=True,scale=True)
# reduce for phones
dec=ob.modifiers.new('dec','DECIMATE'); dec.ratio=min(1,7000/len(ob.data.polygons)); bpy.ops.object.modifier_apply(modifier='dec')
bpy.ops.object.shade_smooth()
# UV smart project
bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.uv.smart_project(angle_limit=1.15,island_margin=0.02); bpy.ops.object.mode_set(mode='OBJECT')
# ---------- procedural material (ash crust, ember cracks, edge wear via pointiness)
def proc_mat(damaged):
    m=bpy.data.materials.new('proc'); m.use_nodes=True; nt=m.node_tree; N=nt.nodes; L=nt.links; b=N['Principled BSDF']
    co=N.new('ShaderNodeTexCoord'); vo=N.new('ShaderNodeTexVoronoi'); vo.feature='DISTANCE_TO_EDGE'; vo.inputs['Scale'].default_value=9/H*1.8
    no=N.new('ShaderNodeTexNoise'); no.inputs['Scale'].default_value=6; no.inputs['Detail'].default_value=8
    L.new(co.outputs['Object'],no.inputs['Vector']); mx=N.new('ShaderNodeMix'); mx.data_type='VECTOR'; mx.inputs[0].default_value=.15
    L.new(co.outputs['Object'],mx.inputs[4]); L.new(no.outputs['Color'],mx.inputs[5]); L.new(mx.outputs[1],vo.inputs['Vector'])
    crack=N.new('ShaderNodeMapRange'); crack.inputs[1].default_value=0; crack.inputs[2].default_value=.022 if not damaged else .05; crack.inputs[3].default_value=1; crack.inputs[4].default_value=0
    L.new(vo.outputs['Distance'],crack.inputs[0])
    geo=N.new('ShaderNodeNewGeometry'); wear=N.new('ShaderNodeMapRange'); wear.inputs[1].default_value=.5; wear.inputs[2].default_value=.56; L.new(geo.outputs['Pointiness'],wear.inputs[0])
    gr=N.new('ShaderNodeTexNoise'); gr.inputs['Scale'].default_value=40; gr.inputs['Detail'].default_value=10
    ramp=N.new('ShaderNodeValToRGB'); ramp.color_ramp.elements[0].color=(.025,.022,.02,1); ramp.color_ramp.elements[1].color=(.12,.105,.095,1); L.new(gr.outputs['Fac'],ramp.inputs[0])
    edge=N.new('ShaderNodeMix'); edge.data_type='RGBA'; L.new(wear.outputs[0],edge.inputs[0]); L.new(ramp.outputs[0],edge.inputs[6]); edge.inputs[7].default_value=(.42,.38,.34,1)
    hot=N.new('ShaderNodeMix'); hot.data_type='RGBA'; L.new(crack.outputs[0],hot.inputs[0]); L.new(edge.outputs[2],hot.inputs[6]); hot.inputs[7].default_value=(.6,.12,.02,1)
    L.new(hot.outputs[2],b.inputs['Base Color'])
    em=N.new('ShaderNodeMath'); em.operation='MULTIPLY'; em.inputs[1].default_value=6 if damaged else 3; L.new(crack.outputs[0],em.inputs[0])
    b.inputs['Emission Color'].default_value=(1,.22,.02,1); L.new(em.outputs[0],b.inputs['Emission Strength'])
    bump=N.new('ShaderNodeBump'); bump.inputs['Strength'].default_value=.6; inv=N.new('ShaderNodeMath'); inv.operation='SUBTRACT'; inv.inputs[0].default_value=1; L.new(crack.outputs[0],inv.inputs[1])
    hsum=N.new('ShaderNodeMath'); L.new(inv.outputs[0],hsum.inputs[0]); L.new(gr.outputs['Fac'],hsum.inputs[1]); L.new(hsum.outputs[0],bump.inputs['Height']); L.new(bump.outputs[0],b.inputs['Normal'])
    b.inputs['Roughness'].default_value=.85
    return m
S.render.engine='CYCLES'; S.cycles.samples=16; S.cycles.device='CPU'
RES=512
def bake(mat,kind,name,colorspace='sRGB'):
    ob.data.materials.clear(); ob.data.materials.append(mat)
    img=bpy.data.images.new(name,RES,RES); img.colorspace_settings.name=colorspace
    n=mat.node_tree.nodes.new('ShaderNodeTexImage'); n.image=img; mat.node_tree.nodes.active=n
    if kind=='DIFFUSE': S.render.bake.use_pass_direct=False; S.render.bake.use_pass_indirect=False; S.render.bake.use_pass_color=True
    S.render.bake.margin=4
    bpy.ops.object.bake(type=kind); mat.node_tree.nodes.remove(n)
    img.filepath_raw=f'{OUT}/{name}.png'; img.file_format='PNG'; img.save(); return img
pm=proc_mat(False); dm=proc_mat(True)
alb=bake(pm,'DIFFUSE','albedo'); ao=bake(pm,'AO','ao'); emi=bake(pm,'EMIT','emissive'); nrm=bake(pm,'NORMAL','normal','Non-Color')
dalb=bake(dm,'DIFFUSE','albedo_damaged'); demi=bake(dm,'EMIT','emissive_damaged')
# multiply AO into albedo (numpy)
import numpy as np
for a in (alb,dalb):
    A=np.array(a.pixels[:]).reshape(-1,4); O=np.array(ao.pixels[:]).reshape(-1,4); A[:,:3]*=(.35+.65*O[:,:3]); a.pixels[:]=A.ravel(); a.save()
# ---------- game material
gm=bpy.data.materials.new(KEY); gm.use_nodes=True; N=gm.node_tree.nodes; L=gm.node_tree.links; b=N['Principled BSDF']
def tn(img,cs='sRGB'): t=N.new('ShaderNodeTexImage'); t.image=img; img.colorspace_settings.name=cs; return t
L.new(tn(alb).outputs[0],b.inputs['Base Color']); L.new(tn(emi).outputs[0],b.inputs['Emission Color']); b.inputs['Emission Strength'].default_value=1.0
nm=N.new('ShaderNodeNormalMap'); L.new(tn(nrm,'Non-Color').outputs[0],nm.inputs['Color']); L.new(nm.outputs[0],b.inputs['Normal']); b.inputs['Roughness'].default_value=.85
ob.data.materials.clear(); ob.data.materials.append(gm)
# ---------- armature + automatic weights
arm=bpy.data.armatures.new('rig'); ao_=bpy.data.objects.new(KEY+'_rig',arm); S.collection.objects.link(ao_)
bpy.context.view_layer.objects.active=ao_; bpy.ops.object.mode_set(mode='EDIT')
EB={}
r=arm.edit_bones.new('root'); r.head=(0,0,0); r.tail=(0,0,.15*H); EB['root']=r
for k in names:
    p=J[k][4]
    b_=arm.edit_bones.new(k); hpos=Vector(J[p][:3]) if p not in(None,'root') else Vector((0,0,J[k][2]*.85))
    b_.head=hpos; b_.tail=Vector(J[k][:3]) if (Vector(J[k][:3])-hpos).length>1e-3 else hpos+Vector((0,0,.05*H)); EB[k]=b_
for k in names:
    p=J[k][4]; EB[k].parent=EB[p] if p in EB else EB['root']; EB[k].use_connect=False
bpy.ops.object.mode_set(mode='OBJECT')
ob.select_set(True); ao_.select_set(True); bpy.context.view_layer.objects.active=ao_
bpy.ops.object.parent_set(type='ARMATURE_AUTO')
# ---------- animations
ao_.animation_data_create(); PB=ao_.pose.bones
for pb in PB: pb.rotation_mode='XYZ'
def clip(name,frames,fn):
    act=bpy.data.actions.new(name); act.use_fake_user=True; ao_.animation_data.action=act
    for f in frames:
        for pb in PB: pb.rotation_euler=(0,0,0); pb.location=(0,0,0)
        fn(f)
        for pb in PB: pb.keyframe_insert('rotation_euler',frame=f); pb.keyframe_insert('location',frame=f)
    return act
def g(n): return PB[n] if n in PB else None
def setr(n,x=0,y=0,z=0):
    b_=g(n)
    if b_: b_.rotation_euler=(x,y,z)
s=math.sin; P=math.pi
quadr=SPEC['kind']=='quad'
def idle(f):
    t=f/48*2*P; setr('spine',.05*s(t)); setr('chest',.04*s(t+.5)); setr('head',.08*s(t+1),0,.1*s(t*.5)); setr('upperarm_l',.06*s(t)); setr('upperarm_r',-.06*s(t)); g('pelvis').location=(0,.01*H*s(2*t),0)
    if quadr: setr('tail1',0,0,.3*s(t)); setr('tail2',0,0,.4*s(t+1)); setr('jaw',.1+.1*s(2*t))
def walk(f):
    t=f/24*2*P; a=.5 if not quadr else .45
    setr('thigh_l',a*s(t)); setr('thigh_r',-a*s(t)); setr('shin_l',-.4*max(0,s(t+1.5))); setr('shin_r',-.4*max(0,-s(t+1.5)))
    setr('upperarm_l',-a*.8*s(t)); setr('upperarm_r',a*.8*s(t)); setr('forearm_l',.3*max(0,s(t))); setr('forearm_r',.3*max(0,-s(t)))
    setr('spine',0,.05*s(t),.06*s(t)); g('pelvis').location=(0,.02*H*abs(s(t)),0)
    if quadr: setr('tail1',0,0,.4*s(t))
def attack(f):
    t=f/30; k=min(1,t/.5); hit=max(0,(t-.5)/.2); e=min(1,hit)*(1 if t<.85 else max(0,(1-t)/.15))
    w=k*(1-e)
    if quadr: setr('chest',-.4*w+.3*e); setr('neck',-.4*w+.6*e); setr('jaw',.7*e); g('pelvis').location=(0,0,-.1*H*e*0)
    else: setr('upperarm_r',-2.4*w+.6*e); setr('forearm_r',-.8*w); setr('chest',.2*w-.35*e,0,.4*w-.3*e); setr('spine',.1*w-.2*e)
    if SPEC.get('staff'): setr('upperarm_l',-1.2*w-.2*e)
def hitc(f):
    t=f/18; e=s(min(1,t)*P); setr('chest',.35*e); setr('head',.4*e); setr('spine',.15*e); setr('upperarm_l',.4*e); setr('upperarm_r',.4*e)
def death(f):
    t=min(1,f/40); e=t*t; g('root').rotation_euler=(-1.5*e if not quadr else 0,0,0 if not quadr else 0); setr('root',(-1.5 if not quadr else 0)*e,(1.5 if quadr else 0)*e,0)
    setr('spine',.3*t); setr('head',.5*t); setr('thigh_l',-.4*t); setr('upperarm_l',-1.0*t); setr('upperarm_r',-.8*t)
A=[clip('idle',range(0,49,6),idle),clip('walk',range(0,25,3),walk),clip('attack',[0,8,15,18,21,26,30],attack),clip('hit',[0,4,9,18],hitc),clip('death',range(0,41,5),death)]
# push to NLA so exporter takes them all
for a in A:
    tr=ao_.animation_data.nla_tracks.new(); tr.name=a.name; tr.strips.new(a.name,0,a); tr.mute=True
ao_.animation_data.action=None
# ---------- export
bpy.ops.object.select_all(action='DESELECT'); ob.select_set(True); ao_.select_set(True)
glb=f'{OUT}/{KEY}.glb'
bpy.ops.export_scene.gltf(filepath=glb,use_selection=True,export_format='GLB',export_draco_mesh_compression_enable=True,export_draco_mesh_compression_level=7,
    export_animations=True,export_animation_mode='NLA_TRACKS',export_image_format='WEBP',export_image_quality=80,export_yup=True)
# damaged textures as webp
for im in (dalb,demi):
    im.filepath_raw=f'{OUT}/{im.name}.webp'; im.file_format='WEBP'; S.render.image_settings.quality=80; im.save()
# ---------- moody render (Eevee, three-point + fog), pose: attack windup frame
bpy.context.view_layer.objects.active=ao_; ao_.animation_data.action=A[0]; S.frame_set(12)
S.render.engine='BLENDER_EEVEE_NEXT'; S.render.resolution_x=720; S.render.resolution_y=900; S.eevee.taa_render_samples=48
try: S.eevee.use_bloom=True
except: pass
w=bpy.data.worlds.new('w'); S.world=w; w.use_nodes=True; w.node_tree.nodes['Background'].inputs[0].default_value=(.012,.010,.012,1)
vol=w.node_tree.nodes.new('ShaderNodeVolumePrincipled'); vol.inputs['Density'].default_value=.006; vol.inputs['Color'].default_value=(.5,.45,.45,1)
w.node_tree.links.new(vol.outputs[0],w.node_tree.nodes['World Output'].inputs['Volume'])
bpy.ops.mesh.primitive_circle_add(vertices=48,radius=4*H,fill_type='NGON'); fl=bpy.context.object
fm=bpy.data.materials.new('floor'); fm.use_nodes=True; fb=fm.node_tree.nodes['Principled BSDF']; fb.inputs['Base Color'].default_value=(.05,.045,.04,1); fb.inputs['Roughness'].default_value=.9; fl.data.materials.append(fm)
def light(t,e,loc,col,size=1):
    l=bpy.data.lights.new(t,'AREA'); l.energy=e*H*H; l.color=col; l.size=size*H; o=bpy.data.objects.new(t,l); S.collection.objects.link(o); o.location=loc
    o.rotation_mode='QUATERNION'; o.rotation_quaternion=(Vector((0,0,.5*H))-Vector(loc)).to_track_quat('-Z','Y'); return o
light('key',60,(1.6*H,-1.8*H,1.8*H),(1,.82,.62)); light('fill',10,(-2*H,-1.2*H,.9*H),(.45,.55,.8)); light('rim',120,(-.6*H,1.8*H,1.6*H),(1,.45,.15),.6)
cam=bpy.data.cameras.new('c'); cam.lens=50; co=bpy.data.objects.new('cam',cam); S.collection.objects.link(co); S.camera=co
co.location=(1.25*H,-2.6*H,.75*H); co.rotation_mode='QUATERNION'; co.rotation_quaternion=(Vector((0,0,.47*H))-co.location).to_track_quat('-Z','Y')
S.view_settings.view_transform='AgX'; S.view_settings.look='AgX - Punchy'
S.render.filepath=f'{OUT}/thumb.png'; bpy.ops.render.render(write_still=True)
json.dump({'tris':sum(len(p.vertices)-2 for p in ob.data.polygons),'height_m':round(ob.dimensions.z,2),'name':SPEC['name']},open(f'{OUT}/info.json','w'))
