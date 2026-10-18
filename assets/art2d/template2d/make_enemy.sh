#!/bin/sh
# one command: ./make_enemy.sh specs/<horde>_<role>.json   (or a directory of specs)
cd "$(dirname "$0")"; PY=/workspace/lifecraft/.artvenv/bin/python
for s in "$@"; do if [ -d "$s" ]; then for f in "$s"/*.json; do $PY make_enemy.py "$f"; done; else $PY make_enemy.py "$s"; fi; done
