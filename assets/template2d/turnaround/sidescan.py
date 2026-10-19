import json,glob,os
R='/workspace/lifecraft/art'; M=json.load(open(R+'/sprites/manifest.json'))
for fj in sorted(glob.glob(R+'/**/frames.json',recursive=True)):
    if '/views/' in fj or '_archive' in fj: continue
    d=os.path.dirname(fj); vd=d+'/views'
    if not os.path.isdir(vd): continue
    disk=sorted(v for v in os.listdir(vd) if os.path.exists(f'{vd}/{v}/frames.json'))
    f=json.load(open(fj)); fv=f.get('views',{}); fl=sorted(fv if isinstance(fv,(dict,list)) else [])
    if disk!=fl: print('FRAMES',os.path.relpath(d,R),'disk',disk,'frames',fl)
