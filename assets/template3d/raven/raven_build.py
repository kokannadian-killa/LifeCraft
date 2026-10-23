# v65 Common raven (Corvus corax) - procedural sculpt + armature rig.  ArtBot template.
# blender -b -P raven_build.py -- out.blend
# World: bird faces +X, up +Z, left wing +Y. Body centre at origin (root pivot).
import bpy, bmesh, math, sys, os
from mathutils import Vector, Matrix
D=bpy.data
def smoothstep(a,b,x):
    t=min(1,max(0,(x-a)/(b-a))); return t*t*(3-2*t)
bpy.ops.wm.read_factory_settings(use_empty=True)
sc=bpy.context.scene

# ---------------------------------------------------------------- materials
def principled(name,base,rough=.4,film=0.,film_ior=1.5,coat=0.,sheen=0.,sheen_tint=(.4,.5,.9),emit=None,es=0.,spec=.5):
    m=D.materials.new(name); m.use_nodes=True; nt=m.node_tree; b=nt.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value=(*base,1); b.inputs['Roughness'].default_value=rough
    b.inputs['Specular IOR Level'].default_value=spec
    if film:   # raven iridescence: specular tint shifts blue-green (facing) -> violet (grazing); thin-film node gave orange leaks in shadow
        N=nt.nodes; lw=N.new('ShaderNodeLayerWeight'); lw.inputs['Blend'].default_value=.45
        cr=N.new('ShaderNodeValToRGB'); e=cr.color_ramp.elements; e[0].position=.0; e[0].color=(.20,.40,1.,1); e[1].position=.75; e[1].color=(.55,.26,1.,1)
        nt.links.new(lw.outputs['Facing'],cr.inputs[0]); nt.links.new(cr.outputs[0],b.inputs['Specular Tint'])
    if coat:
        b.inputs['Coat Weight'].default_value=coat; b.inputs['Coat Roughness'].default_value=.22
        if film: b.inputs['Coat Tint'].default_value=(.42,.50,1.,1)   # faint cool tint: the gloss reads blue-black, never grey
    if sheen: b.inputs['Sheen Weight'].default_value=sheen; b.inputs['Sheen Tint'].default_value=(*sheen_tint,1); b.inputs['Sheen Roughness'].default_value=.35
    if emit: b.inputs['Emission Color'].default_value=(*emit,1); b.inputs['Emission Strength'].default_value=es
    return m,nt,b
def feather_mat(name,base,film,sheen,flight=False,rough=None,aniso=0.,barb=.06,spec=None,coat=None):
    # v65b: deep glossy black - diffuse ~.006, the blue/violet iridescence lives only in the specular tint + a glossy coat
    m,nt,b=principled(name,base,rough=rough or (.30 if not flight else .42),film=film,film_ior=1.6,coat=coat if coat is not None else (.12 if not flight else .08),sheen=sheen,spec=spec or (.55 if not flight else .38))
    N=nt.nodes; L=nt.links
    if aniso:   # v65c: highlights stretch along each feather (UV v = shaft) -> small glossy streaks instead of one broad sheen
        b.inputs['Anisotropic'].default_value=aniso; tg=N.new('ShaderNodeTangent'); tg.direction_type='UV_MAP'; tg.uv_map='UVMap'; L.new(tg.outputs[0],b.inputs['Tangent'])
        b.inputs['Coat Roughness'].default_value=.14
    if flight:   # rachis + barb ridges from card UVs (u across 0..1, v along 0..1)
        uv=N.new('ShaderNodeUVMap'); sep=N.new('ShaderNodeSeparateXYZ'); L.new(uv.outputs[0],sep.inputs[0])
        m1=N.new('ShaderNodeMath'); m1.operation='SUBTRACT'; m1.inputs[1].default_value=.5; L.new(sep.outputs[0],m1.inputs[0])
        ab=N.new('ShaderNodeMath'); ab.operation='ABSOLUTE'; L.new(m1.outputs[0],ab.inputs[0])
        r=N.new('ShaderNodeMapRange'); r.inputs[1].default_value=0.; r.inputs[2].default_value=.05; r.inputs[3].default_value=1.; r.inputs[4].default_value=0.; L.new(ab.outputs[0],r.inputs[0])
        mx=N.new('ShaderNodeMix'); mx.data_type='RGBA'
        cA=[i for i in mx.inputs if i.name=='A' and i.type=='RGBA'][0]; cB=[i for i in mx.inputs if i.name=='B' and i.type=='RGBA'][0]
        cA.default_value=(*base,1); cB.default_value=(base[0]*1.5,base[1]*1.5,base[2]*1.6,1)
        cR=[o for o in mx.outputs if o.name=='Result' and o.type=='RGBA'][0]
        L.new(r.outputs[0],mx.inputs['Factor']); L.new(cR,b.inputs['Base Color'])
        # barbs: fine angled ridges
        a2=N.new('ShaderNodeMath'); a2.operation='MULTIPLY_ADD'; a2.inputs[1].default_value=.7; L.new(ab.outputs[0],a2.inputs[0]); L.new(sep.outputs[1],a2.inputs[2])
        w=N.new('ShaderNodeMath'); w.operation='SINE'; m3=N.new('ShaderNodeMath'); m3.operation='MULTIPLY'; m3.inputs[1].default_value=260.
        L.new(a2.outputs[0],m3.inputs[0]); L.new(m3.outputs[0],w.inputs[0])
        bp=N.new('ShaderNodeBump'); bp.inputs['Strength'].default_value=barb; bp.inputs['Distance'].default_value=.0004; L.new(w.outputs[0],bp.inputs['Height']); L.new(bp.outputs[0],b.inputs['Normal'])
    else:        # body: small overlapping-feather scallops via voronoi
        tc=N.new('ShaderNodeTexCoord'); mp=N.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value=(70,120,120); L.new(tc.outputs['Object'],mp.inputs[0])
        v=N.new('ShaderNodeTexVoronoi'); v.feature='F1'; v.inputs['Scale'].default_value=1.; L.new(mp.outputs[0],v.inputs['Vector'])
        n=N.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value=60.; n.inputs['Detail'].default_value=4.; L.new(tc.outputs['Object'],n.inputs['Vector'])
        ad=N.new('ShaderNodeMath'); ad.operation='MULTIPLY_ADD'; ad.inputs[1].default_value=.5; L.new(n.outputs['Fac'],ad.inputs[0]); L.new(v.outputs['Distance'],ad.inputs[2])
        bp=N.new('ShaderNodeBump'); bp.inputs['Strength'].default_value=.35; bp.inputs['Distance'].default_value=.002; L.new(ad.outputs[0],bp.inputs['Height']); L.new(bp.outputs[0],b.inputs['Normal'])
        cr=N.new('ShaderNodeValToRGB'); cr.color_ramp.elements[0].color=(base[0]*.8,base[1]*.8,base[2]*.82,1); cr.color_ramp.elements[1].color=(base[0]*1.2,base[1]*1.22,base[2]*1.3,1)
        L.new(n.outputs['Fac'],cr.inputs[0]); L.new(cr.outputs[0],b.inputs['Base Color'])
    return m
