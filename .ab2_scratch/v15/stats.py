import sys,io,json,numpy as np,cv2
from PIL import Image
sys.path.insert(0,'.'); from meas import load,getf
def px(ref,c,clips=('idle',),views=('front','34','side','back')):
    out=[]
    for v in views:
        m,A=load(ref,c,v); cw,ch=m['cell']; cols=m['cols']
        d=f'assets/sprites/player/{c}/views/{v}/'; E=np.array(Image.open(io.BytesIO(getf(ref,d+'atlas_emissive.webp',True))).convert('L')); E=cv2.resize(E,(A.shape[1],A.shape[0]))
        for cl in clips:
            cc=m['clips'][cl]
            for i in range(cc['start'],cc['start']+cc['count']):
                sl=np.s_[(i//cols)*ch:(i//cols+1)*ch,(i%cols)*cw:(i%cols+1)*cw]; t=A[sl]; e=E[sl]; k=(t[...,3]>200)&(e<25); out.append(t[...,:3][k])
    return np.concatenate(out)
def st(rgb):
    lab=cv2.cvtColor(rgb.reshape(-1,1,3).astype(np.uint8),cv2.COLOR_RGB2LAB).reshape(-1,3).astype(float); L=lab[:,0]*100/255; a=lab[:,1]-128; b=lab[:,2]-128
    hsv=cv2.cvtColor(rgb.reshape(-1,1,3).astype(np.uint8),cv2.COLOR_RGB2HSV).reshape(-1,3)
    return dict(L=[round(float(np.percentile(L,p)),1) for p in (10,25,50,75,90)],a=round(float(a.mean()),2),b=round(float(b.mean()),2),sat=round(float(hsv[:,1].mean()),1),rgb=[round(float(x),1) for x in rgb.mean(0)])
if __name__=='__main__':
    ref=sys.argv[1]; clips=tuple(sys.argv[2].split(','))
    for c in sys.argv[3:]: print(c,json.dumps(st(px(ref,c,clips))))
