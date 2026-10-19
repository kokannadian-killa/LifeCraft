"""Run a web root's tests-e2e-map.py unchanged, with telemetry injected into every browser context:
an in-page probe logs heap / __lcGLStats / gl3d / webglcontextlost to console every 1 s, captured with page crash
events into tools/diag/e2e_instr-<out>.jsonl. Optional --heap MB adds --js-flags to chromium.launch.
Run (cwd = web root, LC_URL set): DEBUG=pw:browser ../.venv/bin/python ../tools/diag/e2e_instrumented.py [--heap MB] [--out name]"""
import json, runpy, sys, time
from pathlib import Path
from playwright.sync_api._generated import Browser, BrowserType
a = sys.argv[1:]; opt = lambda k, d: a[a.index(k) + 1] if k in a else d
heap = opt('--heap', None); name = opt('--out', 'run'); LOG = Path(__file__).parent / f'e2e_instr-{name}.jsonl'; LOG.write_text('')
def log(**k): k['t'] = round(time.time(), 1); LOG.open('a').write(json.dumps(k) + '\n')
PROBE = """(() => { window.__lost = 0; const _gc = HTMLCanvasElement.prototype.getContext;
  HTMLCanvasElement.prototype.getContext = function (t, ...r) { const c = _gc.call(this, t, ...r);
    if (c && /webgl/.test(t) && !this.__h) { this.__h = 1; window.__glctx = (window.__glctx || 0) + 1;
      this.addEventListener('webglcontextlost', () => { window.__lost++; console.log('PROBE ' + JSON.stringify({ lost: window.__lost })) }) } return c };
  setInterval(() => { const o = { heapMB: performance.memory ? +(performance.memory.usedJSHeapSize / 2**20).toFixed(1) : null, glctx: window.__glctx || 0, lost: window.__lost };
    try { const g = window.__lcGLStats && __lcGLStats(); if (g) o.gl = { calls: g.calls, tris: g.triangles, tex: g.textures, geo: g.geometries, prog: g.programs } } catch (e) {}
    try { o.full = gl3d.full; o.stats = gl3d.stats && { h: gl3d.stats.houses, r: gl3d.stats.roads } } catch (e) {}
    try { o.zoom = world.zoom; o.cells = realm.cells.size } catch (e) {}
    console.log('PROBE ' + JSON.stringify(o)) }, 1000); })();"""
nctx = [0]
_launch = BrowserType.launch
def launch(self, *x, **k):
    if heap: k['args'] = list(k.get('args') or []) + [f'--js-flags=--max-old-space-size={heap}']
    log(ev='launch', args=k.get('args')); return _launch(self, *x, **k)
BrowserType.launch = launch
_nc = Browser.new_context
def new_context(self, *x, **k):
    c = _nc(self, *x, **k); nctx[0] += 1; i = nctx[0]; c.add_init_script(PROBE); log(ev='context', i=i, viewport=k.get('viewport'), geo=k.get('geolocation'))
    def page(pg):
        pg.on('console', lambda m: m.text.startswith('PROBE ') and log(ev='probe', ctx=i, **json.loads(m.text[6:])))
        pg.on('crash', lambda *_: log(ev='CRASH', ctx=i))
    c.on('page', page); return c
Browser.new_context = new_context
sys.argv = ['tests-e2e-map.py']
try: runpy.run_path('tests-e2e-map.py', run_name='__main__')
finally: log(ev='end')
