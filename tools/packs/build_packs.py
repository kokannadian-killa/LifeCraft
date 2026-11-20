#!/usr/bin/env python3
"""ArtBot v72: sprite request packs (Lily's atlas-packing item).

A cold load fetched ~1,250-2,300 small sprite files (each building / prop / tree = 1 root frames.json + 4 view
frames.json + 12 atlases). This bundles, per sprite definition and tier, the exact files sprites25d.js loads into one
.bin pack (the original bytes concatenated, nothing re-encoded) plus an index, assets/sprites/packs.json. The loader
fetches one pack and slices each member back out (JSON parsed as before, images decoded from a Blob of the original
webp bytes), so every texture is byte-for-byte the same image as before: same size, UVs, mips, filtering.

  python3 tools/packs/build_packs.py            # (re)build assets/sprites/_packs/ + packs.json (deterministic)
  python3 tools/packs/build_packs.py --check    # exit 1 if packs.json / any pack is missing or stale vs the sources

Grouping: one pack per (definition, tier) for categories whose views load eagerly (buildings, props, trees, chests,
fx, ravens); per (definition, tier, view) for the lazy-view categories (haunts, haunts_ab2, npcs: 34 / side / back
load on first turn), with the root frames.json in the front pack. The root frames.json (+ info.json) sits in both tier
packs. Pack names carry a content hash, so a cached old packs.json can never slice a newer pack.
v73 adds player (per definition: the avatar's one pack replaces its frames.json -> views -> atlases chain) and hordes
(lazy views: per view), plus DIRECT call-site packs. Not packed: the DOM hero's player views/<v>/sprite.webp|png and the
Sanctum hall npc thumbs (app.js <img>, painted before the sprite module exists) and fx/area_banner (CSS image-set).
Re-run after any sprite change in a packed category (the --check mode / tests-packs.py catch a stale index).
Rollback: delete assets/sprites/packs.json (or ?packs=0 / localStorage lc.packs=0): the loader goes back to the files."""
import hashlib, json, os, posixpath, re, sys
from pathlib import Path

WEB = Path(__file__).resolve().parents[2]
SPR = 'assets/sprites/'
OUTDIR = SPR + '_packs/'
INDEX = SPR + 'packs.json'
CATS = ['buildings', 'props', 'trees', 'chests', 'fx', 'ravens', 'haunts', 'haunts_ab2', 'npcs', 'player', 'hordes']  # v73: + player, hordes
# v73: files other modules load straight from a sprite folder, outside loadBillboard, bundled per call site (tier 'any',
# group id 'g' = what the caller passes to sprites25d.js packText / packTexture). Paths relative to assets/sprites/.
DIRECT = {
    'loot_beam': ['fx/loot_beam/frames.json', 'fx/loot_beam/beam.webp', 'fx/loot_beam/glint_band.webp', 'fx/loot_beam/glint_strip.webp'],  # worldfx.js beamArt
    'juice': ['fx/loot_pop/atlas_albedo.webp', 'ravens/raven_circle/atlas_albedo.webp'],  # juice3d.js art()
}
PHONE_CATS = {'player', 'npcs'}  # = sprites25d.js PHONE_CATS
LAZY = {'hordes', 'npcs', 'haunts', 'haunts_ab2', 'creatures', 'lords', 'stalkers'}  # = sprites25d.js LAZY_VIEW_CATS
FORMAT = 'lc-packs-1'

def norm(p): return posixpath.normpath(p.replace('/./', '/')).lstrip('./') if p else p
def exists(rel): return (WEB / rel).is_file()
def load(rel):
    try: return json.loads((WEB / rel).read_text())
    except Exception: return None
def absu(d, f):  # sprites25d.js absU + the Artbot2 repeated-view-dir fix in sheet()
    if not f: return None
    f = re.sub(r'(views/[^/]+/)\1+', r'\1', f)
    if re.match(r'^(data:|blob:|/|https?:)', f): return None  # never packed
    return norm(f if f.startswith('assets/') else d + f)
def sheet_files(d, meta):
    m = (meta or {}).get('maps') or {}
    return [u for u in (absu(d, m.get(k)) for k in ('albedo', 'normal', 'emissive')) if u and exists(u)]
def view_files(vd, phone):  # sprites25d.js viewSheet: <vd>phone/frames.json (+ its maps) else <vd>frames.json
    base = vd + 'phone/' if phone else vd; fj = base + 'frames.json'
    meta = load(fj) if exists(fj) else None
    if not meta or not meta.get('cell'): return None
    return [norm(fj)] + sheet_files(base, meta)

def nn_phone(d):  # sprites25d.js NN_PHONE (r10 list of single-sheet defs with undeclared phone/ atlases)
    m = re.search(r'const NN_PHONE = new Set\(\((.*?)\)\.split', (WEB / 'sprites25d.js').read_text(), re.S)
    return d[len(SPR):].rstrip('/') in (set(''.join(re.findall(r'"([^"]*)"', m.group(1))).split()) if m else set())
def has_phone(e, root, d):  # sprites25d.js hasPhone: phones ask for phone/ only where it is declared
    return bool(e.get('phone') or e.get('phone_kb') or e.get('category') in PHONE_CATS or (root or {}).get('phone') or nn_phone(d))

