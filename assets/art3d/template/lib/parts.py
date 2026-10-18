# Modular part library. Every part fn(ctx, **opts) creates objects tagged with o['bone'] (rigid-skinned) and o['mat'] (material key).
import bpy, math, random
from mathutils import Vector, Matrix
def _tag(o,bone,mat): o['bone']=bone; o['mat']=mat; return o
def _align(o,a,b):  # orient a Z-aligned primitive from a to b
    d=Vector(b)-Vector(a); o.rotation_mode='QUATERNION'; o.rotation_quaternion=Vector((0,0,1)).rotation_difference(d); o.location=(Vector(a)+Vector(b))/2
def _apply(o): bpy.context.view_layer.objects.active=o; o.select_set(True); bpy.ops.object.transform_apply(location=False,rotation=True,scale=True)
def jag(o,amt):
    for v in o.data.vertices: v.co+=Vector((random.uniform(-amt,amt),random.uniform(-amt,amt),random.uniform(-amt,amt)))
def bone_seg(c,a,b,r,mat='bone',bone=None,knob=1.6):
    a,b=c.P(a),c.P(b); L=(b-a).length
    bpy.ops.mesh.primitive_cylinder_add(vertices=7,radius=r,depth=L); o=bpy.context.object; _align(o,a,b); _apply(o)
    out=[_tag(o,bone,mat)]
    for p in (a,b):
        bpy.ops.mesh.primitive_uv_sphere_add(segments=7,ring_count=5,radius=r*knob,location=p); k=bpy.context.object; k.scale=(1,1,.8); _apply(k); out.append(_tag(k,bone,mat))
    return out
# ---------- heads
def skull(c,variant='human',mat='bone',eye=True):
    h=c.J['head']; R=c.hr*c.H*.5; p=c.P('head')
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=3,radius=R,location=p); s=bpy.context.object; s.scale=(.78,.95,1.0)
    _apply(s); jag(s,R*.05)
    for v in s.data.vertices:                          # cheekbones in, brow ridge out, flat back
        if v.co.y<-R*.3 and v.co.z<0: v.co.x*=.82
        if v.co.y<-R*.5 and abs(v.co.z-R*.25)<R*.15: v.co.y-=R*.08
    bpy.ops.mesh.primitive_cube_add(size=1,location=p+Vector((0,-R*.45,-R*.85))); j=bpy.context.object; j.scale=(R*1.0,R*.7,R*.35); _apply(j); jag(j,R*.04)
    out=[_tag(s,'head',mat),_tag(j,'head',mat)]
    for sx in(-1,1):   # dark sockets + glowing eyes
        bpy.ops.mesh.primitive_uv_sphere_add(segments=8,ring_count=6,radius=R*.26,location=p+Vector((sx*R*.33,-R*.78,R*.08))); so=bpy.context.object; so.scale=(1,.5,.85); _apply(so); out.append(_tag(so,'head','socket'))
        if eye:
            bpy.ops.mesh.primitive_uv_sphere_add(segments=8,ring_count=6,radius=R*.15,location=p+Vector((sx*R*.33,-R*.9,R*.06))); e=bpy.context.object; out.append(_tag(e,'head','glow'))
    if variant=='horned':
        for sx in(-1,1): out+=spike(c,'head',p+Vector((sx*R*.6,0,R*.5)),Vector((sx*.6,.3,1)),R*1.6,R*.25)
    return out
def crown(c,n=7,mat='rust_iron',length=.08):
    p=c.P('head'); R=c.hr*c.H*.5; out=[]
    for i in range(n):
        a=i/n*2*math.pi; base=p+Vector((math.cos(a)*R*.72,math.sin(a)*R*.8,R*.55))
        out+=spike(c,'head',base,Vector((math.cos(a)*.35,math.sin(a)*.35,1)),c.H*length*random.uniform(.6,1.4),R*.12,mat)
    bpy.ops.mesh.primitive_torus_add(major_radius=R*.78,minor_radius=R*.08,location=p+Vector((0,0,R*.5))); t=bpy.context.object; t.scale=(1,1.1,1); _apply(t); jag(t,R*.05); out.append(_tag(t,'head',mat))
    return out
