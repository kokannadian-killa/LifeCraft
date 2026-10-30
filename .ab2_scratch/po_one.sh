#!/bin/bash
SCR=/workspace/lifecraft/.ab2_scratch; cd /workspace/lifecraft/web-artbot2/assets/sprites; n=$1; v=$2; P=/workspace/lifecraft/.artvenv/bin/python
rm -rf $SCR/po/$n; $P src/paintover_v11.py $SCR/out/$n $SCR/po/$n $SCR/sheets/$n $v 384 1 > $SCR/logs/po_$n.log 2>&1 && AB2_NOPAINT=1 AB2_QA=80 $P src/pack_ab2.py $SCR/po/$n buildings $n > $SCR/logs/pack_$n.log 2>&1 && tail -1 $SCR/logs/pack_$n.log > $SCR/entries/$n.entry && echo OK $n || echo FAIL $n
