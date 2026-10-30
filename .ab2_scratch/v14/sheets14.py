import json,numpy as np
from PIL import Image,ImageDraw,ImageFont
P='/workspace/lifecraft/web-artbot2/assets/sprites/player'; OUT='/workspace/lifecraft/art-drop/_contact'
f=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',13)
C=['necromancer','necromancer_f','sorcerer','sorcerer_f']; V=['front','34','side','back']
IOU={l.split(' ',1)[0]:json.loads(l.split(' ',1)[1]) for l in open('iou_final.txt')}
def frames(c,v,clip='walk',sc=1.5):
    d=f'{P}/{c}/views/{v}/'; m=json.load(open(d+'frames.json')); cw,ch=m['cell']; cols=m['cols']
    A=Image.open(d+'atlas_albedo.webp').convert('RGBA'); E=Image.open(d+'atlas_emissive.webp').convert('RGB').resize(A.size,Image.BILINEAR)
    k=m['clips'][clip]; fr=[]
    for i in range(k['start'],k['start']+k['count']):
        b=((i%cols)*cw,(i//cols)*ch,(i%cols+1)*cw,(i//cols+1)*ch)
        a=np.asarray(A.crop(b)).astype(float)/255; e=np.asarray(E.crop(b)).astype(float)/255
        rgb=a[...,:3]*a[...,3:]+(1-a[...,3:])*.38+e*.6; fr.append(Image.fromarray((np.clip(rgb,0,1)*255).astype(np.uint8)).resize((round(cw*sc),round(ch*sc)),Image.LANCZOS))
    return fr,k
rows=[]
for c in C:
    for v in V: fr,k=frames(c,v); rows.append((f'{c} {v}',f"IoU vs f0 max {IOU[c][v]['max']:.3f}",fr))
LW=190; W=LW+8*192+10; H=sum(r[2][0].height for r in rows)+30
im=Image.new('RGB',(W,H),(60,62,60)); dr=ImageDraw.Draw(im); dr.text((6,6),f'Artbot2 v14 walk (8 frames @ 10 fps; emissive added for preview). Silhouette IoU vs walk frame 0, alpha>60 (ArtBot v57_pack metric); target side <= 0.6',fill=(235,235,235),font=f); y=30
for name,io,fr in rows:
    dr.text((6,y+fr[0].height//2-16),name,fill=(235,235,235),font=f); dr.text((6,y+fr[0].height//2+2),io,fill=(255,210,120) if 'side' in name else (190,190,190),font=f); x=LW
    for t in fr: im.paste(t,(x,y)); x+=t.width
    y+=fr[0].height
im.save(f'{OUT}/anims_v14_walk.png',optimize=True); print(im.size)
for c in C:
    F=[frames(c,v,sc=2)[0] for v in V]; w=sum(x[0].width for x in F); h=F[0][0].height
    gif=[]
    for i in range(8):
        g=Image.new('RGB',(w,h+18),(60,62,60)); x=0; d=ImageDraw.Draw(g)
        for v,fr in zip(V,F): g.paste(fr[i],(x,18)); d.text((x+4,2),f'{c} {v}',fill=(230,230,230),font=f); x+=fr[i].width
        gif.append(g.convert('P',palette=Image.ADAPTIVE,colors=255))
    gif[0].save(f'{OUT}/{c}_walk_v14.gif',save_all=True,append_images=gif[1:],duration=100,loop=0,optimize=True); print(c)
