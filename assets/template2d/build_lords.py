"""4 demon lords (replace per-horde bosses): painted 2.5D boss billboards via make_enemy + sigil + banner + phone atlases + manifest lords.<id>."""
import json, os, sys, subprocess, numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont
ROOT='/workspace/lifecraft'; T=f'{ROOT}/art/template2d'; S=f'{ROOT}/art-drop/modelsheets/lords'; P=f'{T}/sources/lords'
L={'lucifer':dict(title='Lucifer, the Archangel Ruined',rules=['velvet_masque','fallen_choir'],sin='pride',lore='Paradise Lost; Binsfeld (pride)',tint=(255,196,110),h=3.4),
   'beelzebub':dict(title='Beelzebub, Lord of the Flies',rules=['fly_court','bone_file'],sin='gluttony',lore='Dictionnaire Infernal; Binsfeld (gluttony)',tint=(200,230,90),h=3.2),
   'belial':dict(title='Belial, the Lawless King',rules=['iron_shades','ash_walkers'],sin='lawlessness',lore='Ars Goetia, 68th spirit',tint=(255,90,60),h=3.3),
   'leviathan':dict(title='Leviathan, Serpent of the Deep',rules=['drowned_tide','moss_court'],sin='envy',lore='Job 41; Binsfeld (envy)',tint=(90,230,200),h=3.6)}
CL={'idle':[8,True,7],'attack':[10,False,12],'hit':[4,False,12],'death':[14,False,9]}
def src(l,v):
    p=f'{P}/{l}_{v}.png'; return p if os.path.exists(p) else f'{S}/{l}/{v}.png'
def sigil(l,c):
    a=np.asarray(Image.open(f'{S}/{l}/sigil.png').convert('L').resize((256,256),Image.LANCZOS)).astype(np.float32)
    bg=np.median(a); ink=np.clip((bg-a)/60,0,1)
    core=Image.fromarray((ink*255).astype(np.uint8)); glow=core.filter(ImageFilter.GaussianBlur(5))
    al=np.maximum(np.asarray(core),np.asarray(glow)*.8).astype(np.uint8)
    rgb=np.zeros((256,256,3)); k=np.asarray(core)[...,None]/255; rgb[:]=c; rgb=rgb*(1-k*.0)+np.array([255,245,225])*k*.55
    im=Image.fromarray(np.dstack([rgb.clip(0,255),al]).astype(np.uint8),'RGBA'); return im
