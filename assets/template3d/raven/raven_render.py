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
# v65i: per-view bank variants (RC.BANK_ROLL_V) get their own keyed timeline frames
VAR={}
for v in views:
    for c in clips:
        if c in RC.LIGHT_ROLL and RC.bank_roll(c,v)!=RC.LIGHT_ROLL[c]:
            VAR[(c,v)]=[]
            for P,_ in RC.bank_frames(c,v): VAR[(c,v)].append((P,f)); f+=1
            meta['clips'][c].setdefault('roll_deg',{})[v]=RC.bank_roll(c,v)
# keyframe the whole timeline (template .blend keeps the animation)
for c,i,P,fn in plan+[(None,None,P,fn) for L in VAR.values() for P,fn in L]: RS.apply_pose(P); RS.keyframe(fn)
sc.frame_start=1; sc.frame_end=f-1
if 'save_blend' in a: bpy.ops.wm.save_as_mainfile(filepath=a['save_blend'],copy=True)
from mathutils import Vector
PERCH=[c for c in clips if c in ('perch_idle','hop','caw')]
# v65h: camera elevation per clip/view/frame: perched = RS.PERCH_ELEV (level, 0 deg) so the bird reads the same height in every view;
# takeoff eases perched -> flight elevation over the clip (smoothstep), land eases flight -> perched by frame 12 (frames 12-15 = perch pose)
def elev_for(c,i,v):
    if v not in RS.PERCH_ELEV: return None
    pe=RS.PERCH_ELEV[v]; fe=RS.VIEWS[v][0]; n=meta['clips'][c]['count']
    if c in ('perch_idle','hop','caw'): return pe
    if c=='takeoff': t=RC.ss(i/(n-1)); return pe+(fe-pe)*t
    if c=='land': t=RC.ss(min(1.,i/12)); return fe+(pe-fe)*t
    return None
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
# v65d: per perched clip AND view: ortho = that view's union bbox (v65e: then the max over views is used for every view) over the clip's frames (8% margin, 0.02 m steps) so the
# narrow front/back silhouettes fill their cells too (frames.json clips[c].cell_m is per view); target = bbox centre
pframe={}; portho={}
def contact(fn):
    # perch contact = centroid of the toe/tarsus vertices within 6 mm of the lowest one (evaluated geometry), + that lowest z
    dg=bpy.context.evaluated_depsgraph_get(); sc.frame_set(fn); dg.update(); pts=[]
    for S in 'LR':
        for n in ('raven_toes.'+S,'raven_tarsus.'+S):
            o=bpy.data.objects[n]; oe=o.evaluated_get(dg); me=oe.to_mesh(); pts+=[o.matrix_world@v.co for v in me.vertices]; oe.to_mesh_clear()
    z0=min(p.z for p in pts); con=[p for p in pts if p.z<z0+.006]; return sum(con,Vector())/len(con),z0,con
for c in PERCH:
    pts=perch_points(c)
    for v in views:
        F,U,Rt=RS.cam_basis(v,elev_for(c,0,v)); xs=[p.dot(Rt) for p in pts]; ys=[p.dot(U) for p in pts]
        cx,cy=(min(xs)+max(xs))/2,(min(ys)+max(ys))/2; pframe[(c,v)]=list(Rt*cx+U*cy)
        portho[(c,v)]=math.ceil(max(max(xs)-min(xs),max(ys)-min(ys))*1.08/.02)*.02
    # v65e: ONE ortho (cell_m) per clip across all views (max of the per-view extents) so the bird never changes size when the
    # game blends views; per-view target (bbox centre) only shifts the bird inside its cell, the feet pivot is still per view
    om=max(portho[(c,v)] for v in views)
    for v in views: portho[(c,v)]=om
    meta['clips'][c]['ortho']={v:round(portho[(c,v)],4) for v in views}; meta['clips'][c]['target']={v:[round(x,5) for x in pframe[(c,v)]] for v in views}
    print('PERCH ortho',c,meta['clips'][c]['ortho'],flush=True)