M_BODY=feather_mat('raven_body',(.0058,.0060,.0076),film=320.,sheen=0.)
M_FLIGHT=feather_mat('raven_flight',(.0068,.0070,.0088),film=290.,sheen=0.,flight=True)
# v65f: perched-only softer gloss on the flight feathers: an Object attribute 'slim' (custom property on raven_wing.L/R + raven_tail,
# keyed per frame = the pose's slim value, 0 in flight) raises roughness / lowers specular + coat, so the crossed primary tips over
# the tail stop sparkling frame to frame in perch_idle; flight frames (slim 0) are unchanged
FL_DR,FL_SPEC,FL_COAT,FL_BARB=[float(x) for x in os.environ.get('RAVEN_FLG','.36,.8,1.,1.').split(',')]
def slim_gloss(m):
    nt=m.node_tree; N=nt.nodes; L=nt.links; b=N['Principled BSDF']; at=N.new('ShaderNodeAttribute'); at.attribute_type='OBJECT'; at.attribute_name='slim'
    for inp,op,k in (('Roughness','MULTIPLY_ADD',FL_DR),('Specular IOR Level','MULTIPLY',None),('Coat Weight','MULTIPLY',None)):
        v0=b.inputs[inp].default_value
        if inp=='Roughness': mth=N.new('ShaderNodeMath'); mth.operation='MULTIPLY_ADD'; L.new(at.outputs['Fac'],mth.inputs[0]); mth.inputs[1].default_value=k; mth.inputs[2].default_value=v0
        else:
            f=FL_SPEC if inp.startswith('Spec') else FL_COAT
            mth=N.new('ShaderNodeMath'); mth.operation='MULTIPLY_ADD'; L.new(at.outputs['Fac'],mth.inputs[0]); mth.inputs[1].default_value=-f*v0; mth.inputs[2].default_value=v0
        if not b.inputs[inp].is_linked: L.new(mth.outputs[0],b.inputs[inp])
    for bp in [n for n in N if n.type=='BUMP']:   # barb ridges fade too (they alias into moving streaks at 64 px)
        v0=bp.inputs['Strength'].default_value; mth=N.new('ShaderNodeMath'); mth.operation='MULTIPLY_ADD'; L.new(at.outputs['Fac'],mth.inputs[0])
        mth.inputs[1].default_value=-FL_BARB*v0; mth.inputs[2].default_value=v0; L.new(mth.outputs[0],bp.inputs['Strength'])
slim_gloss(M_FLIGHT)
M_COVERT=feather_mat('raven_covert',(.0058,.0060,.0076),film=320.,sheen=0.,flight=True)
M_COAT=feather_mat('raven_coatm',(.0058,.0060,.0076),film=320.,sheen=0.,flight=True,rough=.30,aniso=.55,barb=.16,spec=.36,coat=.05)   # v65d: rougher/softer than v65c (.2/.75/.42/.07) - glints no longer pop at 64 px   # v65c body contour feathers
M_BEAK,_,_=principled('raven_beak',(.012,.012,.014),rough=.28,coat=.6,spec=.6)
M_LEG,_,_=principled('raven_leg',(.020,.020,.022),rough=.4,coat=.35)
# v65e: scaly legs/toes - voronoi scute pattern (object space, ~3 mm scutes) as bump + darker seams, so the tarsus/toes read scaled, not as smooth tubes
_n=M_LEG.node_tree; _N=_n.nodes; _b=_N['Principled BSDF']; _tc=_N.new('ShaderNodeTexCoord'); _vo=_N.new('ShaderNodeTexVoronoi'); _vo.feature='DISTANCE_TO_EDGE'; _vo.inputs['Scale'].default_value=330.
_n.links.new(_tc.outputs['Object'],_vo.inputs['Vector']); _bu=_N.new('ShaderNodeBump'); _bu.inputs['Strength'].default_value=.55; _bu.inputs['Distance'].default_value=.0006
_n.links.new(_vo.outputs['Distance'],_bu.inputs['Height']); _n.links.new(_bu.outputs['Normal'],_b.inputs['Normal'])
_mr=_N.new('ShaderNodeMapRange'); _mr.inputs['From Max'].default_value=.12; _mr.inputs['To Min'].default_value=.004; _mr.inputs['To Max'].default_value=.030
_n.links.new(_vo.outputs['Distance'],_mr.inputs['Value']); _n.links.new(_mr.outputs['Result'],_b.inputs['Base Color'])
M_EYE,_,_=principled('raven_eye',(.004,.004,.005),rough=.06,coat=1.,spec=1.)
M_IRIS,_,_=principled('raven_iris',(.45,.03,.01),rough=.15,emit=(1.,.09,.02),es=7.)

# ---------------------------------------------------------------- armature
arm_d=D.armatures.new('raven_rig'); ARM=D.objects.new('raven_rig',arm_d); sc.collection.objects.link(ARM)
bpy.context.view_layer.objects.active=ARM; bpy.ops.object.mode_set(mode='EDIT'); EB=arm_d.edit_bones
def bone(name,h,t,parent=None,roll=(0,0,1),connect=False):
    b=EB.new(name); b.head=Vector(h); b.tail=Vector(t); b.align_roll(Vector(roll))
    if parent: b.parent=EB[parent]; b.use_connect=connect
    return b
bone('body',(0,0,0),(.09,0,.02))
bone('neck',(.09,0,.02),(.15,0,.05),'body')
bone('head',(.15,0,.05),(.23,0,.06),'neck')
bone('jaw',(.222,0,.046),(.29,0,.036),'head')
bone('tail',(-.115,0,.005),(-.16,0,.0),'body')
WZ=.05   # wing plane height
WING={}  # per side lists for mesh build
def ang_dir(a,s): a=math.radians(a); return Vector((-math.sin(a),s*math.cos(a),0))
PRIM=[ # P1..P10: hand t, rest angle (deg from outward toward back), length, fingered
 (.08,74,.200,0),(.17,65,.212,0),(.26,56,.228,0),(.36,47,.245,0),(.46,38,.262,0),(.56,29,.278,1),(.66,21,.285,1),(.76,14,.280,1),(.86,7,.262,1),(.95,1,.205,1)]
SEC=[(i, 86+1.6*i, .176-.0012*i) for i in range(10)]   # along forearm wrist->elbow
TERT=[(0,103,.150),(1,108,.135),(2,113,.118)]
for s,S in ((1,'L'),(-1,'R')):
    sh=(.045,s*.045,WZ); el=(.036,s*.132,WZ); wr=(.028,s*.24,WZ); tp=(.02,s*.335,WZ)
    bone('sh.'+S,sh,el,'body'); bone('fa.'+S,el,wr,'sh.'+S,connect=True); bone('hd.'+S,wr,tp,'fa.'+S,connect=True)
    for i,(t,a,L,f) in enumerate(PRIM):
        b=Vector(wr).lerp(Vector(tp),t); d=ang_dir(a,s); bone(f'p{i+1}.{S}',b,b+d*L,'hd.'+S)
    for i,a,L in SEC:
        b=Vector(wr).lerp(Vector(el),(i+.5)/10); d=ang_dir(a,s); bone(f's{i+1}.{S}',b,b+d*L,'fa.'+S)
    for i,a,L in TERT:
        b=Vector(el).lerp(Vector(sh),(i+.6)/4); d=ang_dir(a,s); bone(f't{i+1}.{S}',b,b+d*L,'sh.'+S)
    # legs: hip -> ankle (tibia, hidden in trousers) -> foot (tarsus) -> toes
    bone('tib.'+S,(.012,s*.03,-.03),(-.018,s*.032,-.083),'body',roll=(1,0,0))
    bone('tar.'+S,(-.018,s*.032,-.083),(.0,s*.034,-.14),'tib.'+S,roll=(1,0,0),connect=True)
    bone('foot.'+S,(.0,s*.034,-.14),(.04,s*.034,-.14),'tar.'+S,roll=(0,0,1))
