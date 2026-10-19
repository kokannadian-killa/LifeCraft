# Artbot2 props/trees 2.5D builder (fork of ArtBot build25d.py header+render tail). blender -b -P build25d_props.py -- <out> <kind> <seed>
# blender -b -P build25d.py -- <out_dir> <kind> <variant_seed> [width_m]
import bpy, sys, math, os, random, json
sys.path.insert(0,'/workspace/lifecraft/art/sprites/tools'); import spritekit as K; import bhelp as B
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view
a=sys.argv[sys.argv.index('--')+1:]; out,kind,seed=a[0],a[1],int(a[2]); W=float(a[3]) if len(a)>3 else 0; random.seed(seed); R_=math.radians
os.environ.setdefault('SK_SAMPLES','48'); K.reset(); K.lights(key_e=2.6,fill_e=1.2,rim_e=3.8,cool=(.8,.8,.85)); cam=K.camera(target=(0,0,0),ortho=10,elev=16,dist=60)
sc=bpy.context.scene; sc.cycles.use_denoising=True
def sun(n,pos,e,c):   # camera-relative key so every view's facade reads (billboards: light follows the camera)
    d=bpy.data.lights.new(n,'SUN'); d.energy=e; d.color=c; o=bpy.data.objects.new(n,d); sc.collection.objects.link(o)
    o.rotation_euler=(Vector((0,0,0))-Vector(pos)).to_track_quat('-Z','Y').to_euler()
sun('camkey',(-2,-20,14),2.6,(1,.82,.62)); sun('camfill',(20,-6,6),.7,(.8,.8,.84))   # v10: less blue fill (cut faces read bluish-white)
T=B.tex
plank=T('plank','plank_wall',(.55,.5,.45),.5); siding=T('siding','plank_wall',(.5,.52,.5),.6); shingle=T('shingle','shingle_roof',(.62,.6,.62),.5)
plaster=T('plaster','cracked_plaster',(.6,.58,.54),.4); stone=T('stone','mossy_stone_wall',(.8,.8,.8),.5); door=T('door','wood_door',(.7,.7,.7),1.0)
dk=K.mat('dk',(.04,.04,.05),rough=.8); trim=K.mat('trim',(.16,.14,.13),rough=.7); rust=K.mat('rust',(.3,.14,.07),rough=.8,metal=.4)
warm=K.mat('warmwin',(1,.7,.32),emit=(1,.6,.26),es=6); glass=K.mat('glass',(.05,.06,.08),rough=.15,metal=.3)
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); from pbr_ab2 import pbr
w_=bpy.context.scene.world or bpy.data.worlds.new('w'); bpy.context.scene.world=w_; w_.use_nodes=True; w_.node_tree.nodes['Background'].inputs['Color'].default_value=(.045,.05,.06,1); w_.node_tree.nodes['Background'].inputs['Strength'].default_value=1.0   # soft sky fill -> AO
cast=pbr('castiron','iron',scale=1.5,rust_amt=1.3)   # v9: heavy rust
rust=pbr('rust2','iron',scale=2.,rust_amt=1.35)
mossm=K.mat('mossm',(.025,.05,.012),rough=1,noise=.9,noise_scale=20,col2=(.14,.13,.04))
grime=K.mat('grime',(.05,.045,.035),rough=1,noise=.9,noise_scale=12,col2=(.1,.08,.05))
oldwood=pbr('oldwood','wood',tint=(.6,.55,.5),dirt=1.,lichen=.9,scale=1.3); gstone=pbr('gstone','stone',tint=(.66,.66,.63),dirt=1.,lichen=1.,scale=1.2)   # v9: rotted / soot-stained
cloth=K.mat('cloth',(.32,.08,.06),rough=.95,noise=.8,noise_scale=5,col2=(.12,.09,.07)); bone=K.mat('bonew',(.55,.52,.45),rough=.7)
leaf=pbr('leaf','leaf',scale=1.); leafdead=pbr('leafdead','leaf',paint=(2.5,0,0),scale=1.); bark=pbr('barkt','furrow',scale=1.); barkdead=pbr('barkdead','furrow',tint=(.75,.72,.7),scale=2.)
hedgem=pbr('hedgem','leaf',tint=(.85,.9,.8),scale=1.6); flame=K.mat('flame',(1,.6,.25),emit=(1,.55,.2),es=12)
signred=pbr('signred','iron',paint=(.5,.02,.02),scale=3.,rust_amt=1.6); signw=K.mat('signw',(.75,.72,.65),rough=.7,noise=.7,noise_scale=12,col2=(.35,.2,.1))
size=[0,0,0]; clips=[('idle',1,1,True,1)]; views=['front','34','side','back']; cell=256; J=lambda s:random.uniform(-s,s)
def post(x,y,h,m,r=.06,lean=4): return B.box((r*2,r*2,h),(x,y,h/2),m,(R_(J(lean)),R_(J(lean)),0))
if kind=='fence_picket':
    L=2.4
    for x in (-L/2,L/2): post(x,0,1.3,oldwood,.06)
    for z in (.35,.95): B.box((L,.05,.09),(0,-.07,z+J(.04)),oldwood,(R_(J(2)),R_(J(3)),0))
    for i in range(14):
        if random.random()<.3: continue
        x=-L/2+.1+i*.16; h=random.uniform(.6,1.15); B.box((.09,.03,h),(x,-.11,h/2+.05),oldwood,(0,R_(J(9)),0))
        for z in (.35,.95):
            if z<h: B.cyl(.022,.03,(x,-.135,z),K.mat('nailrust',(.62,.26,.06),rough=.7,metal=.3),6,(R_(90),0,0)); B.box((.06,.004,.035),(x,-.128,z-.03),K.mat('ruststain',(.25,.08,.02),rough=.9))   # bigger rusty nail heads + drip stain (reads at 128 px)
    size=[L,1.3,.3]