def spike(c,bone,base,d,L,r,mat='bone'):
    d=Vector(d).normalized(); bpy.ops.mesh.primitive_cone_add(vertices=5,radius1=r,depth=L,location=Vector(base)+d*L*.45)
    o=bpy.context.object; o.rotation_mode='QUATERNION'; o.rotation_quaternion=Vector((0,0,1)).rotation_difference(d); _apply(o); jag(o,r*.2); return [_tag(o,bone,mat)]
# ---------- torso
def ribcage(c,mat='bone',ribs=7,width=1.0):
    ch,sp=c.P('chest'),c.P('spine'); out=[]; W=c.H*.085*width
    for i in range(ribs):
        t=i/(ribs-1); z=ch.z+c.H*.03-t*(ch.z-sp.z)*1.1; w=W*(1-.25*t)*(1+.15*math.sin(t*3)); y=ch.y+(sp.y-ch.y)*t
        bpy.ops.mesh.primitive_torus_add(major_radius=w,minor_radius=c.H*.0055,major_segments=14,minor_segments=4,location=(0,y-W*.15,z))
        o=bpy.context.object; o.scale=(1,.72,1); o.rotation_euler=(.35,0,0); _apply(o)
        bm_del=[v.index for v in o.data.vertices if v.co.y<-w*.55]   # open at sternum
        import bmesh; bm=bmesh.new(); bm.from_mesh(o.data); bm.verts.ensure_lookup_table(); bmesh.ops.delete(bm,geom=[bm.verts[i] for i in bm_del],context='VERTS'); bm.to_mesh(o.data); bm.free()
        jag(o,c.H*.002); out.append(_tag(o,'chest' if t<.6 else 'spine',mat))
    bpy.ops.mesh.primitive_cube_add(size=1,location=(0,ch.y-W*.8,ch.z-c.H*.06)); s=bpy.context.object; s.scale=(c.H*.018,c.H*.012,c.H*.13); s.rotation_euler=(.25,0,0); _apply(s); out.append(_tag(s,'chest',mat))
    return out
def spine_column(c,mat='bone'):
    pts=['hips','spine','chest','neck']; out=[]
    for a,b in zip(pts,pts[1:]):
        A,B=c.P(a),c.P(b)
        for i in range(4):
            p=A.lerp(B,(i+.5)/4); bpy.ops.mesh.primitive_cube_add(size=c.H*.028,location=p+Vector((0,c.H*.015,0))); v=bpy.context.object; v.scale=(1.2,1,.7); _apply(v); jag(v,c.H*.003); out.append(_tag(v,a,mat))
    return out
def pelvis(c,mat='bone'):
    p=c.P('hips'); bpy.ops.mesh.primitive_torus_add(major_radius=c.H*.065,minor_radius=c.H*.018,major_segments=12,minor_segments=5,location=p); o=bpy.context.object; o.scale=(1.1,.75,.9); o.rotation_euler=(.3,0,0); _apply(o); jag(o,c.H*.004)
    return [_tag(o,'hips',mat)]
def limbs(c,mat='bone',r=.012):
    out=[]; R=c.H*r
    for sd in('.l','.r'):
        out+=bone_seg(c,'upperarm'+sd,'lowerarm'+sd,R,mat,'upperarm'+sd); out+=bone_seg(c,'lowerarm'+sd,'hand'+sd,R*.8,mat,'lowerarm'+sd)
        out+=bone_seg(c,'upperleg'+sd,'lowerleg'+sd,R*1.25,mat,'upperleg'+sd); out+=bone_seg(c,'lowerleg'+sd,'foot'+sd,R,mat,'lowerleg'+sd)
        out+=bone_seg(c,'foot'+sd,'toe'+sd,R*.8,mat,'foot'+sd,1.2)
        h=c.P('hand'+sd)
        for i in range(4): out+=spike(c,'hand'+sd,h,Vector(((i-1.5)*.25,-.4,-1)),c.H*.07,R*.5,mat)   # claw fingers
        out+=bone_seg(c,'chest','upperarm'+sd,R*.8,mat,'chest',1.3)   # clavicle
    return out
