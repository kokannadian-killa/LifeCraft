"""Phase 1 name fix: no leftover studio titles in shipped web files,
and an old-name save still loads the piece (ids are unchanged; display names refresh).

Run: python3 tests-engine-names.py
  or: LC_URL=http://127.0.0.1:8765/ python3 tests-engine-names.py
The optional playwright block needs a server at LC_URL (same as tests-e2e.py).
"""
import json, os, subprocess, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
FAIL = []

def ok(name, cond, extra=""):
    print(("PASS " if cond else "FAIL ") + name + (f"  [{extra}]" if (not cond and extra != "") else ""), flush=True)
    if not cond:
        FAIL.append(name)

# --- shipped JS/HTML/CSS must not contain the leftover studio word ---
SKIP_DIRS = {".git", "assets", "art", "art-drop", "qa-shots", "tools", "docs", "node_modules",
             "Unity-Prep", "fixtures", "shots", "vendor"}
hits = []
for dirpath, dirnames, filenames in os.walk(ROOT):
    rel = Path(dirpath).relative_to(ROOT)
    dirnames[:] = [d for d in dirnames if d not in SKIP_DIRS and not d.startswith(".")]
    for fn in filenames:
        if not fn.endswith((".js", ".html", ".css")):
            continue
        if fn.startswith("tests-") or fn.startswith("test-"):
            continue
        path = Path(dirpath) / fn
        try:
            text = path.read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue
        for i, line in enumerate(text.splitlines(), 1):
            if "horadric" in line.lower() or "horadrim" in line.lower():
                hits.append(f"{path.relative_to(ROOT)}:{i}:{line.strip()}")
ok("no Horadric/Horadrim in shipped JS/HTML/CSS", not hits, "; ".join(hits[:8]))

# --- engine catalog + old-save refresh (Node, no browser) ---
script = r"""
const E = require('./engine.js');
const SLOTS = ['head','chest','hands','weapon','feet','relic'];
const oss = E.GEAR.filter(g => g.class === 'Necromancer' && String(g.name).startsWith('Sanctum Ossuary'));
const bone = E.GEAR.filter(g => g.class === 'Necromancer' && String(g.name).startsWith('Bone Unbroken'));
const leftover = E.GEAR.filter(g => /horadric/i.test(g.name || '') || /horadric/i.test(JSON.stringify(g)));
const ids80 = SLOTS.map(s => 'necromancer-' + s + '-80');
const ids100 = SLOTS.map(s => 'necromancer-' + s + '-100');
const have80 = ids80.every(id => E.GEAR.some(g => g.id === id));
const have100 = ids100.every(id => E.GEAR.some(g => g.id === id));
const user = {
  className: 'Necromancer', level: 100, skills: ['sight','light'],
  owned: ['necromancer-head-80', 'necromancer-chest-100'],
  equipped: { head: 'necromancer-head-80' },
  gearItems: {
    'old-1': { uniqueItemID: 'old-1', baseItemID: 'necromancer-head-80', name: 'Horadric Ossuary Helm', slot: 'head' },
    'old-2': { uniqueItemID: 'old-2', baseItemID: 'necromancer-chest-100', name: 'Horadric King Plate', slot: 'chest' }
  },
  inventory: [{ uniqueItemID: 'inv-1', baseItemID: 'necromancer-head-80', name: 'Horadric Ossuary Helm', type: 'GEAR', slot: 'head' }]
};
const next = E.refreshCatalogNames(user);
const helm = E.GEAR.find(g => g.id === 'necromancer-head-80');
const plate = E.GEAR.find(g => g.id === 'necromancer-chest-100');
const wear = E.canWear(next, helm);
console.log(JSON.stringify({
  ossCount: oss.length, boneCount: bone.length, leftover: leftover.map(g => g.id),
  have80, have100,
  helmName: helm && helm.name, plateName: plate && plate.name,
  migratedHelm: next.gearItems['old-1'].name,
  migratedPlate: next.gearItems['old-2'].name,
  migratedInv: next.inventory[0].name,
  owned: next.owned,
  equippedHead: next.equipped.head,
  wear, stillOwned: next.owned.includes('necromancer-head-80') && next.owned.includes('necromancer-chest-100')
}));
"""
proc = subprocess.run(["node", "-e", script], cwd=str(ROOT), capture_output=True, text=True)
ok("node can load engine.js", proc.returncode == 0, (proc.stderr or proc.stdout)[:400])
data = {}
if proc.returncode == 0:
    try:
        data = json.loads(proc.stdout.strip().splitlines()[-1])
    except Exception as e:
        ok("engine probe json", False, str(e) + " " + proc.stdout[:200])
        data = {}

