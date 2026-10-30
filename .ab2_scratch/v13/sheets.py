import json,numpy as np
from PIL import Image,ImageDraw,ImageFont
P='/workspace/lifecraft/web-artbot2/assets/sprites/player'
f=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',13)
C=['necromancer','necromancer_f','sorcerer','sorcerer_f']; V=['front','34','side','back']
for clip in ('walk','attack'):
  rows=[]
  for c in C:
    for v in V:
      d=f'{P}/{c}/views/{v}/'; m=json.load(open(d+'frames.json')); cw,ch=m['cell']; cols=m['cols']
      A=Image.open(d+'atlas_albedo.webp').convert('RGBA'); E=Image.open(d+'atlas_emissive.webp').convert('RGB').resize(A.size,Image.BILINEAR)
      k=m['clips'][clip]; fr=[]
      for i in range(k['start'],k['start']+k['count']):
        b=((i%cols)*cw,(i//cols)*ch,(i%cols+1)*cw,(i//cols+1)*ch)
        a=np.asarray(A.crop(b)).astype(float)/255; e=np.asarray(E.crop(b)).astype(float)/255
        rgb=a[...,:3]*a[...,3:]+(1-a[...,3:])*.38+e*.6; fr.append(Image.fromarray((np.clip(rgb,0,1)*255).astype(np.uint8)).resize((cw*3//2,ch*3//2),Image.LANCZOS))
      rows.append((f'{c} {v}',fr))
  LW=170; W=LW+8*192+10; H=sum(r[1][0].height for r in rows)+30
  im=Image.new('RGB',(W,H),(60,62,60)); dr=ImageDraw.Draw(im); dr.text((6,6),f'Artbot2 v13 {clip} ({k["count"]} frames @ {k["fps"]} fps; emissive added for preview)',fill=(235,235,235),font=f); y=30
  for name,fr in rows:
    dr.text((6,y+fr[0].height//2-7),name,fill=(235,235,235),font=f); x=LW
    for t in fr: im.paste(t,(x,y)); x+=t.width
    y+=fr[0].height
  im.save(f'/workspace/lifecraft/art-drop/_contact/anims_v13_{clip}.png',optimize=True); print(clip,im.size)
