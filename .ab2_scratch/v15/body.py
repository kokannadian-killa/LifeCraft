import sys,io,numpy as np,cv2
from PIL import Image
sys.path.insert(0,'.'); from meas import load,getf
def emis(ref,c,v):
    d=f'assets/sprites/player/{c}/views/{v}/'; return np.array(Image.open(io.BytesIO(getf(ref,d+'atlas_emissive.webp',True))).convert('L'))
def body_bottom(ref,c,v,frs):
    m,A=load(ref,c,v); E=emis(ref,c,v); cw,ch=m['cell']; cols=m['cols']; E=cv2.resize(E,(A.shape[1],A.shape[0]))
    out=[]
    for i in frs:
        sl=np.s_[(i//cols)*ch:(i//cols+1)*ch,(i%cols)*cw:(i%cols+1)*cw]; t=A[sl]; e=E[sl]
        rgb=t[...,:3].astype(float); sat=rgb.max(2)-rgb.min(2); bright=rgb.mean(2)
        ok=(t[...,3]>128)&(e<40)&~((bright>150)&(sat<60))
        rows=np.where(ok.sum(1)>=2)[0]; out.append(m['pivot_px'][1]-int(rows.max()))
    return out
if __name__=='__main__':
    ref=sys.argv[1]
    for c in sys.argv[2:]:
        for v in ('front','34','side','back'): print(c,v,'idle0',body_bottom(ref,c,v,[0]),'attack',body_bottom(ref,c,v,range(20,28)))