# ---------- armour / cloth
def scrap(c,bone,at,size,mat='rust_iron',tilt=(0,0,0)):
    bpy.ops.mesh.primitive_plane_add(size=1,location=c.P(at) if isinstance(at,str) else at); o=bpy.context.object; o.scale=(size[0],size[1],1); o.rotation_euler=tilt; _apply(o)
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.subdivide(number_cuts=3); bpy.ops.object.mode_set(mode='OBJECT'); jag(o,min(size)*.12)
    for v in o.data.vertices: v.co.z-=(v.co.x**2)*1.5   # bend
    m=o.modifiers.new('s','SOLIDIFY'); m.thickness=c.H*.006; bpy.ops.object.modifier_apply(modifier='s'); return [_tag(o,bone,mat)]
def pauldrons(c,mat='rust_iron',spikes=2):
    out=[]
    for sd,sx in(('.l',1),('.r',-1)):
        p=c.P('upperarm'+sd)+Vector((0,0,c.H*.025))
        out+=scrap(c,'upperarm'+sd,p,(c.H*.09,c.H*.08),mat,(0,sx*.5,0))
        for i in range(spikes): out+=spike(c,'upperarm'+sd,p+Vector((sx*c.H*.02*i,0,c.H*.01)),Vector((sx*.5,.2,1)),c.H*.09,c.H*.012,mat)
    return out
def rags(c,n=9,mat='cloth',length=.3,anchor='hips'):
    out=[]; p=c.P(anchor); R=c.H*.08
    for i in range(n):
        a=i/n*2*math.pi+random.uniform(-.2,.2); L=c.H*length*random.uniform(.5,1.2); w=c.H*random.uniform(.04,.08)
        bpy.ops.mesh.primitive_plane_add(size=1); o=bpy.context.object; o.scale=(w,L,1); o.rotation_euler=(math.pi/2,0,a+math.pi/2)
        o.location=p+Vector((math.cos(a)*R,math.sin(a)*R*.8,-L*.45)); _apply(o)
        bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.subdivide(number_cuts=4); bpy.ops.object.mode_set(mode='OBJECT')
        for v in o.data.vertices:
            v.co+=Vector((random.uniform(-.01,.01),random.uniform(-.02,.02),0))*c.H
            if v.co.z<-L*.3: v.co.z-=random.uniform(0,L*.25)   # torn ends
        m=o.modifiers.new('s','SOLIDIFY'); m.thickness=c.H*.003; bpy.ops.object.modifier_apply(modifier='s'); out.append(_tag(o,anchor,mat))
    return out
def cape(c,mat='cloth'): return rags(c,6,mat,.45,'chest')
def back_spikes(c,n=5,mat='bone'):
    out=[]; A,B=c.P('hips'),c.P('neck')
    for i in range(n):
        p=A.lerp(B,(i+.5)/n)+Vector((0,c.H*.03,0)); out+=spike(c,'spine' if i<n/2 else 'chest',p,Vector((random.uniform(-.2,.2),1,.6)),c.H*random.uniform(.06,.12),c.H*.01)
    return out
