"""Lord death FX: over the death clip, a burst of the lord's colour (expanding ring + radial rays) and the lord's sigil flaring up behind/above the body, into albedo (premult-ish glow) and emissive. usage: lord_death_fx.py <lord_dir> r,g,b"""
import sys, json, glob, math, numpy as np
from PIL import Image, ImageDraw, ImageFilter
d=sys.argv[1]; col=np.array([int(x) for x in sys.argv[2].split(',')],float)
sig=Image.open(f'{d}/sigil.png').convert('RGBA')
for fj in glob.glob(f'{d}/views/*/frames.json'):
    vd=fj.rsplit('/',1)[0]; m=json.load(open(fj)); cw,ch=m['cell']; cols=m['cols']; c=m['clips']['death']
    A=Image.open(f'{vd}/atlas_albedo.webp').convert('RGBA'); E=Image.open(f'{vd}/atlas_emissive.webp').convert('RGBA')
    es=E.width/A.width
    for k in range(c['count']):
        u=k/max(c['count']-1,1); idx=c['start']+k; r,cc=divmod(idx,cols); x0,y0=cc*cw,r*ch
        fx=Image.new('RGBA',(cw,ch)); g=ImageDraw.Draw(fx); cx,cy=cw/2,ch*.45
        a1=max(0,math.sin(min(u/.7,1)*math.pi))   # burst envelope
        R=cw*(.1+.55*u)
        for w_,al in ((10,.25),(5,.6),(2,1)): g.ellipse((cx-R,cy-R*.8,cx+R,cy+R*.8),outline=(*col.astype(int),int(255*a1*al)),width=max(1,int(w_*cw/192)))
        for i in range(14):   # rays
            ang=i/14*2*math.pi+u; L=R*(1.1+.4*math.sin(i*1.7))
            g.line((cx+math.cos(ang)*R*.3,cy+math.sin(ang)*R*.25,cx+math.cos(ang)*L,cy+math.sin(ang)*L*.8),fill=(*col.astype(int),int(170*a1)),width=max(1,int(2*cw/192)))
        s_=int(cw*(.35+.5*u)); sg=sig.resize((s_,s_)); sa=np.asarray(sg).astype(float); sa[...,3]*=max(0,math.sin(min(u/.8,1)*math.pi))
        sg=Image.fromarray(sa.astype(np.uint8)); fx.alpha_composite(sg,(int(cx-s_/2),int(ch*.25-s_/2)))
        glow=fx.filter(ImageFilter.GaussianBlur(4*cw/192)); fx=Image.alpha_composite(glow,fx)
        tile=A.crop((x0,y0,x0+cw,y0+ch)); out=Image.alpha_composite(fx,tile) if u<.35 else Image.alpha_composite(tile,fx)
        A.paste(out,(x0,y0))
        ew,eh=max(1,int(cw*es)),max(1,int(ch*es)); et=E.crop((int(x0*es),int(y0*es),int(x0*es)+ew,int(y0*es)+eh)); et=Image.alpha_composite(et.convert('RGBA'),fx.resize((ew,eh))); E.paste(et,(int(x0*es),int(y0*es)))
    A.save(f'{vd}/atlas_albedo.webp',quality=58,alpha_quality=50,method=6); E.save(f'{vd}/atlas_emissive.webp',quality=45,method=6)
print('death fx',d)