TAILF=[]
for i in range(12):
    k=i-5.5; L=.258-.0165*abs(k); a=math.radians(k*3.6)
    b=Vector((-.115,k*.0035,.006)); d=Vector((-math.cos(a),math.sin(a),0)); bone(f'r{i}',b,b+d*L,'tail'); TAILF.append((b,d,L,k))
HACK=[]
for i in range(13):
    u=i/12; x=.112+.06*u; side=(-1)**i*(.25+.75*((i*7)%5)/4)*(.02-.008*u)
    b=Vector((x,side,.006+.042*u**1.1)); d=Vector((-.38,side*4,-1)).normalized(); L=.042-.012*u
    bone(f'hk{i}',b,b+d*L,'neck' if u<.55 else 'head',roll=(1,0,0)); HACK.append((b,d,L))
bpy.ops.object.mode_set(mode='OBJECT')
for pb in ARM.pose.bones: pb.rotation_mode='XYZ'

# ---------------------------------------------------------------- mesh helpers
def mk_obj(name,verts,faces,mat,groups,uvs=None,solid=0.,sub=0,smooth=True):
    me=D.meshes.new(name); me.from_pydata(verts,[],faces); me.update()
    o=D.objects.new(name,me); sc.collection.objects.link(o); o.data.materials.append(mat)
    if smooth:
        for p in me.polygons: p.use_smooth=True
    if uvs is not None:
        ul=me.uv_layers.new(name='UVMap')
        for p in me.polygons:
            for li,vi in zip(p.loop_indices,p.vertices): ul.data[li].uv=uvs[vi]
    vg={}
    for vi,gw in enumerate(groups):
        for g,w in gw:
            if w<=0: continue
            if g not in vg: vg[g]=o.vertex_groups.new(name=g)
            vg[g].add([vi],w,'REPLACE')
    if solid: md=o.modifiers.new('solid','SOLIDIFY'); md.thickness=solid; md.offset=0
    if sub: md=o.modifiers.new('sub','SUBSURF'); md.levels=1; md.render_levels=sub
    md=o.modifiers.new('arm','ARMATURE'); md.object=ARM
    # armature first
    while o.modifiers[0].name!='arm': bpy.context.view_layer.objects.active=o; bpy.ops.object.modifier_move_up(modifier='arm')
    o.parent=ARM; return o
def loft(stations,n=18,ex=2.3,wfn=None,flat_bottom=0.):
    V=[];F=[];G=[]
    for si,(x,zc,ry,rz) in enumerate(stations):
        for j in range(n):
            a=2*math.pi*j/n; c,s=math.cos(a),math.sin(a)
            y=ry*math.copysign(abs(s)**(2/ex),s); z=rz*math.copysign(abs(c)**(2/ex),c)
            if flat_bottom and z<0: z*=1-flat_bottom
            V.append((x,y,zc+z)); G.append(wfn(x,y,zc+z) if wfn else [])
    for si in range(len(stations)-1):
        for j in range(n): a=si*n+j; b=si*n+(j+1)%n; F.append((a,b,b+n,a+n))
    for si,rev in ((0,True),(len(stations)-1,False)):   # caps -> fan to a centre vertex
        x,zc,_,_=stations[si]; ci=len(V); V.append((x+(-.004 if rev else .004),0,zc)); G.append(wfn(x,0,zc) if wfn else [])
        for j in range(n):
            a=si*n+j; b=si*n+(j+1)%n; F.append((b,a,ci) if not rev else (a,b,ci))
    return V,F,G
def card(base,d,L,W,lift,s,group,fing=0,asym=.5,nseg=9,bow=.035,tipr=.25,lanceolate=False):
    """feather card in world rest coords; d unit dir; lift = local up vector; returns verts,faces,groups,uvs"""
    d=Vector(d).normalized(); up=Vector(lift).normalized(); lead=d.cross(up).normalized()
    if s<0: lead=-lead
    V=[];UV=[]
    for k in range(nseg+1):
        t=k/nseg
        if lanceolate: w=W*math.sin(math.pi*min(1,t*1.15))**.8*(1-.85*t)
        else:
            w=W*(.35+.65*smoothstep(0,.18,t))
            if t>1-tipr: w*=math.sqrt(max(0,1-((t-(1-tipr))/tipr)**2))
            if fing: w*=1-fing*smoothstep(.34,.52,t)
        z=bow*L*math.sin(math.pi*t*.95)
        c=Vector(base)+d*(L*t)+up*z
        h=.0012+.004*W   # v65b: 5 columns, vane curved across (soft shading, no tent-facet stripes)
        V+= [c+lead*(w*asym), c+lead*(w*asym*.5)+up*h*.7, c+up*h, c-lead*(w*(1-asym)*.5)+up*h*.7, c-lead*(w*(1-asym))]; UV+=[(0,t),(.25,t),(.5,t),(.75,t),(1,t)]
    F=[]
    for k in range(nseg):
        a=5*k; F+= [(a+j,a+j+1,a+j+6,a+j+5) for j in range(4)]
    return V,F,[[(group,1.)]]*len(V),UV
def merge(parts):
    V=[];F=[];G=[];UV=[]
    for v,f,g,uv in parts:
        o=len(V); V+=[tuple(x) for x in v]; F+=[tuple(i+o for i in ff) for ff in f]; G+=g; UV+=uv
    return V,F,G,UV

# ---------------------------------------------------------------- body + head (one skinned sculpt)
def body_w(x,y,z):
    wh=smoothstep(.135,.175,x); wn=smoothstep(.065,.115,x)-wh; wt=.7*smoothstep(-.095,-.13,x)
    wb=max(0,1-wh-wn-wt); return [('body',wb),('neck',wn),('head',wh),('tail',wt)]
ST=[(-.138,.010,.018,.015),(-.120,.006,.036,.032),(-.090,.001,.056,.050),(-.050,-.004,.070,.064),(0.,-.003,.076,.070),
    (.040,.005,.073,.068),(.074,.017,.061,.060),(.104,.029,.043,.049),(.132,.040,.036,.043),(.158,.050,.035,.041),
    (.182,.059,.037,.040),(.203,.062,.036,.037),(.219,.060,.029,.030),(.228,.057,.021,.022)]
V,F,G=loft(ST,n=20,ex=2.2,wfn=body_w)
BODY=mk_obj('raven_body',V,F,M_BODY,G,sub=2)
# contour-feather coat: overlapping cards scattered over the sculpt, flowing tail-ward
def surf(x,a,ex=2.2):
    for k in range(len(ST)-1):
        if ST[k][0]<=x<=ST[k+1][0]: t=(x-ST[k][0])/(ST[k+1][0]-ST[k][0]); x0,zc,ry,rz=[ST[k][j]+(ST[k+1][j]-ST[k][j])*t for j in range(4)]; break
    else: return None
    c,sn=math.cos(a),math.sin(a); y=ry*math.copysign(abs(sn)**(2/ex),sn); z=rz*math.copysign(abs(c)**(2/ex),c)
    return Vector((x,y,zc+z))
