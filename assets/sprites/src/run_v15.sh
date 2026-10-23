#!/bin/bash
# Artbot2 v15 pipeline (idempotent): restore the 4 player atlases from git HEAD, un-lift the sorcerer attack tiles
# (v13 art from 1e07a6a, no midtone lift), re-bake walk tiles 6-13 (+ necromancer_f attack 25-27), then grade every tile.
set -e
cd "$(dirname "$0")"; PY=${PY:-/workspace/lifecraft/.artvenv/bin/python}; REF=${AB2_RESTORE:-HEAD}
CH="necromancer necromancer_f sorcerer sorcerer_f"
for c in $CH; do git checkout "$REF" -- ../player/$c; done
$PY - <<'P'
import json,anim_v13_ab2 as B,anim_v14_ab2 as V
for c in ('sorcerer','sorcerer_f'):
    for v in ('front','34','side','back'):
        d=f'{B.PL}/{c}/views/{v}'; m=json.load(open(f'{d}/frames.json')); B.write(d,m,V.lift_existing(d,m,'attack',0.))
print('sorcerer attack restored (unlifted)')
P
for c in $CH; do AB2_V15='{}' $PY anim_v15_ab2.py $c > /tmp/ab2_v15_bake_$c.json; done
$PY grade_v15_ab2.py $CH > /tmp/ab2_v15_grade.txt
cat /tmp/ab2_v15_grade.txt | grep -v '^\['
