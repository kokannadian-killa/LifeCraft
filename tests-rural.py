"""Map Bot rural parity: rural Alberta spots must feel as full as the city. Spawn counts (LifeCraftSpawns.planCell over
the live 5x5 cells) within ~30% of an urban spot, rural walkability, rural 3D scenery. Uses fixtures/mapbot (rural-aware
query) ahead of the shared fixtures. Run: /workspace/lifecraft/.venv/bin/python tests-rural.py [spot ...]"""
import sys, json, math
from pathlib import Path
sys.path.insert(0, '/workspace/lifecraft/tools/geo-harness')
import harness
from harness import GeoGame, serve, SPOTS, ROOT
harness.FIXTURE_DIRS.insert(0, ROOT / 'fixtures/mapbot')
WEB = Path(__file__).resolve().parent
P = F = 0
def ok(name, cond, info=''):
    global P, F
    if cond: P += 1; print('PASS', name)
    else: F += 1; print('FAIL', name, json.dumps(info, default=str)[:500])
URBAN = 'lee_ridge'
RURAL = [a for a in sys.argv[1:] if a in SPOTS] or ['rural_farm_road', 'rural_qe2_midpoint', 'rural_dinosaur_park']
COUNT = """(()=>{const S=window.LifeCraftSpawns, me=stand(), w=S.window(); let h=0,c=0,k=0,cells=0,miss=0;
  for (const cell of S.cellsAround(me)) { cells++; const out=S.planCell(cell,w); if(!out){miss++;continue;} for(const o of out){ if(o.type==='horde')h++; else if(o.type==='chest')c++; else k++; } }
  return {hordes:h, chests:c, caches:k, cells, miss}})()"""
res = {}
with serve(WEB) as port:
    for name in [URBAN] + RURAL:
        s = SPOTS[name]
        with GeoGame(port, s['lat'], s['lng'], web_root=WEB) as g:
            pg = g.page
            try:
                g.boot(); g.wait_data(90000)
                n = pg.evaluate(COUNT); n['missing_cells'] = len(g.missing); n['served'] = len(g.served); res[name] = n
                print(name, n)
                if name != URBAN:
                    wk = pg.evaluate("""(()=>{let field=null,wet=null;realm.cells.forEach(c=>(c.feats||[]).forEach(f=>{if(f.t==='g'&&f.k==='field'&&!field)field=f;if(f.t==='w'&&f.k==='area'&&!wet)wet=f;}));
                      const mid=(f)=>{const c=f.c.slice(0,-1);return [c.reduce((a,p)=>a+p[0],0)/c.length,c.reduce((a,p)=>a+p[1],0)/c.length]};
                      return {field: field? LifeCraftMap.isWalkable(...mid(field)) : null, wet: wet? LifeCraftMap.isWalkable(...mid(wet)) : null}})()""")
                    ok(f'{name}: farmland walkable, water/wetland not', wk['field'] in (True, None) and wk['wet'] in (False, None), wk)
                    pg.evaluate("setZoom(19)")
                    pg.wait_for_function("gl3d.full && gl3d.stats && gl3d.stats.roads !== undefined", timeout=90000, polling=500)
                    try: pg.wait_for_function("gl3d.stats.rural && (gl3d.stats.rural.wheat + gl3d.stats.rural.posts + gl3d.stats.rural.bins + gl3d.stats.rural.pumpjacks) > 0 && gl3d.stats.fx && gl3d.stats.fx.art", timeout=60000, polling=500)
                    except Exception: pass
                    pg.wait_for_timeout(2500)
                    st = pg.evaluate("gl3d.stats")
                    ok(f'{name}: rural 3D scenery built (instanced)', bool(st.get('rural')) and sum(st['rural'].values()) > 0 and st['draws'] <= 70, {k: st.get(k) for k in ['rural', 'prairie', 'draws', 'calls', 'roads', 'houses', 'trees']}); print(name, {k: st.get(k) for k in ['rural', 'prairie', 'draws', 'calls', 'tris', 'houses', 'trees']})
                    pg.screenshot(path=f'/workspace/lifecraft/shots/rural-{name}.png')
            except Exception as e:
                print('EXC', name, type(e).__name__, str(e)[:200]); res[name] = None
u = res.get(URBAN)
for name in RURAL:
    r = res.get(name)
    if not u or not r: ok(f'{name}: spawn parity measurable', False, {'urban': u, 'rural': r}); continue
    tot = lambda n: n['hordes'] + n['chests'] + n['caches']
    ok(f'{name}: spawn count within 30% of urban ({tot(r)} vs {tot(u)})', abs(tot(r) - tot(u)) <= 0.3 * tot(u), {'urban': u, 'rural': r})
    ok(f'{name}: hordes within 30% of urban', abs(r['hordes'] - u['hordes']) <= 0.3 * max(1, u['hordes']), {'urban': u['hordes'], 'rural': r['hordes']})
print(f'tests-rural.py: {P} pass / {F} fail')
sys.exit(1 if F else 0)
