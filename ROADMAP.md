# LifeCraft roadmap and known issues

> **Full scope list:** `docs/FEATURES.md` lists every feature and option ever discussed, built or planned, in full detail. `docs/MASTER-CHECKLIST.md` stays the older checklist. Helpers: start at the **START HERE** section of `HELPER-TASKS.md`.

## 🗓️ Status update, Dec 23, 2026

Tags: 🔴 bugs · 🟦 features · 🟡 waiting on Ko · 🟢 done

### 🟦 Top priority next (Ko, Dec 25, 2026, 6:31 PM)

Plans only so far; no code built. Details: `docs/FEATURES.md` items 104 to 108.

1. 🟢 **Story implemented next (104).** Act 1 story purpose/goals/beats, free Web Speech NPC voices (toggleable), and battle-win hooks for defeat side quests (`g-s2`/`e-s2`) are on dev3 (Jan 1, 2027). Act 2 (levels 25–50) is next.
2. 🟦 **More visible loot chests in third person (105).** Visual only; loot drops, the 50 m auto-pickup and the loot popup stay frozen.
3. 🟦 **Third-person light beams on loot and hordes (106).** Beams of light emanate from loot and hordes, slightly taller than the visuals of the houses: goldish for loot, purple/reddish for hordes.
4. 🟦 **True hordes with much larger numbers (107).** Hordes can be real HORDES. Battles still start only on a direct tap on the horde.
5. 🟦 **Skill tree overhaul (108).** Way more options and gainable attacks for every player; each unlocked attack visually and physically shows and can actually be used, a brand-new dopamine rush when gained.

### 🟦 Approved ideas, Jan 1, 2027

Plans only so far; no code built. Ko asked for accurate animations and a fun little mini-game for every one of these six (Jan 1, 2027, 1:05 PM). Details: `docs/FEATURES.md` items 109 to 114. The Dec 25 top priorities (104 to 108) still come first.

- 🟦 **Library Spellbooks and Forbidden Tomes (109).** Public libraries lend 24-hour spellbooks with a temporary bonus skill: guardian charms for Good-life players, forbidden tomes stolen past a phantom librarian for Bad-life players. Steal-the-book or pick-a-book mini-game.
- 🟦 **Transit Caravan Stops (110).** Real bus stops and train stations become overlay-themed caravans; fast-travel between discovered stops, with a surprise road encounter.
- 🟢 **Mirror Duels (111).** Shipped to dev3 (Jan 1, 2027): replaces all 6 Shadow Self gates (levels 10/25/40/60/80/100) with a tap-only Mirror Portal, opposite-morality twin (Haloed Hero vs Horned Menace), voiced taunts via `npc-voice.js`, and unique titles + cosmetic auras (XP banking kept; loot unchanged).
- 🟦 **Escort quests (112).** Guide a lost ghost, baby dragon, baby companion pet (unlocked free in-game on completion) or mini Stalker about 1 km between public spots. Returning a mini Stalker leads to a Stalker battle when the player taps. Rewards follow being kind or using the escort as bait, each with a karma change.
- 🟦 **Walk-forged weapons (113).** Weapons gain glowing rune levels every few real kilometres and can be engraved with a name at 10 km. 🟡 Any new loot drops wait on the loot unfreeze.
- 🟦 **Monster hockey (114).** Arcade hockey at real outdoor rinks and sports fields against goblins or any current monsters, themed to each overlay. Win fair, or trip the goalie for bonus gold (🟡 bonus gold waits on the loot unfreeze).

