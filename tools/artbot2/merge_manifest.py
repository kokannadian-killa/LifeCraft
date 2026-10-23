#!/usr/bin/env python3
"""Merge assets/sprites/manifest.json between the artbot2 and artbot branches, by key with author ownership.
usage (during a conflicted merge):  python3 tools/artbot2/merge_manifest.py [--side artbot2|artbot] && git add assets/sprites/manifest.json
       (offline / test):            python3 tools/artbot2/merge_manifest.py --files <artbot2.json> <artbot.json> [-o out.json]
--side is the branch you are ON (stage :2 "ours"); the other branch is :3 "theirs". Default: guessed from the current branch name.
Rules, the same whichever side runs it (replaces the old version that always kept :2 and could drop ArtBot's newer horde/lord/stalker entries):
 - Every dict section (entries, lords, stalkers, hordes, ...) is a union by key.
 - A key whose entry is authored "Artbot2" on either side comes from artbot2; every other key comes from artbot.
   A key present on only one side is kept from that side.
 - Scalars and other top-level values come from artbot. props.items is a union.
Reference: assets/template2d/turnaround/merge_manifest_artbotside.py on the artbot branch (artbot-side only)."""
import json,subprocess,sys,argparse
P='assets/sprites/manifest.json'
def is_ab2(v): return isinstance(v,dict) and v.get('author')=='Artbot2'
def merge_dict(a2,ab):
    out={}
    for k in list(ab)+[k for k in a2 if k not in ab]:
        if k in a2 and k in ab: out[k]=a2[k] if (is_ab2(a2[k]) or is_ab2(ab[k])) else ab[k]
        else: out[k]=a2[k] if k in a2 else ab[k]
    return out
def merge(a2,ab):
    out={}
    for k in list(ab)+[k for k in a2 if k not in ab]:
        x,y=a2.get(k),ab.get(k)
        if k=='props' and isinstance(x,dict) and isinstance(y,dict):
            out[k]=dict(y,items=sorted(set(x.get('items',[]))|set(y.get('items',[])))) if ('items' in x or 'items' in y) else merge_dict(x,y)
        elif isinstance(x,dict) and isinstance(y,dict): out[k]=merge_dict(x,y)
        else: out[k]=y if k in ab else x
    return out
if __name__=='__main__':
    ap=argparse.ArgumentParser(); ap.add_argument('--side',choices=['artbot2','artbot']); ap.add_argument('--files',nargs=2,metavar=('ARTBOT2_JSON','ARTBOT_JSON')); ap.add_argument('-o',default=None)
    a=ap.parse_args()
    if a.files:
        a2,ab=(json.load(open(f)) for f in a.files); out_path=a.o or P
    else:
        side=a.side or subprocess.run(['git','rev-parse','--abbrev-ref','HEAD'],capture_output=True,text=True).stdout.strip()
        if side not in('artbot2','artbot'): sys.exit(f'cannot tell the side from branch {side!r}; pass --side artbot2|artbot')
        g=lambda s: json.loads(subprocess.run(['git','show',f':{s}:{P}'],capture_output=True,text=True,check=True).stdout)
        ours,theirs=g(2),g(3); a2,ab=(ours,theirs) if side=='artbot2' else (theirs,ours); out_path=a.o or P
    out=merge(a2,ab); json.dump(out,open(out_path,'w'),indent=1)
    print('merged',{k:len(v) for k,v in out.items() if isinstance(v,dict)},'->',out_path)
