#!/bin/bash
# v4.4 dim screen, x dimension 10 and 20 (the largest x dimensions of the repository's high-dimensional synthetic
# runners: (dx, dtheta) = (10, 4) and (20, 5)), plus (10, 1) and (20, 1) to separate the effect of dx from dtheta.
# Same screen, seeds, particle counts and settings as s02_v44dim_run.sh (history M 1024; M_query 65536 for dtheta >= 2).
# Batch fixed (20 points) for all four cases; batch grow (20 dx points) only for dtheta = 1 (at dtheta >= 2 it would cost
# 10-20 times the fixed runs).  One JSON per stream (atomic); a job whose JSON exists is skipped, so a rerun resumes.
# Summary: .venv/Scripts/python -m calib.recall.dim_summarize --dir figs/recall/s02/v4.4dimx --seeds $SEEDS --out figs/recall/s02/v4.4dimx/summary.md
cd "$(dirname "$0")/../../.." || exit 1
export OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 NUMEXPR_NUM_THREADS=1 CUDA_VISIBLE_DEVICES=""
SEEDS="1020 1021 1022"
WORKERS=5
PARTICLES=1024
M_QUERY=65536
export O=figs/recall/s02/v4.4dimx LOG=figs/recall/logs/s02_v44dimx_run.log
mkdir -p "$O"
jobs() {
  for cb in 20x5_fixed 10x4_fixed 20x1_grow 10x1_grow 20x1_fixed 10x1_fixed; do
    c=${cb%_*}; b=${cb#*_}
    dx=${c%x*}; dt=${c#*x}
    if [ "$dt" -ge 2 ]; then mq=$M_QUERY; else mq=$PARTICLES; fi
    for s in $SEEDS; do
      for p in reset random; do
        echo "c${c}_${b}_s${s}_${p}|--dx $dx --dtheta $dt --batch $b --seeds $s --phase $p --particles $PARTICLES --M_query $mq"
      done
    done
  done
}
jobs > "$O/jobs.txt"
echo "START $(date) jobs $(wc -l < "$O/jobs.txt")" >> "$LOG"
xargs -P "$WORKERS" -I{} bash -c 'n="${1%%|*}"; o="${1#*|}"; [ -s "$O/$n.json" ] && exit 0
  .venv/Scripts/python -m calib.recall.dim_screen $o --json "$O/$n.json" > "$O/$n.txt" 2>&1
  echo "DONE $n rc=$? $(date)" >> "$LOG"' _ {} < "$O/jobs.txt"
echo "ALLDONE $(date)" >> "$LOG"