elif kind=='fence_rail':
    L=3.0
    for x in (-L/2,0,L/2): post(x,0,1.25,oldwood,.08,6)
    for z in (.45,.95):
        if random.random()<.8: B.box((L,.07,.12),(0,-.1,z),oldwood,(0,R_(J(6)),0))
    B.box((L*.5,.07,.12),(L*.3,-.2,.15),oldwood,(R_(70),R_(10),0))   # fallen rail
    size=[L,1.25,.5]
elif kind=='fence_iron':
    L=2.4; B.box((L,.3,.35),(0,0,.17),gstone)
    for x in (-L/2,L/2): B.box((.3,.3,1.8),(x,0,.9),gstone); B.box((.36,.36,.12),(x,0,1.86),gstone)
    for i in range(13):
        x=-L/2+.25+i*.16; b=J(8) if random.random()<.3 else J(1.5); h=1.4
        if random.random()<.25: continue
        b=b*2.2 if abs(b)>2 else b
        B.box((.025,.025,h),(x,0,.35+h/2),cast,(0,R_(b),0)); bpy.ops.mesh.primitive_cone_add(vertices=4,radius1=.04,depth=.14,location=(x+math.sin(R_(b))*h,0,.35+h+.06)); K.obj_mat(bpy.context.object,cast)
    for z in (.5,1.55): B.box((L-.3,.03,.04),(0,0,z),cast)
    size=[L,1.92,.3]
elif kind=='lamp_post':
    cast=pbr('lampiron','iron',rust_amt=.7,scale=1.5,matte=1.)
    h=4.2; B.box((.4,.4,.3),(0,0,.15),gstone); B.cyl(.07,h,(0,0,h/2),cast,10,(R_(4),0,0),r2=.05)
    for i in range(9): B.box((random.uniform(.03,.08),random.uniform(.03,.08),.005),(J(.5),-.3+J(.4),.31 if i<3 else .01),glass,(0,0,J(3)))   # smashed lantern glass on base/ground
    top=(0,-math.sin(R_(4))*h,h); B.box((.7,.05,.05),(0,top[1]-.25,h-.1),cast)
    B.cyl(.18,.45,(0,top[1]-.55,h-.35),cast,6,r2=.12); B.cyl(.12,.3,(0,top[1]-.55,h-.38),flame,6); bpy.ops.mesh.primitive_cone_add(vertices=6,radius1=.24,depth=.22,location=(0,top[1]-.55,h-.05)); K.obj_mat(bpy.context.object,cast)
    for i in range(3): B.box((.02,.02,.4),(J(.1),top[1]-.55+J(.1),h-.75),cast,(R_(J(20)),0,0))
    size=[.8,h+.1,.9]
elif kind=='well':
    gstone=pbr('wellstone','stone',tint=(.32,.31,.29),dirt=1.,lichen=1.,scale=1.2)
    r=1.0; bpy.ops.mesh.primitive_cylinder_add(vertices=14,radius=r,depth=.9,location=(0,0,.45),end_fill_type='NOTHING'); o=bpy.context.object; md=o.modifiers.new('s','SOLIDIFY'); md.thickness=.25; K.obj_mat(o,gstone)
    B.cyl(r*.75,.05,(0,0,.3),K.mat('wellwater',(.01,.015,.01),rough=.05))
    for i in range(4): B.box((.3,.25,.22),(math.cos(i*1.6)*r,math.sin(i*1.6)*r,.95),gstone,(0,0,i))
    for x in (-r*.9,r*.9): post(x,0,2.3,oldwood,.08,3)
    B.gable(2.6,1.6,.7,(0,0,2.25),shingle,hole=True)
    for i in range(6): B.box((.3,.2,.02),(J(1.2),-1.0+J(.4),.02),shingle,(R_(J(10)),R_(J(10)),J(3)))   # fallen shingles
    B.cyl(.16,.28,(-1.1,-.6,.14),oldwood,10,(R_(80),0,R_(30)),r2=.13)   # dropped bucket; B.cyl(.07,1.8,(0,0,1.75),oldwood,8,(0,R_(90),0))
    [ (bpy.ops.mesh.primitive_torus_add(major_radius=.05,minor_radius=.016,location=(.2,0,1.72-k*.075),rotation=(0,0,R_(90*(k%2)))), K.obj_mat(bpy.context.object,K.mat('chainrust',(.42,.17,.05),rough=.6,metal=.5))) for k in range(15) ]; B.cyl(.17,.3,(.2,0,.6),oldwood,10,r2=.14); B.box((.04,.8,.04),(1.05,0,1.75),cast)
    size=[2.6,3.0,2.2]
