#!/bin/bash
# usage: run.sh <kind> <cat> <name> <seed> [width]   (scratch kept out of the shared /tmp)
SCR=/workspace/lifecraft/.ab2_scratch; cd /workspace/lifecraft/web-artbot2/assets/sprites
k=$1; c=$2; n=$3; s=$4; wd=$5; out=$SCR/out/$n; rm -rf $out
AB2_TMP=$SCR/tmp blender -b -P src/build25d_props.py -- $out $k $s $wd >$SCR/logs/$n.log 2>&1 && echo "OK $n" || echo "FAIL $n"
