# v65 raven: pose application, camera views, camera-relative lights, Cycles passes. Imported inside Blender.
import bpy, math, os, numpy as np
from mathutils import Vector, Euler
D=bpy.data; R=math.radians
PRIM_A=[74,65,56,47,38,29,21,14,7,1]; SEC_A=[86+1.6*i for i in range(10)]; TERT_A=[103,108,113]
VIEWS={'side':(22,102),'34':(15,45),'34s':(15,62),'front':(15,0),'back':(15,180),'below':None}   # (elev, yaw from bird-forward toward its left)
ELEV=15
def ss01(x): x=min(1.,max(0.,x)); return x*x*(3-2*x)
def _rot(pb,x=0,y=0,z=0): pb.rotation_euler=(R(x),R(y),R(z))
SH_IN=float(os.environ.get('RAVEN_SH_IN',.032))   # v65e: perched (slim) folded wings sit this much closer to the body midline (follows the slimmed body)
GLOSS_OBJ=('raven_wing.L','raven_wing.R','raven_tail')   # v65f: object attr 'slim' drives the perched-only flight-feather gloss damping
def slim_objs():
    return [o for o in D.objects if o.type=='MESH' and o.data.shape_keys and 'slim' in o.data.shape_keys.key_blocks]
FOLD_OBJ=('raven_lesser','raven_wingarm','raven_wing','raven_shoulder','raven_wingcov')
def apply_pose(P,arm=None):
    A=arm or D.objects['raven_rig']; pb=A.pose.bones; g=P.get
    _rot(pb['body'],*P['body']); pb['body'].location=(-g('by',0),g('bx',0)*1.0,g('bz',0))
    _rot(pb['neck'],P['neck'][0],0,P['neck'][1]); _rot(pb['head'],*P['head']); _rot(pb['jaw'],-g('jaw',0))
    fl=g('hackle',0)
    for i in range(13): _rot(pb[f'hk{i}'],38*fl*(0.7+0.3*((i*5)%3)/2), 0, 0)
    tp,tt,ty,ts=P['tail']
    if TAIL_LIFT:   # v65i: perched tail lift (per view, slim-weighted: perched 1, eased through takeoff/land, flight 0). The tail's world raise
        # (tail pitch - body pitch) is held at rest+TAIL_LIFT with only TAIL_K of the clip's own swing, so caw/hop/ruffle never swing it
        # through edge-on (flat 'shelf') or up out of sight behind the rump
        import raven_clips as _RC
        r0=6.-_RC.BP; dev=(tp-P['body'][0])-r0; tgt=r0+TAIL_LIFT+TAIL_K*dev+P['body'][0]; tp=tp+g('slim',0)*(tgt-tp)
    _rot(pb['tail'],tp,tt,ty)
    for i in range(12): k=i-5.5; _rot(pb[f'r{i}'],0,0,-(ts-.5)*k*4.6)
    for S,s in (('L',1),('R',-1)):
        w=P['wing'+S]; wg=w.get
        _rot(pb['sh.'+S],w['flap'],s*wg('twist',0),s*w['sweep']); _rot(pb['fa.'+S],wg('el_bend',0),s*wg('fa_twist',0),-s*w['elbow'])
        _rot(pb['hd.'+S],wg('hd_bend',0),s*wg('hd_twist',0),s*w['wrist'])
        fan=w['fan']; fold=wg('fold',0); fl=wg('flutter',[0]*10)
        for i in range(10):
            close=(1.5+.45*(9-i))-PRIM_A[i]
            _rot(pb[f'p{i+1}.{S}'],wg('curl',0)*(.25+.085*i)+fl[i]*(.4+.07*i), s*wg('ftwist',0)*(.4+.07*i), s*close*(1-fan))
        for i in range(10): _rot(pb[f's{i+1}.{S}'],wg('sec_curl',0), s*wg('ftwist',0)*.25, s*fold*(176-SEC_A[i]-1.2*i))
        for i in range(3): _rot(pb[f't{i+1}.{S}'],0,0,-s*fold*(TERT_A[i]-28+6*i))
        for o in (D.objects.get(f'{b}.{S}') for b in FOLD_OBJ):   # v65c fold shape keys
            if o and o.data.shape_keys: o.data.shape_keys.key_blocks['fold'].value=fold if not o.name.startswith('raven_wingcov') else ss01((fold-.75)/.25)   # v65d edge coverts vanish as soon as the wing lifts
    for S in 'LR':   # v65g: hop-only scalloped upper-covert rows ('hopcov' shape key on the wing; 0 in every other clip)
        o=D.objects.get('raven_wing.'+S)
        if o and o.data.shape_keys and 'hopcov' in o.data.shape_keys.key_blocks: o.data.shape_keys.key_blocks['hopcov'].value=P['wing'+S].get('hopcov',0.)
    sl=g('slim',0.)
    for o in slim_objs(): o.data.shape_keys.key_blocks['slim'].value=sl   # v65e perched body shape key
    for n in GLOSS_OBJ:
        o=D.objects.get(n)
        if o: o['slim']=sl*(min(1.,max(0.,(P['wing'+n[-1]].get('fold',0)-.6)/.4)) if n.startswith('raven_wing.') else 1.)   # wings: only while folded (hop/takeoff keep their gloss as they open)
    for S,s in (('L',1),('R',-1)):
        b=pb['sh.'+S].bone; pb['sh.'+S].location=b.matrix_local.to_3x3().inverted()@Vector((0,-s*SH_IN*sl*P['wing'+S].get('fold',0),0))
    for S,s in (('L',1),('R',-1)):
        L=P['leg'+S]; _rot(pb['tib.'+S],L['tib']); _rot(pb['tar.'+S],L['tar']); _rot(pb['foot.'+S],L['foot'])
        for c in pb['tar.'+S].constraints: c.influence=L['ik']
        for c in pb['foot.'+S].constraints: c.influence=L['ik']
        D.objects['ik.'+S].location=(L.get('fx',.02),s*.034,L.get('gz',-.115))
    bpy.context.view_layer.update()