elif kind=='market_stall':
    w=3.0; d=1.8
    for x in (-w/2,w/2):
        for y in (-d/2,d/2): post(x,y,2.4 if y<0 else 2.0,oldwood,.07,6)
    B.box((.14,.14,1.2),(w/2+.5,-d/2-.3,.07),oldwood,(R_(88),0,R_(30)))   # fallen roof pole
    B.box((w,d*.6,.08),(0,-d*.2,.9),oldwood,(R_(3),0,0)); B.box((w,.06,.85),(0,-d/2,.45),oldwood)
    # draped, sagging, torn awning: subdivided grid, catenary sag between the 4 posts, ragged front hem, holes
    import bmesh as _bm
    me=bpy.data.meshes.new('awn'); bm=_bm.new(); nx,ny=28,18; aw,ad=w+.3,d+.5; V={}
    for i in range(nx+1):
        for j in range(ny+1):
            u,v=i/nx,j/ny; x=-aw/2+u*aw; y=-ad/2-.1+v*ad
            z=2.0+ .4*v - .32*math.sin(math.pi*u)*(.4+.6*math.sin(math.pi*v)) - (.25*(1-v)**3) + J(.015)
            if j==0: z-=random.uniform(.05,.35)   # ragged hem hangs lower
            V[i,j]=bm.verts.new((x,y,z))
    for i in range(nx):
        for j in range(ny):
            if (j<4 and random.random()<.4) or random.random()<.08: continue   # tears + moth holes
            bm.faces.new((V[i,j],V[i+1,j],V[i+1,j+1],V[i,j+1]))
    for v in [v for v in bm.verts if not v.link_faces]: bm.verts.remove(v)
    bm.to_mesh(me); bm.free(); o=bpy.data.objects.new('awn',me); sc.collection.objects.link(o); md=o.modifiers.new('s','SOLIDIFY'); md.thickness=.012
    for f in o.data.polygons: f.use_smooth=True
    K.obj_mat(o,K.mat('cloth2',(.25,.008,.01),rough=.85,noise=.6,noise_scale=7,col2=(.15,.005,.008)))
    for i in range(7):   # hanging torn strips
        x=-w/2+random.uniform(0,w); L=random.uniform(.3,.7); B.box((.08+J(.03),.01,L),(x,-ad/2-.1,2.0-L/2-.15),cloth,(R_(J(6)),R_(J(10)),0))
    for i in range(14):   # rotting produce heaps
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2,radius=random.uniform(.06,.11),location=(-1.3+i*.2+J(.05),-d*.3+J(.15),1.0)); K.obj_mat(bpy.context.object,K.mat(f'rot{i%4}',[(.35,.08,.04),(.3,.25,.06),(.12,.16,.05),(.25,.12,.18)][i%4],rough=.9,noise=.8,noise_scale=12,col2=(.08,.06,.03)))
    for x in (-1.0,.2): B.box((.45,.32,.25),(x,-d*.25,1.08),oldwood,(0,0,J(.2)))   # crates
    for i in range(3): bpy.ops.mesh.primitive_uv_sphere_add(radius=.22,location=(w/2-.4-i*.45,.3,.22)); o=bpy.context.object; o.scale=(1,1,1.3); K.obj_mat(o,K.mat('sack',(.36,.3,.2),rough=1,noise=.8,noise_scale=9,col2=(.15,.12,.08)))
    for i in range(6): B.cyl(.012,.35,(-1.2+i*.5,-d/2+.1,1.95),K.mat('rope',(.3,.24,.15),rough=1),5); bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1,radius=.08,location=(-1.2+i*.5,-d/2+.1,1.72)); bpy.context.object.scale=(.7,.7,1.6); K.obj_mat(bpy.context.object,K.mat('herbs',(.15,.12,.05) if i%2 else (.08,.07,.07),rough=1))
    for i in range(4): B.cyl(.06,.16,(.8+i*.14,-d*.35,1.02),K.mat(f'jar{i%2}',(.15,.2,.12) if i%2 else (.25,.18,.1),rough=.15,metal=.1),10)
    B.cyl(.09,.25,(w/2-.1,-d/2,1.8),cast,6); B.cyl(.06,.15,(w/2-.1,-d/2,1.8),flame,6)
    for i in range(3): B.box((.4,.3,.3),(w/2+.3,-d/2+i*.5,.15+(i==2)*.3),oldwood,(0,0,J(.3)))
    size=[w+.6,2.6,d+.6]
elif kind=='cart':
    B.box((2.2,1.2,.08),(0,0,.75),oldwood,(0,R_(-8),R_(2)))
    for y in (-.6,.6): B.box((2.2,.05,.4),(0,y,.95),oldwood,(0,R_(-8),0))
    B.box((.05,1.2,.35),(1.1,0,1.05),oldwood,(0,R_(-25),0))
    for y,brk in ((-.68,False),(.68,True)):
        bpy.ops.mesh.primitive_torus_add(major_radius=.55,minor_radius=.05,location=(-.2,y,.55 if not brk else .35),rotation=(R_(90),0,0) if not brk else (R_(70),R_(20),0)); K.obj_mat(bpy.context.object,oldwood)
        for k in range(8 if not brk else 5): B.box((.04,.04,1.05),(-.2,y,.55 if not brk else .35),oldwood,(R_(90) if False else 0,R_(k*22.5),0) if not brk else (R_(-20),R_(k*30),0))
    for x in (1.3,): B.box((1.8,.08,.08),(x+.6,-.3,.25),oldwood,(0,R_(15),R_(8))); B.box((1.8,.08,.08),(x+.6,.3,.2),oldwood,(0,R_(17),R_(-6)))
    size=[3.6,1.3,1.5]
