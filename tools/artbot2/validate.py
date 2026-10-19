#!/usr/bin/env python3
"""Artbot2 validator. Run from the worktree root: python3 tools/artbot2/validate.py  -> exit 1 on any ERROR."""
import json,os,sys,glob
import numpy as np
from PIL import Image
ROOT=os.getcwd(); SP='assets/sprites'; E=[]; W=[]
def err(m): E.append(m)
def warn(m): W.append(m)
def jl(p):
    try: return json.load(open(p))
    except Exception as e: err(f'bad json {p}: {e}'); return None
def size(p): return Image.open(p).size
def check_frames(d,fj,want_phone=True,pivot_base=True):
    m=jl(f'{d}/{fj}');
    if not m: return None
    cw,ch=m['cell']; cols,rows=m['cols'],m['rows']
    if m['atlas']!=[cw*cols,ch*rows]: err(f'{d}: atlas {m["atlas"]} != cell*grid')
    n=sum(c['count'] for c in m['clips'].values()); mx=max(c['start']+c['count'] for c in m['clips'].values())
    if mx>cols*rows: err(f'{d}: clips need {mx} frames > grid {cols*rows}')
    for k,f in m.get('maps',{}).items():
        p=f'{d}/{f}'
        if not os.path.exists(p): err(f'missing {p}'); continue
        if k=='albedo' and list(size(p))!=m['atlas']: err(f'{p}: size {size(p)} != atlas {m["atlas"]}')
        elif k!='albedo' and size(p)[0]*m['atlas'][1]!=size(p)[1]*m['atlas'][0]: err(f'{p}: aspect differs from atlas')
    if pivot_base:
        px,py=m['pivot_px']
        if abs(px-cw/2)>cw*.02: warn(f'{d}: pivot x {px} not centred (cell {cw})')
        if m.get('additive'): pass
        else:
            a=np.asarray(Image.open(f'{d}/{m["maps"]["albedo"]}').convert('RGBA'))[:ch,:cw,3]; ys=np.nonzero(a.max(1)>40)[0]
            if len(ys) and (py>ys.max()+ch*.03 or ys.max()-py>ch*.2): warn(f'{d}: pivot y {py} vs lowest opaque row {ys.max()} (cell {ch})')
    if 'm_per_px' not in m: err(f'{d}: no m_per_px')
    if want_phone:
        pd=f'{d}/phone'
        if not os.path.exists(f'{pd}/frames.json'): err(f'{d}: no phone/frames.json')
        else:
            pm=jl(f'{pd}/frames.json')
            if pm:
                if pm['cell']!=[cw//2,ch//2] or pm['atlas']!=[a//2 for a in m['atlas']]: err(f'{pd}: not 50% ({pm["cell"]})')
                if [round(x,2) for x in pm['pivot_px']]!=[round(x/2,2) for x in m['pivot_px']]: err(f'{pd}: pivot not 50%')
                if abs(pm.get('m_per_px',0)-m['m_per_px']*2)>1e-6: err(f'{pd}: m_per_px not 2x')
                for k,f in pm['maps'].items():
                    p=f'{pd}/{f}'
                    if not os.path.exists(p): err(f'missing {p}')
                    elif k=='albedo' and list(size(p))!=pm['atlas']: err(f'{p}: size {size(p)} != {pm["atlas"]}')
    return m
# --- manifest
raw=open(f'{SP}/manifest.json').read()
dup=[]
def hook(pairs):
    ks=[k for k,_ in pairs]; [dup.append(k) for k in set(ks) if ks.count(k)>1]; return dict(pairs)
M=json.loads(raw,object_pairs_hook=hook)
if dup: err(f'duplicate manifest keys: {dup}')
mine={k:e for k,e in M['entries'].items() if e.get('author')=='Artbot2'}
for k in M.get('props',{}).get('items',[]):
    if k not in M['entries']: err(f'props index {k} not in entries')
for k,e in mine.items():
    d=f'{SP}/{e["dir"]}'
    if not os.path.isdir(d): err(f'{k}: dir missing'); continue
    if e['dir'].rstrip('/')!=k: err(f'{k}: key != dir')
    r=jl(f'{d}/frames.json')
    if not r: continue
    views=r.get('views') or {}
    if not views: err(f'{k}: root frames.json has no views (phone atlases will never load)')
    hs=[]
    for v,vi in views.items():
        vd=os.path.normpath(f'{d}/{vi["dir"]}'); m=check_frames(vd,'frames.json',pivot_base=not e.get('additive'))
        if m: hs.append(m['cell'][1]*m['m_per_px'])
    if hs and abs(max(hs)-e['height_m'])>.05*e['height_m']: err(f'{k}: manifest height_m {e["height_m"]} != cell height {max(hs):.3f}')
    if not e.get('additive') and abs((r.get('height_m') or 0)-e['height_m'])>.01: err(f'{k}: root frames height_m != manifest')
    if e.get('additive') is not bool(r.get('additive',False)) and e.get('additive'): err(f'{k}: additive mismatch')
    for f in ('thumb',):
        if e.get(f) and not os.path.exists(f'{d}/{e[f]}'): warn(f'{k}: thumb missing')
# --- collisions vs other branches
import subprocess
for br in ('origin/master','artbot','origin/mapbot'):
    try: o=json.loads(subprocess.run(['git','show',f'{br}:{SP}/manifest.json'],capture_output=True,text=True,check=True).stdout)
    except Exception: warn(f'{br}: no manifest'); continue
    for k in mine:
        if k in o['entries'] and o['entries'][k].get('author')!='Artbot2': err(f'key collision with {br}: {k}')
    ls=subprocess.run(['git','ls-tree','-r','--name-only',br,SP],capture_output=True,text=True).stdout.split()
    for k,e in mine.items():
        pre=f'{SP}/{e["dir"]}'
        if any(p.startswith(pre) for p in ls) and not any('Artbot2' in (subprocess.run(['git','show',f'{br}:{pre}frames.json'],capture_output=True,text=True).stdout or 'Artbot2') for _ in [0]): err(f'path collision with {br}: {pre}')
# --- overlays
OV='art-drop/artbot2/overlays'; idx=jl(f'{OV}/index.json') or {}
want={'lucifer':1,'beelzebub':25,'leviathan':50,'asmodeus':75}
for n,l in want.items():
    d=f'{OV}/{n}'; o=jl(f'{d}/overlay.json'); fs=jl(f'{d}/fog_sky.json')
    if idx.get('overlays',{}).get(n,{}).get('min_level')!=l: err(f'index.json {n} level != {l}')
    if o and o['min_level']!=l: err(f'{n}/overlay.json min_level')
    if size(f'{d}/lut_32.png')!=(1024,32): err(f'{n} LUT size')
    lut=np.asarray(Image.open(f'{d}/lut_32.png').convert('RGB')).astype(float)
    if lut.std()<20: err(f'{n} LUT flat')
    if fs:
        for k in ('fog','sky_tint','ambient_light','rim_light'):
            if k not in fs: err(f'{n} fog_sky missing {k}')
        if not (0<fs['fog']['density']<.1): err(f'{n} fog density')
    for dc in (o or {}).get('decals',[]):
        for p in (dc['albedo'],dc['phone']):
            q=f'{d}/{p}'
            if not os.path.exists(q): err(f'missing {q}'); continue
            a=np.asarray(Image.open(q).convert('RGBA')).astype(float); a[...,:3]*=a[...,3:]/255; s=a.shape[0]   # premultiplied: hidden RGB under alpha 0 is irrelevant
            if p==dc['phone'] and s!=512: err(f'{q} phone size {s}')
            if p==dc['albedo'] and s!=1024: err(f'{q} size {s}')
            seam=max(np.abs(a[0]-a[-1]).mean(),np.abs(a[:,0]-a[:,-1]).mean()); inner=max(np.abs(np.diff(a,axis=0)).mean(),np.abs(np.diff(a,axis=1)).mean())
            if seam>inner*2.5+4: err(f'{q}: seam {seam:.1f} vs inner {inner:.1f} (not tileable)')
# --- terrain-extra
TE='art-drop/artbot2/terrain-extra'; tm=jl(f'{TE}/manifest.json') or {'textures':{}}
for n,t in tm['textures'].items():
    if 'tile_m' not in t: err(f'{n}: no tile_m')
    for k in ('albedo','normal'):
        for p in (t[k],t['phone'][k]):
            q=f'{TE}/{p}'
            if not os.path.exists(q): err(f'missing {q}'); continue
            a=np.asarray(Image.open(q).convert('RGB')).astype(float); s=a.shape[0]
            seam=max(np.abs(a[0]-a[-1]).mean(),np.abs(a[:,0]-a[:,-1]).mean()); inner=max(np.abs(np.diff(a,axis=0)).mean(),np.abs(np.diff(a,axis=1)).mean())
            if seam>inner*2.5+4: err(f'{q}: seam {seam:.1f} vs inner {inner:.1f}')
            if k=='normal':
                v=a/127.5-1; ln=np.linalg.norm(v,axis=2)
                if abs(ln.mean()-1)>.08: err(f'{q}: normal length {ln.mean():.2f}')
                if (v[...,2]<0).mean()>.01: err(f'{q}: negative Z normals')
for w in W: print('WARN',w)
for e in E: print('ERROR',e)
print(f'{len(mine)} Artbot2 entries checked; {len(E)} errors, {len(W)} warnings'); sys.exit(1 if E else 0)