def groups_for(key, e):
    """[(group_id, tier, [files])] for one manifest entry, mirroring loadBillboard's requests."""
    d = e['dir'] if e['dir'].startswith('assets/') else SPR + e['dir']
    if not d.endswith('/'): d += '/'
    fr = e.get('frames', 'frames.json')
    if fr != 'frames.json': return []  # directions.json defs: not packed
    root = load(d + 'frames.json')
    if not root or not root.get('cell'): return []
    common = [norm(d + 'frames.json')]
    if root.get('height_m') is None and exists(d + 'info.json'): common.append(norm(d + 'info.json'))
    views = root.get('views') if isinstance(root.get('views'), dict) else {}
    lazy = e['category'] in LAZY and not e.get('eagerViews')
    out = []
    decl = has_phone(e, root, d)
    for tier in ('phone', 'hi'):
        ph = tier == 'phone' and decl; per_view = []; inline = []  # undeclared phone/: the phone pack holds what phones load = the hi files
        for k, v in views.items():
            if not v: continue
            if v.get('cell') and v.get('maps'): inline += sheet_files(d, v); continue
            if not v.get('dir') or v.get('mirror_of'): continue
            fs = view_files(d + v['dir'], ph) if ph else None
            if fs is None: fs = view_files(d + v['dir'], False)  # no phone/ atlas: phones load the full sheet
            if fs: per_view.append((k, fs))
        if not any(k == 'front' for k, _ in per_view):  # single-view root: phone/ of the albedo's view dir, else root maps
            m = re.match(r'^(views/[^/]+/)', ((root.get('maps') or {}).get('albedo')) or '')
            pd = d + (m.group(1) if m else '') + 'phone/'
            fs = view_files(pd[:-len('phone/')], True) if ph and exists(pd + 'frames.json') else None
            if fs is None: fs = sheet_files(d, root)
            if fs: per_view.insert(0, ('front', fs))
        if lazy:
            for i, (k, fs) in enumerate(per_view):
                out.append((f'{key}.{tier}.{k}', tier, (common + inline if k == 'front' or i == 0 else []) + fs))
        else:
            fs = common + inline + [f for _, f2 in per_view for f in f2]
            out.append((f'{key}.{tier}', tier, fs))
    # dedupe members inside a group, keep order
    return [(g, t, list(dict.fromkeys(fs))) for g, t, fs in out if fs]

def build():
    man = json.loads((WEB / SPR / 'manifest.json').read_text())['entries']
    packs = []; blobs = {}
    for key in sorted(man):
        e = man[key]
        if e.get('category') not in CATS: continue
        for gid, tier, files in groups_for(key, e):
            data = b''.join((WEB / f).read_bytes() for f in files)
            h = hashlib.sha256(data).hexdigest()[:12]
            name = OUTDIR + e['category'] + '/' + gid[len(e['category']) + 1:].replace('/', '__') + '.' + h + '.bin'
            base = posixpath.commonpath([posixpath.dirname(f) for f in files]) + '/'
            packs.append({'f': name, 'n': len(data), 't': tier, 'd': base, 'm': [[f[len(base):], (WEB / f).stat().st_size] for f in files]})
            blobs[name] = data
    for g in sorted(DIRECT):
        files = [norm(SPR + f) for f in DIRECT[g] if exists(SPR + f)]
        data = b''.join((WEB / f).read_bytes() for f in files); h = hashlib.sha256(data).hexdigest()[:12]
        name = OUTDIR + 'direct/' + g + '.' + h + '.bin'; base = posixpath.commonpath([posixpath.dirname(f) for f in files]) + '/'
        packs.append({'f': name, 'n': len(data), 't': 'any', 'g': g, 'd': base, 'm': [[f[len(base):], (WEB / f).stat().st_size] for f in files]})
        blobs[name] = data
    idx = {'format': FORMAT, 'note': 'generated by tools/packs/build_packs.py - do not edit; delete this file to load the per-sprite files again',
           'cats': CATS, 'packs': packs}
    return (json.dumps(idx, separators=(',', ':'), sort_keys=True) + '\n').encode(), blobs

def main():
    check = '--check' in sys.argv
    idx, blobs = build()
    old = {str(p.relative_to(WEB)) for p in (WEB / OUTDIR).rglob('*.bin')} if (WEB / OUTDIR).is_dir() else set()
    if check:
        bad = []
        if not (WEB / INDEX).is_file() or (WEB / INDEX).read_bytes() != idx: bad.append(INDEX)
        bad += [n for n, b in blobs.items() if not (WEB / n).is_file() or (WEB / n).read_bytes() != b]
        bad += [f'stale {n}' for n in sorted(old - set(blobs))]
        print(f'packs: {len(blobs)}, {"OK" if not bad else str(len(bad)) + " out of date: " + ", ".join(bad[:8])}')
        sys.exit(1 if bad else 0)
    for n, b in blobs.items():
        p = WEB / n; p.parent.mkdir(parents=True, exist_ok=True)
        if not p.is_file() or p.read_bytes() != b: p.write_bytes(b)
    for n in sorted(old - set(blobs)): (WEB / n).unlink()  # only this script's own outdated outputs
    (WEB / INDEX).write_bytes(idx)
    tot = sum(len(b) for b in blobs.values()); ph = sum(len(b) for n, b in blobs.items() if '.phone.' in n)
    print(f'packs: {len(blobs)} ({tot / 1e6:.2f} MB; phone {ph / 1e6:.2f} MB, hi {(tot - ph) / 1e6:.2f} MB), members {sum(len(p["m"]) for p in json.loads(idx)["packs"])}, index {len(idx) / 1e3:.1f} KB')

if __name__ == '__main__': main()