# ---------- weapons (held in right hand, built pointing down -Z then aligned)
def weapon(c,kind='scythe',mat='rust_iron',hand='hand.r'):
    h=c.P(hand); H=c.H; out=[]
    if kind in('scythe','spear','halberd'):
        L=H*1.15; bpy.ops.mesh.primitive_cylinder_add(vertices=6,radius=H*.011,depth=L,location=h+Vector((0,0,L*.25))); s=bpy.context.object; jag(s,H*.002); out.append(_tag(s,hand,'wood'))
        top=h+Vector((0,0,L*.75))
        if kind=='scythe':
            pts=[top+Vector((0,-H*.05*i,-H*.012*i*i)) for i in range(9)]
            for a,b in zip(pts,pts[1:]):
                bpy.ops.mesh.primitive_cube_add(size=1); o=bpy.context.object; o.scale=(H*.004,(b-a).length*1.1,H*.05*(1-(pts.index(a)/9)**1.5)+H*.004); o.location=(a+b)/2
                o.rotation_euler=(math.atan2((b-a).z,-(b-a).y),0,0); _apply(o); out.append(_tag(o,hand,mat))
        else: out+=spike(c,hand,top,Vector((0,0,1)),H*.2,H*.025,mat)
    elif kind=='sword':
        bpy.ops.mesh.primitive_cube_add(size=1,location=h+Vector((0,-H*.3,0))); o=bpy.context.object; o.scale=(H*.008,H*.55,H*.045); _apply(o); jag(o,H*.004); out.append(_tag(o,hand,mat))
    elif kind=='bow':
        bpy.ops.mesh.primitive_torus_add(major_radius=H*.35,minor_radius=H*.009,major_segments=16,minor_segments=4,location=c.P('hand.l')); o=bpy.context.object; o.rotation_euler=(0,math.pi/2,0); _apply(o)
        out.append(_tag(o,'hand.l','wood'))
    return out
REG={k:v for k,v in globals().items() if callable(v) and not k.startswith('_') and k not in('jag','bone_seg','spike','scrap','Vector','Matrix')}

# ---------- v5 additions: mass + layered armour + solid scythe
def plate_stack(c,bone,center,w,h,layers=3,mat='rust_iron',spikes=0,tilt=(0,0,0),facing=-1):
    out=[]; center=c.P(center) if isinstance(center,str) else Vector(center)
    for i in range(layers):
        off=Vector((0,facing*c.H*.012*i,-h*.28*i)); out+=scrap(c,bone,center+off,(w*(1-.08*i),h*.55),mat,(tilt[0]+math.pi/2*(1 if facing<0 else -1)*.0+tilt[0],tilt[1],tilt[2]))
        for o in out[-1:]:
            o.rotation_euler=(math.pi/2,0,0); _apply(o)
    for i in range(spikes):
        out+=spike(c,bone,center+Vector((random.uniform(-w,w)*.4,facing*c.H*.02,random.uniform(-h,h)*.3)),Vector((random.uniform(-.4,.4),facing,random.uniform(0,.6))),c.H*random.uniform(.05,.1),c.H*.012,mat)
    return out
def chest_armour(c,mat='rust_iron',layers=3,spikes=6):
    ch=c.P('chest'); W=c.H*.11
    out=plate_stack(c,'chest',ch+Vector((0,-c.H*.075,-c.H*.02)),W,c.H*.16,layers,mat,spikes,facing=-1)
    out+=plate_stack(c,'chest',ch+Vector((0,c.H*.06,-c.H*.03)),W*1.1,c.H*.18,layers,mat,spikes+3,facing=1)
    return out
def fauld(c,mat='rust_iron',n=6):
    out=[]; p=c.P('hips')
    for i in range(n):
        a=math.pi*(i/(n-1))+math.pi; r=c.H*.085
        out+=scrap(c,'hips',p+Vector((math.cos(a)*r,math.sin(a)*r*.8,-c.H*.06)),(c.H*.06,c.H*.11),mat,(math.pi/2,0,a+math.pi/2))
    return out
def heavy_pauldrons(c,mat='rust_iron',layers=3,spikes=4):
    out=[]
    for sd,sx in(('.l',1),('.r',-1)):
        p=c.P('upperarm'+sd)+Vector((sx*c.H*.01,0,c.H*.03))
        for i in range(layers):
            out+=scrap(c,'upperarm'+sd,p+Vector((sx*c.H*.012*i,0,-c.H*.03*i)),(c.H*(.17-.015*i),c.H*.15),mat,(0,sx*(.45+.15*i),0))
        for i in range(spikes): out+=spike(c,'upperarm'+sd,p+Vector((sx*c.H*.03,random.uniform(-.03,.03)*c.H,c.H*.02)),Vector((sx*random.uniform(.3,.9),random.uniform(-.3,.3),1)),c.H*random.uniform(.08,.15),c.H*.014,mat)
    return out