elif kind=='barrel':
    oldwood=pbr('barrelwood','wood',tint=(.3,.27,.24),dirt=.9,scale=1.6)
    for i,(x,y,tip) in enumerate([(0,0,0),(.7,.15,0),(-.35,-.7,90)]):
        rot=(R_(tip),0,J(1)); z=.45 if tip==0 else .32
        o=B.cyl(.32,.9,(x,y,z),oldwood,16,rot); o.scale=(1,1,1)
        for hz in (-.3,.3): B.cyl(.335,.05,(x,y+(hz if tip else 0),z+(0 if tip else hz)),rust,16,rot)
    B.box((.05,.3,.02),(-.1,-1.1,.02),oldwood,(0,0,.6))
    for i in range(7): B.box((.09,.025,random.uniform(.4,.8)),(J(.9),-1.0+J(.35),.02),oldwood,(R_(88),0,J(3)))   # burst staves
    for i in range(2): bpy.ops.mesh.primitive_torus_add(major_radius=.33,minor_radius=.015,location=(.6+i*.3,-.9,.02)); o=bpy.context.object; o.rotation_euler=(R_(J(8)),R_(J(8)),0); K.obj_mat(o,rust)   # loose hoops
    bpy.ops.mesh.primitive_cylinder_add(vertices=20,radius=.5,depth=.004,location=(.2,-1.,.004)); o=bpy.context.object; o.scale=(1.4,.8,1); K.obj_mat(o,K.mat('spill',(.02,.015,.01),rough=.08))   # dark spill
    size=[1.6,.9,1.6]
elif kind.startswith('gravestone'):
    v=kind[-1]
    if v=='a': B.box((.6,.18,.9),(0,0,.45),gstone,(R_(J(8)),R_(J(10)),0)); bpy.ops.mesh.primitive_cylinder_add(vertices=16,radius=.3,depth=.18,location=(0,0,.9),rotation=(R_(90),0,0)); K.obj_mat(bpy.context.object,gstone)
    elif v=='b': B.box((.14,.14,1.3),(0,0,.65),gstone,(R_(J(6)),R_(J(12)),0)); B.box((.6,.14,.14),(0,0,1.0),gstone,(0,R_(J(6)),0))
    else:
        B.box((.7,.2,.55),(0,0,.27),gstone,(R_(12),R_(J(6)),0)); B.box((.6,.2,.4),(.25,-.35,.06),gstone,(R_(80),0,R_(30)))   # snapped, top fallen
    bpy.ops.mesh.primitive_uv_sphere_add(segments=12,ring_count=8,radius=1,location=(0,-.7,-.02)); c=bpy.context.object; c.scale=(.32,.6,.07); d_=c.modifiers.new('d','DISPLACE'); tx=bpy.data.textures.new('n','CLOUDS'); tx.noise_scale=.15; d_.texture=tx; d_.strength=.04; K.obj_mat(c,K.mat('dampearth',(.022,.017,.012),rough=.55,noise=.7,noise_scale=9,col2=(.04,.03,.02)))   # sunken grave mound: dark damp earth
    dg=K.mat('deadgrass',(.2,.16,.08),rough=.95,noise=.6,noise_scale=20,col2=(.1,.08,.04))
    for i in range(70):   # sparse dead grass tufts on and around the mound
        a_=random.uniform(0,6.28); rr=random.uniform(.0,1.0)**.6; x=math.cos(a_)*.45*rr; y=-.7+math.sin(a_)*.75*rr
        bpy.ops.mesh.primitive_cone_add(vertices=3,radius1=.012,radius2=0,depth=random.uniform(.06,.16),location=(x,y,.05),rotation=(R_(J(35)),R_(J(35)),0)); K.obj_mat(bpy.context.object,dg)
    size=[1.0,1.35,2.0]
elif kind=='hedge_dead' or kind=='hedge_live':
    L=3.0; m=hedgem if kind=='hedge_live' else barkdead; bark=barkdead
    for i in range(26 if kind=='hedge_live' else 0):
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=3,radius=random.uniform(.35,.55),location=(J(L/2),J(.25),random.uniform(.4,1.1))); c=bpy.context.object
        d_=c.modifiers.new('d','DISPLACE'); tx=bpy.data.textures.new('n','CLOUDS'); tx.noise_scale=.2; d_.texture=tx; d_.strength=.25; d2=c.modifiers.new('d2','DISPLACE'); t2=bpy.data.textures.new('n2','VORONOI'); t2.noise_scale=.05; d2.texture=t2; d2.strength=.06; [setattr(f,'use_smooth',True) for f in c.data.polygons]; K.obj_mat(c,leaf if random.random()<.4 else (hedgem if random.random()<.6 else leafdead))
    if kind=='hedge_dead':
        for i in range(70):
            x=J(L/2); a=random.uniform(0,6.28); B.cyl(.015,random.uniform(.6,1.4),(x,J(.25),.6),bark,5,(R_(J(45)),R_(J(45)),a))
        for i in range(12):
            bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2,radius=random.uniform(.12,.25),location=(J(L/2),J(.2),random.uniform(.1,.5))); c=bpy.context.object; c.scale=(1.4,1,.45); K.obj_mat(c,K.mat('deadleaf',(.18,.13,.07),rough=1,noise=.9,noise_scale=12,col2=(.08,.06,.04)))
    size=[L+.6,1.5,.9]
