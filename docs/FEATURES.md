# LifeCraft feature catalog

Every LifeCraft option, feature and idea that has been discussed, with what exists in the code today.
Updated Dec 23, 2026 (Edmonton time). Checked against `master` at commit `416f9600` (plus the flag-button fix, merged to `master` as `468ef4a4`), the dev3 test site (build `468ef4a4`, flag-button overlap fixed) and the live site (build `cada1bbd`, Dec 6, 2026).

Related docs: [MASTER-CHECKLIST.md](MASTER-CHECKLIST.md) (older checklist, now points here), [../ROADMAP.md](../ROADMAP.md), [../HELPER-TASKS.md](../HELPER-TASKS.md) (helper PR queue J1 onward), the spec files in the repo root (GEAR-RANDOM, SHADOW, STALKERS, DPAD-OPTIONS). Where this catalog and an older doc disagree, this catalog is newer.

## Status tags

| Tag | Meaning |
| --- | --- |
| 🟢 | Done. Says whether it is on **dev3** only or also on **live**. |
| 🟦 | Planned or approved by Ko, not built yet. |
| 🟡 | Waiting on Ko, or only proposed. A suggestion is never shown as Ko's decision. |
| 🔴 | Bug, slow or broken. |
| ⛔ | Rejected or replaced by a newer decision. |

"Local only" means the feature is saved in the player's browser and no other player can see it. "Mock" means it looks shared but is not backed by a server. LifeCraft has **no server, no accounts and no payments today**.

## What LifeCraft is

LifeCraft is a location-based dark-fantasy RPG that runs in the browser (web first; native and engine ports are a later track). The real map is the game board: the player walks the real streets of their town, mostly in Alberta and Canada's larger cities, with rural areas treated as equal to cities. Real buildings, parks and landmarks appear as painted 2.5D dark-fantasy objects. Real-life actions (walks, rest, practice, kindness) become quests that earn XP, gold and gear. Hordes, chests, loot caches, haunts and Stalker ambushes appear on the map around the player. Zooming in switches to a third-person view behind the player, in the style of Pokémon GO. Battles are turn-based today. The Good and Evil story (Act 1) started in December 2026.

- Live: https://lifecraft.world (build `cada1bbd`, Dec 6, 2026).
- Test site: https://dev3.lifecraft.world (build `468ef4a4`, Dec 23, 2026; includes the flag-button overlap fix). Every change goes to dev3 first. Live changes only when Ko says yes.
- Dev console and level-up tool: dev3 only.

## Guardrails (apply to every feature)

1. **Unlimited lives.** Never remove XP, gold, levels, skills or earned gear for defeat, rest, inactivity, or declined or missed quests.
2. **Battles start only on a direct tap on the horde** (sprite, button or red mini-map dot), from any distance. Proximity never starts a battle. Inside a battle, enemies and timers wait for the player's first attack. A tap on the ground beside a horde walks there (Ko, Dec 13).
3. **Loot is frozen** (Ko, Dec 13): no loot changes until Ko says so. The 50 m auto-pickup and its popup stay as they are.
4. Keep turn-based mode as an option, all 30 Stalkers, the Pennywhistle rules, the manual "I did it" quest button and away loot.
5. Content is fine for ages 13+. Subtle double meanings at most, never explicit. Everything stays cool and menacing, villains included; humour is witty banter on top. Serious topics (safety, sensors and privacy, saves, real places, errors) stay straight.
6. **NPC dialogue is text only.** No voice-overs (Ko, Dec 13).
7. **No invented backends.** Anything multiplayer, shared, chat or cash is labelled local-only or "coming soon" until a real server and payment provider exist.
8. Every story quest and every quest choice carries a good/evil karma value (a validator test enforces it).
9. Real places: public, safe spots only. Never tie content to private homes or real addresses.
10. No pay-to-win: every item and every power must be reachable with gold. Real money never buys a chance at loot.
11. No deletions without Ko's yes. Small PRs. Nothing is posted to GitHub or helpers until Ko asks.
12. Stalkers are original characters: no real killers, real people or film icons.

## At a glance

Status is for **dev3** unless marked live. Live has only what was in `cada1bbd` (Dec 6).