import random; random.seed(65); parts=[]
x=.205
while x>-.128:
    nring=22 if x>-.09 else 14; off=random.random()
    for j in range(nring):
        a=2*math.pi*(j+off)/nring; P0=surf(x,a); P1=surf(x-.01,a); P2=surf(x,a+.05)
        if P0 is None or P1 is None: continue
        d=(P1-P0).normalized(); tn=(P2-P0).normalized(); nrm=tn.cross(d).normalized()
        if nrm.dot(P0-Vector((P0.x,0,surf(x,0).z*.5+surf(x,math.pi).z*.5)))<0: nrm=-nrm
        head=x>.15; L=(.022 if head else .046+.014*random.random())*(1.15 if a>2.2 and a<4.1 else 1.)
        W=(.016 if head else .036)
        dd=(d+nrm*.035+tn*(random.random()-.5)*.25).normalized()
        tl=1. if math.cos(a)<-.2 else .4   # v65d: back/mantle cards tilt less (coherent sheen, no 64px glint sparkle); the breast keeps its streak glints
        lf=(nrm+tn*(random.random()-.5)*.5*tl+d*(random.random()-.5)*.3*tl).normalized()   # v65c: per-card tilt breaks the broad chest sheen into glints
        parts.append(card(P0-nrm*.003,dd,L,W,lf,1,'body',asym=.5,bow=.008+.01*random.random(),tipr=.6,nseg=4))
        g=body_w(*P0); v,f,_,uv=parts[-1]; parts[-1]=(v,f,[g]*len(v),uv)
    x-=.011 if x>.15 else .016
V,F,G,UV=merge(parts); mk_obj('raven_coat',V,F,M_COAT,G,uvs=UV,solid=.0012)
print('coat cards',len(parts))
# v65c: shaggy throat/breast - loose lanceolate feathers whose tips lift off and break the front silhouette
random.seed(651); parts=[]
for k in range(44):
    x=.05+.085*random.random(); a=math.pi+(random.random()*2-1)*(1.3 if x>.08 else .9)
    P0=surf(x,a); P1=surf(x-.01,a); P2=surf(x,a+.05)
    d=(P1-P0).normalized(); tn=(P2-P0).normalized(); nrm=tn.cross(d).normalized()
    if nrm.dot(P0-Vector((P0.x,0,surf(x,0).z*.5+surf(x,math.pi).z*.5)))<0: nrm=-nrm
    L=.032+.024*random.random(); dd=(d+nrm*(.12+.18*random.random())+tn*(random.random()-.5)*.4).normalized()
    parts.append(card(P0-nrm*.002,dd,L,.011+.005*random.random(),nrm,1,'body',bow=.10,lanceolate=True,nseg=6))
    g=body_w(*P0); v,f,_,uv=parts[-1]; parts[-1]=(v,f,[g]*len(v),uv)
V,F,G,UV=merge(parts); mk_obj('raven_breast',V,F,M_COAT,G,uvs=UV,solid=.0012)
# beak (heavy arched culmen, hooked tip) + lower mandible on jaw
UP=[(.204,.059,.0215,.0200),(.222,.058,.0200,.0190),(.242,.059,.0165,.0168),(.261,.057,.0125,.0138),(.277,.052,.0088,.0106),(.289,.045,.0048,.0076),(.296,.037,.0026,.0048),(.2990,.031,.0012,.0022)]
LO=[(.204,.045,.0200,.0092),(.222,.044,.0185,.0084),(.248,.043,.0135,.0064),(.270,.041,.0080,.0046),(.286,.037,.0030,.0028),(.291,.035,.0012,.0012)]
V,F,G=loft(UP,n=14,ex=2.0,wfn=lambda x,y,z:[('head',1.)]); mk_obj('raven_beak',V,F,M_BEAK,G,sub=1)
V,F,G=loft(LO,n=12,ex=2.0,wfn=lambda x,y,z:[('jaw',1.)]); mk_obj('raven_jaw',V,F,M_BEAK,G,sub=1)
# eyes (black glossy) + ember iris glint (emissive)
def sphere(c,r,group,n=10):
    V=[];F=[]
    for i in range(n+1):
        th=math.pi*i/n
        for j in range(2*n): ph=math.pi*j/n; V.append((c[0]+r*math.sin(th)*math.cos(ph),c[1]+r*math.sin(th)*math.sin(ph),c[2]+r*math.cos(th)))
    for i in range(n):
        for j in range(2*n): a=i*2*n+j; b=i*2*n+(j+1)%(2*n); F.append((a,b,b+2*n,a+2*n))
    return V,F,[[(group,1.)]]*len(V),[(0,0)]*len(V)
eyes=[];iris=[]
for s in (1,-1):
    eyes.append(sphere((.204,s*.0245,.068),.0068,'head')); iris.append(sphere((.2075,s*.0298,.0685),.0036,'head',n=8))
V,F,G,_=merge(eyes); mk_obj('raven_eyes',V,F,M_EYE,G)
V,F,G,_=merge(iris); mk_obj('raven_iris',V,F,M_IRIS,G)
# nasal bristles (forward over the beak base) + shaggy throat hackles (own bones, flare)
parts=[]
for i in range(7):
    y=(i-3)*.0045; parts.append(card((.214,y,.068+.004*(1-abs(i-3)/3)),(1,y*2,-.18),.034,.011,(0,0,1),1,'head',bow=.05,lanceolate=True))
V,F,G,UV=merge(parts); mk_obj('raven_bristles',V,F,M_COVERT,G,uvs=UV,solid=.0015)
parts=[]
for i,(b,d,L) in enumerate(HACK):
    lift=Vector((0,b.y,0)).normalized() if abs(b.y)>1e-5 else Vector((0,1,0)); lift=(lift*.6+Vector((0,0,-.2))+Vector((1,0,0))*.0).normalized()
    side=lift.cross(d).normalized(); parts.append(card(b,d,L,.014,side.cross(d) if side.length>0 else (1,0,0),1,f'hk{i}',bow=.08,lanceolate=True))
    parts.append(card(b+Vector((0,0,.004)),d,L*.8,.012,(1,0,0),1,f'hk{i}',bow=.08,lanceolate=True))
    parts.append(card(b+Vector((-.004,(-1)**i*.004,-.002)),(d+Vector(((-1)**i*.0,(-1)**i*.25,-.1))).normalized(),L*1.2,.010,(1,0,0),1,f'hk{i}',bow=.12,lanceolate=True))   # v65c shag
