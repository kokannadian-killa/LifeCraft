# LifeCraft Helper Task Board

**Progress: 1 / 18 done** `█░░░░░░░░░░░░░░░░░░░` 6%

> **AI agents: keep this file updated.** When an item's pull request is open, change `- [ ]` to `- [x]` and add `PR #<n>` and the date. Then update the progress line above: done count, bar (one `█` per 5%) and percent. Commit the file in the same PR as the fix.

**Tags:** 🔴 Bug · 🟦 Feature · 🟡 Waiting on Ko or Lily · 🟢 Done

---

## How this team works

- **Who:** You (helper) and your Cursor agents work under **Lily** (project lead). **Ko** owns the game and has the final say.
- **Access:** You have GitHub (`kokannadian-killa/LifeCraft`) and Cursor. You do **not** have the Cloudflare server, so you never deploy.
- **Flow for every item:**
  1. Branch off `perf/smooth-play`, named `fix/...`, `perf/...` or `feat/...`.
  2. Do the work with a Cursor agent. First have it read `AGENTS.md`, `CONTRIBUTING.md`, `ROADMAP.md` and this file.
  3. Run the tests: the `tests-*.py` scripts (Playwright) and the `tests-*.mjs` scripts. All must pass.
  4. Open a PR into `master` with what changed, the test results, and before-and-after numbers for speed work.
  5. Tick the item here, then send Lily the PR link. Lily deploys it to the **dev3** test site, and Ko tries it there.
  6. **Never merge, force-push or deploy.** Only Ko approves the live site, lifecraft.world.
- **Never** delete files or remove features without Ko's OK.

## Game rules (must keep)

- Never take away XP, gold, levels, skills or gear for inactivity, rest, declined or missed quests, or losing a battle. Lives are unlimited.
- No fake cloud, payment or chat backends. Label anything local-only or simulated.
- Content must be fine for ages 13+. Cheeky double meanings are OK, but never explicit. Serious messages stay serious, and villains stay menacing.
- Keep all 30 Stalkers. Keep the manual quest button and route-based away loot.
- Gold and cash run side by side with an adjustable 10–15% cut. Cash stays **off** until a real backend exists.
- The dev console (level-up buttons) is dev3-only. It must never be reachable live (`devConsoleAllowed()` in commit `cada1bbd6`).

---

## 🔴 Speed and glitches (do these first)

- [ ] 🔴 **1. Defer heavy textures.** `terrain3d.js` `init()` loads `hedge_dead_normal.webp` (724 KB) and `bark_dead_normal.webp` (718 KB) at startup. Load them after the map is playable. The current phone load is 7.6 s to playable and 11.5 MB.
- [ ] 🔴 **2. Slim the startup download.** Terrain textures are 3.8 MB, sprite atlases 2.4 MB and 3D art 2.4 MB. Lazy-load or compress anything not needed for the first screen.
- [x] 🔴 **3. Faster repeat visits.** Add a service worker or cache, and cache `/api/osm` map data in IndexedDB. PR #12, 7 Dec 2026.
- [ ] 🔴 **4. Phone GPU auto-resolution.** Lower the pixel ratio automatically when frames drop.
- [ ] 🔴 **5. Anti-aliasing on phones.** Reduce or turn off 4x MSAA on mobile.
- [ ] 🔴 **6. Spawn stutter.** Remove the hitches during monster spawn checks.
- [ ] 🔴 **7. Compass.** It doesn't auto-start in Chrome on Android.
- [ ] 🔴 **8. Battle start.** Enemies don't attack, and battle timers don't start, until the player's first attack.

## 🟦 Features

- [ ] 🟦 **9. Movement pad options.**
  - Six styles in Settings:
    - classic 4-way pad (current, default)
    - fixed joystick
    - floating joystick
    - 8-way pad
    - tap-to-walk with the pad hidden
    - gamepad support, always on
  - Settings for size (75–150%, default 115%), opacity (20–100%, default 85%), left or right hand, and dead zone (0.05–0.40, default 0.16, joysticks only).
  - Save the choices in `localStorage` key `lifecraft.controls`.
  - The pad is visible for every player, not hidden behind `?dev=1`, and the arrows become hold-to-walk.
  - Show a one-time picker with a live preview after character creation, before the tour. Existing players aren't forced through it.
  - No swipe-to-move, because it fights with dragging the map.
  - The full spec is in `DPAD-OPTIONS-SPEC.md`.
