"""J30: world-extras smoke test on a phone-sized screen (390x844).
Load with ?dev=1, skip intro and tour, exercise campfires, traveling merchant,
territory marks and area control, and fail on console / page errors from world-extras.js.
Run: python3 -m http.server 8765   then   python3 tests-world-extras-ui.py
"""
import os, sys
from playwright.sync_api import sync_playwright

U = os.environ.get("LC_URL", "http://localhost:8765/").rstrip("/") + "/"
results = []
page_errs = []
console_errs = []


def ok(name, cond, info=""):
    results.append((name, bool(cond), info))
    print(("PASS " if cond else "FAIL ") + name + (("  " + str(info)) if info != "" else ""), flush=True)


def extras_hit(text):
    return "world-extras" in (text or "")


def skip_intro(pg):
    if pg.query_selector("#intro"):
        skip = pg.query_selector("#intro .intro-skip")
        if skip:
            skip.click()
            pg.wait_for_timeout(400)
        else:
            pg.evaluate("window.lifecraftIntro && lifecraftIntro.finish && lifecraftIntro.finish('skip')")
            pg.wait_for_timeout(400)
    pg.wait_for_function("!document.getElementById('intro')", timeout=8000)


def finish_or_skip_tour(pg):
    for _ in range(16):
        if pg.evaluate("typeof state !== 'undefined' && state && state.toured"):
            break
        if pg.is_visible("[data-act=tour-skip]"):
            pg.click("[data-act=tour-skip]")
        elif pg.is_visible("[data-act=tour-practice]"):
            pg.click("[data-act=tour-practice]")
            pg.wait_for_timeout(1800)
        elif pg.is_visible("[data-act=tour-next]"):
            pg.click("[data-act=tour-next]")
        else:
            coach = pg.inner_text("#coach") if pg.query_selector("#coach") else ""
            pg.evaluate("document.getElementById('modal') && (document.getElementById('modal').hidden = true)")
            if "PIN IT" in coach:
                btn = pg.query_selector("[data-act=choose]")
                if btn:
                    btn.click()
            elif "THE LENS" in coach:
                btn = pg.query_selector("[data-act=field-cache]")
                if btn:
                    btn.click(force=True)
            elif "A HALL" in coach:
                btn = pg.query_selector("[data-act=join-guild]")
                if btn:
                    btn.click()
        pg.wait_for_timeout(350)
    pg.evaluate(
        "const m=document.getElementById('modal'); if(m){m.hidden=true;}"
        "const c=document.getElementById('coach'); if(c)c.hidden=true;"
        "try{sheetOpen(false)}catch(e){}"
    )


def close_sheet(pg):
    btn = pg.query_selector("[data-lcx=close]")
    if btn and btn.is_visible():
        btn.click()
    else:
        pg.evaluate("const m=document.getElementById('modal'); if(m) m.hidden=true")
    pg.wait_for_timeout(150)


def click_mark(pg, selector):
    el = pg.query_selector(selector)
    if not el:
        return False
    pg.evaluate(
        """(sel) => { const n = document.querySelector(sel); if (!n) return; n.dispatchEvent(new MouseEvent('click', {bubbles:true, cancelable:true, view:window})); }""",
        selector,
    )
    pg.wait_for_timeout(250)
    return True


