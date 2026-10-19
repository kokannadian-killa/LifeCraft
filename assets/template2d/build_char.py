"""Build painted 2.5D characters (player/NPCs) with the enemy template. usage: build_char.py [name ...]
Sources snapshotted to sources/chars/. Moss = healer turnaround + our rendered raven composited on the shoulder."""
import json, os, sys, shutil, subprocess
from PIL import Image
ROOT='/workspace/lifecraft'; T=f'{ROOT}/art/template2d'; C=f'{ROOT}/art-drop/concepts/parts'; G=f'{ROOT}/art-drop/artbot-gen'; SRC=f'{T}/sources/chars'
NPC={'idle':[6,True,6],'talk':[8,True,8]}
PLAYER={'idle':[6,True,7],'walk':[8,True,10],'run':[6,True,14],'attack':[8,False,14],'hurt':[4,False,12],'victory':[8,False,10],'injured':[6,True,6],'death':[12,False,10]}
def crop_wm(p,dst):   # pollinations watermark strip at the bottom right
    im=Image.open(p).convert('RGB'); w,h=im.size; im.crop((0,0,w,int(h*.955))).save(dst); return dst
def raven_on(p,dst,xy,size,flip=False):
    im=Image.open(p).convert('RGBA'); R=Image.open(f'{ROOT}/art/sprites/ravens/raven/_png/atlas_albedo.png').convert('RGBA')
    c=22; r,cc=divmod(c,8); rv=R.crop((cc*128,r*128,cc*128+128,r*128+128)); rv=rv.crop(rv.getbbox())
    if flip: rv=rv.transpose(Image.FLIP_LEFT_RIGHT)
    s=size/rv.width; rv=rv.resize((int(rv.width*s),int(rv.height*s)),Image.LANCZOS)
    im.alpha_composite(rv,(int(xy[0]-rv.width/2),int(xy[1]-rv.height))); im.convert('RGB').save(dst); return dst
CH={
 'player/avatar':dict(name='Wanderer',h=1.75,clips=PLAYER,views={'front':f'{C}/turnaround-warden-2.jpg','34':f'{C}/turnaround-warden-3.jpg','back':f'{C}/turnaround-warden-4.jpg'}),   # v20: one consistent turnaround (sword in all 3)
 'npcs/moss_v20':dict(name='Moss the Raven Keeper',h=1.7,clips=NPC,views={'front':f'{C}/turnaround-healer-1.jpg','34':f'{C}/turnaround-healer-2.jpg','back':f'{C}/turnaround-healer-4.jpg'},raven={'front':('left',.42,-4,True),'34':('left',.42,-4,True),'back':('right',.4,4,False)}),
 'npcs/warden':dict(name='Warden Ash',h=1.8,clips=NPC,views={'front':'/workspace/lifecraft/web-art/assets/npc-warden.png','34':'/workspace/lifecraft/art-drop/modelsheets/npcs/warden/34.png','back':'/workspace/lifecraft/art-drop/modelsheets/npcs/warden/back.png'}),   # v30: TaskBot 34/back sheets
 'npcs/moss':dict(name='Moss the Raven Keeper',h=1.7,clips=NPC,views={'front':'/workspace/lifecraft/web-art/assets/npc-moss.png','34':'/workspace/lifecraft/art-drop/modelsheets/npcs/moss/34.png','back':'/workspace/lifecraft/art-drop/modelsheets/npcs/moss/back.png'}),   # v30: TaskBot 34/back sheets, raven painted in
 'npcs/blacksmith':dict(name='Brann the Blacksmith',h=1.8,clips=NPC,views={'front':f'{C}/turnaround-blacksmith-1.jpg','34':f'{C}/turnaround-blacksmith-3.jpg','back':f'{C}/turnaround-blacksmith-4.jpg'})}
want=sys.argv[1:] or list(CH)
for key in want:
    c=CH[key]; nm=key.split('/')[1]; av={}
    for v,p in c['views'].items():
        dst=f'{SRC}/{nm}_{v}.png'
        if p!=dst: im_=Image.open(p); (im_.convert('RGBA') if im_.mode in('RGBA','LA','P') else im_.convert('RGB')).save(dst)
        if c.get('raven') and v in c['raven']:
            import raven_perch; side,fs,tilt,fl=c['raven'][v]; raven_perch.perch(dst,dst,side,fs,tilt,fl)
        av[v]={'src':os.path.relpath(dst,ROOT)}
        if v!='front': av[v].update(webp_q=46,alpha_q=38)
    spec={'horde':'npc' if key.startswith('npcs') else 'player','creature':nm,'name':c['name'],'height_m':c['h'],'out':f'art/sprites/{key}',
      'concept':av['front']['src'],'upscale':1,'max_h':1024,'mist_fade':0,'matting':'isnet-general-use','fill_holes':True,'island_frac':.03,'cell_h':144,'webp_q':52,'alpha_q':45,
      'aux_scale':.5,'normal_q':60,'emissive_q':45,'head_r':.075,'waist':.55,'clips':c['clips'],'vfx':{'victory':'loot_glint'} if 'victory' in c['clips'] else {},
      'angle_views':av,'notes':'painted 2.5D character via template2d/build_char.py'}
    sp=f'{T}/specs/char_{nm}.json'; json.dump(spec,open(sp,'w'),indent=1)
    r=subprocess.run([f'{ROOT}/.artvenv/bin/python',f'{T}/make_enemy.py',sp],capture_output=True,text=True); print(key,r.stdout.strip().split('\n')[-1] if r.returncode==0 else r.stderr[-1500:])
    if r.returncode: continue
    M=json.load(open(f'{ROOT}/art/sprites/manifest.json')); fr=json.load(open(f'{ROOT}/art/sprites/{key}/frames.json'))
    kb=sum(os.path.getsize(os.path.join(a,f)) for a,_,fs in os.walk(f'{ROOT}/art/sprites/{key}') for f in fs if f.startswith('atlas_') and f.endswith('.webp') and '/phone' not in a)/1024
    M['entries'][key]={'category':key.split('/')[0],'name':nm,'title':c['name'],'dir':key+'/','frames':'frames.json','clips':list(c['clips']),'additive':False,
      'views':list(av),'height_m':c['h'],'kb':round(kb,1),'thumb':'thumb.webp','style':'painted 2.5D (template2d)'}
    json.dump(M,open(f'{ROOT}/art/sprites/manifest.json','w'),indent=1)

# v48 (QA-v47 I1): manifest height_m = billboard (cell) height so the visible figure == figure_height_m (spec)
import fit_heights; fit_heights.main(verbose=False)
