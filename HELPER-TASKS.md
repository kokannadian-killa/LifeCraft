# LifeCraft Helper Task Board

**Helper queue (J1–J35) progress: 23 / 35 done** `█████████████░░░░░░░` 66%

## ▶️ START HERE (helper: read this first, every time)

This section is written for a helper who starts with **no background**. If you were only told "continue", "start" or "next", this is what it means.

1. **Update first.** Run `git fetch origin` and `git checkout master && git pull origin master`. Read `AGENTS.md`, this file, `ROADMAP.md` and `docs/FEATURES.md` (the full list of every feature and option, built and planned).
2. **Find your next item.** Go down the **Helper queue: next items, in strict order** section below. Pick the first item that is not ticked `- [x]`, not marked 🟡, and not already covered by an open PR (`gh pr list --state open`, or the GitHub PR page). Do **not** pick J2, J3, J4 or J5 (see their notes).
3. **Do only that one item.** Branch off `origin/master` as `fix/j<n>-...`, `perf/j<n>-...`, `test/j<n>-...` or `feat/j<n>-...`. Change only the files the item names.
4. **Test.** Run the tests named in the item, plus `node tests-areas.mjs`, `node tests-world-extras.mjs` and `python3 tests-e2e.py` when they apply. Never weaken or skip a test.
5. **Open a PR into `master`** titled `J<n>: <short title>`, with what changed, files touched and test counts. In the same PR, tick the item on this board (`- [x]`, add `PR #<n>` and the date) and update the progress line.
6. **Report in one short message:** the item number, the PR link, and the test counts. Then stop. **Do not ask "should I continue?"** The next "continue" (or the automatic follow-up, see `HELPER-SETUP.md`) starts again at step 1.
7. **If the item is blocked** (merge conflict, unclear, needs a decision, or touches a "Never do" rule): don't force it. Write what blocked it in the PR or in your report, and move to the next item.
8. **When J25–J35 are all done or blocked,** don't go back to J2–J14 (they wait for Lily). Take one item from **Always-on work** at the bottom and open a PR titled `[always-on] ...`.

**Never** merge, force-push, deploy, delete files, or open GitHub issues or comments unless Lily asks. **Never** change loot (loot is frozen), when a battle starts, rewards, the story, logins, payments, guilds, friends, trading, leaderboards or PvP.


> **AI agents: keep this file updated.** When an item's pull request is open, change `- [ ]` to `- [x]` and add `PR #<n>` and the date. Then update the progress line above: done count, bar (one `█` per 5%) and percent. Commit the file in the same PR as the fix.

**Tags:** 🔴 Bugs & Speed · 🟦 Features · 🟡 Waiting on Ko or Lily · 🟢 Done

> **Updated Dec 23, 2026 (afternoon).** The loading speed-up is on `master` and dev3 (`e431eae01`), J35 is new, and the old instructions that clashed with START HERE are fixed. If anything below disagrees with START HERE, follow START HERE.
>
> **Updated Dec 23, 2026.** Added the START HERE section, the Dec 23 plans and the J25–J35 queue. Setup for hands-off runs: `HELPER-SETUP.md`.
>
> **Updated Dec 12, 2026.** PR #6 (`perf/smooth-play` → `master`) is merged, so `master` now has the helper board and the speed fixes. **Branch off `master`** from now on. This board now carries JackieSaid's 14-PR Cursor queue (J1–J14) from the LifeCraft Master Plan of Attack.

---

## How this team works

- **Who:** You (helper, JackieSaid) and your Cursor agents work under **Lily** (project lead). **Ko** owns the game and has the final say.
- **Access:** You have GitHub (`kokannadian-killa/LifeCraft`) and Cursor. You do **not** have the Cloudflare server, so you never deploy.
- **Flow for every item:**
  1. Branch off **`master`** (up to date with `origin/master`), named `fix/j<n>-...`, `perf/j<n>-...` or `feat/j<n>-...`.
  2. Do the work with a Cursor agent. First have it read `AGENTS.md`, `CONTRIBUTING.md`, `ROADMAP.md` and this file.
  3. Run the tests the item names, plus the ones in START HERE step 4. All must pass.
  4. Open a PR into `master` with what changed, the test results, and before-and-after numbers for speed work.
  5. Tick the item here and put the PR link in your short report. Nothing else to send. Lily reviews the PR and deploys it to the **dev3** test site, and Ko tries it there.
  6. **Never merge, force-push or deploy.** Only Ko approves the live site, lifecraft.world.
- **Keep each PR under about 400 lines.** Split bigger items into smaller PRs (for example `J6a`, `J6b`).
- **Never** delete files or remove features without Ko's OK.
- **Usage:** All bots stop when Ko's weekly plan usage reaches **70%** (Ko, Dec 24, 2026). For small jobs use the `/lifecraft-saver` agent, which reads and tests as little as it safely can. That is why your own Cursor agents carry this queue. Keep each agent on one J item, avoid re-running big suites more than needed, and don't start work that is reserved for Lily (see scope boundaries below).

## Game rules (must keep)

