"""Visual regression: deterministic screenshots + perceptual diff (SSIM, numpy) against stored baselines.
Determinism: Math.random seeded (mulberry32) by an init script, Date/timers/rAF/performance.now faked with Playwright's
clock at a fixed time (2026-06-21 12:00 MDT), fixed viewport 390x844 DPR 1, fixed GPS, zoom 19 chase cam,
clock paused at a fixed instant, Math.random reseeded and 4 s of fixed frames stepped before each capture; canvas-only capture. Map data from fixtures only (harness routes, no network).
Scenes: lee_ridge, edm_downtown, rural_farm_road (map), battle (LifeCraftMap.stageBattle at Lee Ridge),
haunt (LifeCraftMap.debugHaunt('sprint') at Lee Ridge, scare level 2).
Run:  .venv/bin/python tools/visual/visual.py [web_root] --update     # write baselines to tools/visual/baseline/
      .venv/bin/python tools/visual/visual.py [web_root] [--out DIR]   # compare -> DIR/<scene>.png, <scene>-diff.png, report.json/.md
Pass: SSIM >= 0.95 and changed pixels (per-channel delta > 32) <= 2%. Exit 1 on any fail."""
import json, sys, time
from datetime import datetime, timezone, timedelta
from pathlib import Path
import numpy as np
from PIL import Image
sys.path.insert(0, str(Path(__file__).parents[1] / 'geo-harness'))
from harness import GeoGame, serve, SPOTS, ROOT
from playwright.sync_api import sync_playwright

HERE = Path(__file__).parent; BASE = HERE / 'baseline'
SSIM_MIN, PIX_MAX, PIX_DELTA = 0.95, 0.02, 32
FIXED = datetime(2026, 6, 21, 12, 0, tzinfo=timezone(timedelta(hours=-6)))
SEED = r"""(() => { let a = 0x1CEC0DE; Math.random = function () { a |= 0; a = a + 0x6D2B79F5 | 0; let t = Math.imul(a ^ a >>> 15, 1 | a);
  t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; }; })();"""
SCENES = [('lee_ridge', 'lee_ridge', None), ('edm_downtown', 'edm_downtown', None), ('rural_farm_road', 'rural_farm_road', None),
          ('battle', 'lee_ridge', 'battle'), ('haunt', 'lee_ridge', 'haunt')]

