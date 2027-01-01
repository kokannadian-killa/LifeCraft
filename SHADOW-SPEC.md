# SHADOW-SPEC — Shadow Self XP gates (for Lily: engine.js / app.js hooks)

> 🟦 **Plan change (Ko, Jan 1, 2027):** the shadow-self battles at levels 25, 50 and 75 are being replaced by Mirror Duels (docs/FEATURES.md 111). The currently documented and implemented Shadow Self gates are at levels 10/25/40/60/80/100, not 25/50/75; the other existing gates are unchanged by this plan. This is a plan only: the current game still has Shadow Self. Keep saved progress and banked XP; nothing is lost. The duel starts only when the player taps. The rest of this file describes the current implementation.

battle.js implements the whole battle side: gates, XP bank, the mirror fight, rewards, banner, save state.
XP from **battle wins** is gated in battle.js. XP from every other source (quests, caches, places) is gated by a
3-second fallback in battle.js that moves levels/XP past the gate back into the bank. That fallback works,
but app.js may flash a level-up before it's reverted. Please add the hooks below so gating is seamless.

## Config: `HORDE_CONFIG.shadow`
`gates: [10, 25, 40, 60, 80, 100]`, `ahead: 1` (Shadow level = player + 1), `hpMult 1.8`, `atkMult 0.51`,
`atkLvlEase 0.09`, `mirrorEvery 3` (casts your class move back), `gearMirror 0.5` (copies half your gear bonus),
rewards `xpMult 4`, `goldMult 4`, `minRarity "Epic"`, final gate `finalRarity "Mythic"`, `finalTitle "Shadowbane"`.

## Save: `state.shadowGates` (versioned)
```js
{ v: 1, cleared: { "10": 1760000000000, ... }, tries: { "10": 2 }, bank: 1234, final: false | timestamp }
```
`LCBattle.shadowState()` normalizes/migrates it (missing or bad fields are filled in; nothing is dropped).

## API (window.LCBattle)
- `activeGate(user?)` → the lowest gate the user has reached but not cleared, or `null`.
- `shadowGateApply(user?)` → moves levels/XP past the active gate into the bank (idempotent). Returns banked XP.
- `shadowRelease()` → releases the bank (level-ups; stops again at the next gate).
- `openShadow()` → starts the Shadow fight. Banner `#lc-shadow-banner` / Satchel button use `[data-shadow-open]`.

## Requested hooks
1. **engine.js `completeQuest`**: right after `next.xp += baseXp + bonus` and before the level-up loop, call
   `if (typeof LCBattle !== "undefined" && LCBattle.activeGate) { LCBattle.shadowGateApply(next); }` and make the
   level-up loop stop at the gate: `while (next.xp >= xpToNext(next.level) && !(LCBattle.activeGate && LCBattle.activeGate(next) === next.level)) …`
   (or simply call `shadowGateApply(next)` after the loop). Same for any other XP grant.
2. **app.js level-up UI**: skip the "level up" fanfare when the gate held the level; show a toast
   "Your Shadow blocks the way past level N. XP is banked." instead.
3. **Optional map placement**: if you want a Shadow marker on the map, read `LCBattle.activeGate()` and draw a
   marker near the player that calls `LCBattle.openShadow()` on tap. battle.js shows a top banner, so this is optional.
