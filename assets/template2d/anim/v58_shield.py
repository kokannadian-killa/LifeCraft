"""v58 part-composite: put the on-model kite shield (cut from the v57 side_std GenerateImage key) FORWARD in front of the torso
on shield-less GenerateImage side keys, so the side view carries the shield forward/across the body like the 34/front views.
usage: v58_shield.py   (writes keys/holy_knight/side_h<name>.png for every entry in FIST)"""
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
K='/workspace/artbot_tmp/v57/keys/holy_knight'
# shield outline in side_std key coords (traced by eye, 1-2 px inside the rim)
POLY=[(62,207),(100,196),(135,192),(141,205),(142,237),(138,270),(130,310),(120,357),(108,403),(98,437),(90,458),(85,443),(77,403),(70,353),(65,303),(63,253)]
HANDLE=(102,282)            # grip point on the shield (key coords)
SX=.6                       # side-on foreshortening of the face (shield turned to point forward)
# fist centre per shield-less key (key coords, read by eye from the strips) + per-key shield scale (halo ratio) + tilt (deg, + = top leans back)
FIST={'n0':(15,170,1.0,0),'na':(38,172,1.0,2),'nb':(15,170,1.0,0),'nc':(48,174,1.0,-2),'nd':(28,172,1.0,0),
      'ns1':(88,167,.98,3),'nk1':(50,165,.96,-2),'ns2':(80,165,.97,3),'nk2':(58,165,.97,-2),
      'nwindup':(30,198,.91,6),'nmid':(21,218,.91,4),'nimpact':(112,168,.86,-4),'nrecover':(33,239,.89,0)}
# weapon pixels that stay IN FRONT of the shield (slash crossing the body): segment (x0,y0,x1,y1,halfwidth) in key coords
FRONT={'nimpact':(12,172,141,273,9)}
def shield_layer():
    im=Image.open(f'{K}/side_std.png').convert('RGBA'); m=Image.new('L',im.size,0); ImageDraw.Draw(m).polygon(POLY,fill=255)
    m=m.filter(ImageFilter.GaussianBlur(.7)); a=np.array(im); a[...,3]=(a[...,3]/255.*np.array(m)).astype(np.uint8)
    x0,y0=min(p[0] for p in POLY)-2,min(p[1] for p in POLY)-2; x1,y1=max(p[0] for p in POLY)+3,max(p[1] for p in POLY)+3
    sh=Image.fromarray(a).crop((x0,y0,x1,y1)); return sh,(HANDLE[0]-x0,HANDLE[1]-y0)
def rim_dark(sh):
    # a thin darker edge on the trailing (right) side so the turned shield reads as having thickness
    a=np.array(sh).astype(float); al=a[...,3]>40; ed=al&~np.roll(al,-3,axis=1); a[ed,:3]*=.55; return Image.fromarray(a.astype(np.uint8))
if __name__=='__main__':
    sh0,(hx,hy)=shield_layer()
    for n,(fx,fy,s,tilt) in FIST.items():
        body=Image.open(f'{K}/side_{n}.png').convert('RGBA')
        sh=sh0.resize((max(1,int(sh0.width*SX*s)),int(sh0.height*s)),Image.LANCZOS); sh=rim_dark(sh); gx,gy=hx*SX*s,hy*s
        pad=200; big=Image.new('RGBA',(sh.width+2*pad,sh.height+2*pad),(0,0,0,0)); big.alpha_composite(sh,(pad,pad))
        big=big.rotate(tilt,resample=Image.BICUBIC,center=(pad+gx,pad+gy))
        ox,oy=int(round(fx-6-(pad+gx))),int(round(fy-(pad+gy)))
        W=max(body.width,ox+big.width)-min(0,ox); H=max(body.height,oy+big.height)-min(0,oy); dx,dy=-min(0,ox),-min(0,oy)
        out=Image.new('RGBA',(W,H),(0,0,0,0)); out.alpha_composite(body,(dx,dy)); out.alpha_composite(big,(ox+dx,oy+dy))
        if n in FRONT:
            x0,y0,x1,y1,hw=FRONT[n]; a=np.array(body); Y,X=np.mgrid[:a.shape[0],:a.shape[1]]; dx_,dy_=x1-x0,y1-y0; L=np.hypot(dx_,dy_)
            t=((X-x0)*dx_+(Y-y0)*dy_)/L; d=np.abs((X-x0)*dy_-(Y-y0)*dx_)/L; a[...,3]=np.where((d<hw)&(t>-4)&(t<L+4),a[...,3],0)
            out.alpha_composite(Image.fromarray(a),(dx,dy))
        bb=out.getchannel('A').point(lambda v:255 if v>10 else 0).getbbox(); out=out.crop(bb)
        # keep the sole on the key's bottom row (feet pivot reference): crop only below if the shield hangs past the boots
        out.save(f'{K}/side_h{n}.png'); print(n,'->',out.size)
