# Artbot2 v10: destroyed medieval cottages/farmhouses (buildings/<name>_<n|m|w>). exec'd inside build25d_props.py. W = footprint width (n 6 / m 8 / w 10 m).
from mathutils import Vector as _V
v=kind[4:]; w=W or 8.
stoneB=B.tex('bstone','mossy_stone_wall',(.62,.6,.56),.45)
timberB=pbr('btimber','wood',tint=(.34,.29,.25),dirt=1.,lichen=.6,scale=.9)
charB=pbr('charwood','wood',tint=(.06,.052,.047),dirt=1.,lichen=0.,scale=1.4)
plasterB=B.tex('plasterb','cracked_plaster',(.46,.42,.36),.35)
thatchB=K.mat('thatchrot',(.16,.12,.065),rough=1,noise=.9,noise_scale=24,col2=(.06,.05,.03))
slateB=B.tex('slateb','shingle_roof',(.3,.32,.36),.6)
amber=K.mat('amberwin',(.95,.52,.14),rough=.5,emit=(1,.5,.12),es=3.)
void=K.mat('void',(.012,.01,.01),rough=1)
ashB=K.mat('ashfloor',(.07,.065,.06),rough=1,noise=.8,noise_scale=10,col2=(.02,.018,.016))
emberB=K.mat('ember',(.3,.08,.02),rough=.9,emit=(1,.35,.08),es=2.5)
def soot(m,dark=(.34,.3,.26),sc_=1.0,streak=.5,damp=.45):   # soot/damp blotches + vertical rain streaks multiplied over the albedo
    nt=m.node_tree; b=nt.nodes['Principled BSDF']; L=nt.links.new
    src=b.inputs['Base Color'].links[0].from_socket if b.inputs['Base Color'].links else None
    tc=nt.nodes.new('ShaderNodeTexCoord'); out=None
    for scl,(lo,hi),col in (((sc_,sc_,sc_*streak),(.38,.62),dark),((.35,.35,.35),(.45,.7),(.45,.43,.4))):
        mp=nt.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value=scl; L(tc.outputs['Object'],mp.inputs[0])
        nz=nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value=2.5; nz.inputs['Detail'].default_value=8; L(mp.outputs[0],nz.inputs[0])
        rp=nt.nodes.new('ShaderNodeValToRGB'); rp.color_ramp.elements[0].position=lo; rp.color_ramp.elements[1].position=hi; rp.color_ramp.elements[0].color=(*col,1); rp.color_ramp.elements[1].color=(1,1,1,1); L(nz.outputs['Fac'],rp.inputs[0])
        mx=nt.nodes.new('ShaderNodeMix'); mx.data_type='RGBA'; mx.blend_type='MULTIPLY'; mx.inputs[0].default_value=1 if out is None else damp
        if out is not None: L(out,mx.inputs[6])
        elif src: L(src,mx.inputs[6])
        else: mx.inputs[6].default_value=b.inputs['Base Color'].default_value
        L(rp.outputs[0],mx.inputs[7]); out=mx.outputs[2]
    L(out,b.inputs['Base Color'])
for _m in (stoneB,plasterB,thatchB,slateB): soot(_m)
soot(timberB,(.45,.42,.38))
CUTS=[]
def cut(loc,r,s=(1,1,1),st=.45):
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=3,radius=r,location=loc); c=bpy.context.object; c.name='cut'; c.scale=s
    m=c.modifiers.new('d','DISPLACE'); tx=bpy.data.textures.new('cj','CLOUDS'); tx.noise_scale=.45; m.texture=tx; m.strength=r*st; c.hide_render=True; CUTS.append(c)