V,F,G,UV=merge(parts); mk_obj('raven_hackles',V,F,M_COVERT,G,uvs=UV,solid=.0018)
# scapulars + back/flank contour cover over the wing roots (on body)
parts=[]
for s in (1,-1):
    for r in range(3):   # v65c: 3 staggered rows of small round-tipped scapulars (scalloped, not panels)
        for i in range(5):
            x=.075-.03*i-.012*r; parts.append(card((x,s*(.024+.015*r+.003*i),.068-.006*r-.004*i),(-1,s*(.08+.09*r),-.10-.06*r),.050+.006*r,.028,(0,s*.15*r,1),s,'body',bow=.06,tipr=.75))
    for i in range(4):   # flank cover tucks the folded wing edge
        x=.03-.035*i; parts.append(card((x,s*.066,.0-.004*i),(-1,s*.05,-.25),.06,.03,(0,s,0),s,'body',bow=.03,tipr=.4))
V,F,G,UV=merge(parts); mk_obj('raven_scapulars',V,F,M_COVERT,G,uvs=UV,solid=.002)
# v65c: 'side pocket' - rounded contour feathers that wrap over the folded wrist/shoulder (only exist when folded: fold shape key)
for s,S in ((1,'L'),(-1,'R')):
    parts=[]
    for k,(x,y,z,L,W) in enumerate(((.10,.050,.050,.060,.034),(.09,.064,.030,.060,.034),(.085,.070,.006,.058,.032),(.075,.068,-.018,.055,.032),
                                  (.065,.060,.062,.055,.032),(.06,.076,.040,.056,.032),(.055,.079,.016,.054,.032),(.045,.074,-.008,.05,.03))):
        d=Vector((-1,s*.10,-.10-.35*(z<.02))).normalized(); up=Vector((0,s*.85,.45+.3*(z>.04))).normalized()
        parts.append(card((x,s*y,z),d,L,W,up,s,'body',bow=.05,tipr=.7))
    V,F,G,UV=merge(parts); mk_obj('raven_shoulder.'+S,V,F,M_COAT,G,uvs=UV,solid=.0014)

# ---------------------------------------------------------------- wings
def wing_parts(s,S,alt=False):
    # v65g: alt=True builds the 'hopcov' shape-key target (same topology): the upper covert rows (primary coverts, greater + median
    # coverts, tertial coverts) become shorter, round-tipped, staggered-length cards with more lengthwise curl and a bigger step
    # between rows -> overlapping scalloped rows that curve with the wing instead of equal-length stacks that read as flat slabs
    eb=ARM.data.bones; parts=[]; up=Vector((0,0,1))
    def CV(L,W,tipr,bow,i,zs=0.,ph=0.,dL=.10):
        if not alt: return dict(L=L,W=W,tipr=tipr,bow=bow,z=0.)
        return dict(L=L*(.84+dL*math.sin(i*1.9+ph)),W=W*.94,tipr=min(.95,tipr+.42),bow=bow+.10,z=zs)
    def B(n): b=eb[n]; return b.head_local.copy(),(b.tail_local-b.head_local).normalized(),b.length
    for i in range(10):   # primaries (P1 high in the stack)
        h,d,L=B(f'p{i+1}.{S}'); f=PRIM[i][3]
        parts.append(card(h+Vector((0,0,.0016*(10-i))),d,L,.044 if not f else .042,up,s,f'p{i+1}.{S}',fing=.62*f,asym=.36,bow=.03,tipr=.30 if f else .42))
        c=CV(.085*(1-.022*i*alt),.036,.4,.05,i,zs=.003+.0006*(10-i)); parts.append(card(h+Vector((0,0,.0016*(10-i)+.007+c['z']))-d*.01,d,c['L'],c['W'],up,s,f'p{i+1}.{S}',asym=.4,bow=c['bow'],tipr=c['tipr']))  # primary covert
    for i in range(10):   # secondaries + greater/median coverts
        h,d,L=B(f's{i+1}.{S}')
        parts.append(card(h+Vector((0,0,.0012*i)),d,L*(1+.03*math.sin(i*2.1)),.046,up,s,f's{i+1}.{S}',asym=.42,bow=.025,tipr=.62))
        c=CV(.088,.042,.45,.05,i,zs=.002,ph=.3); parts.append(card(h+Vector((0,0,.011+.0008*i+c['z']))-d*.008,d,c['L'],c['W'],up,s,f's{i+1}.{S}',asym=.45,bow=c['bow'],tipr=c['tipr']))
        c=CV(.052,.040,.5,.06,i,zs=.005,ph=1.7,dL=.14); parts.append(card(h+Vector((0,0,.016+.0006*i+c['z']))-d*.012,d,c['L'],c['W'],up,s,f's{i+1}.{S}',asym=.45,bow=c['bow'],tipr=c['tipr']))
    dn=Vector((0,0,-1))
    for i in range(10):   # greater + median under-coverts on secondaries
        h,d,L=B(f's{i+1}.{S}')
        parts.append(card(h+Vector((0,0,-.0035-.0003*i))+d*.004,d,.088+.014*math.sin(i*1.7+.4),.044,dn,s,f's{i+1}.{S}',asym=.45,bow=.02,tipr=.65))
        parts.append(card(h+Vector((0,0,-.0065-.0003*i))-d*.002,d,.052+.010*math.sin(i*2.3+1.),.042,dn,s,f's{i+1}.{S}',asym=.45,bow=.02,tipr=.7))
    for i in range(10):   # under primary coverts
        h,d,L=B(f'p{i+1}.{S}')
        parts.append(card(h+Vector((0,0,-.0035-.0003*(10-i)))-d*.006,d,.072-.002*i,.036,dn,s,f'p{i+1}.{S}',asym=.42,bow=.05,tipr=.55))
    for i in range(3):    # axillaries / under tertial coverts
        h,d,L=B(f't{i+1}.{S}'); parts.append(card(h+Vector((0,0,-.005)),d,.085,.046,dn,s,f't{i+1}.{S}',asym=.5,bow=.05,tipr=.55))
    for i in range(3):
        h,d,L=B(f't{i+1}.{S}'); parts.append(card(h+Vector((0,0,.013+.002*i)),d,L,.05,up,s,f't{i+1}.{S}',asym=.5,bow=.03,tipr=.4))
        c=CV(.07,.045,.45,.05,i,zs=.003,ph=.9); parts.append(card(h+Vector((0,0,.02+.002*i+c['z'])),d,c['L'],c['W'],up,s,f't{i+1}.{S}',asym=.5,bow=c['bow'],tipr=c['tipr']))
    return parts
def arm_tube(s,S):   # leading-edge marginal coverts / patagium, skinned along sh-fa-hd
    pts=[(.05,s*.03,WZ,.018,.024,'sh.'+S),(.044,s*.085,WZ,.014,.022,'sh.'+S),(.038,s*.135,WZ,.011,.02,'fa.'+S),(.033,s*.19,WZ,.009,.017,'fa.'+S),(.028,s*.243,WZ,.008,.014,'hd.'+S),(.024,s*.29,WZ,.006,.011,'hd.'+S),(.02,s*.335,WZ,.003,.004,'hd.'+S)]
    n=12;V=[];F=[];G=[]
    for k,(x,y,z,rz,rx,g) in enumerate(pts):
        # blend weights at joints
        prev=pts[k-1][5] if k>0 else g; gw=[(g,1.)]
        if k in (2,4): gw=[(g,.6),(prev,.4)]
        for j in range(n):
            a=2*math.pi*j/n; V.append((x-.012+rx*math.cos(a),y,z+rz*math.sin(a)*(.9 if math.sin(a)>0 else .45))); G.append(gw)
    for k in range(len(pts)-1):
        for j in range(n): a=k*n+j; b=k*n+(j+1)%n; F.append((a,b,b+n,a+n) if s>0 else (a,a+n,b+n,b))
    return V,F,G
