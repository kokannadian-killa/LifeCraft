# LifeCraft web (static)
Serve: `python3 -m http.server 8765` in this folder, open http://localhost:8765/
Save data: localStorage key `lifecraft.v1.sanctum` (guild/market board: `lifecraft.commons`).
Planned, not built yet: player accounts and cloud saves will use **Supabase** (sign in with Google or email); **Render** comes later, for live multiplayer (Ko, Dec 23, 2026).
Art: all images are expected under `assets/` (not included yet; see ../missing-assets.txt). Without them the UI falls back to readable parchment panels and rune placeholders.
Tests: `python tests-e2e.py` (Playwright, server on :8765).

## Contributing
See [CONTRIBUTING.md](CONTRIBUTING.md): clone `master`, work on a branch, open a PR (no direct pushes to `master`).

## Feature list
Full feature catalog (every option and feature, with status): [docs/FEATURES.md](docs/FEATURES.md). Older checklist: [docs/MASTER-CHECKLIST.md](docs/MASTER-CHECKLIST.md).
