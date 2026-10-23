# v65 raven: render every clip x view to per-frame npz (lit image, camera-space normal, emission) + meta.json
# blender -b raven.blend -P raven_render.py -- <outdir> [views=side,34,front,back,below] [res=384] [samples=48] [clips=...] [save_blend=path] [perch_ortho=auto]
# v65b: perched clips (perch_idle, hop, caw) get their own tighter framing: one ortho scale shared by all perched clips+views (so the bird keeps one size),
#       per-view camera target = centre of the union bbox of every perched frame (evaluated geometry) -> the bird fills the cell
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
from mathutils import Vector
PERCH=[c for c in clips if c in ('perch_idle','hop','caw')]
def perch_points(clip):
    pts=[]; dg=bpy.context.evaluated_depsgraph_get()
    for c,i,P,fn in plan:
        if c!=clip: continue
        sc.frame_set(fn); RS.apply_pose(P); dg.update()
        for o in sc.objects:
            if o.type!='MESH' or not o.name.startswith('raven') or o.hide_render: continue
            oe=o.evaluated_get(dg); me=oe.to_mesh(); M=o.matrix_world
            pts+= [M@me.vertices[k].co for k in range(0,len(me.vertices),3)]; oe.to_mesh_clear()
    return pts
# per perched clip: one ortho for all views (union bbox over its frames, 8% margin, 0.02 m steps), per-view target = bbox centre
pframe={}; portho={}
for c in PERCH:
    pts=perch_points(c); ext=[]
    for v in views:
        F,U,Rt=RS.cam_basis(v); xs=[p.dot(Rt) for p in pts]; ys=[p.dot(U) for p in pts]
        cx,cy=(min(xs)+max(xs))/2,(min(ys)+max(ys))/2; pframe[(c,v)]=list(Rt*cx+U*cy); ext.append(max(max(xs)-min(xs),max(ys)-min(ys)))
    portho[c]=math.ceil(max(ext)*1.08/.02)*.02
    meta['clips'][c]['ortho']=round(portho[c],4); meta['clips'][c]['target']={v:[round(x,5) for x in pframe[(c,v)]] for v in views}
    print('PERCH ortho',c,portho[c],flush=True)
for v in views:
    os.makedirs(f'{out}/{v}',exist_ok=True)
    meta['views'][v]={'feet_px':RS.project(v,FEET,res,ortho),'centre_px':RS.project(v,(0,0,0),res,ortho)}
    for c in PERCH: meta['clips'][c].setdefault('feet_px',{})[v]=RS.project(v,FEET,res,portho[c],pframe[(c,v)])
    cur=None
    for c,i,P,fn in plan:
        want=c if c in PERCH else None
        if want!=cur or i==0:
            cur=want; RS.set_view(v,pframe[(c,v)] if want else (0,0,0),roll=RC.LIGHT_ROLL.get(c,0.)); bpy.data.objects['cam'].data.ortho_scale=portho[c] if want else ortho
        p=f'{out}/{v}/{c}_{i:02d}.npz'
        if os.path.exists(p): continue
        sc.frame_set(fn); RS.apply_pose(P)   # explicit pose == keyed pose
        RS.render_to(fo,f'/tmp/rv_{os.getpid()}',p,v)
    print('VIEW DONE',v,flush=True)
json.dump(meta,open(f'{out}/meta.json','w'),indent=1)
print('RENDER DONE')