def keyframe(f,arm=None):
    A=arm or D.objects['raven_rig']
    for b in A.pose.bones:
        b.keyframe_insert('rotation_euler',frame=f); b.keyframe_insert('location',frame=f)
        for c in b.constraints: c.keyframe_insert('influence',frame=f)
    for S in 'LR':
        D.objects['ik.'+S].keyframe_insert('location',frame=f)
        for o in (D.objects.get(f'{b}.{S}') for b in FOLD_OBJ):
            if o and o.data.shape_keys: o.data.shape_keys.key_blocks['fold'].keyframe_insert('value',frame=f)
    for o in slim_objs(): o.data.shape_keys.key_blocks['slim'].keyframe_insert('value',frame=f)
    for S in 'LR':
        o=D.objects.get('raven_wing.'+S)
        if o and o.data.shape_keys and 'hopcov' in o.data.shape_keys.key_blocks: o.data.shape_keys.key_blocks['hopcov'].keyframe_insert('value',frame=f)
    for n in GLOSS_OBJ:
        o=D.objects.get(n)
        if o and 'slim' in o: o.keyframe_insert('["slim"]',frame=f)
# v65h: perched clips are rendered from a LEVEL camera (elev 0) in side/34/front/back. From an elevated ortho camera the 48deg-pitched
# perched body is foreshortened in front (screen-up leans toward the bird) and stretched in back, so the same bird read 0.31 m (front)
# vs 0.53 m (back) at one cell_m; at elev 0 screen-up == world-up and the body+head height is identical in every view (mask-measured).
# takeoff/land ease the elevation between the perched and the flight value so the perch hand-off frames still match exactly.
PERCH_ELEV={v:float(os.environ.get('RAVEN_PERCH_ELEV_'+v.upper(),os.environ.get('RAVEN_PERCH_ELEV',0.))) for v in ('side','34','34s','front','back')}
TAIL_LIFT=float(os.environ.get('RAVEN_TAIL_LIFT',0.))
# v65i: per-view perched tail lift (deg, tail bone pitch x pose 'slim'): seen from behind the folded tail hangs over the branch and hides the
# toes at a level camera; lifting it only in the back view (where it is foreshortened toward the camera) opens a toe/branch-grip gap
TAIL_K=float(os.environ.get('RAVEN_TAIL_K',.3))
TAIL_LIFT_V={}   # v65i: hook OFF by default (back perched tail lift 33 deg + TAIL_K .3 gave a 3.5-6 px toe gap but read as a jagged flat fan and raised back caw/hop flicker -> not shipped). Test with RAVEN_TAIL_LIFT_V=back:33
for _t in os.environ.get('RAVEN_TAIL_LIFT_V','').split(','):
    if _t: _v,_l=_t.split(':'); TAIL_LIFT_V[_v]=float(_l)
