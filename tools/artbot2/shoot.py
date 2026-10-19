import json,sys,subprocess,time
from playwright.sync_api import sync_playwright
OUT='/workspace/lifecraft/art-drop/_contact/'
srv=subprocess.Popen(['true'])
rep={}
with sync_playwright() as p:
    b=p.chromium.launch(args=['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader']); pg=b.new_page(viewport={'width':1280,'height':720})
    errs=[]; pg.on('console',lambda m: errs.append(m.text) if m.type=='error' else None); pg.on('requestfailed',lambda r: errs.append('FAIL '+r.url))
    pg.on('response',lambda r: errs.append(f'{r.status} {r.url}') if r.status>=400 else None)
    for ov in ['lucifer','beelzebub','leviathan','asmodeus']:
        for st in (['props','fx','buildings'] if ov in('lucifer','leviathan') else ['props']):
            for ph in [0,1]:
                pg.goto(f'http://127.0.0.1:47311/tools/artbot2/scene.html?overlay={ov}&set={st}'+('&phone=1' if ph else '')); pg.wait_for_function('window.__done',timeout=60000)
                n=f'scene_v11_{ov}_{st}'+('_phone' if ph else '')+'.png'; pg.screenshot(path=OUT+n); rep[n]=pg.evaluate('window.__report')
    b.close()
srv.terminate(); print('ERRORS',sorted(set(errs))); print('SHOTS',sorted(rep)); print('LOADED',{k:len(v) for k,v in rep.items()}); print('FAILED',[r for v in rep.values() for r in v if 'err' in r])
