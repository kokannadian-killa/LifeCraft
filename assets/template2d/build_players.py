"""2.5D player class avatars -> art/sprites/player/<class>[_f]/ (front/34/side/back, PLAYER clips, phone, manifest).
Uses art-drop/modelsheets/player/<id>/{front,34,back}.png when present; otherwise a STOPGAP recolour (+accent glow) of the Wanderer turnaround.
side = turnaround/out/<id>/side.png when accepted in turnaround/accept.json (v41), else 34 squashed to 78% width. usage: build_players.py [--force] [id...]"""
import json, os, sys, subprocess, colorsys, numpy as np
from PIL import Image, ImageFilter, ImageDraw
ROOT='/workspace/lifecraft'; T=f'{ROOT}/art/template2d'; MS=f'{ROOT}/art-drop/modelsheets/player'; C=f'{ROOT}/art-drop/concepts/parts'; SRC=f'{T}/sources/players'; os.makedirs(SRC,exist_ok=True)
BASE={'front':f'{C}/turnaround-warden-2.jpg','34':f'{C}/turnaround-warden-3.jpg','back':f'{C}/turnaround-warden-4.jpg'}
PLAYER={'idle':[6,True,7],'walk':[8,True,10],'run':[6,True,14],'attack':[8,False,14],'hurt':[4,False,12],'victory':[8,False,10],'death':[12,False,10]}
CL={'necromancer':dict(t=(.42,.55,.40),acc=(120,255,150),name='Necromancer'),'sorcerer':dict(t=(.35,.45,.85),acc=(120,180,255),name='Sorcerer'),
    'assassin':dict(t=(.30,.30,.34),acc=(200,40,40),name='Assassin'),'barbarian':dict(t=(.85,.48,.28),acc=(255,140,60),name='Barbarian'),
    'holy_knight':dict(t=(.92,.86,.66),acc=(255,225,140),name='Holy Knight')}