def gauntlets(c,mat='rust_iron'):
    out=[]
    for sd in('.l','.r'):
        a,b=c.P('lowerarm'+sd),c.P('hand'+sd); bpy.ops.mesh.primitive_cone_add(vertices=7,radius1=c.H*.03,radius2=c.H*.022,depth=(b-a).length*.8); o=bpy.context.object; _align(o,a.lerp(b,.15),b); _apply(o); jag(o,c.H*.004); out.append(_tag(o,'lowerarm'+sd,mat))
        for i in range(2): out+=spike(c,'lowerarm'+sd,a.lerp(b,.3+.3*i),Vector((0,.5,.3)),c.H*.05,c.H*.008,mat)
    for sd in('.l','.r'):
        a,b=c.P('lowerleg'+sd),c.P('foot'+sd); bpy.ops.mesh.primitive_cone_add(vertices=7,radius1=c.H*.03,radius2=c.H*.035,depth=(b-a).length*.8); o=bpy.context.object; _align(o,a,b); _apply(o); jag(o,c.H*.004); out.append(_tag(o,'lowerleg'+sd,mat))
    return out
def hood(c,mat='cloth'):
    p=c.P('head'); R=c.hr*c.H*.5
    bpy.ops.mesh.primitive_uv_sphere_add(segments=12,ring_count=8,radius=R*1.35,location=p+Vector((0,R*.15,R*.05))); o=bpy.context.object; o.scale=(1,1.05,1.15); _apply(o)
    import bmesh; bm=bmesh.new(); bm.from_mesh(o.data); bmesh.ops.delete(bm,geom=[v for v in bm.verts if v.co.y<-R*.35],context='VERTS'); bm.to_mesh(o.data); bm.free()
    for v in o.data.vertices:
        if v.co.z<-R*.5: v.co.z-=random.uniform(0,R*1.5)
    jag(o,R*.06); m=o.modifiers.new('s','SOLIDIFY'); m.thickness=c.H*.004; bpy.context.view_layer.objects.active=o; bpy.ops.object.modifier_apply(modifier='s'); return [_tag(o,'head',mat)]
def scythe(c,mat='rust_iron',hand='hand.r',length=1.25,blade=.55):
    import bmesh
    h=c.P(hand); H=c.H; L=H*length; out=[]
    bpy.ops.mesh.primitive_cylinder_add(vertices=6,radius=H*.012,depth=L,location=h+Vector((0,0,L*.2))); s=bpy.context.object; jag(s,H*.002); out.append(_tag(s,hand,'wood'))
    top=h+Vector((0,0,L*.7)); bm=bmesh.new(); n=14; Bl=H*blade; prev=None
    for i in range(n+1):
        t=i/n; ang=t*1.25; p=Vector((-math.sin(ang)*Bl*.8,0,-(1-math.cos(ang))*Bl*.55)); w=H*.075*(1-t)**.8+H*.004
        nrm=Vector((0,-math.sin(ang+math.pi/2),-(math.cos(ang+math.pi/2)-0)))*0+Vector((0,math.sin(ang)*.0,1)).normalized()
        a=bm.verts.new(top+p); b=bm.verts.new(top+p+Vector((0,0,-w)).normalized()*w if False else top+p+Vector((-math.sin(ang)*w*.2,0,-w)))
        if prev: bm.faces.new((prev[0],prev[1],b,a))
        prev=(a,b)
    me=bpy.data.meshes.new('blade'); bm.to_mesh(me); bm.free(); o=bpy.data.objects.new('blade',me); bpy.context.collection.objects.link(o)
    bpy.context.view_layer.objects.active=o; m=o.modifiers.new('s','SOLIDIFY'); m.thickness=H*.008; m.offset=0; bpy.ops.object.modifier_apply(modifier='s'); jag(o,H*.002)
    out.append(_tag(o,hand,mat)); out+=spike(c,hand,top,Vector((.3,0,1)),H*.12,H*.015,mat)
    return out
