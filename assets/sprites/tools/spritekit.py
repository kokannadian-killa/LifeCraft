# Blender-side kit for pre-rendered 2.5D sprites (Diablo-2 style): model + keyframes -> per-frame Cycles renders ->
# albedo (lit, RGBA), camera-space normal, emission -> packed atlas PNGs + frames.json. Run inside blender -b.
import bpy, math, json, os, numpy as np
from mathutils import Vector, Euler
def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s=bpy.context.scene; s.render.engine='CYCLES'; s.cycles.device='CPU'; s.cycles.samples=int(os.environ.get('SK_SAMPLES',16))
    s.cycles.use_denoising=False; s.render.film_transparent=True; s.render.fps=12
    s.cycles.max_bounces=3; s.cycles.diffuse_bounces=2; s.cycles.glossy_bounces=2; s.cycles.transparent_max_bounces=4
    s.view_settings.view_transform='AgX'; s.view_settings.look='AgX - Medium High Contrast'
    w=bpy.data.worlds.new('w'); s.world=w; w.use_nodes=True; bg=w.node_tree.nodes['Background']; bg.inputs[0].default_value=(.05,.06,.08,1); bg.inputs[1].default_value=1.0
    return s
def mat(name,col,rough=.6,metal=0.,emit=None,es=0.,coat=0.,noise=0.,noise_scale=8.,col2=None):
    m=bpy.data.materials.new(name); m.use_nodes=True; nt=m.node_tree; b=nt.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value=(*col,1); b.inputs['Roughness'].default_value=rough; b.inputs['Metallic'].default_value=metal
    if coat: b.inputs['Coat Weight'].default_value=coat
    if emit: b.inputs['Emission Color'].default_value=(*emit,1); b.inputs['Emission Strength'].default_value=es
    if noise:   # painterly variation / grain
        n=nt.nodes.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value=noise_scale; n.inputs['Detail'].default_value=6
        r=nt.nodes.new('ShaderNodeValToRGB'); r.color_ramp.elements[0].color=(*[c*(1-noise) for c in col],1); r.color_ramp.elements[1].color=(*(col2 or [min(1,c*(1+noise)) for c in col]),1)
        nt.links.new(n.outputs['Fac'],r.inputs[0]); nt.links.new(r.outputs[0],b.inputs['Base Color'])
    return m
def obj_mat(o,m): o.data.materials.clear(); o.data.materials.append(m); return o
def smooth(o,sub=0):
    for p in o.data.polygons: p.use_smooth=True
    if sub: md=o.modifiers.new('s','SUBSURF'); md.levels=md.render_levels=sub
    return o
def key(o,path,f,v,idx=-1):
    setattr(o,path,v) if not isinstance(v,(int,float)) or idx<0 else None
    if idx>=0: getattr(o,path)[idx]=v
    o.keyframe_insert(path,frame=f,index=idx)
def lights(key_e=3.5,fill_e=1.2,rim_e=2.5,warm=(1,.82,.62),cool=(.62,.72,1)):
    def L(n,t,e,c,rot,size=2):
        d=bpy.data.lights.new(n,t); d.energy=e; d.color=c
        if t=='AREA': d.size=size
        o=bpy.data.objects.new(n,d); o.rotation_euler=Euler([math.radians(a) for a in rot]); bpy.context.scene.collection.objects.link(o); return o
    L('key','SUN',key_e,warm,(50,0,-35)); L('fill','SUN',fill_e,cool,(60,0,140)); L('rim','SUN',rim_e,cool,(110,0,180))
def camera(target=(0,0,.5),ortho=2.0,elev=35,yaw=45,dist=12):
    c=bpy.data.cameras.new('cam'); c.type='ORTHO'; c.ortho_scale=ortho; o=bpy.data.objects.new('cam',c); bpy.context.scene.collection.objects.link(o)
    e,y=math.radians(elev),math.radians(yaw); t=Vector(target)
    o.location=t+Vector((math.sin(y)*math.cos(e),-math.cos(y)*math.cos(e),math.sin(e)))*dist
    o.rotation_euler=(t-o.location).to_track_quat('-Z','Y').to_euler(); bpy.context.scene.camera=o; return o
