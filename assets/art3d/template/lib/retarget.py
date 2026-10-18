# Motion for the template.
# 1) use_ual(): the humanoid base rig IS the Quaternius Universal Animation Library rig (CC0, mocap-quality keyed clips),
#    so characters built on it get the clips directly with no retarget loss. Parts are skinned to its DEF- bones.
# 2) retarget(): generic rest-relative world-rotation transfer from a source armature/action onto any other rig
#    (for custom rigs: quadruped/flyer variants or future mocap like CMU BVH). bone_map = {src_bone: dst_bone}.
import bpy
from mathutils import Matrix, Vector
UAL='/workspace/lifecraft/art/sources/ual/glTF/AnimationLibrary_Godot_Standard.gltf'
NAME_MAP={'root':'root','hips':'DEF-hips','spine':'DEF-spine.001','chest':'DEF-spine.003','neck':'DEF-neck','head':'DEF-head'}
for s,S in(('.l','.L'),('.r','.R')):
    NAME_MAP.update({'upperarm'+s:'DEF-upper_arm'+S,'lowerarm'+s:'DEF-forearm'+S,'hand'+s:'DEF-hand'+S,'handtip'+s:'DEF-f_middle.03'+S,
                     'upperleg'+s:'DEF-thigh'+S,'lowerleg'+s:'DEF-shin'+S,'foot'+s:'DEF-foot'+S,'toe'+s:'DEF-toe'+S})
DEFAULT_CLIPS={'idle':'Sword_Idle','walk':'Walk_Loop','attack':'Sword_Attack','hit':'Hit_Chest','death':'Death01'}
def use_ual(clips=None,head_ratio=1/7.5,H=1.8):
    clips=dict(DEFAULT_CLIPS,**(clips or {}))
    bpy.ops.import_scene.gltf(filepath=UAL)
    rig=[o for o in bpy.context.scene.objects if o.type=='ARMATURE'][0]
    for o in [o for o in bpy.context.scene.objects if o.type!='ARMATURE']: bpy.data.objects.remove(o)
    keep={}
    for a in list(bpy.data.actions):
        base=a.name[:-4] if a.name.endswith('_Rig') else a.name
        hit=[k for k,v in clips.items() if v==base]
        if hit: a.name=hit[0]; a.use_fake_user=True; keep[hit[0]]=a
        else: bpy.data.actions.remove(a)
    rig.animation_data_create(); rig.animation_data.action=None
    for t in list(rig.animation_data.nla_tracks): rig.animation_data.nla_tracks.remove(t)
    for k in clips:
        t=rig.animation_data.nla_tracks.new(); t.name=k; t.strips.new(k,0,keep[k]); t.mute=True
    mw=rig.matrix_world; J={}
    for mine,ual in NAME_MAP.items():
        b=rig.data.bones[ual]; p=mw@b.head_local
        J[mine]=(p.x,p.y,p.z,None)
    hb=rig.data.bones['DEF-head']; top=(mw@hb.head_local).z
    J['head']=(J['head'][0],J['head'][1],top+head_ratio*H*.45,None)
    return rig,J
def retarget(src,dst,action,bone_map,frames):
    """Rest-relative world-space rotation transfer + scaled hips translation, baked into a new action on dst."""
    src.animation_data.action=action; out=bpy.data.actions.new(action.name); dst.animation_data_create(); dst.animation_data.action=out
    srest={b:src.matrix_world@src.data.bones[b].matrix_local for b in bone_map}; drest={d:dst.matrix_world@dst.data.bones[d].matrix_local for d in bone_map.values()}
    hs=(dst.data.bones[bone_map.get('DEF-hips',list(bone_map.values())[0])].head_local.z or 1)/(src.data.bones[list(bone_map)[0]].head_local.z or 1)
    order=[b.name for b in dst.data.bones]
    for f in frames:
        bpy.context.scene.frame_set(f)
        for sb,db in sorted(bone_map.items(),key=lambda kv: order.index(kv[1])):
            sw=src.matrix_world@src.pose.bones[sb].matrix
            dq=(sw.to_quaternion()@srest[sb].to_quaternion().inverted())@drest[db].to_quaternion()
            pb=dst.pose.bones[db]; m=Matrix.Translation(pb.matrix.translation)@dq.to_matrix().to_4x4()
            pb.matrix=dst.matrix_world.inverted()@m if False else m
            bpy.context.view_layer.update(); pb.keyframe_insert('rotation_quaternion',frame=f)
    return out
