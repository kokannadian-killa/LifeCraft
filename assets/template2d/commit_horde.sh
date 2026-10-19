#!/bin/sh
# $1 = horde id ; copy into artbot worktree and commit
cd /workspace/lifecraft
W=web-art/assets/sprites; mkdir -p $W/hordes web-art/assets/art2d/previews/hordes
cp -r art/sprites/hordes/$1 $W/hordes/ && cp art/sprites/manifest.json $W/ && cp art/previews/hordes/$1.png web-art/assets/art2d/previews/hordes/
mkdir -p web-art/assets/art2d/template2d && cp art/template2d/*.py art/template2d/*.json art/template2d/README.md web-art/assets/art2d/template2d/ 2>/dev/null; cp -r art/template2d/specs art/template2d/sources web-art/assets/art2d/template2d/
cp -r art/hordes2d web-art/assets/art2d/
cd web-art && git add -A assets && git commit -qm "ArtBot hordes: $1 (4 roles x front/34/back, idle/walk/attack/hit/injured/death, reward FX, readability lift, rembg matting)" && git log --oneline -1