def apply_cuts():
    bpy.context.view_layer.update()
    for o in [o for o in sc.objects if o.type=='MESH' and not o.name.startswith(('cut','roof')) and o.data.materials]:   # open roof shells vanish under EXACT booleans; they use gable(hole=True) instead
        bb=[o.matrix_world@_V(c) for c in o.bound_box]; lo=_V((min(p.x for p in bb),min(p.y for p in bb),min(p.z for p in bb))); hi=_V((max(p.x for p in bb),max(p.y for p in bb),max(p.z for p in bb)))
        for c in CUTS:
            R=c.dimensions*.5*1.45; L=c.location
            if all(lo[i]<L[i]+R[i] and hi[i]>L[i]-R[i] for i in range(3)):
                bo=o.modifiers.new('ruin','BOOLEAN'); bo.operation='DIFFERENCE'; bo.object=c; bo.solver='EXACT'
def wallbox(x,y,sx,sy,h,m,z0=0): return B.box((sx,sy,h),(x,y,z0+h/2),m)
def shell(w,d,h,m,th=.35,z0=0):
    wallbox(0,-d/2,w,th,h,m,z0); wallbox(0,d/2,w,th,h,m,z0); wallbox(-w/2,0,th,d,h,m,z0); wallbox(w/2,0,th,d,h,m,z0)
def frame(w,d,h,m,z0=0,sag=0):   # timber framing on the front + sides (posts, rails, braces), sagging
    for i in range(int(w/1.4)+1):
        x=-w/2+i*w/int(w/1.4); B.box((.2,.16,h),(x,-d/2-.12,z0+h/2),m,(0,R_(J(2)+sag*(x/w)),0))
    for z in (z0+.15,z0+h*.5,z0+h-.1): B.box((w+.2,.16,.2),(0,-d/2-.12,z-abs(sag)*.05*(z-z0)),m,(0,R_(sag*.4),0))
    for x in (-w*.33,w*.2): B.box((.15,.13,h*.62),(x,-d/2-.13,z0+h*.5),m,(0,R_(38),0))
    for sx in (-1,1):
        for y in (-d/4,d/4): B.box((.16,.2,h),(sx*(w/2+.12),y,z0+h/2),m,(R_(J(2)),0,0))
def window(x,y,z,ww,hh,lit=False,face='y',shut=True):
    if face=='y':
        B.box((ww+.22,.2,hh+.22),(x,y-.04,z),timberB); B.box((ww,.24,hh),(x,y-.05,z),amber if lit else void)
        if shut: B.box((ww*.5,.05,hh),(x-ww*.6,y-.22,z-.1),timberB,(R_(J(5)),R_(-12),R_(-55)))   # shutter hanging off one hinge
        if not lit and random.random()<.5:
            for k in (-1,1): B.box((ww*1.2,.05,.12),(x,y-.16,z+k*hh*.22),timberB,(0,R_(J(15)),0))
    else:
        s=1 if x>0 else -1; B.box((.2,ww+.22,hh+.22),(x+s*.04,y,z),timberB); B.box((.24,ww,hh),(x+s*.05,y,z),amber if lit else void)
def door(x,y,ww=1.0,hh=2.0,broken=True):
    B.box((ww+.2,.2,hh+.15),(x,y-.04,hh/2),timberB); B.box((ww,.24,hh),(x,y-.05,hh/2),void)
    if broken: B.box((ww,.08,hh*.95),(x+.3,y-.7,.05),timberB,(R_(84),0,R_(25)))   # door fallen outward
def rafters(w,d,h,rh,m,keep=.6,ridge=True,broken_ridge=True):
    n=int(w/.6)+1
    for i in range(n):
        x=-w/2+i*w/(n-1)
        for s in (-1,1):
            if random.random()>keep: continue
            L=math.hypot(d/2,rh); f=1 if random.random()>.3 else random.uniform(.45,.8)
            a=math.atan2(rh,d/2); cx=s*(d/2-L*f/2*math.cos(a)); cz=h+L*f/2*math.sin(a)
            B.box((.14,L*f,.16),(x,cx,cz),m,(-s*a,0,0))
    if ridge:
        if broken_ridge: B.box((w*.45,.18,.18),(-w*.27,0,h+rh),m); B.box((w*.45,.18,.18),(w*.2,0,h+rh*.6),m,(0,R_(-20),0))
        else: B.box((w,.18,.18),(0,0,h+rh),m)
