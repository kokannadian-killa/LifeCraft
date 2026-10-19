"""Perf gate: compare a bench run against a baseline.
Run: .venv/bin/python tools/perf/gate.py <run results.json|dir> [--baseline tools/perf/baseline.json]
Fails (exit 1) per spot if walk long-task total > +15%, live GL buffers (walk) > +20%, heap max (walk) > +20%, or time to first 3D streets > +15%.
A spot missing from the run (crash) fails."""
import json, sys
from pathlib import Path
def load(p):
    p = Path(p); return json.loads((p / 'results.json' if p.is_dir() else p).read_text())
a = sys.argv[1:]; base = Path(__file__).parent / 'baseline.json'
if '--baseline' in a: i = a.index('--baseline'); base = a[i + 1]; del a[i:i + 2]
run, bl = load(a[0]), load(base)
RULES = [('walk long-task ms total', lambda s: (s.get('walk') or {}).get('long_task_ms_total'), 0.15),
         ('walk GL buffers', lambda s: ((s.get('walk') or {}).get('gl_live_objects') or {}).get('buf'), 0.20),
         ('walk heap max MB', lambda s: (s.get('walk') or {}).get('heap_mb_max'), 0.20),
         ('first 3D streets s', lambda s: s.get('time_to_first_3d_streets_s'), 0.15)]
rs = {s['spot']: s for s in run['spots']}; bad = 0
print(f"run {run.get('label')} @ {run.get('commit')}  vs  baseline {bl.get('label')} @ {bl.get('commit')}")
for b in bl['spots']:
    r = rs.get(b['spot'])
    for name, f, lim in RULES:
        bv, rv = f(b), f(r) if r else None
        if rv is None: ok, d = False, 'missing/crash'
        elif not bv: ok, d = True, 'no baseline'
        else: ch = rv / bv - 1; ok = ch <= lim; d = f'{bv} -> {rv} ({ch:+.0%}, limit +{lim:.0%})'
        bad += not ok; print(f"{'PASS' if ok else 'FAIL'} {b['spot']:14s} {name:24s} {d}")
print('GATE ' + ('FAIL' if bad else 'PASS')); sys.exit(1 if bad else 0)
