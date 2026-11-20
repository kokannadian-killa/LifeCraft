"""ArtBot v72: sprite request packs (tools/packs/build_packs.py + the sprites25d.js pack loader).
Static: packs.json / _packs in sync with the sources (--check), deterministic rebuild, every member byte-identical to its
file. Browser: member bytes + decoded pixels equal the files', a def loads from one pack per tier, and the fallbacks
(?packs=0, packs.json missing, corrupt / truncated pack, unpacked category) still load every sprite.
Run: python3 tests-packs.py"""
import sys, json, hashlib, subprocess, threading, functools, http.server, importlib.util
from pathlib import Path
WEB = Path(__file__).resolve().parent
P = F = 0
def ok(name, cond, info=''):
    global P, F
    if cond: P += 1; print('PASS', name)
    else: F += 1; print('FAIL', name, json.dumps(info, default=str)[:600])

# ---------- static ----------
spec = importlib.util.spec_from_file_location('bp', WEB / 'tools/packs/build_packs.py'); bp = importlib.util.module_from_spec(spec); spec.loader.exec_module(bp)
r = subprocess.run([sys.executable, str(WEB / 'tools/packs/build_packs.py'), '--check'], capture_output=True, text=True)
ok('build_packs --check: packs.json and every pack match the sources', r.returncode == 0, r.stdout + r.stderr)
i1, b1 = bp.build(); i2, b2 = bp.build()
ok('rebuild is deterministic (index + pack bytes)', i1 == i2 and b1 == b2)
idx = json.loads((WEB / 'assets/sprites/packs.json').read_text())
bad = []; nm = 0
for p in idx['packs']:
    data = (WEB / p['f']).read_bytes(); off = 0
    if len(data) != p['n'] or hashlib.sha256(data).hexdigest()[:12] not in p['f']: bad.append(('size/hash', p['f']))
    for rel, ln in p['m']:
        if data[off:off + ln] != (WEB / (p['d'] + rel)).read_bytes(): bad.append((p['f'], rel))
        off += ln; nm += 1
ok(f'all {nm} members in {len(idx["packs"])} packs are byte-identical to their files', not bad, bad[:5])
# --check must fail when a packed source no longer matches the recorded pack (restore the file even on error)
src = WEB / (idx['packs'][0]['d'] + idx['packs'][0]['m'][0][0])
orig = src.read_bytes()
try:
    src.write_bytes(orig + b'\n')
    r2 = subprocess.run([sys.executable, str(WEB / 'tools/packs/build_packs.py'), '--check'], capture_output=True, text=True)
    ok('build_packs --check: exits non-zero when a packed source is stale', r2.returncode != 0, r2.stdout + r2.stderr)
finally:
    src.write_bytes(orig)
man = json.loads((WEB / 'assets/sprites/manifest.json').read_text())['entries']
packed = {p['f'].split('/_packs/')[1].split('/')[0] + '/' + p['f'].split('/')[-1].split('.')[0].replace('__', '/') for p in idx['packs']}
miss = [k for k, e in man.items() if e['category'] in bp.CATS and k not in packed]
ok('every manifest entry of a packed category has packs', not miss, miss)
tiers = {(p['f'].split('/')[-1].split('.')[0], p['t']) for p in idx['packs']}
ok('phone and hi packs for every packed entry', all((n, 'phone') in tiers and (n, 'hi') in tiers for n, _ in tiers))
ok('no pack over 8 MB (Pages limit 25 MiB)', max(p['n'] for p in idx['packs']) < 8e6)

# ---------- browser ----------
class Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
srv = http.server.ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(Q, directory=str(WEB))); port = srv.server_address[1]
threading.Thread(target=srv.serve_forever, daemon=True).start()
BASE = f'http://127.0.0.1:{port}/tools/packs/scene_packs.html'
from playwright.sync_api import sync_playwright
LOAD = """async ([cat, name, phone]) => { const m = await import('/sprites25d.js'); m.setPhone(phone); await m.manifest(); const d = await m.spriteFor(cat, name);
  let tex = 0, failed = 0; if (d) for (const sh of [d.sheet, ...Object.values(d.views || {})]) for (const t of Object.values(sh.maps)) if (t) { tex++; if (t.e.failed) failed++; }
  const P = m.sprites.packs; return { ok: !!d, tex, failed, views: d ? Object.keys(d.views) : [], fetched: P.fetched, hits: P.hits, falls: P.falls, pfailed: P.failed }; }"""
def page(b, q='', route=None):
    ctx = b.new_context(); pg = ctx.new_page(); reqs = []
    pg.on('request', lambda r: reqs.append(r.url))
    if route: ctx.route(route[0], route[1])
    pg.goto(f'http://127.0.0.1:{port}/index.html{q}' if False else f'http://127.0.0.1:{port}/tools/packs/blank.html{q}')
    return ctx, pg, reqs
