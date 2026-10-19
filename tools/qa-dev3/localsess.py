"""Local session helper: serve the qa worktree, OSM from fixtures, fresh profile, created L0 Sorcerer, tour skipped."""
import sys, contextlib, urllib.parse
sys.path.insert(0, str(__import__('pathlib').Path(__file__).resolve().parents[1] / 'geo-harness'))
from lc import *
from harness import serve, fixture_body, cell_of
@contextlib.contextmanager
def local(step, cls='Sorcerer', dev=True, pre=None, gender='male'):
    with serve(QA) as port:
        with Session(step, profile=f'/tmp/qa-local-{step}', fresh=True) as s:
            def osm(route):
                q = urllib.parse.parse_qs(urllib.parse.urlparse(route.request.url).query); S, W, N, E = map(float, q['bbox'][0].split(','))
                body, kind = fixture_body(*cell_of((S+N)/2, (W+E)/2), QA)
                route.fulfill(status=200, content_type='application/json', body=body or '{"f":[]}')
            s.ctx.route('**/api/osm*', osm)
            s.ctx.route('**/api/interpreter*', lambda r: r.abort())
            p = s.page; s.base = f'http://127.0.0.1:{port}/'
            p.goto(s.base + ('?dev=1' if dev else '?dev=0'), wait_until='load', timeout=90000); p.wait_for_selector('form.create', state='visible')
            if pre: p.wait_for_timeout(1200); pre(s)
            p.fill('form.create input[name=name]', 'Ko L'); p.click(f'form.create [data-act=pick-gender][data-id={gender}]'); p.locator(f'.class-card[data-id="{cls}"]').click()
            p.click('form.create button[type=submit]'); p.wait_for_timeout(800)
            s.ev("state.toured=true;save();document.getElementById('modal').hidden=true;const k=document.getElementById('coach');if(k)k.hidden=true;sheetOpen(false)")
            p.wait_for_timeout(1000)
            yield s
