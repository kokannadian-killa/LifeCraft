# Artbot2 v9: 16 new heavily-decrepit medieval props. exec'd inside build25d_props.py (shares its namespace: B,K,bpy,math,random,J,R_,pbr, mats, size...)
charwood=pbr('charwood','wood',tint=(.06,.052,.047),dirt=1.,lichen=0.,scale=1.4)   # v10: properly charred
ember=K.mat('ember',(.3,.08,.02),rough=.9,emit=(1,.35,.08),es=2.5)
ash=K.mat('ash',(.16,.15,.14),rough=1,noise=.8,noise_scale=14,col2=(.06,.055,.05))
hay=K.mat('hayrot',(.3,.24,.11),rough=1,noise=.9,noise_scale=16,col2=(.09,.08,.04))
shroud=K.mat('shroud',(.42,.4,.35),rough=1,noise=.8,noise_scale=6,col2=(.2,.17,.12))
gold=K.mat('goldloot',(.95,.68,.22),rough=.3,metal=1.,emit=(1,.62,.22),es=.9)
wax=K.mat('wax',(.62,.58,.48),rough=.6)
chainm=K.mat('chainrust',(.42,.17,.05),rough=.6,metal=.5)
v=kind[3:]
def wheel(loc,r,mat,rot=(R_(90),0,0),spokes=8,broken=0):
    bpy.ops.mesh.primitive_torus_add(major_radius=r,minor_radius=r*.08,location=loc,rotation=rot); K.obj_mat(bpy.context.object,mat)
    import mathutils
    for k in range(spokes-broken):
        o=B.box((r*1.9,.045,.045),(0,0,0),mat); o.location=loc; o.rotation_euler=(mathutils.Euler(rot).to_matrix()@mathutils.Matrix.Rotation(k*math.pi/spokes,3,'Z')).to_euler()
    B.cyl(r*.18,r*.3,loc,mat,10,rot)
def chain(p,n,step=.075,mat=chainm,r=.045):
    for k in range(n): bpy.ops.mesh.primitive_torus_add(major_radius=r,minor_radius=r*.32,location=(p[0],p[1],p[2]-k*step),rotation=(0,0,R_(90*(k%2)))); K.obj_mat(bpy.context.object,mat)
def staves(cx,cy,r,hs,mat,n=14,tilt=0):
    for k in range(n):
        a=k*6.283/n; h=hs[k%len(hs)] if isinstance(hs,(list,tuple)) else hs
        if h<=0: continue
        B.box((r*6.283/n*.95,.035,h),(cx+r*math.cos(a),cy+r*math.sin(a),h/2),mat,(R_(J(tilt)),0,a+math.pi/2))
def crate(loc,s,rot,open_=0):
    x,y,z=loc
    panels=[((s,.03,s),(0,-s/2,0)),((s,.03,s),(0,s/2,0)),((.03,s,s),(-s/2,0,0)),((.03,s,s),(s/2,0,0)),((s,s,.03),(0,0,-s/2)),((s,s,.03),(0,0,s/2))]
    random.shuffle(panels)
    for i,(d,o) in enumerate(panels):
        if i<open_: continue
        p=B.box(d,(0,0,0),oldwood); p.location=Vector((x,y,z))+Vector(o); p.rotation_euler=rot
        p.location=Vector((x,y,z))+ (p.rotation_euler.to_matrix()@Vector(o))
    for e in (-1,1):
        for f in (-1,1): q=B.box((.05,.05,s+.02),(0,0,0),oldwood); q.rotation_euler=rot; q.location=Vector((x,y,z))+(rot_m(rot)@Vector((e*s/2,f*s/2,0)))
def rot_m(r):
    import mathutils; return mathutils.Euler(r).to_matrix()
def coins(cx,cy,n,spread=.25):
    for i in range(n): B.cyl(.035,.008,(cx+J(spread),cy+J(spread),.006+random.random()*.01),gold,10,(R_(J(20)),R_(J(20)),0))