elif kind=='mailbox':
    post(0,0,1.1,oldwood,.05,14); B.box((.25,.5,.25),(0,0,1.15),rust,(R_(J(8)),R_(8),R_(J(5))))
    for i in range(6): B.cyl(.012,.03,(.126,J(.2),1.2+J(.08)),dk,6,(0,R_(90),0))   # shot through; B.cyl(.125,.5,(0,0,1.27),rust,12,(R_(90),0,0))
    B.box((.24,.02,.2),(0,-.3,1.12),rust,(R_(60),0,0)); B.box((.02,.05,.2),(.14,.05,1.35),signred,(0,R_(-40),0))
    size=[.5,1.4,.7]
elif kind=='power_pole':
    h=9.0; B.cyl(.14,h,(0,0,h/2),T('pole','tree_bark',(.4,.35,.3),2),10,(R_(3),R_(-2),0),r2=.11)
    B.box((2.4,.12,.12),(0,0,h-.6),oldwood,(0,R_(13),0)); B.box((.9,.1,.1),(-.35,0,h-1.4),oldwood,(0,R_(-3),0)); B.box((.7,.1,.1),(.55,0,h-1.75),oldwood,(0,R_(-55),0))   # sagging + snapped crossarm
    for x in (-1.0,-.35,.35,1.0): B.cyl(.05,.16,(x,0,h-.45),K.mat('insul',(.12,.18,.14),rough=.2),8)
    B.cyl(.25,.6,(.3,.2,h-2.2),K.mat('xfmr',(.2,.21,.2),rough=.6,metal=.7,noise=.8,noise_scale=5,col2=(.3,.12,.05)),12)
    for x in (-1.0,-.35,.35,1.0):
        for s in (-1,1):
            p0=Vector((x,0,h-.4)); p1=Vector((x+J(.2),s*2.2,h-1.4+(-2.5 if (x==1.0 and s>0) else 0)))
            for k in range(6):
                a_=p0.lerp(p1,k/6); b_=p0.lerp(p1,(k+1)/6); sag=lambda t:-.6*4*t*(1-t)
                a_.z+=sag(k/6); b_.z+=sag((k+1)/6); mid=(a_+b_)/2; dv=b_-a_
                bpy.ops.mesh.primitive_cylinder_add(vertices=4,radius=.012,depth=dv.length,location=mid); o=bpy.context.object; o.rotation_euler=dv.to_track_quat('Z','Y').to_euler(); K.obj_mat(o,dk)
    size=[3,h,4]
elif kind=='stop_sign':
    h=2.4; B.box((.07,.07,h),(0,.06,h/2),cast,(R_(-7),R_(-9),0))
    bpy.ops.mesh.primitive_cylinder_add(vertices=8,radius=.42,depth=.03,location=(0,-.06,h-.15),rotation=(R_(90),0,R_(22.5))); o=bpy.context.object; o.rotation_euler=(R_(90),R_(22.5),R_(6)); K.obj_mat(o,signw)
    bpy.ops.mesh.primitive_cylinder_add(vertices=8,radius=.38,depth=.035,location=(0,-.065,h-.15)); o=bpy.context.object; o.rotation_euler=(R_(90),R_(22.5),R_(6)); K.obj_mat(o,signred)
    for t,z,sz in (('ARRÊT',h-.06,.17),('STOP',h-.27,.21)):
        bpy.ops.object.text_add(location=(0,-.09,z),rotation=(R_(90),0,R_(6))); tob=bpy.context.object; tob.data.body=t; tob.data.size=sz; tob.data.align_x='CENTER'; tob.data.align_y='CENTER'; tob.data.extrude=.004; K.obj_mat(tob,signw); bpy.ops.object.convert(target='MESH')
    for i in range(13): B.cyl(.013,.04,(J(.3),-.09,h-.15+J(.3)),dk,6,(R_(90),0,0))   # bullet holes
    B.box((.25,.25,.02),(0,-.06,h-.62),signw,(R_(90),R_(45),0)); B.cyl(.02,.5,(0,0,h-.55),K.mat('chain',(.15,.1,.06),metal=.7,rough=.6),6,(R_(90),0,0))
    size=[.9,h+.3,.4]
