"""Map Bot quest-guide audit probe + test (r10). Phone (390x844, 4x CPU throttle) and desktop at Lee Ridge Rd NW.
Measures the existing questguide.js costs (road graph build, A* route per quest, per-frame paint) and checks the
map-side cue layer (questcues.js): every active quest gets a cue by what it asks (meet / trek / vigil / craft / bond / hunt),
a cue badge with live distance on its beacon and edge arrow, readable label size on phone.
Run: python3 tools/diag/e2e_guard.py . --suite tools/perf/questguide_probe.py -- [shots_dir]
PASS/FAIL lines + one JSON 'METRICS' line."""
import os, sys, json, re, time, urllib.parse
from playwright.sync_api import sync_playwright
URL = os.environ.get('LC_URL', 'http://localhost:8775/')
SHOTS = sys.argv[1] if len(sys.argv) > 1 else ''
FIXDIR = next((d for d in ['fixtures', '../fixtures', '/workspace/lifecraft/fixtures'] if os.path.isfile(f'{d}/overpass-leeridge.json')), None)
FIX = json.load(open(f'{FIXDIR}/overpass-leeridge.json')) if FIXDIR else None
HERE = {'latitude': 53.46739, 'longitude': -113.44159}
FAIL, ERR, M = [], [], {}
def ok(name, cond, extra=''):
    print(('PASS ' if cond else 'FAIL ') + name + (f'  [{extra}]' if not cond and extra != '' else ''), flush=True)
    if not cond: FAIL.append(name)
def realm_route(r):
    if not FIX: return r.abort()
    body = urllib.parse.unquote_plus(r.request.post_data or '')
    m = re.search(r'\(([-\d.]+),([-\d.]+),([-\d.]+),([-\d.]+)\)', body)
    if not m: return r.fulfill(status=200, content_type='application/json', body='{"elements":[]}')
    s, w, n, e = map(float, m.groups())
    def inside(el):
        g = [q for q in (el.get('geometry') or [{'lat': el.get('lat'), 'lon': el.get('lon')}]) if q and q.get('lat') is not None]
        if not g: return False
        la = sum(q['lat'] for q in g) / len(g); lo = sum(q['lon'] for q in g) / len(g)
        return s <= la < n and w <= lo < e
    r.fulfill(status=200, content_type='application/json', body=json.dumps({'elements': [el for el in FIX['elements'] if inside(el)]}))
QUESTS = """(()=>{ const mk=(id,pillar,type,title,x)=>Object.assign({id,pillar,type,title,text:'t',xp:20,coins:5,status:'active'},x||{});
  state.quests = state.quests.filter(q=>q.status!=='active');
  state.quests.unshift(
    mk('q-trek','Body','Daily','Walk the river path'),
    mk('q-vigil','Mind','Weekly','Read two chapters'),
    mk('q-craft','Skills','Personal','Sketch a doorway'),
    mk('q-bond','Connect','Main','Call an old friend'),
    mk('npc-sera-1','Connect','Personal','Name one kindness you saw',{from:NPCS[0].name}),
    mk('sq-story','Skills','Main','The Road Out of Ashford',{from:'The Road Out of Ashford · Warden',story:{ch:'c1',stage:0,i:0}}),
    mk('horde-probe','Body','Personal','Hold the Ghoul pack'));
  save(); render(); return state.quests.filter(q=>q.status==='active').map(q=>q.id) })()"""
def boot(pg):
    pg.goto(URL); pg.wait_for_timeout(500)
    pg.fill('form.create input[name=name]', 'Ko'); pg.click('.class-card[data-id=Sorcerer]', force=True)
    pg.click('form.create button[type=submit]', force=True); pg.wait_for_timeout(400)
    pg.evaluate("state.toured=true;save();document.getElementById('modal').hidden=true;const k=document.getElementById('coach');if(k)k.hidden=true;sheetOpen(false)")
    pg.evaluate("if (typeof HORDE_CONFIG !== 'undefined') HORDE_CONFIG.triggerRange = -1")
