"""Artbot2 v7 procedural 'photo-real-ish' materials for Cycles: wood grain, cracked stone, rusty/peeling iron.
Every material gets: object-space textures, bump, AO crevice darkening, pointiness edge wear, ground dirt gradient, lichen on up-facing faces."""
import bpy
def _n(nt,t,**kw):
    n=nt.nodes.new(t)
    for k,v in kw.items():
        if k in n.inputs: n.inputs[k].default_value=v
        else: setattr(n,k,v)
    return n
def _ramp(nt,stops):
    r=nt.nodes.new('ShaderNodeValToRGB'); E=r.color_ramp.elements
    E[0].position,E[0].color=stops[0][0],(*stops[0][1],1); E[1].position,E[1].color=stops[-1][0],(*stops[-1][1],1)
    for p,c in stops[1:-1]: e=E.new(p); e.color=(*c,1)
    return r
def _mix(nt,a,b,fac,mode='MIX'):
    m=nt.nodes.new('ShaderNodeMix'); m.data_type='RGBA'; m.blend_type=mode; L=nt.links.new
    if isinstance(fac,float): m.inputs['Factor'].default_value=fac
    else: L(fac,m.inputs['Factor'])
    L(a,m.inputs['A']) if not isinstance(a,tuple) else m.inputs['A'].__setattr__('default_value',(*a,1))
    L(b,m.inputs['B']) if not isinstance(b,tuple) else m.inputs['B'].__setattr__('default_value',(*b,1))
    return m.outputs['Result']
def _math(nt,op,a,b=None,clamp=True):
    m=nt.nodes.new('ShaderNodeMath'); m.operation=op; m.use_clamp=clamp; L=nt.links.new
    (L(a,m.inputs[0]) if not isinstance(a,(int,float)) else m.inputs[0].__setattr__('default_value',a))
    if b is not None: (L(b,m.inputs[1]) if not isinstance(b,(int,float)) else m.inputs[1].__setattr__('default_value',b))
    return m.outputs[0]
def _rng(nt,v,a,b,c=0.,d=1.):
    m=_n(nt,'ShaderNodeMapRange'); m.inputs['From Min'].default_value=a; m.inputs['From Max'].default_value=b; m.inputs['To Min'].default_value=c; m.inputs['To Max'].default_value=d; nt.links.new(v,m.inputs['Value']); return m.outputs['Result']