elif kind.startswith('tree_live_'):
    views=['front']; cell=192; t=kind.split('_')[-1]
    piv=bpy.data.objects.new('sway',None); sc.collection.objects.link(piv)
    def blob(loc,r,m=leaf):
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=4,radius=r,location=loc); c=bpy.context.object; d_=c.modifiers.new('d','DISPLACE'); tx=bpy.data.textures.new('n','CLOUDS'); tx.noise_scale=.35; d_.texture=tx; d_.strength=r*.5
        d2=c.modifiers.new('d2','DISPLACE'); t2=bpy.data.textures.new('n2','VORONOI'); t2.noise_scale=.06; d2.texture=t2; d2.strength=.07   # leafy clustered surface
        for f in c.data.polygons: f.use_smooth=True
        K.obj_mat(c,m); c.parent=piv
    if t=='spruce':
        Ht=9+J(1.5); o=B.cyl(.2,Ht,(0,0,Ht/2),pbr('scaly','scaly'),10,r2=.05); o.parent=piv
        sprm=pbr('spr','leaf',tint=(.7,.85,.8),scale=1.5); sprdead=pbr('sprdead','leaf',paint=(3,0,0),scale=1.5)
        for i in range(22):   # drooping branch sprays per whorl (flattened, tapered, displaced), not clumps
            z=1.0+i*(Ht-1.3)/22; L=(1-z/Ht)*2.3+.35; n=max(4,int(9*(1-z/Ht))+3)
            for k in range(n):
                a_=k*6.283/n+i*.7+J(.2); dirv=Vector((math.cos(a_),math.sin(a_),-.25-.15*(1-z/Ht)))
                mid=Vector((0,0,z))+dirv.normalized()*L*.5
                bpy.ops.mesh.primitive_uv_sphere_add(segments=8,ring_count=6,radius=1,location=mid); c=bpy.context.object
                c.scale=(L*.55,.22+.12*(1-z/Ht),.09); c.rotation_euler=(0,math.atan2(-dirv.z,1)*.8,a_)
                d_=c.modifiers.new('d','DISPLACE'); tx=bpy.data.textures.new('n','CLOUDS'); tx.noise_scale=.12; d_.texture=tx; d_.strength=.08
                K.obj_mat(c,sprdead if random.random()<.08 else sprm); c.parent=piv
        size=[4.4,Ht,4.4]
    elif t=='poplar':
        Ht=12+J(1.5); o=B.cyl(.28,Ht*.8,(0,0,Ht*.4),bark,8,r2=.1); o.parent=piv
        for i in range(46): blob((J(1.1),J(1.1),Ht*random.uniform(.32,.95)),random.uniform(.45,.85))
        size=[3.8,Ht,3.8]
    else:
        Ht=10+J(1); bw=pbr('birchw','birch',scale=1.)
        for k in range(2): o=B.cyl(.15,Ht*.85,(k*.4-.2,0,Ht*.42),bw,8,(0,R_((k-.5)*8),0),r2=.06); o.parent=piv
        for i in range(40): blob((J(1.8),J(1.8),Ht*random.uniform(.4,.95)),random.uniform(.4,.75),leafdead if i%9==0 else leaf)
        size=[4.5,Ht,4.5]
    for f in range(1,7): piv.rotation_euler=(R_(.9*math.sin(f/6*6.283)),R_(.5*math.cos(f/6*6.283)),0); piv.keyframe_insert('rotation_euler',frame=f)
    clips=[('sway',1,6,True,5)]
elif kind=='ghost_wagon':
    views=['front']; G=K.mat('ghost',(.5,.9,.85),rough=.5,emit=(.45,.95,.9),es=1.2)
    B.box((2.2,1.2,.08),(0,0,.75),G,(0,R_(-4),0))
    for y in (-.6,.6): B.box((2.2,.05,.4),(0,y,.95),G)
    for y in (-.66,.66):
        for x in (-.6,.6):
            bpy.ops.mesh.primitive_torus_add(major_radius=.5,minor_radius=.04,location=(x,y,.5),rotation=(R_(90),0,0)); K.obj_mat(bpy.context.object,G)
            for k in range(6): B.box((.03,.03,1.0),(x,y,.5),G,(0,R_(k*30),0))
    for i in range(5): B.box((.04,1.3,.04),(-.9+i*.45,0,1.2+.5*math.sin(i/4*3.14)),G,(R_(J(10)),0,0))   # canopy hoops (tattered)
    for i in range(7): B.box((.4,1.1,.02),(-1+i*.33,J(.1),1.55+J(.1)),G,(R_(J(25)),R_(J(15)),0))
    for y in (-.4,.4): B.box((2.0,.04,.04),(2.1,y,.75),G,(0,R_(-6),0))   # shafts
    hx=3.1   # skeletal horse
    B.box((1.5,.12,.12),(hx,0,1.35),G)   # spine
    for i in range(8): bpy.ops.mesh.primitive_torus_add(major_radius=.28-abs(i-3.5)*.03,minor_radius=.025,location=(hx-.6+i*.17,0,1.12),rotation=(0,R_(90),0)); K.obj_mat(bpy.context.object,G)
    B.box((.12,.12,.8),(hx+.85,0,1.65),G,(0,R_(35),0))   # neck
    bpy.ops.mesh.primitive_cone_add(vertices=6,radius1=.13,radius2=.06,depth=.6,location=(hx+1.25,0,1.9),rotation=(0,R_(115),0)); K.obj_mat(bpy.context.object,G)
    for sx,ph in ((hx-.6,0),(hx+.6,1.4)):
        for y,ofs in ((-.15,0),(.15,.9)):
            a1=R_(25*math.sin(ph+ofs)); B.box((.07,.07,.6),(sx+.15*math.sin(a1),y,.95),G,(0,a1,0)); B.box((.05,.05,.6),(sx+.25*math.sin(a1),y,.35),G,(0,-a1*.6,0))
    B.box((.04,.04,.7),(hx-.85,0,1.0),G,(0,R_(-30),0))   # tail
    size=[5.6,2.2,1.4]