if v=='gibbet':
    h=4.3; post(0,0,h,oldwood,.12,3); B.box((1.9,.18,.18),(.8,0,h-.1),oldwood,(0,R_(5),0)); B.box((.12,.12,1.3),(.42,0,h-.55),oldwood,(0,R_(45),0))
    for i in range(10): bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1,radius=random.uniform(.15,.3),location=(J(.5),J(.5),.08)); o=bpy.context.object; o.scale=(1,1,.6); K.obj_mat(o,gstone)
    chain((1.6,0,h-.2),9); cz=h-1.6
    for z in (cz-.6,cz+.55): bpy.ops.mesh.primitive_torus_add(major_radius=.32,minor_radius=.02,location=(1.6,0,z)); K.obj_mat(bpy.context.object,cast)
    for k in range(9):
        if k==3: continue   # bent-out bar
        a=k*6.283/9; B.box((.025,.025,1.25),(1.6+.32*math.cos(a),.32*math.sin(a),cz),cast)
    B.box((.025,.025,1.1),(1.6+.45,.1,cz-.15),cast,(0,R_(-25),0))
    bpy.ops.mesh.primitive_cone_add(vertices=9,radius1=.33,radius2=.03,depth=.3,location=(1.6,0,cz+.7)); K.obj_mat(bpy.context.object,cast)
    bpy.ops.mesh.primitive_uv_sphere_add(segments=12,ring_count=8,radius=.11,location=(1.6,-.05,cz+.2)); o=bpy.context.object; o.scale=(.9,1,1.15); K.obj_mat(o,bone)
    for x in (-.04,.04): bpy.ops.mesh.primitive_uv_sphere_add(segments=8,ring_count=6,radius=.028,location=(1.6+x,-.15,cz+.22)); K.obj_mat(bpy.context.object,dk)
    for i in range(6): B.box((.24,.03,.02),(1.6,-.02,cz-.08-i*.07),bone,(0,R_(J(6)),0))   # ribs
    B.box((.04,.04,.42),(1.6,.02,cz-.15),bone); B.box((.3,.02,.55),(1.6,-.08,cz-.25),cloth,(R_(J(8)),R_(6),0))
    for i in range(3): B.box((.05,.04,random.uniform(.25,.4)),(1.55+J(.3),J(.3),.02),bone,(R_(90),0,J(3)))   # fallen bones
    size=[2.6,h+.2,1.4]
elif v=='stocks':
    for x in (-.75,.75): post(x,0,1.15,oldwood,.07,5)
    B.box((1.6,.1,.3),(0,0,.5),oldwood)
    for x in (-.45,0,.45): B.cyl(.07 if x else .05,.12,(x,-.01,.62),dk,12,(R_(90),0,0))
    B.box((1.0,.1,.28),(-.25,-.12,.85),oldwood,(R_(35),R_(-10),0))   # split top board, wrenched open
    B.box((.6,.1,.28),(.55,-.6,.04),oldwood,(R_(90),0,R_(20)))         # other half on the ground
    B.box((1.8,.6,.12),(0,.15,.06),oldwood,(R_(J(3)),0,0))             # rotted platform
    for i in range(3): B.cyl(.02,.18,(-.3+i*.3,-.06,.98),rust,6,(R_(35),0,0))
    B.box((.18,.04,.25),(.4,-.08,.3),cloth,(R_(10),0,0))
    size=[1.8,1.2,.9]