with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(
        viewport={"width": 390, "height": 844},
        device_scale_factor=2,
        is_mobile=True,
        has_touch=True,
    )
    pg = ctx.new_page()

    def on_pageerror(e):
        page_errs.append(str(e))

    def on_console(m):
        loc = ""
        try:
            loc = (m.location or {}).get("url") or ""
        except Exception:
            loc = ""
        line = m.type + " " + m.text + ((" @ " + loc) if loc else "")
        if m.type == "error" and "Failed to load resource" not in m.text:
            console_errs.append(line)
        elif extras_hit(m.text) or extras_hit(loc):
            if m.type in ("error", "warning"):
                console_errs.append(line)

    pg.on("pageerror", on_pageerror)
    pg.on("console", on_console)

    pg.goto(U + "?dev=1&intro=1")
    pg.wait_for_timeout(700)
    ok("phone viewport 390x844", pg.viewport_size == {"width": 390, "height": 844}, pg.viewport_size)
    skip_intro(pg)
    ok("intro finished or skipped", pg.evaluate("!document.getElementById('intro')"))
    ok("create sheet visible", pg.is_visible("form.create"))
    pg.fill("form.create input[name=name]", "Ko")
    pg.click(".class-card[data-id=Sorcerer]", force=True)
    pg.click("form.create button[type=submit]", force=True)
    pg.wait_for_timeout(500)
    finish_or_skip_tour(pg)
    ok("tour finished or skipped", pg.evaluate("!!(state && state.toured)"))

    pg.wait_for_function("window.LCWorldExtras && typeof LCWorldExtras.refresh === 'function'", timeout=25000)
    ok("world-extras.js loaded (LCWorldExtras)", pg.evaluate("!!window.LCWorldExtras"))
    pg.evaluate("try{sheetOpen(false)}catch(e){}; LCWorldExtras.refresh()")
    pg.wait_for_timeout(400)

    parks = pg.evaluate("LCWorldExtras.parks()")
    lms = pg.evaluate("LCWorldExtras.landmarks()")
    ok("parks() returns public parks", isinstance(parks, list) and len(parks) >= 1, len(parks) if isinstance(parks, list) else parks)
    ok("landmarks() returns public landmarks", isinstance(lms, list) and len(lms) >= 1, len(lms) if isinstance(lms, list) else lms)

    # Campfires: nearest parks get fire marks; tapping one opens the trail-snack sheet.
    pg.evaluate("LCWorldExtras.refresh()")
    pg.wait_for_timeout(300)
    camps = pg.evaluate("[...new Set([...document.querySelectorAll('[data-mark-id^=\"lcx-camp-\"]')].map(e => e.getAttribute('data-mark-id')))]")
    ok("campfire marks placed", len(camps) >= 1, camps)
    opened_camp = False
    if camps:
        click_mark(pg, '[data-mark-id="%s"]' % camps[0])
        opened_camp = (not pg.evaluate("document.getElementById('modal').hidden")) and ("CAMPFIRE" in pg.inner_text("#modal"))
    if not opened_camp:
        pg.evaluate("LCWorldExtras.openCampfire()")
        pg.wait_for_timeout(200)
        opened_camp = (not pg.evaluate("document.getElementById('modal').hidden")) and ("CAMPFIRE" in pg.inner_text("#modal"))
    ok("campfire sheet opens", opened_camp, pg.inner_text("#modal")[:80] if opened_camp else "closed")
    close_sheet(pg)

    # Traveling merchant: hidden at karma 0, appears for Good+ (karma >= 35).
    ok("merchant hidden at karma 0", pg.evaluate("LCWorldExtras.merchantSide(LCWorldExtras.karma())") is None)
    pg.evaluate("state.karma = 50; LCWorldExtras.refresh()")
    pg.wait_for_timeout(300)
    ok("merchant side is good at karma 50", pg.evaluate("LCWorldExtras.merchantSide(LCWorldExtras.karma())") == "good")
    mer = pg.query_selector('[data-mark-id="lcx-merchant"]')
    ok("merchant mark placed", bool(mer))
    opened_mer = False
    if mer:
        click_mark(pg, '[data-mark-id="lcx-merchant"]')
        txt = pg.inner_text("#modal") if not pg.evaluate("document.getElementById('modal').hidden") else ""
        opened_mer = "PEDDLER" in txt or "Blessed charms" in txt
    if not opened_mer:
        pg.evaluate("LCWorldExtras.openMerchant()")
        pg.wait_for_timeout(200)
        txt = pg.inner_text("#modal") if not pg.evaluate("document.getElementById('modal').hidden") else ""
        opened_mer = "PEDDLER" in txt or "Blessed charms" in txt
    ok("merchant sheet opens", opened_mer, (pg.inner_text("#modal")[:80] if opened_mer else "closed"))
    close_sheet(pg)

    # Territory marks: a beaten horde within 250 m of a landmark claims it.
    lm = lms[0] if lms else None
    claimed = []
    terr_ids = []
    if lm:
        claimed = pg.evaluate(
            "(lm) => LCWorldExtras.claimedLandmarks(LCWorldExtras.landmarks(), [{lat: lm.lat, lng: lm.lng}]).map(x => x.id)",
            lm,
        )
        pg.evaluate(
            """(lm) => {
              const k = LCWorldExtras.KEY;
              const d = JSON.parse(localStorage.getItem(k) || '{}') || {};
              d.won = [{ lat: lm.lat, lng: lm.lng }];
              localStorage.setItem(k, JSON.stringify(d));
              LCWorldExtras.refresh();
            }""",
            lm,
        )
        pg.wait_for_timeout(300)
        terr_ids = pg.evaluate("[...document.querySelectorAll('[data-kind=territory]')].map(e => e.getAttribute('data-mark-id'))")
    ok("territory claimed near a beaten horde", bool(claimed), claimed)
    ok("territory marks placed", len(terr_ids) >= 1, terr_ids)

    # Area control: color button opens the sheet; a swatch stores the color; a spawn win records progress or capture.
    ok("area color button present", pg.evaluate("!!document.getElementById('lcx-area-btn')"))
    pg.evaluate("document.getElementById('lcx-area-btn').click()")
    pg.wait_for_timeout(250)
    area_txt = pg.inner_text("#modal") if not pg.evaluate("document.getElementById('modal').hidden") else ""
    ok("area control sheet opens", "YOUR TERRITORY" in area_txt, area_txt[:80])
    sw = pg.query_selector('.lcx-swatches [data-lcx=color][data-id="#e5484d"]')
    if sw:
        pg.evaluate("document.querySelector('.lcx-swatches [data-lcx=color][data-id=\"#e5484d\"]').click()")
        pg.wait_for_timeout(200)
    color = pg.evaluate("state.lcAreas && state.lcAreas.color")
    ok("area color can be chosen", color == "#e5484d", color)
    close_sheet(pg)

    hid = pg.evaluate("((FIELD && FIELD.hordes) || []).map(h => h.id).find(id => String(id).indexOf('sh-') === 0) || null")
    win = None
    if hid:
        win = pg.evaluate("(id) => LCWorldExtras.recordSpawnWin(id)", hid)
        pg.evaluate("LCWorldExtras.drawZones(true)")
        pg.wait_for_timeout(200)
    zones = pg.evaluate("document.querySelectorAll('.lcx-zone, .lcx-prog').length")
    ok("spawn win records area progress or capture", bool(win) and (win.get("captured") or win.get("beaten", 0) >= 1), win)
    ok("area zones or progress drawn", zones >= 1 or (win and win.get("already")), "zones=%s win=%s" % (zones, win))

    extras_page = [e for e in page_errs if extras_hit(e)]
    extras_console = [e for e in console_errs if extras_hit(e)]
    other_page = [e for e in page_errs if not extras_hit(e)]
    other_console = [e for e in console_errs if not extras_hit(e)]
    if extras_page or extras_console or other_page or other_console:
        print("ERRORS FOUND:")
        for e in extras_page:
            print("  PAGEERR world-extras:", e)
        for e in extras_console:
            print("  CONSOLE world-extras:", e)
        for e in other_page:
            print("  PAGEERR other:", e)
        for e in other_console:
            print("  CONSOLE other:", e)
    ok("no uncaught page errors from world-extras.js", not extras_page, extras_page[:5])
    ok("no console errors from world-extras.js", not extras_console, extras_console[:5])
    ok("no uncaught page errors", not page_errs, page_errs[:5])
    b.close()

passed = sum(1 for r in results if r[1])
print("SUMMARY", passed, "/", len(results))
sys.exit(0 if passed == len(results) else 1)
