import sys,numpy as np
from PIL import Image,ImageDraw
sys.path.insert(0,'.'); from meas import load
# view.py out.png ref scale char:view:t0-t1 ...
out,ref,sc=sys.argv[1],sys.argv[2],int(sys.argv[3]); rows=[]
for spec in sys.argv[4:]:
    c,v,r=spec.split(':'); a,b=map(int,r.split('-')); m,A=load(ref,c,v); cw,ch=m['cell']; cols=m['cols']; py=m['pivot_px'][1]
    row=Image.new('RGB',(cw*sc*(b-a+1),ch*sc),(70,72,80))
    for j,i in enumerate(range(a,b+1)):
        t=Image.fromarray(A[(i//cols)*ch:(i//cols+1)*ch,(i%cols)*cw:(i%cols+1)*cw]); bg=Image.new('RGBA',(cw,ch),(70,72,80,255)); bg.alpha_composite(t)
        im=bg.convert('RGB').resize((cw*sc,ch*sc),Image.NEAREST); d=ImageDraw.Draw(im); d.line([(0,py*sc),(cw*sc,py*sc)],fill=(255,60,60)); d.text((3,3),f'{c[:6]} {v} {i}',fill=(255,255,0))
        row.paste(im,(j*cw*sc,0))
    rows.append(row)
W=max(r.width for r in rows); o=Image.new('RGB',(W,sum(r.height for r in rows)))
y=0
for r in rows: o.paste(r,(0,y)); y+=r.height
o.save(out)
