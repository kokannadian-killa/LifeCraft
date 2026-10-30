import json,io,numpy as np,sys
from PIL import Image,ImageDraw,ImageFont
sys.path.insert(0,'.'); from meas import getf
P='/workspace/lifecraft/web-artbot2/assets/sprites/player'; OUT='/workspace/lifecraft/art-drop/_contact'
f=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',13); fs=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',11)
C=['necromancer','necromancer_f','sorcerer','sorcerer_f']; V=['front','34','side','back']
M={}
for l in open('meas_after.txt'): c,v,j=l.split(' ',2); M[(c,v)]=json.loads(j)
BK={c:json.load(open(f'bake_{c}.json')) for c in C}
def frames(c,v,clip='walk',sc=1.5,ref='WT',idx=None,line=False):
    rel=f'assets/sprites/player/{c}/views/{v}/'; m=json.loads(getf(ref,rel+'frames.json')); cw,ch=m['cell']; cols=m['cols']
    A=Image.open(io.BytesIO(getf(ref,rel+'atlas_albedo.webp',True))).convert('RGBA'); E=Image.open(io.BytesIO(getf(ref,rel+'atlas_emissive.webp',True))).convert('RGB').resize(A.size,Image.BILINEAR)
    k=m['clips'][clip]; fr=[]
    for i in (idx if idx is not None else range(k['start'],k['start']+k['count'])):
        b=((i%cols)*cw,(i//cols)*ch,(i%cols+1)*cw,(i//cols+1)*ch)
        a=np.asarray(A.crop(b)).astype(float)/255; e=np.asarray(E.crop(b)).astype(float)/255
        rgb=a[...,:3]*a[...,3:]+(1-a[...,3:])*.38+e*.6; t=Image.fromarray((np.clip(rgb,0,1)*255).astype(np.uint8))
        if line: ImageDraw.Draw(t).line([(0,m['pivot_px'][1]),(cw,m['pivot_px'][1])],fill=(230,70,70))
        fr.append(t.resize((round(cw*sc),round(ch*sc)),Image.LANCZOS))
    return fr,k,m
if 'walk' in sys.argv:
    rows=[]
    for c in C:
        for v in V:
            fr,k,m=frames(c,v,line=True); r=BK[c][v]; mm=M[(c,v)]
            info=[f"overlap vs f0 max {mm['iou_max']:.3f} mean {mm['iou_mean']:.3f}",f"lean trunk {max(-x for x in r['trunk_lean']):.1f}° head {max(-x for x in r['head_lean']):.1f}°",f"feet off {mm['walk_off']} (idle {mm['idle_off'][0]})"]
            rows.append((f'{c} {v}',info,fr))
    LW=250; W=LW+8*rows[0][2][0].width+10; H=sum(r[2][0].height for r in rows)+30
    im=Image.new('RGB',(W,H),(60,62,60)); dr=ImageDraw.Draw(im); dr.text((6,6),'Artbot2 v15 walk, graded (8 frames @ 10 fps; emissive added for preview; red line = feet pivot). Overlap = alpha>60 IoU vs walk frame 0; lean = forward deg vs rest (max over cycle)',fill=(235,235,235),font=f); y=30
    for name,info,fr in rows:
        cy=y+fr[0].height//2-30; dr.text((6,cy),name,fill=(235,235,235),font=f)
        for j,t in enumerate(info): dr.text((6,cy+18+j*15),t,fill=(255,210,120) if 'side' in name and j==0 else (200,200,200),font=fs)
        x=LW
        for t in fr: im.paste(t,(x,y)); x+=t.width
        y+=fr[0].height
    im.save(f'{OUT}/anims_v15_walk.png',optimize=True); print('sheet',im.size)
    for c in C:
        F=[frames(c,v,sc=2)[0] for v in V]; w=sum(x[0].width for x in F); h=F[0][0].height
        gif=[]
        for i in range(8):
            g=Image.new('RGB',(w,h+18),(60,62,60)); x=0; d=ImageDraw.Draw(g)
            for v,fr in zip(V,F): g.paste(fr[i],(x,18)); d.text((x+4,2),f'{c} {v} v15',fill=(230,230,230),font=f); x+=fr[i].width
            gif.append(g.convert('P',palette=Image.ADAPTIVE,colors=255))
        gif[0].save(f'{OUT}/{c}_walk_v15.gif',save_all=True,append_images=gif[1:],duration=100,loop=0,optimize=True); print(c)
if 'lineup' in sys.argv:
    from stats import st,px
    ALL=['barbarian','assassin','holy_knight','necromancer','sorcerer','barbarian_f','assassin_f','holy_knight_f','necromancer_f','sorcerer_f']
    R='e52dfb41'; sc=1.25; rows=[]
    for lab,ref,v in (('before: artbot e52dfb41 (34, idle f0)',R,'34'),('after: v15 graded (34, idle f0)','WT','34'),('before (side, walk f2)',R,'side'),('after (side, walk f2)','WT','side')):
        tl=[]
        for c in ALL:
            rr=ref if c in C else R; m=json.loads(getf(rr,f'assets/sprites/player/{c}/views/{v}/frames.json'))
            i=m['clips']['idle']['start'] if 'idle' in lab else m['clips']['walk']['start']+2
            t=frames(c,v,sc=sc,ref=rr,idx=[i])[0][0]; s=st(px(rr,c)) if v=='34' else None; tl.append((c,t,s))
        rows.append((lab,tl))
    cw=max(t.width for _,tl in rows for _,t,_ in tl); ch=max(t.height for _,tl in rows for _,t,_ in tl)
    W=10*cw+20; H=30+len(rows)*(ch+58)
    im=Image.new('RGB',(W,H),(60,62,60)); dr=ImageDraw.Draw(im); dr.text((6,6),'Artbot2 v15 lineup: necromancer/sorcerer graded to the barbarian/assassin/holy_knight midtones (Lab L p25/p50/p75, mean a,b of idle tiles, glow excluded)',fill=(235,235,235),font=f); y=30
    for lab,tl in rows:
        dr.text((6,y),lab,fill=(255,210,120),font=f); y+=18; x=10
        for c,t,s in tl:
            im.paste(t,(x+(cw-t.width)//2,y+(ch-t.height))); dr.text((x+2,y+ch+2),c,fill=(255,255,180) if c in C else (220,220,220),font=fs)
            if s: dr.text((x+2,y+ch+16),f"L {s['L'][1]:.0f}/{s['L'][2]:.0f}/{s['L'][3]:.0f} a{s['a']:+.1f} b{s['b']:+.1f}",fill=(200,200,200),font=fs)
            x+=cw
        y+=ch+40
    im.save(f'{OUT}/lineup_v15.png',optimize=True); print('lineup',im.size)
