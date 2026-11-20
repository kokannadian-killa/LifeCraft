"""Guarded runner for a web root's tests-e2e-map.py (test-side fix for the box-OOM "Target crashed").
1) Preflight: waits (up to --wait s, default 1800) until MemAvailable >= --min-gb (default 4) and 1-min load < --max-load (default nproc*2).
2) Runs the suite as a child (python http.server on a free port, LC_URL set) and samples its own process tree every 2 s:
   RSS split into anon / shmem per process type (renderer, gpu-process, browser) -> tools/diag/e2e_guard-<out>.jsonl.
3) If it fails with "Target crashed", reads dmesg for "Out of memory: Killed process <pid>" where pid is in its own tree:
   classifies OOM-KILLED (dmesg names our pid), OOM-LIKELY (MemAvailable fell under 1.2 GB during the run; dmesg ring may have rotated) vs CRASH, and retries once after the preflight if it was OOM.
Run: .venv/bin/python tools/diag/e2e_guard.py <web_root> [--out name] [--min-gb 4] [--retries 1]"""
import json, os, re, socket, subprocess, sys, time
from pathlib import Path
XA = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []; a = sys.argv[1:sys.argv.index('--')] if '--' in sys.argv else sys.argv[1:]; web = Path(a[0]).resolve(); opt = lambda k, d: a[a.index(k) + 1] if k in a else d
name = opt('--out', 'run'); MIN = float(opt('--min-gb', 4)); MAXL = float(opt('--max-load', os.cpu_count() * 2)); WAIT = int(opt('--wait', 1800)); RET = int(opt('--retries', 1)); SUITE = opt('--suite', 'tests-e2e-map.py'); EXT = opt('--url', '')  # --url https://dev3.lifecraft.world/ : test a deployed host instead of serving <web_root>  # Map Bot: any suite / probe script (+ args after --), same guard
PY = next((str(q) for q in (Path(__file__).resolve().parents[2] / '.venv/bin/python', Path(__file__).resolve().parents[3] / '.venv/bin/python') if q.exists()), sys.executable); LOG = Path(__file__).parent / f'e2e_guard-{name}.jsonl'; LOG.write_text('')
def log(**k): k['t'] = time.strftime('%H:%M:%S'); LOG.open('a').write(json.dumps(k) + '\n'); print(json.dumps(k)[:240], flush=True)
def avail_gb(): return int(re.search(r'MemAvailable:\s+(\d+)', open('/proc/meminfo').read()).group(1)) / 2**20
def load1(): return float(open('/proc/loadavg').read().split()[0])
def tree(root):
    kids = {}
    for p in os.listdir('/proc'):
        if p.isdigit():
            try: kids.setdefault(int(open(f'/proc/{p}/stat').read().rsplit(')', 1)[1].split()[1]), []).append(int(p))
            except Exception: pass
    out, st = [], [root]
    while st: q = st.pop(); out.append(q); st += kids.get(q, [])
    return out
def mem(pids):
    agg = {}
    for p in pids:
        try:
            s = open(f'/proc/{p}/status').read(); cmd = open(f'/proc/{p}/cmdline', 'rb').read()
            kind = 'gpu' if b'--type=gpu-process' in cmd else 'renderer' if b'--type=renderer' in cmd else 'chrome' if b'chrome' in cmd else 'other'
            an = int(re.search(r'RssAnon:\s+(\d+)', s).group(1)); sh = int(re.search(r'RssShmem:\s+(\d+)', s).group(1))
            d = agg.setdefault(kind, [0, 0, 0]); d[0] += an // 1024; d[1] += sh // 1024; d[2] += 1
        except Exception: pass
    return agg
def preflight():
    t = 0
    while t < WAIT and (avail_gb() < MIN or load1() > MAXL): time.sleep(20); t += 20
    log(ev='preflight', waited_s=t, avail_gb=round(avail_gb(), 1), load=load1(), ok=t < WAIT)
def run(attempt):
    sk = socket.socket(); sk.bind(('', 0)); port = sk.getsockname()[1]; sk.close()
    url = EXT.rstrip('/') + '/' if EXT else f'http://localhost:{port}/'
    srv = subprocess.Popen(['sleep', '1d'] if EXT else [sys.executable, '-m', 'http.server', str(port)], cwd=web, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL); time.sleep(0 if EXT else 1)
    outp = Path(f'/tmp/e2e_guard-{name}-{attempt}.log'); f = outp.open('w')
    pr = subprocess.Popen([PY, SUITE, *XA], cwd=web, env={**os.environ, 'LC_URL': url, 'BASE_URL': url.rstrip('/'), 'BASE': url.rstrip('/')}, stdout=f, stderr=subprocess.STDOUT)
    seen, peak, low = set(), {'total': 0}, 99.0
    while pr.poll() is None:
        pids = tree(pr.pid); seen.update(pids); m = mem(pids); tot = sum(v[0] + v[1] for v in m.values())
        low = min(low, avail_gb())
        if tot > peak['total']: peak = {'total': tot, **{k: v[:2] for k, v in m.items()}}
        log(ev='mem', attempt=attempt, total_mb=tot, avail_gb=round(avail_gb(), 1), load=load1(), **{k: {'anon': v[0], 'shmem': v[1], 'n': v[2]} for k, v in m.items()})
        time.sleep(2)
    srv.kill(); f.close(); txt = outp.read_text()
    passed, failed = len(re.findall(r'^PASS', txt, re.M)), len(re.findall(r'^FAIL', txt, re.M))
    crashed = 'Target crashed' in txt or 'Page crashed' in txt
    try: dm = subprocess.run(['dmesg'], capture_output=True, text=True, timeout=10).stdout
    except Exception: dm = ''
    oom = [int(x) for x in re.findall(r'Out of memory: Killed process (\d+)', dm) if int(x) in seen]
    verdict = 'PASS' if pr.returncode == 0 else 'OOM-KILLED' if crashed and oom else 'OOM-LIKELY' if crashed and low < 1.2 else 'CRASH' if crashed else 'FAIL'
    log(ev='result', attempt=attempt, verdict=verdict, rc=pr.returncode, passed=passed, failed=failed, oom_killed_pids=oom, min_avail_gb=round(low, 1), peak_mb=peak, log=str(outp),
        last=[l for l in txt.splitlines() if l.strip()][-1:])
    return verdict
v = None
for i in range(RET + 1):
    preflight(); v = run(i)
    if v not in ('OOM-KILLED', 'OOM-LIKELY'): break
log(ev='final', verdict=v); sys.exit(0 if v == 'PASS' else 1)
