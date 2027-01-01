# LifeCraft Master Checklist

> **Dec 23, 2026: the full, current feature list is [FEATURES.md](FEATURES.md).** It covers every option, feature and idea discussed from October to December 2026, with status tags (🟢 done on dev3 or live, 🟦 planned, 🟡 waiting on Ko or proposed, 🔴 bug or slow, ⛔ rejected or replaced), guardrails, build order and a decisions log. This checklist is kept as the October 14 snapshot of the original Sanctum and the Unity/Unreal tracks. Some of its rows are out of date: loot may now be up to 10 levels above the player (Oct 18), battles start only on a direct horde tap (Dec 13), guilds and the market are local mocks, and Shadow Self gates are in the game while the punitive "Shadow Self nemesis" stays out. Jan 1, 2027: Ko approved replacing the level 25/50/75 shadow-self battles with Mirror Duels (FEATURES 111); not built yet.

Features, functions, artwork, quests, Unity, and Unreal — start to finish.
Status date: 14 October 2026. Boxes are marked from the tree that exists, not from the vision.

Marks: `[x]` done in the current build. `[~]` local, unsigned, debug, or placeholder. `[ ]` not started.

Rust, Android, Windows, and macOS host the same Sanctum. A feature that is done on the web is done on those hosts unless a row says otherwise.

## Platform matrix — Unity and Unreal included

| System | Web | Rust | Android | Windows | macOS | Unity | Unreal |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Host / package | [x] | [x] | [~] | [~] | [~] | [ ] | [ ] |
| Five classes and skills | [x] | [x] | [x] | [x] | [x] | [ ] | [ ] |
| Gear ladders to level 100 | [x] | [x] | [x] | [x] | [x] | [ ] | [ ] |
| Runes, rings, torcs | [x] | [x] | [x] | [x] | [x] | [ ] | [ ] |
| Quests, forge, set-aside | [x] | [x] | [x] | [x] | [x] | [ ] | [ ] |
| Field caches and hordes | [x] | [x] | [x] | [x] | [x] | [ ] | [ ] |
| Turn battle, no loss | [x] | [x] | [x] | [x] | [x] | [ ] | [ ] |
| Reward ritual | [x] | [x] | [x] | [x] | [x] | [ ] | [ ] |
| Guilds and stall | [x] | [x] | [x] | [x] | [x] | [ ] | [ ] |
| Optional sensors, manual remains | [x] | [x] | [x] | [x] | [x] | [ ] | [ ] |
| Accounts and cloud | [ ] | [ ] | [ ] | [ ] | [ ] | [ ] | [ ] |
| Store / notarized release | [ ] | [ ] | [ ] | [ ] | [ ] | [ ] | [ ] |
| Native engine project | [ ] | [ ] | [ ] | [ ] | [ ] | [ ] | [ ] |

## 1. Platform state

| Platform | State | What exists | Still open |
| --- | --- | --- | --- |
| Web Sanctum | [x] | index.html, app.js, engine.js, styles.css, assets/. Local save. | No account, no cloud, no store. |
| Rust hall | [x] | Serves the Sanctum on 127.0.0.1, ports 4173–4176. engine.rs holds the rules. | No cargo unit tests. Not a public server. |
| Android | [~] | Signed debug APK, com.lifecraft.sanctum. Same Sanctum. | Not a Play upload. |
| Windows | [~] | Native hall exe plus Electron app and Install-Windows.bat. | Unsigned. No store. |
| macOS | [~] | Electron arm64 and x64, Install-macOS.command. | Not notarized. |
| Unity | [ ] | docs/UNITY-INTEGRATION.md only. | Every phase A–L is open. |
| Unreal | [ ] | Named in the business-plan template only. | Entire track is open. |

## 2. Guardrails

