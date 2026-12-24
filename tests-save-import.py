"""J26: captured areas survive save export/import, and a broken lcAreas never breaks the map.
Run: serve this folder, then  LC_URL=http://localhost:8765/ python3 tests-save-import.py"""
import json, os, tempfile
from playwright.sync_api import sync_playwright

URL = os.environ.get("LC_URL", "http://localhost:8765/").rstrip("/") + "/"
R, errs = [], []

def ok(n, c, i=""):
    R.append(bool(c))
    print(("PASS " if c else "FAIL ") + n + (("  " + str(i)) if i != "" else ""))

def st(pg):
    return pg.evaluate("JSON.parse(localStorage.getItem('lifecraft.v1.sanctum')||'null')")

def boot_player(pg, name="Ko"):
    pg.goto(URL + "?dev=1")
    pg.wait_for_timeout(600)
    if pg.query_selector("form.create"):
        pg.fill("form.create input[name=name]", name)
        pg.click(".class-card[data-id=Barbarian]", force=True)
        pg.click("form.create button[type=submit]", force=True)
        pg.wait_for_timeout(400)
    pg.evaluate("""(() => {
      state.toured = true; save();
      const m = document.getElementById('modal'); if (m) { m.hidden = true; m.innerHTML = ''; }
      const k = document.getElementById('coach'); if (k) k.hidden = true;
    })()""")
    pg.wait_for_function("() => window.LCWorldExtras && LCWorldExtras.areasState", timeout=25000)

SEED = """(() => {
  const a = LCWorldExtras.areasState();
  a.areas['6_10'] = { owner: { type: 'player', id: state.playerId, name: state.name, color: '#3d8bfd' }, at: Date.now(), w: 1 };
  LCWorldExtras.setColor('#e5484d');
  save();
  return { areas: state.lcAreas.areas, color: state.lcAreas.color, name: state.name, playerId: state.playerId };
})()"""

