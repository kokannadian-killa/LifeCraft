"""Layout QA: desktop 1440x900 + Pixel 7 landscape. Options, battle, satchel, Sanctum hall. One browser, contexts in sequence."""
import json, sys, time, urllib.parse
sys.path.insert(0, str(__import__('pathlib').Path(__file__).resolve().parents[1] / 'geo-harness'))
from playwright.sync_api import sync_playwright
from harness import serve, fixture_body, cell_of
from pathlib import Path
QA = Path(__file__).resolve().parents[2]
SHOT = QA / 'qa-shots/layout-dl'; SHOT.mkdir(parents=True, exist_ok=True)
LEE = (53.46739, -113.44159)
ONLY = sys.argv[1:]  # optional: desktop / phone-land
out = []
def note(k, **d):
    row = {'what': k, **d}; out.append(row); print(json.dumps(row)[:1800], flush=True)
AUDIT = r"""(sel) => {
  const W = innerWidth, H = innerHeight, root = sel ? document.querySelector(sel) : document.body; if (!root) return {err: 'no ' + sel};
  const vis = (el) => { const cs = getComputedStyle(el); return cs.display !== 'none' && cs.visibility !== 'hidden' && +cs.opacity > 0.05; };
  const nm = (el) => el.tagName.toLowerCase() + (el.id ? '#' + el.id : '') + (typeof el.className === 'string' && el.className ? '.' + el.className.trim().split(/\s+/).slice(0, 2).join('.') : '');
  const off = [], clip = [], tiny = [], overlapBtn = [];
  // scroll containers
  const scrollers = new Set(); root.querySelectorAll('*').forEach((e) => { const cs = getComputedStyle(e); if (/auto|scroll/.test(cs.overflowY + cs.overflowX)) scrollers.add(e); });
  const inScroller = (e) => { for (let p = e.parentElement; p; p = p.parentElement) if (scrollers.has(p)) return p; return null; };
  root.querySelectorAll('*').forEach((el) => {
    if (!vis(el) || el.closest('#side[hidden]')) return; const r = el.getBoundingClientRect(); if (r.width < 2 || r.height < 2) return;
    const sc = inScroller(el);
    if (!sc && (r.right > W + 2 || r.left < -2 || r.bottom > H + 2 || r.top < -2) && r.width < W * 2 && !/canvas/i.test(el.tagName)) off.push(nm(el) + ` [${Math.round(r.left)},${Math.round(r.top)},${Math.round(r.right)},${Math.round(r.bottom)}]`);
    const cs = getComputedStyle(el);
    if ((el.matches('button,a,h1,h2,h3,b,.eyebrow,label,span') ) && el.scrollWidth > el.clientWidth + 2 && /hidden|clip/.test(cs.overflowX) && el.clientWidth > 0) clip.push(nm(el) + ` "${(el.innerText || '').slice(0, 30)}" ${el.scrollWidth}>${el.clientWidth}`);
    if (el.matches('button,[role=button],input,select') && (r.height < 24 || r.width < 24) && (el.innerText || el.value || '').trim()) tiny.push(nm(el) + ` ${Math.round(r.width)}x${Math.round(r.height)} "${(el.innerText || '').slice(0, 20)}"`);
  });
  const bs = [...root.querySelectorAll('button')].filter((b) => vis(b) && b.getBoundingClientRect().width > 2);
  for (let i = 0; i < bs.length; i++) for (let j = i + 1; j < bs.length; j++) { const a = bs[i].getBoundingClientRect(), b = bs[j].getBoundingClientRect();
    if (bs[i].contains(bs[j]) || bs[j].contains(bs[i])) continue;
    const ox = Math.min(a.right, b.right) - Math.max(a.left, b.left), oy = Math.min(a.bottom, b.bottom) - Math.max(a.top, b.top);
    if (ox > 6 && oy > 6) overlapBtn.push(nm(bs[i]) + ' "' + (bs[i].innerText || bs[i].title || '').slice(0, 16) + '" x ' + nm(bs[j]) + ' "' + (bs[j].innerText || bs[j].title || '').slice(0, 16) + `" ${Math.round(ox)}x${Math.round(oy)}`); }
  const docW = document.documentElement.scrollWidth, docH = document.documentElement.scrollHeight;
  const m = document.getElementById('modal'), mc = m && !m.hidden && m.firstElementChild; let modal = null;
  if (mc) { const r = mc.getBoundingClientRect(), cs = getComputedStyle(mc); modal = { cls: nm(mc), box: [r.left, r.top, r.right, r.bottom].map(Math.round), scrollH: mc.scrollHeight, clientH: mc.clientHeight, overflowY: cs.overflowY, mOverflowY: getComputedStyle(m).overflowY, mScrollH: m.scrollHeight, mClientH: m.clientHeight }; }
  return { W, H, docW, docH, off: off.slice(0, 25), nOff: off.length, clip: clip.slice(0, 15), tiny: tiny.slice(0, 15), overlapBtn: overlapBtn.slice(0, 15), modal };
}"""
def run(pw, browser, tag, ctxargs):
    with serve(QA) as port:
        ctx = browser.new_context(**ctxargs, geolocation={'latitude': LEE[0], 'longitude': LEE[1], 'accuracy': 5}, permissions=['geolocation'])
        def osm(route):
            q = urllib.parse.parse_qs(urllib.parse.urlparse(route.request.url).query); S, W, N, E = map(float, q['bbox'][0].split(','))
            body, kind = fixture_body(*cell_of((S+N)/2, (W+E)/2), QA); route.fulfill(status=200, content_type='application/json', body=body or '{"f":[]}')
        ctx.route('**/api/osm*', osm); ctx.route('**/api/interpreter*', lambda r: r.abort())
        p = ctx.new_page(); p.set_default_timeout(30000)
        errs = []; p.on('pageerror', lambda e: errs.append(str(e)[:200]))
        ev = lambda js, a=None: p.evaluate(js, a) if a is not None else p.evaluate(js)
        p.goto(f'http://127.0.0.1:{port}/?dev=1', wait_until='load', timeout=90000); p.wait_for_selector('form.create', state='visible')
        p.wait_for_timeout(800); p.screenshot(path=str(SHOT / f'{tag}-00-create.png')); note(f'{tag}:create', **ev(AUDIT, ''))
        p.fill('form.create input[name=name]', 'Ko L'); p.click('form.create [data-act=pick-gender][data-id=male]'); p.locator('.class-card[data-id="Sorcerer"]').click()
        p.click('form.create button[type=submit]'); p.wait_for_timeout(1000)
        ev("state.toured=true;save();document.getElementById('modal').hidden=true;const k=document.getElementById('coach');if(k)k.hidden=true;HORDE_CONFIG.triggerRange=-1")
        ev("""(ll)=>{geo.gps={lat:ll[0],lng:ll[1],acc:5}; HERE.lat=ll[0]; HERE.lng=ll[1]; geo.pos={lat:ll[0],lng:ll[1]}; world.follow=true; geoKick(); paintWorld()}""", list(LEE))
        p.wait_for_timeout(3000)
        def view(v, name):
            ev(f"(()=>{{location.hash='#{v}'; if(typeof sheetOpen==='function') sheetOpen(true);}})()"); p.wait_for_timeout(1500)
            p.screenshot(path=str(SHOT / f'{tag}-{name}.png')); a = ev(AUDIT, ''); note(f'{tag}:{name}', view=ev('ui.view'), **a)
            # scroll the pane to bottom too
            ev("(()=>{const sc=[...document.querySelectorAll('*')].filter(e=>e.scrollHeight>e.clientHeight+20&&/auto|scroll/.test(getComputedStyle(e).overflowY)); sc.forEach(e=>e.scrollTop=e.scrollHeight)})()")
            p.wait_for_timeout(500); p.screenshot(path=str(SHOT / f'{tag}-{name}-bottom.png'))
        view('sanctum', '01-sanctum')
        view('options', '02-options')
        ev("location.hash='#map'; if(typeof sheetOpen==='function') sheetOpen(false)"); p.wait_for_timeout(1500)
        p.screenshot(path=str(SHOT / f'{tag}-03-map.png')); note(f'{tag}:map', **ev(AUDIT, ''))
        # satchel
        ev("openSatchel()"); p.wait_for_timeout(1200)
        p.screenshot(path=str(SHOT / f'{tag}-04-satchel.png')); note(f'{tag}:satchel', **ev(AUDIT, '#modal'))
        ev("(()=>{const b=document.querySelector('[data-satchel-close]'); if(b) b.click(); else {const m=document.getElementById('modal'); m.hidden=true;}})()"); p.wait_for_timeout(600)
        # battle
        h = ev("(()=>{initHordes();const me=stand();return FIELD.hordes.filter(h=>!state.claims['horde-'+h.id]).map(h=>({id:h.id,d:meters(me,h)})).sort((a,b)=>a.d-b.d)[0]})()")
        ev("(id)=>openBattle(id)", h['id'])
        try: p.wait_for_selector('#modal .lc3d', timeout=90000)
        except Exception as e: note(f'{tag}:battle-wait', err=str(e)[:150])
        p.wait_for_timeout(4000)
        tut = ev("(()=>{const t=document.getElementById('lc-tut');return !!(t&&!t.hidden)})()")
        p.screenshot(path=str(SHOT / f'{tag}-05-battle{"-tut" if tut else ""}.png')); note(f'{tag}:battle-first', tut=tut, **ev(AUDIT, ''))
        if tut:
            for _ in range(8):
                if not ev("(()=>{const t=document.getElementById('lc-tut');if(!t||t.hidden)return false;const b=t.querySelector('[data-tut-skip],[data-tut-next],button.primary,button');if(b)b.click();return true})()"): break
                p.wait_for_timeout(500)
            p.wait_for_timeout(1000)
        p.screenshot(path=str(SHOT / f'{tag}-06-battle.png')); note(f'{tag}:battle', **ev(AUDIT, ''))
        note(f'{tag}:errors', errs=errs[:10]); ctx.close()
with sync_playwright() as pw:
    b = pw.chromium.launch(headless=True, args=['--autoplay-policy=no-user-gesture-required'])
    p7 = dict(pw.devices['Pixel 7']); p7.pop('default_browser_type', None)
    vp = p7['viewport']; land = {**p7, 'viewport': {'width': vp['height'], 'height': vp['width']}}; land.pop('screen', None)
    if not ONLY or 'desktop' in ONLY: run(pw, b, 'desktop', {'viewport': {'width': 1440, 'height': 900}, 'device_scale_factor': 1})
    if not ONLY or 'phone-land' in ONLY: run(pw, b, 'phone-land', land)
    b.close()
json.dump(out, open(SHOT / ('audit-' + ('-'.join(ONLY) or 'all') + '.json'), 'w'), indent=1)