def ssim(a, b):
    a = a.astype(np.float64); b = b.astype(np.float64); C1, C2, k = (0.01 * 255) ** 2, (0.03 * 255) ** 2, 8
    h, w = (a.shape[0] // k) * k, (a.shape[1] // k) * k; a, b = a[:h, :w], b[:h, :w]
    blk = lambda x: x.reshape(h // k, k, w // k, k).mean(axis=(1, 3))
    ma, mb = blk(a), blk(b); va, vb, cab = blk(a * a) - ma ** 2, blk(b * b) - mb ** 2, blk(a * b) - ma * mb
    return float((((2 * ma * mb + C1) * (2 * cab + C2)) / ((ma ** 2 + mb ** 2 + C1) * (va + vb + C2))).mean())

def compare(cur, base, diff_path):
    A = np.asarray(Image.open(cur).convert('RGB')); B = np.asarray(Image.open(base).convert('RGB'))
    if A.shape != B.shape: return {'pass': False, 'error': f'size {A.shape} vs {B.shape}'}
    d = np.abs(A.astype(int) - B.astype(int)).max(axis=2); ch = d > PIX_DELTA
    gray = lambda X: X.astype(np.float64) @ [0.299, 0.587, 0.114]
    s = ssim(gray(A), gray(B)); frac = float(ch.mean())
    out = (np.asarray(Image.fromarray(B).convert('L').convert('RGB')) * 0.35).astype(np.uint8); out[ch] = [255, 0, 40]
    Image.fromarray(out).save(diff_path)
    return {'pass': s >= SSIM_MIN and frac <= PIX_MAX, 'ssim': round(s, 4), 'changed_px': round(frac, 4)}

def capture(port, web, br, scene, spot, kind, path):
    s = SPOTS[spot]; g = GeoGame(port, s['lat'], s['lng'], web_root=web, browser=br)
    pg = g.page; pg.add_init_script(SEED); pg.clock.install(time=FIXED); pg.clock.pause_at(FIXED)
    # The fake clock stays paused from the start; page time only moves in fixed run_for steps, so frame counts and
    # animation ages are the same every run (only network arrival is real-time; fixtures are local and fast).
    def until(js, limit_ms, step=250):
        t = 0
        while t < limit_ms:
            if pg.evaluate(js): return True
            pg.clock.run_for(step); t += step; pg.wait_for_timeout(40)
        raise TimeoutError(js[:60])
    def step(ms): pg.clock.run_for(ms)
    try:
        pg.goto(f'http://127.0.0.1:{port}/'); step(500)
        pg.fill('form.create input[name=name]', 'Ko'); pg.click('.class-card[data-id=Sorcerer]', force=True)
        pg.click('form.create button[type=submit]', force=True); step(400)
        pg.evaluate("state.toured=true;save();document.getElementById('modal').hidden=true;const k=document.getElementById('coach');if(k)k.hidden=true;sheetOpen(false)")
        pg.evaluate("if (typeof startGps==='function') startGps(); if (typeof HORDE_CONFIG!=='undefined') HORDE_CONFIG.triggerRange=-1")
        until("window.LifeCraftMap && LifeCraftMap.dataReady === true", 120000)
        pg.evaluate("try{LifeCraftMap.setScareLevel(%d)}catch(e){}" % (2 if kind == 'haunt' else 0))
        pg.evaluate("setZoom(19)")
        until("(() => { try { return gl3d.full && gl3d.stats && gl3d.stats.roads > 0 } catch (e) { return false } })()", 180000)
        # let every cell finish loading/streets settle, then a fixed 2 s
        until("(() => { const c = LifeCraftMap.coverage && LifeCraftMap.coverage(); return !c || c.loading === 0 })()", 60000); step(2000)
        if kind == 'battle':
            pg.evaluate("window.__stg=LifeCraftMap.stageBattle({horde:{id:'vis',kind:'bone',level:3,count:3},player:{}})")
            until("LifeCraftMap.stage.active", 15000); step(2500)
        if kind == 'haunt':
            pg.evaluate(SEED); step(4000)   # settle first; the sprint haunt is short, capture it mid-run
            pg.evaluate("try { let a = 7; __lcHauntApi._setRng(() => (a = (a * 16807) % 2147483647) / 2147483647) } catch (e) {}")
            info = pg.evaluate("LifeCraftMap.debugHaunt('sprint')"); step(700)
        pg.evaluate("const m=document.getElementById('modal');if(m)m.hidden=true")
        # Freeze: pause the fake clock at a fixed instant, reseed Math.random, then step 4 s of fixed 16 ms frames
        # (adaptive DPR settles at its max, short-lived particles/flicker recycle on the seeded sequence).
        if kind != 'haunt': pg.evaluate(SEED); step(4000)
        pg.evaluate("""(() => { let best = null, A = 0; for (const c of document.querySelectorAll('canvas')) { const r = c.getBoundingClientRect(); if (r.width * r.height > A && getComputedStyle(c).display !== 'none') { A = r.width * r.height; best = c; } } if (!best) return; best.setAttribute('data-vis', '1');
          const keep = new Set(); for (let e = best; e; e = e.parentElement) keep.add(e);
          for (const e of document.body.querySelectorAll('*')) if (!keep.has(e) && !e.contains(best) && e.tagName !== 'CANVAS') e.style.setProperty('visibility', 'hidden', 'important'); })()""")
        # Canvas only: HUD buttons auto-fade on timers and are not part of the 3D look.
        pg.locator('canvas[data-vis]').first.screenshot(path=str(path), animations='disabled')
        gls = pg.evaluate("window.__lcGLStats ? __lcGLStats() : null")
        return {'ok': True, 'errors': g.errors[:2], 'dpr': gls and gls.get('dpr'), 'calls': gls and gls.get('calls'), **({'haunt': info} if kind == 'haunt' else {})}
    except Exception as e:
        return {'ok': False, 'error': f'{type(e).__name__}: {str(e)[:200]}'}
    finally: g.close()

def main():
    a = sys.argv[1:]; web = Path(a[0]) if a and Path(a[0]).is_dir() else ROOT / 'web-tb-cur'
    upd = '--update' in a; only = [x for x in a if x in [s[0] for s in SCENES]]
    out = Path(a[a.index('--out') + 1]) if '--out' in a else HERE / 'runs' / time.strftime('%Y%m%d-%H%M%S')
    dst = BASE if upd else out; dst.mkdir(parents=True, exist_ok=True); rep = {'web': str(web), 'update': upd, 'scenes': {}}
    with serve(web) as port, sync_playwright() as pw:
        br = pw.chromium.launch(args=['--js-flags=--max-old-space-size=512', '--renderer-process-limit=1'])
        for scene, spot, kind in SCENES:
            if only and scene not in only: continue
            p = dst / f'{scene}.png'; r = capture(port, web, br, scene, spot, kind, p)
            if r['ok'] and not upd:
                r.update(compare(p, BASE / f'{scene}.png', dst / f'{scene}-diff.png') if (BASE / f'{scene}.png').exists() else {'pass': False, 'error': 'no baseline'})
            elif not r['ok']: r['pass'] = False
            rep['scenes'][scene] = r; print(scene, json.dumps(r), flush=True)
        br.close()
    (dst / 'report.json').write_text(json.dumps(rep, indent=1))
    if not upd:
        L = ['| scene | pass | SSIM | changed px |', '|---|---|---|---|'] + [f"| {k} | {v.get('pass')} | {v.get('ssim')} | {v.get('changed_px')} |" for k, v in rep['scenes'].items()]
        (dst / 'report.md').write_text('\n'.join(L) + '\n'); print('VISUAL ' + ('PASS' if all(v.get('pass') for v in rep['scenes'].values()) else 'FAIL'), dst)
        sys.exit(0 if all(v.get('pass') for v in rep['scenes'].values()) else 1)
main()
