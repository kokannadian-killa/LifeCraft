"""merge_manifest.py adapted for running from the ARTBOT side (ours=:2 artbot, theirs=:3 artbot2).
Union by key; top-level sections and non-Artbot2 entries keep ours (artbot is newest for its own keys);
Artbot2-authored entries take theirs (artbot2 branch is newest for Artbot2 keys); props.items union."""
import json,subprocess
P='assets/sprites/manifest.json'
g=lambda s: json.loads(subprocess.run(['git','show',f':{s}:{P}'],capture_output=True,text=True,check=True).stdout)
o,t=g(2),g(3); out=dict(t); out.update(o)
for k,v in t.items():
    if isinstance(v,dict) and isinstance(o.get(k),dict) and k not in ('entries','props'): out[k]={**v,**o[k]}
out['entries']=dict(o['entries'])
for k,e in t['entries'].items():
    if k not in out['entries'] or e.get('author')=='Artbot2' or out['entries'][k].get('author')=='Artbot2': out['entries'][k]=e
items=sorted(set(o.get('props',{}).get('items',[]))|set(t.get('props',{}).get('items',[])))
if items: out['props']=dict(o.get('props') or t.get('props'),items=items)
json.dump(out,open(P,'w'),indent=1); print('merged',len(out['entries']),'entries')
