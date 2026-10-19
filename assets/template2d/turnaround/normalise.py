"""Free turnaround template: normalise a Grok Imagine (GenerateImage) view onto the sheet format.
1024x1536, figure height 1340 px, feet at y=1460, centred on the figure's ground contact, background = the front sheet's flat grey
(rembg isnet matte, so the generated bg tint/seams are flattened). usage:
  normalise.py <front.png> <raw.jpg> <out.png> [--mirror] [--like]
  --like: match the front sheet's canvas size, figure height, feet line and bg (for sheets not in the 1024x1536 player format; also
          use it for quadrupeds, whose figure height is then matched to the front's)."""
import sys,numpy as np
from PIL import Image,ImageFilter
from rembg import remove,new_session
S=new_session('isnet-general-use')
def corner(a): return np.median(np.concatenate([a[:30,:30],a[:30,-30:],a[-30:,:30],a[-30:,-30:]]).reshape(-1,3),0)
def norm(front,raw,out,mirror=False,like=False,W=1024,H=1536,FH=1340,FEET=1460):
    F=Image.open(front).convert('RGB'); bg=corner(np.asarray(F,np.float32))
    if like:
        fm=np.asarray(remove(F,session=S,only_mask=True))>40; fy=np.where(fm.any(1))[0]; W,H=F.size; FH=fy[-1]-fy[0]+1; FEET=fy[-1]+1
    im=Image.open(raw).convert('RGB')
    if mirror: im=im.transpose(Image.FLIP_LEFT_RIGHT)
    m=remove(im,session=S,only_mask=True); ma=np.asarray(m)>40
    ys,xs=np.where(ma); y0,y1,x0,x1=ys.min(),ys.max(),xs.min(),xs.max()
    s=FH/(y1-y0+1)
    foot=ma[max(y0,y1-int((y1-y0)*.06)):y1+1]; fx=np.where(foot.any(0))[0]; cx=(fx.min()+fx.max())/2   # centre on feet
    rgb=im.resize((round(im.width*s),round(im.height*s)),Image.LANCZOS); mk=m.resize(rgb.size,Image.LANCZOS).filter(ImageFilter.GaussianBlur(1))
    need=int(2*max(cx-x0,x1-cx)*s*1.04)
    if need>W: W=need+(need%2)   # wide figures (wings, quadrupeds): widen the canvas, never shrink the figure
    ox=round(W/2-cx*s); oy=round(FEET-(y1+1)*s)
    can=Image.new('RGB',(W,H),tuple(int(v) for v in bg)); can.paste(rgb,(ox,oy),mk)
    can.save(out); return dict(scale=round(s,3),bbox_w=int((x1-x0)*s),out=out)
if __name__=='__main__':
    a=[x for x in sys.argv[1:] if x!='--mirror']; a=[x for x in a if x!='--like']; print(norm(*a[:3],mirror='--mirror' in sys.argv,like='--like' in sys.argv))