SETTLE_TOL, SETTLE_FRAMES, SETTLE_MS = 3.0, 3, 15000  # r15: degrees, consecutive 100 ms samples, timeout
def face(pg, qid):
    """Track the quest, turn the camera to it, and wait for the turn to settle (bearing within SETTLE_TOL of the wanted
    bearing (app.js: -chaseHeading()) and not moving, for SETTLE_FRAMES samples 100 ms apart, SETTLE_MS timeout) before anything reads beacon / label visibility.
    r10-r14 waited a fixed 2.2 s: under load the camera was still ~20 deg short and the beacon an edge arrow (61/0)."""
    pg.evaluate(f"LCQuestGuide.track('{qid}'); geo.manualBearing = bearingTo(stand(), state.quests.find(q=>q.id==='{qid}').spot); geoKick()")
    st = pg.evaluate("""async ([tol, need, limit]) => { const t0 = performance.now(), want = () => -(typeof chaseHeading === 'function' ? chaseHeading() : geo.manualBearing), off = () => Math.abs((((want() - geo.bearing) % 360) + 540) % 360 - 180); // app.js: wantBearing = -chaseHeading() in third person
      let n = 0, frames = 0, last = null;
      while (performance.now() - t0 < limit) { await new Promise((r) => setTimeout(r, 100)); frames++; // samples (the swiftshader render loop can be ~1 fps)
        const d = off(), still = last == null || Math.abs(geo.bearing - last) < 0.5; last = geo.bearing;
        if (d <= tol && still) { if (++n >= need) return { ok: true, ms: Math.round(performance.now() - t0), off: +d.toFixed(2), frames }; } else n = 0; }
      return { ok: false, ms: Math.round(performance.now() - t0), off: +off().toFixed(2), frames, bearing: +geo.bearing.toFixed(1), want: +want().toFixed(1) }; }""", [SETTLE_TOL, SETTLE_FRAMES, SETTLE_MS])
    pg.evaluate("applyCamera(); if (window.LCQuestGuide) LCQuestGuide.frame(true)")
    if st.get('ok'):
        try:
            pg.wait_for_function(
                f"(()=>{{const b=LCQuestGuide._ && LCQuestGuide._.beacons.get('{qid}'); return !!(b && b.beacon && b.beacon.style.display!=='none');}})()",
                timeout=4000, polling=200)
        except Exception:
            pass
    pg.wait_for_timeout(200)
    return st