def slump_roof(w,d,h,rh,m,thick=.25):   # a roof slab that has fallen into the shell, one edge still on the wall
    o=B.box((w*.55,d*.62,thick),(J(w*.15),-d*.12,h*.55),m,(R_(-24),R_(J(9)),J(.12)))
    if m is thatchB: d_=o.modifiers.new('d','DISPLACE'); tx=bpy.data.textures.new('t','CLOUDS'); tx.noise_scale=.4; d_.texture=tx; d_.strength=.25
def rubble(cx,cy,r,n,mats):
    for i in range(n):
        x=cx+random.gauss(0,r*.5); y=cy+random.gauss(0,r*.5); m=random.choice(mats)
        if m in (charB,timberB): B.box((random.uniform(1,2.8),.2,.2),(x,y,.15+random.random()*.4),m,(R_(J(25)),R_(J(25)),random.uniform(0,3.1)))
        else: bpy.ops.mesh.primitive_cube_add(size=1,location=(x,y,random.uniform(.05,.35))); o=bpy.context.object; o.scale=(random.uniform(.25,.6),random.uniform(.2,.45),random.uniform(.15,.3)); o.rotation_euler=(R_(J(30)),R_(J(30)),J(3)); K.obj_mat(o,m)
    bpy.ops.mesh.primitive_uv_sphere_add(segments=16,ring_count=8,radius=1,location=(cx,cy,0)); o=bpy.context.object; o.scale=(r,r*.8,r*.28); dd=o.modifiers.new('d','DISPLACE'); tx=bpy.data.textures.new('r','CLOUDS'); tx.noise_scale=.35; dd.texture=tx; dd.strength=.25; K.obj_mat(o,ashB)
def chimney(x,y,h): B.box((.9,.9,h),(x,y,h/2),stoneB); B.box((1.05,1.05,.15),(x,y,h-.05),stoneB)
def embers(n,w,d):
    for i in range(n): bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1,radius=random.uniform(.04,.08),location=(J(w*.35),J(d*.3),.25+random.random()*.3)); K.obj_mat(bpy.context.object,emberB)
d=6.0 if not v.startswith(('farmhouse','longhouse')) else 7.0
B.box((w-.3,d-.3,.06),(0,0,.03),ashB)   # dark interior floor (reads through the holes)
if v=='cottage_burned_out':
    h=3.0; rh=w*.45; shell(w,d,h,plasterB,.3); frame(w,d,h,charB); rafters(w,d,h,rh,charB,.45)
    B.box((.9,.9,.2),(0,0,.1),stoneB); window(-w*.28,-d/2,1.6,.7,.8,lit=False); window(w*.3,-d/2,1.6,.7,.8,lit=True); door(w*.02,-d/2)
    cut((w*.15,-d/2,h+.2),1.6,(1.4,1,1.2)); cut((-w/2,d*.1,h),1.4); embers(10,w,d); rubble(-w*.15,d*.05,1.8,10,[ashB,charB,plasterB])
    size=[w+.6,h+rh+.4,d+.6]
elif v=='cottage_thatch_sunken':
    h=2.8; rh=w*.6; shell(w,d,h,plasterB,.3); frame(w,d,h,timberB,sag=3)
    o=B.gable(w+.9,d+1.2,rh,(0,0,h),thatchB,hole=True); dd=o.modifiers.new('d','DISPLACE'); tx=bpy.data.textures.new('t','CLOUDS'); tx.noise_scale=.5; dd.texture=tx; dd.strength=.3
    B.endwall(w,d,rh-.05,(0,0,h),plasterB); slump_roof(w,d,h,rh,thatchB,.35); rafters(w,d,h,rh,timberB,.3,False)
    window(-w*.28,-d/2,1.5,.6,.7,lit=True); door(w*.25,-d/2,broken=False); cut((w/2,-d/2,h*.7),1.3,(1,1,1.3))
    rubble(w/2+.6,-d/2-.4,1.2,6,[plasterB,timberB]); size=[w+.9,h+rh+.3,d+1.2]