def cam_basis(view,elev=None):
    if view=='below': F=Vector((0,0,-1)); U=Vector((1,0,0))
    else:
        e,y=R(VIEWS[view][0] if elev is None else elev),R(VIEWS[view][1]); F=Vector((math.cos(e)*math.cos(y),math.cos(e)*math.sin(y),math.sin(e))); U=Vector((0,0,1))
        U=(U-F*F.dot(U)).normalized()
    Rt=U.cross(F).normalized(); return F,U,Rt   # F: origin->camera, U up, Rt screen right
RIMW={'back':.1}; KEY={'back':2.4}
# v65h night readability: stronger, slightly bluer rim (body rim + wing rim) -> blue-black sheen on the silhouette edges
RIM_E=float(os.environ.get('RAVEN_RIM',2.6)); RIMW_GAIN=float(os.environ.get('RAVEN_RIMW_GAIN',1.)); RIM_COL=tuple(float(x) for x in os.environ.get('RAVEN_RIM_COL','.62,.72,1.').split(','))
BOUNCE=float(os.environ.get('RAVEN_BOUNCE',2.0))
def setup(res=384,samples=48,ortho=1.24):
    sc=bpy.context.scene; sc.render.engine='CYCLES'; sc.cycles.device='CPU'; sc.cycles.samples=samples
    sc.cycles.use_denoising=True; sc.cycles.denoiser='OPENIMAGEDENOISE'; sc.cycles.seed=7; sc.cycles.use_animated_seed=False
    sc.cycles.max_bounces=4; sc.cycles.transparent_max_bounces=8; sc.render.film_transparent=True
    sc.render.resolution_x=sc.render.resolution_y=res; sc.render.resolution_percentage=100
    sc.view_settings.view_transform='Standard'; sc.view_settings.look='None'
    w=D.worlds.get('w') or D.worlds.new('w'); sc.world=w; w.use_nodes=True; bg=w.node_tree.nodes['Background']; bg.inputs[0].default_value=(.006,.007,.010,1); bg.inputs[1].default_value=1.0
    if 'cam' not in D.objects:
        c=D.cameras.new('cam'); c.type='ORTHO'; o=D.objects.new('cam',c); sc.collection.objects.link(o); sc.camera=o
        for n,e,col in (('key',3.2,(.93,.95,1.)),('fill',.9,(.55,.62,.92)),('rim',2.6,(.62,.72,1.)),('ember',0.,(1.,.5,.3))):
            d=D.lights.new(n,'SUN'); d.energy=e; d.color=col; d.angle=R(8); lo=D.objects.new(n,d); sc.collection.objects.link(lo)
        # light linking: the strong rim skips the flight feathers (grazing sun on flat cards read as silver blocks);
        # a weaker rim 'rimw' from the same direction lights only wings + tail
        d=D.lights.new('rimw','SUN'); d.energy=.7; d.color=(.62,.72,1.); d.angle=R(8); lo=D.objects.new('rimw',d); sc.collection.objects.link(lo)
        cb=D.collections.new('rim_body'); cw=D.collections.new('rim_wing')
        for o in D.objects:
            if o.type=='MESH': (cw if o.name.startswith(('raven_wing.','raven_tail')) else cb).objects.link(o)
        D.objects['rim'].light_linking.receiver_collection=cb; D.objects['rimw'].light_linking.receiver_collection=cw
    if 'bounce' not in D.objects:   # v65b: soft cool ground/sky bounce from below-front - wing undersides (bank_right, below) stay readable without pack-time gain
        d=D.lights.new('bounce','SUN'); d.energy=BOUNCE; d.color=(.55,.62,.85); d.angle=R(30); lo=D.objects.new('bounce',d); sc.collection.objects.link(lo)
    D.objects['cam'].data.ortho_scale=ortho
    vl=sc.view_layers[0]; vl.use_pass_normal=True; vl.use_pass_emit=True
    sc.use_nodes=True; nt=sc.node_tree; nt.nodes.clear(); rl=nt.nodes.new('CompositorNodeRLayers'); fo=nt.nodes.new('CompositorNodeOutputFile')
    fo.format.file_format='OPEN_EXR'; fo.format.color_depth='32'; fo.file_slots.clear()
    for n in ('Image','Normal','Emit'): fo.file_slots.new(n); nt.links.new(rl.outputs[n],fo.inputs[n])
    crown_gloss_setup()
    return fo
