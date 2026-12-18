# LifeCraft Helper Task Board

**JackieSaid's Cursor queue (J1–J24) progress: 11 / 24 done** `█████████░░░░░░░░░░░` 46%

> **AI agents: keep this file updated.** When an item's pull request is open, change `- [ ]` to `- [x]` and add `PR #<n>` and the date. Then update the progress line above: done count, bar (one `█` per 5%) and percent. Commit the file in the same PR as the fix.

**Tags:** 🔴 Bugs & Speed · 🟦 Features · 🟡 Waiting on Ko or Lily · 🟢 Done

> **Updated Dec 12, 2026.** PR #6 (`perf/smooth-play` → `master`) is merged, so `master` now has the helper board and the speed fixes. **Branch off `master`** from now on. This board now carries JackieSaid's 14-PR Cursor queue (J1–J14) from the LifeCraft Master Plan of Attack.

---

## How this team works

- **Who:** You (helper, JackieSaid) and your Cursor agents work under **Lily** (project lead). **Ko** owns the game and has the final say.
- **Access:** You have GitHub (`kokannadian-killa/LifeCraft`) and Cursor. You do **not** have the Cloudflare server, so you never deploy.
- **Flow for every item:**
  1. Branch off **`master`** (up to date with `origin/master`), named `fix/j<n>-...`, `perf/j<n>-...` or `feat/j<n>-...`.
  2. Do the work with a Cursor agent. First have it read `AGENTS.md`, `CONTRIBUTING.md`, `ROADMAP.md` and this file.
  3. Run the tests: the `tests-*.py` scripts (Playwright) and the `tests-*.mjs` scripts. All must pass.
  4. Open a PR into `master` with what changed, the test results, and before-and-after numbers for speed work.
  5. Tick the item here, then send Lily the PR link. Lily deploys it to the **dev3** test site, and Ko tries it there.
  6. **Never merge, force-push or deploy.** Only Ko approves the live site, lifecraft.world.
- **Keep each PR under about 400 lines.** Split bigger items into smaller PRs (for example `J6a`, `J6b`).
- **Never** delete files or remove features without Ko's OK.
- **Usage:** Ko's plan usage must stay under **75%** for the week. That is why your own Cursor agents carry this queue. Keep each agent on one J item, avoid re-running big suites more than needed, and don't start work that is reserved for Lily (see scope boundaries below).

## Game rules (must keep)

- Never take away XP, gold, levels, skills or gear for inactivity, rest, declined or missed quests, or losing a battle. Lives are unlimited.
- **Battles start only on the player's first attack.** A horde must not hit the player before the player attacks.
- No fake cloud, payment or chat backends. Label anything local-only or simulated (for example guild festivals or other players seeing pets).
- Content must be fine for ages 13+. Cheeky double meanings are OK, but never explicit. Serious messages stay serious, and villains stay menacing.
- Keep all 30 Stalkers. Keep the manual quest button and route-based away loot.
- Gold and cash run side by side with an adjustable 10–15% cut. Cash stays **off** until a real backend exists.
- The dev console (level-up buttons) is dev3-only. It must never be reachable live (`devConsoleAllowed()` in commit `cada1bbd6`).

---

## ⚠️ Scope boundaries (avoid collisions)

