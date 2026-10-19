"""v48 (QA-v47 I1): the runtime sizes a billboard as height_m == FRONT CELL height (sprites25d: h=opts.height_m, w=h*cw/ch). The shared-cell repack
leaves margin above the head (attack/hit extents), so the visible figure was ~83-90% of height_m (players 1.45-1.49 m vs 1.75).
Fix: figure_height_m = the spec (visible feet->head of the front idle frame); height_m = billboard (cell) height = spec * cell_h / figure_px.
Idempotent: the spec is read from figure_height_m when present. Run after any character build (builders call it)."""
import json,os,numpy as np
from PIL import Image
A='/workspace/lifecraft/art/'; S=A+'sprites/'
def ent_dir(d):
    for b in (S,A):
        if os.path.exists(b+d+'frames.json'): return b+d
def frac(d):
    r=json.load(open(d+'frames.json')); v=(r.get('views') or {}).get('front')
    fd=d+v['dir'] if isinstance(v,dict) and os.path.exists(d+v['dir']+'frames.json') else d
    m=json.load(open(fd+'frames.json')); cw,ch=m['cell']; a=np.asarray(Image.open(fd+m['maps']['albedo']).convert('RGBA'))[...,3]
    s=m['clips'].get('idle',{'start':0})['start']; c,rr=s%m['cols'],s//m['cols']; t=a[rr*ch:(rr+1)*ch,c*cw:(c+1)*cw]>=102
    ys=np.nonzero(t.any(1))[0]; py=(m.get('pivot_px') or [0,ch])[1]
    return (py-ys.min())/ch, r
def main(only=None,verbose=True):
    M=json.load(open(S+'manifest.json')); out=[]
    secs=[('entries',k,e) for k,e in M['entries'].items() if e.get('category') in ('player','npcs','hordes')]+[('lords',k,e) for k,e in M['lords'].items()]+[('stalkers',k,e) for k,e in M['stalkers'].items()]
    for sec,k,e in secs:
        d=ent_dir(e['dir'])
        if not d or (only and k not in only): continue
        r=json.load(open(d+'frames.json'))
        if not r.get('pivot_rule'): continue   # only template2d shared-cell (repacked) entities
        f,_=frac(d); spec=e.get('figure_height_m',e['height_m']); H=round(spec/f,3)
        e['figure_height_m']=spec; e['height_m']=H; e['height_note']='height_m = billboard (cell) height the runtime draws; figure_height_m = visible feet-to-head (spec)'
        for p in (d+'frames.json',d+'info.json'):
            if os.path.exists(p):
                j=json.load(open(p)); j['figure_height_m']=spec; j['height_m']=H; json.dump(j,open(p,'w'),indent=1)
        out.append((k,spec,H,round(f,3)))
    json.dump(M,open(S+'manifest.json','w'),indent=1)
    if verbose:
        for o in out: print(*o)
    return out
if __name__=='__main__': main()
