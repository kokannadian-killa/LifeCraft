# Save system: export -> import -> reload round trip, bad-file refusal, tampered values, old-format saves.
# Run: LC_URL=https://dev3.lifecraft.world/ python3 tests-save-import.py   (or tools/diag/e2e_guard.py --suite tests-save-import.py --url ...)
# Old saves: LC_OLDSAVES=dir of oldsave-*.json made by tools/qa-dev3/dec5/oldsave_gen.py (default qa-shots/dev3-dec5/oldsaves).
# Expectations are the intended behaviour (Ko: an import keeps level, gold, inventory, quests and position; bad files are
# refused; the current save is never corrupted). /api/osm is answered empty so the run stays light and offline-safe.
import glob, json, os, sys
from playwright.sync_api import sync_playwright
U = os.environ.get('LC_URL', 'http://localhost:8765/').rstrip('/') + '/'
OLD = os.environ.get('LC_OLDSAVES', 'qa-shots/dev3-dec5/oldsaves')
OUT = os.environ.get('LC_OUT', '')
KEY, FIX = 'lifecraft.v1.sanctum', 'lifecraft.lastFix'
R, LOG = [], []
def ok(n, c, i=''):
    R.append(bool(c)); LOG.append({'name': n, 'pass': bool(c), 'info': str(i)[:400]}); print(('PASS ' if c else 'FAIL ') + n, str(i)[:300], flush=True)

pw = sync_playwright().start()
br = pw.chromium.launch(headless=True, args=['--use-gl=swiftshader', '--enable-unsafe-swiftshader'])
def context(gps=True):
    ctx = br.new_context(viewport={'width': 412, 'height': 915}, is_mobile=True, has_touch=True, accept_downloads=True,
                         **({'geolocation': {'latitude': 53.46739, 'longitude': -113.44159, 'accuracy': 5}, 'permissions': ['geolocation']} if gps else {}))
    ctx.route('**/api/osm*', lambda r: r.fulfill(status=200, content_type='application/json', body='{"f":[],"degraded":true}'))
    ctx.route('**/api/interpreter*', lambda r: r.abort())
    ctx.add_init_script("try{localStorage.setItem('lifecraft.introSeen','1')}catch(e){}")
    pg = ctx.new_page(); pg.errs = []; pg.on('pageerror', lambda e: pg.errs.append(str(e)[:200]))
    return ctx, pg
def raw(pg): return pg.evaluate(f"localStorage.getItem('{KEY}')")
def st(pg): return pg.evaluate("""() => { const s = state; return { name: s.name, className: s.className, level: s.level, xp: s.xp, coins: s.coins,
  inv: Array.isArray(s.inventory) ? s.inventory.map(i => i && (i.id || i.name)) : 'NOT-A-LIST:' + typeof s.inventory, owned: Array.isArray(s.owned) ? s.owned.slice() : 'NOT-A-LIST', quests: Array.isArray(s.quests) ? s.quests.map(q => q && [q.id, q.status, q.title]) : 'NOT-A-LIST:' + typeof s.quests,
  history: (s.history||[]).length, equipped: s.equipped, hpVer: s.hpVer, hp: s.hp, gearVer: s.gearVer, begun: s.begun,
  fix: JSON.parse(localStorage.getItem('lifecraft.lastFix') || 'null') }; }""")
def seed(pg, save, fix=None, extra=None):
    # Seed through an init script (runs before the page's own scripts, once per tab). Seeding with evaluate() + goto() is
    # wrong: the page being left saves its in-memory (blank) state on unload and overwrites the seed.
    payload = json.dumps({'k': KEY, 'v': save if isinstance(save, str) else json.dumps(save), 'f': FIX,
                          'fx': json.dumps(fix) if isinstance(fix, dict) else fix, 'ex': extra or {}})
    pg.context.add_init_script("(() => { try { if (sessionStorage.getItem('__seeded')) return; sessionStorage.setItem('__seeded', '1'); const d = " + payload +
        "; localStorage.clear(); localStorage.setItem('lifecraft.introSeen', '1'); localStorage.setItem(d.k, d.v); if (d.fx) localStorage.setItem(d.f, d.fx); for (const [a, b] of Object.entries(d.ex)) localStorage.setItem(a, b); } catch (e) {} })()")
    pg.goto(U); pg.wait_for_timeout(2500)