- [x] Worth is never a streak, a sensor, or a quest count.
- [x] No XP, gold, level, skill, or gear loss for inactivity.
- [x] A declined or set-aside quest keeps past wins.
- [x] A horde loss takes nothing.
- [x] Manual record always remains beside sensors.
- [x] Stats tint a matching pillar. They never reduce a mismatch.
- [x] No Shadow Self, companion corruption, or punitive streak.
- [x] No card number is collected.
- [x] No pay-to-win stat or drop.

## 3. Character, classes, and skills

- [x] Five classes: Necromancer, Sorcerer, Assassin, Barbarian, Holy Knight.
- [x] Class is the majority of worn pieces, else Pathfinder.
- [x] Pillars: Mind, Body, Skills, Connect.
- [x] Stats: Might, Sight, Craft, Bond, Ward.
- [x] Attunement is the leading stat when it is strictly ahead.
- [x] Six skills, one prerequisite (North Star needs Iron Will).
- [x] One talent point per level.
- [x] Spend talent. A missing prerequisite is refused.
- [x] Name and title on the profile.
- [x] Options: sound, motion, reminder preference.
- [x] Undo the last local record in the same session.
- [x] Reset this local save.

## 4. Gear, armor, runes, and jewels

316 catalog pieces. Two armors per ten levels through 100. The higher piece in a decade needs that decade’s top level. Level 30+ needs the class skill. Level 70+ also needs First Light.

- [x] Slots: head, chest, hands, weapon, feet, relic.
- [x] Armor ladders, levels 10 through 100, plus a level-5 chest.
- [x] Level gate keeps the piece. It is not destroyed.
- [x] Skill gate keeps the piece.
- [x] Eleven runes. Three sockets. Lift one to free a socket.
- [x] Rings and torcs from a cache, with a buff.
- [x] Quest items stay after a cache is opened.
- [x] Equip and cycle owned pieces in a slot.
- [x] Level-100 plates visible in the armory.
- [ ] Unique art for every band, not only 10 / 50 / 100.
- [ ] 3D paper doll and animated equip.

## 5. Quests

- [x] Suggested starts: six, across all four pillars.
- [x] Forge your own quest.
- [x] Types: Daily, Weekly, Main, Personal.
- [x] Choose / pin a next move.
- [x] Seal a cache: place, motion, or record without sensors.
- [x] Set aside. History is kept.
- [x] Inactive quest cannot be completed.
- [x] Field caches: six, one claim each.
- [x] Horde quests: four packs, one claim each.
- [x] Guild group quests: six examples, XP to every member.
- [x] A missed guild act does not penalize anyone.
- [ ] Server-assigned daily and weekly reset.
- [ ] Main story campaign and life goals.
- [ ] User-created questlines for other players.
- [ ] Mentor verification and escrow.

## 6. Rewards, loot, and the core loop

- [x] Complete quest grants XP and gold.
- [x] XP curve floor(100 * level^1.15). Level 0 uses the level-1 floor.
- [x] Multi-level grant from one quest.
- [x] Attunement +15% XP only on a matching pillar.
- [x] Gear and loot drops range from 10 levels below to 10 levels above the character level (Ko, Oct 18, 2026).
- [x] Loot matches the worn class or the pillar’s class.
- [x] Drop can be armor, weapon, rune, ring, torc, quest item, or a quest.
- [x] Reward ritual: plate, clash frame, XP count, chime.
- [x] Open a sealed cache from inventory.
- [x] Random gear (GEAR-RANDOM-SPEC): every gear/jewel drop is its own copy with item level, rarity (Common to Mythic) and rolled stat lines; boss drops are Epic or better; old saves migrate deterministically.
- [x] Per-copy wear ("Wear this copy") and rarity tiles in the Armory and Caches; battle reads the worn copy's rolls.
- [x] Shadow Self gates (SHADOW-SPEC) at levels 10/25/40/60/80/100: level-ups stop at an uncleared gate, XP past it is banked, a toast replaces the level-up fanfare, and beating your Shadow releases the bank.
- [ ] 🟦 **Plan change (Ko, Jan 1, 2027):** the shadow-self battles at levels 25, 50 and 75 are being replaced by Mirror Duels (FEATURES 111). The currently documented and implemented Shadow Self gates are at levels 10/25/40/60/80/100, not 25/50/75; the other existing gates are unchanged by this plan. This is a plan only: the current game still has Shadow Self. Keep saved progress and banked XP; nothing is lost. The duel starts only when the player taps.
- [x] Stalker ambushes (STALKERS-SPEC): Rare+ gear at x2 XP and gold, nothing lost on a defeat, gated by Scares 0-3.
- [ ] Crafting recipes and materials.
- [ ] Premium gems and a real-money receipt check.

