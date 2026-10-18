# category preview sheet: each asset row = its clips, 4 sample frames per clip, on a dusk backdrop. usage: preview.py <category> <out.png>
import sys, json, os, glob
from PIL import Image, ImageDraw, ImageFont
cat,outp=sys.argv[1:3]; F=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',13); T=150; rows=[]
for d in sorted(glob.glob(f'/workspace/lifecraft/art/sprites/{cat}/*/frames.json')):
    d=os.path.dirname(d); m=json.load(open(f'{d}/frames.json')); A=Image.open(f"{d}/_png/{m['maps']['albedo'].replace('.webp','.png')}").convert('RGBA')
    E=Image.open(f"{d}/_png/{m['maps']['emissive'].replace('.webp','.png')}").convert('RGBA') if 'emissive' in m['maps'] else None
    cw,ch=m['cell']; cells=[]
    for cn,c in m['clips'].items():
        n=c['count']; picks=sorted(set([0,n//2]))
        for i,p in enumerate(picks):
            r,cc=divmod(c['start']+p,m['cols']); t=A.crop((cc*cw,r*ch,(cc+1)*cw,(r+1)*ch))
            if m.get('additive'):
                bg=Image.new('RGB',t.size,(20,22,30)); from PIL import ImageChops; t=ImageChops.add(bg,t.convert('RGB'))
            else:
                bg=Image.new('RGBA',t.size,(52,56,66,255)); bg.alpha_composite(t); t=bg.convert('RGB')
            cells.append((t.resize((T,int(T*ch/cw))),cn if i==0 else ''))
    rows.append((os.path.basename(d),cells,m))
W=max(len(c) for _,c,_ in rows)*(T+4)+150; H=sum(max(x[0].height for x in c)+22 for _,c,_ in rows)+10
S=Image.new('RGB',(W,H),(16,16,20)); D=ImageDraw.Draw(S); y=6
for name,cells,m in rows:
    h=max(x[0].height for x in cells); D.text((6,y+h//2),name,fill=(235,225,205),font=F); kb=json.load(open('/workspace/lifecraft/art/sprites/manifest.json'))['entries'].get(f'{cat}/{name}',{}).get('kb')
    D.text((6,y+h//2+16),f'{kb} KB' if kb else '',fill=(150,150,150),font=F); x=150
    for t,l in cells:
        S.paste(t,(x,y+18)); D.text((x+2,y+2),l,fill=(255,210,140),font=F); x+=T+4
    y+=h+22
S.save(outp); print(outp,S.size)