with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(viewport={"width": 390, "height": 844}, accept_downloads=True)
    ctx.route("**/api/interpreter", lambda r: r.fulfill(status=200, content_type="application/json", body='{"elements":[]}'))
    ctx.route("**/api/osm*", lambda r: r.fulfill(status=200, content_type="application/json", body='{"f":[]}'))
    pg = ctx.new_page()
    pg.on("pageerror", lambda e: errs.append(str(e)))

    boot_player(pg, "Ko")
    before = pg.evaluate(SEED)
    ok("seeded one captured area and crimson color", before["areas"].get("6_10") and before["color"] == "#e5484d" and before["areas"]["6_10"]["owner"]["name"] == "Ko", before)

    pg.evaluate("""(() => {
      const m = document.getElementById('modal'); if (m) { m.hidden = true; m.innerHTML = ''; }
      ui.view = 'options'; render();
    })()""")
    pg.wait_for_timeout(300)
    with pg.expect_download() as dlinfo:
        pg.click('[data-act=export-save]', force=True)
    download = dlinfo.value
    export_path = os.path.join(tempfile.gettempdir(), "lifecraft-j26-save.json")
    download.save_as(export_path)
    exported = json.loads(open(export_path, encoding="utf-8").read())
    ok("export includes captured area, owner name and color",
       exported.get("lcAreas", {}).get("areas", {}).get("6_10", {}).get("owner", {}).get("name") == "Ko"
       and exported.get("lcAreas", {}).get("color") == "#e5484d"
       and exported.get("lcAreas", {}).get("areas", {}).get("6_10", {}).get("owner", {}).get("color") == "#e5484d",
       exported.get("lcAreas"))

    # Replace the character, then import the exported save through the real Options flow.
    pg.evaluate("""(() => {
      const blank = { name: 'Other', className: 'Sorcerer', gender: 'male', level: 1, xp: 0, coins: 0, begun: true, toured: true, quests: [], inventory: [], owned: [] };
      localStorage.setItem('lifecraft.v1.sanctum', JSON.stringify(blank));
    })()""")
    pg.reload()
    pg.wait_for_timeout(600)
    pg.evaluate("""(() => {
      state.toured = true; save();
      const m = document.getElementById('modal'); if (m) m.hidden = true;
      const k = document.getElementById('coach'); if (k) k.hidden = true;
      ui.view = 'options'; render();
    })()""")
    pg.wait_for_timeout(300)
    # Drive the same import path as Options: sanitize, confirm, reload.
    exported_text = open(export_path, encoding="utf-8").read()
    pg.evaluate("askImport(%s)" % json.dumps(exported_text))
    pg.wait_for_selector('[data-act=confirm-import]', timeout=8000)
    with pg.expect_navigation(timeout=15000):
        pg.click('[data-act=confirm-import]', force=True)
    pg.wait_for_function("() => window.LCWorldExtras && LCWorldExtras.areasState", timeout=25000)
    after = st(pg)
    area = (after or {}).get("lcAreas", {}).get("areas", {}).get("6_10", {})
    owner = area.get("owner") or {}
    ok("import + reload keeps area, owner name and color",
       after and after.get("name") == "Ko"
       and (after.get("lcAreas") or {}).get("color") == "#e5484d"
       and owner.get("name") == "Ko"
       and owner.get("color") == "#e5484d"
       and owner.get("id") == before["playerId"],
       after and after.get("lcAreas"))

    # Broken lcAreas must not crash the map; valid areas stay.
    broken_cases = [
        ("string", "broken"),
        ("list", [{"6_10": area}]),
        ("missing cells", {"v": 1, "color": "#e5484d", "areas": {"6_10": None, "5_10": {"owner": {"type": "player", "id": before["playerId"], "name": "Ko", "color": "#e5484d"}, "at": 1, "w": 1}}, "progress": {}}),
    ]
    for label, payload in broken_cases:
        page_errs = []
        pg2 = ctx.new_page()
        pg2.on("pageerror", lambda e, bag=page_errs: bag.append(str(e)))
        save = dict(after)
        save["lcAreas"] = payload
        pg2.add_init_script("localStorage.setItem('lifecraft.v1.sanctum', %s)" % json.dumps(json.dumps(save)))
        pg2.goto(URL + "?dev=1")
        pg2.wait_for_timeout(800)
        pg2.evaluate("""(() => {
          state.toured = true; save();
          const m = document.getElementById('modal'); if (m) { m.hidden = true; m.innerHTML = ''; }
        })()""")
        pg2.wait_for_function("() => window.LCWorldExtras && LCWorldExtras.areasState", timeout=25000)
        pg2.evaluate("LCWorldExtras.drawZones(true)")
        pg2.wait_for_timeout(400)
        repaired = pg2.evaluate("(() => { const a = LCWorldExtras.areasState(); return { type: typeof state.lcAreas, arr: Array.isArray(state.lcAreas), keys: Object.keys(a.areas||{}), color: a.color, names: Object.values(a.areas||{}).map(c => c && c.owner && c.owner.name), map: !!document.querySelector('#world') }; })()")
        crashed = [e for e in page_errs if "lcAreas" in e or "owner" in e or "beaten" in e or "areasState" in e or "drawZones" in e]
        ok("broken lcAreas (%s) does not crash the map" % label, repaired.get("map") and not crashed and repaired.get("arr") is False, {"repaired": repaired, "errs": page_errs[:5]})
        if label == "missing cells":
            ok("missing-cell repair keeps the valid captured area", "5_10" in (repaired.get("keys") or []) and "Ko" in (repaired.get("names") or []), repaired)
        pg2.close()

    ok("no unexpected page errors on the export/import page", not errs, errs[:8])
    b.close()

print("SUMMARY", sum(R), "/", len(R))
if sum(R) != len(R):
    raise SystemExit(1)
