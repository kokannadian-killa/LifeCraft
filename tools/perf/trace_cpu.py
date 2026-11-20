"""Self/total JS time by function from a CDP trace recorded with 'disabled-by-default-v8.cpu_profiler' (r10).
Usage: python3 trace_cpu.py trace.json [--since MS] [--until MS] [--top N]   (MS = ms after the first navigation/trace event)"""
import json, sys, collections
tr = json.load(open(sys.argv[1])); ev = tr['traceEvents'] if isinstance(tr, dict) else tr
until = float(sys.argv[sys.argv.index('--until') + 1]) if '--until' in sys.argv else 1e12
since = float(sys.argv[sys.argv.index('--since') + 1]) if '--since' in sys.argv else -1e12
top = int(sys.argv[sys.argv.index('--top') + 1]) if '--top' in sys.argv else 30
nav = [e['ts'] for e in ev if e.get('name') in ('navigationStart', 'TracingStartedInBrowser') and e.get('ts')]
t0 = min(nav) if nav else min(e['ts'] for e in ev if e.get('ts'))
nodes, selfus, parent = {}, collections.Counter(), {}
prof = {}
for e in ev:
    if e.get('name') == 'Profile': prof[(e['pid'], e.get('id'))] = e['args']['data'].get('startTime', e['ts'])
samples = []  # (ts, node)
last = {}
for e in ev:
    if e.get('name') != 'ProfileChunk': continue
    key = (e['pid'], e.get('id')); d = e['args']['data']; cp = d.get('cpuProfile', {})
    for n in cp.get('nodes', []) or []:
        cf = n['callFrame']; nodes[(key, n['id'])] = (cf.get('functionName') or '(anon)', cf.get('url', '').split('/')[-1].split('?')[0], cf.get('lineNumber', -1) + 1)
        if 'parent' in n: parent[(key, n['id'])] = (key, n['parent'])
    t = last.get(key, prof.get(key, e['ts']))
    for sid, dt in zip(cp.get('samples', []) or [], d.get('timeDeltas', []) or []):
        t += dt; samples.append((t, (key, sid)))
    last[key] = t
samples.sort(); tot = collections.Counter(); byfile = collections.Counter()
for i in range(len(samples) - 1):
    ts, nk = samples[i]; dt = min(samples[i + 1][0] - ts, 5000)
    if (ts - t0) / 1000 > until: break
    if (ts - t0) / 1000 < since: continue
    f = nodes.get(nk, ('?', '', 0))
    if f[0] in ('(idle)', '(program)', '(garbage collector)', '(root)'): selfus[f[0]] += dt; continue
    selfus[f] += dt; byfile[f[1] or '(native)'] += dt
    seen = set(); k = nk
    while k in nodes and k not in seen:
        seen.add(k); g = nodes[k]
        if g[0] not in ('(root)',) and g not in seen: tot[g] += dt
        k = parent.get(k)
print(f'samples {len(samples)}  until {until if until < 1e11 else "end"} ms')
print('--- self ms by file'); [print(f'{v/1000:9.0f}  {k}') for k, v in byfile.most_common(15)]
print('--- self ms by function'); [print(f'{v/1000:9.0f}  {k}') for k, v in selfus.most_common(top)]
print('--- total (inclusive) ms by function'); [print(f'{v/1000:9.0f}  {k}') for k, v in tot.most_common(top)]