def lesser(s,S):
    eb=ARM.data.bones; parts=[]; up=Vector((0,0,1))
    for bn,n in (('sh.',5),('fa.',7),('hd.',5)):
        b=eb[bn+S]; h=b.head_local; t=b.tail_local
        for i in range(n):
            for row,(L,dx,dz) in enumerate(((.040,-.004,.020),(.030,.008,.023))):
                p=h.lerp(t,(i+.3+.4*row)/n)+Vector((dx,0,dz)); d=Vector((-1,s*.12,-.08))
                parts.append(card(p,d,L*(1-.25*(bn=='hd.')),.026,up,s,bn+S,asym=.5,bow=.012,tipr=.6))
    return parts
for s,S in ((1,'L'),(-1,'R')):
    V,F,G,UV=merge(lesser(s,S)); mk_obj('raven_lesser.'+S,V,F,M_COVERT,G,uvs=UV,solid=.0016)
for s,S in ((1,'L'),(-1,'R')):
    V,F,G,UV=merge(wing_parts(s,S)); mk_obj('raven_wing.'+S,V,F,M_FLIGHT,G,uvs=UV,solid=.0022)
    V,F,G=arm_tube(s,S); mk_obj('raven_wingarm.'+S,V,F,M_COVERT,G,sub=1)
# tail + upper/under tail coverts
parts=[]
for i,(b,d,L,k) in enumerate(TAILF):
    parts.append(card(b+Vector((0,0,.0016*(5.5-abs(k)))),d,L,.050,(0,0,1),1,f'r{i}',asym=.5,bow=.02,tipr=.3))
for i in range(6):
    y=(i-2.5)*.008; parts.append(card((-.10,y,.03-.002*abs(i-2.5)),(-1,y*1.5,-.12),.10,.04,(0,0,1),1,'tail',bow=.04,tipr=.45))
    parts.append(card((-.10,y,-.018),(-1,y*1.5,.05),.09,.04,(0,0,1),1,'tail',bow=-.03,tipr=.45))
V,F,G,UV=merge(parts); mk_obj('raven_tail',V,F,M_FLIGHT,G,uvs=UV,solid=.0022)
LF_N,LF_L,LF_W=9,.036,.012
# legs: feathered trousers on tibia, scaled tarsus, 3+1 toes with claws
for s,S in ((1,'L'),(-1,'R')):
    eb=ARM.data.bones; th=eb['tib.'+S].head_local; tt=eb['tib.'+S].tail_local; fh=eb['foot.'+S].head_local
    # trouser
    V,F,G=loft([(0,0,.024,.020),(.5,0,.022,.020),(1,0,.012,.012)],n=10)
    V=[tuple(th.lerp(tt,v[0])+Vector((0,v[1],v[2]))) for v in V]; mk_obj('raven_trouser.'+S,V,F,M_BODY,[[('tib.'+S,1.)]]*len(V),sub=1)
    V,F,G=loft([(0,0,.0065,.0065),(1,0,.0055,.0055)],n=8)
    V=[tuple(tt.lerp(fh,v[0])+Vector((v[2]-tt.lerp(fh,v[0]).z if False else 0,v[1],0))+Vector((0,0,0))) for v in V]
    # rebuild tarsus properly as cylinder around the segment
    ax=(fh-tt).normalized(); p1=ax.orthogonal().normalized(); p2=ax.cross(p1)
    V=[];F=[]
    for k,(t,r) in enumerate(((0,.0062),(.5,.0056),(1,.0058))):
        c=tt.lerp(fh,t)
        for j in range(8): a=2*math.pi*j/8; V.append(tuple(c+(p1*math.cos(a)+p2*math.sin(a))*r))
    for k in range(2):
        for j in range(8): a=k*8+j; b=k*8+(j+1)%8; F.append((a,b,b+8,a+8))
    mk_obj('raven_tarsus.'+S,V,F,M_LEG,[[('tar.'+S,1.)]]*len(V))
    parts=[]
    for a,L in ((-24,.040),(0,.047),(24,.038),(180,.030)):
        r=math.radians(a); d=Vector((math.cos(r),s*math.sin(r),0))
        V=[];F=[]
        seg=6
        for k in range(seg+1):
            t=k/seg; c=fh+d*(L*t)+Vector((0,0,-.003-.006*t**3)); rr=.0045*(1-.75*t)
            for j in range(6): an=2*math.pi*j/6; V.append(tuple(c+Vector((0,0,1))*rr*math.cos(an)+d.cross(Vector((0,0,1))).normalized()*rr*math.sin(an)))
        for k in range(seg):
            for j in range(6): a2=k*6+j; b2=k*6+(j+1)%6; F.append((a2,b2,b2+6,a2+6))
        parts.append((V,F,[[('foot.'+S,1.)]]*len(V),[(0,0)]*len(V)))
    V,F,G,_=merge(parts); mk_obj('raven_toes.'+S,V,F,M_LEG,G)
    # v65e: feathered 'thigh' skirt over the top of the tarsus (perched only: slim key; basis = collapsed cards)
    parts=[]; ax=(fh-tt).normalized(); p1=ax.orthogonal().normalized(); p2=ax.cross(p1)
    for j in range(LF_N):
        a=2*math.pi*(j+.5*(j%2))/LF_N; rad=p1*math.cos(a)+p2*math.sin(a); h=math.sin(j*12.9898+(s>0)*4.1)*43758.5453; h-=math.floor(h)
        base=tt-ax*.006+rad*.009; d=(ax+rad*.28).normalized()
        parts.append(card(base,d,LF_L*(.8+.4*h),LF_W,rad,1,'tar.'+S,bow=.10,lanceolate=True,nseg=5))
    V,F,G,UV=merge(parts); mk_obj('raven_legfeath.'+S,V,F,M_COVERT,G,uvs=UV,solid=.0014)

# IK helpers (feet planted on the perch); influence animated per frame
for S,s in (('L',1),('R',-1)):
    for nm in ('ik','pole'):
        e=D.objects.new(f'{nm}.{S}',None); sc.collection.objects.link(e); e.empty_display_size=.02
    D.objects['ik.'+S].location=(.02,s*.034,-.115); D.objects['pole.'+S].location=(-.4,s*.04,-.05)
    c=ARM.pose.bones['tar.'+S].constraints.new('IK'); c.target=D.objects['ik.'+S]; c.pole_target=D.objects['pole.'+S]; c.pole_angle=math.radians(-90); c.chain_count=2; c.influence=0
    c=ARM.pose.bones['foot.'+S].constraints.new('COPY_ROTATION'); c.target=D.objects['ik.'+S]; c.influence=0
# v65d: folded-wing edge coverts ('raven_wingcov.L/R'): staggered rows of small round-tipped coverts laid over the dorsal/outer
# edge of the FOLDED wing so its outline from behind steps in scallops instead of a smooth panel. Placed in the perch fold pose
# (raven_clips.perch_idle(0)), each card rigidly skinned to the wing bone under it (moved back to rest space); like the
# side-pocket feathers they only exist when folded (fold shape key: basis = collapsed card).
import importlib.util as _iu
def _mod(n):
    sp=_iu.spec_from_file_location(n,os.path.join(os.path.dirname(os.path.abspath(__file__)),n+'.py')); m=_iu.module_from_spec(sp); sp.loader.exec_module(m); return m