elif v=='cottage_stone_gutted':
    h=3.0; rh=w*.5; shell(w,d,h,stoneB,.5); B.endwall(w,d,rh-.05,(0,0,h),stoneB); rafters(w,d,h,rh,charB,.3)
    chimney(-w/2+.5,0,h+rh+.8); window(-w*.25,-d/2,1.6,.7,.9,lit=True,shut=False); window(w*.25,-d/2,1.6,.7,.9,shut=False); door(0,-d/2)
    cut((w*.35,-d/2,h+.4),1.5,(1.3,1.2,1.3)); cut((w/2,0,h+rh*.6),1.8,(1,2,1)); rubble(w*.3,-d/2-1.0,1.6,14,[stoneB,charB]); embers(4,w,d)
    size=[w+.6,h+rh+1.2,d+2.0]
elif v=='croft_collapsed':
    h=2.2; rh=w*.32; wallbox(0,d/2,w,.55,h,stoneB); wallbox(-w/2,0,.55,d,h,stoneB); wallbox(w/2,0,.55,d,h,stoneB)
    wallbox(-w*.3,-d/2,w*.4,.55,h*.45,stoneB); wallbox(w*.35,-d/2,w*.3,.55,h*.8,stoneB)   # front wall mostly fallen outward
    o=B.gable(w+.6,d+.8,rh,(0,0,h),thatchB); o.rotation_euler=(R_(-14),R_(4),0); o.location=(0,.4,h-.35)
    dd=o.modifiers.new('d','DISPLACE'); tx=bpy.data.textures.new('t','CLOUDS'); tx.noise_scale=.5; dd.texture=tx; dd.strength=.35
    window(-w/2,d*.1,1.2,.5,.5,lit=True,face='x'); rubble(-w*.05,-d/2-1.1,2.0,22,[stoneB]); cut((w*.1,-d/2,h),1.2,(1.4,1,1))
    size=[w+.6,h+rh+.3,d+2.6]
elif v=='longhouse_ruined':
    h=2.6; rh=w*.38; shell(w,d,1.2,stoneB,.55); shell(w,d,h-1.2,timberB,.25,1.2); frame(w,d,h-1.2,timberB,1.2)
    B.gable(w+.8,d+1.0,rh,(0,0,h),slateB,hole=True); B.endwall(w,d,rh-.05,(0,0,h),timberB)
    cut((0,-d*.15,h+rh*.6),w*.22,(1.3,1.6,1)); cut((w/2,0,h*.8),1.4,(1,1.3,1.2)); rafters(w,d,h,rh,charB,.5,False)
    for i,x in enumerate((-w*.35,-w*.1,w*.18)): window(x,-d/2,1.9,.6,.55,lit=(i==0))
    door(w*.38,-d/2); slump_roof(w,d,h+.5,rh,slateB,.12); rubble(w/2+.8,0,1.6,12,[stoneB,timberB]); size=[w+.8,h+rh+.3,d+1.2]
