import sys,json,io,subprocess,numpy as np
from PIL import Image
SP='/workspace/lifecraft/web-artbot2'
def getf(ref,p,b=False):
    if ref=='WT': return open(f'{SP}/{p}','rb').read() if b else open(f'{SP}/{p}').read()
    x=subprocess.run(['git','show',f'{ref}:{p}'],capture_output=True,cwd=SP).stdout; return x if b else x.decode()
def load(ref,char,v,sub=''):
    d=f'assets/sprites/player/{char}/views/{v}/{sub}'; m=json.loads(getf(ref,d+'frames.json'))
    A=np.array(Image.open(io.BytesIO(getf(ref,d+'atlas_albedo.webp',True))).convert('RGBA')); return m,A
def tiles(m,A,clip):
    cw,ch=m['cell']; cols=m['cols']; c=m['clips'][clip]
    return [A[(i//cols)*ch:(i//cols+1)*ch,(i%cols)*cw:(i%cols+1)*cw] for i in range(c['start'],c['start']+c['count'])]
def bottom(t):
    a=t[...,3]>128; rows=np.where(a.sum(1)>=2)[0]; return int(rows.max()) if len(rows) else -1
def iou(a,b): a=a>60; b=b>60; return float((a&b).sum()/max(1,(a|b).sum()))
if __name__=='__main__':
    ref=sys.argv[1]; chars=sys.argv[2:]; out={}
    for c in chars:
        out[c]={}
        for v in ('front','34','side','back'):
            m,A=load(ref,c,v); py=m['pivot_px'][1]
            W=tiles(m,A,'walk'); I=tiles(m,A,'idle'); At=tiles(m,A,'attack'); Rn=tiles(m,A,'run')
            r=[round(iou(W[0][...,3],t[...,3]),3) for t in W]
            out[c][v]=dict(iou_max=max(r[1:]),iou_mean=round(float(np.mean(r[1:])),3),pivot_y=py,
              idle_off=[py-bottom(t) for t in I],run_off=[py-bottom(t) for t in Rn],walk_off=[py-bottom(t) for t in W],atk_off=[py-bottom(t) for t in At])
            print(c,v,json.dumps(out[c][v]))