- Never take away XP, gold, levels, skills or gear for inactivity, rest, declined or missed quests, or losing a battle. Lives are unlimited.
- **Battles start only on the player's direct tap on a horde** (sprite, button or its red mini-map dot), from any distance (Ko, J16, Dec 13). Proximity never starts a battle. A horde must not hit the player before the player attacks.
- No fake cloud, payment or chat backends. Label anything local-only or simulated (for example guild festivals or other players seeing pets).
- Content must be fine for ages 13+. Cheeky double meanings are OK, but never explicit. Serious messages stay serious, and villains stay menacing.
- Keep all 30 Stalkers. Keep the manual quest button and route-based away loot.
- Gold and cash run side by side. For player sales the developers keep **15–25%** (Ko, Dec 23). Cash stays **off** until logins, a real backend, server-tracked item ownership, Stripe and legal approval exist.
- **Loot is frozen** (Dec 13): don't change loot, the 50 m auto-pickup or the loot popup.
- Keep turn-based mode as an option, all 30 Stalkers and the Pennywhistle rules. NPC dialogue is text only. Every quest choice keeps its good/evil karma delta.
- The dev console (level-up buttons) is dev3-only. It must never be reachable live (`devConsoleAllowed()` in commit `cada1bbd6`).

---

## ⚠️ Scope boundaries (avoid collisions)