(WEB / 'tools/packs/blank.html').write_text('<!doctype html><html><head><base href="/"></head><body></body></html>\n') if not (WEB / 'tools/packs/blank.html').exists() else None
with sync_playwright() as pw:
    b = pw.chromium.launch(args=['--enable-unsafe-swiftshader', '--disable-dev-shm-usage'])
    # 1) member bytes, JSON and decoded pixels equal the files (one pack per packed category, both tiers)
    ctx, pg, reqs = page(b)
    sample = {}
    for p in idx['packs']:
        c = p['f'].split('/_packs/')[1].split('/')[0]; sample.setdefault((c, p['t']), p)
    res = pg.evaluate("""async (packs) => { const m = await import('/sprites25d.js'); const out = [];
      const px = async (blob) => { const bm = await createImageBitmap(blob, { premultiplyAlpha: 'none', colorSpaceConversion: 'none' }); const c = new OffscreenCanvas(bm.width, bm.height), g = c.getContext('2d'); g.drawImage(bm, 0, 0); return g.getImageData(0, 0, bm.width, bm.height).data; };
      for (const p of packs) for (const [rel] of p.m) { const u = p.d + rel; const a = await m._packs.packGet(u); const f = new Uint8Array(await (await fetch(u)).arrayBuffer());
        let same = !!a && a.length === f.length && a.every((v, i) => v === f[i]); let pix = null;
        if (same && /\\.webp$/.test(u)) { const A = await px(new Blob([a], { type: 'image/webp' })), B = await px(new Blob([f], { type: 'image/webp' })); pix = A.length === B.length && A.every((v, i) => v === B[i]); }
        out.push({ u, same, pix }); }
      return out; }""", list(sample.values()))
    ok(f'packGet bytes == file bytes for {len(res)} members ({len(sample)} packs, every category x tier)', res and all(x['same'] for x in res), [x for x in res if not x['same']][:3])
    ok('decoded pixels from the pack == from the file (webp members)', all(x['pix'] for x in res if x['pix'] is not None) and any(x['pix'] for x in res))
    ctx.close()
    # 2) a building loads from exactly one pack per tier, no per-file requests for its files
    for phone in (True, False):
        ctx, pg, reqs = page(b, '?sprites=' + ('phone' if phone else 'hi'))
        r = pg.evaluate(LOAD, ['buildings', 'apartment_m', phone])
        own = [u for u in reqs if '/assets/sprites/buildings/apartment_m/' in u]; pk = [u for u in reqs if '/_packs/' in u]
        tier = 'phone' if phone else 'hi'
        ok(f'{tier}: buildings/apartment_m loads all views from 1 pack, 0 file requests', r['ok'] and r['failed'] == 0 and len(r['views']) == 4 and r['fetched'] == 1 and not own and len(pk) == 1 and f'.{tier}.' in pk[0], {**r, 'own': own[:3], 'pk': pk})
        ctx.close()
    # 3) lazy-view category: front pack first, other views on demand from their own packs
    ctx, pg, reqs = page(b, '?sprites=phone')
    r = pg.evaluate(LOAD, ['npcs', 'moss', True])
    ok('npcs/moss (lazy views): front from 1 pack, no file requests', r['ok'] and r['failed'] == 0 and r['fetched'] == 1 and not [u for u in reqs if '/assets/sprites/npcs/moss/' in u], r)
    ctx.close()
    # 4) fallbacks
    ctx, pg, reqs = page(b, '?packs=0&sprites=phone')
    r = pg.evaluate(LOAD, ['buildings', 'apartment_m', True])
    ok('?packs=0: no packs.json / pack requests, loads from the files', r['ok'] and r['failed'] == 0 and not [u for u in reqs if '/_packs/' in u or 'packs.json' in u] and any('/apartment_m/views/' in u for u in reqs), r)
    ctx.close()
    ctx, pg, reqs = page(b, '?sprites=phone', ('**/assets/sprites/packs.json', lambda rt: rt.fulfill(status=404, body='nope')))
    r = pg.evaluate(LOAD, ['props', 'barrels_rotten', True])
    ok('packs.json missing (rollback): loads from the files', r['ok'] and r['failed'] == 0 and r['fetched'] == 0 and any('/barrels_rotten/views/' in u for u in reqs), r)
    ctx.close()
    def trunc(rt):
        resp = rt.fetch(); body = resp.body(); rt.fulfill(status=200, body=body[: len(body) // 2], headers={'content-type': 'application/octet-stream'})
    ctx, pg, reqs = page(b, '?sprites=phone', ('**/_packs/trees/**', trunc))
    r = pg.evaluate(LOAD, ['trees', 'dead_spruce_1', True])
    ok('truncated pack: size check rejects it, loads from the files', r['ok'] and r['failed'] == 0 and r['pfailed'] == 1 and any('/dead_spruce_1/' in u and '/_packs/' not in u for u in reqs), r)
    ctx.close()
    ctx, pg, reqs = page(b, '?sprites=phone', ('**/_packs/chests/**', lambda rt: rt.fulfill(status=500, body='x')))
    r = pg.evaluate(LOAD, ['chests', 'mimic', True])
    ok('pack 500: loads from the files', r['ok'] and r['failed'] == 0 and r['pfailed'] == 1, r)
    ctx.close()
    ctx, pg, reqs = page(b, '?sprites=phone')
    r = pg.evaluate(LOAD, ['player', 'avatar', True])
    ok('unpacked category (player): loads from the files, no pack fetched', r['ok'] and r['failed'] == 0 and r['fetched'] == 0, r)
    # same JSON semantics: frames.json from a pack deep-equals the file
    r = pg.evaluate("""async () => { const m = await import('/sprites25d.js'); await m._packs.packIndex(); const us = ['assets/sprites/buildings/apartment_m/frames.json', 'assets/sprites/buildings/apartment_m/views/34/phone/frames.json', 'assets/sprites/trees/dead_spruce_1/frames.json'];
      const o = []; for (const u of us) { const a = JSON.parse(new TextDecoder().decode(await m._packs.packGet(u))), f = await (await fetch(u)).json(); o.push(JSON.stringify(a) === JSON.stringify(f)); } return o; }""")
    ok('frames.json parsed from a pack deep-equals the file', all(r), r)
    ctx.close()
    b.close()
srv.shutdown()
print(f'\n{P} passed, {F} failed'); sys.exit(1 if F else 0)
