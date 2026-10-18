# flock burst: composite N ravens from the raven fly clip, radiating up and out (startled flock). artvenv.
import json, math, os, numpy as np
from PIL import Image
src='ravens/raven'; out='ravens/raven_flock'; os.makedirs(out+'/_png',exist_ok=True)
m=json.load(open(f'{src}/frames.json')); cw,ch=m['cell']; fly=m['clips']['fly']
At={k:Image.open(f'{src}/_png/atlas_{k}.png').convert('RGBA') for k in ('albedo','normal','emissive')}
def tile(k,i): r,c=divmod(i,m['cols']); return At[k].crop((c*cw,r*ch,(c+1)*cw,(r+1)*ch))
C=256; NF=12; rng=np.random.default_rng(4); birds=[(rng.uniform(-.5,.5),rng.uniform(.7,1.3),rng.integers(0,8),rng.uniform(.45,.75),rng.random()<.5) for _ in range(7)]
cols=6; rows=math.ceil(NF/cols); atl={k:Image.new('RGBA',(cols*C,rows*C),(128,128,255,0) if k=='normal' else (0,0,0,0)) for k in At}
for f in range(NF):
    u=f/(NF-1); cells={k:Image.new('RGBA',(C,C),(0,0,0,0)) for k in At}
    for (dx,sp,ph,sc,flip) in sorted(birds,key=lambda b:b[3]):
        s=sc*(.6+.5*u); x=C/2+dx*C*.25+dx*C*1.1*u*sp; y=C*(.78+.1*abs(dx))-C*.7*u*sp+math.sin(u*6+ph)*6
        for k in At:
            t=tile(k,fly['start']+(int(ph)+f)%fly['count']).resize((int(cw*s),int(ch*s)),Image.LANCZOS)
            if flip: t=t.transpose(Image.FLIP_LEFT_RIGHT)
            if u>.75: a=t.getchannel('A').point(lambda v:int(v*(1-(u-.75)/.25))); t.putalpha(a)
            cells[k].alpha_composite(t,(int(x-t.width/2),int(y-t.height/2)))
    r,c=divmod(f,cols)
    for k in At: atl[k].paste(cells[k],(c*C,r*C))
for k in At: atl[k].save(f'{out}/_png/atlas_{k}.png')
json.dump({'clips':{'flock_burst':{'start':0,'count':NF,'fps':12,'loop':False}},'cell':[C,C],'cols':cols,'rows':rows,'atlas':[cols*C,rows*C],'pivot_px':[C/2,C*.82],
  'maps':{'albedo':'atlas_albedo.webp','normal':'atlas_normal.webp','emissive':'atlas_emissive.webp'},'height_m':1.6,'thumb_clip':'flock_burst',
  'notes':'7 ravens from the raven fly clip, radiating up and out, fading at the end; play once when the player startles a flock'},open(f'{out}/frames.json','w'),indent=1)
