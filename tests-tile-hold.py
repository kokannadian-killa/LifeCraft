"""J35: held map squares always load.

Since Dec 23 (e431eae01) the map loads on-screen squares first. Squares just
off screen wait with data-hold until the first real map data arrives or 4 s pass.
This suite loads the game at 390x844 twice (normal, then with /api/osm and
assets/osm blocked), waits 6 s after the map starts, and asserts no tile still
has data-hold and the page raised no uncaught errors.

Run: python3 tests-tile-hold.py
"""
import os
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

from lc_testpaths import ROOT

WEB = Path(ROOT)
P = F = 0


def ok(name, cond, info=""):
    global P, F
    if cond:
        P += 1
        print("PASS", name, info)
    else:
        F += 1
        print("FAIL", name, info)


def serve_or_url():
    """Use LC_URL / BASE_URL when set; otherwise serve this checkout."""
    url = os.environ.get("LC_URL") or os.environ.get("BASE_URL")
    if url:
        return None, url.rstrip("/") + "/"
    sys.path.insert(0, str(WEB / "tools" / "geo-harness"))
    from harness import serve

    ctx = serve(WEB)
    port = ctx.__enter__()
    return ctx, f"http://127.0.0.1:{port}/"


def boot(pg, url):
    pg.goto(url)
    pg.wait_for_timeout(500)
    if pg.query_selector("form.create"):
        pg.fill("form.create input[name=name]", "Ko")
        pg.click(".class-card[data-id=Sorcerer]", force=True)
        pg.click("form.create button[type=submit]", force=True)
        pg.wait_for_timeout(400)
    pg.evaluate(
        "state.toured=true;save();"
        "document.getElementById('modal').hidden=true;"
        "const k=document.getElementById('coach');if(k)k.hidden=true;"
        "if(typeof sheetOpen==='function')sheetOpen(false)"
    )


def wait_map_started(pg):
    pg.wait_for_function(
        "document.querySelectorAll('#world .ground img.tile').length > 0",
        timeout=30000,
        polling=100,
    )


def held_tiles(pg):
    return pg.evaluate(
        """(() => {
          const tiles = [...document.querySelectorAll('#world img.tile, #world .ground img')];
          const held = tiles.filter((img) => img.hasAttribute('data-hold'));
          return {
            tiles: tiles.length,
            held: held.length,
            keys: held.map((img) => img.dataset.k || img.getAttribute('data-hold') || ''),
          };
        })()"""
    )


def run_case(browser, url, name, block_osm):
    errs = []
    ctx = browser.new_context(
        viewport={"width": 390, "height": 844},
        device_scale_factor=2,
        is_mobile=True,
        has_touch=True,
    )
    if block_osm:
        ctx.route("**/api/osm*", lambda r: r.abort())
        ctx.route("**/assets/osm/**", lambda r: r.abort())
        ctx.route("**/assets/osm", lambda r: r.abort())
    pg = ctx.new_page()
    pg.on("pageerror", lambda e: errs.append(str(e)))
    try:
        boot(pg, url)
        wait_map_started(pg)
        pg.wait_for_timeout(6000)
        info = held_tiles(pg)
        ok(
            f"{name}: map tiles present",
            info["tiles"] > 0,
            f"tiles={info['tiles']}",
        )
        ok(
            f"{name}: no map image still has data-hold after 6 s",
            info["held"] == 0,
            f"held={info['held']} keys={info['keys'][:12]}",
        )
        ok(
            f"{name}: zero uncaught page errors",
            len(errs) == 0,
            "; ".join(errs[:8]),
        )
        return info, errs
    finally:
        ctx.close()


def main():
    server, url = serve_or_url()
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch()
            try:
                run_case(browser, url, "normal", block_osm=False)
                run_case(browser, url, "osm blocked", block_osm=True)
            finally:
                browser.close()
    finally:
        if server is not None:
            server.__exit__(None, None, None)
    print("SUMMARY", P, "/", P + F)
    if F:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