def setup_passes(tmp):
    s=bpy.context.scene; vl=s.view_layers[0]; vl.use_pass_normal=True; vl.use_pass_emit=True
    s.use_nodes=True; nt=s.node_tree; nt.nodes.clear(); rl=nt.nodes.new('CompositorNodeRLayers')
    fo=nt.nodes.new('CompositorNodeOutputFile'); fo.base_path=tmp; fo.format.file_format='OPEN_EXR'; fo.format.color_depth='16'
    fo.file_slots.clear()
    for n in ('Image','Normal','Emit'): fo.file_slots.new(n)
    nt.links.new(rl.outputs['Image'],fo.inputs['Image']); nt.links.new(rl.outputs['Normal'],fo.inputs['Normal']); nt.links.new(rl.outputs['Emit'],fo.inputs['Emit'])
    return fo
def _load(p):
    im=bpy.data.images.load(p); w,h=im.size; a=np.array(im.pixels[:],dtype=np.float32).reshape(h,w,4)[::-1]; bpy.data.images.remove(im); return a
def _save_png(arr,p):
    h,w=arr.shape[:2]; im=bpy.data.images.new('o',w,h,alpha=True,float_buffer=False); im.colorspace_settings.name='sRGB' if 'albedo' in p or 'emissive' in p else 'Non-Color'
    im.pixels.foreach_set(np.ascontiguousarray(arr[::-1]).ravel().astype(np.float32)); im.filepath_raw=p; im.file_format='PNG'; im.save(); bpy.data.images.remove(im)
def lin2srgb(c): c=np.clip(c,0,1); return np.where(c<=.0031308,c*12.92,1.055*np.power(c,1/2.4)-.055)
def render_clips(clips,out,cell=128,cols=8,extra=None,tmp='/tmp/sk'):
    """clips: [(name,f0,f1,loop,fps)] inclusive frame ranges on the scene timeline. Writes out/_png/atlas_*.png + frames.json"""
    s=bpy.context.scene; s.render.resolution_x=s.render.resolution_y=cell; s.render.resolution_percentage=100
    os.makedirs(out+'/_png',exist_ok=True); os.makedirs(tmp,exist_ok=True); fo=setup_passes(tmp)
    cam=s.camera; R=np.array(cam.matrix_world.to_3x3())   # world->camera: R^T
    tiles=[]; meta={'clips':{}}
    for (name,f0,f1,loop,fps) in clips:
        meta['clips'][name]={'start':len(tiles),'count':f1-f0+1,'fps':fps,'loop':loop}
        for f in range(f0,f1+1):
            s.frame_set(f); bpy.ops.render.render(write_still=False)
            I=_load(f'{tmp}/Image{f:04d}.exr'); N=_load(f'{tmp}/Normal{f:04d}.exr'); E=_load(f'{tmp}/Emit{f:04d}.exr')
            for g in ('Image','Normal','Emit'): os.remove(f'{tmp}/{g}{f:04d}.exr')
            A=I[...,3:4]; alb=np.dstack([lin2srgb(I[...,:3]/np.maximum(A,1e-4)) ,A])   # un-premultiply then display (AgX bake is approximated by sRGB)
            n=N[...,:3]@R; n/=np.maximum(np.linalg.norm(n,axis=2,keepdims=True),1e-6)
            nrm=np.dstack([n*.5+.5,A]); nrm[A[...,0]<.01,:3]=(.5,.5,1)
            emi=np.dstack([lin2srgb(E[...,:3]*.6),np.clip(E[...,:3].max(2,keepdims=True)*2,0,1)])
            tiles.append((alb,nrm,emi))
    rows=math.ceil(len(tiles)/cols)
    for j,nm in enumerate(('albedo','normal','emissive')):
        at=np.zeros((rows*cell,cols*cell,4),np.float32)
        for i,t in enumerate(tiles): r,c=divmod(i,cols); at[r*cell:(r+1)*cell,c*cell:(c+1)*cell]=t[j]
        _save_png(at,f'{out}/_png/atlas_{nm}.png')
    meta.update(cell=[cell,cell],cols=cols,rows=rows,atlas=[cols*cell,rows*cell],pivot_px=[cell/2,cell*.86],
                maps={'albedo':'atlas_albedo.webp','normal':'atlas_normal.webp','emissive':'atlas_emissive.webp'},
                notes='pre-rendered (Blender Cycles), camera elev 35deg yaw 45deg ortho; normal = camera space (+X right,+Y up,+Z to camera); mirror x for the opposite side')
    if extra: meta.update(extra)
    json.dump(meta,open(f'{out}/frames.json','w'),indent=1); return meta