def banner(l,c,sg,front):
    W,H=1024,256; im=Image.new('RGBA',(W,H)); a=np.zeros((H,W,4),np.float32)
    y=np.linspace(0,1,H)[:,None]; x=np.linspace(0,1,W)[None]
    n=np.random.default_rng(len(l)).normal(0,1,(H//4,W//4)); n=np.asarray(Image.fromarray(((n-n.min())/np.ptp(n)*255).astype(np.uint8)).resize((W,H),Image.BICUBIC))/255
    base=np.array([22,14,14])+np.array(c)*.10*(1-y)[...,None]+n[...,None]*14
    a[...,:3]=base; a[...,3]=255; im=Image.fromarray(a.clip(0,255).astype(np.uint8),'RGBA'); g=ImageDraw.Draw(im)
    for yy,col in ((10,(120,92,60,255)),(H-14,(120,92,60,255))): g.rectangle((0,yy,W,yy+4),fill=col)
    for xx in range(0,W,64): g.polygon([(xx,H-10),(xx+32,H),(xx+64,H-10)],fill=(10,6,6,255))   # tattered hem notches
    fr=Image.open(front).convert('RGBA'); fr=fr.crop((0,0,fr.width,int(fr.height*.45))); fr.thumbnail((360,236)); m=Image.new('L',fr.size,0); ImageDraw.Draw(m).ellipse((10,0,fr.width-10,fr.height*1.6),fill=180); m=m.filter(ImageFilter.GaussianBlur(24))
    im.paste(fr,(W-fr.width-24,18),m)
    s2=sg.resize((200,200)); im.alpha_composite(s2,(28,28))
    fs=40
    while True:
        F=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf',fs)
        if g.textlength(L[l]['title'].upper(),font=F)<W-252-fr.width-40 or fs<18: break
        fs-=2
    f2=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf',17)
    t=L[l]; g.text((252,70),t['title'].upper(),font=F,fill=(*c,255)); g.text((254,124),'Rules the '+' & '.join(r.replace('_',' ').title() for r in t['rules'])+f'  ·  sin of {t["sin"]}',font=f2,fill=(220,205,180,255))
    return im
sys.path.insert(0,f'{T}/turnaround'); import ta
def turnaround(key,views,q): return ta.apply(key,views,q)
os.makedirs(f'{ROOT}/art/lords',exist_ok=True); M=json.load(open(f'{ROOT}/art/sprites/manifest.json')); M.setdefault('lords',{})
for l in (sys.argv[1:] or list(L)):
    t=L[l]; out=f'art/lords/{l}'; av={}
    for v in ('front','34','back'): av[v]={'src':os.path.relpath(src(l,v),ROOT)}
    turnaround(f'lords/{l}',av,{})
    spec={'horde':'lord','creature':l,'name':t['title'],'height_m':t['h'],'out':out,'concept':av['front']['src'],'upscale':1,'max_h':1024,'mist_fade':0,'matting':'isnet-general-use','fill_holes':True,
      'island_frac':.02,'cell_h':256,'webp_q':58,'alpha_q':50,'aux_scale':.5,'normal_q':60,'emissive_q':45,'head_r':.07,'waist':.55,'clips':CL,'vfx':{},'angle_views':av,
      'notes':f'demon lord boss billboard (template2d/build_lords.py); {t["lore"]}'}
    sp=f'{T}/specs/lord_{l}.json'; json.dump(spec,open(sp,'w'),indent=1)
    r=subprocess.run([f'{ROOT}/.artvenv/bin/python',f'{T}/make_enemy.py',sp],capture_output=True,text=True); print(l,r.stdout.strip().split('\n')[-1] if r.returncode==0 else r.stderr[-1500:])
    if r.returncode: continue
    sg=sigil(l,t['tint']); sg.save(f'{ROOT}/{out}/sigil.png'); subprocess.run([f'{ROOT}/.artvenv/bin/python',f'{T}/lord_death_fx.py',f'{ROOT}/{out}',','.join(map(str,t['tint']))]); bn=banner(l,t['tint'],sg,src(l,'front')); bn.convert('RGB').save(f'{ROOT}/{out}/banner.webp',quality=80); bn.convert('RGB').save(f'{ROOT}/{out}/banner.png')
    kb=sum(os.path.getsize(os.path.join(a,f)) for a,_,fs in os.walk(f'{ROOT}/{out}') for f in fs if f.startswith('atlas_') and f.endswith('.webp') and '/phone' not in a)/1024
    M['lords'][l]={'title':t['title'],'rules':t['rules'],'replaces':'per-horde bosses of '+', '.join(t['rules']),'dir':f'lords/{l}/','frames':'frames.json','clips':list(CL),'views':list(av),
      'height_m':t['h'],'sigil':'sigil.png','banner':'banner.webp','phone':True,'kb':round(kb,1),'thumb':'thumb.webp','lore':t['lore']}
for _k,_e in list(M.get('entries',{}).items())+[('../lords/'+k,e) for k,e in M.get('lords',{}).items()]:   # keep bestiary portraits across rebuilds
    if os.path.exists(f"{ROOT}/art/sprites/{_k}/portrait.webp"): _e['portrait']='portrait.webp'
json.dump(M,open(f'{ROOT}/art/sprites/manifest.json','w'),indent=1)

# v48 (QA-v47 I1): manifest height_m = billboard (cell) height so the visible figure == figure_height_m (spec)
import fit_heights; fit_heights.main(verbose=False)
