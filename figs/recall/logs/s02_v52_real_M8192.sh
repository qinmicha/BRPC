#!/bin/bash
# v5.2 sensitivity, validation seeds only: the PlantSim jobs of s02_v52_real_run.sh with 8192 query particles (history 1024),
# to separate particle noise (about 20 flat particles at w_flat = 0.02 and 1024) from the effect of borrowing.
# Not part of the choice or the conditions.  Resumable (finished JSONs are skipped).  Output figs/recall/s02/v5.2/real_M8192.
cd "$(dirname "$0")/../../.." || exit 1
export OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 NUMEXPR_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1
export O=figs/recall/s02/v5.2/real_M8192 LOG=figs/recall/logs/s02_v52_real_M8192.log
mkdir -p "$O"
sed 's/--M_query 1024/--M_query 8192/' figs/recall/s02/v5.2/real/jobs.txt | grep -E '_s102[012]\|' > "$O/jobs.txt"
xargs -P 5 -I{} bash -c 'n="${1%%|*}"; o="${1#*|}"; [ -s "$O/$n.json" ] && exit 0
  .venv/Scripts/python -m calib.recall.dim_screen $o --json "$O/$n.json" > "$O/$n.txt" 2>&1
  echo "DONE $n rc=$? $(date)" >> "$LOG"' _ {} < "$O/jobs.txt"
[ "$(ls "$O"/*.json 2>/dev/null | wc -l)" -eq 12 ]
