"""Attribute main-thread long tasks in a CDP trace (Tracing.start JSON) to their biggest child work.
Usage: python3 trace_tasks.py trace.json [--until MS]"""
import json, sys, collections
tr = json.load(open(sys.argv[1])); ev = tr['traceEvents'] if isinstance(tr, dict) else tr
until = float(sys.argv[sys.argv.index('--until') + 1]) if '--until' in sys.argv else 1e12
# renderer main thread of the page
names = {(e['pid'], e['tid']): e['args'].get('name') for e in ev if e.get('ph') == 'M' and e.get('name') == 'thread_name'}
mains = [k for k, v in names.items() if v == 'CrRendererMain']
nav = [e for e in ev if e.get('name') == 'navigationStart' or e.get('name') == 'TracingStartedInBrowser']
t0 = min(e['ts'] for e in ev if e.get('ts')) if not nav else min(e['ts'] for e in nav)
best = None
for k in mains:
    n = sum(1 for e in ev if (e.get('pid'), e.get('tid')) == k and e.get('ph') == 'X' and e.get('name') == 'RunTask' and e.get('dur', 0) > 50000)
    if not best or n > best[1]: best = (k, n)
k = best[0]
X = sorted([e for e in ev if (e.get('pid'), e.get('tid')) == k and e.get('ph') == 'X'], key=lambda e: (e['ts'], -e.get('dur', 0)))
tasks = [e for e in X if e['name'] == 'RunTask' and e.get('dur', 0) > 50000 and (e['ts'] - t0) / 1000 < until]
agg = collections.Counter(); cnt = collections.Counter(); total = 0
def label(e):
    a = e.get('args', {}).get('data', {}) or {}
    if e['name'] in ('FunctionCall', 'EvaluateScript', 'v8.compile', 'v8.compileModule', 'v8.evaluateModule'): 
        u = (a.get('url') or a.get('fileName') or '').split('/')[-1].split('?')[0]; return f"{e['name']} {u}:{a.get('lineNumber', '')} {a.get('functionName', '')}"
    if e['name'] == 'TimerFire': return 'TimerFire'
    if e['name'] == 'FireAnimationFrame': return 'rAF'
    return e['name']
import bisect
starts = [e['ts'] for e in X]
for t in tasks:
    end = t['ts'] + t['dur']; i = bisect.bisect_left(starts, t['ts'])
    kids = collections.Counter()
    while i < len(X) and X[i]['ts'] < end:
        e = X[i]; i += 1
        if e is t: continue
        if e['name'] in ('FunctionCall', 'EvaluateScript', 'v8.compileModule', 'v8.evaluateModule', 'MajorGC', 'MinorGC', 'V8.GC_MARK_COMPACTOR', 'Decode Image', 'ImageDecodeTask', 'ParseHTML', 'Layout', 'UpdateLayoutTree', 'Paint', 'PrePaint', 'Layerize', 'v8.compile', 'XHRReadyStateChange', 'ParseAuthorStyleSheet', 'HitTest', 'Commit', 'RasterTask'):
            kids[label(e)] += e.get('dur', 0)
    top = kids.most_common(1)[0][0] if kids else 'other'
    agg[top] += t['dur']; cnt[top] += 1; total += t['dur']
print(f'long tasks: {len(tasks)}, total {total/1000:.0f} ms (main thread {k})')
for lab, d in agg.most_common(25): print(f'{d/1000:8.0f} ms  {cnt[lab]:3d}x  {lab}')
# self-time by function across all long tasks (FunctionCall granularity)
