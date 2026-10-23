# v65 raven: render every clip x view to per-frame npz (lit image, camera-space normal, emission) + meta.json
# blender -b raven.blend -P raven_render.py -- <outdir> [views=side,34,front,back,below] [res=384] [samples=48] [clips=...] [save_blend=path]
import bpy, sys, os, json, math
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import raven_scene as RS, raven_clips as RC
a=dict(x.split('=',1) for x in sys.argv[sys.argv.index('--')+2:]); out=sys.argv[sys.argv.index('--')+1]
views=a.get('views','side,34,front,back,below').split(','); res=int(a.get('res',384)); samples=int(a.get('samples',48)); ortho=float(a.get('ortho',1.24))
clips=a.get('clips',','.join(RC.ORDER)).split(',')
fo=RS.setup(res=res,samples=samples,ortho=ortho); os.makedirs(out,exist_ok=True)
FEET=(.02,0.,-RC.H_PERCH)
sc=bpy.context.scene; f=1; meta={'clips':{},'res':res,'ortho':ortho,'views':{}}
plan=[]
for c in clips:
    fr,fps,loop=RC.frames(c); meta['clips'][c]={'count':len(fr),'fps':fps,'loop':loop,'flight':c in RC.FLIGHT,
        'root_offset_m':[None if r is None else [round(r[0]-FEET[0],4),round(r[1],4),round(r[2],4)] for _,r in fr]}
    for i,(P,_) in enumerate(fr): plan.append((c,i,P,f)); f+=1
# keyframe the whole timeline (template .blend keeps the animation)
for c,i,P,fn in plan: RS.apply_pose(P); RS.keyframe(fn)
sc.frame_start=1; sc.frame_end=f-1
if 'save_blend' in a: bpy.ops.wm.save_as_mainfile(filepath=a['save_blend'],copy=True)
for v in views:
    RS.set_view(v); os.makedirs(f'{out}/{v}',exist_ok=True)
    meta['views'][v]={'feet_px':RS.project(v,FEET,res,ortho),'centre_px':RS.project(v,(0,0,0),res,ortho)}
    for c,i,P,fn in plan:
        p=f'{out}/{v}/{c}_{i:02d}.npz'
        if os.path.exists(p): continue
        sc.frame_set(fn); RS.apply_pose(P)   # explicit pose == keyed pose
        RS.render_to(fo,f'/tmp/rv_{os.getpid()}',p,v)
    print('VIEW DONE',v,flush=True)
json.dump(meta,open(f'{out}/meta.json','w'),indent=1)
print('RENDER DONE')
