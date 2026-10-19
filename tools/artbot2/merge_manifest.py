#!/usr/bin/env python3
"""Resolve a git conflict in assets/sprites/manifest.json by merging by key.
usage (during a conflicted merge): python3 tools/artbot2/merge_manifest.py && git add assets/sprites/manifest.json
Takes 'ours' (:2) and 'theirs' (:3); union of entries; for the same key, the side whose entry is authored by the key's owner wins
(Artbot2-authored keys keep ours = the artbot2 side; everything else takes theirs). Run from the artbot2 side of the merge.. Keeps the 'props' index (union)."""
import json,subprocess
P='assets/sprites/manifest.json'
g=lambda s: json.loads(subprocess.run(['git','show',f':{s}:{P}'],capture_output=True,text=True,check=True).stdout)
o,t=g(2),g(3); out=dict(t); out['entries']=dict(o['entries'])
for k,e in t['entries'].items():
    if k in out['entries'] and out['entries'][k].get('author')=='Artbot2': continue   # Artbot2 keys: ours (artbot2 side) is newest; other branches may carry older Artbot2 copies
    out['entries'][k]=e
items=sorted(set(o.get('props',{}).get('items',[]))|set(t.get('props',{}).get('items',[])))
if items: out['props']=dict(o.get('props') or t.get('props'),items=items)
json.dump(out,open(P,'w'),indent=1); print('merged',len(out['entries']),'entries')
