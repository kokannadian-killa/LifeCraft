"""Make real old-format LifeCraft saves by running old builds from git history.
Serves code files (*.js/*.css/*.html/*.json/_headers/manifest) from `git show REV:path` and everything else
(art) from the working tree, opens the build in Chromium (Pixel-ish viewport, Lee Ridge GPS), creates a character,
records a quest, and dumps localStorage. /api/osm is answered with an empty degraded cell (no network).
Run: python3 tools/qa-dev3/dec5/oldsave_gen.py OUTDIR REV [REV...]"""
import functools, http.server, json, os, subprocess, sys, threading, mimetypes
from pathlib import Path
from playwright.sync_api import sync_playwright
REPO = Path(__file__).resolve().parents[3]
CODE = ('.js', '.mjs', '.css', '.html', '.json', '.webmanifest', '_headers')

def git_blob(rev, path):
    r = subprocess.run(['git', '-C', str(REPO), 'show', f'{rev}:{path}'], capture_output=True)
    return r.stdout if r.returncode == 0 else None

class H(http.server.SimpleHTTPRequestHandler):
    rev = None
    def log_message(self, *a): pass
    def do_GET(self):
        p = self.path.split('?')[0].lstrip('/') or 'index.html'
        if p.startswith('api/'):
            body = b'{"f":[],"degraded":true}'; self.send_response(200); self.send_header('Content-Type', 'application/json')
            self.send_header('Content-Length', str(len(body))); self.end_headers(); self.wfile.write(body); return
        if p.endswith(CODE) and not p.startswith('assets/'):
            b = git_blob(self.rev, p)
            if b is not None:
                self.send_response(200); self.send_header('Content-Type', mimetypes.guess_type(p)[0] or 'application/octet-stream')
                self.send_header('Content-Length', str(len(b))); self.send_header('Cache-Control', 'no-store'); self.end_headers(); self.wfile.write(b); return
        return super().do_GET()

def gen(rev, outdir, pw):
    Hc = type('H_' + rev, (H,), {'rev': rev})
    srv = http.server.ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(Hc, directory=str(REPO)))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    url = f'http://127.0.0.1:{srv.server_address[1]}/'
    b = pw.chromium.launch(headless=True, args=['--use-gl=swiftshader', '--enable-unsafe-swiftshader'])
    ctx = b.new_context(viewport={'width': 412, 'height': 915}, is_mobile=True, has_touch=True,
                        geolocation={'latitude': 53.46739, 'longitude': -113.44159, 'accuracy': 5}, permissions=['geolocation'])
    pg = ctx.new_page(); errs = []; pg.on('pageerror', lambda e: errs.append(str(e)[:200]))
    pg.goto(url); pg.wait_for_timeout(2500)
    log = {}
    try:
        if pg.locator('form.create input[name=name]').count():
            pg.fill('form.create input[name=name]', f'Old {rev[:7]}')
            card = pg.locator('.class-card[data-id=Sorcerer]')
            (card if card.count() else pg.locator('.class-card').first).click(force=True)
            pg.click('form.create button[type=submit]', force=True); pg.wait_for_timeout(1500)
            log['created'] = True
    except Exception as e: log['create_err'] = str(e)[:200]
    # progress with the build's own code: record two quests (xp + coins), mark one item owned via the build's save()
    log['progress'] = pg.evaluate("""() => { const out = {};
      try { state.toured = true; save(); } catch (e) {}
      try { const qs = []; for (let i = 0; i < 6; i++) { const q = (state.quests||[]).find(q => q.status === 'active' && !qs.includes(q.id)); if (!q) break; qs.push(q.id);
        { try { record(q.id, 'record'); out['rec_'+q.id] = 'lv' + state.level + '/xp' + state.xp; } catch (e) { try { record(q.id); out['rec_'+q.id]='ok1'; } catch (e2) { out['rec_'+q.id] = String(e2).slice(0,120); } } } }
      } catch (e) { out.err = String(e).slice(0,120); }
      try { state.coins = (state.coins||0) + 777; state.sound = false; save(); out.saved = true; } catch (e) { out.save_err = String(e).slice(0,120); }
      return out; }""")
    pg.wait_for_timeout(1500)
    pg.evaluate("try{ document.getElementById('modal').hidden = true; save(); }catch(e){}")
    ls = pg.evaluate("() => Object.fromEntries(Object.keys(localStorage).filter(k => !k.startsWith('lifecraft.realm')).map(k => [k, localStorage.getItem(k)]))")
    date = subprocess.run(['git', '-C', str(REPO), 'log', '-1', '--format=%ad %s', '--date=short', rev], capture_output=True, text=True).stdout.strip()
    rec = {'rev': rev, 'commit': date[:140], 'log': log, 'errors': errs[:10], 'localStorage': ls}
    (outdir / f'oldsave-{rev[:8]}.json').write_text(json.dumps(rec, indent=1))
    s = json.loads(ls.get('lifecraft.v1.sanctum') or '{}')
    print(rev[:8], date[:60], '| keys', len(s), '| name', s.get('name'), '| cls', s.get('className'), '| lvl', s.get('level'), 'xp', s.get('xp'),
          '| coins', s.get('coins'), '| quests', len(s.get('quests') or []), '| inv', len(s.get('inventory') or []), '| owned', len(s.get('owned') or []),
          '| begun', s.get('begun'), 'hpVer', s.get('hpVer'), 'gearVer', s.get('gearVer'), '| lastFix', bool(ls.get('lifecraft.lastFix')), '| errs', len(errs), log, flush=True)
    b.close(); srv.shutdown()

if __name__ == '__main__':
    outdir = Path(sys.argv[1]); outdir.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as pw:
        for rev in sys.argv[2:]: gen(rev, outdir, pw)