elif v=='farmhouse_burned':
    # v11: variants differ beyond width -> n: collapse on the right, chimney left end; m: collapse left, chimney right; w: front corner gone, chimney mid-back + burned lean-to
    var={1:'n',2:'m',3:'w'}.get(seed,'m'); cs=1 if var=='n' else -1
    h=5.6; rh=w*.42; shell(w,d,2.8,stoneB,.45); shell(w,d,2.8,plasterB,.3,2.8); frame(w,d,2.8,charB,2.8)
    rafters(w,d,h,rh,charB,{'n':.5,'m':.35,'w':.22}[var])
    if var=='w': chimney(0,d/2-.45,h+rh+.9)
    else: chimney(-cs*(w/2-.45),d*.15,h+rh+.6)
    B.box((w-.5,d-.5,.15),(J(.4),.2,2.6),charB,(R_(9),R_(cs*7),0))   # upper floor dropped on one side
    for i,x in enumerate((-w*.3,0,w*.28)): window(x,-d/2,1.5,.7,.9,lit=(i==(0 if var=='n' else 2))); window(x,-d/2,4.2,.7,.9,shut=False)
    if var=='w':
        cut((-w*.38,-d/2,h*.6),2.6,(1.2,1.2,1.4)); cut((w*.15,-d/2,h),1.6,(1.4,1,1))
        wallbox(-w/2-1.5,0,.4,d*.8,1.6,stoneB); wallbox(-w/2-.8,-d*.4,1.6,.4,1.2,stoneB); B.box((2.4,d*.8,.12),(-w/2-1.3,0,.9),charB,(R_(6),R_(-25),0))   # burned lean-to
        rubble(-w*.35,-d/2-1.0,2.2,18,[ashB,charB,plasterB,stoneB])
    else:
        cut((cs*w*.2,-d/2,h),2.0,(1.3,1,1.2)); cut((cs*w/2,0,h*.75),1.6,(1,1.5,1)); rubble(cs*w*.3,-d/2-.9,1.8,14,[ashB,charB,plasterB,stoneB])
    embers(14,w,d); size=[w+.6+(2.4 if var=='w' else 0),h+rh+.8,d+2.0]
elif v=='farmhouse_stone_ruined':
    h=5.2; rh=w*.4; shell(w,d,h,stoneB,.5); o=B.gable(w+.7,d+.9,rh,(0,0,h),slateB,hole=True); B.endwall(w,d,rh-.05,(0,0,h),stoneB); chimney(-w/2+.5,d*.2,h+rh+.7)
    for i,x in enumerate((-w*.28,w*.28)): window(x,-d/2,1.6,.8,1.0,lit=(i==1),shut=(i==0)); window(x,-d/2,4.0,.8,1.0,shut=False)
    door(0,-d/2,1.1,2.1,False); B.box((1.6,.5,.15),(0,-d/2-.3,2.4),slateB,(R_(8),0,0))
    wallbox(w/2+1.4,0,.4,d*.7,2.2,stoneB); B.box((2.6,d*.75,.12),(w/2+1.2,0,1.0),slateB,(R_(4),R_(32),0))   # collapsed lean-to roof
    cut((w*.2,-d/2,h+.6),1.6,(1.3,1,1.2)); rubble(w/2+1.6,-d/2-.5,1.5,12,[stoneB,slateB]); size=[w+3.2,h+rh+.9,d+1.6]
elif v=='farmhouse_sagging':
    h1=2.7; h2=2.5; rh=w*.45; shell(w,d,h1,plasterB,.3); frame(w,d,h1,timberB,sag=4)
    up=[]; before=set(sc.objects); shell(w+.6,d+.6,h2,plasterB,.3,h1); frame(w+.6,d+.6,h2,timberB,h1,sag=-5)
    o=B.gable(w+1.4,d+1.4,rh,(0,0,h1+h2),thatchB,hole=True); dd=o.modifiers.new('d','DISPLACE'); tx=bpy.data.textures.new('t','CLOUDS'); tx.noise_scale=2.; dd.texture=tx; dd.strength=.6
    B.endwall(w+.6,d+.6,rh-.05,(0,0,h1+h2),plasterB)
    for i,x in enumerate((-w*.3,w*.3)): window(x,-(d+.6)/2,h1+1.2,.7,.8,lit=(i==0))
    window(-w*.25,-d/2,1.5,.7,.8); door(w*.2,-d/2,broken=False)
    new=[o for o in sc.objects if o not in before]; piv=bpy.data.objects.new('lean',None); sc.collection.objects.link(piv); piv.location=(w/2,0,h1)
    for o in new: o.parent=piv; o.location-=_V((w/2,0,h1))
    piv.rotation_euler=(R_(-3),R_(-5),0)   # upper storey racked over
    B.box((.18,.18,4.2),(-w/2-.9,-d/2-.4,1.9),timberB,(R_(-8),R_(26),0))   # prop beam
    cut((w*.3,-d/2,h1+h2+rh*.5),1.4,(1.2,1,1)); rubble(-w/2-.4,-d/2-1.0,1.3,8,[plasterB,timberB]); size=[w+1.8,h1+h2+rh+.4,d+1.8]