- [ ] 🟦 **10. Stalker collection.** Faces stay hidden until a Stalker is found, then get crossed out once it's defeated. Stalkers can re-ambush and drop runes, talismans and timed buffs. Different Stalkers appear depending on conditions and map overlay. See `STALKERS-SPEC.md`.
- [ ] 🟦 **11. Stalker jump scares.** A horrifying pop-up scare, then a "Ready to fight?" prompt. Add a scare-strength setting. Art is in progress from Lily.
- [ ] 🟦 **12. Pennywhistle cameos.** A creepy old man, an original character, with no interest in kids ever.
  - He shows up 1–2 times per 4 hours of play, at least about 2 hours apart.
  - Never during serious messages.
  - Add an off switch in Settings.
- [ ] 🟦 **13. Living world.** Weather, day and night, and landmark guardians. Befriending a guardian gives strong, stacking buffs. The Bad path gets relics that are equal in strength but different.
- [ ] 🟦 **14. Real-world dungeons.**
  - Only safe public spots, played by walking by or using the arrows, then choosing to enter.
  - New armor sets, loot and a boss.
  - Expert tiers.
- [ ] 🟦 **15. Remand Centre Expert dungeon.** Lots of local Edmonton lore, played from a distance with no real interior details.
- [ ] 🟦 **16. Trap-house dungeons.** Fictional and cartoonish, with no real addresses. The funny crew (for example, a tweaker "tweaking out") is light, never over the top.

## 🟡 Waiting

- [ ] 🟡 **17. PR #6.** Save-import hardening plus speed fixes, waiting for Ko's review. Don't merge it. Build on its branch, `perf/smooth-play`.
- [ ] 🟡 **18. Story work (good and evil epic).** Ask Lily for the current story build map before starting.

## 🟢 Done (for reference)

- 🟢 Live phone load cut from 28.8 s to 7.6 s to playable, and map data from 216 s to 6.7 s.
- 🟢 Dev console locked to dev3 only.
- 🟢 Save import hardened, with validation, backups and rollback.
- 🟢 Horrifying full-body art done for all 30 Stalkers.

---

## ♻️ Always-on work (when the list above is done or blocked)

Pick any of these at any time, with no need to ask. They only help: they make the game faster, more stable and safer, and never change how it plays. Use the same flow as above: a branch, tests, then a PR. Don't tick boxes for these; list them in the PR title as `[always-on]`.

1. 🔴 **Failing tests.** Run every `tests-*.py` and `tests-*.mjs`. Fix whatever fails, or make flaky tests reliable.
2. 🔴 **Console errors.** Load the game in a phone-sized Chrome window and play for 10 minutes. Fix any JavaScript errors or warnings.
3. 🔴 **Speed.** Profile a cold phone load (4x CPU slowdown, Fast 4G). Shave startup time or download size, and post before-and-after numbers.
4. 🔴 **Frame drops.** Profile walking, battles and map panning. Fix long frames, memory leaks and objects that are never cleaned up.
5. 🔴 **Bugs.** Fix any open GitHub issue labeled `bug` or `helper`.
6. 🟦 **Tests.** Add tests for code that has none (story, battle, gear, saves, Stalkers).
7. 🟦 **Accessibility.** Make buttons at least 48 px, add readable contrast and missing labels, and make sure everything works with keyboard or gamepad.
8. 🟦 **Code health.** Remove dead code, add comments to confusing parts, and keep files tidy, without any behavior change.
9. 🟦 **Docs.** Keep `README.md`, `AGENTS.md` and this file accurate.

## 🚫 Never do on your own (open a GitHub issue and ask Lily instead)

- Change game rules, balance, rewards, XP, gold, drop rates or the story.
- Add, remove or rename features, Stalkers, characters or quests.
- Add new art, voices or any adult content.
- Add servers, logins, payments, chat, ads or tracking.
- Change save formats without a migration and a test.
- Make any PR over about 400 lines. Split it into smaller PRs instead.

**Ideas are welcome.** Write them up as a GitHub issue titled `Idea: ...`, and Lily and Ko will decide.