elif v.startswith('wall_'):
    mortar=K.mat('mortar',(.3,.28,.24),rough=1,noise=.8,noise_scale=30,col2=(.16,.15,.13)); irr=bpy.data.textures.new('irr','CLOUDS'); irr.noise_scale=.18
    t=v[-1]; L=3.6 if t!='c' else 2.8; H={'a':1.1,'b':2.3,'c':2.0}[t]; th=.55; bh=.27
    def course(L,H,prof,gap,ox=0,oy=0,rz=0):
        nc=int(H/bh)+1
        for c in range(nc):
            x=-L/2+(.22 if c%2 else 0)
            while x<L/2-.1:
                w=random.uniform(.38,.55); cx=x+w/2; u=(cx+L/2)/L; top=H*prof(u)
                if c*bh<top and not (gap and gap[0]<u<gap[1] and c*bh>.25):
                    lx,ly=(cx,0) if not rz else (0,cx); z=c*bh+bh/2
                    B.box((w,th*.86,bh),(ox+lx,oy+ly,z),mortar,(0,0,rz))   # v10: recessed mortar bed shows in the joints
                    bpy.ops.mesh.primitive_cube_add(size=1,location=(ox+lx+J(.02),oy+ly+J(.02),z)); o=bpy.context.object; o.scale=(w-random.uniform(.04,.09),th+J(.05),bh-random.uniform(.04,.08)); o.rotation_euler=(R_(J(3)),R_(J(3)),rz+R_(J(4)))
                    o.name='blk'; bv=o.modifiers.new('bv','BEVEL'); bv.width=.03; bv.segments=2; ss=o.modifiers.new('ss','SUBSURF'); ss.subdivision_type='SIMPLE'; ss.levels=ss.render_levels=3; dd=o.modifiers.new('irr','DISPLACE'); dd.texture=irr; dd.strength=.05; dd.texture_coords='GLOBAL'; K.obj_mat(o,gstone)   # irregular, rounded-edge block
                x+=w
    if t=='a': course(L,H,lambda u:.35+.65*abs(math.sin(u*3.1+.4))*random.uniform(.6,1),None)
    elif t=='b': course(L,H,lambda u:max(.25,1-1.6*abs(u-.25))+ (.5 if u>.8 else 0),(.48,.72))
    else:
        course(L,H,lambda u:.25+.75*u**.7,None,0,0)
        course(2.2,H*.8,lambda u:1-.75*u,None,L/2-th/2,-1.1-th/2,R_(90))
    for i in range(22):   # tumbled blocks + rubble skirt
        big=i<8; bpy.ops.mesh.primitive_cube_add(size=1,location=(J(L/2),-random.uniform(.4,1.2),.12 if big else .05)); o=bpy.context.object
        o.scale=(.45,.4,.25) if big else (random.uniform(.1,.2),)*3; o.rotation_euler=(R_(J(25)),R_(J(25)),J(3)); K.obj_mat(o,gstone)
    for i in range(6): bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2,radius=random.uniform(.2,.35),location=(J(L/2),J(.2),H*.6*random.random()+.1)); o=bpy.context.object; o.scale=(1.4,.35,.5); o.location.y=-th/2-.02; K.obj_mat(o,mossm)
    size=[L+.4,H,th+(2.6 if t=='c' else 1.4)]
elif v=='cart_overturned':
    B.box((2.2,.08,1.2),(0,.3,.62),oldwood,(R_(8),0,R_(4)))   # bed on its side
    for z in (.05,1.2): B.box((2.2,.42,.05),(0,.05,z),oldwood,(0,R_(J(5)),0))
    B.box((2.2,.42,.05),(.4,-.3,.03),oldwood,(R_(90),0,R_(12)))
    B.cyl(.05,1.6,(-.3,-.05,1.0),oldwood,8)                  # axle sticking up
    wheel((-.3,-.12,1.75),.55,oldwood,(0,0,0),8,2)            # wheel still on, in the air
    wheel((.9,-.9,.05),.55,oldwood,(0,0,0),8,3)               # wheel off, flat on the ground
    for y in (-.25,.25): B.box((2.0,.08,.08),(1.9,y-.2,.12),oldwood,(0,R_(-4),R_(14+y*20)))
    for i in range(4): bpy.ops.mesh.primitive_uv_sphere_add(radius=.22,location=(-1.1+i*.4,-.6+J(.15),.18)); o=bpy.context.object; o.scale=(1.3,.9,.7); K.obj_mat(o,K.mat('sack',(.36,.3,.2),rough=1,noise=.8,noise_scale=9,col2=(.15,.12,.08)))
    size=[3.8,2.3,2.4]
