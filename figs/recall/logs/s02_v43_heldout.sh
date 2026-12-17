#!/bin/bash
# v4.3 held-out screen: alpha-pop-exact-rob (chosen on seeds 1000-1002) against kappa 4 on seeds 1010-1019.
# Safe to rerun: a condition with a json is skipped.
cd "$(dirname "$0")/../../.." || exit 1
export OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 NUMEXPR_NUM_THREADS=1 CUDA_VISIBLE_DEVICES=""
export O=figs/recall/s02/v4.3/heldout10 LOG=figs/recall/logs/s02_v43_heldout.log
mkdir -p $O; cp figs/recall/s02/v4.3/screen3r/jobs.txt $O/jobs.txt
echo "START $(date)" >> $LOG
tr -d '\r' < $O/jobs.txt | xargs -P 6 -I{} bash -c 'n="${1%%|*}"; o="${1#*|}"; [ -s $O/$n.json ] && exit 0
  .venv/Scripts/python -m calib.recall.quick_theta_screen --design H $o --seeds 1010 1011 1012 1013 1014 1015 1016 1017 1018 1019 \
  --particles 1024 --grid kappa=4,alpha-pop-exact-rob --priors distance all flat --by_n --json $O/$n.json > $O/$n.txt 2>&1
  echo "DONE $n rc=$? $(date)" >> $LOG' _ {}
echo "ALLDONE $(date)" >> $LOG
