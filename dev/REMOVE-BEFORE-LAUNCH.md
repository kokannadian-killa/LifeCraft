# DEV-ONLY: dev3 level tool, remove before launch

What: `dev/levelTool.js`, a testing panel and console API to set the player level (1..100), +/- one level,
add XP and reset XP. It runs the game's own level-up loop (xp -= xpToNext, level +1, talents +1), clears or
re-arms Shadow Self gates to match the new level, then calls the game's `save()` / `render()` / `paintWorld()`.

How it stays out of live:
1. `index.html` has ONE guarded line (the last `<script>` before `</body>`, marked `DEV-ONLY`):
   `window.LC_DEV3 = false; if (window.LC_DEV3) document.write(...dev/levelTool.js...)`.
   Only `build-dev3.sh` flips it to `true` in the built `deploy/index.html`. Any other build leaves it false,
   so the file is never requested.
2. `levelTool.js` itself returns immediately unless `window.LC_DEV3` is true, and refuses to run on
   `lifecraft.world` / `www.lifecraft.world`.

To remove before launch (3 steps):
1. Delete `dev/levelTool.js` and this file (`git rm -r dev/`).
2. Delete the `DEV-ONLY` `<script>` line at the end of `index.html` (just after `hauntloot.js`).
3. Delete the `DEV-ONLY` block in `/workspace/lifecraft/build-dev3.sh` (the `LC_DEV3` sed).
`grep -rn "DEV-ONLY: remove before launch"` should then return nothing.
Save data needs no migration: the tool only writes normal fields (level, xp, talents, shadowGates).