## 7. World, Lens, hordes, and battle

- [x] Field Lens with a dark-land stain.
- [x] Sixteen cottages on the field.
- [x] Six loot caches you can walk up to.
- [x] Four hordes: Ash Walkers, Bone File, Iron Shades, Moss Court.
- [x] Proximity opens a battle cutscene.
- [x] Turn battle: Strike, Guard, Leave.
- [x] Win grants same-level gear and XP. Loss takes nothing.
- [x] Nordic compass tracks magnetic north.
- [x] Place fix and motion seal. Skip costs nothing.
- [x] Camera AR claim.
- [~] Presence pins for other open apps (same profile only).
- [ ] Two phones see each other on one map.
- [ ] Guild territory on a real map.
- [ ] Physical loot vaults.

## 8. Guilds, friends, and the stall

- [x] Open guilds, one click to join.
- [x] Found a hall and leave it. Leaving costs nothing.
- [x] Shared quest progress.
- [ ] Friends, other players on the map, leaderboards and player stats (Ko, Dec 23, 2026; replaces the old "no ladder" note).
- [ ] Player-made guilds with their own priorities and values; tasks and rewards follow them, good and evil included (Ko, Dec 23, 2026).
- [ ] Guild and friend missions, trading and selling (Ko, Dec 23, 2026).
- [ ] Later: PvP battles, and co-op and guild horde hunts for extra loot (Ko, Dec 23, 2026).
- [x] Mark a friend by name.
- [~] Market listings with a cash label.
- [x] Stall lists a real-cash price and a separate in-game gold price. The button spends gold only. No card is charged.
- [ ] A real charge between players.
- [ ] Accounts and cloud saves on Supabase, guild membership on a server; Render later for live multiplayer (Ko, Dec 23, 2026).

## 9. Artwork

99 files in assets/. Class sets, horde portraits, battle frames, runes, rings, torcs, and Sanctum textures are in.

- [x] Sanctum textures: parchment, tatter, fiber, scroll, mask.
- [x] Five class sets: helm, hands, weapon, feet, relic, chest eras.
- [x] Chest eras at 10, 50, and 100 for every class.
- [x] Level-100 plates for every class.
- [x] Eleven rune plates.
- [x] Rings and torcs.
- [x] Four original horde portraits.
- [x] Battle clash, break, cache burst, XP surge frames.
- [x] Field SVGs: cottage, cache, horde.
- [x] Figure and hero stills.
- [ ] Unique illustration for every armor band.
- [ ] Animated idle, strike, and guard.
- [ ] 3D character, armor, and horde meshes.
- [ ] Sound bed beyond the chime.
- [~] Store icon set and feature graphic.

## 10. Unity — start to finish

No Unity project exists. Boxes stay open until the proof in docs/UNITY-INTEGRATION.md is in the tree.

Before the project:

- [x] JS syntax check and engine.test.js pass in this tree.
- [x] Gear and loot drops range from 10 levels below to 10 levels above the character level (Ko, Oct 18, 2026). A loss writes no claim.
- [x] Android debug APK verifies.
- [x] Rust hall builds and falls through 4173–4176.
- [ ] Re-run the fixture on the machine that will author Unity.
- [ ] Add Rust unit tests, then cargo test.