elif v=='haywain':
    tilt=R_(-6)
    B.box((3.6,1.6,.1),(0,0,.95),oldwood,(0,tilt,0))
    for y in (-.82,.82):
        for i in range(7):
            x=-1.7+i*.57
            if random.random()<.25: continue
            B.box((.06,.06,.8),(x,y,1.35-x*.1),oldwood,(R_(J(8)),tilt,0))
        B.box((3.6,.06,.07),(0,y,1.7),oldwood,(0,tilt+R_(J(3)),0))
    for y in (-.95,.95): wheel((-1.0,y,.75),.75,oldwood,(R_(90),0,0),10,2 if y>0 else 0)
    wheel((1.6,-1.2,.05),.45,oldwood,(0,0,R_(30)),8,3)
    B.box((.12,.12,.4),(1.4,0,.3),oldwood,(0,R_(30),0))
    for y in (-.3,.3): B.box((2.2,.08,.08),(2.8,y,.12),oldwood,(0,R_(-2),R_(y*20)))
    bpy.ops.mesh.primitive_uv_sphere_add(segments=24,ring_count=16,radius=1,location=(-.2,0,1.25)); o=bpy.context.object; o.scale=(1.6,.75,.6)
    d_=o.modifiers.new('d','DISPLACE'); tx=bpy.data.textures.new('h','CLOUDS'); tx.noise_scale=.25; d_.texture=tx; d_.strength=.3; K.obj_mat(o,hay)
    for i in range(50): B.box((.01,.01,random.uniform(.2,.5)),(J(1.8),J(.9),1.4+J(.4)),hay,(R_(J(80)),R_(J(80)),0))
    for i in range(5): bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2,radius=random.uniform(.2,.4),location=(J(1.6),-1.1+J(.3),.05)); o=bpy.context.object; o.scale=(1.5,1,.3); K.obj_mat(o,hay)
    size=[5.6,2.3,2.8]
elif v=='stall_burned':
    w=3.0; d=1.8
    for x in (-w/2,w/2):
        for y in (-d/2,d/2): post(x,y,random.uniform(1.0,2.3),charwood,.08,9)
    B.box((w*.8,d*.6,.08),(.2,-d*.2,.45),charwood,(R_(6),R_(-14),0))
    for i in range(5): B.box((random.uniform(1.2,2.6),.1,.1),(J(1.2),J(.8),random.uniform(.08,.9)),charwood,(R_(J(10)),R_(random.uniform(-35,35)),J(1.5)))
    for i in range(3): bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=3,radius=random.uniform(.4,.7),location=(J(1),J(.5),0)); o=bpy.context.object; o.scale=(1.5,1.1,.3); d_=o.modifiers.new('d','DISPLACE'); tx=bpy.data.textures.new('a','CLOUDS'); tx.noise_scale=.2; d_.texture=tx; d_.strength=.15; K.obj_mat(o,ash)
    for i in range(9): bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1,radius=random.uniform(.025,.05),location=(J(1.1),J(.6),.1+random.random()*.1)); K.obj_mat(bpy.context.object,ember)   # dying embers (warm cue)
    for i in range(4): B.box((.5,.4,.01),(J(1.),J(.6),.03),K.mat('burntcloth',(.05,.035,.03),rough=1),(R_(J(6)),R_(J(6)),J(3)))   # charred awning scraps on the ground
    for i in range(3): B.box((.4,.3,.3),(w/2+.3,-d/2+i*.6,.15),charwood,(R_(J(15)),R_(J(20)),J(.5)))
    size=[w+.8,2.4,d+.8]
