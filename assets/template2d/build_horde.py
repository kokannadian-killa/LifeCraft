#!/usr/bin/env python3
"""Build one horde (4 roles x front/34/back) from New TaskBot's painted model sheets.
usage: build_horde.py <horde_sheet_dir_name> [<horde_id>]   e.g. build_horde.py bone bone_file
Snapshots the sheets into template2d/sources/<horde>/, writes specs/<horde>_<role>.json, builds into art/sprites/hordes/<horde>/<role>/,
adds manifest entries (art/sprites/manifest.json) and a contact sheet art/previews/hordes/<horde>.png."""
import sys, os, json, re, shutil, subprocess
ROOT='/workspace/lifecraft'; T=f'{ROOT}/art/template2d'
src_name=sys.argv[1]; horde=sys.argv[2] if len(sys.argv)>2 else src_name
SD=f'{ROOT}/art-drop/modelsheets/{src_name}'
ROLES={'grunt':1.8,'caster':1.85,'skirmisher':1.2,'elite':2.4}
names={}
mp=open(f'{SD}/MAPPING.md').read() if os.path.exists(f'{SD}/MAPPING.md') else ''
for r in ROLES:
    m=re.search(rf'^\| {r} \| ([^|]+) \|',mp,re.M); names[r]=m.group(1).strip() if m else f"{horde.replace('_',' ').title()} {r.title()}"
sys.path.insert(0,f'{T}/turnaround'); import ta
def turnaround(key,views,q): return ta.apply(key,views,q)
OVR=json.load(open(f'{T}/horde_overrides.json')).get(horde,{}) if os.path.exists(f'{T}/horde_overrides.json') else {}
for r in ROLES:
    if OVR.get(r,{}).get('name'): names[r]=OVR[r]['name']   # final names (art-drop/NAMES.md)
os.makedirs(f'{T}/sources/{horde}',exist_ok=True); os.makedirs(f'{ROOT}/art/previews/hordes',exist_ok=True)
for role,h in ROLES.items():
    if os.environ.get('ROLES') and role not in os.environ['ROLES'].split(','): continue   # v46: rebuild only some roles
    views={}
    for v in ('front','34','back'):
        p=f'{SD}/{role}_{v}.png'
        if not os.path.exists(p) and v=='34' and os.path.exists(f'{SD}/{role}_side.png'): p=f'{SD}/{role}_side.png'
        if not os.path.exists(p): continue
        dst=f'{T}/sources/{horde}/{role}_{v}.png'; shutil.copy(p,dst); views[v]={'src':os.path.relpath(dst,ROOT)}
        if v!='front': views[v].update(webp_q=44,alpha_q=36)
    sp_=f'{SD}/{role}_side.png'
    if os.path.exists(sp_) and f'hordes/{horde}/{role}' not in ta.TA.get('_noside',[]) and '34' in views and not views['34']['src'].endswith('_side.png'):   # v42: real side sheets (demon hordes) -> side view
        dst=f'{T}/sources/{horde}/{role}_side.png'; shutil.copy(sp_,dst); views['side']={'src':os.path.relpath(dst,ROOT),'webp_q':44,'alpha_q':36}
    turnaround(f'hordes/{horde}/{role}',views,dict(webp_q=44,alpha_q=36))
    spec={'horde':horde,'creature':role,'name':names[role],'height_m':h,'out':f'art/sprites/hordes/{horde}/{role}',
          'concept':views['front']['src'],'upscale':1,'max_h':1024,'mist_fade':0,'matting':'isnet-general-use','island_frac':.03,
          'cell_h':144,'webp_q':52,'alpha_q':45,'aux_scale':.5,'normal_q':60,'emissive_q':45,'head_r':.075,'waist':.55,
          'vfx':{'death':'reward_burst','hit':'warm_flash'},'angle_views':views}
    o=json.loads(json.dumps(OVR.get(role,{})))
    for k,v in o.pop('views',{}).items():
        if k not in spec['angle_views']: continue
        if 'src_override' in v:   # e.g. Ko's parts kit figure: snapshot it too
            so=v.pop('src_override'); dst=f'{T}/sources/{horde}/{role}_{k}_ko.png'; shutil.copy(f'{ROOT}/{so}',dst); spec['angle_views'][k]['src']=os.path.relpath(dst,ROOT); spec['angle_views'][k]['origin']=so
        spec['angle_views'][k].update(v)
    spec.update(OVR.get('*',{})); spec.update(o)
    sp=f'{T}/specs/{horde}_{role}.json'; json.dump(spec,open(sp,'w'),indent=1)
    r=subprocess.run([f'{ROOT}/.artvenv/bin/python',f'{T}/make_enemy.py',sp],capture_output=True,text=True); print(role,r.stdout.strip().split('\n')[-1] if r.returncode==0 else r.stderr[-800:])
    out=f"{ROOT}/{spec['out']}"; info=json.load(open(f'{out}/info.json'))
    man=f'{ROOT}/art/sprites/manifest.json'; M=json.load(open(man)) if os.path.exists(man) else {'entries':{}}
    M['entries'][f'hordes/{horde}/{role}']={'category':'hordes','horde':horde,'creature':role,'name':names[role],'dir':f'hordes/{horde}/{role}/','frames':'frames.json',
        'clips':info['clips'],'views':info['views'],'height_m':h,'kb':info['atlas_total_kb'],'thumb':'thumb.webp','additive':False,'vfx':spec['vfx']}
    for _k,_e in M.get('entries',{}).items():   # keep bestiary portraits across rebuilds
        if os.path.exists(f'{ROOT}/art/sprites/{_k}/portrait.webp'): _e['portrait']='portrait.webp'
    json.dump(M,open(man,'w'),indent=1)
subprocess.run([f'{ROOT}/.artvenv/bin/python',f'{T}/horde_sheet.py',horde])

# v48 (QA-v47 I1): manifest height_m = billboard (cell) height so the visible figure == figure_height_m (spec)
import fit_heights; fit_heights.main(verbose=False)
