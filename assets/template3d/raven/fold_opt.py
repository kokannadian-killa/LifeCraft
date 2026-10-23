import bpy,sys,random,math,json
sys.path.insert(0,'/workspace/lifecraft/web-raven/assets/template3d/raven')
import raven_scene as RS, raven_clips as RC
from mathutils import Vector
A=bpy.data.objects['raven_rig']; pb=A.pose.bones
# disable mesh evaluation cost: hide meshes from viewport depsgraph
for o in bpy.data.objects:
    if o.type=='MESH': o.hide_viewport=True
T={('fa.L','h'):(-.04,.064,.0),('hd.L','h'):(.045,.066,.025),('hd.L','t'):(-.045,.058,.035),('p9.L','t'):(-.29,.022,.025),('p5.L','t'):(-.25,.04,.018),
   ('s5.L','t'):(-.14,.066,-.005),('s1.L','t'):(-.17,.06,.01),('t2.L','t'):(-.12,.04,.05),('p1.L','t'):(-.20,.055,.01)}
KEYS=['flap','twist','sweep','elbow','wrist','fa_twist','hd_twist','hd_bend','el_bend']
def cost(w):
    P=RC.base_perch(); P['body']=[0,0,0]; P['neck']=[0,0]; P['head']=[0,0,0]
    P['wingL'].update(w); P['wingR'].update(w); RS.apply_pose(P)
    c=0
    for (b,e),t in T.items():
        bb=pb[b]; p=(A.matrix_world@(bb.head if e=='h' else bb.tail)); c+=(p-Vector(t)).length**2
    # keep feathers outside the body: sample secondary mid points
    for i in (1,4,7,10):
        bb=pb[f's{i}.L']; m=(bb.head+bb.tail)/2
        if m.y<.068 and m.x>-.12: c+=(.068-m.y)**2*20
    c+=sum(max(0,abs(w[k])-lim)**2*1e-4 for k,lim in (('hd_twist',45),('fa_twist',40),('twist',45),('el_bend',25),('hd_bend',25)))
    return c
import json as J
w=J.load(open('/workspace/artbot_tmp/v65/fold.json'))
best=cost(w); step=20.
random.seed(1)
for it in range(6000):
    k=random.choice(KEYS); n=dict(w); n[k]+=random.gauss(0,step)
    c=cost(n)
    if c<best: best,w=c,n
    if it%1200==1199: step*=.5; print(it,best,{k:round(v,1) for k,v in w.items()})
json.dump(w,open('/workspace/artbot_tmp/v65/fold.json','w'))
P=RC.base_perch(); P['body']=[0,0,0]; P['wingL'].update(w); RS.apply_pose(P)
for (b,e),t in T.items():
    bb=pb[b]; p=A.matrix_world@(bb.head if e=='h' else bb.tail); print(b,e,[round(x,3) for x in p],t)