elif v=='shrine':
    B.box((.9,.9,.55),(0,.3,.27),gstone,(R_(J(3)),R_(4),0)); B.box((1.1,1.1,.12),(0,.3,.06),gstone)
    B.box((.65,.9,.55),(-.2,-.75,.28),gstone,(0,0,R_(18)))   # niche housing, toppled onto its back
    o=B.gable(.7,.65,.32,(0,0,0),shingle); o.rotation_euler=(R_(80),0,R_(18)); o.location=(-.35,-1.35,.32)
    B.cyl(.12,.6,(.6,-.5,.12),gstone,10,(R_(90),0,R_(60)),r2=.09)   # statue body on the ground
    bpy.ops.mesh.primitive_uv_sphere_add(segments=12,ring_count=8,radius=.11,location=(.95,-.95,.1)); K.obj_mat(bpy.context.object,gstone)
    for i,(x,y,hh) in enumerate([(.2,.2,.12),(-.2,.35,.07),(.05,.5,.16),(-.25,.05,.05)]):
        B.cyl(.03,hh,(x,y,.55+hh/2),wax,8)
        if i==2: B.cyl(.012,.05,(x,y,.55+hh+.03),flame,6,r2=.002)   # one candle still burning (warm cue)
    for i in range(6): B.box((.01,.01,.22),(.25+J(.1),.35+J(.1),.62),K.mat('deadstem',(.15,.12,.06),rough=1),(R_(J(30)),R_(J(30)),0))
    coins(.1,.3,4,.15)
    size=[2.6,1.4,2.2]
elif v=='plague_cart':
    B.box((1.8,1.1,.08),(0,0,.7),oldwood,(0,R_(-5),0))
    for y in (-.55,.55): B.box((1.8,.05,.35),(0,y,.88),oldwood,(0,R_(-5),0))
    B.box((.05,1.1,.35),(-.9,0,.95),oldwood)
    for y in (-.62,.62): wheel((.1,y,.5),.5,oldwood,(R_(90),0,0),8,1 if y>0 else 0)
    for y in (-.4,.4): B.box((1.6,.07,.07),(1.5,y,.45),oldwood,(0,R_(20),0))
    B.box((.07,.07,.5),(2.1,0,.22),oldwood,(0,R_(-10),0))
    for i,yy in enumerate((-.34,0,.34)):   # v10: three separate wrapped bodies lying lengthwise, rope-bound, dark gaps between
        bpy.ops.mesh.primitive_uv_sphere_add(segments=16,ring_count=10,radius=1,location=(J(.08),yy,.92+.04*(i==1))); o=bpy.context.object; o.scale=(.78,.15,.15+.02*(i==1)); o.rotation_euler=(0,R_(J(4)),R_(J(4)))
        d_=o.modifiers.new('d','DISPLACE'); tx=bpy.data.textures.new('s','CLOUDS'); tx.noise_scale=.25; d_.texture=tx; d_.strength=.03; K.obj_mat(o,shroud)
        bpy.ops.mesh.primitive_uv_sphere_add(segments=12,ring_count=8,radius=.13,location=(-.72,yy,.95)); K.obj_mat(bpy.context.object,shroud)   # head end
        for xb in (-.45,-.05,.35): bpy.ops.mesh.primitive_torus_add(major_radius=.16,minor_radius=.018,location=(xb,yy,.93),rotation=(0,R_(90),0)); K.obj_mat(bpy.context.object,K.mat('rope',(.16,.12,.07),rough=1))
    B.box((.06,.12,.05),(.6,-.62,.85),bone,(R_(-60),0,0))   # a hand out of the shroud
    post(-.95,.45,2.0,oldwood,.04,6); B.box((.4,.04,.04),(-.8,.45,1.95),oldwood)
    bpy.ops.mesh.primitive_cone_add(vertices=10,radius1=.1,radius2=.04,depth=.18,location=(-.62,.45,1.82)); K.obj_mat(bpy.context.object,cast)
    for i in range(2): bpy.ops.mesh.primitive_uv_sphere_add(radius=.2,location=(-1.2,-.5+i*.4,.2)); o=bpy.context.object; o.scale=(1,1,1.3); K.obj_mat(o,K.mat('limesack',(.4,.38,.33),rough=1,noise=.7,noise_scale=9,col2=(.3,.28,.22)))
    size=[3.4,2.1,1.6]
