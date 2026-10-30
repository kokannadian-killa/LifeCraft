import json,sys
from PIL import Image,ImageDraw
P='/workspace/lifecraft/web-artbot2/assets/sprites/player'
chars=sys.argv[1].split(','); clips=sys.argv[2].split(','); out=sys.argv[3]; views=(sys.argv[4] if len(sys.argv)>4 else 'front,34,side,back').split(',')
rows=[]
for c in chars:
  for v in views:
    m=json.load(open(f'{P}/{c}/views/{v}/frames.json')); cw,ch=m['cell']; A=Image.open(f'{P}/{c}/views/{v}/atlas_albedo.webp').convert('RGBA')
    fr=[]
    for cl in clips:
      k=m['clips'][cl]
      for i in range(k['start'],k['start']+k['count']): fr.append(A.crop(((i%m['cols'])*cw,(i//m['cols'])*ch,(i%m['cols']+1)*cw,(i//m['cols']+1)*ch)))
    rows.append(fr)
W=max(sum(f.width for f in r) for r in rows); H=sum(r[0].height for r in rows)
im=Image.new('RGBA',(W,H),(110,110,110,255)); y=0
for r in rows:
  x=0
  for f in r: im.alpha_composite(f,(x,y)); ImageDraw.Draw(im).line([(x,y),(x,y+f.height)],fill=(90,90,90)); x+=f.width
  y+=r[0].height
im.convert('RGB').save(out)
