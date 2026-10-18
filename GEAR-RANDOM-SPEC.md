# GEAR-RANDOM-SPEC — randomized gear drops + rarity visuals (for Lily: engine.js / app.js)

battle.js already randomizes **battle loot** (`winBattle` → `randomizeDrop(result.chest, state.level)`) without editing
engine.js/app.js. These changes are needed so that **all** drops (caches, places, quests) and the inventory use it.

## 1. Item level rule
`ilvl = max(1, playerLevel + randInt(-10, +10))`, config `HORDE_CONFIG.loot` (`ilvlBelow:-10, ilvlAbove:10`).
**Ko decided (2026-10-18): drops may be up to 10 levels above the player.** MASTER-CHECKLIST §6 ("Loot stays at or
under the character level", also §6/§8 "Loot stays at or under level") conflicts and **needs Lily to update it**.
Catalog-gear equip rules in engine.js (`claimGear`, `item.level <= level`) are unchanged; above-level random drops only
carry their rolls (the base catalog piece is still level-gated by the engine).

## 2. Rarity tiers (weight, roll count, value multiplier)
Common 50/1/0.8 · Uncommon 26/2/0.9 · Rare 14/2/1.0 · Epic 7/3/1.1 · Legendary 2.5/4/1.25 · Mythic 0.5/5/1.4.
Existing names Common/Rare/Epic are kept; Uncommon/Legendary/Mythic are new. Boss drops: `rollGear(L, rng, {minRarity:"Epic"})`.

## 3. Stats (distinct per item, picked by weight)
| key | weight | value at item level L (u = 0.7..1.3, x rarity mult) | line |
|---|---|---|---|
| atk | 30 | round(atkCurve(L)*100/6*u) | `+12% Attack` |
| ward | 22 | round((1+L/12)*u) | `+5 Ward` |
| crit | 16 | round((1+L/40)*u) | `+3% Crit` |
| hp | 20 | round((4+0.6L)*u) | `+8 Max HP` |
| dodge | 12 | round((1+L/60)*u) | `+2% Dodge` |
`atkCurve(L)` = 0.15 → 1.15 (L10→L100, pow 1.3), exported as `LCBattle.atkCurve`.

## 4. Data schema (additive on the existing loot object)
```js
{ ...existing, ilvl: 37, itemLevel: 37, rarity: "Epic", randomized: 1,
  rolls: [{ k: "atk", v: 12 }, { k: "ward", v: 5 }, { k: "crit", v: 3 }],
  lines: ["+12% Attack", "+5 Ward", "+3% Crit"], buff: "+12% Attack · +5 Ward · +3% Crit" }
```
Interim storage done by battle.js: jewels keep `rolls` on the trinket object in `state.trinkets`; catalog gear is
stored by `baseItemID`, so rolls go to `state.gearRolls[baseItemID] = {ilvl, rarity, rolls}` (latest drop wins).

## 5. Requested engine.js / app.js changes
1. `engine.js generateLoot(user, quest)`: call `LCBattle.rollGear(user.level)` (or move rollGear into the engine and
   export `LifeCraftEngine.rollGear`) for GEAR/JEWEL drops and merge the fields above. Keep quest-item/quest drops as is.
2. Per-instance gear: `app.js keepDrop` stores GEAR by `baseItemID` in `state.owned`. Add `state.gearItems[uniqueItemID] = drop`
   and equip by `uniqueItemID` so two copies with different rolls are kept. `LCBattle.equippedRolls` already looks up
   trinkets by id; add a lookup in `state.gearItems` (or tell me and I'll do it in battle.js).
3. `engine.js totals(user)`: optionally add `rolls` totals as `stats.Ward += ward` and new `rollTotals`.
   Battle already applies them via `gearBonus` (atk/ward under the level caps; crit ≤15%, dodge ≤10%, max HP ≤50% of base).
4. Inventory / Armory display: show `ilvl` ("Item level 37") and `lines` one per line, under the item name.
5. Save migration (`gearVer: 1`, idempotent): items without `rolls` get one deterministic roll seeded from
   `uniqueItemID` (`mulberry32(hash(id))`) at `ilvl = item.level`, keeping their existing rarity; never remove stats.
   Move `state.gearRolls[baseItemID]` into matching `gearItems` entries, then delete `gearRolls`.

## 6. Rarity visual classes (battle.css, already shipped)
Add `lc-rarity lc-rarity-<tier>` (tier = common|uncommon|rare|epic|legendary|mythic, lowercase of `item.rarity`;
helper `LCBattle.rarityClass(rarity)` returns the string). Then:
- Item tiles / chips (Armory grid, Satchel, collection list): `lc-chip lc-rarity lc-rarity-<tier>` on the tile → border, gradient, glow, shimmer (rare+).
- Item name text: wrap in an element and use `color: var(--rc)` (vars `--rc` colour, `--rg` glow, `--rb1/--rb2` gradient are set by the tier class).
- Rarity pill: `<span class="lc-r-badge">Epic <small>Item level 37</small></span>` inside a `.lc-rarity-<tier>` element.
- Stat lines: `<ul class="lc-r-lines"><li>+12% Attack</li>…</ul>`.
- `revealRitual` (app.js:985): battle.js post-decorates it via `LCBattle.decorateReveal(drop)`; for caches/places call the same after `revealRitual(...)` so every reveal gets classes `lc-reveal lc-rarity-<tier>`, badge, lines, legendary edge particles, mythic lightning + `body.lc-mythic-shake` + `mythic` sound.
- Optional art: ArtBot manifest keys `battle.rarity_<tier>_frame|_overlay|_badge` are picked up automatically (CSS fallback otherwise).
Respects `prefers-reduced-motion`; phones get smaller blur and fewer particles.

## 7. Weekly boss + ArtBot battle UI hooks (battle.js, no app.js change needed)
- Boss: `LCBattle.weeklyBoss()` returns `{week:"2026-W42", hordeId, name}`; spawn id `boss-<week>`, `horde.boss=true`.
  Wins recorded in `state.bossWins[week] = timestamp` (once per ISO week). Boss jewels go to `state.trinkets`
  without auto-equipping. Map marker styled via battle.css `.horde[data-id^="boss-"]` (no map-file edits).
- Art lookup order: `manifest.battle_ui[key]` (string or `{file|path|dir}`), else default `assets/battle/` (artbot 203ca4a layout):
  `frame_<tier>.webp`, `badge_<tier>.webp`, `icon_{attack,ward,crit,max_hp,dodge}.webp`, `loot_{epic,legendary,mythic}/` (atlas + frames.json),
  `boss_overlay` -> `assets/battle/boss_overlay/`. Change `HORDE_CONFIG.battleUi` if merged paths become `art/battle/` and `art/hordes/_boss_overlay/`.
  Sprite sheets play `reveal` once then `loop` (boss: `loop` only), additive via `mix-blend-mode: plus-lighter` (screen fallback).
  Phones use `frames.json.mobile = {atlas: "atlas_128.webp"}` if ArtBot adds 128px cells.
