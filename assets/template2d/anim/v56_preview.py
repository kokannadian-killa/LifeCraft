"""v56 previews: contact sheet (jpg) + animated gif of barbarian side/front walk+attack, cells on a mid-dark ground with the pivot marked."""
import json, sys, numpy as np
from PIL import Image, ImageDraw
SP='/workspace/lifecraft/art/sprites/player/barbarian/views'; Z=int(sys.argv[3]) if len(sys.argv)>3 else 2
def tiles(view,clip):
    d=f'{SP}/{view}'; m=json.load(open(d+'/frames.json')); cw,ch=m['cell']; A=Image.open(d+'/atlas_albedo.webp').convert('RGBA'); c=m['clips'][clip]
    return [A.crop(((i%8)*cw,(i//8)*ch,(i%8+1)*cw,(i//8+1)*ch)) for i in range(c['start'],c['start']+c['count'])],m
def bgcell(t,m,mark=True):
    cw,ch=m['cell']; b=Image.new('RGBA',(cw,ch),(54,56,60,255)); g=ImageDraw.Draw(b); px,py=m['pivot_px']
    g.rectangle((0,int(py),cw,ch),fill=(44,40,36,255)); b.alpha_composite(t)
    if mark: g.line((px-4,py,px+4,py),fill=(255,80,60,255)); g.rectangle((0,0,cw-1,ch-1),outline=(90,90,96,255))
    return b.resize((cw*Z,ch*Z),Image.LANCZOS)
if __name__=='__main__':
    jpg,gif=sys.argv[1],sys.argv[2]
    rows=[(v,c) for v in ('side','front') for c in ('walk','attack')]
    T={r:tiles(*r) for r in rows}; cw,ch=T[rows[0]][1]['cell']; W,H=cw*Z,ch*Z
    sheet=Image.new('RGB',(W*8+90,(H+18)*len(rows)+30),(28,29,32)); d=ImageDraw.Draw(sheet)
    d.text((8,8),'v56 barbarian (male) — GenerateImage key poses + squash/stretch & part-rig in-betweens; red tick = feet pivot',fill=(230,230,230))
    for r,(v,c) in enumerate(rows):
        ts,m=T[(v,c)]; y=30+r*(H+18); d.text((6,y+H//2),f'{v}\n{c}',fill=(240,200,120))
        for j,t in enumerate(ts): sheet.paste(bgcell(t,m).convert('RGB'),(90+j*W,y)); d.text((92+j*W,y+H+2),str(j),fill=(160,160,160))
    sheet.save(jpg,quality=88)
    # gif: 4 panels side by side; walk loops at 10 fps (2 cycles), attack plays at 14 fps then holds -> one 1.6 s loop at 100 ms/frame ~ resampled
    frames=[]; N=16
    for f in range(N):
        canv=Image.new('RGB',(W*4+50,H+24),(28,29,32)); g=ImageDraw.Draw(canv)
        for p,(v,c) in enumerate(rows):
            ts,m=T[(v,c)]; idx=f%8 if c=='walk' else min(f,7)   # walk: 2 cycles at 10 fps; attack: once, then holds the ready pose
            canv.paste(bgcell(ts[idx],m,False).convert('RGB'),(10+p*(W+10),20)); g.text((12+p*(W+10),4),f'{v} {c}',fill=(240,200,120))
        frames.append(canv)
    frames[0].save(gif,save_all=True,append_images=frames[1:],duration=100,loop=0,optimize=True)