def pbr(name,kind,tint=(1,1,1),paint=None,lichen=.5,dirt=.6,scale=1.,rust_amt=1.,matte=0.):
    m=bpy.data.materials.new(name); m.use_nodes=True; nt=m.node_tree; L=nt.links.new; B=nt.nodes['Principled BSDF']
    tc=_n(nt,'ShaderNodeTexCoord'); mp=_n(nt,'ShaderNodeMapping'); mp.inputs['Scale'].default_value=(scale,scale,scale); L(tc.outputs['Object'],mp.inputs['Vector']); V=mp.outputs['Vector']
    nz=_n(nt,'ShaderNodeTexNoise',Scale=4.,Detail=8.,Roughness=.6); L(V,nz.inputs['Vector']); N=nz.outputs['Fac']
    fine=_n(nt,'ShaderNodeTexNoise',Scale=40.,Detail=4.); L(V,fine.inputs['Vector'])
    if kind=='wood':
        wv=_n(nt,'ShaderNodeTexWave',wave_type='BANDS',bands_direction='X',Scale=9.,Distortion=6.,Detail=8.); L(V,wv.inputs['Vector'])
        g=_ramp(nt,[(0,(.045,.037,.03)),(.45,(.15,.13,.105)),(.7,(.22,.2,.17)),(1,(.11,.095,.08))]); L(wv.outputs['Fac'],g.inputs[0])   # silvered, weathered grey-brown
        col=_mix(nt,g.outputs[0],(.06,.05,.04),_rng(nt,N,.55,.75,0,.6),'MULTIPLY')
        h=_math(nt,'ADD',wv.outputs['Fac'],_math(nt,'MULTIPLY',fine.outputs['Fac'],.6)); rough=.85; bs=.35
        crack=_n(nt,'ShaderNodeTexWave',wave_type='BANDS',bands_direction='X',Scale=2.5,Distortion=14.,Detail=2.); L(V,crack.inputs['Vector'])
        cm=_rng(nt,crack.outputs['Fac'],.0,.04,1,0); col=_mix(nt,col,(.02,.015,.01),_math(nt,'MULTIPLY',cm,.9))   # splits along the grain
        h=_math(nt,'SUBTRACT',h,_math(nt,'MULTIPLY',cm,.8),clamp=False)
    elif kind=='stone':
        vo=_n(nt,'ShaderNodeTexVoronoi',feature='DISTANCE_TO_EDGE',Scale=4.5,Randomness=1.); L(V,vo.inputs['Vector'])
        g=_ramp(nt,[(0,(.07,.07,.065)),(.5,(.16,.155,.145)),(1,(.24,.23,.215))]); L(N,g.inputs[0])
        cm=_math(nt,'MULTIPLY',_rng(nt,vo.outputs['Distance'],.0,.012,1,0),_rng(nt,fine.outputs['Fac'],.35,.6))   # thin, broken cracks
        col=_mix(nt,g.outputs[0],(.03,.03,.03),_math(nt,'MULTIPLY',cm,.95))
        h=_math(nt,'SUBTRACT',_math(nt,'ADD',N,_math(nt,'MULTIPLY',fine.outputs['Fac'],.5)),_math(nt,'MULTIPLY',cm,1.2),clamp=False); rough=.92; bs=.5; lichen=lichen*1.4
    elif kind=='birch':   # white papery bark, black horizontal lenticels/marks, peeling tan curls
        bm=_n(nt,'ShaderNodeMapping'); bm.inputs['Scale'].default_value=(3,3,26); L(tc.outputs['Object'],bm.inputs['Vector'])
        mk=_n(nt,'ShaderNodeTexNoise',Scale=2.,Detail=3.); L(bm.outputs['Vector'],mk.inputs['Vector'])
        marks=_math(nt,'MULTIPLY',_rng(nt,mk.outputs['Fac'],.6,.66),_rng(nt,N,.35,.55))
        g=_ramp(nt,[(0,(.55,.53,.49)),(1,(.78,.76,.71))]); L(fine.outputs['Fac'],g.inputs[0])
        peel=_rng(nt,N,.66,.7); col=_mix(nt,g.outputs[0],(.45,.3,.2),_math(nt,'MULTIPLY',peel,.8))
        col=_mix(nt,col,(.02,.02,.02),marks); h=_math(nt,'ADD',_math(nt,'MULTIPLY',peel,.5),_math(nt,'MULTIPLY',marks,-.6),clamp=False); rough=.75; bs=.4; lichen=lichen*.6
    elif kind=='furrow':  # rough deeply furrowed grey-brown bark (poplar/cottonwood)
        fm=_n(nt,'ShaderNodeMapping'); fm.inputs['Scale'].default_value=(9,9,1.4); L(tc.outputs['Object'],fm.inputs['Vector'])
        fv=_n(nt,'ShaderNodeTexVoronoi',feature='DISTANCE_TO_EDGE',Scale=2.); L(fm.outputs['Vector'],fv.inputs['Vector'])
        ridge=_rng(nt,fv.outputs['Distance'],0,.18)
        g=_ramp(nt,[(0,(.03,.028,.025)),(.4,(.14,.13,.115)),(1,(.26,.245,.22))]); L(ridge,g.inputs[0])
        col=_mix(nt,g.outputs[0],(.6,.6,.6),_rng(nt,N,.5,.8,0,.5),'MULTIPLY'); h=_math(nt,'ADD',ridge,_math(nt,'MULTIPLY',fine.outputs['Fac'],.3)); rough=.95; bs=.9
    elif kind=='scaly':   # spruce: thin red-brown plates with dark seams
        sm=_n(nt,'ShaderNodeMapping'); sm.inputs['Scale'].default_value=(14,14,7); L(tc.outputs['Object'],sm.inputs['Vector'])
        sv=_n(nt,'ShaderNodeTexVoronoi',feature='DISTANCE_TO_EDGE',Scale=1.); L(sm.outputs['Vector'],sv.inputs['Vector'])
        plate=_rng(nt,sv.outputs['Distance'],0,.08)
        g=_ramp(nt,[(0,(.025,.015,.01)),(.5,(.16,.085,.05)),(1,(.24,.14,.09))]); L(plate,g.inputs[0])
        col=_mix(nt,g.outputs[0],(.5,.5,.5),_rng(nt,N,.55,.75,0,.5),'MULTIPLY'); h=_math(nt,'ADD',plate,_math(nt,'MULTIPLY',fine.outputs['Fac'],.3)); rough=.9; bs=.6
    elif kind=='leaf':    # foliage: hue/value variation, dead brown patches, strong AO inside the canopy (set via tint)
        lv=_n(nt,'ShaderNodeTexNoise',Scale=22.,Detail=4.); L(V,lv.inputs['Vector'])
        g=_ramp(nt,[(0,(.015,.035,.012)),(.5,(.04,.085,.025)),(1,(.09,.13,.04))]); L(lv.outputs['Fac'],g.inputs[0])
        dead=_rng(nt,N,.62,.7); dc=_ramp(nt,[(0,(.12,.07,.03)),(1,(.24,.16,.07))]); L(fine.outputs['Fac'],dc.inputs[0])
        col=_mix(nt,g.outputs[0],dc.outputs[0],_math(nt,'MULTIPLY',dead,paint[0] if paint else .8))
        h=_math(nt,'ADD',lv.outputs['Fac'],fine.outputs['Fac']); rough=.8; bs=.5; lichen=0.; dirt=0.
    else:   # iron: dark metal, rust blooms + vertical rust streaks, optional peeling paint
        st_m=_n(nt,'ShaderNodeMapping'); st_m.inputs['Scale'].default_value=(14,14,1.2); L(tc.outputs['Object'],st_m.inputs['Vector'])
        sn=_n(nt,'ShaderNodeTexNoise',Scale=3.,Detail=4.); L(st_m.outputs['Vector'],sn.inputs['Vector'])
        rust=_math(nt,'MAXIMUM',_rng(nt,N,.52+.14*(1-rust_amt),.66+.1*(1-rust_amt)),_rng(nt,sn.outputs['Fac'],.62+.12*(1-rust_amt),.74+.1*(1-rust_amt)))
        rc=_ramp(nt,[(0,(.10,.035,.015)),(.5,(.30,.11,.035)),(1,(.45,.2,.07))]); L(fine.outputs['Fac'],rc.inputs[0])
        base=(.05,.05,.055)
        if paint:
            peel=_rng(nt,_math(nt,'ADD',N,_math(nt,'MULTIPLY',fine.outputs['Fac'],.3)),.66,.69)   # crisp paint-chip edges
            pc=_mix(nt,paint,_math(nt,'MULTIPLY',fine.outputs['Fac'],1.0) if False else (paint[0]*.6,paint[1]*.6,paint[2]*.6),_rng(nt,fine.outputs['Fac'],.3,.7))
            col=_mix(nt,pc,rc.outputs[0],_math(nt,'MULTIPLY',peel,1.0)); h=_math(nt,'ADD',_math(nt,'MULTIPLY',peel,.6),fine.outputs['Fac'])
        else:
            col=_mix(nt,base,rc.outputs[0],rust); h=_math(nt,'ADD',_math(nt,'MULTIPLY',rust,.5),fine.outputs['Fac'])
        L(_rng(nt,rust,0,1,(.35 if not paint else .5)+.4*matte,.95),B.inputs['Roughness']); L(_rng(nt,rust,0,1,.75-.45*matte,.1),B.inputs['Metallic']); rough=None; bs=.3; lichen=lichen*.3
    col=_mix(nt,col,tint,1.,'MULTIPLY')
    geo=_n(nt,'ShaderNodeNewGeometry')
    # lichen / moss on up-facing surfaces, patchy
    sep=_n(nt,'ShaderNodeSeparateXYZ'); L(geo.outputs['Normal'],sep.inputs[0]); up=_rng(nt,sep.outputs['Z'],.3,.8)
    ln=_n(nt,'ShaderNodeTexNoise',Scale=9.,Detail=6.); L(V,ln.inputs['Vector']); lm=_math(nt,'MULTIPLY',_math(nt,'MULTIPLY',_rng(nt,ln.outputs['Fac'],.55,.62),up),lichen)
    lc=_ramp(nt,[(0,(.06,.075,.03)),(1,(.2,.21,.1))]); L(fine.outputs['Fac'],lc.inputs[0]); col=_mix(nt,col,lc.outputs[0],lm)
    # dirt/damp gradient toward the base (world Z)
    sz=_n(nt,'ShaderNodeSeparateXYZ'); L(geo.outputs['Position'],sz.inputs[0]); dz=_math(nt,'MULTIPLY',_rng(nt,sz.outputs['Z'],0.,.7,1,0),dirt)
    col=_mix(nt,col,(.035,.028,.02),_math(nt,'MULTIPLY',dz,_rng(nt,N,.2,.8,.6,1.)))
    # edge wear (pointiness) + AO crevices
    ew=_rng(nt,geo.outputs['Pointiness'],.53,.6,0,.25); col=_mix(nt,col,_mix(nt,col,(1.3,1.25,1.2),1.,'MULTIPLY'),ew)
    ao=_n(nt,'ShaderNodeAmbientOcclusion',samples=8); ao.inputs['Distance'].default_value=.9 if kind=='leaf' else .25; aof=_rng(nt,ao.outputs['AO'],0,1,.12 if kind=='leaf' else .35,1)
    col=_mix(nt,col,_mix(nt,(0,0,0),(1,1,1),aof),1.,'MULTIPLY')
    L(col,B.inputs['Base Color'])
    if rough is not None: L(_rng(nt,dz,0,1,rough,rough-.35),B.inputs['Roughness'])   # damp = glossier near the ground
    bump=_n(nt,'ShaderNodeBump'); bump.inputs['Strength'].default_value=bs; bump.inputs['Distance'].default_value=.02; L(h,bump.inputs['Height']); L(bump.outputs['Normal'],B.inputs['Normal'])
    return m