# v65d: perched pivot = measured perch contact (perch_idle frame 0), not the IK target guess; per-frame contact kept for QA
FEET0=None; BAND={}; BAND0=None
# v65d(b): the pivot in each VIEW is the visually lowest point of that contact band (x = band centroid, y = lowest projected
# band vertex), so the feet's bottom pixel row sits on the pivot row in every view (the near foot is lower than the 3D centroid in elevated views)
def vis_contact(band,v,c):
    e=elev_for(c,0,v); q=[RS.project(v,b,res,portho[(c,v)],pframe[(c,v)],e) for b in band]; cen=RS.project(v,sum(band,Vector())/len(band),res,portho[(c,v)],pframe[(c,v)],e)
    return [cen[0],max(y for _,y in q)]
for c in PERCH:
    fns=[fn for cc,i,P,fn in plan if cc==c]; cons=[contact(fn) for fn in fns]; ref=cons[0]
    if FEET0 is None: FEET0=ref[0]; BAND0=ref[2]
    meta['clips'][c]['contact_m']=[[round(p.x,5),round(p.y,5),round(p.z,5)] if z0<ref[1]+.003 else None for p,z0,_ in cons]
    BAND[c]=[b if z0<ref[1]+.003 else None for _,z0,b in cons]
if FEET0 is not None:
    FEET=(FEET0.x,FEET0.y,FEET0.z); print('FEET contact',[round(x,4) for x in FEET],flush=True)
    for c in meta['clips']:   # root offsets relative to the measured contact point
        ro=meta['clips'][c]['root_offset_m']; fr,_,_=RC.frames(c)
        meta['clips'][c]['root_offset_m']=[None if r is None else [round(r[0]-FEET[0],4),round(r[1]-FEET[1],4),round(r[2]-RC.H_PERCH-FEET[2],4)] for _,r in fr]
meta['feet_m']=list(FEET)
RV=a.get('rviews',','.join(views)).split(',')   # v65h: rviews= renders a subset of views with the framing of all views (tests)
for v in [x for x in views if x in RV]:
    os.makedirs(f'{out}/{v}',exist_ok=True)
    meta['views'][v]={'feet_px':RS.project(v,FEET,res,ortho),'centre_px':RS.project(v,(0,0,0),res,ortho)}
    for c in PERCH:
        meta['clips'][c].setdefault('feet_px',{})[v]=vis_contact(BAND0,v,c)
        meta['clips'][c].setdefault('contact_px',{})[v]=[None if b is None else vis_contact(b,v,c) for b in BAND[c]]
    tl=RS.TAIL_LIFT_V.get(v,0.)   # v65i: per-view perched tail lift -> re-key the timeline (Cycles renders the keyed pose)
    if tl!=RS.TAIL_LIFT:
        RS.TAIL_LIFT=tl
        for c,i,P,fn in plan+[(None,None,P,fn) for L in VAR.values() for P,fn in L]: RS.apply_pose(P); RS.keyframe(fn)
    for c in PERCH: meta['clips'][c].setdefault('tail_lift_deg',{})[v]=tl
    cur=None
    for c,i,P,fn in plan:
        if (c,v) in VAR: P,fn=VAR[(c,v)][i]
        want=c if c in PERCH else None; e=elev_for(c,i,v)
        meta['clips'][c].setdefault('elev_deg',{}).setdefault(v,[]).append(None if e is None else round(e,3))
        if (want,e,c)!=cur or i==0:
            cur=(want,e,c); RS.set_view(v,pframe[(c,v)] if want else (0,0,0),roll=RC.bank_roll(c,v),elev=e); bpy.data.objects['cam'].data.ortho_scale=portho[(c,v)] if want else ortho
        p=f'{out}/{v}/{c}_{i:02d}.npz'
        if os.path.exists(p) or ('only' in a and i not in [int(x) for x in a['only'].split(':')]): continue   # v65h: only=0:4 renders a frame subset (tests)
        sc.frame_set(fn); RS.apply_pose(P)   # explicit pose == keyed pose
        RS.set_crown(0. if e is None else RS.CROWN_D*(1.-e/RS.VIEWS[v][0]))   # v65h: perched crown gloss damping, eased with the camera elevation
        RS.render_to(fo,f'/tmp/rv_{os.getpid()}',p,v,e)
    print('VIEW DONE',v,flush=True)
json.dump(meta,open(f'{out}/meta.json','w'),indent=1)
print('RENDER DONE')
