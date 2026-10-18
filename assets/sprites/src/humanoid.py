# Shared procedural humanoid rig for player/NPCs. blender -b -P humanoid.py -- <out_dir> <preset>
# Renders 5 directions (S,SE,E,NE,N; mirror x for SW,W,NW) into out/dirs/<d>/ with own atlas, top frames.json lists them.
import bpy, sys, math, os, json
sys.path.insert(0,'/workspace/lifecraft/art/sprites/tools'); import spritekit as K
a=sys.argv[sys.argv.index('--')+1:]; out,preset=a[0],a[1]
P={'player':dict(cloak=(.08,.17,.18),skin=(.62,.45,.36),trim=(.75,.55,.25),hood=True,weapon='sword',lantern=True,
        clips=[('idle',4,6,1),('walk',8,10,1),('run',6,12,1),('attack',6,14,0),('hurt',3,10,0),('victory',6,8,0),('injured',6,8,1)]),
   'moss':dict(cloak=(.1,.12,.08),skin=(.55,.42,.34),trim=(.35,.4,.2),hood=True,weapon='staff',lantern=True,raven=True,
        clips=[('idle',6,5,1),('talk',6,8,1)]),
   'villager_a':dict(cloak=(.28,.2,.12),skin=(.66,.5,.4),trim=(.5,.42,.3),hood=False,hat=True,weapon=None,lantern=False,clips=[('idle',4,5,1),('talk',6,8,1)]),
   'villager_b':dict(cloak=(.32,.12,.1),skin=(.6,.44,.35),trim=(.7,.65,.55),hood=False,scarf=True,weapon='pitchfork',lantern=False,clips=[('idle',4,5,1),('talk',6,8,1)])}[preset]
K.reset(); K.lights(key_e=3.4,fill_e=1.5,rim_e=3.4); K.camera(target=(0,0,.9),ortho=2.3)
cl=K.mat('cloak',P['cloak'],rough=.8,noise=.3,noise_scale=20,col2=tuple(c*1.5 for c in P['cloak']))
sk=K.mat('skin',P['skin'],rough=.6); tr=K.mat('trim',P['trim'],rough=.35,metal=.8); dk=K.mat('dark',(.06,.05,.05),rough=.7)
steel=K.mat('steel',(.6,.62,.66),rough=.25,metal=1,emit=(1,.8,.5),es=.15); wood=K.mat('wood',(.25,.15,.08),rough=.7)
lamp=K.mat('lamp',(1,.7,.3),emit=(1,.65,.3),es=8)
def J(name,parent,loc):
    e=bpy.data.objects.new(name,None); bpy.context.scene.collection.objects.link(e); e.parent=parent; e.location=loc; return e
def cap(parent,length,r,m,r2=None,off=(0,0,0)):
    bpy.ops.mesh.primitive_cone_add(vertices=12,radius1=r,radius2=r2 if r2 else r*.85,depth=length,location=(0,0,0)); o=bpy.context.object
    K.obj_mat(o,m); K.smooth(o); o.parent=parent; o.location=(off[0],off[1],-length/2+off[2]); return o
def ball(parent,r,m,loc=(0,0,0),sc=(1,1,1)):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=14,ring_count=8,radius=r); o=bpy.context.object; o.scale=sc; K.obj_mat(o,m); K.smooth(o); o.parent=parent; o.location=loc; return o
root=J('root',None,(0,0,0)); hips=J('hips',root,(0,0,.92)); torso=J('torso',hips,(0,0,0))
bpy.ops.mesh.primitive_cone_add(vertices=14,radius1=.2,radius2=.15,depth=.55); t=bpy.context.object; K.obj_mat(t,cl); K.smooth(t); t.parent=torso; t.location=(0,0,.27)
ball(torso,.13,tr,(0,0,0),(1.3,.9,.4))  # belt
neck=J('neck',torso,(0,0,.56)); head=J('head',neck,(0,0,0))
ball(head,.11,sk,(0,-.01,.11))
for sx in (-1,1): ball(head,.018,dk,(sx*.04,-.1,.13))
if P.get('hood'): ball(head,.14,cl,(0,.02,.14),(1,1.05,1.1)); ball(head,.1,dk,(0,-.06,.13),(.85,.5,.9))
if P.get('hat'):
    bpy.ops.mesh.primitive_cylinder_add(vertices=16,radius=.2,depth=.02); h=bpy.context.object; K.obj_mat(h,wood); h.parent=head; h.location=(0,0,.2)
    bpy.ops.mesh.primitive_cylinder_add(vertices=16,radius=.1,depth=.12); h=bpy.context.object; K.obj_mat(h,wood); h.parent=head; h.location=(0,0,.26)
