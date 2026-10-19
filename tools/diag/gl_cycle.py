"""One page, repeated location switches + zoom in/out of 3D: live texture MB (hook from gl_texmem.py), __lcGLStats,
sprite registry, and the browser's GPU-process / renderer RSS (anon+shmem) after each step. Tells a within-page leak
from a per-view footprint. Run: .venv/bin/python tools/diag/gl_cycle.py <web_root>"""
import json, os, re, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parents[1] / 'geo-harness')); sys.path.insert(0, str(Path(__file__).parent))
from harness import GeoGame, serve, SPOTS
from playwright.sync_api import sync_playwright
import importlib.util
spec = importlib.util.spec_from_file_location('tm', Path(__file__).parent / 'gl_texmem.py')
src = (Path(__file__).parent / 'gl_texmem.py').read_text(); HOOK = re.search(r'HOOK = r"""(.*?)"""', src, re.S).group(1); REPORT = re.search(r'REPORT = """(.*?)"""', src, re.S).group(1)
def rss():
    out = {}
    me = os.getpid(); kids = {}
    for p in os.listdir('/proc'):
        if p.isdigit():
            try: kids.setdefault(int(open(f'/proc/{p}/stat').read().rsplit(')', 1)[1].split()[1]), []).append(int(p))
            except Exception: pass
    st, tree = [me], []
    while st: q = st.pop(); tree.append(q); st += kids.get(q, [])
    for p in tree:
        try:
            cmd = open(f'/proc/{p}/cmdline', 'rb').read(); s = open(f'/proc/{p}/status').read()
            k = 'gpu' if b'--type=gpu-process' in cmd else 'renderer' if b'--type=renderer' in cmd else None
            if k: out[k] = out.get(k, 0) + (int(re.search(r'RssAnon:\s+(\d+)', s).group(1)) + int(re.search(r'RssShmem:\s+(\d+)', s).group(1))) // 1024
        except Exception: pass
    return out
web = Path(sys.argv[1]); A, B = SPOTS['lee_ridge'], SPOTS['edm_downtown']; rows = []
with serve(web) as port, sync_playwright() as pw:
    br = pw.chromium.launch()
    g = GeoGame(port, A['lat'], A['lng'], web_root=web, browser=br); pg = g.page; pg.add_init_script(HOOK); g.boot(); g.wait_data(90000)
    def three():
        pg.evaluate('setZoom(18)'); pg.wait_for_function("(() => { try { return gl3d.full && gl3d.stats && gl3d.stats.roads > 0 } catch (e) { return false } })()", timeout=120000, polling=250); pg.wait_for_timeout(5000)
    def rec(step):
        r = pg.evaluate(REPORT); row = {'step': step, 'tex_mb': r['tex_mb'], 'live_tex': r['live_textures'], 'gl_tex': (r['gls'] or {}).get('textures'), 'gl_geo': (r['gls'] or {}).get('geometries'),
              'sprites': (r['gls'] or {}).get('sprites'), 'heapMB': pg.evaluate("+(performance.memory.usedJSHeapSize/2**20).toFixed(1)"), **rss()}
        rows.append(row); print(json.dumps(row), flush=True)
    three(); rec('3D lee 1')
    for i in range(3):
        pg.evaluate('setZoom(16)'); pg.wait_for_timeout(3000); rec(f'flat {i+1}')
        sp = B if i % 2 == 0 else A; g.set_position(sp['lat'], sp['lng']); g.wait_data(90000); three(); rec(f"3D {'downtown' if sp is B else 'lee'} {i+2}")
    pg.wait_for_timeout(45000); rec('3D +45 s idle (sprite sweep)')
    pg.evaluate('setZoom(16)'); pg.wait_for_timeout(45000); rec('flat +45 s')
    g.close(); br.close()
(Path(__file__).parent / 'gl_cycle.json').write_text(json.dumps(rows, indent=1))
