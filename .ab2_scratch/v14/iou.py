import sys,json,io,subprocess,numpy as np
from PIL import Image
def iou(a,b):
    a=a>60; b=b>60; return float((a&b).sum()/max(1,(a|b).sum()))
def meas(getf,char,views=('front','34','side','back')):
    out={}
    for v in views:
        d=f'assets/sprites/player/{char}/views/{v}'
        m=json.loads(getf(d+'/frames.json')); cw,ch=m['cell']; cols=m['cols']
        AL=Image.open(io.BytesIO(getf(d+'/atlas_albedo.webp',True))).convert('RGBA')
        c=m['clips']['walk']; T=[np.array(AL.crop(((i%cols)*cw,(i//cols)*ch,(i%cols+1)*cw,(i//cols+1)*ch)))[...,3] for i in range(c['start'],c['start']+c['count'])]
        r=[round(iou(T[0],t),3) for t in T]; out[v]=dict(max=max(r[1:]),mean=round(float(np.mean(r[1:])),3),all=r)
    return out
if __name__=='__main__':
    ref=sys.argv[1]; chars=sys.argv[2:]
    def getf(p,b=False):
        if ref=='WT': return open(p,'rb').read() if b else open(p).read()
        x=subprocess.run(['git','show',f'{ref}:{p}'],capture_output=True).stdout; return x if b else x.decode()
    for c in chars: print(c,json.dumps(meas(getf,c)))