**Reserved for Lily (don't change these unless an item names the exact function):**
- **Startup and map loading**: script loading, normal maps and lazy-loading (`terrain3d.js`, `index.html`, startup code and `buildTiles()` in `app.js`). The Dec 23 speed-up is on `master` (`e431eae01`).
- **When a battle starts** and the combat maths in `battle.js`.

**So, for your Cursor agents:**
- **Skip J4 and J5** (marked 🟡 reserved below). They belong to Lily.
- In `battle.js`, J3 only touches `paintBattle` and the battle DOM/CSS. **Do not** change `checkHorde`, `armIdle`, `openBattle`, the idle timer, when a battle starts, or `battleStep` / `gearBonus` combat maths.
- In `app.js`, J2 only touches `openFieldCache` (loot pickup). Don't change script loading or startup code.
- Before starting any item, run `git fetch origin` and check open PRs. If an open PR already changes the same function, pick the next J item and tell Lily.

---

## 🔴 Bugs & Speed: first queue, J1–J5 (J1 and J4 done; skip J2, J3 and J5)

- [x] 🟢 **J1. Armoury sort without freezing.** Files: `gearui.js`. Compute each item's power delta once per render into a Map; make `wearOn` copy only `equipped`/`gearEquip`/runes instead of the whole save; sort on the cached numbers; a sort change re-renders only the inventory grid, not the app-wide `render()`. **Done when:** sorting 200 items stays under 50 ms, the page never freezes, and only the grid re-renders. 🟢 Done: commit `42d9a29a1` on master (PR #19 speedup brought onto master by Lily Dec 17; tests-gearui-sort 12/12). PR #19 itself is still open and not merged.
- [ ] 🟡 **J2. Loot pickup without hitches or glitches.** **Loot is frozen and PR #17 conflicts with master: skip J2** unless Lily reopens it. Files: `worldfx.js`, `app.js` `openFieldCache` only. Keep a claimed chest in the scene until its burst ends (track the opening state in `syncBoxes`); play the animation now, save on idle (`requestIdleCallback`), show the reveal card after the burst, and update only the claimed marker instead of a full `paintWorld()`; swap chest art with a fade, not a rebuild; add about 3 m of hysteresis to the 25 m range check so "Walk closer" stops flickering. **Done when:** the chest stays until the burst ends, there is no full map repaint on pickup, and the save happens on idle.
- [ ] 🟡 **J3. Battle screen patched in place (fixes glitchy battles).** **PR #18 conflicts with master: skip J3** until Lily says how to handle it. Files: `battle.js` `paintBattle` only, `battle.css`. Build the battle screen once, then update HP bars, numbers, log and classes in place; move clip playback and turn timing to one `requestAnimationFrame` clock; queue one buffered tap instead of silently dropping taps; pause map intervals while in battle. **Respect the scope boundaries:** no changes to the battle-start rule, idle timer or combat maths. **Done when:** no animation restarts between turns, and taps during animations are queued, not lost.
- [x] 🟢 **J4. Defer normal maps and scripts.** Files: `terrain3d.js`, `index.html`. 🟢 Done: PR #15, Dec 12, 2026 (merge commit `4b388dcb7`): normal maps load after albedo textures, and the app scripts use `defer`.
- [ ] 🟡 **J5. Lazy-load `battle.js`, `story.js`, `questguide.js`.** Files: `app.js`, `index.html`. **Reserved for Lily.** Don't start it.

## 🟦 Features: J6–J14 (waiting for Lily, don't start these)

- [ ] 🟦 **J6. Shared marker list + full mini-map.** Files: `questguide.js`, new `markers.js`. One shared marker list (chests, caches, hordes, haunts, ravens, NPCs, landmarks, pets, secrets) feeds both the overhead view and the 3rd-person mini-map in the top corner, with the same colours as the light beams; range zooms 150–600 m; edge arrows for off-map markers. **Done when:** every marker visible on the overhead view appears on the mini-map.
- [ ] 🟦 **J7. Bigger chests, colour glows, tall see-through beams.** Files: `worldfx.js`. Chests about 2x size in 3rd person; glow colour shows what is inside (gear by rarity, gold, potion, rune, quest item, secret); translucent beams 20–60 m tall, visible from 400 m+, drawn as one `InstancedMesh` with a shared shader. Do this after J2 lands. **Done when:** beams are visible from 400 m and all beams/chests cost one draw call.
- [ ] 🟦 **J8. Armour layer hooks on the avatar.** Files: `mapsprites.js`, `gearui.js`. Layered paper-doll sprites: base body per class and gender plus overlay layers for helm, chest, gloves, legs, boots, weapon and cloak, from each equipped item's art key, tinted by rarity; one on-equip event updates the 3D avatar, battle hero and Armoury figure together. Use placeholder layers until Lily's art arrives. **Done when:** changing any armour slot updates the 3D avatar.
- [ ] 🟦 **J9. Festival calendar + quest data.** Files: new `festivals.js`. Real-calendar guild festivals (Halloween, winter solstice, Christmas, New Year, Valentine's, Easter, Canada Day and more), each with its quest chain data. Full festive sets, set buffs and unlocks come later from Ko's Cursor (set-bonus engine), so only add the calendar and quest data. Guild progress is local-only and labelled so. **Done when:** today's date picks the right festival.
- [ ] 🟦 **J10. Pet roster data + pet UI.** Files: new `pets-data.js`, pets UI. Data for 50 fun, interactive familiar pets (10 per class) with class-matched stat boosts that grow up to level 50; UI to list, choose and show pet level and health bar. The pet behaviour core (roaming, opening chests, finding secrets, assisting in hordes) is Ko's Cursor's job. Other players seeing pets is simulated/local-only until a real server exists. **Done when:** 50 pets are listed, with choose and level display.
- [ ] 🟦 **J11. Footprint trails.** Files: new `trails.js`. Store walked route cells locally, draw a faint glow layer on the paths walked, and seed hidden caches on the most-walked cells. **Done when:** walked routes glow and caches seed on busy paths.
- [ ] 🟦 **J12. NPC memory + gossip.** Files: `story.js`. Each NPC remembers help or harm; for example the baker gives a free pie if you helped, meets you with a rolling pin if you robbed her; townsfolk gossip lines. **Done when:** the baker reacts to past help or harm.
- [ ] 🟦 **J13. Bard ballads.** Files: new `bard.js`. A town bard builds funny verses from finished quests, beaten Stalkers and morality, using text templates. **Done when:** verses change with the player's progress.
- [ ] 🟦 **J14. Mounts (code, placeholder art).** Files: new `mounts.js`. One mount per map (hay cart, giant beetle, shaggy yeti, sea turtle) with a silly idle animation and faster movement. **Done when:** each map has its mount and riding is faster.

---

## 🔴 Debug list: J15–J24 (added Dec 13, 2026, approved by Ko)

Ko says the game is "buggy as hell", so these come after the open J1–J3 fixes (PRs #19, #17, #18) unless Lily says otherwise. Confirmed bugs first, then suspected ones. Every fix follows the flow and **Game rules** above, plus: **LOOT IS FROZEN** (don't change loot or the 50 m auto-pickup); battles start only on the player's tap and proximity never auto-starts a fight; keep turn-based mode; NPC dialogue is text only; every quest choice keeps its karma delta; small PRs, dev3 only.

- [x] 🟢 **J15. Act 1 doesn't start until the page is reloaded.** Files: `story-act1.js` `ready()` (about lines 441–453 and 550–552), `app.js` tour end (lines 3451 and 3874). **Evidence:** in headless Chrome on a phone-sized screen, a new player began the game and finished the tour. After that, `state.toured` was `true` but `state.act1.started` was `false`, no Act 1 quests were added and no Act 1 NPCs were placed. After one reload, `act1.started` became `true`, the first quest `act1-g-m1` was active and Pennywhistle was placed. **Cause:** `ready()` only runs on DOMContentLoaded and on `lifecraft:intro-done`. It needs `u.toured`, which only becomes true later, when the tour ends, and nothing calls `ready()` at that point. **Fix:** call `LifeCraftAct1Runtime.ready()` when the tour ends (both tour-skip and the last tour step), or have `render()` call it once. **Test:** an end-to-end test that finishes the tour and checks that `act1.started` is true and the first quest is active without a reload. 🟢 Done by Lily Dec 17, commit `7489bbf3f` on master (tour end fires `lifecraft:tour-done`; Act 1 starts without reload; test in `tests-act1.mjs`).
- [x] 🟢 **J16. Tapping the ground next to a horde starts a battle instead of walking.** Files: `app.js` `nearestHordeTap` (lines 2668–2688) and the `pointerup` handler in `bindWorld` (lines 2646–2654). **Evidence (code):** any map tap within 56 px of a horde's centre, or anywhere inside its box, calls `engageHorde`. That includes taps on empty ground and taps meant for a nearby chest or NPC. **Ko decided (Dec 13):** a battle starts only on a direct tap on the horde sprite or button, or on its red mini-map dot. **Fix:** remove the 56 px near-tap fallback on the ground, so a ground tap walks the player there again. Keep the bigger horde sprites and buttons, keep horde taps working from any distance, and never start a battle from proximity. **Done when:** a ground tap beside a horde walks there, a direct tap on the horde or its red mini-map dot opens the battle from any distance, and a new test covers both. 🟢 Done by Lily Dec 17, commit `7489bbf3f` on master (56 px near-tap fallback removed in `app.js` and `worldfx.js`; direct horde/button/mini-map dot taps kept).
- [x] 🟢 **J17. Story NPCs warden, sera and brann replace the existing villagers with the same ids.** Files: `story-act1.js` NPC ids (lines 27, 51, 76) and its tests, `app.js` `openTalk` (lines 474–475), `NPCS` (from line 601). **Evidence (code):** the old `NPCS` list already has `sera`, `brann` and `warden`. `openTalk(id)` hands every talk to Act 1 first, and Act 1 `openTalk` returns `true` for any id it knows. So tapping the old Warden, Sera or Brann now opens Act 1 dialogue, and their old conversations and keepsake tokens can no longer be reached. **Ko decided (Dec 13):** they are different people, so rename the story ones. **Fix:** give the story Warden, Sera and Brann new names and new ids in `story-act1.js` (and update `tests-act1.mjs` and any other test that uses the old ids), and restore the old villagers' original conversations in `openTalk`. Every karma delta and every test must still pass. **Done when:** tapping the old Warden, Sera or Brann opens their original dialogue, tapping the renamed story NPCs opens Act 1 dialogue, and the karma validator still passes. 🟢 Done by Lily Dec 17, commit `7489bbf3f` on master (story NPCs renamed Alden Reed `alden`, Maren Quill `maren`, Dorran Pike `dorran`; old villagers keep their talks).
- [x] 🟢 **J18. Act 1 swallows its own startup errors.** File: `story-act1.js` line 559, `try { boot(); } catch (x) {}`. **Evidence (code):** any error inside `boot()` is silently ignored, so Act 1 can fail to load with nothing in the console. **Fix:** `catch (x) { console.warn("Act1 boot failed", x); }`, and keep the game running. **Test:** a static check that the boot catch logs the error. 🟢 Done by Lily Dec 17, commit `7489bbf3f` on master (boot errors go to `console.error`).
- [x] 🟢 **J19. tests-worker.mjs can't run from `web/`.** File: `tests-worker.mjs` line 3, `import((process.env.WEB || "./web") + "/_worker.js")`. **Evidence:** `node tests-worker.mjs` in `web/` exits 1 with `ERR_MODULE_NOT_FOUND .../web/web/_worker.js`. `WEB=. node tests-worker.mjs` passes 18/18. The import path is relative to the file, not the working directory. **Fix:** resolve the path from `import.meta.url`, or default to `"."` when `_worker.js` sits beside the test. **Test:** the suite passes when run plainly from `web/`. 🟢 Done by Lily Dec 17, commit `7489bbf3f` on master (`tests-worker.mjs` resolves `_worker.js` from `web/` or repo root; 18/18 both ways).
- [x] 🟢 **J20. Lane gating hides the Act 1 story NPCs and quests while karma is between -20 and +20.** Files: `story-engine.js` `visibleNpc` and `visibleQuest` (lines 208–224, `LANE_GOOD = 20`), `story-act1.js` `openTalk` (lines 478–486). **Evidence:** after a reload at karma 0, only Pennywhistle was placed. The good-lane NPCs (Warden Ash, Sera, Brann, Tam, Malvane) only appear at karma ≥ +20. Dialogue only lists quests that pass `visibleQuest`, so an active `g-m2` (Warden) may not show its choices before +20. This was not reproduced in the browser. **Ko decided (Dec 13):** the ±20 gate is only for optional content. **Fix:** main-lane story NPCs and main quests are visible at any karma; only optional (side) content stays gated at ±20. Keep every quest choice's karma delta. **Done when:** at karma 0 the main story NPCs appear and the active main quest shows its choices, optional content is still gated at ±20, and a test covers it. 🟢 Done by Lily Dec 17, commit `7489bbf3f` on master (main quests and all story NPCs visible at any karma; optional side quests still gated at ±20).
- [x] 🟢 **J21. Act 1 NPCs are placed around wherever the player is when the page loads.** File: `story-act1.js` `placeMarks()` and `here()`. **Evidence (code):** NPCs without fixed coordinates are put 55–140 m around `here()` each time the marks are placed, including on `lifecraft:karma-stage`. They may jump around as the player moves or reloads. Not checked in the browser. **Fix:** anchor the placed positions once, to `act1.firstPoi` or the Act start position, and save them. **Test:** NPC positions stay the same after the player moves and after a reload. 🟢 Done by Lily Dec 17, commit `42d9a29a1` on master (NPCs anchored to act1.npcAnchor, saved; same after moving/reload; headless phone check).
- [x] 🟢 **J22. Phone HUD overlap between the meter, mini-map, quest tracker and D-pad.** Files: `story.css` `.karma-meter`, `questguide.js` `.qg-mini` and `.qg-tracker`, D-pad styles, `.act1-dialogue`. **Evidence:** in the 412x915 screenshot the meter sits in the top-left HUD. The layout dump put `button.qg-mini` at 300–404 x 106–210 and `section.qg-tracker` at 174–404 x 218–307, both with z-index 4000, which is above the HUD. The D-pad wasn't on screen in that view, so overlap with it and with the dialogue panel is unchecked. **Fix:** check at 360x740 and 412x915 in 3rd-person view with the dialogue open, then move or shrink whatever overlaps. Don't change the loot popup. **Test:** a screenshot test that the meter, mini-map, tracker and D-pad rectangles don't overlap. 🟢 Checked by Lily Dec 17, commit `42d9a29a1` on master, at 360x740 and 412x915: meter, mini-map and tracker do not overlap, and the dialogue modal paints above them; no D-pad is shown in that view. No change needed.
- [x] 🟢 **J23. Preloaded sprite manifests are never used.** File: `index.html` preload links. **Evidence:** the console warns that `assets/sprites/manifest.json` and `packs.json` were "preloaded but not used within a few seconds" (several times per load). This wastes bandwidth on phones. **Fix:** correct the `as` value, or remove the preload if the files load later. **Test:** a cold load shows no preload warnings. 🟢 Done by Lily Dec 17, commit `42d9a29a1` on master (unused manifest.json / packs.json preloads removed from app.js preload3d; no preload warnings in headless load).
- [x] 🟢 **J24. Service worker cache key depends on `?v=BUILD` being replaced at build time.** Files: `sw.js` (`lifecraft-static-v2`, cache-first when `v` is present), `index.html` (`?v=BUILD`). **Evidence (code):** cache-first files are keyed by their full URL, including `v`. If any build forgets to replace `BUILD`, phones keep serving the old JS and CSS after a deploy, which looks like "the fix didn't land". Not checked against the deployed dev3 files. **Fix:** have the build fail if `?v=BUILD` is left in place, and add a test. **Test:** the built `index.html` contains no `v=BUILD`. 🟢 Done by Lily Dec 17, commit `42d9a29a1` on master (tests check the staged dev3 index.html has no ?v=BUILD; deploy stamps ?v=<commit>).

---

## 📋 Helper queue: next items, in strict order (J25–J35, added Dec 23, 2026)

Small, safe items that only add tests, checks or accessibility, or fix clearly broken behavior. Do them **top to bottom**. Each one lists its files, the steps and "Done when". None of them changes loot, battle starts, rewards, story, saves' meaning, logins, payments or guilds. Search by function name first: `app.js` lines moved on Dec 23. Line numbers are from master `416f9600` and may drift; search for the function name.

- [x] 🟦 **J25. Test that the area color button never covers other map buttons.** Files: new `tests-hud.mjs`; `world-extras.js` (the `.lcx-area-btn` style) only if the test finds an overlap. **Why:** the round 🚩 territory-color button used to sit on top of the map's zoom-out button on phones. 🟢 Lily moved it on Dec 23 (commit `bcb0d5451`, on master and dev3), so only the test is left. **Steps:** (1) Start from the latest `master`. Don't move the button back. (2) Check it against the zoom buttons, the D-pad, the mini-map, the quest tracker and the karma meter at 360x740 and 412x915. If it overlaps one of those, move it by the smallest amount that clears all of them. (3) Add `tests-hud.mjs` (Playwright or a static CSS check) that opens the map and asserts the 🚩 button's rectangle doesn't overlap those controls. **Done when:** nothing overlaps at both sizes, the color picker still opens, and the new test passes. Don't change the loot popup. 🟢 Done: PR #20 Dec 23, 2026 (expanded tracker covered the flag; button moved to bottom +68px; `tests-hud.mjs` 16/16).
- [x] 🟦 **J26. Test that captured areas survive save export and import.** Files: new checks in `tests-areas.mjs` or `tests-save-import.py`; read `app.js` `sanitizeImport` (about line 3337). **Why:** areas are saved in `state.lcAreas`. `sanitizeImport` passes unknown keys through, but nothing tests that an exported save brings the areas and chosen color back. **Steps:** export a save with at least one captured area and a chosen color, import it, reload, and check the areas, owner names and color are unchanged. Also check that a broken `lcAreas` (a string, a list, or areas with missing cells) doesn't crash the map; if it does, make `areasState()` in `world-extras.js` repair it to the default shape without deleting valid areas. **Done when:** the round trip keeps areas and color, and a broken `lcAreas` never breaks the map. Never remove a player's captured areas. 🟢 Done: PR #21, Dec 23, 2026 (export/import keeps areas, owner names and color; `areasState()` repairs broken `lcAreas` without dropping valid areas).
- [x] 🟢 **J27. Test that the Ko-fi support link is present.** Files: new `tests-kofi.mjs`. **Why:** the "Support LifeCraft on Ko-fi" link was added on Dec 23 to Options and `privacy.html`; nothing checks it stays. **Steps:** static check that `privacy.html` and the Options markup (in `app.js`) contain a link to `https://ko-fi.com/ko_kannadian` with `target="_blank"` and `rel` containing `noopener`. **Done when:** the test passes on master and fails if the link is removed. Don't change the link or add any other payment link. 🟢 Done: PR #22, Dec 23, 2026.
- [x] 🟦 **J28. Accessible names and 48 px targets for the new area controls.** Files: `world-extras.js` (area button and color swatches, about lines 380–392). **Steps:** check the 🚩 button and each color swatch have an accessible name (`aria-label`) and are at least 48x48 px on phones (swatches are 44 px now). Keep the look. **Done when:** every area control has a name and a 48 px target, J25's overlap test still passes. 🟢 Done: PR #23 Dec 23, 2026 (flag and swatches 48 px; aria-labels on every area control).
- [x] 🟦 **J29. Area labels stay readable and escaped.** Files: `tests-areas.mjs`, `world-extras.js` `drawZones`. **Steps:** add a test that an owner name containing `<b>` or quotes is shown as plain text (it goes through `esc2`), and that a very long name is cut with an ellipsis instead of spilling out of the square. **Done when:** the test passes. Don't add a name filter or change names. 🟢 Done: PR #24, Dec 23, 2026 (tests only; `drawZones` already escaped names and clipped long labels).
- [x] 🟦 **J30. World extras smoke test on a phone-sized screen.** Files: new `tests-world-extras-ui.py` or extend `tests-world-extras.mjs`. **Steps:** load the game at 390x844 with `?dev=1`, finish or skip the intro and tour, and check the console has no errors from `world-extras.js` (campfires, traveling merchant, territory marks, area control). **Done when:** the test passes and lists any error it finds. Fix only errors inside `world-extras.js`, in a separate PR if large. 🟢 Done: PR #25 Dec 23, 2026 (`tests-world-extras-ui.py` 23/23).
- [x] 🟦 **J31. Re-check label dodging cost before changing it.** Files: `questguide.js` `dodgeLabels` (about line 287). **Note:** `dodgeLabels` already measures at most every 150 ms and reads the HUD rectangles once per call, so the old "batch its layout reads" idea may already be done. **Steps:** profile a 30 s walk on a phone-sized screen and record `dodgeLabels` time. Only if it still shows up as a top cost, reduce reads further without changing how labels look. **Done when:** the PR reports the measured time and either "no change needed" with numbers or a measured improvement. 🟢 No change needed. Dec 23, 2026, headless Chrome 390x844, third-person walk: 1x CPU 93 calls / 181.6 ms total / 1.95 ms avg / 21.7 ms max / 2.61% of script; 4x CPU 105 calls / 560.8 ms total / 5.34 ms avg / 94.7 ms max / 3.07% of script. Layout reads already batched (~3.3–3.6 per measuring call). PR #26, Dec 23, 2026.
- [x] 🟦 **J32. Keep the build stamp check honest.** Files: `sw.js`, `index.html`, the J24 test. **Steps:** run the J24 build-stamp test and confirm the deployed dev3 `index.html` has no `?v=BUILD`. If a lazy-loaded file such as `world-extras.js` is requested without the build stamp, report it in the PR; don't change caching behavior without Lily. **Done when:** results are reported with the URLs checked. PR #27 Dec 23, 2026.
- [x] 🟢 **J33. Helper docs check.** Files: `HELPER-TASKS.md` only. **Steps:** compare this board with open and merged PRs. Tick items whose work is on master, add PR numbers, and fix the progress line. Don't edit `README.md`, `docs/FEATURES.md` or `docs/MASTER-CHECKLIST.md` (Lily maintains them). **Done when:** every ticked item names a PR or commit that is on master. 🟢 Done Dec 23, 2026: PR #28 (J1 `42d9a29a1`; J15–J20 `7489bbf3f`; J21–J24 `42d9a29a1`; J25–J32 left unticked because PRs #20–#27 are still open).
- [x] 🟦 **J34. Conflict report for old helper PRs.** No code changes. **Steps:** for open PRs #17 (J2) and #18 (J3), list which files conflict with master (`git merge-tree` or the GitHub PR page) in **one** PR comment draft written into your report to Lily. Don't rebase, push to those branches, or comment on GitHub. PR #19 (J1) conflicts too, but its change is already on master, so just note it. **Done when:** the report lists the conflicting files for #17 and #18. PR #29 (Dec 23, 2026).
- [x] 🟦 **J35. Test that held map squares always load.** Files: new `tests-tile-hold.py` only. **Why:** since Dec 23 (`e431eae01`) the map loads the squares on screen first. Squares just off screen wait, marked with `data-hold`, until the first real map data arrives or 4 seconds pass. Nothing tests that they always load afterwards. **Steps:** at 390x844, load the game twice: once normally, and once with road and building data blocked (`/api/osm` and `assets/osm`). Wait 6 seconds after the map starts, then count the map images that still have `data-hold`. Don't change `app.js`; if the test finds a stuck square, put that in your report. **Done when:** the count is 0 in both cases, there are no page errors, and the test passes twice in a row. PR #30, Dec 23, 2026.

## 🗓️ Dec 23, 2026 plans (for reference; helpers don't build these)

**Where each plan is written.** The item number is the same everywhere. Full details are in [`docs/FEATURES.md`](docs/FEATURES.md), order in [`ROADMAP.md`](ROADMAP.md), and Ko's pages are the [master plan](https://cursor.com/canvas/store-5a778266-1eda-42ae-be30-e6209c193ced/24f897c1-35fe-42ac-b493-5a690c36076a) and the [story build map](https://cursor.com/canvas/store-5a778266-1eda-42ae-be30-e6209c193ced/c8dd2864-5e40-42d3-b220-25576e61e900) (Phases 12 and 13).

| Order | Plan | FEATURES item | Waits for |
|---|---|---|---|
| 1 | 🔴 Loading speed (faster since Dec 23, more to do) | 87 | nothing, Lily owns it |
| 2 | 🟦 Logins and cloud saves (Supabase) | 81 | starts after Dec 24, 5:30 PM Edmonton time |
| 3 | 🟦 Friends, online players on the map | 92, 94 | logins |
| 4 | 🟦 Leaderboards and stats | 95, 96 | logins |
| 5 | 🟦 Player-made guilds with their own values | 70 | logins |
| 6 | 🟦 Guild and friend missions | 99 | guilds and friends |
| 7 | 🟦 Player market, trading and selling | 76, 100 | logins and server-tracked items |
| 8 | 🟦 PvP and team horde hunts | 97, 98 | guilds, live server, loot freeze lifted for extra loot |
| 9 | 🟦 Overlay Bridge Trolls (approved Dec 25) | 101 | loot freeze lifted for the bonus loot |
| 10 | 🟦 Talking Gear (approved Dec 25) | 102 | nothing set yet |
| 11 | 🟦 Traveler Blessing Stones and Prank Capsules (approved Dec 25) | 103 | loot freeze lifted for the gold stash |
| 12 | 🟦 Library Spellbooks and Forbidden Tomes: steal-the-book or pick-a-book mini-game (approved Jan 1, 2027); accurate animations and its own mini-game | 109 | nothing set yet |
| 13 | 🟦 Transit Caravan Stops with surprise road encounters (approved Jan 1, 2027); accurate animations and its own mini-game | 110 | nothing set yet |
| 14 | 🟦 Mirror Duels, every Shadow Self gate (12), at levels 10/25/40/60/80/100, is being replaced by a Mirror Duel (Ko, Jan 1, 2027); starts only on a tap (approved Jan 1, 2027); accurate animations and its own mini-game | 111 | nothing set yet |
| 15 | 🟦 Escort quests: ghosts, baby dragons, free baby companion pets, and mini Stalkers; Stalker battle starts only on a tap (approved Jan 1, 2027); accurate animations and its own mini-game | 112 | only if it adds new loot drops: loot freeze lifted |
| 16 | 🟦 Walk-forged weapons with rune level-ups and a name engraved at 10 km (approved Jan 1, 2027); accurate animations and its own mini-game | 113 | only if it adds new loot drops: loot freeze lifted |
| 17 | 🟦 Monster hockey against goblins or any current monsters, themed to each overlay (approved Jan 1, 2027); accurate animations and its own mini-game | 114 | loot freeze lifted for the bonus gold |

**🟦 Next priority wave (Ko, Dec 25, 2026, 6:31 PM).** These five come before the rows above. Plans only for now; helpers don't start them unless Lily assigns one.

| Priority | Plan | FEATURES item | Notes |
|---|---|---|---|
| 1 | 🟦 Story implemented next, text only, even without voices | 104 | Story changes stay with Lily |
| 2 | 🟦 More visible loot chests in third person | 105 | Visual only; loot stays frozen |
| 3 | 🟦 Third-person light beams slightly taller than the houses: goldish for loot, purple/reddish for hordes | 106 | Look only; loot stays frozen |
| 4 | 🟦 True hordes with much larger numbers | 107 | Battles still start only on a direct tap on the horde |
| 5 | 🟦 Skill tree overhaul: more options and usable unlockable attacks for every player, shown visually and physically | 108 | Larger job; split into small pieces |

Small pieces, such as third-person chest visibility (105) or the light beams (106), can be done with `/lifecraft-saver` if JackieSaid runs it on her own Cursor.


- 🟢 **Area control (on dev3).** Beat all spawned hordes in a 250 m spawn square to control it; the square fills with your color and shows your name; 6 colors; saved in `state.lcAreas`. Solo and local-only for now; the owner record is shaped for guilds later. Lily owns this code.
- 🟢 **Ko-fi tip link (on dev3).** "Support LifeCraft on Ko-fi" in Options and on `privacy.html`.
- 🟦 **Guild redesign (queued, after logins).** Players create all guilds, each with its own priorities and team values, and each guild's tasks and rewards follow those values, with good and evil in mind (Ko, Dec 23). The made-up guilds go away. Lily owns this; don't build it. Details: `docs/FEATURES.md` item 70.
- 🟦 **Logins and cloud saves (queued, next up; starts after Dec 24, 5:30 PM).** Sign in with **Google or email**; saves tied to the account. Built on Supabase; Render comes later for live multiplayer. Dev3 only.
- 🟦 **Friends, other players on the map, leaderboards and stats (queued, after logins).** Everyone sees everyone who is online. Lily owns this; don't build it. Details: `docs/FEATURES.md` items 92 and 94–96.
- 🟦 **PvP battles and co-op/guild horde hunts (later).** Lily owns this; don't build it. Details: `docs/FEATURES.md` items 97 and 98.
- 🟦 **Guild and friend missions, trading and selling (queued, after logins).** Lily owns this; don't build it. Details: `docs/FEATURES.md` items 99 and 100.
- 🟦 **Player market, pet looks and supporter pass (queued, after logins).** Real money can buy pet looks, a monthly supporter pass, and store items posted by the game or by players. On the player market, the seller **sets the price for each listing** and **chooses in-game gold or real cash for each listing** (there is no fixed price). Listings show on a player market visible to everyone. The regular market stays for regular items and for selling items back to the game for gold. Players may sell rare items for real cash. The developers keep **15–25%** of each player sale. Approved safety rules: gold listings open first; cash only after server-tracked item ownership plus Stripe and legal approval; $1 minimum cash listing; sellers cover the card fee; real money never buys a chance at loot.

## Earlier board items (from before Dec 12)

Kept for reference. Items marked 🟡 already have an open PR from earlier helper work; don't redo them.

- 🟡 **1–3, 5–7. Speed, repeat visits, MSAA, spawn stutter, compass.** PRs #10–#13 are already on master and were closed on Dec 23 🟢 (merge commits `a9a5466f0` #10, `adc8e4e44` #11, `1b4607a5b` #12, `355f9452e` #13). PRs #7 and #9 are open and conflict with master. Map loading is Lily's.
- 🟡 **4. Phone GPU auto-resolution.** Not started.
- 🟡 **8. Battle start.** Open PR #14 makes the horde's idle strike clock start when the battle opens. That goes against Ko's rule that battles start only on the player's first attack, and Lily's Cursor is handling the battle-start rule. Don't build on PR #14.
- [ ] 🟦 **9. Movement pad options.** Six styles, size, opacity, hand and dead-zone settings. Full spec in `DPAD-OPTIONS-SPEC.md`.
- [ ] 🟦 **10. Stalker collection.** See `STALKERS-SPEC.md`.
- [ ] 🟦 **11. Stalker jump scares.** Art in progress from Lily.
- [ ] 🟦 **12. Pennywhistle cameos.** Original creepy old man, no interest in kids ever; 1–2 times per 4 hours, about 2 hours apart; never during serious messages; off switch in Settings.
- [ ] 🟦 **13. Living world.** Weather, day and night, landmark guardians.
- [ ] 🟦 **14. Real-world dungeons.** Only safe public spots.
- [ ] 🟦 **15. Remand Centre Expert dungeon.** Played from a distance, no real interior details.
- [ ] 🟦 **16. Trap-house dungeons.** Fictional and cartoonish, no real addresses.
- [ ] 🟡 **18. Story work (good and evil epic).** Ask Lily for the current story build map before starting.
- 🟢 **17. PR #6** (save-import hardening plus speed fixes) merged into `master` (`7c292fe19`).

## 🟢 Done (for reference)

- 🟢 PR #6 merged into `master` (Dec 12, 2026, merge commit `7c292fe19`).
- 🟢 Live phone load cut from 28.8 s to 7.6 s to playable, and map data from 216 s to 6.7 s.
- 🟢 Dev console locked to dev3 only.
- 🟢 Save import hardened, with validation, backups and rollback.
- 🟢 Horrifying full-body art done for all 30 Stalkers.

---

## ♻️ Always-on work (when the list above is done or blocked)

Pick any of these at any time, with no need to ask. They only help: they make the game faster, more stable and safer, and never change how it plays. Use the same flow as above: a branch, tests, then a PR. Don't tick boxes for these; list them in the PR title as `[always-on]`.

1. 🔴 **Failing tests.** Run every `tests-*.py` and `tests-*.mjs`. Fix whatever fails, or make flaky tests reliable.
2. 🔴 **Console errors.** Load the game in a phone-sized Chrome window and play for 10 minutes. Fix any JavaScript errors or warnings.
3. 🔴 **Speed.** Profile a cold phone load (4x CPU slowdown, Fast 4G). Shave startup time or download size, and post before-and-after numbers. Leave `terrain3d.js` and startup loading alone (Lily's); report what you find instead.
4. 🔴 **Frame drops.** Profile walking, battles and map panning. Fix long frames, memory leaks and objects that are never cleaned up.
5. 🔴 **Bugs.** Fix any open GitHub issue labeled `bug` or `helper`.
6. 🟦 **Tests.** Add tests for code that has none (story, battle, gear, saves, Stalkers).
7. 🟦 **Accessibility.** Make buttons at least 48 px, add readable contrast and missing labels, and make sure everything works with keyboard or gamepad.
8. 🟦 **Code health.** Remove dead code, add comments to confusing parts, and keep files tidy, without any behavior change. Removing dead code never means deleting files.
9. 🟦 **Docs.** Keep `README.md`, `AGENTS.md` and this file accurate.

## 🚫 Never do on your own (write it in your report for Lily instead)

- Change game rules, balance, rewards, XP, gold, drop rates or the story.
- Change when a battle starts or how hordes attack (Lily's Cursor owns the battle-start rule).
- Add, remove or rename features, Stalkers, characters or quests beyond the J items above.
- Add new art, voices or any adult content.
- Add servers, logins, payments, chat, ads or tracking.
- Change save formats without a migration and a test.
- Make any PR over about 400 lines. Split it into smaller PRs instead.
- Delete files, merge, force-push or deploy.

**Ideas are welcome.** Add one line starting with `Idea:` to your report or PR description, and Lily and Ko will decide.
