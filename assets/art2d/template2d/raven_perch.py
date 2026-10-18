"""Perch our rendered raven (upright 'peck' frame) on a figure's shoulder: finds the shoulder top from a rembg matte,
scales the bird to the figure, tilts it upright, darkens it to the scene, adds talons-overlap + contact shadow."""
import numpy as np, sys
from PIL import Image, ImageFilter, ImageEnhance
sys.path.insert(0,'/workspace/lifecraft/art/template2d'); import cutout
RAV='/workspace/lifecraft/art/sprites/ravens/raven/_png/atlas_albedo.png'
def raven(frame=31,flip=False):
    R=Image.open(RAV).convert('RGBA'); r,c=divmod(frame,8); rv=R.crop((c*128,r*128,c*128+128,r*128+128)); rv=rv.crop(rv.getbbox())
    return rv.transpose(Image.FLIP_LEFT_RIGHT) if flip else rv
def perch(src,dst,side='left',size=.2,tilt=-8,flip=False,frame=31):
    im=Image.open(src).convert('RGB'); a=cutout.matte(np.array(im)); h,w=a.shape
    ys,xs=np.where(a>.5); x0,x1,y0=xs.min(),xs.max(),ys.min(); bw=x1-x0
    # shoulder column: 27% in from the figure edge on the chosen side; perch = first opaque pixel from the top below the head
    cx=int(x0+bw*.2) if side=='left' else int(x1-bw*.2); col=a[:,cx]; top=int(np.argmax(col>.5))
    rv=raven(frame,flip); s=size*bw/rv.width; rv=rv.resize((max(1,int(rv.width*s)),max(1,int(rv.height*s))),Image.LANCZOS).rotate(tilt,expand=True,resample=Image.BICUBIC)
    rv=ImageEnhance.Brightness(rv).enhance(.8)
    base=im.convert('RGBA'); px=cx-rv.width//2; py=top-int(rv.height*.92)
    sh=Image.new('RGBA',base.size,(0,0,0,0)); m=Image.new('L',base.size,0); m.paste(rv.split()[3].point(lambda v:v*0.55),(px+int(rv.width*.08),py+int(rv.height*.12))); sh.putalpha(m.filter(ImageFilter.GaussianBlur(6)))
    base.alpha_composite(sh); base.alpha_composite(rv,(px,py)); base.convert('RGB').save(dst); return (cx,top)
if __name__=='__main__': print(perch(*sys.argv[1:3]))
