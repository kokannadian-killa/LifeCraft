"""QA driver for dev3.lifecraft.world: one headless Chromium, Pixel 7, GPS at lee_ridge, persistent profile.
Each step script: with Session('stepname') as s: ...  -> appends events to results.jsonl, screenshots as JPEG."""
import json, os, time, sys
from pathlib import Path
from playwright.sync_api import sync_playwright
BASE = os.environ.get('LC_URL', 'https://dev3.lifecraft.world/')
QA = Path(__file__).resolve().parents[2]
SHOTS = QA / 'qa-shots/dev3-b9833716'; SHOTS.mkdir(parents=True, exist_ok=True)
OUT = Path(__file__).parent / 'results.jsonl'
LAT, LNG = 53.46739, -113.44159
PROFILE = os.environ.get('LC_PROFILE', '/tmp/dev3-qa-profile')

def log(rec):
    rec['t'] = time.strftime('%H:%M:%S')
    with open(OUT, 'a') as f: f.write(json.dumps(rec) + '\n')
    print(json.dumps(rec)[:400], flush=True)

class Session:
    def __init__(self, step, profile=PROFILE, fresh=False):
        self.step, self.profile, self.fresh = step, profile, fresh
    def __enter__(self):
        if self.fresh: os.system(f'rm -rf {self.profile}')
        self.pw = sync_playwright().start()
        dev = dict(self.pw.devices['Pixel 7']); dev.pop('default_browser_type', None)
        self.ctx = self.pw.chromium.launch_persistent_context(self.profile, headless=True, **dev,
            geolocation={'latitude': LAT, 'longitude': LNG, 'accuracy': 5}, permissions=['geolocation'],
            args=['--autoplay-policy=no-user-gesture-required'])
        self.ctx.add_init_script("window.__qaLT=[];try{new PerformanceObserver(l=>{for(const e of l.getEntries())__qaLT.push([Math.round(e.startTime),Math.round(e.duration)])}).observe({type:'longtask',buffered:true})}catch(e){}")
        self.page = self.ctx.pages[0] if self.ctx.pages else self.ctx.new_page()
        self.page.set_default_timeout(30000)
        self.cons, self.fails = [], []
        p = self.page
        p.on('console', lambda m: m.type in ('error', 'warning') and self._ev('console', level=m.type, text=m.text[:500], loc=str(m.location.get('url', ''))[-80:]))
        p.on('pageerror', lambda e: self._ev('pageerror', text=str(e)[:800]))
        p.on('requestfailed', lambda r: self._ev('reqfail', url=r.url[:200], err=(r.failure or '')[:120]))
        p.on('response', lambda r: r.status >= 400 and self._ev('http', status=r.status, url=r.url[:200]))
        self.t0 = time.time(); return self
    def _ev(self, kind, **kw):
        log({'step': self.step, 'kind': kind, **kw})
    def mark(self, what, **kw):
        log({'step': self.step, 'kind': 'mark', 'what': what, 'sec': round(time.time() - self.t0, 2), **kw})
    def timed(self, what, fn):
        t = time.time(); r = None; err = None
        try: r = fn()
        except Exception as e: err = str(e)[:300]
        log({'step': self.step, 'kind': 'timing', 'what': what, 'ms': int((time.time() - t) * 1000), **({'err': err} if err else {})}); return r
    def shot(self, name, full=False):
        path = SHOTS / f'{name}.jpg'
        try: self.page.screenshot(path=str(path), type='jpeg', quality=60, scale='css', full_page=full, timeout=20000)
        except Exception as e: self._ev('shotfail', name=name, err=str(e)[:200]); return None
        self.mark('shot', path=str(path.relative_to(QA))); return str(path.relative_to(QA))
    def ev(self, js, arg=None):
        return self.page.evaluate(js, arg) if arg is not None else self.page.evaluate(js)
    def broken_images(self):
        return self.ev("""[...document.images].filter(i=>i.complete&&i.naturalWidth===0&&i.src&&!i.src.startsWith('data:')).map(i=>i.src.slice(-120)).concat([...document.querySelectorAll('img.art-missing')].map(i=>'art-missing:'+(i.alt||i.className)))""")
    def overflow(self):
        return self.ev("""(()=>{const W=innerWidth,out=[];document.querySelectorAll('body *').forEach(el=>{const cs=getComputedStyle(el);if(cs.display==='none'||cs.visibility==='hidden'||cs.position==='fixed'&&el.id==='world')return;const r=el.getBoundingClientRect();if(r.width>0&&r.height>0&&(r.right>W+2||r.left<-2)&&r.width<W*3){const tag=el.tagName.toLowerCase()+(el.id?'#'+el.id:'')+(el.className&&typeof el.className==='string'?'.'+el.className.split(' ').slice(0,2).join('.'):'');out.push(tag+' ['+Math.round(r.left)+','+Math.round(r.right)+']')}});return {W,docW:document.documentElement.scrollWidth,items:out.slice(0,15)}})()""")
    def lt(self, since=0):
        return self.ev("(s)=>{const a=__qaLT.filter(x=>x[0]>=s);return {n:a.length,total:a.reduce((t,x)=>t+x[1],0),max:a.reduce((m,x)=>Math.max(m,x[1]),0),now:Math.round(performance.now())}}", since)
    def fps(self, ms=3000):
        return self.ev("(ms)=>new Promise(r=>{let n=0;const t=performance.now();const f=()=>{n++;if(performance.now()-t<ms)requestAnimationFrame(f);else r(Math.round(n*10000/(performance.now()-t))/10)};requestAnimationFrame(f)})", ms)
    def __exit__(self, *a):
        self.mark('end', exc=str(a[1])[:300] if a[1] else None)
        try: self.ctx.close()
        except Exception: pass
        self.pw.stop(); return False