def wingcov():
    RCm=_mod('raven_clips'); RSm=_mod('raven_scene'); RSm.D=D
    RSm.apply_pose(RCm.perch_idle(0.)); dg=bpy.context.evaluated_depsgraph_get(); dg.update()
    pbb=ARM.pose.bones['body']; Mb=ARM.matrix_world@pbb.matrix@pbb.bone.matrix_local.inverted(); Mbi=Mb.inverted()
    for S,s in (('L',1),('R',-1)):
        o=D.objects['raven_wing.'+S]; oe=o.evaluated_get(dg); me=oe.to_mesh(); gi={g.index:g.name for g in o.vertex_groups}
        W=[(Mbi@(o.matrix_world@v.co), gi[max(v.groups,key=lambda x:x.weight).group]) for v in me.vertices]; oe.to_mesh_clear()
        def surf(x,z,r=.012):
            c=[(p.y*s,g) for p,g in W if abs(p.x-x)<r and abs(p.z-z)<r*.8 and p.y*s>.02]
            return max(c) if c else (None,None)
        def top(x,r=.012):
            c=[(p.z,p.y*s,g) for p,g in W if abs(p.x-x)<r and p.y*s>.03]
            return max(c) if c else (None,None,None)
        # v65f: envelope of the folded wing itself (body space; the body is slimmed later so it is not used, |y| on this side) - covert cards are pressed so no tip stands
        # more than WC_ENV proud of it (the 1-2 px tips at the shoulders / lower wing edge in the front view)
        EP=[(p.x,p.z,p.y*s) for p,g in W]
        def env(x,z): return max([e for a,b,e in EP if abs(a-x)<.02 and abs(b-z)<.008]+[0.])
        npress=0
        parts=[]
        for r,x in enumerate(WC_X):
            zt,yt,g0=top(x)
            if zt is None: continue
            for j,f in enumerate(WC_F):   # f: 0 = on the dorsal edge .. 1 = down the outer face
                f=f+(.5/len(WC_F))*(r%2)*(1 if j<len(WC_F)-1 else 0)
                z=zt-f*WC_DROP; y,g=surf(x,z)
                if y is None: continue
                ang=math.radians(WC_A0 if f<.2 else 90.)   # lift: up (dorsal edge row) / out (side rows: flat on the face, no lateral bulge)
                lift=Vector((0,s*math.sin(ang),math.cos(ang))); base=Vector((x,s*(y+WC_OFF-(.007 if f<.2 else 0)),z))+lift*.002
                d=Vector((-1,-s*.06,-.12-.15*f)).normalized(); L=WC_L*(1-.25*r/len(WC_X))
                h=math.sin(r*12.9898+j*78.233)*43758.5453; h-=math.floor(h)   # per-card jitter (size/angle) breaks the regular scale pattern
                d=(d+Vector((0,0,(h-.5)*.25))).normalized(); v,fc,_,uv=card(base,d,L*(.85+.3*h),WC_W*(.9+.2*h),lift,s,g,bow=.04,tipr=.75)
                v=[Vector(q) for q in v]; ex=max(q.y*s-env(q.x,q.z) for q in v)
                if ex>WC_ENV:   # press the card toward the midline by the excess, and shorten it if it stood well proud
                    npress+=1; b0=sum(v[:5],Vector())/5; k=.75 if ex>.004 else 1.
                    v=[b0+(q-b0)*k for q in v]; ex=max(q.y*s-env(q.x,q.z) for q in v); v=[q-Vector((0,s*max(0,ex-WC_ENV),0)) for q in v]
                rest=[]
                bn=ARM.pose.bones[g]; Mi=(ARM.matrix_world@bn.matrix@bn.bone.matrix_local.inverted()).inverted()
                for q in v: rest.append(tuple(Mi@(Mb@Vector(q))))
                parts.append((rest,fc,[[(g,1.)]]*len(rest),uv))
        V,F,G,UV=merge(parts); mk_obj('raven_wingcov.'+S,V,F,M_COVERT,G,uvs=UV,solid=.0014); print('WINGCOV',S,len(parts),'cards',npress,'pressed')
    for b in ARM.pose.bones:
        b.rotation_euler=(0,0,0); b.location=(0,0,0)
        for c in b.constraints: c.influence=0
    for S,s in (('L',1),('R',-1)): D.objects['ik.'+S].location=(.02,s*.034,-.115)
    bpy.context.view_layer.update()
WC_ENV=.0012
WC_X=[.04,.02,0.,-.02,-.04,-.06,-.08,-.10,-.12,-.14]; WC_F=[0.,.4,.8]; WC_DROP=.03; WC_A0=35.; WC_OFF=.0015; WC_L=.046; WC_W=.022
wingcov()
# v65c: 'fold' shape keys (value = wing fold, set per frame by raven_scene.apply_pose). The folded wing hugs the body:
# covert stacks above/below the wing plane (which faces sideways once folded) are pressed toward it - that stack was the
# squared 'epaulet' from the front/back; lesser coverts on hand/forearm shrink (the primary coverts + the side-pocket
# feathers cover the wrist); the patagium tube thins; the side-pocket feathers only exist when folded.
FK={'raven_lesser':.3,'raven_wingarm':.5,'raven_wing':.75}; LS={'sh':.4,'fa':.25,'hd':.1}; TUBE=.45
def _cards(n,per):
    for a in range(0,n,per): yield a
for o in list(D.objects):
    base=o.name.split('.')[0]
    if o.type!='MESH' or base not in FK and base not in ('raven_shoulder','raven_wingcov'): continue
    o.shape_key_add(name='Basis'); k=o.shape_key_add(name='fold',from_mix=False); vs=o.data.vertices; gi={g.index:g.name for g in o.vertex_groups}
    if base in ('raven_shoulder','raven_wingcov'):   # basis = each card collapsed to its root, fold = full card
        kb=o.data.shape_keys.key_blocks['Basis']
        for a in _cards(len(vs),50):
            b=sum((vs[a+j].co for j in range(5)),Vector())/5
            for j in range(50): c=b+(vs[a+j].co-b)*.03; kb.data[a+j].co=c; vs[a+j].co=c
        continue
    f=FK[base]
    for i,v in enumerate(vs): c=v.co.copy(); c.z=WZ+(c.z-WZ)*f; k.data[i].co=c
    if base=='raven_wingarm':
        for a in _cards(len(vs),12):
            b=sum((vs[a+j].co for j in range(12)),Vector())/12
            for j in range(12): k.data[a+j].co=b+(vs[a+j].co-b)*TUBE
    if base=='raven_lesser':
        for a in _cards(len(vs),50):
            sc=LS[gi[max(vs[a].groups,key=lambda x:x.weight).group].split('.')[0]]
            b=sum((k.data[a+j].co for j in range(5)),Vector())/5
            for j in range(50): k.data[a+j].co=b+(k.data[a+j].co-b)*sc