if data:
    ok("Sanctum Ossuary covers 6 slots at level 80", data.get("ossCount") == 6 and data.get("have80") and data.get("helmName") == "Sanctum Ossuary Helm", str(data.get("helmName")))
    ok("Bone Unbroken covers 6 slots at level 100", data.get("boneCount") == 6 and data.get("have100") and data.get("plateName") == "Bone Unbroken Plate", str(data.get("plateName")))
    ok("catalog has no Horadric names", not data.get("leftover"), str(data.get("leftover")))
    ok("old Horadric Ossuary save refreshes name, keeps id", data.get("migratedHelm") == "Sanctum Ossuary Helm" and data.get("migratedInv") == "Sanctum Ossuary Helm" and data.get("stillOwned") and data.get("equippedHead") == "necromancer-head-80", str({k: data.get(k) for k in ("migratedHelm","migratedInv","owned","equippedHead")}))
    ok("old Horadric King save refreshes name, keeps id", data.get("migratedPlate") == "Bone Unbroken Plate" and data.get("stillOwned"), str(data.get("migratedPlate")))
    ok("old-name piece is still wearable", data.get("wear") == "", str(data.get("wear")))

# --- optional browser path: seed a save, reload, confirm load() migrates ---
URL = os.environ.get("LC_URL", "")
if URL:
    try:
        from playwright.sync_api import sync_playwright
        url = URL.rstrip("/") + "/"
        with sync_playwright() as p:
            b = p.chromium.launch(args=["--renderer-process-limit=1", "--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--disable-gpu-compositing"])
            ctx = b.new_context(viewport={"width": 1366, "height": 900})
            ctx.route("**/api/interpreter", lambda r: r.fulfill(status=200, content_type="application/json", body='{"elements":[]}'))
            ctx.route("**/api/osm*", lambda r: r.fulfill(status=200, content_type="application/json", body='{"f":[]}'))
            pg = ctx.new_page()
            seed = {
                "begun": True, "toured": True, "name": "Ko", "className": "Necromancer",
                "gender": "female", "level": 80, "xp": 0, "coins": 0, "title": "Unproven",
                "skills": ["sight", "light"], "owned": ["necromancer-head-80"],
                "equipped": {"head": "necromancer-head-80"}, "inventory": [
                    {"uniqueItemID": "legacy-inv", "baseItemID": "necromancer-head-80",
                     "name": "Horadric Ossuary Helm", "type": "GEAR", "slot": "head"}
                ], "quests": [], "history": [],
                "gearItems": {
                    "legacy-ossuary": {"uniqueItemID": "legacy-ossuary", "baseItemID": "necromancer-head-80",
                                       "name": "Horadric Ossuary Helm", "slot": "head", "kind": "armor"}
                }
            }
            pg.add_init_script("localStorage.setItem('lifecraft.v1.sanctum', " + json.dumps(json.dumps(seed)) + ");")
            pg.goto(url)
            pg.wait_for_timeout(1000)
            info = pg.evaluate("""() => {
              const s = state;
              const copy = s && s.gearItems && s.gearItems['legacy-ossuary'];
              const inv = (s.inventory||[]).find(i => i.uniqueItemID==='legacy-inv');
              return {
                owned: !!(s && (s.owned||[]).includes('necromancer-head-80')),
                equipped: !!(s && s.equipped && s.equipped.head==='necromancer-head-80'),
                copyName: copy && copy.name,
                invName: inv && inv.name,
                catalog: (LifeCraftEngine.GEAR.find(g => g.id==='necromancer-head-80')||{}).name,
                hasRefresh: !!(LifeCraftEngine && LifeCraftEngine.refreshCatalogNames)
              };
            }""")
            ok("browser load migrates old Horadric Ossuary Helm and keeps the piece",
               info.get("owned") and info.get("equipped") and info.get("copyName")=="Sanctum Ossuary Helm" and info.get("invName")=="Sanctum Ossuary Helm" and info.get("catalog")=="Sanctum Ossuary Helm",
               str(info))
            b.close()
    except Exception as e:
        ok("browser load migration", False, str(e))
else:
    print("SKIP browser load migration (set LC_URL to enable)", flush=True)

print("RESULT", "FAIL" if FAIL else "PASS", len(FAIL), "failures")
sys.exit(1 if FAIL else 0)