def make_base(pg):
    pg.goto(U); pg.wait_for_timeout(1000); pg.evaluate("localStorage.clear(); localStorage.setItem('lifecraft.introSeen','1')"); pg.goto(U); pg.wait_for_timeout(1500)
    pg.fill('form.create input[name=name]', 'Base Keeper'); pg.click('.class-card[data-id=Sorcerer]', force=True)
    pg.click('form.create button[type=submit]', force=True); pg.wait_for_timeout(1200)
    pg.evaluate("""() => { state.toured = true; save(); for (const id of ['q1','q2','q3']) { try { record(id, 'record'); } catch (e) {} }
      state.coins = (state.coins||0) + 321; save(); document.getElementById('modal').hidden = true;
      localStorage.setItem('lifecraft.lastFix', JSON.stringify({ lat: 53.46701, lng: -113.44012, t: Date.now() })); }""")
    pg.wait_for_timeout(500)
def open_options(pg):
    pg.evaluate("document.getElementById('modal').hidden = true; ui.view = 'options'; location.hash = 'options'; sheetOpen(true); render()")
    pg.wait_for_selector('[data-act=import-save]', state='attached', timeout=8000)
def view(pg, v):
    pg.evaluate("v => { document.getElementById('modal').hidden = true; ui.view = v; location.hash = v; sheetOpen(true); render(); }", v); pg.wait_for_timeout(600)
def open_import(pg, payload, name='save.json', mime='application/json'):
    open_options(pg)
    with pg.expect_file_chooser(timeout=8000) as fc:
        pg.evaluate("document.querySelector('[data-act=import-save]').click()")
    fc.value.set_files({'name': name, 'mimeType': mime, 'buffer': payload if isinstance(payload, bytes) else payload.encode()})
    pg.wait_for_timeout(1200)
    modal = pg.evaluate("(() => { const m = document.getElementById('modal'); return !m.hidden && !!m.querySelector('[data-act=confirm-import]') ? m.innerText.slice(0, 200) : '' })()")
    toast = pg.evaluate("(document.getElementById('toast') || {}).innerText || ''")
    return modal, toast
def confirm(pg):
    # the app reloads ~400 ms after confirming; a window marker that disappears proves it (expect_navigation raced on slow runs)
    pg.evaluate("window.__preReload = 1; document.querySelector('[data-act=confirm-import]').click()")
    pg.wait_for_function("!window.__preReload", timeout=40000, polling=250)
    pg.wait_for_function("typeof state !== 'undefined' && state && state.name !== undefined", timeout=30000, polling=250); pg.wait_for_timeout(2000)
def core(pg):
    s = st(pg); return {k: s[k] for k in ('name', 'className', 'level', 'xp', 'coins', 'inv', 'owned', 'quests', 'history')}
def demo_graft(s): return s.get('name') == 'Alex Mercer' or 'assassin-chest-5' in (s.get('owned') or [])

# ---- A. export -> import -> reload round trip (GPS off, so the stored last fix is the only position source)
ctx, pg = context(gps=False)
make_base(pg); before = st(pg)
open_options(pg)
with pg.expect_download(timeout=8000) as dl:
    pg.evaluate("document.querySelector('[data-act=export-save]').click()")
exported = open(dl.value.path()).read(); ex = json.loads(exported)
ok('export: file named lifecraft-save.json', dl.value.suggested_filename == 'lifecraft-save.json', dl.value.suggested_filename)
ok('export: carries level/coins/inventory/quests/__lastFix', all(k in ex for k in ('level', 'coins', 'inventory', 'quests', '__lastFix')), sorted(ex)[:40])
seed(pg, {'name': 'Other One', 'className': 'Assassin', 'level': 0, 'xp': 0, 'coins': 5, 'begun': True, 'toured': True, 'quests': [], 'inventory': [], 'owned': []},
     {'lat': 51.5, 'lng': -0.12, 't': 1})
modal, toast = open_import(pg, exported, 'lifecraft-save.json')
ok('import: confirm modal names the save', 'Base Keeper' in modal, modal or toast)
if modal: confirm(pg)
after = st(pg)
for k in ('name', 'className', 'level', 'xp', 'coins', 'inv', 'owned', 'quests', 'history', 'equipped'):
    ok(f'round trip keeps {k}', after[k] == before[k], f'{before[k]} -> {after[k]}' if after[k] != before[k] else after[k])
