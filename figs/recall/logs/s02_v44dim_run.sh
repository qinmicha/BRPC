#!/bin/bash
# v4.4 dim screen (calib/recall/dim_screen.py): dimension cases x batch rule x seeds x phase modes, plus the PlantSim
# streams (calib/recall/dim_real.py), each scaled (primary) and unscaled (shown beside it).  Roles: plant0 = drift
# example (not a recall test), plant1 = non-recurring control, plant1-replay = recurrence test (SEMI-SYNTHETIC).
# One JSON per stream (atomic write); a job whose JSON exists is skipped, so rerunning this script resumes.  To add
# seeds later, extend SEEDS and rerun: finished seeds are skipped.  The job list is written to $O/jobs.txt (the summary
# checks completeness against it).  Log: DONE <job> rc=<code> <date> per job, ALLDONE at the end.
# Particles: history (filter + FFBSm of closed segments, O(M^2)) M = PARTICLES; query and carry filters M_QUERY = 65536
# for dtheta >= 2 (M = 1024 starves them at dtheta = 5: ESS about 1 particle after batch tau from the flat prior), the
# history's M for dtheta = 1.  HIST_M_D5 = history M of the dtheta = 5 cases (1024 = PARTICLES; check at (5,5), 30
# segments, query 65536: history 4096 instead of 1024 changes distance by -0.007 +- 0.011 at revisits (inside the noise)
# but all-always by -0.042 +- 0.012, i.e. distance - all is biased towards distance by about 0.035 at M = 1024;
# 4096 costs about +50-65 min per (5,5) stream).  (1,1) runs batch fixed only: grow = fixed at dx = 1.
# Transition: per coordinate a uniform jump with probability h = 0.02, independently, so a particle jumps in some
# coordinate with probability 1 - (1 - h)^dtheta = 0.0396 at dtheta = 2 and 0.0961 at dtheta = 5 (the 1-D tuned h).
# Summary afterwards:
#   .venv/Scripts/python -m calib.recall.dim_summarize --dir figs/recall/s02/v4.4dim --seeds $SEEDS --out figs/recall/s02/v4.4dim/summary.md
cd "$(dirname "$0")/../../.." || exit 1
export OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 NUMEXPR_NUM_THREADS=1 CUDA_VISIBLE_DEVICES=""
SEEDS="1020 1021 1022"
WORKERS=5
PARTICLES=1024
HIST_M_D5=$PARTICLES
M_QUERY=65536
export O=figs/recall/s02/v4.4dim LOG=figs/recall/logs/s02_v44dim_run.log
mkdir -p "$O"
jobs() {
  # heaviest first (query filters: cost ~ M_QUERY x N x dx)
  for cb in 5x5_grow 5x2_grow 5x1_grow 5x5_fixed 5x2_fixed 2x2_grow 2x1_grow 5x1_fixed 2x2_fixed 2x1_fixed 1x1_fixed; do
    c=${cb%_*}; b=${cb#*_}
    dx=${c%x*}; dt=${c#*x}
    if [ "$dt" -ge 2 ]; then mq=$M_QUERY; else mq=$PARTICLES; fi
    if [ "$dt" -ge 5 ]; then mh=$HIST_M_D5; else mh=$PARTICLES; fi
    for s in $SEEDS; do
      for p in reset random; do
        echo "c${c}_${b}_s${s}_${p}|--dx $dx --dtheta $dt --batch $b --seeds $s --phase $p --particles $mh --M_query $mq"
      done
    done
  done
  for r in plant0 plant1 plant1-replay; do
    for s in $SEEDS; do
      echo "real_${r}_s${s}|--real $r --seeds $s --particles $PARTICLES --M_query $PARTICLES --mc_scale auto"
      echo "real_${r}_unscaled_s${s}|--real $r --seeds $s --particles $PARTICLES --M_query $PARTICLES --mc_scale 1"
    done
  done
}
jobs > "$O/jobs.txt"
echo "START $(date) jobs $(wc -l < "$O/jobs.txt")" >> "$LOG"
xargs -P "$WORKERS" -I{} bash -c 'n="${1%%|*}"; o="${1#*|}"; [ -s "$O/$n.json" ] && exit 0
  .venv/Scripts/python -m calib.recall.dim_screen $o --json "$O/$n.json" > "$O/$n.txt" 2>&1
  echo "DONE $n rc=$? $(date)" >> "$LOG"' _ {} < "$O/jobs.txt"
echo "ALLDONE $(date)" >> "$LOG"