| # | Feature | Area | Status |
| --- | --- | --- | --- |
| 1 | Web game, dev3-first release flow | Platform | 🟢 live |
| 2 | Intro film | Start | 🟢 live |
| 3 | Character creation (5 classes, male/female) | Start | 🟢 live |
| 4 | Own face on the character (selfie) | Start | 🟢 live, finish requested 🟡 |
| 5 | First-run tour and NPC dialogue | Start | 🟢 live |
| 6 | Load a saved character from the intro | Start | 🟡 |
| 7 | Sensor confirmation popup | Start | 🟡 |
| 8 | Classes, pillars, stats, Pathfinder | Character | 🟢 live |
| 9 | Skill tree and talents | Character | 🟢 live |
| 10 | Branching skill tree and reworked moves | Character | 🟡 |
| 11 | XP curve and levels to 100 | Character | 🟢 live |
| 12 | Shadow Self gates replaced by Mirror Duels (111) at levels 10/25/40/60/80/100 | Character | 🟢 live on dev3 (Mirror Duels, Jan 1, 2027) |
| 13 | Free-roam HP and potions (Satchel) | Character | 🟢 live |
| 14 | Dev console and level-up tool (dev3 only) | Character | 🟢 dev3 |
| 15 | Gear slots, ladders, runes, rings, torcs | Gear | 🟢 live |
| 16 | Random gear: item level and rarity | Gear | 🟢 live |
| 17 | Diablo-style backpack, paper doll, compare tooltips | Gear | 🟢 live |
| 18 | Armoury sort speed | Gear | 🟢 dev3 |
| 19 | Armour shows on the character | Gear | 🟦 |
| 20 | Stash organisation, gear tiers, dyes, better-gear prompt | Gear | 🟡 |
| 21 | Quest board: suggested, forge your own, Daily/Weekly/Main/Personal | Quests | 🟢 live |
| 22 | Manual "I did it" completion | Quests | 🟢 live |
| 23 | Optional sensors (place, motion, compass, camera AR) | Quests | 🟢 live |
| 24 | Quest guidance: beacons, paths, mini-map | Quests | 🟢 live |
| 25 | Per-quest-type cues | Quests | 🟢 live |
| 26 | Quest log with finished quests crossed off | Quests | 🟢 dev3 |
| 27 | Away loot along the real route, one notification, one chest | Quests | 🟦 (loot frozen) |
| 28 | Silent auto-loot and mass pickup on return | Quests | ⛔ rejected for now |
| 29 | Life story: Origin, Chronicle, Hall of Deeds, Book of Your Year | Story | 🟢 live |
| 30 | Act 1 Good and Evil story, text-only NPCs | Story | 🟢 dev3 |
| 31 | Good/Evil meter and appearance stages | Story | 🟢 dev3 |
| 32 | Pennywhistle the Crier | Story | 🟢 dev3 (text); cameos 🟦 |
| 33 | Acts 2 to 4, finale, after level 100 | Story | 🟦 |
| 34 | Login spawn choice | Story | 🟦 |
| 35 | Story overlays by level (broken village, jungle city, Alps, beach) | Story | 🟡 order |
| 36 | NPC voice recordings | Story | ⛔ for now (text only) |
| 37 | Real-map 3D world, 2.5D sprites, rural scenery | Map | 🟢 live |
| 38 | GPS follow, fallback start, offline map | Map | 🟢 live |
| 39 | Third-person view and chase camera | Map | 🟢 live |
| 40 | Demon-lord overlays by level (1/25/50/75) | Map | 🟢 live |
| 41 | Street names toggle | Map | 🟢 live |
| 42 | Random spawns: hordes, chests, caches | Map | 🟢 live |
| 43 | Haunts | Map | 🟢 live |
| 44 | Ravens | Map | 🟢 live |
| 45 | Mini-map shows everything the overhead map shows | Map | 🟦 |
| 46 | Bigger chests, colour glows, tall beams | Map | 🟦 (beam opacity 🟡) |
| 47 | Real-world 3D finale overlay | Map | 🟦 |
| 48 | Movement: D-pad, keys, tap to move, GPS | Movement | 🟢 live |
| 49 | D-pad / movement style options | Movement | 🟦 |
| 50 | Turn-based horde battles | Battle | 🟢 live |
| 51 | Battle start rules (tap only, first attack) | Battle | 🟢 dev3 |
| 52 | Weekly demon-lord boss | Battle | 🟢 live |
| 53 | Battle repair after "battles don't work" | Battle | 🟢 dev3; feel needs phone test 🟡 |
| 54 | Glitchy battles (screen repaint) | Battle | 🔴 PR #18 open |
| 55 | Bigger patrolling hordes, pull 1 to 3 | Battle | 🟦 |
| 56 | Third-person real-time battles | Battle | 🟦 |
| 57 | Keep turn-based as an option | Battle | 🟦 (rule) |
| 58 | 30 Stalker ambushes and Scares setting | Stalkers | 🟢 live |
| 59 | Bestiary / codex | Stalkers | 🟢 live |
| 60 | Stalker collection with crossed-out defeats, jump scare "Ready to fight?" | Stalkers | 🟡 partly built |
| 61 | Stalker art | Stalkers | 🟡 next art batch |
| 62 | Loot drops, caches, reward ritual | Loot | 🟢 live |
| 63 | 50 m auto-pickup | Loot | 🟢 dev3 (frozen) |
| 64 | Glitchy loot pickup | Loot | 🔴 PR #17 open |
| 65 | Area control (250 m squares, colour, owner name) | Territory | 🟢 dev3; flag button overlap fixed on dev3 🟢 |
| 66 | Territory marks on landmarks | Territory | 🟢 dev3 |
| 67 | Campfire cooking | World extras | 🟢 dev3 |
| 68 | Secret traveling merchant | World extras | 🟢 dev3 |
| 69 | Guilds (halls, shared quests, friends) | Guilds | 🟢 live, local mock |
| 70 | Complete guild redesign: player-made guilds with their own values | Guilds | 🟦 after logins |
| 71 | Guild festivals and festive sets | Guilds | 🟦 |
| 72 | Third-person, interactive guilds with buffs and chat | Guilds | 🟡 |
| 73 | 50 familiar pets | Pets | 🟦 |
| 74 | Mounts | World | 🟦 |
| 75 | Market stall (player listings) | Market | 🟢 live, local mock |
| 76 | Player market: seller sets price and currency | Market | 🟦 approved plan |
| 77 | Fixed $3.00 CAD / 600 gold listing price | Market | ⛔ replaced |
| 78 | Ko-fi tip link | Payments | 🟢 dev3 |
| 79 | Pet looks, monthly supporter pass | Payments | 🟦 after logins |
| 80 | Local save, export and import | Saves | 🟢 live |
| 81 | Logins (Google or email) and cloud saves | Saves | 🟡 email sign-in on dev3; Ko to turn off "Confirm email" in Supabase; Google later |
| 82 | Options and privacy page | Options | 🟢 live |
| 83 | Personal music option | Audio | 🟡 |
| 84 | Sound and music | Audio | 🟢 live |
| 85 | Painted 2.5D art | Art | 🟢 live; gaps 🟡 |
| 86 | Pixel-art polish, animated crows | Art | 🟡 |
| 87 | Loading speed and smoothness | Performance | 🔴 |
| 88 | Living world: weather, day/night, landmark spirits | Later | 🟦 |
| 89 | Real-world dungeons | Later | 🟦 |
| 90 | Bard ballads, footprint trails, history bosses, NPC memory, co-op lantern walks | Ideas | 🟦 queued as J11 to J13 and more |
| 91 | Fishing, bounties and statues, daily riddle | Ideas | 🟡 |
| 92 | Other players visible on the map | Multiplayer | 🟦 next, on Supabase Realtime |
| 93 | Native hosts, Unity, Unreal | Platform | 🟡 owner-led |
| 94 | Add each other as friends | Multiplayer | 🟦 after logins |
| 95 | Leaderboards | Multiplayer | 🟦 after logins |
| 96 | Player stats page | Character | 🟦 own stats can come before logins |
| 97 | Player vs player battles | Multiplayer | 🟦 later, needs live server |
| 98 | Co-op and guild horde hunts, extra loot | Multiplayer | 🟦 later, needs live server |
| 99 | Guild and friend tasks and missions | Multiplayer | 🟦 after logins |
| 100 | Trading and selling with friends and guildmates | Multiplayer | 🟦 after logins, with the market |
| 101 | Overlay Bridge Trolls | Map and world | 🟦 approved Dec 25; 🟡 bonus loot waits on loot unfreeze |
| 102 | Talking Gear | Gear | 🟦 approved Dec 25 |
| 103 | Traveler Blessing Stones and Prank Capsules | Map and world | 🟦 approved Dec 25; 🟡 gold stash waits on loot unfreeze |
| 104 | Story implemented next, text only | Story | 🟦 top priority next (Dec 25, 6:31 PM) |
| 105 | More visible loot chests in third person | Map | 🟦 top priority next (visual only; loot frozen) |
| 106 | Third-person light beams on loot and hordes | Map | 🟦 top priority next |
| 107 | True hordes with much larger numbers | Battle | 🟦 top priority next |
| 108 | Skill tree overhaul with usable unlockable attacks | Character | 🟦 top priority next |
| 109 | Library Spellbooks and Forbidden Tomes | Map and world | 🟦 approved Jan 1, 2027 |
| 110 | Transit Caravan Stops | Map and world | 🟦 approved Jan 1, 2027 |
| 111 | Mirror Duels (replacing shadow-self battles) | Story and battles | 🟢 on dev3 (Jan 1, 2027): all 6 gates (10/25/40/60/80/100), Haloed/Horned twin, voiced taunts, unique titles + cosmetic auras |
| 112 | Escort quests | Quests | 🟦 approved Jan 1, 2027 |
| 113 | Walk-forged weapons with rune level-ups | Gear | 🟦 approved Jan 1, 2027 |
| 114 | Monster hockey | Map and world | 🟦 approved Jan 1, 2027; 🟡 bonus gold waits on loot unfreeze |

Counts (114 rows, by first tag): 🟢 53 · 🟦 42 · 🟡 13 · 🔴 3 · ⛔ 3. Row 65 (area control) had a flag-button overlap, now fixed on dev3. A row can carry a second tag for a bug or open detail.

## 1. Platform and releases

### 1. Web game and dev3-first flow 🟢 live
- **What:** static web app (plain JavaScript, Three.js for the 3D map) served by Cloudflare Pages, with a small worker (`_worker.js`) that serves OpenStreetMap cells at `/api/osm`.
- **How it ships:** build with `build-dev3.sh`, deploy to dev3, test, and go live only after Ko says yes. `?v=<commit>` stamps bust caches.
- **Where:** `index.html`, `_worker.js`, `sw.js`, `_headers`.
- **Left:** nothing structural. The live site is behind dev3 by the December work (Act 1, fixes, world extras, area control, Ko-fi).