# v65h: perched-only crown gloss damping. Seen from a level camera (perched clips) the crown/nape highlight slides across a few
# 64 px pixels while the head turns (flicker64 back .041 -> .052). Only where the 'head' vertex-group weight is > 0 (raven_body +
# head contour cards; read by an Attribute node) and only while crown_d > 0: roughness +CR_R*d, specular x(1-CR_S*d), coat x(1-CR_C*d).
# crown_d is a Value node set per frame by raven_render (perched 1, takeoff/land eased with the camera elevation, flight 0 = exact v65g shading).
CROWN_D=float(os.environ.get('RAVEN_CROWN_D',0.))
CR_R,CR_S,CR_C=[float(x) for x in os.environ.get('RAVEN_CROWN','.45,.75,.9').split(',')]
# material=weight spec ('group*k+group2*k' = vertex-group weights, '@k' = constant, e.g. the flight feathers crossed over the tail)
CROWN_SPEC=os.environ.get('RAVEN_CROWN_SPEC','raven_body=head+neck*.5;raven_coatm=head+neck*.5')
def _crown_mats(): return [tuple(x.split('=',1)) for x in CROWN_SPEC.split(';') if x]
def crown_gloss_setup():
    for mn,spec in _crown_mats():
        m=D.materials.get(mn)
        if m is None or 'crown_d' in m.node_tree.nodes: continue
        nt=m.node_tree; N=nt.nodes; L=nt.links; b=N['Principled BSDF']
        vd=N.new('ShaderNodeValue'); vd.name='crown_d'; vd.outputs[0].default_value=0.
        w=None
        for g in spec.split('+'):
            if g.startswith('@'): t=N.new('ShaderNodeValue'); t.outputs[0].default_value=float(g[1:])
            else:
                gn,_,k=g.partition('*'); at=N.new('ShaderNodeAttribute'); at.attribute_type='GEOMETRY'; at.attribute_name=gn
                t=N.new('ShaderNodeMath'); t.operation='MULTIPLY'; L.new(at.outputs['Fac'],t.inputs[0]); t.inputs[1].default_value=float(k or 1)
            if w is None: w=t
            else: a2=N.new('ShaderNodeMath'); a2.operation='ADD'; L.new(w.outputs[0],a2.inputs[0]); L.new(t.outputs[0],a2.inputs[1]); w=a2
        f=N.new('ShaderNodeMath'); f.operation='MULTIPLY'; f.use_clamp=True; L.new(w.outputs[0],f.inputs[0]); L.new(vd.outputs[0],f.inputs[1])
        for inp,k,add in (('Roughness',CR_R,True),('Specular IOR Level',CR_S,False),('Coat Weight',CR_C,False)):
            si=b.inputs[inp]; src=si.links[0].from_socket if si.is_linked else None; v0=si.default_value
            if add:
                mth=N.new('ShaderNodeMath'); mth.operation='MULTIPLY_ADD'; L.new(f.outputs[0],mth.inputs[0]); mth.inputs[1].default_value=k
                if src is not None: L.new(src,mth.inputs[2])
                else: mth.inputs[2].default_value=v0
            else:
                g1=N.new('ShaderNodeMath'); g1.operation='MULTIPLY_ADD'; L.new(f.outputs[0],g1.inputs[0]); g1.inputs[1].default_value=-k; g1.inputs[2].default_value=1.
                mth=N.new('ShaderNodeMath'); mth.operation='MULTIPLY'; L.new(g1.outputs[0],mth.inputs[1])
                if src is not None: L.new(src,mth.inputs[0])
                else: mth.inputs[0].default_value=v0
            L.new(mth.outputs[0],si)
