# Stalkers (battle.js) — spec + map/app hooks for Lily

30 **original** slasher-style ambush enemies (`STALKERS` in battle.js). HARD RULE (Ko): no real killers or real people (no names, likenesses, crimes, tweaked names), and no film icons. Tests reject a banned-name list.

## Behaviour
- Every 15 s (`STALKER_CFG.checkMs`): if `localStorage["lifecraft.scares"]` > 0, there's no battle or modal open, the player moved ≥15 m since the last check, and the gap since the last ambush ≥ `gapMin` (30/25/20 min for Low/Medium/High), roll `chance` (1.2% / 3% / 6%).
- If the roll hits, 60% of the time a **lurker** spawns 70–140 m away (dread phase). It creeps 5 m closer on each check, and walking within 22 m triggers the ambush. It expires after 8 min. The other 40% is an instant ambush.
- Pick: the time window (`hours`, which can wrap midnight) is a hard filter. Place is a preference: ×3 weight when it matches `stalkerPlace()`. Rarity weights go Common 10 down to Legendary 0.4.
- Jump scare: `#lc-jump` flash, body shake, `LifeCraftSound.play("stalker-sting")` (falls back to SFX crit), haptic. It fades instead under reduced motion and on Scares Low.
- Fight: level = player level. About 4.5–5.3 turns. Leave is disabled on turn 1. The win drop is Rare+ gear with ×2 XP and gold. A loss costs nothing and counts as "escaped"; there's no refight.
- Save: `state.battleStats.stalkers` = `{v:1, met, defeated, survived, last, codex:{id:{first, met, defeated}}}`. The Battle Record shows the counters and a 30-slot codex.
- Art (guarded): `manifest.stalkers[id].portrait` (or battle_ui.stalkers), default dir `art/stalkers/<id>/`. Falls back to a CSS silhouette with red eyes.

## Requested hooks (not implemented in map files; all guarded, so the feature works without them)
1. `LifeCraftMap.placeKind(lat, lng)` → `"park"|"alley"|"water"|"road"|"woods"|"home"|null`. Until this exists, battle.js infers road/park from `nearestRoad`.
2. `LifeCraftMap.addMarker({id, kind:"stalker", lat, lng, className:"lc-stalker-marker"})`, `moveMarker(id, lat, lng)`, `removeMarker(id)`. Lets the lurker show as a pulsing red/black heartbeat marker (CSS `.lc-stalker-marker` already in battle.css). Without it, the lurker is felt through the screen-space unease only.
3. Sounds in sound.js: `stalker-sting`, `stalker-heartbeat`, `stalker-whisper` (played only if listed in `LifeCraftSound.events`).
4. Optional: map distortion when `LCBattle.uneaseLevel()` (0..1) is high, e.g. fog density or a slight camera sway in realm3d.

## Debug
`LCBattle.stalkerAmbush("grinning_gus")`, `LCBattle.openStalker(id)`, `LCBattle.stalkerTick({force:true, id, instant:true})`.