def run(b, tag, vp, mobile, throttle):
    c = b.new_context(viewport=vp, is_mobile=mobile, has_touch=mobile, geolocation=HERE, permissions=['geolocation'])
    c.route('**/api/interpreter', realm_route); c.route('**/api/osm*', lambda r: r.abort())
    pg = c.new_page(); pg.on('pageerror', lambda e: ERR.append(f'{tag}: {e}'))
    boot(pg); ids = pg.evaluate(QUESTS); pg.wait_for_timeout(1200)
    pg.evaluate("setZoom(18)")
    try: pg.wait_for_function("geo.third", timeout=30000, polling=200)
    except Exception: ok(f'{tag}: third person reached', False)
    try: pg.wait_for_function("LCQuestGuide.graph().nodes.length > 50", timeout=40000, polling=500)
    except Exception: ok(f'{tag}: streets loaded', False)
    pg.wait_for_timeout(1500)
    if throttle:
        cdp = c.new_cdp_session(pg); cdp.send('Emulation.setCPUThrottlingRate', {'rate': 4})
    m = pg.evaluate("""(()=>{ const G=LCQuestGuide, Q=G._, me=stand(), act=G.active(), out={};
      Q.graph=null; Q.graphKey=''; let t=performance.now(); const g=G.graph(); out.graph_ms=+(performance.now()-t).toFixed(1); out.nodes=g.nodes.length;
      out.route_ms={}; for (const q of act) { t=performance.now(); const r=G.route({lat:me.lat,lng:me.lng}, q.spot); out.route_ms[q.id]=[+(performance.now()-t).toFixed(1), r.pts.length, r.roads, Math.round(meters(me,q.spot))]; }
      t=performance.now(); for (let i=0;i<20;i++) G.frame(false); out.frame_ms=+((performance.now()-t)/20).toFixed(2);
      t=performance.now(); for (let i=0;i<5;i++) G.frame(true); out.frame_force_ms=+((performance.now()-t)/5).toFixed(2);
      const C=window.LCQuestCues; if (C) { t=performance.now(); for (let i=0;i<20;i++) C.paint(); out.cues_ms=+((performance.now()-t)/20).toFixed(3); }
      out.calls = window.__lcGLStats ? __lcGLStats().calls : null; return out })()""")
    if throttle: cdp.send('Emulation.setCPUThrottlingRate', {'rate': 1})
    M[tag] = m; print(f'METRICS {tag} ' + json.dumps(m), flush=True)
    # ---- cue checks (questcues.js) ----
    has = pg.evaluate("!!window.LCQuestCues")
    ok(f'{tag}: map-side cue layer loaded', has)
    if has:
        cues = pg.evaluate("Object.fromEntries(LCQuestGuide.active().map(q=>[q.id, LCQuestCues.cueOf(q).kind]))")
        want = {'q-trek': 'trek', 'q-vigil': 'vigil', 'q-craft': 'craft', 'q-bond': 'bond', 'npc-sera-1': 'meet', 'sq-story': 'meet', 'horde-probe': 'hunt'}
        ok(f'{tag}: each quest gets the cue for what it asks', cues == want, cues)
        if tag == 'desktop':
            nav = pg.evaluate("""(()=>{ const n=document.querySelector('#side .nav'); if(!n) return {ok:false,why:'missing'};
              const r=n.getBoundingClientRect(), cs=getComputedStyle(n), buttons=n.querySelectorAll('button').length;
              return {ok: r.width>40 && r.height>80 && cs.visibility!=='hidden' && cs.display!=='none' && cs.opacity!=='0' && buttons>=8, width:r.width, height:r.height, buttons, vis:cs.visibility, display:cs.display};})()""")
            ok('desktop: left nav is visible', bool(nav and nav.get('ok')), nav)
        for qid in ids:
            settle = face(pg, qid); M.setdefault('settle', {}).setdefault(tag, {})[qid] = settle
            st = pg.evaluate(f"""(()=>{{const b=LCQuestGuide._.beacons.get('{qid}'); if(!b) return null; const vis=b.beacon.style.display!=='none';
              const el = vis ? b.beacon : b.edge, badge = el.querySelector(vis ? '.qc-badge' : '.qc-g'), em = el.querySelector('em');
              const k = vis ? +(/scale\\(([\\d.]+)\\)/.exec(b.beacon.style.transform)||[0,1])[1] : 1, qs = vis ? parseFloat(b.beacon.style.getPropertyValue('--qcs') || 1) : 1;
              const fs = badge ? parseFloat(getComputedStyle(badge).fontSize) * k * qs : 0;
              const sr = vis ? b.beacon.querySelector('small').getBoundingClientRect() : null, wr = document.getElementById('world').getBoundingClientRect();
              function area(a, el){{ if(!a||!el||el.hidden) return 0; const r=el.getBoundingClientRect(); const x=Math.max(0,Math.min(a.right,r.right)-Math.max(a.left,r.left)), y=Math.max(0,Math.min(a.bottom,r.bottom)-Math.max(a.top,r.top)); return x*y; }} return {{vis, on: b.beacon.classList.contains('on'), cue: el.dataset.cue, badge: badge && badge.textContent, dist: em && em.textContent, fs: +fs.toFixed(1), inside: !sr || (sr.left >= wr.left - 1 && sr.right <= wr.right + 1), overlapTracker: area(sr, document.querySelector('.qg-tracker')), overlapMini: area(sr, document.querySelector('.qg-mini'))}}}})()""")
            ok(f'{tag}: {qid} beacon/arrow carries its cue + distance', bool(st and st['cue'] == want[qid] and st['badge'] and st['dist']), st)
            if not settle.get('ok'):  # r15: a camera that never settles is a failure with its reason, not a silent skip
                print(f'DIAG {tag}: {qid} camera did not settle within {SETTLE_TOL} deg in {SETTLE_MS} ms ' + json.dumps(settle), flush=True)
                ok(f'{tag}: {qid} camera settles on the target before the label checks', False, settle)
            elif st and not st['vis']:
                ok(f'{tag}: {qid} beacon on screen once the camera has settled', False, settle)
            if st and not st['vis']:  # r13: say why the label checks below are not emitted (Lily saw phone q-bond vis=false)
                d = pg.evaluate(f"""(()=>{{const q=state.quests.find(q=>q.id==='{qid}'), b=LCQuestGuide._.beacons.get('{qid}');
                  return {{bearing:+geo.bearing.toFixed(1), want:+(geo.manualBearing??NaN).toFixed(1), pitch:geo.pitch, zoom:typeof map!=='undefined'&&map.zoom||null,
                    dist:Math.round(meters(stand(),q.spot)), edge:b&&b.edge.style.transform, H:innerHeight}}}})()""")
                print(f'DIAG {tag}: {qid} beacon hidden, edge arrow shown; 2-3 label checks skipped ' + json.dumps(d), flush=True)
            if st and st['vis']:
                ok(f'{tag}: {qid} cue text readable (>= 10 px on screen)', st['fs'] >= 10, st); ok(f'{tag}: {qid} label not cut by the screen edge', st['inside'], st)
                if st.get('on'):
                    ok(f'{tag}: {qid} label not under the tracker or minimap', st.get('overlapTracker', 0) < 80 and st.get('overlapMini', 0) < 80, st)
            if SHOTS and (any(f.startswith(f'{tag}: {qid} ') for f in FAIL) or os.environ.get('LC_QG_SHOTS') == 'all'):  # r15: shots only on failure (disk)
                os.makedirs(SHOTS, exist_ok=True); pg.screenshot(path=os.path.join(SHOTS, f'{tag}-{want.get(qid, qid)}.png'))
        print(f'SETTLE {tag} ' + json.dumps(M.get('settle', {}).get(tag, {})), flush=True)
        ok(f'{tag}: draw calls within the 60 cap', (pg.evaluate("window.__lcGLStats ? __lcGLStats().calls : 0") or 0) <= 60)
    c.close()
if __name__ == "__main__":
    with sync_playwright() as p:
        b = p.chromium.launch(args=['--renderer-process-limit=1', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--disable-gpu-compositing'])
        run(b, 'phone', {'width': 390, 'height': 844}, True, True)
        run(b, 'desktop', {'width': 1440, 'height': 900}, False, False)
        b.close()
    ok('no page errors', not ERR, ERR[:3])
    print('METRICS ' + json.dumps(M))
    sys.exit(1 if FAIL else 0)
