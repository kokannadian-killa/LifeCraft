# Materials library: procedural Blender node materials, baked to textures at export. mk(name, palette, damage)
import bpy
def _base(name):
    m=bpy.data.materials.new(name); m.use_nodes=True; return m,m.node_tree.nodes,m.node_tree.links,m.node_tree.nodes['Principled BSDF']
def _ramp(N,c0,c1,c2=None):
    r=N.new('ShaderNodeValToRGB'); e=r.color_ramp.elements; e[0].color=c0+(1,) if len(c0)==3 else c0; e[1].color=c1+(1,) if len(c1)==3 else c1
    if c2: x=e.new(.5); x.color=c2+(1,)
    return r
def surface(name,pal,damage=0,scale=8,crack=.03,rough=.8,metal=0,emit=None):
    m,N,L,b=_base(name); tc=N.new('ShaderNodeTexCoord')
    nz=N.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value=scale; nz.inputs['Detail'].default_value=10; L.new(tc.outputs['Object'],nz.inputs['Vector'])
    gr=N.new('ShaderNodeTexNoise'); gr.inputs['Scale'].default_value=scale*6; gr.inputs['Detail'].default_value=12; L.new(tc.outputs['Object'],gr.inputs['Vector'])
    r=_ramp(N,pal['dark'],pal['light'],pal.get('mid')); L.new(nz.outputs['Fac'],r.inputs[0])
    vo=N.new('ShaderNodeTexVoronoi'); vo.feature='DISTANCE_TO_EDGE'; vo.inputs['Scale'].default_value=scale*1.3; L.new(tc.outputs['Object'],vo.inputs['Vector'])
    ck=N.new('ShaderNodeMapRange'); ck.inputs[1].default_value=0; ck.inputs[2].default_value=crack*(1+2*damage); ck.inputs[3].default_value=1; ck.inputs[4].default_value=0; L.new(vo.outputs['Distance'],ck.inputs[0])
    ao=N.new('ShaderNodeAmbientOcclusion'); ao.inputs['Distance'].default_value=.06; ao.samples=16
    geo=N.new('ShaderNodeNewGeometry'); ew=N.new('ShaderNodeMapRange'); ew.inputs[1].default_value=.5; ew.inputs[2].default_value=.58; L.new(geo.outputs['Pointiness'],ew.inputs[0])
    c=r.outputs[0]
    def mix(fac,col,mode='MIX',a=None,b_=None):
        x=N.new('ShaderNodeMix'); x.data_type='RGBA'; x.blend_type=mode
        if isinstance(fac,(int,float)): x.inputs[0].default_value=fac
        else: L.new(fac,x.inputs[0])
        L.new(a,x.inputs[6])
        if isinstance(col,tuple): x.inputs[7].default_value=tuple(col)+(1,) if len(col)==3 else col
        else: L.new(col,x.inputs[7])
        return x.outputs[2]
    c=mix(ew.outputs[0],pal.get('edge',(.6,.55,.45)),'SCREEN',c)          # edge wear
    c=mix(ck.outputs[0],pal.get('crevice',(.02,.015,.01)),'MIX',c)         # cracks / crevices
    stain=N.new('ShaderNodeMapRange'); stain.inputs[1].default_value=.62-.15*damage; stain.inputs[2].default_value=.7-.15*damage; L.new(gr.outputs['Fac'],stain.inputs[0])
    c=mix(stain.outputs[0],pal.get('stain',(.12,.03,.02)),'MULTIPLY',c)   # rust / blood / soot
    c=mix(ao.outputs['AO'],ao.outputs['Color'],'MULTIPLY',c) if False else mix(.0,(1,1,1),'MIX',c)
    aom=N.new('ShaderNodeMix'); aom.data_type='RGBA'; aom.blend_type='MULTIPLY'; aom.inputs[0].default_value=1; L.new(c,aom.inputs[6]); L.new(ao.outputs['AO'],aom.inputs[7])
    L.new(aom.outputs[2],b.inputs['Base Color'])
    bump=N.new('ShaderNodeBump'); bump.inputs['Strength'].default_value=.5; hs=N.new('ShaderNodeMath'); hs.operation='SUBTRACT'; L.new(gr.outputs['Fac'],hs.inputs[0]); L.new(ck.outputs[0],hs.inputs[1])
    L.new(hs.outputs[0],bump.inputs['Height']); L.new(bump.outputs[0],b.inputs['Normal'])
    b.inputs['Roughness'].default_value=rough; b.inputs['Metallic'].default_value=metal
    if emit: b.inputs['Emission Color'].default_value=emit+(1,); L.new(ck.outputs[0],b.inputs['Emission Strength'])
    return m
LIB={
 'bone':      dict(scale=9, crack=.025,rough=.55,pal=dict(dark=(.20,.16,.11),mid=(.42,.36,.26),light=(.62,.55,.42),edge=(.75,.70,.58),crevice=(.03,.02,.015),stain=(.30,.10,.06))),
 'rust_iron': dict(scale=6, crack=.015,rough=.42,metal=.75,pal=dict(dark=(.10,.05,.03),mid=(.30,.12,.05),light=(.42,.30,.24),edge=(.55,.52,.5),crevice=(.02,.01,.01),stain=(.25,.08,.02))),
 'cloth':     dict(scale=14,crack=.0, rough=.95,pal=dict(dark=(.05,.035,.03),mid=(.12,.06,.05),light=(.22,.12,.09),edge=(.25,.2,.18),crevice=(.01,.01,.01),stain=(.25,.03,.02))),
 'ash':       dict(scale=8, crack=.03,rough=.9,emit=(1,.25,.03),pal=dict(dark=(.02,.02,.02),mid=(.07,.06,.055),light=(.16,.14,.12),edge=(.3,.27,.24),crevice=(.6,.12,.02),stain=(.05,.05,.05))),
 'moss_bark': dict(scale=7, crack=.02,rough=.9,pal=dict(dark=(.04,.05,.02),mid=(.12,.16,.06),light=(.22,.26,.12),edge=(.35,.33,.25),crevice=(.01,.015,.01),stain=(.05,.08,.02))),
 'wood':      dict(scale=5, crack=.02,rough=.85,pal=dict(dark=(.07,.05,.03),mid=(.16,.11,.07),light=(.26,.19,.12),edge=(.4,.33,.25),crevice=(.01,.01,.005),stain=(.06,.05,.03))),
}
def make(key,damage=0,override=None):
    d=dict(LIB[key]); 
    if override: d=dict(d,pal=dict(d['pal'],**{k:tuple(v) for k,v in override.items()}))
    pal=d.pop('pal'); return surface(key+('_dmg' if damage else ''),pal,damage,**d)
def glow(color,strength=12):
    m,N,L,b=_base('glow'); b.inputs['Base Color'].default_value=color+(1,); b.inputs['Emission Color'].default_value=color+(1,); b.inputs['Emission Strength'].default_value=strength; return m
