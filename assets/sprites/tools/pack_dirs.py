# pack a humanoid (dirs/<d>/) and write ONE manifest entry. usage: pack_dirs.py <cat> <name>
import sys,os,json,subprocess
cat,name=sys.argv[1:3]; R='/workspace/lifecraft/art/sprites'; d=f'{R}/{cat}/{name}'; py=sys.executable
top=json.load(open(f'{d}/directions.json')); kb=0
for k in top['directions']:
    subprocess.run([py,f'{R}/tools/pack.py',f'{d}/dirs/{k}',cat,f'{name}__{k}'],check=True,capture_output=True)
    kb+=sum(os.path.getsize(f'{d}/dirs/{k}/{f}') for f in os.listdir(f'{d}/dirs/{k}') if f.endswith('.webp'))/1024
m=json.load(open(f'{R}/manifest.json'))
for k in list(m['entries']):
    if k.startswith(f'{cat}/{name}__'): del m['entries'][k]
m['entries'][f'{cat}/{name}']={'category':cat,'name':name,'dir':f'{cat}/{name}/','frames':'directions.json','clips':top['clips'],'additive':False,
  'directions':list(top['directions'])+list(top['mirror']),'mirror':top['mirror'],'height_m':1.8,'kb':round(kb,1),'thumb':'dirs/S/thumb.webp'}
json.dump(m,open(f'{R}/manifest.json','w'),indent=1); print(name,'KB',round(kb,1))