elif kind.startswith('v10_'): exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'props_v10.py')).read())
elif kind.startswith('v9_'): exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'props_v9.py')).read())
else: raise SystemExit('unknown kind '+kind)
# --- Artbot2 v9 HEAVY DECAY pass: snapped uprights + fallen pieces, chunks bitten out of stone/wood, ground debris
SNAP=('fence_picket','fence_rail','cart','v9_bridge_rail','v9_stocks','v9_cart_overturned','v9_haywain','v9_crates','v9_stall_burned')
if not kind.startswith('tree_live_') and kind not in('ghost_wagon','hedge_live'):
    rng=random.Random(seed*7+3); mesh=[o for o in sc.objects if o.type=='MESH' and o.data.materials]
    def mname(o): return o.data.materials[0].name.split('.')[0]
    for o in mesh:
        mn=mname(o); bpy.context.view_layer.update(); ax=(o.matrix_world.to_3x3()@Vector((0,0,1))).normalized(); dz=o.dimensions.z
        if kind in SNAP and mn in('oldwood','barrelwood','charwood') and dz>.5 and dz>4*max(o.dimensions.x,o.dimensions.y) and ax.z>.85 and rng.random()<.3:
            from mathutils import Matrix
            bb=[o.matrix_world@Vector(c) for c in o.bound_box]; c0=sum(bb,Vector())/8; o.data.transform(Matrix.Translation(-(o.matrix_world.inverted()@c0))); o.location=c0   # B.box bakes loc/rot: move origin to the piece's centre first
            f=rng.uniform(.45,.8); o.scale.z*=f; o.location.z-=(1-f)*dz/2; top=o.location+Vector((0,0,f*dz/2))
            bpy.ops.mesh.primitive_cone_add(vertices=4,radius1=max(o.dimensions.x,.03)*.6,depth=.14,location=top+Vector((0,0,.05)),rotation=(R_(rng.uniform(-15,15)),R_(rng.uniform(-15,15)),0)); K.obj_mat(bpy.context.object,o.data.materials[0])   # splintered stump
            B.box((max(o.dimensions.x,.04),max(o.dimensions.y,.03),(1-f)*dz),(o.location.x+rng.uniform(-.3,.3),o.location.y-rng.uniform(.15,.5),.03),o.data.materials[0],(R_(90),0,rng.uniform(-.6,.6)))   # the broken-off top on the ground
        vol=o.dimensions.x*o.dimensions.y*o.dimensions.z
        if mn in('gstone','wellstone','barrelwood','oldwood') and vol>(.05 if mn!='oldwood' else .12) and len(o.data.polygons)<=400 and rng.random()<(.75 if mn!='oldwood' else .3):
            bb=[o.matrix_world@Vector(c) for c in o.bound_box]; zt=max(v.z for v in bb); pick=rng.choice([v for v in bb if v.z>zt-.01])
            md=min(o.dimensions.x,o.dimensions.y,o.dimensions.z); r=max(.08,min(.45,max(o.dimensions)*.28))
            bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2,radius=r,location=pick); cu=bpy.context.object; cu.name='cut'; cu.hide_render=True; cu.scale=(1,rng.uniform(.7,1.3),rng.uniform(.6,1.1))
            dd=cu.modifiers.new('d','DISPLACE'); t_=bpy.data.textures.new('cn','CLOUDS'); t_.noise_scale=.15; dd.texture=t_; dd.strength=r*.4
            bo=o.modifiers.new('chunk','BOOLEAN'); bo.operation='DIFFERENCE'; bo.object=cu
    have={mname(o) for o in mesh}; deb=[m for m in (oldwood,gstone) if m.name.split('.')[0] in have] or [oldwood]
    sx=max(size[0],.6)/2; sz_=max(size[2],.4)/2
    for i in range(14):   # splinters / stone chips on the ground
        m=rng.choice(deb); x=rng.uniform(-sx,sx); y=rng.uniform(-sz_,sz_)
        if m is oldwood: B.box((rng.uniform(.15,.45),rng.uniform(.02,.05),.025),(x,y,.012),m,(R_(rng.uniform(-8,8)),0,rng.uniform(0,3.1)))
        else: bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1,radius=rng.uniform(.04,.1),location=(x,y,.02)); c=bpy.context.object; c.scale=(1,1,.6); K.obj_mat(c,m)
