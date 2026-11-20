# DEV-ONLY: dev3 level tool, remove before launch

What: `dev/levelTool.js`, a testing panel and console API to set the player level (1..100), Level up +1 / +5, -1,
add XP and reset XP. It runs the game's own level-up loop (xp -= xpToNext, level +1, talents +1), clears or
re-arms Shadow Self gates to match the new level, then calls the game's `save()` / `render()` / `paintWorld()`.

How it stays out of live:
1. `index.html` has ONE guarded line (the last `<script>` before `</body>`, marked `DEV-ONLY`):
   `window.LC_DEV3 = false; if (window.LC_DEV3) document.write(...dev/levelTool.js...)`.
   Only `build-dev3.sh` flips it to `true` in the built `deploy/index.html`. Any other build leaves it false,
   so the file is never requested.
2. `levelTool.js` itself returns immediately unless `window.LC_DEV3` is true. With the flag on it runs on dev3 hosts
   (dev3.lifecraft.world, *.lifecraft-dev3.pages.dev) and localhost; on any other host (e.g. a dev3 zip on lifecraft.world)
   only with `?dev=1` (sticky per browser until `?dev=0`). A live build (`LC_DEV3=0 build-dev3.sh`) has neither the file nor the line.

Where to find it: the pink **LV** button bottom-left of the screen (dev3 always; elsewhere after ?dev=1), the
**Dev: level tool** button in Settings (next to New game / Reset), Ctrl+Shift+L, or `lcDevLevel.set(n)` / `.plus(n)` in the console.
Level-ups use the game's own loop (XP cost per level, +1 talent each, Shadow gates, save()), so max HP, gear unlocks and the
loot level band follow the new level; a level-up also plays the level-up sound + toast.

To remove before launch (3 steps):
1. Delete `dev/levelTool.js` and this file (`git rm -r dev/`).
2. Delete the `DEV-ONLY` `<script>` line at the end of `index.html` (just after `hauntloot.js`).
3. Delete the `DEV-ONLY` block in `/workspace/lifecraft/build-dev3.sh` (the `LC_DEV3` sed).
`grep -rn "DEV-ONLY: remove before launch"` should then return nothing.
Save data needs no migration: the tool only writes normal fields (level, xp, talents, shadowGates).