if P.get('scarf'): ball(neck,.11,tr,(0,0,0),(1,1,.45))
# cloak skirt
bpy.ops.mesh.primitive_cone_add(vertices=16,radius1=.27,radius2=.19,depth=.5); s=bpy.context.object; K.obj_mat(s,cl); K.smooth(s); s.parent=hips; s.location=(0,.01,-.2)
arms={}; legs={}
for sx,n in ((-1,'L'),(1,'R')):
    sh=J('sh'+n,torso,(sx*.21,0,.5)); ball(sh,.07,cl); cap(sh,.3,.055,cl); el=J('el'+n,sh,(0,0,-.3)); cap(el,.27,.045,cl,.04); hd=J('hand'+n,el,(0,0,-.28)); ball(hd,.045,sk); arms[n]=(sh,el,hd)
    th=J('th'+n,hips,(sx*.1,0,-.02)); cap(th,.44,.075,dk,.06); kn=J('kn'+n,th,(0,0,-.44)); cap(kn,.42,.055,dk,.045); ft=ball(kn,.06,wood,(0,-.04,-.44),(1,1.6,.6)); legs[n]=(th,kn)
W=P.get('weapon')
if W=='sword':
    g=J('grip',arms['R'][2],(0,0,0)); bpy.ops.mesh.primitive_cube_add(size=1); b=bpy.context.object; b.scale=(.025,.008,.62); bpy.ops.object.transform_apply(scale=True); K.obj_mat(b,steel); b.parent=g; b.location=(0,-.0,-.4)
    bpy.ops.mesh.primitive_cube_add(size=1); c=bpy.context.object; c.scale=(.14,.03,.025); K.obj_mat(c,tr); c.parent=g; c.location=(0,0,-.08)
elif W in('staff','pitchfork'):
    bpy.ops.mesh.primitive_cylinder_add(vertices=8,radius=.022,depth=1.6); s_=bpy.context.object; K.obj_mat(s_,wood); s_.parent=arms['R'][2]; s_.location=(0,0,.15)
    if W=='pitchfork':
        for k in (-1,0,1): bpy.ops.mesh.primitive_cone_add(vertices=6,radius1=.01,depth=.22); p_=bpy.context.object; K.obj_mat(p_,steel); p_.parent=arms['R'][2]; p_.location=(k*.05,0,1.02)
    else: ball(arms['R'][2],.05,lamp,(0,0,.98))
if P.get('lantern'):
    ln=J('lan',hips,(-.2,-.08,-.02)); bpy.ops.mesh.primitive_cylinder_add(vertices=8,radius=.045,depth=.1); l=bpy.context.object; K.obj_mat(l,lamp); l.parent=ln; l.location=(0,0,-.08)
    ld=bpy.data.lights.new('lanl','POINT'); ld.energy=12; ld.color=(1,.7,.35); lo=bpy.data.objects.new('lanl',ld); bpy.context.scene.collection.objects.link(lo); lo.parent=ln; lo.location=(0,-.05,-.08)
if P.get('raven'):
    rv=J('rv',arms['L'][0],(0,0,.05)); ball(rv,.06,dk,(0,0,.08),(1,1.6,1)); ball(rv,.04,dk,(0,-.08,.12)); bpy.ops.mesh.primitive_cone_add(vertices=6,radius1=.012,depth=.05); bk=bpy.context.object; K.obj_mat(bk,tr); bk.parent=rv; bk.location=(0,-.13,.12); bk.rotation_euler=(math.radians(-90),0,0)
    ball(rv,.008,K.mat('reye',(1,.6,.2),emit=(1,.6,.2),es=6),(.025,-.1,.13))
