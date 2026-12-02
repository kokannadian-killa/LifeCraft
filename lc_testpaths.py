"""Portable paths for the LifeCraft test scripts (tests-*.py).

Every test used to hardcode /workspace/lifecraft/... which only exists on the owner's box.
Import from here instead:
    from lc_testpaths import ROOT, SHOTS, SHOTS_DIR, HARNESS, find_fixtures, asset_list

Environment overrides:
    LC_SHOTS     where screenshots go (default: <repo>/test-output/, gitignored)
    LC_FIXTURES  directory holding overpass-leeridge.json / overpass-london.json
"""
import os
import glob

ROOT = os.path.dirname(os.path.abspath(__file__))
SHOTS_DIR = os.path.abspath(os.environ.get('LC_SHOTS') or os.path.join(ROOT, 'test-output'))
os.makedirs(SHOTS_DIR, exist_ok=True)
SHOTS = SHOTS_DIR + os.sep          # string with trailing separator, for S + 'name.png' style code
HARNESS = os.path.join(ROOT, 'tools', 'geo-harness')


def find_fixtures(*names):
    """Return the directory that contains overpass-<name>.json for every name, or None."""
    names = names or ('leeridge', 'london')
    candidates = [os.environ.get('LC_FIXTURES', ''), os.path.join(ROOT, 'fixtures'), os.path.join(ROOT, '..', 'fixtures')]
    for d in candidates:
        if d and all(os.path.isfile(os.path.join(d, f'overpass-{n}.json')) for n in names):
            return d
    return None


def asset_list():
    """Image paths the e2e 'all referenced images' check should serve and decode.

    Uses missing-assets.txt next to the tests when present (the owner's full manifest);
    otherwise every top-level image under assets/ in this checkout.
    """
    manifest = os.path.join(ROOT, 'missing-assets.txt')
    if os.path.isfile(manifest):
        return [l.strip() for l in open(manifest) if l.strip()]
    out = []
    for ext in ('jpg', 'jpeg', 'png', 'webp', 'gif'):
        out += glob.glob(os.path.join(ROOT, 'assets', f'*.{ext}'))
    return sorted(os.path.relpath(p, ROOT).replace(os.sep, '/') for p in out)
