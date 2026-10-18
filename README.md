# LifeCraft web (static)
Serve: `python3 -m http.server 8765` in this folder, open http://localhost:8765/
Save data: localStorage key `lifecraft.v1.sanctum` (guild/market board: `lifecraft.commons`).
Art: all images are expected under `assets/` (not included yet; see ../missing-assets.txt). Without them the UI falls back to readable parchment panels and rune placeholders.
Tests: `python tests-e2e.py` (Playwright, server on :8765).
