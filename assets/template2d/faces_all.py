"""v46 (QA-v44 H1, Lily): "faces" on EVERY frames.json under an assets root (root, views/*, phone/).
  left  = 34/side art shows the subject turned to image-LEFT (all painted-sheet art: players, hordes, lords, Stalkers, NPCs, buildings_v2/v3, clutter)
  right = Blender-rendered 3/4 (build25d / build25d_props YAW 45->90: the front facade turns to image-RIGHT): v28+ buildings, Artbot2 buildings/props
  front = no 34/side art (single front view, trees, fx, mirror-only): nothing to orient
usage: faces_all.py <assets_sprites_root> [<more roots>]  (only fills "faces" where missing; never flips an existing value)"""
import sys,os,json,glob
SHEET_BLD=('collapsed_chapel','burned_tavern','sagging_watchtower','rotted_mill','plague_house','ruined_gatehouse','collapsed_church','tithe_barn','gallows_square','bell_tower','burned_manor')
def rule(rel,root):
    V=root.get('views'); has=isinstance(V,dict) and any(k in V for k in ('34','side'))
    if not has and not root.get('view')=='34' and 'single 3/4' not in str(root.get('view_note','')): return 'front'
    if rel.startswith('buildings/'): return 'left' if any(os.path.basename(rel).startswith(b) for b in SHEET_BLD) else 'right'
    if rel.startswith('props/'): return 'left' if os.path.basename(rel).startswith('clutter_') else 'right'
    return 'left'
n=0
for base in sys.argv[1:]:
    for rp in glob.glob(f'{base}/**/frames.json',recursive=True):
        if '/views/' in rp or '/phone/' in rp or '_archive' in rp or '/_png/' in rp: continue
        ent=os.path.dirname(rp); rel=os.path.relpath(ent,base); r=json.load(open(rp)); f=r.get('faces') or rule(rel,r)
        for p in [rp]+glob.glob(f'{ent}/views/*/frames.json')+glob.glob(f'{ent}/views/*/phone/frames.json')+glob.glob(f'{ent}/phone/frames.json'):
            j=json.load(open(p))
            if j.get('faces')!=f and not (p!=rp and j.get('faces')): j['faces']=f; json.dump(j,open(p,'w'),indent=1); n+=1
print('faces written',n)