**Lily's Cursor Cloud Agent is working in parallel on:**
- **Map-load speedups**: deferring normal maps and scripts, and lazy-loading `battle.js`, `story.js` and `questguide.js` (`terrain3d.js`, `index.html`, startup loading in `app.js`).
- **The battle-start rule** (hordes wait for the player's first attack) and **extracting the combat maths** in `battle.js` into a pure combat-sim module.

**So, for your Cursor agents:**
- **Skip J4 and J5** (marked 🟡 reserved below). They belong to Lily's map-load work.
- In `battle.js`, J3 only touches `paintBattle` and the battle DOM/CSS. **Do not** change `checkHorde`, `armIdle`, `openBattle`, the idle timer, when a battle starts, or `battleStep` / `gearBonus` combat maths.
- In `app.js`, J2 only touches `openFieldCache` (loot pickup). Don't change script loading or startup code.
- Before starting any item, run `git fetch origin` and check open PRs. If an open PR already changes the same function, pick the next J item and tell Lily.

---

## 🔴 Bugs & Speed: JackieSaid's Cursor queue (do these first, in order)

- [x] 🟢 **J1. Armoury sort without freezing.** Files: `gearui.js`. Compute each item's power delta once per render into a Map; make `wearOn` copy only `equipped`/`gearEquip`/runes instead of the whole save; sort on the cached numbers; a sort change re-renders only the inventory grid, not the app-wide `render()`. **Done when:** sorting 200 items stays under 50 ms, the page never freezes, and only the grid re-renders. 🟢 Done: PR #19 speedup brought onto master by Lily Dec 17 (tests-gearui-sort 12/12).
- [ ] 🔴 **J2. Loot pickup without hitches or glitches.** Files: `worldfx.js`, `app.js` `openFieldCache` only. Keep a claimed chest in the scene until its burst ends (track the opening state in `syncBoxes`); play the animation now, save on idle (`requestIdleCallback`), show the reveal card after the burst, and update only the claimed marker instead of a full `paintWorld()`; swap chest art with a fade, not a rebuild; add about 3 m of hysteresis to the 25 m range check so "Walk closer" stops flickering. **Done when:** the chest stays until the burst ends, there is no full map repaint on pickup, and the save happens on idle.
- [ ] 🔴 **J3. Battle screen patched in place (fixes glitchy battles).** Files: `battle.js` `paintBattle` only, `battle.css`. Build the battle screen once, then update HP bars, numbers, log and classes in place; move clip playback and turn timing to one `requestAnimationFrame` clock; queue one buffered tap instead of silently dropping taps; pause map intervals while in battle. **Respect the scope boundaries:** no changes to the battle-start rule, idle timer or combat maths. **Done when:** no animation restarts between turns, and taps during animations are queued, not lost.
- [ ] 🟡 **J4. Defer normal maps and scripts.** Files: `terrain3d.js`, `index.html`. **Reserved for Lily's Cursor Cloud Agent (map-load speedups).** Don't start it.
- [ ] 🟡 **J5. Lazy-load `battle.js`, `story.js`, `questguide.js`.** Files: `app.js`, `index.html`. **Reserved for Lily's Cursor Cloud Agent (map-load speedups).** Don't start it.

## 🟦 Features: JackieSaid's Cursor queue (after J1–J3, in order)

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

- [x] 🟢 **J15. Act 1 doesn't start until the page is reloaded.** Files: `story-act1.js` `ready()` (about lines 441–453 and 550–552), `app.js` tour end (lines 3451 and 3874). **Evidence:** in headless Chrome on a phone-sized screen, a new player began the game and finished the tour. After that, `state.toured` was `true` but `state.act1.started` was `false`, no Act 1 quests were added and no Act 1 NPCs were placed. After one reload, `act1.started` became `true`, the first quest `act1-g-m1` was active and Pennywhistle was placed. **Cause:** `ready()` only runs on DOMContentLoaded and on `lifecraft:intro-done`. It needs `u.toured`, which only becomes true later, when the tour ends, and nothing calls `ready()` at that point. **Fix:** call `LifeCraftAct1Runtime.ready()` when the tour ends (both tour-skip and the last tour step), or have `render()` call it once. **Test:** an end-to-end test that finishes the tour and checks that `act1.started` is true and the first quest is active without a reload. 🟢 Done by Lily Dec 17 (tour end fires `lifecraft:tour-done`; Act 1 starts without reload; test in `tests-act1.mjs`).
- [x] 🟢 **J16. Tapping the ground next to a horde starts a battle instead of walking.** Files: `app.js` `nearestHordeTap` (lines 2668–2688) and the `pointerup` handler in `bindWorld` (lines 2646–2654). **Evidence (code):** any map tap within 56 px of a horde's centre, or anywhere inside its box, calls `engageHorde`. That includes taps on empty ground and taps meant for a nearby chest or NPC. **Ko decided (Dec 13):** a battle starts only on a direct tap on the horde sprite or button, or on its red mini-map dot. **Fix:** remove the 56 px near-tap fallback on the ground, so a ground tap walks the player there again. Keep the bigger horde sprites and buttons, keep horde taps working from any distance, and never start a battle from proximity. **Done when:** a ground tap beside a horde walks there, a direct tap on the horde or its red mini-map dot opens the battle from any distance, and a new test covers both. 🟢 Done by Lily Dec 17 (56 px near-tap fallback removed in `app.js` and `worldfx.js`; direct horde/button/mini-map dot taps kept).
- [x] 🟢 **J17. Story NPCs warden, sera and brann replace the existing villagers with the same ids.** Files: `story-act1.js` NPC ids (lines 27, 51, 76) and its tests, `app.js` `openTalk` (lines 474–475), `NPCS` (from line 601). **Evidence (code):** the old `NPCS` list already has `sera`, `brann` and `warden`. `openTalk(id)` hands every talk to Act 1 first, and Act 1 `openTalk` returns `true` for any id it knows. So tapping the old Warden, Sera or Brann now opens Act 1 dialogue, and their old conversations and keepsake tokens can no longer be reached. **Ko decided (Dec 13):** they are different people, so rename the story ones. **Fix:** give the story Warden, Sera and Brann new names and new ids in `story-act1.js` (and update `tests-act1.mjs` and any other test that uses the old ids), and restore the old villagers' original conversations in `openTalk`. Every karma delta and every test must still pass. **Done when:** tapping the old Warden, Sera or Brann opens their original dialogue, tapping the renamed story NPCs opens Act 1 dialogue, and the karma validator still passes. 🟢 Done by Lily Dec 17 (story NPCs renamed Alden Reed `alden`, Maren Quill `maren`, Dorran Pike `dorran`; old villagers keep their talks).
- [x] 🟢 **J18. Act 1 swallows its own startup errors.** File: `story-act1.js` line 559, `try { boot(); } catch (x) {}`. **Evidence (code):** any error inside `boot()` is silently ignored, so Act 1 can fail to load with nothing in the console. **Fix:** `catch (x) { console.warn("Act1 boot failed", x); }`, and keep the game running. **Test:** a static check that the boot catch logs the error. 🟢 Done by Lily Dec 17 (boot errors go to `console.error`).
- [x] 🟢 **J19. tests-worker.mjs can't run from `web/`.** File: `tests-worker.mjs` line 3, `import((process.env.WEB || "./web") + "/_worker.js")`. **Evidence:** `node tests-worker.mjs` in `web/` exits 1 with `ERR_MODULE_NOT_FOUND .../web/web/_worker.js`. `WEB=. node tests-worker.mjs` passes 18/18. The import path is relative to the file, not the working directory. **Fix:** resolve the path from `import.meta.url`, or default to `"."` when `_worker.js` sits beside the test. **Test:** the suite passes when run plainly from `web/`. 🟢 Done by Lily Dec 17 (`tests-worker.mjs` resolves `_worker.js` from `web/` or repo root; 18/18 both ways).
- [x] 🟢 **J20. Lane gating hides the Act 1 story NPCs and quests while karma is between -20 and +20.** Files: `story-engine.js` `visibleNpc` and `visibleQuest` (lines 208–224, `LANE_GOOD = 20`), `story-act1.js` `openTalk` (lines 478–486). **Evidence:** after a reload at karma 0, only Pennywhistle was placed. The good-lane NPCs (Warden Ash, Sera, Brann, Tam, Malvane) only appear at karma ≥ +20. Dialogue only lists quests that pass `visibleQuest`, so an active `g-m2` (Warden) may not show its choices before +20. This was not reproduced in the browser. **Ko decided (Dec 13):** the ±20 gate is only for optional content. **Fix:** main-lane story NPCs and main quests are visible at any karma; only optional (side) content stays gated at ±20. Keep every quest choice's karma delta. **Done when:** at karma 0 the main story NPCs appear and the active main quest shows its choices, optional content is still gated at ±20, and a test covers it. 🟢 Done by Lily Dec 17 (main quests and all story NPCs visible at any karma; optional side quests still gated at ±20).
- [x] 🟢 **J21. Act 1 NPCs are placed around wherever the player is when the page loads.** File: `story-act1.js` `placeMarks()` and `here()`. **Evidence (code):** NPCs without fixed coordinates are put 55–140 m around `here()` each time the marks are placed, including on `lifecraft:karma-stage`. They may jump around as the player moves or reloads. Not checked in the browser. **Fix:** anchor the placed positions once, to `act1.firstPoi` or the Act start position, and save them. **Test:** NPC positions stay the same after the player moves and after a reload. 🟢 Done by Lily Dec 17 (NPCs anchored to act1.npcAnchor, saved; same after moving/reload; headless phone check).
- [x] 🟢 **J22. Phone HUD overlap between the meter, mini-map, quest tracker and D-pad.** Files: `story.css` `.karma-meter`, `questguide.js` `.qg-mini` and `.qg-tracker`, D-pad styles, `.act1-dialogue`. **Evidence:** in the 412x915 screenshot the meter sits in the top-left HUD. The layout dump put `button.qg-mini` at 300–404 x 106–210 and `section.qg-tracker` at 174–404 x 218–307, both with z-index 4000, which is above the HUD. The D-pad wasn't on screen in that view, so overlap with it and with the dialogue panel is unchecked. **Fix:** check at 360x740 and 412x915 in 3rd-person view with the dialogue open, then move or shrink whatever overlaps. Don't change the loot popup. **Test:** a screenshot test that the meter, mini-map, tracker and D-pad rectangles don't overlap. 🟢 Checked by Lily Dec 17 at 360x740 and 412x915: meter, mini-map and tracker do not overlap, and the dialogue modal paints above them; no D-pad is shown in that view. No change needed.
- [x] 🟢 **J23. Preloaded sprite manifests are never used.** File: `index.html` preload links. **Evidence:** the console warns that `assets/sprites/manifest.json` and `packs.json` were "preloaded but not used within a few seconds" (several times per load). This wastes bandwidth on phones. **Fix:** correct the `as` value, or remove the preload if the files load later. **Test:** a cold load shows no preload warnings. 🟢 Done by Lily Dec 17 (unused manifest.json / packs.json preloads removed from app.js preload3d; no preload warnings in headless load).
- [x] 🟢 **J24. Service worker cache key depends on `?v=BUILD` being replaced at build time.** Files: `sw.js` (`lifecraft-static-v2`, cache-first when `v` is present), `index.html` (`?v=BUILD`). **Evidence (code):** cache-first files are keyed by their full URL, including `v`. If any build forgets to replace `BUILD`, phones keep serving the old JS and CSS after a deploy, which looks like "the fix didn't land". Not checked against the deployed dev3 files. **Fix:** have the build fail if `?v=BUILD` is left in place, and add a test. **Test:** the built `index.html` contains no `v=BUILD`. 🟢 Done by Lily Dec 17 (tests check the staged dev3 index.html has no ?v=BUILD; deploy stamps ?v=<commit>).

## Earlier board items (from before Dec 12)

Kept for reference. Items marked 🟡 already have an open PR from earlier helper work; don't redo them.

- 🟡 **1–3, 5–7. Speed, repeat visits, MSAA, spawn stutter, compass.** Open PRs #7, #9, #10, #11, #12, #13, waiting for review. Map-load work continues with Lily's Cursor.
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
- 🟢 **17. PR #6** (save-import hardening plus speed fixes) merged into `master`.

## 🟢 Done (for reference)

- 🟢 PR #6 merged into `master` (Dec 12, 2026).
- 🟢 Live phone load cut from 28.8 s to 7.6 s to playable, and map data from 216 s to 6.7 s.
- 🟢 Dev console locked to dev3 only.
- 🟢 Save import hardened, with validation, backups and rollback.
- 🟢 Horrifying full-body art done for all 30 Stalkers.

---

## ♻️ Always-on work (when the list above is done or blocked)

Pick any of these at any time, with no need to ask. They only help: they make the game faster, more stable and safer, and never change how it plays. Use the same flow as above: a branch, tests, then a PR. Don't tick boxes for these; list them in the PR title as `[always-on]`.

1. 🔴 **Failing tests.** Run every `tests-*.py` and `tests-*.mjs`. Fix whatever fails, or make flaky tests reliable.
2. 🔴 **Console errors.** Load the game in a phone-sized Chrome window and play for 10 minutes. Fix any JavaScript errors or warnings.
3. 🔴 **Speed.** Profile a cold phone load (4x CPU slowdown, Fast 4G). Shave startup time or download size, and post before-and-after numbers. Leave `terrain3d.js` and startup loading alone while Lily's map-load work is in progress.
4. 🔴 **Frame drops.** Profile walking, battles and map panning. Fix long frames, memory leaks and objects that are never cleaned up.
5. 🔴 **Bugs.** Fix any open GitHub issue labeled `bug` or `helper`.
6. 🟦 **Tests.** Add tests for code that has none (story, battle, gear, saves, Stalkers).
7. 🟦 **Accessibility.** Make buttons at least 48 px, add readable contrast and missing labels, and make sure everything works with keyboard or gamepad.
8. 🟦 **Code health.** Remove dead code, add comments to confusing parts, and keep files tidy, without any behavior change. Removing dead code never means deleting files.
9. 🟦 **Docs.** Keep `README.md`, `AGENTS.md` and this file accurate.

## 🚫 Never do on your own (open a GitHub issue and ask Lily instead)

- Change game rules, balance, rewards, XP, gold, drop rates or the story.
- Change when a battle starts or how hordes attack (Lily's Cursor owns the battle-start rule).
- Add, remove or rename features, Stalkers, characters or quests beyond the J items above.
- Add new art, voices or any adult content.
- Add servers, logins, payments, chat, ads or tracking.
- Change save formats without a migration and a test.
- Make any PR over about 400 lines. Split it into smaller PRs instead.
- Delete files, merge, force-push or deploy.

**Ideas are welcome.** Write them up as a GitHub issue titled `Idea: ...`, and Lily and Ko will decide.
