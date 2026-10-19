"""Bytes uploaded to WebGL textures/buffers by the 3D view (hooks texImage2D/texStorage2D/compressedTexImage2D/bufferData, minus deletes).
Run: .venv/bin/python tools/diag/gl_texmem.py <web_root>  (Lee Ridge, mobile 390x844 and desktop 1366x860, zoom 18)"""
import json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parents[1] / 'geo-harness'))
from harness import GeoGame, serve, SPOTS
from playwright.sync_api import sync_playwright
HOOK = r"""(() => { const T = window.__tm = { tex: new Map(), bufB: 0, big: [] }; const BPP = { 6408: 4, 6407: 3, 6409: 1, 6410: 2, 6406: 1, 32856: 4, 34842: 8, 34836: 16, 33326: 4, 6403: 1 };
  for (const P of [WebGLRenderingContext.prototype, WebGL2RenderingContext.prototype]) {
    const bind = P.bindTexture, del = P.deleteTexture, ti = P.texImage2D, ts = P.texStorage2D, act = P.activeTexture;
    P.bindTexture = function (t, x) { this.__cur = x; return bind.call(this, t, x) };
    const add = (gl, w, h, bpp, lvl, levels) => { const x = gl.__cur; if (!x) return; let b = 0; for (let l = 0; l < (levels || 1); l++) b += Math.max(1, w >> l) * Math.max(1, h >> l) * bpp;
      const o = T.tex.get(x) || { w: 0, h: 0, b: 0 }; if (lvl === 0 || levels) { o.w = w; o.h = h; } o.b += b; T.tex.set(x, o); };
    P.texImage2D = function (...a) { try { if (a.length >= 9) add(this, a[3], a[4], 4, a[1]); else { const s = a[5]; add(this, s.width || s.videoWidth || 0, s.height || s.videoHeight || 0, 4, a[1]); } } catch (e) {} return ti.apply(this, a) };
    if (ts) P.texStorage2D = function (t, levels, fmt, w, h) { try { add(this, w, h, BPP[fmt] || 4, 0, levels) } catch (e) {} return ts.apply(this, arguments) };
    P.deleteTexture = function (x) { T.tex.delete(x); return del.call(this, x) };
    const bd = P.bufferData; P.bufferData = function (t, d) { try { T.bufB += typeof d === 'number' ? d : (d && d.byteLength) || 0 } catch (e) {} return bd.apply(this, arguments) }; } })()"""
REPORT = """() => { const T = window.__tm, L = [...T.tex.values()]; const mb = (b) => +(b / 2**20).toFixed(1);
  const bySize = {}; for (const o of L) { const k = o.w + 'x' + o.h; const s = bySize[k] || (bySize[k] = { n: 0, mb: 0 }); s.n++; s.mb = +(s.mb + o.b / 2**20).toFixed(1); }
  const top = Object.entries(bySize).sort((a, b) => b[1].mb - a[1].mb).slice(0, 8);
  let gls = null; try { gls = __lcGLStats() } catch (e) {}
  return { live_textures: L.length, tex_mb: mb(L.reduce((s, o) => s + o.b, 0)), buffer_uploads_mb: mb(T.bufB), top_sizes: top, gls: gls && { textures: gls.textures, geometries: gls.geometries, dpr: gls.dpr, sprites: gls.sprites } } }"""
web = Path(sys.argv[1]); s = SPOTS['lee_ridge']; out = {}
with serve(web) as port, sync_playwright() as pw:
    br = pw.chromium.launch()
    for vw, vh, mob in ((390, 844, True), (1366, 860, False)):
        g = GeoGame(port, s['lat'], s['lng'], web_root=web, browser=br, viewport=(vw, vh)); g.page.add_init_script(HOOK)
        g.boot(); g.wait_data(90000); g.page.evaluate('setZoom(18)')
        g.page.wait_for_function("(() => { try { return gl3d.full && gl3d.stats && gl3d.stats.roads > 0 } catch (e) { return false } })()", timeout=120000, polling=250)
        g.page.wait_for_timeout(8000); out[f'{vw}x{vh}'] = g.page.evaluate(REPORT); print(vw, vh, json.dumps(out[f'{vw}x{vh}']), flush=True); g.close()
    br.close()
(Path(__file__).parent / 'gl_texmem.json').write_text(json.dumps(out, indent=1))