def stopgap(cls,fem,v):
    c=CL[cls]; im=Image.open(BASE[v]).convert('RGB'); a=np.asarray(im).astype(float)/255; h,w=a.shape[:2]
    hsv=np.asarray(im.convert('HSV')).astype(float)/255
    skin=(hsv[...,0]<.11)&(hsv[...,1]>.22)&(hsv[...,1]<.65)&(hsv[...,2]>.35)   # keep face/hands
    import cutout; MC=f'{SRC}/_matte_{v}.npy'
    if not os.path.exists(MC): np.save(MC,cutout.matte(np.asarray(im),'isnet-general-use'))
    fg=np.load(MC); fg=fg if fg.max()<=1 else fg/255; bg=fg<.5
    lum=a.mean(2,keepdims=True); tint=np.array(c['t']); 
    if fem: tint=np.clip(tint*np.array([1.08,.95,1.1]),0,1)
    rec=np.clip((lum**(.5 if cls=='holy_knight' else .65))*tint*(1.9 if cls=='holy_knight' else 1.25),0,1); k=(~skin)[...,None]*fg[...,None]*.85
    out=a*(1-k)+rec*k
    o=Image.fromarray((out*255).astype(np.uint8))
    if fem:   # stopgap feminine read: slimmer silhouette about the centre
        W2=int(w*.9); o2=o.resize((W2,h),Image.LANCZOS); bgc=tuple(int(x*255) for x in a[5,5]); o3=Image.new('RGB',(w,h),bgc); o3.paste(o2,((w-W2)//2,0)); o=o3
    if v!='back':   # class accent glow at the off hand
        g=Image.new('RGB',(w,h),(0,0,0)); d=ImageDraw.Draw(g); x,y=(w*.66,h*.52) if v=='front' else (w*.6,h*.5); r=w*.05
        d.ellipse((x-r,y-r,x+r,y+r),fill=c['acc']); g=g.filter(ImageFilter.GaussianBlur(r*.6))
        o=Image.fromarray(np.clip(np.asarray(o).astype(int)+np.asarray(g).astype(int),0,255).astype(np.uint8))
    return o
force='--force' in sys.argv; ids=[x for x in sys.argv[1:] if x!='--force'] or [f'{c}{s}' for c in CL for s in ('','_f')]
M=json.load(open(f'{ROOT}/art/sprites/manifest.json'))
ACC=json.load(open(f'{T}/turnaround/accept.json')) if os.path.exists(f'{T}/turnaround/accept.json') else {}
for pid in ids:
    cls=pid[:-2] if pid.endswith('_f') else pid; fem=pid.endswith('_f'); key=f'player/{pid}'; out=f'{ROOT}/art/sprites/{key}'
    sheet=all(os.path.exists(f'{MS}/{pid}/{v}.png') for v in ('front','34','back'))
    if os.path.exists(f'{out}/frames.json') and not force: continue
    av={}
    for v in ('front','34','back'):
        dst=f'{SRC}/{pid}_{v}.png'
        tv=f'{T}/turnaround/out/{pid}/{v}.png'; src_=tv if v in ACC.get(pid,[]) and os.path.exists(tv) else f'{MS}/{pid}/{v}.png'
        (Image.open(src_).convert('RGB') if sheet else stopgap(cls,fem,v)).save(dst); av[v]={'src':os.path.relpath(dst,ROOT)}
    tv=f'{T}/turnaround/out/{pid}/side.png'
    if 'side' in ACC.get(pid,[]) and os.path.exists(tv): Image.open(tv).convert('RGB').save(f'{SRC}/{pid}_side.png')   # v41: real side (Grok Imagine turnaround)
    else:
        s34=Image.open(f'{SRC}/{pid}_34.png'); W,H=s34.size; q=s34.resize((int(W*.78),H),Image.LANCZOS); sd=Image.new('RGB',(W,H),s34.getpixel((4,4))); sd.paste(q,((W-q.width)//2,0)); sd.save(f'{SRC}/{pid}_side.png')
    av['side']={'src':os.path.relpath(f'{SRC}/{pid}_side.png',ROOT)}
    for v in ('34','side','back'): av[v].update(webp_q=46,alpha_q=38)
    spec={'horde':'player','creature':pid,'name':CL[cls]['name']+(' (F)' if fem else ''),'height_m':1.75,'out':f'art/sprites/{key}','concept':av['front']['src'],'upscale':1,'max_h':1024,'mist_fade':0,
      'matting':'isnet-general-use','fill_holes':True,'island_frac':.03,'cell_h':144,'webp_q':52,'alpha_q':45,'aux_scale':.5,'normal_q':60,'emissive_q':45,'head_r':.075,'waist':.55,
      'clips':PLAYER,'vfx':{'victory':'loot_glint'},'angle_views':av,'notes':'player class avatar (template2d/build_players.py)'+('' if sheet else ' - STOPGAP recolour of the Wanderer turnaround')}
    sp=f'{T}/specs/player_{pid}.json'; json.dump(spec,open(sp,'w'),indent=1)
    r=subprocess.run([f'{ROOT}/.artvenv/bin/python',f'{T}/make_enemy.py',sp],capture_output=True,text=True); print(pid,'sheet' if sheet else 'STOPGAP',r.stdout.strip().split('\n')[-1] if r.returncode==0 else r.stderr[-800:],flush=True)
    if r.returncode: continue
    if cls=='holy_knight': subprocess.run([f'{ROOT}/.artvenv/bin/python',f'{T}/halo_glow.py',out])
    kb=sum(os.path.getsize(os.path.join(a,f)) for a,_,fs in os.walk(out) for f in fs if f.startswith('atlas_') and f.endswith('.webp') and '/phone' not in a)/1024
    M['entries'][key]={'category':'player','name':pid,'title':spec['name'],'class':cls,'gender':'f' if fem else 'm','dir':key+'/','frames':'frames.json','clips':list(PLAYER),'additive':False,
      'views':['front','34','side','back'],'height_m':1.75,'kb':round(kb,1),'thumb':'thumb.webp','phone':True,'stopgap':not sheet,'style':'painted 2.5D (template2d)'}
    json.dump(M,open(f'{ROOT}/art/sprites/manifest.json','w'),indent=1)

# v48 (QA-v47 I1): manifest height_m = billboard (cell) height so the visible figure == figure_height_m (spec)
import fit_heights; fit_heights.main(verbose=False)
