# LifeCraft movement pad options — implementation spec

Status: research and spec only. Do not change game code or push from this document.
Author: Lily research pass, 6 December 2026 (America/Edmonton).
Audience: whoever implements the Settings + after-create control picker (PR #2 follow-up).
Ko's brief (6 Dec 2026): he is fine with the current pad style, but wants research into the most-used and best-liked mobile movement controls, then several styles in Settings and a one-time picker right after character creation.

Related handoff: `lily-2026-12-05-pr2-pr3.md`. PR #2 (JackieSaid) was held because it re-hid the movement pad unless `?dev=1`, reversing Map Bot's 19 Oct 2026 "movement for every player" decision. **This work keeps the on-screen control visible for every player.** The current 4-way pad stays as one option (and the default). Do not ship a `?dev=1`-only pad.

---

## 1. What the game has now

The pad is not in `mapwalk.js`. That file is walkability (buildings, water, roads). The pad lives in `app.js` and `styles.css`.

### 1.1 On-screen 4-way D-pad (current style)

- First built in `paintWorld()` (`app.js` around line 2409) as:

  ```html
  <div class="dev-pad" aria-label="Dev movement">
    <button type="button" data-act="sim-step" data-id="n" aria-label="North">▲</button>
    <button type="button" data-act="sim-step" data-id="w" aria-label="West">◀</button>
    <button type="button" data-act="sim-step" data-id="e" aria-label="East">▶</button>
    <button type="button" data-act="sim-step" data-id="s" aria-label="South">▼</button>
  </div>
  ```

- CSS (`styles.css` 1806–1810, phone override 1848): a 3×3 grid of 42 px cells, only the four cardinal cells filled. Position `left: 12px; bottom: 30px` on desktop; on phones (`max-width: 980px`) `bottom: calc(80px + env(safe-area-inset-bottom))` so it sits above the dock. Buttons are magenta `rgba(226, 59, 120, 0.85)`, white border, 8 px radius, z-index 3.
- A click goes through `document.body` `onClick` → `act === "sim-step"` (`app.js` 3262) → `simStep(dir)` (2516–2523). That is a **discrete 12 m hop** with `walkTo(..., { dur: 180 })`, not a hold-to-walk. In the 3D chase view the step is rotated to the camera heading, same as keys.
- The HP/potion satchel is raised on phones so it does not cover the pad (`styles.css` 2024–2028): `body #lc-satchel { bottom: calc(216px + env(safe-area-inset-bottom)); }`. Any size, handedness, or hide-pad change must keep this clearance.

### 1.2 Other movement that already works for every player

- **Hold-to-walk keys:** Arrow keys and WASD set `geo.keys` and `stepSim(dt)` moves at about 22 m/s while held (`app.js` 1569–1578, 1639–1651, 1718). Two keys at once already produce diagonals (8-way). Input is ignored while a modal is open or focus is in an input/textarea/select.
- **Tap-to-move:** a tap on the map that is not a button or link calls `tapMap()` → `walkTo(dest)` (2501–2515). This is on for every player, GPS or not. A real GPS move still relocates the figure; a same-spot GPS fix must not snap a pad or tap walk back (already tested in `tests-e2e-map.py`).
- **Live GPS follow:** `startGps()` / `onFix()`. Independent of the pad.
- **Map gestures:** pointer drag pans (in 2D), pinch and wheel zoom (`bindWorld` around 2466–2499). Swipe-to-move as a *primary* scheme would fight these, which is why it is not one of the shipped styles (see §3).
- **No Gamepad API** and no joystick, dead-zone, size, opacity, or handedness settings exist today. Options (`viewOptions()`, `app.js` 3049) only has sound, motion, reminder, and sensor toggles.

### 1.3 Create-to-tour flow (where the picker goes)

`save-create` submit (`app.js` 3728–3745): validates name + class, writes `freshState`, `save()`, `render()`, then **immediately** `openTour(0)`. The create copy already says "After this, a short tour." The new picker is inserted between `render()` and `openTour(0)`. Existing characters (`state.begun` and already toured, or a pre-change save with no `controlsPicked` flag) must not be interrupted; they keep the current 4-way pad and can change it in Options.

Save key for the character is `lifecraft.v1.sanctum`. Other device prefs already use sibling keys (`lifecraft.streetNames`, `lifecraft.scares`, `lifecraft.lastFix`). Import sanitizer (`sanitizeImport`, 3152) already passes unknown plain object fields through; if controls are stored on `state`, add `controls` to the explicit object-allow list so a bad import cannot inject a prototype-polluted object.

---

## 2. Research summary (sources only)

Player preference is split by *what they are doing*, not by a single winner. Casual and one-thumb play often like a stick that appears under the thumb. Competitive and precision play often lock the stick in one place. D-pads stay popular where movement is discrete or grid-like (Minecraft). Map / ARPG games also support tap-to-destination. Almost every well-liked title lets the player pick, and almost every UX write-up asks for size, opacity, handedness, and a dead zone.

### 2.1 Fixed vs floating / locked vs unlocked joysticks

- **Genshin Impact (mobile)** ships a **fixed** (repositionable in Settings → Controls → Touch Layout) virtual stick, not a floating one. Players have asked for a relative / floating option because a fixed stick that sits too far inward makes “forward” come out diagonal. Sources: [r/Genshin_Impact, “Hoping for a floating joystick option”](https://www.reddit.com/r/Genshin_Impact/comments/j1as5b/hoping_for_a_floating_joystick_option/); [r/Genshin_Impact, “One tweak that would make the mobile experience so much better”](https://www.reddit.com/r/Genshin_Impact/comments/j1gjw9/one_tweak_that_would_make_the_mobile_experience/); [r/Genshin_Impact, “Was there ever a floating joystick?”](https://www.reddit.com/r/Genshin_Impact/comments/105simy/was_there_ever_a_floating_joystick_in_the_mobile/) (community consensus: it was never an official option); layout editor path in [Genshin Pulse custom-controls guide](https://www.genshinpulse.com/articles/how-to-set-up-custom-controls-in-genshin-impact-pc-mobile-playstation-guide.html).
- **PUBG Mobile** offers both. Layout 1 is a **floating** stick on the left half of the screen (casual / two-thumb default). Layout 3 is a **fixed** stick and is widely recommended for claw / competitive play because movement only happens on the stick, so fire buttons do not get eaten. Sources: [GamingOnPhone, “PUBG Mobile / BGMI Guide: Best settings for Joystick”](https://gamingonphone.com/guides/pubg-mobile-bgmi-guide-best-settings-for-joystick-and-tips/) (updated 27 Sep 2024); [r/PUBGMobile, “Why do Pros use control 3… joystick is fixed?”](https://www.reddit.com/r/PUBGMobile/comments/rds5a4/why_do_pros_use_control_3_setup_where_joystick_is/); [r/PUBGMobile, layout 1 vs 3 for thumbs](https://www.reddit.com/r/PUBGMobile/comments/dszlfz/ive_been_wondering_for_months_whats_the/).
- **Brawl Stars** names the same split “Locked Movement Control.” Unlocked: the stick follows the thumb (easy to lose the origin). Locked: the stick appears where you first touch and stays there until release. A 2024 competitive thread (86 upvotes, 41 comments) has many players, including some who mention pros, preferring locked once they adapt, while others stay on unlocked. Official-style write-up: [House of Brawlers, “Locked Movement Control”](https://houseofbrawlers.com/gameplay/locked-movement-control) (26 Nov 2018). Player thread: [r/BrawlStarsCompetitive, “Is locked movement control better?”](https://www.reddit.com/r/BrawlStarsCompetitive/comments/1eljfll/is_locked_movement_control_better/) (6 Aug 2024).
- **Roblox** officially exposes several `Enum.TouchMovementMode` values: Default, Thumbstick (classic fixed), DPad, Thumbpad, ClickToMove, DynamicThumbstick. [Roblox Creator Hub, TouchMovementMode](https://create.roblox.com/docs/reference/engine/enums/TouchMovementMode). A 2019 engine announcement later removed legacy D-pad / thumbpad from the in-game menu and remapped them toward DynamicThumbstick ([Roblox DevForum PSA](https://devforum.roblox.com/t/psa-removing-legacy-touch-controls/361681)). That is a platform-level shift toward a dynamic stick, not proof that a D-pad is a bad fit for LifeCraft’s street walking.
- **Community vibe check:** [r/MobileGaming, “Does anybody like the movable joystick?”](https://www.reddit.com/r/MobileGaming/comments/1irfmo3/does_anybody_like_the_movable_joystick/) (17 Feb 2025) is hostile to a stick that *keeps sliding with the finger after contact* (different from “appears where you first touch, then stays”). LifeCraft’s floating style must be the Brawl Stars / PUBG Layout 1 / Apple model: **spawn under the thumb, then stay (or only recenter if the thumb hits the rim)** — not a stick whose origin chases the finger continuously by default. Offer “dynamic recenter” as a sub-toggle, default off.

### 2.2 D-pads (4- and 8-way)

- **Minecraft (Bedrock / PE)** still offers Classic D-pad, joystick + tap-to-interact, and joystick + crosshair. In a 287-upvote comparison thread, legacy / D-pad remains a very common preference for familiarity and simpler screens; joystick fans cite smoother analog movement and parkour. Sources: [r/Minecraft, “What do you guys prefer?”](https://www.reddit.com/r/Minecraft/comments/184wcn5/what_do_you_guys_prefer/) (27 Nov 2023); [r/Minecraft, classic D-pad](https://www.reddit.com/r/Minecraft/comments/11bjoae/am_i_the_only_who_still_prefer_using_the_classic/) (25 Feb 2023); [r/MCPE, old vs new](https://www.reddit.com/r/MCPE/comments/1e2g3ld/which_control_mode_should_i_use_old_vs_new/) (13 Jul 2024).
- LifeCraft’s current pad is already a 4-way D-pad, which matches street-grid walking and Ko’s “I’m fine with the current style.” An 8-way variant is cheap to add because `stepSim` already combines N/E/S/W.

### 2.3 Tap-to-move, Pokémon GO, Diablo Immortal, swipe

- **Tap-to-move is already in LifeCraft** and should stay available. It is the same idea as Roblox `ClickToMove` and as destination-walk in ARPGs.
- **Pokémon GO** has **no official** on-screen walk joystick or tap-to-move. Official movement is real-world GPS. Niantic’s design talk stresses thumb-reachable bottom controls, swipe (for catching / panels, not walking), and one-handed map use so people are not forced into two-handed play while walking. Sources: [Playbite, “How to Turn on Joystick in Pokemon GO”](https://www.playbite.com/q/how-to-turn-on-joystick-in-pokemon-go) (no official joystick); [“Pokemon Go & Designing Interactive Games for the Real World”](https://www.youtube.com/watch?v=48DOh-QWgaU) (Niantic interface talk). Third-party “Pokémon GO joysticks” are GPS spoofers and are **not** a model to copy.
- **Diablo Immortal** is reviewed as a left-thumb virtual stick for movement plus right-side skill buttons, generally called responsive and well spaced. It is *not* a tap-to-move-primary control scheme. Sources: [The Verge hands-on](https://www.theverge.com/22180377/diablo-immortal-iphone-android-technical-alpha-preview); [GameSpot review](https://www.gamespot.com/reviews/diablo-immortal-review-evil-on-the-go/1900-6417897/); [Android Police hands-on](https://www.androidpolice.com/diablo-immortal-hands-on-review/).
- **Swipe-to-move** as a dedicated scheme is a poor fit here: `#world` already uses drag-to-pan and pinch-zoom. Shipping swipe-to-walk would collide with those gestures. Do not offer it as a style. (Swipe remains fine for UI panels, as in Pokémon GO.)

### 2.4 UX / accessibility guidance (size, opacity, hand, dead zone, gamepad)

- [Apple Human Interface Guidelines, Game controls](https://developer.apple.com/design/human-interface-guidelines/game-controls): frequent controls at least **44×44 pt**; put them in the thumb zone and clear of the Home indicator / safe areas; visible + haptic/sound press states; for movement, **“opt to show a virtual thumbstick wherever the player lands their thumb instead of a static thumbstick position”**; also support physical game controllers *and* the platform’s default touch / keyboard methods, because not every player has a controller.
- [paxl.co, “Designing Touch Controls That Feel Good”](https://paxl.co/blog/mobile-touch-controls-design) (27 Nov 2026): Apple 44 pt / Android 48 dp as a *menu* floor, in-game actions larger; floating or dynamically recentering sticks; dead zone; response curve; offer left-handed mode, size, opacity, and controller support; do not copy a gamepad layout onto glass blindly.
- [Accessible Game Controls](https://www.abratabia.com/game-controls/accessibility.php) (updated June 2026): size slider about **75–150%**; opacity **20–100%**; one-handed / left-right presets; dead-zone slider about **0.05–0.40**; persist to `localStorage`; 60–80 px buttons and 120–140 px joystick bases as a comfortable default, scalable up.

LifeCraft’s current 42 px pad buttons are **just under** the 44 pt / 48 dp floor. The default style should keep the current look, but the default *size scale* should bump hit targets to at least 48 px (see §5).

---

## 3. The six recommended options

Ranked for LifeCraft (2.5D real-world map RPG, played on a Galaxy S23 Ultra, also on a laptop). The first five are on-screen styles the player picks. Gamepad support is always on, with an option to hide the on-screen control when a controller is connected.

| Rank | Id | Label in UI | Why it is in the set |
| --- | --- | --- | --- |
| 1 (default) | `dpad-4` | Classic arrows (current) | Already shipped; Ko is fine with it; precise cardinal steps on streets; Minecraft-style D-pad still widely liked. |
| 2 | `stick-fixed` | Fixed joystick | Genshin’s model; PUBG Layout 3 / Brawl Stars “locked”; best for muscle memory and precision on a large phone. |
| 3 | `stick-float` | Floating joystick | Apple HIG recommendation; PUBG Layout 1; Roblox DynamicThumbstick; appears where the thumb lands, then stays. Easier one-handed and less “I missed the stick.” |
| 4 | `dpad-8` | 8-way pad | Same familiar arrows, plus diagonals. `stepSim` already supports combined directions. Better on angled roads. |
| 5 | `tap` | Tap to walk (hide pad) | Already implemented; cleaner HUD for one-handed or “walk over there” play; Roblox ClickToMove analogue. GPS follow still works. |
| 6 (always available) | `gamepad` | Controller | Apple HIG + accessibility: Bluetooth / USB gamepads via the Web Gamepad API, left stick + D-pad. Not a replacement style; works alongside 1–5, with an option to hide the on-screen pad while a pad is connected. |

**Not shipped as a style:** swipe-to-move (conflicts with map pan / pinch). A stick whose origin *continuously* follows the thumb is not the default floating behaviour (see the Feb 2025 r/MobileGaming thread); it is an optional “dynamic recenter” under Floating joystick, default off.

**Default:** `dpad-4` (current arrows), left hand, size scale `1.15` (see §5), opacity `85%` (matches today’s `0.85` fill), dead zone `0.16` (only used by joysticks). Existing players get this without seeing the picker.

---

## 4. Behaviour of each style

Shared rules for every style:

- Arrow / WASD keys and a connected gamepad keep working.
- Live GPS still relocates the figure; a jittery same-spot fix must not undo a pad, stick, tap, or key walk (keep the current `realFix` logic).
- In the 3D chase view, on-screen movement is **view-relative**, same as `stepSim` / `simStep` today.
- World-chrome (zoom, recenter, follow, street names), the Nordic compass, the dock, the satchel, and quest chrome must stay tappable. Pad / stick hit targets must not cover them. When the pad is on the right, swap or nudge the chrome and satchel so they do not overlap (mirror of today’s left-pad / right-chrome / raised-satchel layout).
- Hide the on-screen control while a modal or the phone sheet (`body.sheet-open`) is open, the same way the satchel already hides on a phone sheet.
- Visible press states (and optional short haptic if `navigator.vibrate` exists and Settings allows it). Respect `prefers-reduced-motion` for decorative motion, not for the character actually moving.

### 4.1 `dpad-4` — Classic arrows (current)

Keep the current 4-button look and magenta styling, class can stay `.dev-pad` for test compatibility (or keep that class as an alias).

**Hold-to-walk upgrade (required):** pointerdown / touch on a button sets `geo.keys[dir] = true` and `geoKick()`, pointerup / cancel / blur clears it — the same path as WASD. Today a tap only fires a 12 m / 180 ms hop, which feels laggy next to the keys. A very short press (under ~120 ms, no move off the button) may still do a small nudge (~6–12 m, 180 ms) so existing “tap north once” muscle memory and `tests-e2e-map.py` (“pad steps north”) still pass.

No diagonals. No dead zone (digital).

### 4.2 `dpad-8` — 8-way pad

Same visual language, with four optional diagonal buttons or a single disc that snaps to 8 directions (45° sectors, with a small cardinal bias so “almost up” is north). Hold-to-walk through `geo.keys` (set both e.g. `n` and `e` for north-east). Same short-tap nudge as 4-way.

### 4.3 `stick-fixed` — Fixed joystick

A visible base (about 120–140 px at scale 1.0) stays in the chosen corner. The knob tracks the thumb, clamped to the rim. Vector is analog: distance from centre maps to speed (0 at the dead zone, up to the same ~22 m/s cap as `stepSim`). Use a mild response curve so small deflections are fine control.

Feed movement each frame from the live vector (extend `stepSim` to accept analog `ex, ny` in `[-1, 1]`, not only key flags). Releasing the thumb recenters the knob and stops the walk.

The activation area is the base plus a small margin, **not** the whole left half (that is the floating style). This matches PUBG Layout 3 / locked Brawl Stars / Genshin.

### 4.4 `stick-float` — Floating joystick

A large invisible zone on the movement side (default: left 45% of `#world`, minus chrome / dock / satchel). On pointerdown inside the zone, the base appears under the thumb; then it stays put until release (locked-after-touch). Optional Settings toggle **Dynamic recenter**: if the thumb hits the rim, the base follows just enough that input never drops — Roblox DynamicThumbstick / unlocked-with-assist. Default **off**.

**Conflict with tap-to-move:** taps that begin inside the float zone are movement, not `tapMap`. Taps outside the zone still tap-to-move (and still pan if the player drags). Document this in the picker caption: “Tap the left side to walk. Tap the map to go somewhere.”

### 4.5 `tap` — Tap to walk (hide pad)

Hide `.dev-pad` / joystick. `tapMap()` stays as today. Show the existing `.walk-target` / `.walk-line`. Caption: “Tap the ground to walk there. You can still use a keyboard or a controller.”

### 4.6 Gamepad (always on)

Poll `navigator.getGamepads()` from `geoFrame` (or a 16 ms rAF while a pad is seen). Standard mapping: left stick and D-pad → same analog / digital movement; ignore sticks inside the dead zone. Do not capture the pad while a text field is focused. When `gamepad.connected` and the player has **Hide on-screen pad with a controller** on (default **on** once a pad is seen, off until then so a brief Bluetooth blip does not blank the UI), hide the on-screen control until disconnect.

No need to rebuild WASD; keyboard stays.

---

## 5. Size, opacity, left/right, dead zone

All four of these live in Settings under a “Movement controls” block, and the after-create picker exposes at least style + hand, with a “More in Options” link for the sliders. Changes apply immediately (live preview).

| Setting | Control | Range | Default | Notes |
| --- | --- | --- | --- | --- |
| Style | 5 radio cards (`dpad-4`, `stick-fixed`, `stick-float`, `dpad-8`, `tap`) | — | `dpad-4` | Gamepad is a checkbox, not a sixth card. |
| Size | Slider | 0.75–1.50, step 0.05 | **1.15** | At 1.00 the classic cells stay 42 px (current art). 1.15 makes hit targets ~48 px, meeting Android 48 dp / above Apple 44 pt without changing the look much. Current tests that only check visibility and a north step should still pass. |
| Opacity | Slider | 20–100% | **85%** | Matches current `rgba(..., 0.85)`. CSS variable `--lc-pad-alpha`. The hit target stays full even when the graphic is faint. |
| Hand | Left / Right | — | **Left** | Left: pad/stick at today’s left slot; chrome stays right; satchel stays above the pad on phones. Right: mirror (pad on the right, chrome and satchel move left or up so they do not collide). Right-hand also flips the floating zone to the right 45%. |
| Dead zone | Slider (joysticks + gamepad stick only; disabled for D-pad / tap) | 0.05–0.40 | **0.16** | Inner radius as a fraction of the base. Filters jitter and accidental “I’m still on the stick” crawl. |
| Dynamic recenter | Toggle, only if style is `stick-float` | on/off | **off** | See §4.4. |
| Hide pad with controller | Toggle | on/off | on when a gamepad is actually connected, else off | See §4.6. |
| Tap-to-move | Toggle | on/off | **on** (forced on when style is `tap`) | Lets a stick / D-pad player turn off destination taps if they keep triggering them. |

Layout constraints on an S23 Ultra (portrait, ~6.8" display, gesture nav):

- Always `env(safe-area-inset-*)`. Keep the pad above the dock (today’s `80px + safe-area` bottom offset, scaled if size > 1).
- Stay at least ~12 px off the left/right edges and clear of the system back-gesture strip.
- Recompute `#lc-satchel` bottom from the *actual* pad box (not a hardcoded 216 px) so large + left still clears, and right-hand does not leave a pointless gap.

Reset control: “Reset movement controls” restores the defaults above without wiping the character.

---

## 6. After-character-creation picker (with live preview)

### 6.1 When it appears

Show `openControlsPicker({ next })` **once** after a successful `save-create`, **before** `openTour(0)`:

1. Player submits name + class → `freshState` + `save()` + `render()` (map and default pad are on screen).
2. Open the picker (do not start the tour yet).
3. On “This feels right” or “Skip”: set `picked: true`, persist, close, then `openTour(0)` (or the `next` callback).
4. New Game / Reset that returns to `openCreate()` shows the picker again after the next create (new character).
5. **Do not** show it to existing saves that already have a character when this ships. They keep `dpad-4` defaults. They can open the same UI any time from Options → Movement controls → “Try controls.”
6. Mid-picker refresh / crash: if `state.begun` and `!toured` and `!controls.picked`, show the picker again on boot *instead of* jumping straight to `openTour(0)` (today the boot path is `openTour(0)` when `!state.toured`).

Update the create form copy from “After this, a short tour.” to “After this, pick how you move, then a short tour.”

### 6.2 What it looks like

A compact sheet or bottom card over the **live map** (not a still picture). The real pad / stick / tap behaviour is active behind or around the sheet, so the player can walk a few metres and see it. Keep the sheet from covering the left (or right) control well: on phones, a short bottom card; on desktop, a narrow right or bottom panel.

Contents:

- Title: “Pick how you move.”
- One line: “You can change this later in Options.”
- Five style cards with a short label and a tiny diagram (arrows, fixed stick, floating stick, 8-way, tap). Selecting a card applies it immediately and shows/hides the real control.
- Left / Right hand toggle, live.
- Optional size and opacity sliders if there is room; otherwise “Fine-tune size and fade in Options.”
- Primary: “This feels right.” Secondary: “Skip — use the arrows.”
- Do not require a walk before Continue; Skip is always valid and keeps the default `dpad-4`.

The picker is not a blocking `#modal` that swallows `sim-step` and keys the way today’s modal does (`keydown` already bails if `#modal` is open). Use a dedicated `#controls-picker` layer that does **not** sit inside `#modal`, or loosen the key/pointer guards while the picker is open so the preview actually works.

### 6.3 Options (anytime)

In `viewOptions()`, add a “Movement controls” section above Account tools, with the same style cards, sliders, and toggles, plus “Try on the map” (closes the sheet, flashes a 5-second coach hint). Changing a control calls `saveControls()` and `applyControls()` without a full `render()` if possible, so sliders stay responsive.

---

## 7. How it saves locally

Use a **device-level** key, not only the character save, because size and handedness belong to this phone, and so the picker can be shown before/without relying on a newly written character blob.

**Key:** `lifecraft.controls`

**Shape:**

```json
{
  "v": 1,
  "style": "dpad-4",
  "hand": "left",
  "size": 1.15,
  "opacity": 0.85,
  "deadzone": 0.16,
  "recenter": false,
  "hideWithGamepad": true,
  "tapToMove": true,
  "picked": false
}
```

Rules:

- `loadControls()` on boot, merge with defaults, clamp every number to the ranges in §5, and ignore unknown `style` values (fall back to `dpad-4`).
- `saveControls()` writes the key (`try/catch`, same pattern as `lifecraft.streetNames`).
- Also copy the object onto `state.controls` when a character exists, so **Export / Import save** carries the player’s choice to another browser. On import, device `lifecraft.controls` wins for `size`, `opacity`, and `hand` if already `picked` on this device (those are about this screen); `style` and `tapToMove` come from the imported save if present. If this is too subtle, a simpler v1 is fine: imported `state.controls` overwrites the device key, except `picked` stays true so the picker does not pop up.
- `freshState()` / New Game must **not** inherit `picked: true` from the previous character. Clear `picked` (and optionally reset style to default) when starting a new character so the picker runs again. Do not delete the key in a way that breaks `loadControls()` mid-session.
- `sanitizeImport` should treat `controls` as a plain object and keep only the known fields above (no `__proto__`).
- Do not store this in `sessionStorage`; it must survive a tab close.

---

## 8. Files to change

Do not change game code until this spec is implemented as its own change. Expected touch list:

| File | What changes |
| --- | --- |
| `web/app.js` | `simStep` / `stepSim` analog + hold; `paintWorld()` pad markup (or a call out to a helper); `applyControls()` / `loadControls()` / `saveControls()`; `viewOptions()` Movement section; `save-create` → picker → tour; boot path if `begun && !toured && !picked`; gamepad poll in `geoFrame`; `tapMap` respects `tapToMove` and the floating zone; `sanitizeImport` allow-list. Prefer extracting a `web/controls.js` if the new code is more than a short block — `app.js` is already ~3800 lines. |
| `web/controls.js` | **New, recommended.** Style rendering, pointer handlers for sticks, picker UI, persistence. Loaded from `index.html` next to `mapwalk.js`. |
| `web/index.html` | Script tag for `controls.js` if added. |
| `web/styles.css` | `.dev-pad` size/opacity/hand CSS variables; 8-way and joystick visuals; `#controls-picker`; satchel / chrome clearance that follows the real pad box; right-hand mirrors; hide rules for `tap` and gamepad. Keep `#world .dev-pad` selectors working so old tests do not break for the default style. |
| `web/tests-e2e-map.py` | Keep “no dev: movement pad visible” and “pad steps north” on the default style. Add cases for hold-to-walk, 8-way diagonal, fixed stick drag, floating-stick spawn, tap style hiding the pad, right-hand position, and “same-spot GPS fix does not snap back” under a stick walk. |
| `web/tests-e2e-modals.py` | After create, the controls picker appears before the tour; Skip and Confirm both reach the tour; `lifecraft.controls.picked` is set. |
| `web/tests-audio.py` (or a small options test) | `viewOptions()` includes the Movement controls section. |
| `web/tools/qa-dev3/v_move.py`, `s03b_inspect.py` | Still find `#world .dev-pad` in the default style; do not assume a fixed satchel `bottom` of 216 px if it becomes computed. |

`mapwalk.js`, battle code, and deploy scripts should not need changes. `battle.js` already cancels `geo.walk` when a gate opens; stick / hold movement must also stop on battle start (clear `geo.keys` and the analog vector).

---

## 9. Acceptance tests

Manual on a Samsung Galaxy S23 Ultra (portrait and landscape if the map supports it) and on a laptop with a keyboard. Automated cases in the files above.

1. **Default is the current arrows.** A fresh existing save (no `lifecraft.controls`) shows the 4-way pad on the left, visible without `?dev=1`, same magenta look. `tests-e2e-map.py` “no dev: movement pad visible” and “pad steps north” still pass. The satchel does not overlap the pad.
2. **Hold-to-walk.** Holding North walks continuously (not only a 12 m hop). Releasing stops. WASD still works and still allows diagonals.
3. **Short tap nudge.** A quick tap on North still moves the figure north enough for the existing e2e assertion (`s1['lat'] > s0['lat'] + 5e-5`).
4. **8-way.** Holding a diagonal walks north-east (or the matching view-relative direction in 3D). Cardinals still work.
5. **Fixed joystick.** The base does not move. Dragging the knob walks with speed based on deflection. Inside the dead zone the figure stands still. Releasing recenters and stops.
6. **Floating joystick.** A press on the movement side spawns the stick under the thumb; it stays there until release (recenter off). Taps on the opposite side still tap-to-move. Chrome / dock / satchel presses never spawn a stick.
7. **Dynamic recenter.** With the toggle on, dragging past the rim keeps movement; with it off, movement clamps at the rim and the base stays put.
8. **Tap style.** The on-screen pad is hidden. Tapping the ground still walks there and shows the walk target. Keys and a gamepad still move the figure.
9. **Size / opacity / hand.** Each slider / toggle updates live. At 0.75 and 1.50 the pad stays on screen, above the dock, and clear of the satchel and chrome. Right-hand moves the control to the right and does not cover zoom / recenter. Opacity 20% still receives hits.
10. **Dead zone.** At 0.40 a small stick nudge does nothing; at 0.05 the same nudge walks. D-pad styles hide or disable this slider.
11. **Picker flow.** New character: create → picker (live preview works, keys work) → Continue or Skip → tour starts. Skip leaves `dpad-4`. Continue persists the chosen style. Refresh mid-picker (begun, not toured, not picked) returns to the picker, not the tour.
12. **Existing players.** A pre-change character is not forced through the picker. Options can still change the style.
13. **Persistence.** Reload keeps style, hand, size, opacity, dead zone, and flags. New Game shows the picker again. Export / import does not crash; `controls` is sanitized.
14. **GPS coexistence.** A same-spot GPS fix does not undo a stick or pad walk. A real GPS move still relocates the figure (`tests-e2e-map.py` behaviour preserved).
15. **Gamepad.** A standard-mapping controller left stick / D-pad moves the figure. With “hide with controller” on, the on-screen pad hides while connected and returns on disconnect. No movement while a text field is focused.
16. **PR #2 regression guard.** With `?dev=0` and no dev unlock, the chosen on-screen control (or tap-to-move) still works. The pad is not gated on `body.dev`.

---

## 10. Implementation notes

- Keep `#world .dev-pad` and `[data-act=sim-step][data-id=n]` as the default-style selectors so current Playwright tests need only small additions, not a rewrite.
- Drive all styles through one movement vector in `geo` (`keys` and/or `axis: {e, n}`) so GPS jitter, camera heading, haunt/horde checks, and battle-cancel stay in one place.
- Test pointer events with `{ passive: false }` only where `preventDefault` is required; do not block scrolling on the Options sheet.
- S23 Ultra QA should specifically try: one-handed portrait with the phone in the right hand (right-hand mode), two-thumb play with a floating stick, and the current arrows with a large size, to confirm dock and gesture-nav clearance.

When this ships, the only product call already made is: **current arrows stay, they are the default, players get several styles, and they pick once after character creation (and anytime in Options).** Do not reopen hiding the pad behind `?dev=1`.