else: raise SystemExit('unknown v10 kind '+kind)
# v12: variants differ beyond width. _w gets a type-specific extra; _n is the mirror image of the layout (collapse side, chimney, door swap)
VAR={1:'n',2:'m',3:'w'}.get(seed,'m')
if v!='farmhouse_burned' and VAR=='w':
    H0=size[1]
    def leanto(sx,hh=1.8,lw=2.4):
        x=sx*(w/2+lw/2); wallbox(x+sx*lw/2,0,.4,d*.75,hh,stoneB); wallbox(x,-d*.37,lw,.4,hh*.6,stoneB)
        B.box((lw+.4,d*.8,.12),(x,0,hh*.55),charB if 'burn' in v else timberB,(R_(5),R_(-sx*24),0)); rubble(x,-d/2-.6,1.0,8,[stoneB,charB,timberB])
    if v=='cottage_burned_out': chimney(-w/2+.45,0,H0-.3); cut((w*.3,d/2,2.6),1.4)
    elif v=='cottage_thatch_sunken': leanto(1); chimney(-w/2+.4,d*.1,H0)
    elif v=='cottage_stone_gutted': chimney(w*.05,d/2-.3,H0-.9); cut((-w*.3,-d/2,1.6),1.5,(1.3,1,1.4)); rubble(-w*.3,-d/2-1.2,1.4,12,[stoneB])
    elif v=='croft_collapsed': leanto(-1,1.4,2.8); B.box((w*.6,d*.7,.2),(w*.1,0,1.0),thatchB,(R_(18),R_(-6),0))
    elif v=='longhouse_ruined': chimney(-w*.1,d*.1,H0+.4); leanto(1,1.6,3.0)
    elif v=='farmhouse_stone_ruined': leanto(-1,2.0,2.2); chimney(w/2-.5,-d*.2,H0)
    elif v=='farmhouse_sagging': leanto(-1,1.6,2.0); chimney(w*.15,d*.3,H0+.3); B.box((.18,.18,4.0),(w/2+.9,-d/2-.4,1.8),timberB,(R_(-8),R_(-26),0))
    size[0]+=2.6
apply_cuts()
if v!='farmhouse_burned' and VAR=='n':
    import mathutils as _mu
    bpy.context.view_layer.update(); _M=_mu.Matrix.Diagonal((-1,1,1,1))
    for o in [o for o in sc.objects if o.parent is None and o.type in('MESH','EMPTY')]: o.matrix_world=_M@o.matrix_world
bpy.context.view_layer.update(); _ms=[o for o in sc.objects if o.type=='MESH' and not o.name.startswith('cut') and o.parent is None]
_pts=[o.matrix_world@_V(c) for o in _ms for c in o.bound_box]; _dx=(min(p.x for p in _pts)+max(p.x for p in _pts))/2; _dy=(min(p.y for p in _pts)+max(p.y for p in _pts))/2
for o in sc.objects:
    if o.parent is None and o.type in('MESH','EMPTY'): o.location.x-=_dx; o.location.y-=_dy