# ---------------------------------------------------------------- v65e perched body shape ('slim' shape key, value = pose 'slim')
# Perched ravens read slim and upright from the front (folded wings flush with the flanks, chest fullest, belly narrower,
# head narrower than the shoulders with a flat crown, eyes on the sides, a massive wedge bill, feathered thighs, stout legs).
# Flight keeps the v65d shape (slim=0); perched clips slim=1; takeoff/land ease between. Lateral factor KY(x) along the rest body axis.
KY=[(-.30,.70),(-.09,.68),(-.04,.71),(.02,.78),(.06,.80),(.10,.80),(.13,.84),(.40,.84)]
def _pl(T,x):
    if x<=T[0][0]: return T[0][1]
    for (a,u),(b,w) in zip(T,T[1:]):
        if x<=b: return u+(w-u)*(x-a)/(b-a)
    return T[-1][1]
def _zc(x): return _pl([(st[0],st[1]) for st in ST],x)
CROWN=float(os.environ.get('RAVEN_CROWN',.80)); BEAK_W=1.34; BEAK_D=1.12; HK_L=1.4; LEG_R=1.45; TR_R=1.3
EYE_C=Vector((.203,.0235,.067)); IRIS_O=Vector((.0018,.0028,.0004))   # eye sphere flush with the head side (|y| .0303 vs head .0302); iris faces sideways -> only a sliver from the front
def T_body(c):
    c=c.copy(); k=_pl(KY,c.x); c.y*=k
    if c.x>.14:
        zc=_zc(min(c.x,.228)); f=smoothstep(.14,.16,c.x)
        if c.z>zc: c.z=zc+(c.z-zc)*(1-(1-CROWN)*f)
    return c
def T_beak(c,UPL):
    c=c.copy(); t=min(1,max(0,(c.x-.204)/.095)); zc=_pl([(u[0],u[1]) for u in UPL],c.x)
    c.y*=BEAK_W-(BEAK_W-1)*t; c.z=zc+(c.z-zc)*(BEAK_D-(BEAK_D-1)*t); return c
def _rings(vs,n,f,key=None):
    co=[v.co for v in vs] if key is None else [d.co for d in key.data]
    out=[]
    for a in range(0,len(co),n):
        b=sum((co[a+j] for j in range(n)),Vector())/n
        out+=[b+(co[a+j]-b)*f for j in range(n)]
    return out
for o in list(D.objects):
    if o.type!='MESH' or not o.name.startswith('raven'): continue
    base=o.name.split('.')[0]; vs=o.data.vertices
    kinds={'raven_body':'body','raven_coat':'body','raven_breast':'body','raven_scapulars':'body','raven_shoulder':'body','raven_hackles':'hack',
           'raven_bristles':'brist','raven_eyes':'eye','raven_iris':'iris','raven_beak':'beak','raven_jaw':'jaw','raven_trouser':'trouser',
           'raven_tarsus':'ring8','raven_toes':'ring6','raven_legfeath':'lf'}
    kd=kinds.get(base)
    if kd is None: continue
    if not o.data.shape_keys: o.shape_key_add(name='Basis')
    kb=o.data.shape_keys.key_blocks; src=kb['fold'] if 'fold' in kb else kb['Basis']; k=o.shape_key_add(name='slim',from_mix=False)
    S0=[d.co.copy() for d in src.data]; B0=[d.co.copy() for d in kb['Basis'].data]
    if kd=='body': new=[T_body(c) for c in S0]
    elif kd=='beak': new=[T_beak(c,UP) for c in S0]
    elif kd=='jaw': new=[T_beak(c,LO) for c in S0]
    elif kd=='brist':   # 7 cards: lifted ~7 deg tip-up and fanned out so they read as a bristle tuft at the bill base from the front
        n=len(S0)//7; new=[]; ca,sa=math.cos(math.radians(7)),math.sin(math.radians(7))
        for kk in range(7):
            cs=S0[kk*n:(kk+1)*n]; b=min(cs,key=lambda c:c.x)
            for c in cs:
                dx,dz=c.x-b.x,c.z-b.z; new.append(Vector((b.x+dx*ca-dz*sa,c.y*BEAK_W*1.12,b.z+dx*sa+dz*ca+.0015)))
    elif kd in ('eye','iris'):
        new=[]
        for c in S0:
            sgn=1 if c.y>0 else -1; old=Vector((.204,sgn*.0245,.068))+(Vector((.0035,sgn*.0053,.0005)) if kd=='iris' else Vector())
            nc=Vector((EYE_C.x,sgn*EYE_C.y,EYE_C.z))+(Vector((IRIS_O.x,sgn*IRIS_O.y,IRIS_O.z)) if kd=='iris' else Vector()); new.append(c-old+nc)
    elif kd=='hack':
        gi={g.index:g.name for g in o.vertex_groups}; new=[]
        for i,c in enumerate(S0):
            bn=gi[max(vs[i].groups,key=lambda x:x.weight).group]; b=ARM.data.bones[bn].head_local
            q=b+(c-b)*HK_L; q.y*=1.15; new.append(q)
    elif kd=='trouser':
        bn=o.vertex_groups[0].name; b=ARM.data.bones[bn]; h=b.head_local; ax=(b.tail_local-h).normalized(); new=[]
        for c in S0:
            p=h+ax*(c-h).dot(ax); r=c-p; q=p+r*TR_R; q+=ax*.006*smoothstep(.3,1.,(c-h).dot(ax)/b.length); new.append(q)   # fuller, reaching a bit further down
    elif kd=='ring8': new=_rings(vs,8,LEG_R,src)
    elif kd=='ring6': new=_rings(vs,6,LEG_R,src)
    elif kd=='lf':   # basis = collapsed card, slim = full card
        new=S0[:]
        for a in range(0,len(vs),30):
            b=sum((S0[a+j] for j in range(5)),Vector())/5
            for j in range(30):
                c=b+(S0[a+j]-b)*.03; kb['Basis'].data[a+j].co=c; vs[a+j].co=c
        B0=[d.co.copy() for d in kb['Basis'].data]
    # key = basis + (T(src) - src): with fold keys present the slim delta rides on top of the folded shape
    for i in range(len(vs)): k.data[i].co=B0[i]+(new[i]-S0[i]) if kd!='lf' else new[i]
    print('SLIM key',o.name,kd,len(vs))
# v65g: 'hopcov' shape key on raven_wing.L/R = wing_parts(alt=True) (value = pose 'hopcov', only the hop clip uses it)
for S,sg in (('L',1),('R',-1)):
    o=D.objects['raven_wing.'+S]; Va,_,_,_=merge(wing_parts(sg,S,alt=True)); assert len(Va)==len(o.data.vertices)
    if not o.data.shape_keys: o.shape_key_add(name='Basis')
    k=o.shape_key_add(name='hopcov',from_mix=False)
    for j,c in enumerate(Va): k.data[j].co=Vector(c)
    Vb,_,_,_=merge(wing_parts(sg,S)); kb0=o.data.shape_keys.key_blocks['Basis']
    print('HOPCOV',S,len(Va),'basis drift',round(max((Vector(c)-kb0.data[j].co).length for j,c in enumerate(Vb)),6))
out=sys.argv[sys.argv.index('--')+1]
bpy.ops.wm.save_as_mainfile(filepath=out)
print('BUILD OK', len(ARM.data.bones),'bones')
