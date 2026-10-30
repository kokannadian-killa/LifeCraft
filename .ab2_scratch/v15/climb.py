import sys,os,json,math,random,numpy as np
sys.path.insert(0,'/workspace/lifecraft/web-artbot2/assets/sprites/src')
import anim_v15_ab2 as M
from anim_v13_ab2 import Rig,LM
char,view,n,seed=sys.argv[1],sys.argv[2],int(sys.argv[3]),int(sys.argv[4]); space=json.loads(sys.argv[5]); p=json.loads(sys.argv[6])
LEANMAX=float(os.environ.get('LEANMAX',12)); DYMAX=float(os.environ.get('DYMAX',4))
rig=Rig(char,view); m=json.load(open(f'{rig.dir}/frames.json')); cw,ch=m['cell']
s,ox,oy,CM,ek,rb,fi=M.fit(rig,m,rig.dir); rig.ylim=(10-oy)/s; kind=LM[char]['kind']
def ev(p):
    M.PRM.clear(); M.PRM.update(p); al=[]; ln=[]; dys=[]
    for i in range(8):
        pose,_=M.WALK[kind](rig,i); acc,_=rig.render(pose); (full,half),dy=M.locked(acc,acc[...,3],s,ox,oy,cw,ch,rb); al.append(np.clip(full[...,3],0,1)); ln.append(M.lean(rig,pose)); dys.append(dy)
    r=[M.iou(al[0],a) for a in al]; hl=max(abs(x['head']) for x in ln); tl=max(abs(x['trunk']) for x in ln); dr=max(dys)-min(dys)
    obj=max(r[1:])+.2*np.mean(r[1:])+.05*max(0,hl-LEANMAX)+.05*max(0,tl-LEANMAX)+.03*max(0,dr-DYMAX)
    return obj,max(r[1:]),float(np.mean(r[1:])),hl,dr
rng=random.Random(seed); best=ev(p); print('start',[round(x,3) for x in best],flush=True)
for t in range(n):
    q=dict(p)
    for k in rng.sample(list(space),rng.randint(1,3)):
        lo,hi=space[k]; q[k]=round(min(hi,max(lo,q.get(k,(lo+hi)/2)+rng.gauss(0,(hi-lo)*.15))),2)
    r=ev(q)
    if r[0]<best[0]: best=r; p=q; print(t,[round(x,3) for x in r],json.dumps(p),flush=True)
print('BEST',[round(x,3) for x in best],json.dumps(p))