def set_crown(d):
    for mn,_ in _crown_mats():
        m=D.materials.get(mn)
        if m is not None and 'crown_d' in m.node_tree.nodes: m.node_tree.nodes['crown_d'].outputs[0].default_value=d
LIGHT_ROLL_K=-1.5   # v65c: banked clips - the light rig rolls about the bird's forward axis by K x the clip's bank (empirical, measured)
BANK_GAIN={'back':2.2,'below':2.4}   # v65d: banked clips seen from behind/below show the wings edge-on/away from the rig -> whole light rig x gain (light energy, not pack exposure)
_E0={}
def set_view(view,target=(0,0,0),roll=0.,elev=None):
    # target = world point at the cell centre (v65b: perched clips use their own tighter framing)
    F,U,Rt=cam_basis(view,elev); o=D.objects['cam']; o.location=Vector(target)+F*5.
    o.rotation_euler=(-F).to_track_quat('-Z','Y').to_euler() if view!='below' else Euler((math.pi,0,-math.pi/2))
    if view=='below':   # camera looks +Z, screen-up = +X (bird head up), screen-right = +Y
        from mathutils import Matrix
        M=Matrix((Rt,U,F)).transposed(); o.rotation_euler=M.to_euler()
    # v65b: the wing rim comes from beyond the bird; seen from the back it mirrors straight off the banked wing planes (silver wings) -> almost off there
    D.objects['rimw'].data.energy=RIMW.get(view,.7)*RIMW_GAIN; D.objects['rim'].data.energy=RIM_E
    D.objects['rim'].data.color=RIM_COL; D.objects['rimw'].data.color=RIM_COL; D.objects['key'].data.energy=KEY.get(view,3.2)   # back: broad mantle faces the key -> a bit less
    for n,p in (('key',.45*Rt+.7*U+.55*F),('fill',-.65*Rt+.05*U+.75*F),('rim',-.35*Rt+.55*U-.75*F),('rimw',-.35*Rt+.55*U-.75*F),('ember',.75*Rt-.25*U-.6*F),('bounce',-.2*Rt-.8*U+.55*F)):
        if roll:
            from mathutils import Matrix
            p=Matrix.Rotation(R(LIGHT_ROLL_K*roll),3,'X')@p
        D.objects[n].rotation_euler=p.normalized().to_track_quat('Z','Y').to_euler()
    g=BANK_GAIN.get(view,1.) if roll else 1.
    for n in ('key','fill','rim','rimw','ember','bounce'):
        e=D.objects[n].data
        if n in ('key','rimw','rim'): _E0[n]=e.energy          # just set above from KEY/RIMW
        else: _E0.setdefault(n,e.energy)
        e.energy=_E0[n]*g
    return F,U,Rt
def project(view,p,res,ortho,target=(0,0,0),elev=None):
    F,U,Rt=cam_basis(view,elev); p=Vector(p)-Vector(target); s=res/ortho; return [res/2+p.dot(Rt)*s, res/2-p.dot(U)*s]
def _load(p):
    im=D.images.load(p); w,h=im.size; a=np.array(im.pixels[:],dtype=np.float32).reshape(h,w,4)[::-1]; D.images.remove(im); return a
def render_to(fo,tmp,outnpz,view,elev=None):
    sc=bpy.context.scene; f=sc.frame_current; fo.base_path=tmp; bpy.ops.render.render(write_still=False)
    I=_load(f'{tmp}/Image{f:04d}.exr'); N=_load(f'{tmp}/Normal{f:04d}.exr'); E=_load(f'{tmp}/Emit{f:04d}.exr')
    for g in ('Image','Normal','Emit'): os.remove(f'{tmp}/{g}{f:04d}.exr')
    F,U,Rt=cam_basis(view,elev); M=np.array([Rt,U,F],np.float32).T   # world normal -> camera (x right,y up,z to cam)
    n=N[...,:3]@M; np.savez_compressed(outnpz,img=I.astype(np.float16),nrm=n.astype(np.float16),emi=E[...,:3].astype(np.float16))
