# High-poly detail pass + high->low bake helpers.
import bpy, numpy as np
def gn_scatter(obj,density=900,size=.012,spike_density=60,spike_len=.05,seed=0):
    ng=bpy.data.node_groups.new('detail','GeometryNodeTree'); ng.interface.new_socket('Geometry',in_out='INPUT',socket_type='NodeSocketGeometry'); ng.interface.new_socket('Geometry',in_out='OUTPUT',socket_type='NodeSocketGeometry')
    N=ng.nodes; L=ng.links; gi=N.new('NodeGroupInput'); go=N.new('NodeGroupOutput'); j=N.new('GeometryNodeJoinGeometry'); L.new(gi.outputs[0],j.inputs[0])
    def layer(dens,cone_r,cone_d,flat,sd):
        d=N.new('GeometryNodeDistributePointsOnFaces'); d.inputs['Density'].default_value=dens; d.inputs['Seed'].default_value=sd; L.new(gi.outputs[0],d.inputs['Mesh'])
        cn=N.new('GeometryNodeMeshCone'); cn.inputs['Vertices'].default_value=4; cn.inputs['Radius Bottom'].default_value=cone_r; cn.inputs['Depth'].default_value=cone_d
        ip=N.new('GeometryNodeInstanceOnPoints'); L.new(d.outputs['Points'],ip.inputs['Points']); L.new(cn.outputs['Mesh'],ip.inputs['Instance']); L.new(d.outputs['Rotation'],ip.inputs['Rotation'])
        rv=N.new('FunctionNodeRandomValue'); rv.data_type='FLOAT_VECTOR'; rv.inputs['Min'].default_value=(.5,.5,.5*flat); rv.inputs['Max'].default_value=(1.4,1.4,1.5*flat); L.new(rv.outputs['Value'],ip.inputs['Scale'])
        L.new(ip.outputs[0],j.inputs[0])
    layer(density,size,size*.5,.6,seed)            # scales / chips / rivets / pitting
    layer(spike_density,size*.8,spike_len,1,seed+7) # bone spurs
    r=N.new('GeometryNodeRealizeInstances'); L.new(j.outputs[0],r.inputs[0]); L.new(r.outputs[0],go.inputs[0])
    m=obj.modifiers.new('detail','NODES'); m.node_group=ng; return m
def make_high(low,H,cfg):
    hi=low.copy(); hi.data=low.data.copy(); hi.name=low.name+'_HIGH'; bpy.context.collection.objects.link(hi)
    for m in list(hi.modifiers): hi.modifiers.remove(m)
    sub=hi.modifiers.new('sub','SUBSURF'); sub.levels=sub.render_levels=cfg.get('subdiv',1); sub.subdivision_type='SIMPLE'
    gn_scatter(hi,cfg.get('density',900)/(H*H),cfg.get('size',.008)*H,cfg.get('spurs',50)/(H*H),cfg.get('spur_len',.03)*H)
    t=bpy.data.textures.new('pores','CLOUDS'); t.noise_scale=.01*H; d=hi.modifiers.new('pores','DISPLACE'); d.texture=t; d.strength=.003*H
    bpy.context.view_layer.objects.active=hi
    for m in list(hi.modifiers): bpy.ops.object.modifier_apply(modifier=m.name)
    return hi
def cavity_from_normal(nimg,strength=2.5):
    """curvature/cavity from a tangent-space normal map (divergence). returns (cavity 0..1, edges 0..1) as HxW arrays"""
    w,h=nimg.size; a=np.array(nimg.pixels[:]).reshape(h,w,4); nx=a[...,0]*2-1; ny=a[...,1]*2-1
    div=(np.roll(nx,-1,1)-np.roll(nx,1,1))+(np.roll(ny,-1,0)-np.roll(ny,1,0))
    return np.clip(-div*strength,0,1),np.clip(div*strength,0,1)