elif v=='well_crank':
    r=.9; bpy.ops.mesh.primitive_cylinder_add(vertices=14,radius=r,depth=.7,location=(0,0,.35),end_fill_type='NOTHING'); o=bpy.context.object; md=o.modifiers.new('s','SOLIDIFY'); md.thickness=.25; K.obj_mat(o,gstone)
    B.cyl(r*.75,.05,(0,0,.25),K.mat('wellwater',(.01,.015,.01),rough=.05))
    post(-r*.95,0,1.8,oldwood,.08,4); post(r*.95,0,.95,oldwood,.08,4)
    bpy.ops.mesh.primitive_cone_add(vertices=4,radius1=.09,depth=.2,location=(r*.95,0,1.0)); K.obj_mat(bpy.context.object,oldwood)
    o=B.cyl(.09,1.9,(0,0,1.25),oldwood,10,(0,R_(90-18),0))   # windlass axle, dropped at one end
    for k in range(6): bpy.ops.mesh.primitive_torus_add(major_radius=.11,minor_radius=.02,location=(-.25+k*.08,0,1.35-k*.025),rotation=(0,R_(90-18),0)); K.obj_mat(bpy.context.object,K.mat('rope',(.3,.24,.15),rough=1))
    B.box((.04,.04,.35),(-r-.15,-.15,1.55),cast,(R_(30),0,0)); B.box((.04,.25,.04),(-r-.15,-.3,1.7),cast,(R_(25),0,0))   # bent crank
    B.cyl(.17,.3,(1.3,-.6,.14),oldwood,10,(R_(80),0,R_(40)),r2=.14)
    for k in range(3): bpy.ops.mesh.primitive_torus_add(major_radius=.22-k*.03,minor_radius=.02,location=(-1.2,-.7,.02+k*.03)); K.obj_mat(bpy.context.object,K.mat('rope',(.3,.24,.15),rough=1))
    size=[2.6,2.0,2.0]
elif v=='crates':
    for i,(x,y,s,op,rz) in enumerate([(-1.0,0,.65,0,.2),(-.3,.1,.6,2,-.3),(-.7,.15,.5,1,.5),(.6,-.2,.6,3,.9),(1.2,.4,.55,0,-.2),(.2,-.8,.45,4,1.4)]):
        z=s/2 if i!=2 else .65+s/2-.05
        crate((x,y,z),s,(R_(J(6) if i!=5 else 70),R_(J(6)),rz),op)
    for i in range(30): B.box((.01,.01,random.uniform(.15,.35)),(J(1.4),-.4+J(.6),.02),hay,(R_(90),0,J(3)))   # spilled straw
    for i in range(5): B.box((random.uniform(.3,.6),.12,.025),(J(1.4),-.9+J(.4),.015),oldwood,(0,0,J(3)))
    coins(.55,-.55,9,.18); bpy.ops.mesh.primitive_uv_sphere_add(radius=.08,location=(.48,-.48,.06)); o=bpy.context.object; o.scale=(1,1,.8); K.obj_mat(o,K.mat('pouch',(.3,.16,.08),rough=.9))   # loot cue: split coin pouch
    size=[3.2,1.3,2.4]
