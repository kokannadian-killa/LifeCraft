# per-horde contact sheet: row per role: front | 34 | back sprites, then idle, attack, hit, injured, death frames (front view)
import sys, json, os
from PIL import Image, ImageDraw, ImageFont
horde=sys.argv[1]; R='/workspace/lifecraft/art/sprites/hordes/'+horde; F=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',15); H=220; rows=[]
for role in ('grunt','caster','skirmisher','elite'):
    d=f'{R}/{role}'
    if not os.path.exists(d+'/info.json'): continue
    info=json.load(open(d+'/info.json')); cells=[]
    for v in ('front','34','back'):
        p=f'{d}/views/{v}/sprite.png'
        if os.path.exists(p): cells.append((Image.open(p).convert('RGBA'),v))
    m=json.load(open(f'{d}/views/front/frames.json')); A=Image.open(f'{d}/views/front/atlas_albedo.webp').convert('RGBA'); cw,ch=m['cell']
    for c,k in (('idle',0),('attack',4),('hit',0),('injured',2),('death',5),('death',9)):
        if c not in m['clips']: continue
        i=m['clips'][c]['start']+k; r,cc=divmod(i,m['cols']); cells.append((A.crop((cc*cw,r*ch,(cc+1)*cw,(r+1)*ch)),c))
    rows.append((f"{role}: {info.get('name','')} ({info['atlas_total_kb']} KB)",cells))
W=8*(int(H*.62)+6)+10; S=Image.new('RGB',(W,len(rows)*(H+30)+10),(26,27,33)); D=ImageDraw.Draw(S); y=5
for lab,cells in rows:
    D.text((8,y),lab,fill=(235,225,205),font=F); x=6
    for im,l in cells:
        t=im.copy(); t.thumbnail((int(H*.62),H-8)); bg=Image.new('RGBA',t.size,(54,58,68,255)); bg.alpha_composite(t)
        S.paste(bg.convert('RGB'),(x,y+24+(H-8-t.height))); D.text((x+2,y+24+H-22),l,fill=(255,210,140),font=F); x+=int(H*.62)+6
    y+=H+30
S.save(f'/workspace/lifecraft/art/previews/hordes/{horde}.png'); print('sheet',horde)