### 93. Native hosts, Unity and Unreal 🟡
- The October checklist records a Rust local server, an Android debug APK, unsigned Windows and un-notarized macOS builds, all hosting the same web app. None of that is in this web repo, so its current state is **unconfirmed**.
- Unity is the written engine path; Unreal only if that choice changes. Ko's Dec 12 decision keeps turn-based fights as an option "until Unity or Unreal Engine integration".
- **Left:** owner-led; do not start unasked.

## 2. Start: intro and character creation

### 2. Intro film 🟢 live
- **What:** a video plays before the game.
- **How it works now:** plays **once per browser** (`lifecraft.introSeen`); `?intro=1` replays it. **Skip is shown to everyone.** If autoplay with sound is blocked, a "Tap to begin" button starts it. The 720p file (`assets/intro-720.mp4`, 5 MB) is used and only downloads when it plays (Dec 23 lean load pass).
- **Older decisions:** October: play on every visit, skip only in `?dev=1`. Both were replaced.
- **Where:** `intro.js`.
- **Left (🟡 from Ko's Dec 6 list):** finish the intro with in-game clips.

### 3. Character creation 🟢 live
- **Options:** name, one of 5 classes (Necromancer, Sorcerer, Assassin, Barbarian, Holy Knight), male or female.
- **Where:** `app.js` (`CLASSES_UI`, `openCreate`).

### 4. Own face on the character 🟢 live, finish requested 🟡
- **What:** front-camera selfie set onto the character figure ("Your face is on the figure").
- **Where:** `app.js` `takeSelfie()`.
- **Left:** Ko's Dec 6 list says "finish the option to put your own face on your character". A body-scan version is not in the code.

### 5. First-run tour 🟢 live
- Short guided tour with villager dialogue. Act 1 starts when the tour ends (J15 fix, dev3).

### 6 and 7. Load a saved character from the intro; sensor confirmation popup 🟡
- Both are on Ko's Dec 6 intro list. Not found in the code. Import save exists in Options (see 80).

## 3. Character, classes, skills and levels

### 8. Classes, pillars, stats 🟢 live
- 5 classes tied to 4 pillars (Mind, Body, Skills, Connect) and 5 stats (Might, Sight, Craft, Bond, Ward). The class shown follows the majority of worn pieces, otherwise Pathfinder.
- 10 class/sex figures with back views for the third-person camera.
- **Where:** `engine.js`, `mapsprites.js`.

### 9. Skill tree and talents 🟢 live
- Per-class skill layouts, one talent point per level, prerequisites enforced (for example North Star needs Iron Will).
- **Where:** `app.js` `viewSkills()`, `engine.js`.

### 10. Branching skill tree and reworked moves 🟡
- From Ko's Dec 6 list ("a branching skill tree and reworked moves, Necro and others"). Not built.

### 11. XP curve and levels 🟢 live
- `xpToNext = floor(100 * max(1, level)^1.15)`, several level-ups from one reward, level cap 100. Attunement gives +15% XP on a matching pillar.
- **Where:** `engine.js`.

### 12. Shadow Self gates 🟢 live; 🟦 being replaced by Mirror Duels (111)
- Current game: at levels 10/25/40/60/80/100 level-ups pause at an uncleared gate, XP past it is banked, and beating your Shadow (a mirror fight) releases it. Nothing is lost.
- 🟦 **Plan change (Ko, Jan 1, 2027):** every Shadow Self gate, at levels 10/25/40/60/80/100, is being replaced by a Mirror Duel (111). This is a plan only: the current game still has Shadow Self. Keep saved progress and banked XP; nothing is lost. The duel starts only when the player taps.
- **Note:** the October checklist also lists "Shadow Self nemesis" as "stays out". The gate version is in the game; the punitive nemesis idea stays out.
- **Where:** `battle.js`, `SHADOW-SPEC.md`.

### 13. Free-roam HP and potions 🟢 live
- Health starts at 80 and regenerates 1 point every 3 seconds outside battle. Potions are in the Satchel with the Battle Record and Scares setting. Haptics toggle (`lifecraft.vibrate`).
- **Where:** `battle.js`.

### 14. Dev console and level-up tool 🟢 dev3
- Manual level-up and cheats for testing. Ko (Dec 6): dev3 only, no way to open it live. Live `cada1bbd` ignores `?dev=1` and leftover flags (`devConsoleAllowed()`).
- **Where:** `dev/levelTool.js`, `app.js`.

## 4. Gear and inventory

### 15. Gear slots, ladders, runes, rings, torcs 🟢 live
- Slots: head, chest, hands, weapon, feet, relic. Armor ladders every 10 levels to 100. Level and skill gates keep a piece instead of destroying it. Eleven runes, three sockets. Rings and torcs with buffs.
- Borrowed names (for example Horadric) were renamed to original names (PR #4).
- **Where:** `engine.js`.

### 16. Random gear 🟢 live
- Every gear or jewel drop is its own copy: item level from 10 below to 10 above the player (Ko, Oct 18), rarity Common to Mythic, rolled stat lines. Boss drops are Epic or better. Old saves migrate.
- **Where:** `battle.js`, `engine.js`, `GEAR-RANDOM-SPEC.md`.

### 17. Diablo-style backpack and paper doll 🟢 live
- Backpack grid with rarity frames and item level, paper doll of worn slots and rune sockets, tooltip with every attribute and green/red deltas against the worn piece. Sort: Newest, Best upgrade, Rarity, Slot.
- **Where:** `gearui.js`.

### 18. Armoury sort speed 🟢 dev3
- Sorting used to freeze the game (Ko, Dec 8). Fixed in `42d9a29a1` (J1). PR #19 for the same fix is still open on GitHub.

### 19. Armour shows on the character 🟦
- Ko (Dec 8): whenever the player changes anything on the character, the visible character updates with every armour piece. Today the figure is picked only by class, gender and level. Queued as J8.

### 20. Stash organisation, gear tiers, dyes, better-gear prompt 🟡
- From Ko's Dec 6 list: clearer organisation, managing many items at once, richer item art and wear previews, a gear tier every 10 levels with variations, a better name for "Armor cosmetic" plus level-based dyes and styles, and a prompt when a bag item beats the equipped one. Not confirmed built.

## 5. Quests

### 21. Quest board 🟢 live
- Six suggested starts across the four pillars, forge your own quest, types Daily, Weekly, Main and Personal, pin a next move, set aside (history kept). Completing grants XP and gold.
- **Where:** `app.js`, `engine.js`.

### 22. Manual "I did it" completion 🟢 live
- Ko (Dec 6): keep the manual button so lazy days still complete quests and earn loot. A sealed cache can be finished by place, motion or manual record.

### 23. Optional sensors 🟢 live
- Place fix, motion seal, magnetic compass and camera AR claim are optional; declining leaves manual record and costs nothing. Options has toggles for place, motion and camera.
- **Older conflict:** an old note said "sensors only". Ko kept manual completion on Dec 6.

### 24. Quest guidance 🟢 live
- Ko (Oct 22): show in third person where to go for each quest, specific to that quest. Each active quest gets its own coloured light beacon, path and tracker; the mini-map shows roads, quest marks and the trail.
- **Where:** `questguide.js`.

### 25. Per-quest-type cues 🟢 live
- Different map cues per quest type (meet, reach and so on). **Where:** `questcues.js`.

### 26. Quest log with cross-offs 🟢 dev3
- Finished Act 1 quests show crossed off in the log (`.act1-log li.done`).

### 27. Away loot along the real route 🟦 (loot frozen)
- Ko (Dec 6): with sensors and location on, loot along the player's real logged route is collected while away (a trip to the bank and back can sweep up many items), delivered as one notification and one loot chest with an opening animation and sounds. Needs caps, rarity balance and battery-friendly background location.
- Not built. Loot is frozen since Dec 13, so this waits for Ko.

### 28. Silent auto-loot and mass pickup on return ⛔
- Asked for on Dec 13, then rejected for now. Away loot (27) stays the decided design.

## 6. Story

### 29. Life story 🟢 live
- The player's real life as the main quest: Origin interview, Calling and arcs, life chapters, Chronicle pages, Hall of Deeds relics, Book of Your Year, Legends, Place lore. Saved in `lifecraft.story.v1`.
- **Where:** `story.js`.

### 30. Act 1 Good and Evil story 🟢 dev3
- **What:** Ko's main story plan (Dec 6): after character creation and intro choices, the player's real location starts a first quest at a nearby real place; Good and Evil lanes have different NPCs and quests; the saga mixes fact and fiction.
- **How it works:** data-driven story pack. 6 main and 5 side quests per lane. Good lane NPCs: Alden Reed, Maren Quill, Dorran (story versions renamed from Warden, Sera and Brann, J17, Ko Dec 13), Tamsin, Malvane. Evil lane NPCs: Vexa, Corvin, Rook, Skarn, Ixara. Pennywhistle gives the first quest in both lanes.
- Real places keep their real name and gain a story alias (park becomes Whispering Grove, library Lantern Library, and so on). GPS off or nothing within 2 km falls back to a labelled "Broken Village lantern" 180 m away.
- Main story NPCs and quests show at any karma; only optional side content is lane-gated (J20). Act 1 NPCs stay anchored in place (J21). Startup errors are logged (J18).
- Text only, no voice-overs.
- **Where:** `story-act1.js`, `story-engine.js`, tests `tests-act1.mjs`, `tests-karma.mjs` (185 and 37 checks pass on Dec 23).
- **Left:** Ko's phone test of Act 1 on dev3; helper side-quest PRs reviewed before dev3.

### 31. Good/Evil meter and appearance 🟢 dev3
- Ko (Dec 13): a visible meter, it affects appearance, it ships with Act 1, and it is built into all quest choices.
- Karma runs from -100 to 100 in 7 stages: Villainous, Wicked, Shady, Neutral, Kind-ish, Good, Saintly. Each stage has an appearance (tint, aura, eyes, outline). Every quest and choice has a required karma value.
- **Where:** `story-engine.js` (`STAGES`, `appearanceForStage`), `story.css` (`.karma-meter`).
- **Left:** art for Good and Evil looks on every character (story map phase 7).

### 32. Pennywhistle the Crier 🟢 dev3 (text), cameos 🟦
- Ko (Dec 6): a creepy old male town crier, an original character; lots of lines; random funny cameos at most once or twice every 4 hours of play, with an off option.
- In Act 1 Pennywhistle is a text NPC and gives the "Hear the Daily Raven" news side quest.
- **Unconfirmed:** random cameo appearances and the off option were not found in the code.

### 33. Acts 2 to 4, finale, after level 100 🟦
- Act 1 levels 1 to 24, Act 2 25 to 49, Act 3 50 to 74, Act 4 75 and up, finale in the player's real surroundings in 3D. Both lanes written to level 100, then a harder replayable continuation. Main quests spread over real places, about 50 km of travel in total.
- 🟦 Every Shadow Self gate is being replaced by a Mirror Duel (111) (Ko, Jan 1, 2027): level 10 in Act 1, 25 and 40 in Act 2, 60 in Act 3, and 80 and 100 in Act 4. The duel starts only when the player taps.

### 34. Login spawn choice 🟦
- On login: continue where you left off, random spot on the map, random teleporter in your region, or anywhere in the world. Needs logins (81).

### 35. Story overlays by level 🟡
- Proposed: broken village (1 to 24), jungle city (25 to 49), snowy Alps (50 to 74), beach (75 and up), real place in 3D (finale). The order waits for Ko's OK. Today's level overlays are the demon lords (40).

### 36. NPC voice recordings ⛔ for now
- Dec 6: Ko planned to record NPC voices from voice sheets (gender, portrait, format, length). Dec 13: Act 1 and NPCs are text only, no voice-overs. The text-only rule is current.

## 7. Map and world

### 37. Real-map 3D world 🟢 live
- OpenStreetMap data drawn as a dark-fantasy 3D scene: painted 2.5D billboard buildings, trees and props, terrain by map tag, rural Alberta scenery (fields, fences, barns, pumpjacks, grain elevators as gothic towers). Real buildings appear as matching themed objects. NPCs stand around as villagers in simple tunics and cloaks.
- **Where:** `realm3d.js`, `buildings25d.js`, `sprites25d.js`, `rural3d.js`, `terrain3d.js`, `mapwalk.js`, `ambient3d.js`.

### 38. GPS follow and fallback 🟢 live
- The map follows the player's real position. With location off, the start is a default spot in Mill Woods, Edmonton. Map cells are cached for repeat visits.

### 39. Third-person view and chase camera 🟢 live
- Zooming in tilts into a third-person view behind the player with a chase camera that follows heading or compass.

### 40. Demon-lord overlays by level 🟢 live
- Lucifer from level 1, Beelzebub from 25, Leviathan from 50, Asmodeus from 75 (`assets/overlays/index.json`, `overlay3d.js`).

### 41. Street names toggle 🟢 live
- Street names can be hidden (`lifecraft.streetNames`).

### 42. Random spawns 🟢 live
- Ko (Oct 18): hordes, chests and loot caches spawn randomly everywhere; caches are rarer. Spawns are fixed per ~250 m grid cell and 3-hour window, only on walkable ground. Area control (65) uses the same cells.
- **Where:** `app.js` (`SPAWN`).

### 43. Haunts 🟢 live
- Random spooky events: window face, shadow runner, raven flock, ground hands, red eyes, headless rider, ghost wagon, elevator scream, whisper, cursed lantern, mimic, pumpjack, wisp. Some are lootable and give loot at or below the player's level. Scares setting applies.
- **Where:** `haunts.js`, `hauntloot.js`.

### 44. Ravens 🟢 live
- Animated flocks near rare or better chests. `ravens3d.js`.

### 45. Full mini-map 🟦
- Ko (Dec 8): everything on the overhead view also appears on the third-person mini-map, marked by tall translucent colour-coded beams. Today the mini-map shows roads, quest marks, the trail and horde dots. Queued as J6.

### 46. Bigger chests, colour glows, tall beams 🟦
- Ko (Dec 8): in third person, chests bigger with a glow visible further away, glow colours for different finds, tall see-through beams. Queued as J7. 🟡 Ko still needs to choose the beam opacity.

### 47. Real-world 3D finale 🟦
- The last overlay builds the player's actual surroundings in 3D from map data.

## 8. Movement

### 48. Movement 🟢 live
- On-screen 4-way D-pad (12 m steps), arrow keys and WASD (hold to walk, diagonals), tap to move, and live GPS. All available to every player.

### 49. D-pad / movement style options 🟦
- Ko (Dec 6): keep the current pad as one option and offer several movement-pad styles in Settings and once after character creation, based on popular mobile layouts. Spec written (`DPAD-OPTIONS-SPEC.md`), not built.

## 9. Battles

### 50. Turn-based horde battles 🟢 live
- Strike, Guard, class move, potions, Leave. Hordes have traits; 8 horde rosters plus lords. A win gives gear and XP; a loss takes nothing. First-fight tutorial and Battle Record. Horde battles use a more 3D presentation.
- **Where:** `battle.js`, `combat-sim.js`, `battle.css`.

### 51. Battle start rules 🟢 dev3
- Dec 6: no enemy attacks or timers until the player's first attack. Dec 12: walking near a horde never starts a battle. Dec 13: a battle starts only on a direct tap on the horde or its red mini-map dot, from any distance (the 10 m gate was dropped). J16 removed the near-tap fallback so ground taps walk.
- Live `cada1bbd` predates these fixes.

### 52. Weekly demon-lord boss 🟢 live
- Lucifer, Beelzebub, Belial and Leviathan rotate by ISO week; beatable once per week.

### 53. Battle repair 🟢 dev3, 🟡 phone test
- Dec 13: Ko said battles don't work at all. Repair commit `c3e714806` restored repaint, busy/queue state, 50 m auto-pickup and ranges; horde taps from any distance followed. 🟡 Ko's phone test is still needed; the dev3 test had to lower enemy health because a level 20 character kept losing.

### 54. Glitchy battles 🔴
- Ko (Dec 8): battles are super glitchy. Partly improved by the Wave 1 DOM patching. PR #18 (J3, battle screen patched in place) is open and not in master.

### 55. Bigger patrolling hordes 🟦
- Ko (Dec 8): in third person, hordes bigger, several monsters moving independently and patrolling small areas, so the player can attack one to three. Today hordes show up to 3 creatures around a static camp.

### 56 and 57. Third-person real-time battles; keep turn-based 🟦
- Battles move toward third-person style (Ko, Dec 8). Ko (Dec 12): turn-based stays a player-selectable option beside third-person battles until Unity or Unreal. The master plan sketches a headless combat sim, patrol AI and a chase camera.

## 10. Stalkers and bestiary

### 58. 30 Stalker ambushes 🟢 live
- 30 original ambush enemies filtered by time of day and place. Scares setting Off/Low/Medium/High (`lifecraft.scares`) controls chance and gaps, with jump-scare flash, shake, sting and haptic, softened under reduced motion. A win gives Rare+ gear with double XP and gold; a loss costs nothing.
- Ko (Dec 6): all 30 stay, none removed or renamed.
- **Where:** `battle.js` (`STALKERS`), `STALKERS-SPEC.md`.

### 59. Bestiary / codex 🟢 live
- 4 lords, 32 horde enemies and 30 Stalkers. Met entries show portrait, name and lore; unmet ones are silhouettes. Opened from the Satchel.

### 60. Stalker collection and "Ready to fight?" 🟡 partly built
- Ko (Dec 6) asked for a menu collection (faces hidden until found, crossed out once defeated), repeat ambushes, a jump scare followed by a ready-to-fight prompt, and a scare-strength setting with full, softer and no-flash options; different Stalkers in different conditions.
- In the code today: the codex in the Battle Record shows unmet Stalkers as "? ? ?" and met ones with portrait, name and a "beaten/met" count (not crossed out). The jump scare shows the Stalker's name and intro line, then opens the fight; no "Ready to fight?" prompt was found. The Scares setting has Off/Low/Medium/High.

### 61. Stalker art 🟡
- Stalker art pass is queued; waiting on the next art batch.

## 11. Loot

### 62. Loot drops, caches and reward ritual 🟢 live
- Field caches and chests, reward plate with clash frame, XP count and chime. Drops can be armor, weapon, rune, ring, torc, quest item or a quest.

### 63. 50 m auto-pickup 🟢 dev3 (frozen)
- Walking within 50 m of a field cache picks it up. Frozen by Ko on Dec 13.

### 64. Glitchy loot pickup 🔴
- Ko (Dec 8): collecting loot is super glitchy. Partly improved in Wave 1. PR #17 (J2) is open and not in master. Loot freeze limits changes.

## 12. Territory and world extras (Dec 23)

### 65. Area control 🟢 dev3, flag button overlap fixed 🟢
- **Ko (Dec 23):** players kill the spawned hordes of an area and gain control of it, shown on the map with a colour and name. "Guilds and players alike."
- **How it works:** the map is split into the 250 m spawn squares. Beat every spawned horde in a square (1 or 2) to control it; partial progress shows as "1/2". The square fills with the player's colour and shows the owner's name. A flag button opens "Your territory" with 6 colours (Azure, Crimson, Emerald, Gold, Violet, Teal) and the count of controlled areas. Up to 30 nearby areas are drawn. Saved in `state.lcAreas`; survives reload.
- **Limits:** solo and local only. The owner record already allows a guild owner later. If a square has 2 hordes, both must be beaten before the 3-hour respawn.
- 🟢 The flag button overlapped the zoom-out button on dev3 (build `416f9600`). Fixed: the button moved to right:64px, bottom +296px (`bcb0d545`, merged to `master` as `468ef4a4`) and deployed to dev3 (build `468ef4a4`, 12:39 PM Dec 23). Checked on dev3 at 412x915: a real zoom-out click worked and zoom went from 16 to 15. Helper item J25 adds a test.
- **Where:** `world-extras.js` (area control section), `tests-areas.mjs`.

### 66. Territory marks on landmarks 🟢 dev3
- Public landmarks within 250 m of a beaten horde get a mark: flowers and lanterns on the Good side, skull flag and mist on the Evil side. Up to 24 marks. Local only. `world-extras.js`.

### 67. Campfire cooking 🟢 dev3
- Campfires at the 3 nearest public parks. Roast a potion drop into a trail snack: a 10-minute buff, plus a funny local rumour. `world-extras.js`.

### 68. Secret traveling merchant 🟢 dev3
- One public park per day within 3 km. Only appears for strong karma: sky-wagon peddler at +35 or more, shady smuggler at -35 or less. Sells charms for gold. `world-extras.js`.

## 13. Guilds and social

### 69. Guilds today 🟢 live, local mock
- Open halls (Hearth, Forge, Road), one click to join, found a hall, leave at no cost, shared guild quest that pays every member, no ladder, mark a friend by name. Sample players (Mara Voss, Jon Hale) are marked as samples. Stored in `lifecraft.commons` in the browser.
- **Where:** `app.js` (`viewGuilds`, `hall()`).

### 70. Complete guild redesign 🟦
- Ko (Dec 23): "the whole guilds thing is completely wrong so far and needs to be revisited entirely", exploring widely used guild systems and upcoming trends. A redesign plan was written.
- **Ko's direction (Dec 23):** all guilds are created by players, each with its own priorities and team values, like real life. A guild's tasks and rewards are based on those values, with good and evil in mind.
- **Lily's proposal for how it works:** the founder picks up to three priorities from a list (fitness and walking, helping others, horde hunting, holding territory, exploring, trading and crafting, learning, creativity, friends and family), a Good, Evil or Neutral side, and a motto. The mission board fills with ready-made tasks that match. Each task moves the Good/Evil meter, and Evil tasks are in-game mischief only, never real-life harm. Rewards match the values too: XP, gold, titles, banner pieces and guild perks; any loot waits for the loot freeze to end. The leader can change priorities once a month. Anyone can join a guild whatever their own meter says.
- **Rest of the plan (Lily's):** the made-up halls and members and the tap-for-XP button go away; join by code or QR; leader, officers and members; banner and colour; shared territory with a monthly reset; ready-made chat phrases, name filter, report and block. Going ahead on this basis unless Ko changes it.

### 71. Guild festivals 🟦
- Ko (Dec 8): real-calendar festival events for guilds; finishing them unlocks freshly generated full festive armour sets with matching weapons and items; wearing the full set and finishing all of that holiday's quests grants super buffs. Queued as J9. Guild progress is local-only until a server exists.

### 72. Third-person, interactive guilds 🟡
- From Ko's Dec 6 list: guilds shown in third person in the world, interactive guilds with custom options, guild buffs by level and guild, chat labelled local-only. Not built.

### 92. Other players on the map 🟦
- Ko (Dec 12): other players should see each other and interact with pets and players. Needs a real server; local-only until then.
- Ko (Dec 23): "Make sure other players are visible on the map and add each other". Real players replace the sample people. After logins (81); smooth live movement comes with Render.
- **Ko's decision (Dec 23):** everyone sees everyone who is online. Offline players disappear from the map.
- **Lily's safety defaults:** each player agrees once at sign-up before being shown, with a quick hide switch; people who aren't friends see the hero near, not on, the player's exact spot; hidden near home; block and report; no trail or location history kept.

### 94. Friends 🟦
- Ko (Dec 23): players add each other. Today "mark a friend" only stores a typed name on the phone.
- **Lily's proposal:** add by friend code, QR or by tapping a player on the map; the other player has to accept; friends can see each other's hero, level and pet; remove, block and report at any time. After logins.

### 95. Leaderboards 🟦
- Ko (Dec 23): "Leaderboards and stats". This replaces the older "no ladder" note.
- **Lily's proposal:** boards for friends, guild, local area and everyone; weekly, monthly and all-time; hordes beaten, areas controlled, quests finished, level, and Good and Evil. Players can opt out. Ranking never takes anything away and money never buys a place. Results are checked by the server, because saves on a phone can be edited.

### 96. Player stats page 🟦
- Ko (Dec 23): "Leaderboards and stats". **Lily's proposal:** one page with quests finished, hordes beaten, battles won, areas controlled, distance walked, pets, and the Good/Evil meter. A player's own stats can be built before logins; friends' stats come after.

### 97. Player vs player battles 🟦
- Ko (Dec 23): "Eventually pvp battling options". Later, after logins and live play.
- **Lily's proposal:** tap a player to challenge them, and the fight starts only if they accept. Friendly duels first, then ranked and guild vs guild. The loser never loses XP, gold, levels or gear.

### 98. Co-op and guild horde hunts 🟦
- Ko (Dec 23): co-op horde killing, and guilds team up to hunt hordes for extra loot. Later, after logins, the guild redesign and live play.
- **Lily's proposal:** players near the same horde can join one fight, still started by a direct tap; everyone who helps gets their own loot, plus a team bonus; guild hunts count toward guild areas and missions. The extra loot waits until Ko lifts the loot freeze.

### 99. Guild and friend tasks and missions 🟦
- Ko (Dec 23): guilds and friends have options for tasks and missions.
- **Lily's proposal:** guild leaders and officers pick missions from a board that matches the guild's own values and Good/Evil side, see 70 (real-life quests, horde hunts, taking areas) and every member who helps is rewarded; friends can send each other a task or take one on together. Players choose from ready-made tasks, so nobody can send a stranger or a younger player somewhere unsafe. Nothing is lost for skipping one.

### 100. Trading and selling with friends and guildmates 🟦
- Ko (Dec 23): guilds and friends can trade and sell.
- **Lily's proposal:** swap items and gold on one screen where both players confirm; sell to just friends or just the guild, as well as on the public player market (76); a shared guild chest with a log of who took what. Real-cash sales go only through the player market and its rules. Needs server-tracked item ownership so items can't be copied.

### 101. Overlay Bridge Trolls 🟦 (🟡 bonus loot waits on loot unfreeze)
- Ko approved (Dec 25, 2026), from the Dec 25 brainstorm. Real public footbridges and walkways on the map can spawn goofy, overlay-themed bridge trolls, for example a mud-splattered grump in the broken village or a sunburned crab-troll on the beach.
- Players can charm a troll for a Good-life blessing, or shove it off the bridge for Bad-life bonus loot. Playable in person or with the arrows.
- 🟡 The Bad-life bonus loot waits until Ko unfreezes loot. Each choice carries its good or evil karma change.

### 102. Talking Gear 🟦
- Ko approved (Dec 25, 2026), from the Dec 25 brainstorm. Rare sentient weapons and trinkets drop short, funny one-liners during fights and walks, for example a righteous golden sword scolding Bad-life choices, or a sarcastic skull-staff groaning when you help someone.
- Text only, no voice-overs.

### 103. Traveler Blessing Stones and Prank Capsules 🟦 (🟡 gold stash waits on loot unfreeze)
- Ko approved (Dec 25, 2026), from the Dec 25 brainstorm. At any public park, trailhead or monument, players can leave a safe preset note for the next traveler.
- Good-life players plant a blessing stone that heals whoever finds it. Bad-life players bury a prank capsule that turns the finder's head into a glowing pumpkin for five minutes, with a small gold stash inside.
- 🟡 The gold stash waits until Ko unfreezes loot. Notes are preset choices only, so nothing unsafe or personal is left for others.

### 104. Story implemented next 🟢 Act 1 + defeat quest battle hooks on dev3 (Act 2 next)
- Ko (Dec 25, 2026, 6:31 PM): the story needs to be implemented next, even without voices, so the game has a real purpose. NPC dialogue stays text only, no voice-overs (36 stays off).
- Builds on Act 1 (30, on dev3) and continues with Acts 2 to 4 (33). Every quest choice keeps its good/evil karma value.

### 105. More visible loot chests in third person 🟦 top priority next
- Ko (Dec 25, 2026, 6:31 PM): loot chests need to be more visible in third person. Visual visibility only: loot drops, the 50 m auto-pickup and the loot popup stay as they are (loot is frozen).
- Extends 46 (bigger chests, colour glows, tall beams).

### 106. Third-person light beams on loot and hordes 🟦 top priority next
- Ko (Dec 25, 2026, 6:31 PM): in third person, beams of light emanate from loot and from hordes, slightly taller than the visuals of the houses.
- Loot beams: goldish. Horde beams: purple/reddish.
- Extends 46. Beam look only; loot itself stays frozen.

### 107. True hordes with much larger numbers 🟦 top priority next
- Ko (Dec 25, 2026, 6:31 PM): hordes must be allowed to be HORDES, with much larger numbers of enemies.
- Battles still start only on a direct tap on the horde. Extends 55 (bigger patrolling hordes).

### 108. Skill tree overhaul with usable unlockable attacks 🟦 top priority next
- Ko (Dec 25, 2026, 6:31 PM): the skill tree needs a major overhaul, with way more options and gainable attacks for every player.
- Each unlocked attack visually and physically shows in combat and the world, and the player can actually use it, so gaining it feels like a brand-new dopamine rush.
- Builds on 9 (skill tree today) and 10 (branching skill tree and reworked moves).

### 109. Library Spellbooks and Forbidden Tomes 🟦
- Ko approved (Jan 1, 2027), from the Dec 26 brainstorm. Public libraries lend a 24-hour spellbook that gives a temporary bonus skill. Good-life players get helpful guardian charms; Bad-life players steal chaotic forbidden tomes from the restricted shelf before a grumpy phantom librarian notices.
- Mini-game: steal the book or pick a book. Choosing a book is a quest choice with a good/evil karma change.
- Needs accurate animations and its own fun little mini-game (Ko, Jan 1, 2027).

### 110. Transit Caravan Stops 🟦
- Ko approved (Jan 1, 2027), from the Dec 26 brainstorm. Real public bus stops and train stations become caravan stops themed to each overlay, like a rickety mule wagon in the broken village, a vine gondola in jungle city or a dogsled post in the Alps. Players fast-travel between stops they have discovered, with a surprise road encounter along the way.
- Any battle from a road encounter starts only when the player taps. Every quest choice carries a good/evil karma change.
- Needs accurate animations and its own fun little mini-game (Ko, Jan 1, 2027).

### 111. Mirror Duels (replacing shadow-self battles) 🟢 on dev3 (Jan 1, 2027)
- Ko approved (Jan 1, 2027), from the Dec 26 brainstorm. Every Shadow Self gate (levels 10/25/40/60/80/100) is being replaced by a Mirror Duel (Ko, Jan 1, 2027; see 12). At each of levels 10/25/40/60/80/100, a glowing mirror portal opens at a nearby public fountain or plaza. The player duels their opposite-morality twin: a haloed hero if the player is Bad, or a horned menace if the player is Good.
- Reward: a unique title and a cosmetic aura. The battle starts only when the player taps. Keep turn-based mode as an option; nothing is lost on defeat. Every quest choice carries a good/evil karma change.
- Needs accurate animations and its own fun little mini-game (Ko, Jan 1, 2027).

### 112. Escort quests 🟦 (🟡 any new loot drops wait on loot unfreeze)
- Ko approved (Jan 1, 2027), from the Jan 1 brainstorm. One merged escort feature. An escort follows the player about 1 km between two public spots, like a park and a library, and makes funny comments about the landmarks along the way (text only, no voice-overs). The escort can be a lost little ghost or baby dragon; a baby version of a companion pet, which the player unlocks for free in-game by finishing the quest; or a mini Stalker.
- Returning the mini Stalker to its Stalker leads to a Stalker battle; on arrival, the player taps to begin. All 30 Stalkers stay. Rewards depend on whether the player was kind to the escort (good karma) or used it as bait (evil karma). Every quest choice carries a good/evil karma change. 🟡 If any reward adds new loot drops, that part waits until Ko unfreezes loot.
- Needs accurate animations and its own fun little mini-game (Ko, Jan 1, 2027).

### 113. Walk-forged weapons with rune level-ups 🟦 (🟡 any new loot drops wait on loot unfreeze)
- Ko approved (Jan 1, 2027), from the Jan 1 brainstorm. A weapon grows with the real distance the player carries it, gaining visible glowing rune levels every few kilometres. At 10 km the player can engrave a name on it, so a rusty starter weapon becomes a legendary blade.
- This is gear progression built on weapon growth and runes (15). Earned levels and runes are never lost. Every quest choice carries a good/evil karma change. 🟡 If any part adds new loot drops, that part waits until Ko unfreezes loot.
- Needs accurate animations and its own fun little mini-game (Ko, Jan 1, 2027).

### 114. Monster hockey 🟦 (🟡 bonus gold waits on loot unfreeze)
- Ko approved (Jan 1, 2027), from the Jan 1 brainstorm. A quick arcade hockey mini-game at real public outdoor rinks and sports fields. The opposing team can be cheating goblins or any of the game's current monsters, themed to each overlay.
- Good-life players win fair (good karma); Bad-life players can trip the goalie for bonus gold (evil karma). Every quest choice carries a good/evil karma change. 🟡 The bonus gold waits until Ko unfreezes loot.
- Needs accurate animations and its own fun little mini-game (Ko, Jan 1, 2027).

## 14. Pets and mounts

### 73. 50 familiar pets 🟦
- Ko (Dec 8): 50 pets to find, collect and choose from, matched to classes, with stat boosts that differ by level. Pets walk with the player, collect chests and caches within a distance, find secrets and dungeons and alert the player; found secrets stay on that player's map. Pets run to loot and are interactive.
- Ko (Dec 12): pets assist in horde battles, show health bars, level up to 50; when a pet opens a chest the player sees it opened as if they found it.
- Queued as J10 (data and UI). Pet art not started.

### 74. Mounts 🟦
- Idea moved into the plan: one mount per map overlay (hay cart, giant beetle, shaggy yeti, sea turtle), faster movement. Queued as J14.

## 15. Market, payments and tips

### 75. Market stall today 🟢 live, local mock
- "Player stall": listings show a real-cash price and a gold price (cash × 50); the button spends gold only; no card is charged. Players can list up to 6 owned pieces. Local only.
- **Where:** `app.js` `viewMarket()`.

### 76. Player market: seller sets price and currency 🟦 approved
- **Ko (Dec 23):** when a player posts an item, they set its price and choose in-game gold or real cash for that listing. Listings appear on a player market visible to everybody. The regular market keeps regular items and is where players sell back to the game for gold. Players may sell rare or other items for real cash and earn from the game.
- **Cut:** the developers get 15 to 25% of every player sale for real money (Dec 23). Older: 10 to 15% (Dec 6).
- **Approved plan ("Solid plan", Dec 23):** gold listings open first; real cash turns on only after server-tracked item ownership, Stripe and lawyer approval; $1 minimum cash listing; sellers cover the card fee; real money never buys a chance at loot.
- Built after logins (81). Ko needs to sign in to Stripe again.

### 77. Fixed $3.00 CAD or 600 gold ⛔
- Ko's 11:52 AM Dec 23 idea of a fixed price, replaced minutes later by seller-set prices (76).

### 78. Ko-fi tip link 🟢 dev3
- Ko (Dec 23): Ko-fi links for tips. "Support LifeCraft on Ko-fi" is in Options and on the privacy page, labelled optional and never changing the game.

### 79. Pet looks and monthly supporter pass 🟦
- Ko (Dec 23): real money buys pet looks and a monthly supporter pass, plus store items posted by the game or players (76). After logins.

## 16. Saves, logins and privacy

### 80. Local save, export and import 🟢 live
- Save in `localStorage` (`lifecraft.v1.sanctum`). Export save; Import save reads an exported file, validates and sanitizes it, caps size and gold/XP, keeps one backup slot (`lcRestoreSave()`). Old saves are kept.

### 81. Logins and cloud saves 🟦
- Ko (Dec 23): players' games need to save and players need logins; sign in with Google or email, saves tied to the account. Queued after current work, dev3 only. Ko will need to set up a free Google developer login.
- Ko (Dec 23): accounts and saves run on Supabase; Render comes later, for live multiplayer (92).

### 82. Options and privacy 🟢 live
- Options: name, sound and music, motion and glow, reminder preference, sensor toggles, export/import, clear sensor grants, new game, reset, Ko-fi link. Privacy page: saves stay in the browser, camera/location/motion optional, no ads, no tracking.

## 17. Sound and art

### 84. Sound and music 🟢 live
- SFX and music gated by the sound option. `sound.js`, `assets/audio/`.

### 83. Personal music 🟡
- From Ko's Dec 6 list: an option to play your own songs. Not built.

### 85. Painted 2.5D art 🟢 live, gaps 🟡
- Ko (Oct 18): 2.5D everything, painted billboard sprites for monsters, player, NPCs, chests, buildings, trees and props. Gaps: PBR textures not wired into `realm3d.js`, avatar back too dark, missing views, haunt FX, unique armour art per band.

### 86. Pixel-art polish and animated crows 🟡
- From Ko's Dec 6 list. Crow wing bug was also reported.

## 18. Performance

### 87. Loading speed and smoothness 🔴
- Oct 22: load much faster. Dec 6: loading is "unbearable", performance is the number one priority. Dec 23: fix loading time at the lowest usage.
- Done so far: deferred scripts, phone normals skipped, cache-first service worker, IndexedDB map cells, lean load pass (intro preload metadata, hold 2D UI art until map data).
- Reference: phone time-to-playable about 7.5 s on Dec 6. The Wave 1 plan target was under 3 s.
- Dec 23, `e431eae01`, on dev3: on-screen tiles load first, the rest wait for the first map data or 4 s, and the first map cell is requested early. Local slow-phone tests: returning player 15.5 → 12.8 s (median of 3 runs each); new player 23.2 → 20.3 s (1 run before, 3 after, so less certain).
- Still 🔴: it is not yet near the under-3-second target.

## 19. Later phases and ideas

### 88. Living world 🟦
- Ko (Dec 6): real weather, day and night, and landmark spirits or guardians; befriending gives strong stacking buffs; equally strong Bad-path relics.

### 89. Real-world dungeons 🟦
- Later phase: dungeons at safe public spots (eateries, public parking garages, civic buildings), new armour sets and loot, difficulty up to Expert, an Expert Edmonton Remand Centre dungeon entered from the map, never by hanging around the real building; cartoon "trap house" dungeons never tied to real addresses.

### 90. Queued ideas 🟦
- Bard ballads (J13), footprint trails (J11), NPCs who remember (J12), history bosses, co-op lantern walks (local-only first). These began as suggestions and were put on the helper queue.

### 91. Fishing, bounties and statues, daily riddle 🟡
- Suggested ideas, waiting on Ko.

Other suggestions on the story map, not decided: safety rules for real places, quest markers with walking paths, redemption or fall arc, lore journal, rival players as story enemies, home-base mode, crow familiar, postcard photo mode.

## Build order (current)

0. 🟦 **Top priority next (Ko, Dec 25, 6:31 PM):** implement the story, text only (104); more visible loot chests in third person (105); third-person light beams slightly taller than the houses, goldish for loot and purple/reddish for hordes (106); true hordes with much larger numbers (107); skill tree overhaul with usable unlockable attacks for every player (108).
1. 🔴 Bugs and speed first: more loading speed (first gain on dev3 Dec 23), loot and battle glitches (PRs #17, #18). (The flag-button overlap is fixed on dev3 🟢.)
2. 🟡 Ko's phone test of dev3 (Act 1, hordes, area control).
3. 🟦 Logins and cloud saves (dev3 only).
4. 🟦 Friends, friend tasks, stats and leaderboards, then other players on the map (live movement with Render).
5. 🟦 Guild redesign: player-made guilds with their own values, after logins.
6. 🟦 Pet looks, supporter pass, trading and player market, after logins.
7. 🟦 Pets, festivals, third-person battle work, D-pad options, Stalker art, helper queue J6 to J14.
8. 🟦 Later: PvP and co-op horde hunts, living world, real-world dungeons, native/engine track.

## Decisions log

| Date | Decision |
| --- | --- |
| Oct 18 | 2.5D everything. Hordes, chests and caches spawn randomly; caches rarer. Drops may be up to 10 levels above the player. |
| Oct 20 | Build `46ed3293` went live. |
| Oct 22 | Quest guidance in third person; load faster. Diablo-style backpack and compare. |
| Oct 29 | LifeCraft paused; resumed Nov 20. |
| Dec 6 | Live set to `cada1bbd`; dev console dev3 only. Performance is top priority. Battles wait for the player's first attack. Keep manual quest button; away loot along the route. Gold and cash markets side by side, 10 to 15% cut (later changed). Pennywhistle recast. 13+ with subtle humour; cool and menacing tone. All 30 Stalkers stay. D-pad style options. Main story plan. Living world. Real-world dungeons later. |
| Dec 8 | Bigger glowing chests and beams; bigger patrolling hordes; third-person battles; armour shows on character; mini-map parity; festivals; 50 pets. Battles, loot and Armoury sort are glitchy. |
| Dec 12 | Turn-based stays an option. Hordes tap-to-engage. Pets help in battle, health bars, level 50; other players visible. |
| Dec 13 | Battles only on direct horde tap, any distance. Loot frozen. Story NPCs renamed. Act 1 text only. Good/Evil meter in all choices. |
| Dec 17 | Debug fixes J15 to J24 and J1 landed on master. |
| Dec 23 | Campfires, traveling merchant, territory marks. Area control with colour and name. Ko-fi link. Guilds to be redesigned. Logins with Google or email and cloud saves, on Supabase now with Render later for live multiplayer. Real money for pet looks, supporter pass and store items; 15 to 25% cut. Seller sets price and gold or cash per listing (fixed $3/600 replaced). Player market plan approved. Other players visible on the map, friends, leaderboards and stats. Everyone sees everyone who is online. Later: PvP and co-op/guild horde hunts for extra loot. Guild and friend missions, trading and selling. Players create all guilds, each with its own priorities and values; guild tasks and rewards follow those values, with good and evil in mind. |
| Dec 24 | Live site updated to match dev3 (PRs #20 to #33). Live multiplayer starts on Supabase Realtime instead of waiting for Render. Email sign-in and cloud saves are on dev3. Known bug: a second loot popup opens right after Keep. Work paused at 70% weekly usage. |
| Dec 25 | Ko approved all three Dec 25 brainstorm ideas: Overlay Bridge Trolls (101), Talking Gear (102), Traveler Blessing Stones and Prank Capsules (103). The loot and gold parts of 101 and 103 wait until the loot freeze ends. |
| Dec 25, 6:31 PM | Top priority next: implement the story even without voices, text only (104), plus four upgrades: more visible loot chests in third person (105), third-person light beams from loot (goldish) and hordes (purple/reddish), slightly taller than the houses (106), true hordes with much larger numbers (107), and a skill tree overhaul with more options and usable unlockable attacks for every player that show visually and physically (108). Plans only so far; loot stays frozen. |
| Jan 1, 2027 | Ko approved six ideas from Dec 26 and Jan 1: Library Spellbooks and Forbidden Tomes with a steal-the-book or pick-a-book mini-game (109); Transit Caravan Stops (110); Mirror Duels replacing every Shadow Self gate at levels 10/25/40/60/80/100 (111); merged Escort quests with ghosts or baby dragons, free baby companion pets, and mini Stalkers that lead to a tapped Stalker battle (112); Walk-forged weapons with rune level-ups (113); Monster hockey against goblins or any current monsters (114). Ko asked for accurate animations and a fun little mini-game for every one. Loot and new bonus gold stay frozen. Battles start only on a tap. |

## Not confirmed

- Whether the intro "load saved character" and sensor confirmation popup exist.
- Pennywhistle cameo timing and off option.
- Stalker collection cross-offs and "Ready to fight?" prompt.
- Current state of native hosts (Rust, Android, Windows, macOS).
- New-player loading time: only one timing exists from before the Dec 23 change.