elif v=='gate':
    for x in (-1.25,1.25): B.box((.5,.5,2.2),(x,0,1.1),gstone,(R_(J(2)),R_(J(3)),0)); B.box((.6,.6,.14),(x,0,2.27),gstone)
    bpy.ops.mesh.primitive_cone_add(vertices=4,radius1=.22,depth=.45,location=(-1.25,0,2.55)); K.obj_mat(bpy.context.object,gstone)
    bpy.ops.mesh.primitive_torus_add(major_radius=1.0,minor_radius=.025,location=(0,0,2.1),rotation=(R_(90),0,0)); o=bpy.context.object; o.scale=(1,.55,1); K.obj_mat(o,cast)   # iron arch
    B.box((.03,.03,.5),(0,0,2.85),cast,(0,R_(22),0)); B.box((.25,.03,.03),(.09,0,2.95),cast,(0,R_(22),0))   # bent cross finial
    def leaf(w,h,hx,ang,lie=False):
        import mathutils; Rm=mathutils.Matrix.Rotation(ang,3,'Z')
        pts=[]
        for i in range(7):
            u=(i+.5)/7; bar_h=h+.18*math.sin(u*math.pi)
            if random.random()<.15: continue
            pts.append((u*w,bar_h))
        for (u,bh_) in pts:
            p=Rm@Vector((u*(1 if hx<0 else -1),0,0)); o=B.box((.025,.025,bh_),(hx+p.x,p.y,.15+bh_/2),cast,(0,R_(J(4)),ang))
            bpy.ops.mesh.primitive_cone_add(vertices=4,radius1=.035,depth=.12,location=(hx+p.x,p.y,.15+bh_+.05)); K.obj_mat(bpy.context.object,cast)
        for z in (.35,1.2):
            p=Rm@Vector(((w/2)*(1 if hx<0 else -1),0,0)); B.box((w,.03,.04),(hx+p.x,p.y,z),cast,(0,0,ang))
    leaf(1.0,1.6,-1.0,R_(-40))
    o_before=set(sc.objects); leaf(1.0,1.6,1.0,0); new=[o for o in sc.objects if o not in o_before]
    for o in new: o.location.z-=.0; o.rotation_euler.x+=0
    piv2=bpy.data.objects.new('lp',None); sc.collection.objects.link(piv2); piv2.location=(.5,-.3,0)
    for o in new: o.parent=piv2; o.location-=Vector((.5,-.3,0))
    piv2.rotation_euler=(R_(-72),R_(8),R_(-12)); piv2.location=(.45,-.3,.08)   # right leaf torn off its hinges, fallen forward
    for i in range(6): bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2,radius=random.uniform(.2,.4),location=((-1.25,1.25)[i%2]+J(.2),J(.2),.6+J(.5))); o=bpy.context.object; o.scale=(.9,1.1,1.2); o.location.y=-.27; o.scale=(1,.25,1); K.obj_mat(o,mossm)
    size=[3.2,3.1,2.0]
elif v=='bridge_rail':
    L=3.8; B.box((L,.7,.08),(0,.2,.04),oldwood)
    for i in range(14):
        if i in (5,6): continue
        B.box((.24,.7,.05),(-L/2+.14+i*.27,.2,.1),oldwood,(R_(J(2)),R_(J(3)),J(.04)))
    for i,x in enumerate((-1.8,-.6,.6,1.8)): post(x,-.15,1.15,oldwood,.07,4 if i!=2 else 0) if i!=2 else B.box((.14,.14,1.1),(.75,-.4,.45),oldwood,(R_(-30),0,0))
    B.box((1.2,.08,.1),(-1.2,-.15,1.1),oldwood); B.box((.75,.08,.1),(-.25,-.25,.95),oldwood,(R_(10),R_(-28),0))
    B.box((1.0,.08,.1),(1.1,-.2,.75),oldwood,(R_(-8),R_(35),0))   # snapped top rail drooping
    B.box((1.2,.08,.1),(-1.2,-.15,.6),oldwood); B.box((1.1,.08,.1),(1.2,-.25,.35),oldwood,(R_(-25),R_(15),0))
    for x in (-1.8,-.6,1.8): B.cyl(.02,.03,(x,-.23,1.1),K.mat('nailrust',(.62,.26,.06),rough=.7,metal=.3),6,(R_(90),0,0))
    size=[L+.4,1.25,1.2]