R_=math.radians
def pose(f,c,u,stance):
    ph=u*6.283; z=.92; tor=(0,0,0); hd=(0,0,0); A={'L':(0,0,0,0),'R':(0,0,0,0)}; Lg={'L':(0,0),'R':(0,0)}; lean=0
    if c=='idle':
        z=.92-.01*math.sin(ph); A={'L':(R_(4*math.sin(ph)),R_(-8),0,R_(-10)),'R':(R_(-4*math.sin(ph)),R_(8),0,R_(-15))}
        if stance=='moss': hd=(R_(-6),0,R_(6*math.sin(ph)))
    elif c in('walk','run','injured'):
        amp=30 if c=='walk' else 50 if c=='run' else 18; z=.92-.03*abs(math.sin(ph))*(2 if c=='run' else 1); lean=R_(12 if c=='run' else 4 if c=='walk' else 14)
        s=math.sin(ph)
        Lg={'L':(R_(amp*s),R_(max(0,-amp*1.2*math.cos(ph)))),'R':(R_(-amp*s),R_(max(0,amp*1.2*math.cos(ph))))}
        if c=='injured': Lg['R']=(R_(-amp*s*.5),R_(10)); z-=.04; tor=(lean,R_(10),0); hd=(R_(15),0,0)
        A={'L':(R_(-amp*.8*s),0,0,R_(-20 if c!='run' else -70)),'R':(R_(amp*.8*s),0,0,R_(-20 if c!='run' else -70))}
        if c=='injured': A['L']=(R_(-30),R_(-20),0,R_(-80))
    elif c=='attack':
        k=u; wind=math.sin(min(k*2,1)*math.pi/2) if k<.4 else 1-((k-.4)/.6)
        sw=-150*wind+60*(1-wind) if k>=.4 else -150*wind
        A={'L':(R_(20),R_(-15),0,R_(-30)),'R':(R_(sw),R_(20),0,R_(-20))}; tor=(R_(10),0,R_(-25*wind+15*(1-wind)))
        Lg={'L':(R_(25),R_(10)),'R':(R_(-20),R_(5))}
    elif c=='hurt':
        k=math.sin(u*math.pi); tor=(R_(-18*k),0,R_(8*k)); hd=(R_(-20*k),0,0); A={'L':(R_(40*k),R_(-30*k),0,R_(-60*k)),'R':(R_(30*k),R_(30*k),0,R_(-50*k))}
    elif c=='victory':
        k=min(1,u*1.6); A={'L':(R_(10),R_(-10),0,R_(-15)),'R':(R_(-170*k),R_(10),0,R_(-10*k))}; hd=(R_(-15*k),0,0); z=.92+.04*math.sin(u*math.pi)
    elif c=='talk':
        g=math.sin(ph); A={'L':(R_(-35-15*g),R_(-15),0,R_(-70)),'R':(R_(-10),R_(10),0,R_(-20))}; hd=(R_(5*g),0,R_(8*math.sin(ph*2)))
    if W in('staff','pitchfork') and c in('idle','talk'): A['R']=(R_(-20),R_(12),0,R_(-60))
    hips.location=(0,0,z); K.key(hips,'location',f,hips.location)
    torso.rotation_euler=(tor[0]+lean,tor[1],tor[2]); torso.keyframe_insert('rotation_euler',frame=f)
    head.rotation_euler=hd; head.keyframe_insert('rotation_euler',frame=f)
    for n,(sh,el,hd_) in arms.items():
        x,y,zz,e=A[n]; sh.rotation_euler=(x,y,zz); el.rotation_euler=(e,0,0); sh.keyframe_insert('rotation_euler',frame=f); el.keyframe_insert('rotation_euler',frame=f)
    for n,(th,kn) in legs.items():
        th.rotation_euler=(Lg[n][0],0,0); kn.rotation_euler=(Lg[n][1],0,0); th.keyframe_insert('rotation_euler',frame=f); kn.keyframe_insert('rotation_euler',frame=f)
DIRS=['S','SE','E','NE','N']; top={'directions':{},'mirror':{'SW':'SE','W':'E','NW':'NE'},'clips':[c[0] for c in P['clips']]}
for di,d in enumerate(DIRS):
    for o in bpy.data.objects: o.animation_data_clear()
    root.rotation_euler=(0,0,R_(45+45*di)); F=1; clips=[]
    for (cn,n,fps,loop) in P['clips']:
        for i in range(n): pose(F+i,cn,i/n if loop else i/max(n-1,1),preset)
        clips.append((cn,F,F+n-1,bool(loop),fps)); F+=n
    for o in bpy.data.objects:
        if o.animation_data and o.animation_data.action:
            for fc in o.animation_data.action.fcurves:
                for k in fc.keyframe_points: k.interpolation='CONSTANT'
    K.render_clips(clips,f'{out}/dirs/{d}',cell=int(os.environ.get('SK_CELL',128)),extra={'height_m':1.8,'direction':d,'thumb_clip':clips[0][0]})
    top['directions'][d]=f'dirs/{d}/frames.json'
json.dump(top,open(f'{out}/directions.json','w'),indent=1); print('HUM DONE',preset)
