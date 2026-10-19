# Free turnaround template (Grok Imagine / GenerateImage, 0 Pollen)

Deepens shallow 3/4 views and adds real 90° side views for character sheets, keeping identity. Made for the 10 player classes (v41).

## Pipeline
1. **Side** (refs: sheet `front.png` + `back.png`):
   > Character turnaround sheet view of the EXACT same character as in the reference images (front and back views): <one-line design: costume, hair/hood, weapon, glow>. Same identity, gear, colours and proportions. Show a TRUE 90-degree side profile facing left, full body head to toe, neutral standing pose, centered, feet at the bottom. Same painterly grim dark fantasy style. Flat plain mid-grey background, no text, no other figures.
   - Say "face pointing to the LEFT edge of the image" if it comes back facing right (else `normalise.py --mirror`).
   - Name the weapon placement explicitly if it drops a prop (barbarian_f lost her axe on try 1: "MUST hold her great axe upright in her near hand...").
2. **3/4 ~55°** (refs: sheet `front.png` + the generated **side**). This two-ref "halfway" trick is what gets a real turn; front+34 refs only re-make the shallow turn:
   > ... The first reference is the front view, the second the left-facing side profile. Draw the view exactly HALFWAY between them: a three-quarter view with the whole body, hips, shoulders AND head rotated about 55 degrees toward the left of the frame, gaze toward the left edge. Full body head to toe, centered, feet at the bottom, neutral standing pose. Same painterly grim dark fantasy style. Flat plain mid-grey background, no text, no other figures.
3. Save raws to `raw/<id>_{side,34}.jpg` (GenerateImage writes to the bot store `.../attachments/<hash>.jpg`; outputs come back 1280x720, ignore aspect_ratio).
4. `python normalise.py <front.png> raw/<id>_<v>.jpg out/<id>/<v>.png [--mirror]` -> 1024x1536, figure 1340 px, feet y=1460, centred on the feet, bg flattened to the front's grey (rembg isnet matte).
5. Class fixes on the normalised views: `art-drop/templates/halo_boost.py` (holy knights). `shorten_blade.py` needs hand-measured guard/tip points and is only for over-long blades: the v41 assassin gens already came back dagger-length, so it was not run.
6. QA (below), then list the accepted views in `accept.json`; `build_players.py --force` uses them (and a real side) and falls back to the sheet / derived side otherwise.

## QA (replace only clear wins)
- Contact sheet `qa/qa_contact.jpg`: rows = sheet front, sheet 34, new 34, new side.
- Reject if: face/costume/weapon identity drifts, a prop is missing, the turn is not clearly deeper than the sheet 34, or it faces right.
- Known trade-off: the gens are ~2x upscaled from ~680 px figures (soft at sheet res, fine at the 128-144 px sprite cells) and lose some of the sheets' warm gold rim light.
- v41 decisions: 34 replaced for necromancer, sorcerer, assassin(+_f), barbarian(+_f), holy_knight(+_f); kept the sheet 34 for necromancer_f and sorcerer_f (already a decent turn, new one not clearly better). Real sides for all 10.

## v42 additions
- `normalise.py --like`: match a non-player sheet (lords 832x1248, horde 1024x1536) by the front's figure height, feet line and bg; wide figures (wings, quadrupeds) widen the canvas instead of shrinking.
- `rim_light.py <view.png>...`: free warm-gold rim from image-left/top (keeps `<view>_norim.png`), applied to the v41 player gens to match the painted sheets.
- `ta.py` + `accept.json`: one acceptance table for all builders (build_players / build_horde / build_lords / build_stalkers). `_dirs` = ArtBot gens in out/, `_files` = New TaskBot sheets (34_v2.png / side.png). `_rejected` records what was tried and why.
- build_horde adds a real side view automatically when `<role>_side.png` exists.
- Retrieval: GenerateImage files land in THIS bot's store `grok-bot/agents/<agent>/attachments/<hash>.jpg` (take the newest by mtime). Do not use art-drop/templates/grab_gen.sh from ArtBot: it searches New TaskBot's store first and can grab their image.
- Prompt notes: quadrupeds ignore "halfway" and return a second side; lords with heavy bulk (Leviathan) slim down in profile (rejected twice), and a single-front-ref 3/4 prompt came back near-frontal.