REG.update({k:globals()[k] for k in('chest_armour','fauld','heavy_pauldrons','gauntlets','hood','scythe')})

# ---------- v6: model-sheet parts for horde-bone.png (spiked helm, giant asymmetric pauldron, carapace)
def spiked_helm(c,mat='rust_iron',spikes=9,peak=.16):
    p=c.P('head'); R=c.hr*c.H*.5; out=[]
    bpy.ops.mesh.primitive_uv_sphere_add(segments=14,ring_count=9,radius=R*1.12,location=p+Vector((0,R*.05,R*.12))); h=bpy.context.object; h.scale=(.92,1.0,1.05); _apply(h)
    import bmesh; bm=bmesh.new(); bm.from_mesh(h.data); bmesh.ops.delete(bm,geom=[v for v in bm.verts if v.co.y<-R*.45 and v.co.z<R*.25],context='VERTS'); bm.to_mesh(h.data); bm.free()
    jag(h,R*.04); m=h.modifiers.new('s','SOLIDIFY'); m.thickness=c.H*.006; bpy.context.view_layer.objects.active=h; bpy.ops.object.modifier_apply(modifier='s'); out.append(_tag(h,'head',mat))
    out+=spike(c,'head',p+Vector((0,R*.1,R*.9)),Vector((0,.15,1)),c.H*peak,R*.35,mat)            # central peak
    for i in range(spikes):                                                                   # ridge spikes front-to-back + sides
        a=-.9+1.8*i/(spikes-1); base=p+Vector((math.sin(a)*R*.9,R*.1,math.cos(a)*R*.85))
        out+=spike(c,'head',base,Vector((math.sin(a)*1.2,random.uniform(-.2,.3),math.cos(a))),c.H*random.uniform(.04,.08),R*.13,mat)
    return out
def giant_pauldron(c,side='.l',mat='rust_iron',size=1.0,spikes=12,layers=5):
    sx=1 if side=='.l' else -1; p=c.P('upperarm'+side)+Vector((sx*c.H*.02,0,c.H*.05)); out=[]
    for i in range(layers):
        out+=scrap(c,'upperarm'+side,p+Vector((sx*c.H*.02*i,c.H*random.uniform(-.01,.01),-c.H*.035*i)),(c.H*.2*size*(1-.1*i),c.H*.17*size),mat,(random.uniform(-.2,.2),sx*(.35+.18*i),0))
    for i in range(spikes):
        a=random.uniform(-1.2,1.2); out+=spike(c,'upperarm'+side,p+Vector((sx*c.H*random.uniform(0,.1)*size,c.H*math.sin(a)*.06,c.H*random.uniform(-.04,.04))),
            Vector((sx*random.uniform(.4,1.2),math.sin(a)*.6,random.uniform(.3,1.1))),c.H*random.uniform(.07,.17)*size,c.H*.016*size,mat)
    return out
def carapace(c,mat='bone',rows=5,spikes=14):
    out=[]; A,B=c.P('hips'),c.P('neck')
    for i in range(rows):
        t=i/(rows-1); p=A.lerp(B,.25+.7*t)+Vector((0,c.H*.07,0))
        out+=scrap(c,'chest' if t>.4 else 'spine',p,(c.H*(.2-.05*abs(t-.6)),c.H*.1),mat,(math.pi/2-.4,0,0))
    for i in range(spikes):
        t=random.uniform(.3,1); p=A.lerp(B,t)+Vector((random.uniform(-.09,.09)*c.H,c.H*.09,0))
        out+=spike(c,'chest' if t>.55 else 'spine',p,Vector((p.x*3,1,random.uniform(.2,.9))),c.H*random.uniform(.06,.14),c.H*.014,mat)
    return out
REG.update({k:globals()[k] for k in('spiked_helm','giant_pauldron','carapace')})
