import sys,os,json,math,random,numpy as np
sys.path.insert(0,'/workspace/lifecraft/web-artbot2/assets/sprites/src')
import anim_v15_ab2 as M
from anim_v13_ab2 import Rig,LM
char,view,n,seed=sys.argv[1],sys.argv[2],int(sys.argv[3]),int(sys.argv[4]); space=json.loads(sys.argv[5]); fixed=json.loads(sys.argv[6]) if len(sys.argv)>6 else {}
rig=Rig(char,view); m=json.load(open(f'{rig.dir}/frames.json')); cw,ch=m['cell']
s,ox,oy,CM,ek,rb,fi=M.fit(rig,m,rig.dir); rig.ylim=(10-oy)/s
kind=LM[char]['kind']
def ev(p):
    M.PRM.clear(); M.PRM.update(p); al=[]; ln=[]
    for i in range(8):
        pose,_=M.WALK[kind](rig,i); acc,_=rig.render(pose); (full,half),dy=M.locked(acc,acc[...,3],s,ox,oy,cw,ch,rb); al.append(np.clip(full[...,3],0,1)); ln.append(M.lean(rig,pose))
    r=[M.iou(al[0],a) for a in al]; return max(r[1:]),float(np.mean(r[1:])),max(abs(x['head']) for x in ln)
rng=random.Random(seed); res=[]
for t in range(n):
    p=dict(fixed); 
    for k,(lo,hi) in space.items(): p[k]=round(rng.uniform(lo,hi),2)
    mx,mn,hl=ev(p); res.append((mx,mn,hl,p)); print(round(mx,3),round(mn,3),hl,json.dumps(p),flush=True)