- 🟢 **Area control (dev3).** Beat all spawned hordes in a 250 m spawn square to control it. The square fills with the player's color and shows their name; 6 colors; saved in `state.lcAreas`. Solo and local-only for now. The owner record (`type: "player" | "guild"`) is shaped so guilds can own areas later. 🟢 The 🚩 color button no longer covers the zoom-out button (fixed on dev3, build `468ef4a4`, Dec 23; helper item J25 adds a test).
- 🟢 **Ko-fi tip link (dev3).** "Support LifeCraft on Ko-fi" (`https://ko-fi.com/ko_kannadian`) in Options and on `privacy.html`.
- 🟢 **World extras (dev3):** campfires, traveling merchant, territory marks (`world-extras.js`, lazy-loaded).
- 🔴 **Loading time (faster, more to do).** Dec 23, `e431eae01`, on dev3: squares on screen load first, off-screen ones wait for the first map data or 4 s, and the player's map cell is requested early. Local slow-phone tests: returning player 15.5 → 12.8 s (median of 3 runs each); new player 23.2 → 20.3 s (1 run before, 3 after, so less certain).
- 🟦 **Guild redesign (queued, after logins).** Players create all guilds, each with its own priorities and team values, and each guild's tasks and rewards follow those values, with good and evil in mind (Ko, Dec 23). The made-up guilds go away. Details: `docs/FEATURES.md` item 70.
- 🟡 **Logins and cloud saves (email sign-in on dev3 Dec 24; Google later; waiting on Ko's "Confirm email" switch in Supabase).** Sign in with **Google or email**; each player's save is tied to their account. Built on **Supabase** (Ko, Dec 23); Live multiplayer also starts on Supabase Realtime (Ko, Dec 24). Needed before shared areas, guilds and the marketplace can be real. Until then, saves stay local and anything multiplayer is labelled local-only.
- 🟦 **Friends, other players on the map, leaderboards and stats (queued, after logins).** Players add each other and see each other on the map; live movement uses Supabase Realtime (Ko, Dec 24). Leaderboard results are checked by the server. **Everyone sees everyone who is online** (Ko, Dec 23), with the safety defaults in the feature list. Details: `docs/FEATURES.md` items 92 and 94–96.
- 🟦 **PvP battles and co-op/guild horde hunts for extra loot (later).** After logins, guilds and live play on Render. PvP needs both players to agree and the loser loses nothing; the extra loot waits for the loot freeze to end. Details: `docs/FEATURES.md` items 97 and 98.
- 🟦 **Guild and friend missions, trading and selling (queued, after logins).** Missions come with friends and the guild redesign; trading comes with the player market, because items need server-tracked ownership. Details: `docs/FEATURES.md` items 99 and 100.
- 🟦 **Player market, pet looks and supporter pass (queued, after logins).**
  - Real money can buy **pet looks**, a **monthly supporter pass**, and **store items posted by the game or by players**.
  - **Player market:** when a player posts an item, they **set that listing's price** and **choose in-game gold or real cash, each time**. There is no fixed price (this replaces the earlier $3.00 CAD / 600 gold idea). Listings appear on a player market **visible to everybody**. Players may choose to sell rare or other items for real cash and earn from the game.
  - **Regular market** stays for regular items and for players selling items back to the game for gold.
  - The developers keep **15–25%** of every item players sell for real money.
  - Approved safety rules: gold listings open first; real cash turns on only after server-tracked item ownership plus Stripe and legal approval; **$1 minimum** cash listing; **sellers cover the card fee**; **real money never buys a chance at loot**.
  - No pay-to-win: paid items are looks and supporter perks, never stats or drop advantages.
- 🟡 **Open helper PRs.** #17 (J2 loot pickup) and #18 (J3 battle screen) conflict with master; J2 is also under the loot freeze. #19 (J1) conflicts, but its change is already on master. #7 and #9 conflict with master. 🟢 The changes in #10–#13 are already on master, and Ko had those four closed on Dec 23. #14 goes against the battle-start rule.

- 🟦 **Dec 25 brainstorm ideas, approved by Ko (Dec 25).** 🟦 Overlay Bridge Trolls (101): goofy overlay-themed trolls on real footbridges; charm one for a Good-life blessing or shove it off for Bad-life bonus loot (🟡 bonus loot waits on loot unfreeze). 🟦 Talking Gear (102): rare sentient weapons and trinkets with short, funny text-only one-liners. 🟦 Traveler Blessing Stones and Prank Capsules (103): preset notes at public parks, trailheads and monuments; blessing stones heal, prank capsules turn the finder's head into a glowing pumpkin for five minutes (🟡 gold stash waits on loot unfreeze). Details: `docs/FEATURES.md` items 101 to 103.
Standing rules that still apply: loot is frozen; battles start only on a direct tap on a horde; dev3 first, live only with Ko's yes; never delete files without Ko's yes.

## Earlier roadmap (as of 1 Dec 2026)


Status as of 1 Dec 2026, written from the repo, `docs/MASTER-CHECKLIST.md` (canonical feature list) and the latest QA/perf handoffs. The owner may reorder this list; ask in a PR or Issue if unsure. Rules for working on it are in `AGENTS.md`.

Current state: the web build is feature-complete for the local Sanctum loop (classes, gear to L100, runes/rings/torcs, quests, caches, hordes, turn battle with no loss, guilds, haunts, stalkers, 3D map with 2.5D sprites). Core e2e is 33/33. Remaining work is **stability, performance, polish, art wiring and the native/engine track**, not new game ideas.

## Priorities, in order (Dec 1 list)

### P0: Keep the game stable and honest (always first)
- Fix crashes, JS errors, 404s and broken flows in the current build. Reproduce first, add a test where practical.
- Never regress the guarantees: no loss of XP/gold/level/gear (inactivity, declined quest, lost battle); manual record beside sensors; no pay-to-win.
- Keep all suites green on an idle machine. Reference counts from the last full runs (Oct-Nov 2026): e2e 33, haunts 31, battle 115, modals 55, audio 15, classes-dev 28, spawns 53, story 44, map 116 (e2e-map).

### P1: Phone performance and smoothness
- **Time-to-playable on phone** (profile: 4x CPU, Fast 4G, 390x844 DPR3, spot `lee_ridge`, cold; `tools/perf/loadprofile.py`, see `tools/perf/LOAD-PROFILE.md`): about 7.5 s median on a quiet machine after r16 (was about 8.7 s). Goal: stay at or below about 7.5 s and push lower. Latest UI-image deferral (about 1.4 MB moved after first playable) measured about 8.7 s on a busy machine; re-measure on an idle one.
- **Draw calls**: mobile about 34-37 (cap 60). Desktop e2e was about 88 before the 2-per-mesh variant batching and has **not been re-measured**; re-measure and record.
- **Perf gate**: the gate against the earlier baseline was skipped (machine load too high). Rerun on an idle machine (load below 1) with alternating A/B runs; small deltas under about 10% on a busy machine are noise.
- Downtown GL buffer growth (+13% to +31% in earlier rounds) is unexplained; investigate before adding more map content.
- Street-draw delay on the map has not been profiled.

### P2: Test and QA hygiene
- **Renderer crashes ("Target crashed")** in the sprites and buildings25d suites and some map runs on an overloaded or low-RAM machine. Not a regression, but reduce memory use if possible (smaller viewport, fewer simultaneous pages) so the suites run reliably; never report a crash as a pass.
- **Stale visual baselines**: `tools/visual` baselines predate the class art (Wanderer). Regenerate with `--update` **on an idle machine only**, review the diffs by eye (known diffs: HUD, snow, avatar frame, tree sway), and attach them to the PR.
- Re-run the Rust fixture on the authoring machine and add Rust unit tests (`cargo test`).
- Decide and document: sensors "where possible, manual fallback" (current rule) versus an older "sensors only" note. **Owner decision pending; until then manual record always stays.**

### P3: Art wiring and polish (add, never replace)
- Wire the PBR texture sets in `art/textures` (cobblestone, dead grass, dirt path, marsh water, mossy stone wall, plank wall, shingle and thatch roof, boarded and candlelit windows) into `realm3d.js` in place of the procedural CanvasTextures. Fence, hedge, bark, ground, sidewalk and road sets are still missing.
- Per-overlay (Lucifer / Beelzebub / Leviathan / Asmodeus) texture or tint variants on the map.
- Check v26/v27 buildings and trees inside a live three.js scene.
- Avatar back view is too dark; Moss/Warden lack 3/4 and back views; Leviathan lacks a side view.
- Haunt FX not built: ghost wagon, red eyes, dust (only the wisp is usable).
- Unique armor art for every level band (not only 10/50/100); 3D paper doll and animated equip; animated idle/strike/guard; sound bed beyond the chime; store icon set and feature graphic.
- Any new art must follow the painted 2.5D style in `AGENTS.md` and arrive as new versioned files.

### P4: Gameplay completion (from the master checklist, still open)
- Random spawns for hordes, chests and caches (in progress).
- Crafting recipes and materials.
- Server-assigned daily/weekly reset; main story campaign and life goals.
- Two phones seeing each other on one map; guild territory on a real map.
- Accounts and cloud save; real guild membership on a server.

### P5: Native engine track and release (owner-led, do not start unasked)
- Order from the checklist: freeze the rules oracle (`engine.js` / `engine.rs`) and export the gear catalog; leftover Necromancer set titles now use original names (Sanctum Ossuary / Bone Unbroken); open **one** engine project (Unity is the written path, Unreal only if that choice changes; never both); port rules and prove them against fixtures before any new screen; rebuild Sanctum, armory, world and battle with the existing art; player builds for Android, Windows, macOS; then accounts, release signing, store listing.
- Android is a debug APK, Windows is unsigned, macOS is not notarized.

### Not current features (do not build unasked)
Autonomous companion that lives while you're away, wearable EEG/HRV spell casting, world boss from aggregated biometrics, generative weekly saga, physical loot lockers, companion corruption / absence penalties / Shadow Self nemesis as a punishment, real-money gems and receipt checks. (The creator marketplace line is superseded: Ko approved a player market on Dec 23, 2026; see the status update above.) Items marked "Stays out" in the checklist stay out for good.

## Known issues (summary)
| Issue | Area | Notes |
|---|---|---|
| Chromium "Target crashed" under load | tests | Environment (OOM on busy box), not an assertion failure. Rerun idle. |
| Visual baselines stale | tests/visual | Predate class art; update only on idle machine. |
| Perf gate skipped | perf | Needs idle rerun with A/B. |
| Desktop draw calls not re-measured | perf | After 2-per-mesh batching. |
| Phone time-to-playable about 7.5 s (quiet) / about 8.7 s (busy) | perf | Target at or below about 7.5 s. |
| Downtown GL buffer growth | perf | Unexplained. |
| Street-draw delay | map | Not profiled. |
| Procedural textures still in `realm3d.js` | art | PBR sets not wired. |
| Missing views/FX (avatar back too dark, Moss/Warden views, Leviathan side, haunt FX) | art | See P3. |
| Sensors-only vs manual-fallback wording conflict | design | Owner decision pending. |
| No cargo tests for the Rust hall | native | Open. |
| `tools/diag/*.jsonl` logs pile up in working copies | repo hygiene | Don't commit them. |

Core tests currently pass (e2e 33/33). Add new findings here via a PR.
