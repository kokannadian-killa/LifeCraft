#!/usr/bin/env bash
# One command: spec JSON -> GLB (Draco, <300KB), thumb, damaged textures, preview sheet + concept-match critique.
set -e; HERE="$(cd "$(dirname "$0")" && pwd)"; SPEC="$1"; ID=$(python3 -c "import json;print(json.load(open('$SPEC'))['id'])")
OUT="$HERE/out/$ID"; T=/workspace/lifecraft/.gltft/node_modules/.bin/gltf-transform
blender -b -P "$HERE/build.py" -- "$SPEC" > "$OUT.log" 2>&1 || { tail -20 "$OUT.log"; exit 1; }
grep -q Traceback "$OUT.log" && { grep -A8 Traceback "$OUT.log"; exit 1; }
$T resample "$OUT/$ID.glb" /tmp/$ID.a.glb >/dev/null && $T prune /tmp/$ID.a.glb /tmp/$ID.b.glb >/dev/null && $T draco /tmp/$ID.b.glb "$OUT/$ID.glb" >/dev/null
/workspace/lifecraft/.artvenv/bin/python "$HERE/sheet.py" "$SPEC"
