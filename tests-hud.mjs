// tests-hud.mjs: J25 — the territory color button must not cover other map HUD controls.
// Opens the map in Playwright (Python) and asserts #lcx-area-btn does not overlap
// zoom/chrome buttons, the D-pad, mini-map, quest tracker or karma meter.
import { spawnSync } from "node:child_process";

const py = `
import json, os, sys
from playwright.sync_api import sync_playwright

U = os.environ.get("LC_URL", "http://localhost:8765/").rstrip("/") + "/"
# Required phone sizes from J25, plus desktop where the tracker starts expanded.
SIZES = [(360, 740, True), (412, 915, True), (1280, 720, False)]
pass_n = 0
fail_n = 0

def ok(name, cond, info=""):
    global pass_n, fail_n
    if cond:
        pass_n += 1
        print("PASS " + name + (("  " + info) if info else ""))
    else:
        fail_n += 1
        print("FAIL " + name + (("  " + info) if info else ""))

MEASURE = r"""
(() => {
  const vis = (el) => {
    if (!el) return null;
    const s = getComputedStyle(el);
    if (s.display === "none" || s.visibility === "hidden" || Number(s.opacity) === 0 || el.hidden) return null;
    const r = el.getBoundingClientRect();
    if (r.width < 1 || r.height < 1) return null;
    return { box: [r.left, r.top, r.right, r.bottom], w: r.width, h: r.height };
  };
  const areaEl = document.getElementById("lcx-area-btn");
  const area = vis(areaEl);
  const items = [];
  document.querySelectorAll("#world .world-chrome button").forEach((b) => {
    items.push([(b.getAttribute("aria-label") || b.getAttribute("data-act") || "chrome"), vis(b)]);
  });
  items.push(["D-pad", vis(document.querySelector("#world .dev-pad"))]);
  items.push(["mini-map", vis(document.querySelector(".qg-mini"))]);
  items.push(["quest tracker", vis(document.querySelector(".qg-tracker"))]);
  items.push(["karma meter", vis(document.querySelector(".karma-meter"))]);
  const overlap = (a, b) => a && b && !(a.box[2] <= b.box[0] || b.box[2] <= a.box[0] || a.box[3] <= b.box[1] || b.box[3] <= a.box[1]);
  const hits = items.filter(([, v]) => overlap(area, v)).map(([n, v]) => n + " " + JSON.stringify(v && v.box));
  const missing = items.filter(([, v]) => !v).map(([n]) => n);
  return {
    area: area && area.box,
    present: !!areaEl,
    hits,
    missing,
    trackerClass: (document.querySelector(".qg-tracker") || {}).className || "",
  };
})()
"""

def dismiss(pg):
    pg.evaluate("""() => {
      const m = document.getElementById("modal");
      if (m) { m.hidden = true; m.innerHTML = ""; }
      const k = document.getElementById("coach"); if (k) k.hidden = true;
    }""")

def expand_tracker(pg):
    pg.evaluate("""() => {
      try { localStorage.setItem("lifecraft.qgCollapsed", "0"); } catch (e) {}
      const btn = document.querySelector("[data-qg-collapse]");
      const box = document.querySelector(".qg-tracker");
      if (box && box.classList.contains("collapsed") && btn) btn.click();
    }""")

def boot(pg):
    pg.goto(U + "?dev=1")
    pg.wait_for_selector("form.create", timeout=30000)
    pg.fill("form.create input[name=name]", "Hud")
    pg.click(".class-card[data-id=Sorcerer]", force=True)
    pg.click("form.create button[type=submit]", force=True)
    pg.wait_for_timeout(500)
    pg.evaluate("""() => {
      state.toured = true;
      state.quests.push(...Array.from({length: 10}, (_, i) => ({
        id: "hud" + i, pillar: "Mind", type: "Daily", title: "Hud quest " + i,
        text: "x", xp: 10, coins: 1, status: "active"
      })));
      save();
      document.getElementById("modal").hidden = true;
      const k = document.getElementById("coach"); if (k) k.hidden = true;
      if (typeof sheetOpen === "function") sheetOpen(false);
      ui.view = "sanctum";
      render();
    }""")
    pg.wait_for_selector("#lcx-area-btn", timeout=25000)
    pg.wait_for_selector(".qg-tracker", timeout=15000)
    pg.wait_for_selector(".qg-mini", timeout=15000)
    pg.wait_for_selector(".karma-meter", timeout=15000)
    dismiss(pg)
    pg.wait_for_timeout(400)
    dismiss(pg)

errs = []
with sync_playwright() as p:
    browser = p.chromium.launch()
    for w, h, mob in SIZES:
        ctx = browser.new_context(viewport={"width": w, "height": h}, is_mobile=mob, has_touch=mob, device_scale_factor=2 if mob else 1)
        ctx.route("**/api/interpreter", lambda r: r.fulfill(status=200, content_type="application/json", body='{"elements":[]}'))
        ctx.route("**/api/osm*", lambda r: r.fulfill(status=200, content_type="application/json", body='{"f":[]}'))
        pg = ctx.new_page()
        pg.on("pageerror", lambda e, ww=w, hh=h: errs.append(f"{ww}x{hh} PAGEERR {e}"))
        boot(pg)
        tag = f"{w}x{h}"
        data = pg.evaluate(MEASURE)
        ok(tag + " area color button is on the map", data["present"] and data["area"], json.dumps(data["area"]))
        ok(tag + " HUD controls under test are visible", not data["missing"], ",".join(data["missing"]))
        ok(tag + " default HUD: area button overlaps nothing", not data["hits"], "; ".join(data["hits"]))
        expand_tracker(pg)
        pg.wait_for_timeout(300)
        dismiss(pg)
        data = pg.evaluate(MEASURE)
        ok(tag + " expanded tracker: area button overlaps nothing", not data["hits"], "; ".join(data["hits"]) + " tracker=" + data["trackerClass"])
        pg.click("#lcx-area-btn")
        pg.wait_for_timeout(400)
        picker = pg.evaluate("""() => ({
          open: !document.getElementById("modal").hidden,
          text: document.getElementById("modal").innerText || "",
          swatches: document.querySelectorAll(".lcx-swatches button").length
        })""")
        ok(tag + " color picker still opens", picker["open"] and "YOUR TERRITORY" in picker["text"] and picker["swatches"] == 6, json.dumps({k: picker[k] for k in ("open", "swatches")}))
        ctx.close()
    browser.close()

ok("no page errors", not errs, " | ".join(errs[:8]))
print("SUMMARY", pass_n, "/", pass_n + fail_n)
sys.exit(0 if fail_n == 0 else 1)
`;

const r = spawnSync("python3", ["-c", py], { stdio: "inherit", env: process.env });
if (r.error) {
  console.error(r.error);
  process.exit(1);
}
process.exit(r.status ?? 1);
