"""Stalkers (slasher ambush enemies): build every COMPLETE sheet set in art-drop/modelsheets/stalkers/<id>/ -> art/stalkers/<id>/ (billboard idle/attack/hit/death, front/34/back, portrait, manifest stalkers.<id>). usage: build_stalkers.py [--force] [id...]"""
import sys as _s; _s.path.insert(0,'/workspace/lifecraft/art/template2d/turnaround'); import ta
import json, os, sys, subprocess
from PIL import Image
ROOT='/workspace/lifecraft'; T=f'{ROOT}/art/template2d'; S=f'{ROOT}/art-drop/modelsheets/stalkers'
INFO=json.load(open(f'{S}/stalkers.json')); CL={'idle':[8,True,6],'attack':[10,False,12],'hit':[4,False,12],'death':[12,False,9]}
H={'the_long_man':2.7,'the_quiet_kid':1.3,'the_babysitter':1.7,'butcher_hollow':2.0,'moth_mother':2.2,'widow_web':2.1,'scarecrow_tom':2.1}
LM_HEAD=json.load(open(f'{T}/sources/stalkers/long_man_head.json')) if os.path.exists(f'{T}/sources/stalkers/long_man_head.json') else {}
force='--force' in sys.argv; ids=[a for a in sys.argv[1:] if a!='--force'] or sorted(d for d in os.listdir(S) if os.path.isdir(f'{S}/{d}'))
M=json.load(open(f'{ROOT}/art/sprites/manifest.json')); M.setdefault('stalkers',{}); built=[]
for i in ids:
    d=f'{S}/{i}'
    if not all(os.path.exists(f'{d}/{v}.png') for v in ('front','34','back','portrait')): continue
    out=f'art/stalkers/{i}'
    if os.path.exists(f'{ROOT}/{out}/frames.json') and not force: continue
    nm=i.replace('the_','The ').replace('_',' ').title().replace('The ','The '); info=INFO.get(i,{})
    SS=f'{T}/sources/stalkers'; av={v:{'src':os.path.relpath(f'{SS}/{i}_{v}.png' if os.path.exists(f'{SS}/{i}_{v}.png') else f'{d}/{v}.png',ROOT)} for v in ('front','34','back')}
    ta.apply(f'stalkers/{i}',av,{})   # v42 accepted turnaround / New TaskBot views (before the per-character tweaks so a side view gets them too)
    if i=='the_long_man':   # hand-made head cut (fractions of the cut-out figure) + head rides the torso through the bend
        for v,hf in LM_HEAD.items():
            if v in av: av[v]['head_frac']=list(hf)
    if i=='fog_walker':   # wispy 34/back: rembg drops the mist -> soft background-difference alpha instead (keeps see-through fog + solid staff)
        for v in av: av[v].update(matting=None)   # v35: grey-bg fog sheets -> background-threshold cutout keeps the whole body; back eyes dimmed in sources/stalkers/fog_walker_back.png
    spec={'horde':'stalker','creature':i,'name':nm,'height_m':H.get(i,1.85),'out':out,'concept':av['front']['src'],'upscale':1,'max_h':1024,'mist_fade':0,'matting':'isnet-general-use','fill_holes':True,
      'island_frac':.03,'cell_h':192,'webp_q':54,'alpha_q':46,'aux_scale':.5,'normal_q':60,'emissive_q':45,'waist':.55,'clips':CL,'attack_lean':5 if i=='the_long_man' else 0,'head_follow':i=='the_long_man','head_r':.05 if i=='the_long_man' else .07,'vfx':{},'angle_views':av,
      'notes':'slasher-style Stalker ambush enemy (template2d/build_stalkers.py); dread over gore'}
    sp=f'{T}/specs/stalker_{i}.json'; json.dump(spec,open(sp,'w'),indent=1)
    r=subprocess.run([f'{ROOT}/.artvenv/bin/python',f'{T}/make_enemy.py',sp],capture_output=True,text=True); print(i,r.stdout.strip().split('\n')[-1] if r.returncode==0 else r.stderr[-800:],flush=True)
    if r.returncode: continue
    if i=='fog_walker' and os.environ.get('FOG_WISP'): subprocess.run([f'{ROOT}/.artvenv/bin/python',f'{T}/fog_wisp.py',f'{ROOT}/{out}'])
    p=Image.open(f'{d}/portrait.png').convert('RGB'); p.thumbnail((512,512)); p.save(f'{ROOT}/{out}/portrait.webp',quality=82)
    kb=sum(os.path.getsize(os.path.join(a,f)) for a,_,fs in os.walk(f'{ROOT}/{out}') for f in fs if f.startswith('atlas_') and f.endswith('.webp') and '/phone' not in a)/1024
    M['stalkers'][i]={'n':info.get('n'),'name':nm,'desc':info.get('desc'),'prop':info.get('prop'),'dir':f'stalkers/{i}/','frames':'frames.json','clips':list(CL),'views':list(av),
      'height_m':H.get(i,1.85),'portrait':'portrait.webp','phone':True,'kb':round(kb,1),'thumb':'thumb.webp','style':'painted 2.5D (template2d)'}
    built.append(i); json.dump(M,open(f'{ROOT}/art/sprites/manifest.json','w'),indent=1)
print('BUILT',len(built),' '.join(built))

# v48 (QA-v47 I1): manifest height_m = billboard (cell) height so the visible figure == figure_height_m (spec)
import fit_heights; fit_heights.main(verbose=False)
