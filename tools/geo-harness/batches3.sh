cd /workspace/lifecraft
names=$(python3 -c "import json;print(' '.join(k for k in json.load(open('tools/geo-harness/spots.json')) if k!='lee_ridge'))")
set -- $names; i=0
while [ $# -gt 0 ]; do i=$((i+1)); b="${@:1:20}"; shift $(( $# < 20 ? $# : 20 ))
  [ -f tools/geo-harness/smoke3-batch$i.json ] && continue
  while [ $(free -g | awk '/Mem/{print $7}') -lt 4 ]; do sleep 15; done
  .venv/bin/python tools/geo-harness/smoke.py web-tb-spawnfix $b >> /tmp/tb-sm3.log 2>&1
  cp shots/smoke-results.json tools/geo-harness/smoke3-batch$i.json; echo "BATCH $i done" >> /tmp/tb-sm3.log
done; echo ALLBATCHES >> /tmp/tb-sm3.log