ok('round trip keeps position (lastFix)', after['fix'] and abs(after['fix']['lat'] - before['fix']['lat']) < 1e-6 and abs(after['fix']['lng'] - before['fix']['lng']) < 1e-6, f"{before['fix']} -> {after['fix']}")
pg.reload(); pg.wait_for_timeout(2500); again = st(pg)
ok('reload after import keeps the character', all(again[k] == after[k] for k in ('name', 'level', 'xp', 'coins', 'inv', 'quests')), again['name'])
ok('round trip: no page errors', not pg.errs, pg.errs[:3])
base_raw = raw(pg); ctx.close()

# ---- B. bad files must be refused and leave the current save byte-identical
png = open(sorted(glob.glob('assets/*.png'))[0], 'rb').read()
big = json.dumps({**ex, 'pad': 'x' * (12 * 1024 * 1024)})
bad = [('malformed JSON', '{"name": "x", "level": 3,', 'save.json', 'application/json'),
       ('not JSON at all', 'name=x;level=3', 'save.json', 'application/json'),
       ('truncated export', exported[:len(exported) // 2], 'lifecraft-save.json', 'application/json'),
       ('empty file', '', 'save.json', 'application/json'),
       ('JSON array', '[{"name":"x","level":3}]', 'save.json', 'application/json'),
       ('JSON null', 'null', 'save.json', 'application/json'),
       ('JSON number', '42', 'save.json', 'application/json'),
       ('empty object', '{}', 'save.json', 'application/json'),
       ('unrelated object', '{"foo": 1, "bar": [2]}', 'save.json', 'application/json'),
       ('level as string only', '{"level": "5"}', 'save.json', 'application/json'),
       ('wrong file type: PNG', png, 'picture.png', 'image/png'),
       ('wrong file type: PNG renamed .json', png, 'save.json', 'application/json'),
       ('wrong file type: CSV', 'name,level\nx,3\n', 'save.csv', 'text/csv'),
       ('wrong schema: name only {"name":"x"}', '{"name": "x"}', 'save.json', 'application/json'),
       ('wrong schema: package.json-like', '{"name": "lifecraft", "version": "1.0.0", "scripts": {}}', 'save.json', 'application/json'),
       ('huge file (12 MB valid JSON)', big, 'lifecraft-save.json', 'application/json')]
for label, payload, fname, mime in bad:
    ctx, pg = context(); seed(pg, base_raw); base_core = core(pg)
    try:
        modal, toast = open_import(pg, payload, fname, mime)
        accepted = bool(modal)
        if accepted:
            try: confirm(pg)
            except Exception: pg.wait_for_timeout(1500)
            s = st(pg)
            ok(f'bad file refused: {label}', False, f'ACCEPTED -> name={s["name"]!r} lvl={s["level"]} coins={s["coins"]} demoGraft={demo_graft(s)} coreSame={core(pg) == base_core}')
        else:
            ok(f'bad file refused: {label}', True, toast)
            pg.reload(); pg.wait_for_timeout(1500); ok(f'current save intact after: {label}', core(pg) == base_core, core(pg) if core(pg) != base_core else '')
        ok(f'no page errors: {label}', not pg.errs, pg.errs[:2])
    except Exception as e: ok(f'bad file refused: {label}', False, 'harness: ' + str(e)[:200])
    ctx.close()

# ---- C. tampered values: either refused, or loaded with sane values (no demo graft, no crash, no script run)
X = '<img src=x onerror="window.__xss=(window.__xss||0)+1">'
tamper = [('coins negative', {'coins': -999999}), ('coins string NaN', {'coins': 'NaN'}), ('coins huge', {'coins': 1e15}),
          ('level 9999', {'level': 9999}), ('level negative', {'level': -5}), ('level string', {'level': '7'}),
          ('xp negative', {'xp': -50}), ('quests not an array', {'quests': 'oops'}), ('inventory not an array', {'inventory': 'abc'}),
          ('owned not an array', {'owned': {'a': 1}}), ('equipped null', {'equipped': None}),
          ('HTML in name', {'name': X}), ('HTML in quest title', {'quests': [{**ex['quests'][0], 'title': X}]}),
          ('HTML in item name', {'inventory': [{'id': 'evil', 'name': X, 'kind': 'quest-item', 'img': 'x" onerror="window.__xss=9'}]}),
          ('__lastFix bad', {'__lastFix': {'lat': 999, 'lng': 'x'}}), ('__proto__ pollution', {'__proto__': {'polluted': 1}})]
for label, patch in tamper:
    ctx, pg = context(); seed(pg, base_raw); base_core = core(pg)
    try:
        payload = json.dumps({**{k: v for k, v in ex.items()}, **patch}) if label != '__proto__ pollution' else exported[:-1].rstrip().rstrip('}') + ', "__proto__": {"polluted": 1}}'
        modal, toast = open_import(pg, payload)
        if not modal:
            ok(f'tampered {label}: refused', True, toast); pg.reload(); pg.wait_for_timeout(1500); ok(f'tampered {label}: current save intact', core(pg) == base_core)
        else:
            confirm(pg)
            for v in ('options', 'sanctum', 'profile', 'armory'):
                try: view(pg, v)
                except Exception as e: pg.errs.append('view ' + v + ': ' + str(e)[:100])
            s = st(pg); xss = pg.evaluate('window.__xss || 0'); pol = pg.evaluate('({}).polluted')
            sane = isinstance(s['quests'], list) and isinstance(s['inv'], list) and isinstance(s['owned'], list) and isinstance(s['level'], (int, float)) and 0 <= s['level'] <= 100 and isinstance(s['coins'], (int, float)) and s['coins'] == s['coins'] and 0 <= s['coins'] < 1e9 \
                   and isinstance(s['xp'], (int, float)) and s['xp'] >= 0
            ok(f'tampered {label}: loaded sanely', sane and not demo_graft(s) and not xss and not pol and not pg.errs,
               f"name={str(s['name'])[:40]!r} lvl={s['level']!r} xp={s['xp']!r} coins={s['coins']!r} demoGraft={demo_graft(s)} xss={xss} polluted={pol} fix={s['fix']} errs={pg.errs[:2]}")
    except Exception as e: ok(f'tampered {label}', False, 'harness: ' + str(e)[:200])
    ctx.close()

# ---- D. old-format saves from git history: stored (as the old build left it) and imported
for f in sorted(glob.glob(os.path.join(OLD, 'oldsave-*.json'))):
    rec = json.load(open(f)); ls = rec['localStorage']; o = json.loads(ls[KEY]); rev = rec['rev'][:8]
    exp_fix = json.loads(ls[FIX]) if ls.get(FIX) else None
    def check(how, s, errs):
        miss = [k for k in ('name', 'className', 'level', 'xp', 'coins') if s[k] != o.get(k)]
        inv_ok = s['inv'] == [i and (i.get('id') or i.get('name')) for i in o.get('inventory', [])]
        q_ok = [q[0] for q in s['quests']] == [q['id'] for q in o.get('quests', [])]
        own_ok = set(o.get('owned', [])) <= set(s['owned'])
        ok(f'old save {rev} ({how}): level/gold/xp/name kept', not miss, {k: (o.get(k), s[k]) for k in miss} or f"lvl {s['level']} coins {s['coins']}")
        ok(f'old save {rev} ({how}): inventory, owned, quests kept', inv_ok and q_ok and own_ok, f"inv {inv_ok} quests {q_ok} owned {own_ok}")
        ok(f'old save {rev} ({how}): migrated (hpVer 2, hp set, no demo graft)', s['hpVer'] == 2 and isinstance(s['hp'], (int, float)) and s['hp'] > 0 and not demo_graft(s), f"hpVer {s['hpVer']} hp {s['hp']} gearVer {s['gearVer']}")
        if exp_fix: ok(f'old save {rev} ({how}): position kept', s['fix'] and abs(s['fix']['lat'] - exp_fix['lat']) < 1e-6, s['fix'])
        ok(f'old save {rev} ({how}): no page errors', not errs, errs[:2])
    ctx, pg = context()
    try:
        seed(pg, ls[KEY], ls.get(FIX), {k: v for k, v in ls.items() if k not in (KEY, FIX)}); pg.reload(); pg.wait_for_timeout(2000); check('stored', st(pg), pg.errs)
    except Exception as e: ok(f'old save {rev} (stored)', False, 'harness: ' + str(e)[:200])
    ctx.close(); ctx, pg = context()
    try:
        seed(pg, base_raw); payload = dict(o)
        if exp_fix: payload['__lastFix'] = exp_fix
        modal, toast = open_import(pg, json.dumps(payload), f'oldsave-{rev}.json')
        if not modal: ok(f'old save {rev} (import): accepted', False, toast)
        else: confirm(pg); check('import', st(pg), pg.errs)
    except Exception as e: ok(f'old save {rev} (import)', False, 'harness: ' + str(e)[:200])
    ctx.close()

br.close(); pw.stop()
print(f'\n{sum(R)} passed, {len(R) - sum(R)} failed', flush=True)
if OUT: open(OUT, 'w').write(json.dumps(LOG, indent=1))
sys.exit(0 if all(R) else 1)
