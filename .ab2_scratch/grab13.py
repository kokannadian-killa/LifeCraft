# usage: grab.py <since_epoch> name1 name2 ...  (names like cottage_burned_out_n_front). Copies newest N attachments since, matches by silhouette IoU (Hungarian), writes gen_<name>.jpg
import sys,os,glob,numpy as np
from PIL import Image
from scipy.optimize import linear_sum_assignment
A='/cursor/stores/store-b7d925bf-0aaa-4394-9af3-95edfe2490b3/grok-bot/agents/030688ef-b5bf-45cd-9d8b-6b5fee19719f/attachments'
D='/workspace/lifecraft/art-drop/_artbot2/v12'; O=os.environ.get('GRAB_OUT',D)
since=float(sys.argv[1]); names=sys.argv[2:]
fs=sorted([f for f in glob.glob(A+'/**/*',recursive=True) if os.path.isfile(f) and os.path.getmtime(f)>since],key=os.path.getmtime)
used=set(open(D+'/_chk/used.txt').read().split()) if os.path.exists(D+'/_chk/used.txt') else set()
fs=[f for f in fs if f not in used][-len(names):]
def key(im):
    a=np.asarray(im.convert('RGB')).astype(int); r,g,b=a[...,0],a[...,1],a[...,2]
    mx=a.max(-1);mn=a.min(-1); bg=(mx-mn<14)&(mx>95)&(mx<175)
    m=~bg; return np.asarray(Image.fromarray((m*255).astype('uint8')))
AR={}
def bbmask(m):
    ys,xs=np.nonzero(m>127)
    if len(xs)==0: return np.zeros((64,64),bool)
    bbmask.ar=(xs.max()-xs.min()+1)/(ys.max()-ys.min()+1)
    c=Image.fromarray(m[ys.min():ys.max()+1,xs.min():xs.max()+1]).resize((64,64)); return np.asarray(c)>127
G=[];GA=[]
for f in fs: G.append(bbmask(key(Image.open(f)))); GA.append(bbmask.ar)
R=[];RA=[]
for n in names: R.append(bbmask(key(Image.open(f'{D}/ref_{n}.png')))); RA.append(bbmask.ar)
C=np.array([[ (g&r).sum()/max((g|r).sum(),1) for r in R] for g in G])
S=C-np.array([[abs(np.log(a/b)) for b in RA] for a in GA])
ri,ci=linear_sum_assignment(-S)
with open(D+'/_chk/used.txt','a') as u:
  for i,j in zip(ri,ci):
    Image.open(fs[i]).convert('RGB').save(f'{O}/gen_{names[j]}.jpg',quality=95); u.write(fs[i]+'\n')
    with open(O+'/gen_files_mtime.txt','a') as l: l.write(f'{os.path.getmtime(fs[i]):.0f} {fs[i]} -> gen_{names[j]}.jpg IoU={C[i,j]:.2f}\n')
    print(names[j],f'{C[i,j]:.2f}',os.path.basename(fs[i]))
