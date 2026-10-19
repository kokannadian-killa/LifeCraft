"""Accepted turnaround views for the builders (build_horde / build_lords / build_stalkers / build_players).
accept.json: "<key>": [views] with key hordes/<horde>/<role> | lords/<id> | stalkers/<id> | <player id>
  - "_dirs": key -> turnaround/out/<dir>/<view>.png (ArtBot's own Grok Imagine gens)
  - "_files": key -> {view: path rel. to ROOT} (New TaskBot sheets, e.g. 34_v2.png / side.png)"""
import os,json
ROOT='/workspace/lifecraft'; T=f'{ROOT}/art/template2d'
TA=json.load(open(f'{T}/turnaround/accept.json')) if os.path.exists(f'{T}/turnaround/accept.json') else {}
ORDER=('front','34','side','back')
def apply(key,views,q=None):
    q=q or {}; d=TA.get('_dirs',{}).get(key); F=TA.get('_files',{}).get(key,{})
    for v in TA.get(key,[]):
        p=f'{ROOT}/{F[v]}' if v in F else (f'{T}/turnaround/out/{d}/{v}.png' if d else None)
        if p and os.path.exists(p): views[v]=dict(views.get(v,{}),src=os.path.relpath(p,ROOT),origin='turnaround' if v not in F else 'taskbot',**q)
        elif p: print('turnaround: missing',key,v,p)
    for v in [k for k in ORDER if k in views]+[k for k in list(views) if k not in ORDER]: views[v]=views.pop(v)
    return views
