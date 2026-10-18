import bpy,sys
bpy.ops.wm.read_factory_settings(use_empty=True)
for f in sys.argv[sys.argv.index('--')+1:]:
    bpy.ops.import_scene.gltf(filepath=f)
for o in bpy.data.objects: print(o.name,o.type,[round(x,2) for x in o.dimensions],o.parent.name if o.parent else '', o.parent_type, o.parent_bone)
a=[o for o in bpy.data.objects if o.type=='ARMATURE']
if a: print([b.name for b in a[0].data.bones])