During the integration:

- [ ] A. Freeze engine.js and engine.rs as oracle-1.
- [ ] A. Export GEAR to catalog.json.
- [ ] A. Write oracle-fixtures.json.
- [x] A. Rename leftover Necromancer set titles to original names (Sanctum Ossuary / Bone Unbroken) before export.
- [ ] B. Create the Unity 6 URP project, bundle com.lifecraft.sanctum.
- [ ] B. Folders, Input System, no ads, no loot-box SDK.
- [ ] C. Port the rules as pure C# with no UnityEngine references.
- [ ] C. NUnit matches C# output to the JS oracle.
- [ ] D. PlayerProfile save on disk. No cloud yet.
- [ ] E. Sanctum screens match the current views and actions.
- [ ] F. Paper doll, gates, three-rune cap, level-100 preview.
- [ ] G. Reward plate uses the existing frames.
- [ ] H. World scene: stain, cottages, caches, four hordes.
- [ ] I. Battle: Strike, Guard, Leave. A loss removes nothing.
- [ ] J. Guilds and stall, local first, then a server.
- [ ] K. Device bridge: place, motion, manual record.
- [ ] L. Windows and Android player builds from the Unity project.

After Unity parity:

- [ ] Accounts and a real guild that two phones can share.
- [ ] Play release signature and a store listing.
- [ ] Windows and macOS store or notarized builds.
- [ ] Retire the Rust hall as a runtime. Keep it as the oracle until tests are green.

## 11. Unreal — start to finish

Unreal is a possible later engine, not the current path. Nothing is in the tree.

- [ ] Decide Unity or Unreal. Do not run both as the player engine.
- [ ] Create the .uproject. No marketplace asset pack.
- [ ] Freeze the same oracle and catalog.json.
- [ ] Port the rules to C++ with no engine types in the rules module.
- [ ] Automation tests match the JS oracle fixtures.
- [ ] Sanctum, armory, skills, profile, options, lens, guilds, stall.
- [ ] World: dark land, cottages, six caches, four hordes.
- [ ] Battle: Strike, Guard, Leave. A loss removes nothing.
- [ ] Use the existing JPG and SVG art. Do not trace another studio.
- [ ] Windows, Android, and macOS player builds.
- [ ] Same post-parity work: accounts, release signing, store.

## 12. Design only — not a current feature

- [ ] Autonomous companion that lives while you are away.
- [ ] Companion corruption or an XP penalty for absence. Stays out.
- [ ] Wearable EEG or HRV spell casting.
- [ ] Shadow Self nemesis. Stays out.
- [ ] World boss fed by aggregated biometrics.
- [ ] Generative weekly saga.
- [ ] Ascension, heirlooms, and a Hall of Ancestors.
- [ ] Oracle insights and destiny paths.
- [ ] API of You for other apps.
- [ ] Skill ledger and a creator marketplace of life plans.
- [ ] Physical loot lockers.

## 13. Order of work from here

1. [x] Keep the Sanctum loop honest: no loss, level-capped loot, claims stick.
2. [x] Ship the local hosts: web, Rust hall, debug Android, unsigned Windows and macOS.
3. [ ] Re-run the fixture on the authoring machine. Add Rust tests.
4. [ ] Freeze the oracle, export the catalog, rename the two borrowed titles.
5. [ ] Open one engine project. Unity is the written path. Unreal only if that choice changes.
6. [ ] Port the rules and prove them against the fixtures before any new screen.
7. [ ] Rebuild Sanctum, armory, world, and battle on that engine with the existing art.
8. [ ] Player builds for Android, Windows, and macOS from that project.
9. [ ] Accounts, a real shared guild, release signing, and a store listing.

A decline, a loss, or a rest day does not take XP, gold, level, or gear.
