"""2.5D buildings / trees (ArtBot v27): OSM type mapping, swap to instanced billboards, depth-only footprint boxes,
CPU occlusion still on, views by camera angle. Run: ../.venv/bin/python tests-buildings25d.py (from the worktree)."""
import sys, time, json
sys.path.insert(0, '/workspace/lifecraft/tools/geo-harness')
import harness; from harness import GeoGame, serve, SPOTS
harness.FIXTURE_DIRS.insert(0, harness.ROOT / 'fixtures/mapbot')
import os; WEB = os.path.dirname(os.path.abspath(__file__)); P = F = 0  # the checkout this test lives in (was the old web-mapbot worktree)
def ok(name, cond, info=''):
    global P, F
    if cond: P += 1; print('PASS', name)
    else: F += 1; print('FAIL', name, str(info)[:300])
CASES = [({'b': 'house'}, 80, 'house'), ({'b': 'detached', 'lv': 2}, 90, 'two_storey'), ({'b': 'garage'}, 30, 'garage'), ({'b': 'carport'}, 20, 'garage'),
         ({'b': 'shed'}, 10, 'shed'), ({'b': 'apartments'}, 600, 'apartment'), ({'b': 'retail'}, 300, 'shop'), ({'b': 'yes', 'am': 'place_of_worship'}, 300, 'chapel'),
         ({'b': 'school'}, 900, 'school'), ({'b': 'farm'}, 150, 'farmhouse'), ({'b': 'cowshed'}, 300, 'barn'), ({'t': 's', 'h': 30}, 100, 'elevator'),
         ({'t': 's', 'h': 8}, 20, 'grain_bins'), ({'t': 's', 'h': 9, 'n': 'Cargill elevator'}, 60, 'elevator'), ({'b': 'warehouse'}, 2000, 'warehouse'),
         ({'b': 'yes'}, 90, 'house'), ({}, 120, 'house'), ({'k': 'barn'}, 200, 'barn'),
         ({'b': 'yes', 'am': 'pub'}, 200, 'tavern'), ({'b': 'yes', 'am': 'restaurant'}, 300, 'tavern'), ({'b': 'water_tower'}, 40, 'watchtower'), ({'b': 'detached'}, 320, 'manor')]
with serve(WEB) as port:
    s = SPOTS['lee_ridge']
    with GeoGame(port, s['lat'], s['lng'], web_root=WEB) as g:
        pg = g.page; g.boot(); g.wait_data(90000); pg.evaluate("setZoom(19)")
        pg.wait_for_function("gl3d.full && gl3d.stats && gl3d.stats.roads>0", timeout=150000, polling=500)
        pg.wait_for_function("(()=>{const b=gl3d.mod.api().R.stats.bb25;return b&&b.buildings>0&&b.trees>0})()", timeout=90000, polling=500); time.sleep(3)
        got = pg.evaluate("(async(cs)=>{const m=await import('./buildings25d.js');await new Promise(r=>m.indexReady(r)&&r());return cs.map(([f,a])=>m.typeOf(f,a))})(%s)" % json.dumps([[c[0], c[1]] for c in CASES]))
        bad = [(c, t) for c, t in zip(CASES, got) if c[2] != t and not (c[2] == 'house' and t.startswith('cottage_'))]
        ok('OSM tags -> building type (%d cases)' % len(CASES), not bad, bad)
        rs = pg.evaluate("(async()=>{const m=await import('./buildings25d.js');const st=[];for(let i=1;i<=2000;i++)st.push(m.ruinState({id:i},90));const ab=[];for(let i=1;i<=500;i++)ab.push(m.ruinState({id:i,ab:1},90));return {r:st.filter(x=>x).length/2000,ab:ab.filter(x=>x).length/500,rub:[m.ruinState({id:3,dm:1},90),m.ruinState({id:3,ab:1},20)],kinds:Object.keys(m.KINDS).length}})()")
        ok('ruin chance ~10-15%%, abandoned higher, rubble for demolished/tiny (manifest kinds %d)' % rs['kinds'], 0.09 <= rs['r'] <= 0.16 and rs['ab'] > 0.4 and rs['rub'] == ['rubble', 'rubble'] and rs['kinds'] >= 15, rs)
        st = pg.evaluate("""(()=>{const R=gl3d.mod.api().R,h=R.bbHouses,t=R.bbTrees;const cnt=(g)=>g?g.children.reduce((a,m)=>a+m.count,0):0;
          const dep=[];R.group.traverse(o=>{if(/^depth-/.test(o.name))dep.push(o.material.colorWrite)});
          const views=new Set();if(h)h.children.forEach(m=>{const a=m.geometry.attributes.aView;if(a)for(let i=0;i<m.count;i++)views.add(['front','34','side','back'][a.array[i]])});
          return {bb:R.stats.bb25,hc:cnt(h),tc:cnt(t),dep,views:[...views],occ:R.occ.length,mats:h?new Set(h.children.map(m=>m.material.uuid)).size:0,inst:h?h.children.every(m=>m.isInstancedMesh):false}})()""")
        ok('houses swapped to billboards (Lee Ridge >= 50)', st['bb']['buildings'] >= 50, st)
        ok('trees swapped to billboards (>= 20)', st['bb']['trees'] >= 20, st)
        ok('every billboard instance placed (houses + trees)', st['hc'] == st['bb']['buildings'] and st['tc'] == st['bb']['trees'], st)
        ok('instanced: one mesh per variant x view, shared materials', st['inst'] and st['mats'] <= st['bb']['meshes'] and st['bb']['meshes'] <= 128, st)
        ok('footprint boxes stay, depth-only (colorWrite false)', len(st['dep']) >= 1 and not any(st['dep']), st['dep'])
        ok('CPU footprint occlusion still fed (R.occ)', st['occ'] > 0, st['occ'])
        ok('several views in use (camera angle picks front/34/side/back)', len(st['views']) >= 2, st['views'])
        # walk a little: views re-bucket, counts stay complete
        me = g.stand()
        for i in range(4): g.set_position(me['lat'] + (i + 1) * 8 / 111320, me['lng']); time.sleep(1.2)
        st2 = pg.evaluate("(()=>{const h=gl3d.mod.api().R.bbHouses;return h?h.children.reduce((a,m)=>a+m.count,0):-1})()")
        ok('re-bucketed after moving, nothing dropped', st2 == pg.evaluate("gl3d.mod.api().R.stats.bb25.buildings"), st2)
        ok('no page errors', not g.errors, g.errors[:2])
        pg.screenshot(path='/workspace/lifecraft/shots/round3-buildings25d-lee_ridge.png')
print(f'tests-buildings25d.py: {P} pass / {F} fail'); sys.exit(1 if F else 0)
