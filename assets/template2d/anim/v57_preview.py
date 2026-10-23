"""v57 previews: contact sheet (jpg: rows view x clip idle/walk/run/attack) + animated gif (walk/run/attack x 4 views) for one player class."""
import json, sys
from PIL import Image, ImageDraw
cls,jpg,gif=sys.argv[1:4]; Z=float(sys.argv[4]) if len(sys.argv)>4 else 1
SP=f'/workspace/lifecraft/art/sprites/player/{cls}/views'; VIEWS=('side','34','front','back')
def tiles(view,clip):
    d=f'{SP}/{view}'; m=json.load(open(d+'/frames.json')); cw,ch=m['cell']; A=Image.open(d+'/atlas_albedo.webp').convert('RGBA'); c=m['clips'][clip]; cols=m['cols']
    return [A.crop(((i%cols)*cw,(i//cols)*ch,(i%cols+1)*cw,(i//cols+1)*ch)) for i in range(c['start'],c['start']+c['count'])],m
def bgcell(t,m,mark=True):
    cw,ch=m['cell']; b=Image.new('RGBA',(cw,ch),(54,56,60,255)); g=ImageDraw.Draw(b); px,py=m['pivot_px']
    g.rectangle((0,int(py),cw,ch),fill=(44,40,36,255)); b.alpha_composite(t)
    if mark: g.line((px-4,py,px+4,py),fill=(255,80,60,255)); g.rectangle((0,0,cw-1,ch-1),outline=(90,90,96,255))
    return b.resize((int(cw*Z),int(ch*Z)),Image.LANCZOS)
rows=[(v,c) for v in VIEWS for c in ('idle','walk','run','attack')]
T={r:tiles(*r) for r in rows}; cw,ch=T[rows[0]][1]['cell']; W,H=int(cw*Z),int(ch*Z)
sheet=Image.new('RGB',(W*8+80,(H+14)*len(rows)+26),(28,29,32)); d=ImageDraw.Draw(sheet)
import re as _re, os as _os; _ver=(_re.search(r'(v\d+)_',_os.path.basename(sys.argv[2])) or [None,'v57'])[1]
d.text((8,6),f'{_ver} {cls} - GenerateImage key poses + in-betweens; idle from on-model sprite.png; red tick = feet pivot',fill=(230,230,230))
for r,(v,c) in enumerate(rows):
    ts,m=T[(v,c)]; y=26+r*(H+14); d.text((6,y+H//2-8),f'{v}\n{c}',fill=(240,200,120))
    for j,t in enumerate(ts): sheet.paste(bgcell(t,m).convert('RGB'),(80+j*W,y)); d.text((82+j*W,y+H),str(j),fill=(150,150,150))
sheet.save(jpg,quality=86)
G=[(v,c) for c in ('walk','run','attack') for v in VIEWS]; frames=[]
for f in range(16):
    canv=Image.new('RGB',(4*(W+8)+8,3*(H+16)+4),(28,29,32)); g=ImageDraw.Draw(canv)
    for p,(v,c) in enumerate(G):
        ts,m=T[(v,c)]; idx=f%8 if c=='walk' else (f%6 if c=='run' else min(f,7))
        x=8+(p%4)*(W+8); y=16+(p//4)*(H+16); canv.paste(bgcell(ts[idx],m,False).convert('RGB'),(x,y)); g.text((x,y-13),f'{v} {c}',fill=(240,200,120))
    frames.append(canv)
frames[0].save(gif,save_all=True,append_images=frames[1:],duration=100,loop=0,optimize=True)
print(jpg,sheet.size,gif)
