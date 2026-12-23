# LifeCraft web (static)
Serve: `python3 -m http.server 8765` in this folder, open http://localhost:8765/
Save data: localStorage key `lifecraft.v1.sanctum` (guild/market board: `lifecraft.commons`).
Planned, not built yet: player accounts and cloud saves will use **Supabase** (sign in with Google or email); **Render** comes later, for live multiplayer (Ko, Dec 23, 2026).
Planned after logins: player-made guilds with their own values, friends, everyone online visible on the map, guild and friend missions, trading and selling, leaderboards and stats, then PvP and team horde hunts. See `docs/FEATURES.md` items 70, 76, 92 and 94–100.
Art: all images are expected under `assets/` (not included yet; see ../missing-assets.txt). Without them the UI falls back to readable parchment panels and rune placeholders.
Tests: `python tests-e2e.py` (Playwright, server on :8765).

## Contributing
See [CONTRIBUTING.md](CONTRIBUTING.md): clone `master`, work on a branch, open a PR (no direct pushes to `master`).

## Feature list
Full feature catalog (every option and feature, with status): [docs/FEATURES.md](docs/FEATURES.md). Older checklist: [docs/MASTER-CHECKLIST.md](docs/MASTER-CHECKLIST.md).