elif v=='barrels_smashed':
    bw=pbr('barrelwood','wood',tint=(.3,.27,.24),dirt=1.,scale=1.6)
    staves(0,0,.32,[.9,.85,.5,.3,.62,.88,.9,.45,.2,.7,.9,.86,.55,.9],bw,14,4)   # staved-in barrel
    B.cyl(.335,.04,(0,0,.2),rust,16); bpy.ops.mesh.primitive_torus_add(major_radius=.34,minor_radius=.015,location=(.05,0,.55),rotation=(R_(18),0,0)); K.obj_mat(bpy.context.object,rust)
    for k in range(12):   # second barrel burst flat: staves splayed like petals
        a=k*6.283/12+J(.1); B.box((.12,.03,.85),(.9+.45*math.cos(a),-.6+.45*math.sin(a),.04),bw,(R_(85),0,a+math.pi/2))
    B.cyl(.3,.04,(.9,-.6,.03),bw,14); bpy.ops.mesh.primitive_torus_add(major_radius=.34,minor_radius=.015,location=(.95,-.5,.02)); K.obj_mat(bpy.context.object,rust)
    o=B.cyl(.32,.9,(-.85,-.4,.32),bw,16,(R_(90),0,R_(30)))   # third barrel on its side, lid gone
    B.cyl(.27,.02,(-.85+.45*math.sin(R_(30)),-.4-.45*math.cos(R_(30)),.32),dk,16,(R_(90),0,R_(30)))
    bpy.ops.mesh.primitive_cylinder_add(vertices=24,radius=.6,depth=.004,location=(.3,-.7,.004)); o=bpy.context.object; o.scale=(1.6,.9,1); K.obj_mat(o,K.mat('spill',(.03,.012,.01),rough=.08))
    size=[2.6,1.0,2.0]
elif v=='lantern_pole':
    segs=[(0,0,0),(.05,.03,1.2),(-.12,.02,2.3),(.15,-.05,3.3)]
    for a_,b_ in zip(segs,segs[1:]):
        a_=Vector(a_); b_=Vector(b_); dv=b_-a_; o=B.cyl(.08,dv.length+.06,(a_+b_)/2,oldwood,8); o.rotation_euler=dv.to_track_quat('Z','Y').to_euler()
    B.box((1.0,.08,.08),(.55,-.05,3.15),oldwood,(0,R_(8),0)); B.box((.06,.06,.6),(.35,-.05,2.95),oldwood,(0,R_(-45),0))
    for i in range(4): bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1,radius=.15,location=(J(.25),J(.25),.06)); K.obj_mat(bpy.context.object,gstone)
    chain((.95,-.05,3.08),4,.07); lz=2.65
    B.box((.22,.22,.03),(.95,-.05,lz+.2),cast); B.box((.22,.22,.03),(.95,-.05,lz-.2),cast)
    for (dx,dy) in ((-.1,-.1),(.1,-.1),(-.1,.1),(.1,.1)): B.box((.02,.02,.42),(.95+dx,-.05+dy,lz),cast)
    B.box((.18,.18,.36),(.95,-.05,lz),K.mat('amberpane',(.9,.45,.1),rough=.4,emit=(1,.45,.08),es=2.2)); B.cyl(.03,.1,(.95,-.05,lz-.05),flame,6,r2=.005)   # amber glow behind sooty panes
    bpy.ops.mesh.primitive_cone_add(vertices=4,radius1=.19,depth=.15,location=(.95,-.05,lz+.29),rotation=(0,0,R_(45))); K.obj_mat(bpy.context.object,cast)
    size=[1.6,3.5,1.0]
else: raise SystemExit('unknown v9 kind '+kind)
# recentre the footprint on the origin so pivot_px = base centre (long props like the haywain were off-centre)
bpy.context.view_layer.update(); _ms=[o for o in sc.objects if o.type=='MESH' and not o.name.startswith('cut') and o.parent is None]
_pts=[o.matrix_world@Vector(c) for o in _ms for c in o.bound_box]
_dx=(min(p.x for p in _pts)+max(p.x for p in _pts))/2; _dy=(min(p.y for p in _pts)+max(p.y for p in _pts))/2
for o in sc.objects:
    if o.parent is None and o.type in('MESH','EMPTY'): o.location.x-=_dx; o.location.y-=_dy