# --- Artbot2 v4 shape pass: bevels everywhere, warped wood, chipped stone
if not kind.startswith('tree_live_') and kind!='ghost_wagon':
    wtx=bpy.data.textures.new('warp','CLOUDS'); wtx.noise_scale=.6; ctx=bpy.data.textures.new('chip','VORONOI'); ctx.noise_scale=.12
    for o in [o for o in sc.objects if o.type=='MESH']:
        mn=o.data.materials[0].name.split('.')[0] if o.data.materials else ''
        dims=sorted(o.dimensions)
        if o.name.startswith(('awn','cut','blk')) or len(o.data.vertices)>3000: continue
        if mn in('oldwood','plank','gstone','stone','barkt','castiron','rust2','signw','signred','barrelwood','wellstone','lampiron','charwood','bstone','btimber') and dims[2]>.08:
            if len(o.data.polygons)<=12:
                sd=o.modifiers.new('sd','SUBSURF'); sd.subdivision_type='SIMPLE'; sd.levels=sd.render_levels=3 if mn=='gstone' else 2
            dp=o.modifiers.new('dp','DISPLACE'); dp.texture=ctx if mn in('gstone','wellstone','bstone') else wtx; dp.texture_coords='GLOBAL'
            dp.strength={'bstone':.05,'btimber':.012,'gstone':.035,'wellstone':.035,'oldwood':.012,'barrelwood':.01,'plank':.012}.get(mn,.004); dp.mid_level=.5
        if len(o.data.polygons)<=40 and dims[0]>.03:
            bv=o.modifiers.new('bv','BEVEL'); bv.width=min(.02,dims[0]*.15); bv.segments=2; bv.limit_method='ANGLE'
            o.modifiers.move(o.modifiers.find('bv'),0)
# --- Artbot2 v3 weathering pass: moss clumps on tops, grime skirts at the base
if kind not in('ghost_wagon',) and not kind.startswith('tree_live_'):
    obs=[o for o in sc.objects if o.type=='MESH' and o.data.materials and o.data.materials[0].name.split('.')[0] in('gstone','oldwood','plank','barkt','hedgem')]
    for o in random.sample(obs,0):  # top moss caps read as plates; disabled v3
        bb=[o.matrix_world@Vector(c) for c in o.bound_box]; top=max(bb,key=lambda v:v.z)
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2,radius=random.uniform(.05,.11),location=(top.x+J(.04),top.y+J(.04),top.z)); c=bpy.context.object; c.scale=(1.6,1.6,.22); K.obj_mat(c,mossm)
    for o in obs[:10]:
        bb=[o.matrix_world@Vector(c) for c in o.bound_box]; z0=min(v.z for v in bb)
        if z0<.1: cx=sum(v.x for v in bb)/8; cy=sum(v.y for v in bb)/8; bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2,radius=.12,location=(cx,cy,0)); c=bpy.context.object; c.scale=(1.6,1.6,.4); K.obj_mat(c,random.choice((mossm,grime)))
# root for view yaw
root=bpy.data.objects.new('root',None); sc.collection.objects.link(root)
for o in list(sc.objects):
    if o.type in('MESH','EMPTY') and o not in(root,) and o.parent is None and o.name!='cam': o.parent=root
YAW={'front':45,'34':90,'side':135,'back':225}
def fit():
    m=0; ext=[]
    for v in views:
        root.rotation_euler=(0,0,R_(YAW[v])); bpy.context.view_layer.update(); iw=cam.matrix_world.inverted(); xs=[];ys=[]
        for o in sc.objects:
            if o.type!='MESH' or o.name.startswith('cut'): continue
            for c in o.bound_box:
                p=iw@(o.matrix_world@Vector(c)); xs.append(p.x); ys.append(p.y)
        ext.append((min(xs),max(xs),min(ys),max(ys)))
    return ext
E=fit(); cx=max(max(abs(e[0]),abs(e[1])) for e in E); cy0=min(e[2] for e in E); cy1=max(e[3] for e in E)
span=max(2*cx,cy1-cy0)*1.06; cam.data.ortho_scale=span; cam.data.shift_y=((cy0+cy1)/2)/span
if len(views)>1 and max(size)>14: cell=384
nfr=sum(c[2]-c[1]+1 for c in clips); meta_v={}
for v in views:
    root.rotation_euler=(0,0,R_(YAW[v])); bpy.context.view_layer.update()
    m=K.render_clips(clips,f'{out}/views/{v}',cell=cell,cols=min(8,nfr),extra={'view':v},tmp=os.environ.get('AB2_TMP','/tmp')+f'/sk_ab2_{kind}_{seed}_{os.path.basename(out)}')
    u=world_to_camera_view(sc,cam,Vector((0,0,0))); m['pivot_px']=[round(u.x*cell,1),round((1-u.y)*cell,1)]
    m['m_per_px']=span/cell; json.dump(m,open(f'{out}/views/{v}/frames.json','w'),indent=1); meta_v[v]=m
root_m=dict(meta_v['front']); root_m['maps']={k:'views/front/'+f for k,f in root_m['maps'].items()}
root_m['views']={v:{'dir':f'views/{v}/','cell':meta_v[v]['cell'],'mirror_of':None} for v in views} if len(views)>1 else None
if root_m['views'] is None: root_m.pop('views')
root_m.update(kind=kind,seed=seed,size_m=[round(x,2) for x in size],height_m=round(size[1],2),pivot_note='pivot_px = base centre (world origin) in each view',
  view_rule='front |a|<=30, 34 30-70 (mirror x for the other side), side 70-110 (mirror x), back >110' if len(views)>1 else 'single view (radially symmetric)',
  notes='Artbot2: pre-rendered decrepit-gothic Blender model, consistent views, painted post (tools/paint25d.py); lit windows in emissive')
json.dump(root_m,open(f'{out}/frames.json','w'),indent=1); print('B25 DONE',kind,seed,size)
