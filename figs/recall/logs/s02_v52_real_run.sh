#!/bin/bash
# v5.2 "negative transfer", PlantSim part (calib/recall/dim_borrow.py via dim_screen.py --borrow v52; specification
# docs/notes/v52_spec.md; workdoc "v5.2 negative transfer (PlantSim)"): the 22 rules on the same stream and random
# numbers as the sources distance, all, all-always, flat, carry.  Streams: plant1-replay (recurring, SEMI-SYNTHETIC) and
# plant1 (non-recurring; fixed data, a seed changes only the particles) at 4 and at 20 rows per batch.
# Settings as v4.5: s2 = floor, --cov none, scaled mean curves, history and query M = 1024, --horizon 6.
#   BRPC_V52_SEEDS     default "1020 1021 1022" (validation); the fresh seeds "1030 1031 1032" only after the choice is frozen
#   BRPC_V52_WORKERS   parallel streams, default 5
# Run (detached, resumes after a reboot; job.sh saves these two variables):
#   bash tools/mac/job.sh start v52real -- bash figs/recall/logs/s02_v52_real_run.sh
#   BRPC_V52_SEEDS="1030 1031 1032" bash tools/mac/job.sh start v52real_fresh -- bash figs/recall/logs/s02_v52_real_run.sh
# Output in $O: one JSON per stream (atomic write) and its text; a stream whose JSON exists is skipped, so rerunning
# resumes.  $O/jobs.txt lists every stream ever asked for (a run adds its lines and keeps those of other seeds: the
# summary checks completeness against it, per --seeds).  Log: DONE <stream> rc=<code> <date>, MISSING <stream>, then
# ALLDONE; exit code 1 if a JSON is missing, so job.sh does not call the job done.
# Stop it with "job.sh stop"; killing only this bash leaves its python workers running.
cd "$(dirname "$0")/../../.." || exit 1
export OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 NUMEXPR_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 CUDA_VISIBLE_DEVICES=""
if ! .venv/Scripts/python -c "from calib.recall.dim_borrow import Borrow; assert Borrow(['v52']).v52" 2>/dev/null; then
  echo "s02_v52_real_run.sh: calib/recall/dim_borrow.py does not know --borrow v52. Nothing started." >&2
  exit 1
fi
SEEDS=${BRPC_V52_SEEDS:-1020 1021 1022}
WORKERS=${BRPC_V52_WORKERS:-5}
export O=figs/recall/s02/v5.2/real LOG=figs/recall/logs/s02_v52_real_run.log
mkdir -p "$O"
jobs() {   # name|arguments, the heaviest streams first
  local rb s
  for rb in plant1-replay:4 plant1:4 plant1-replay:20 plant1:20; do
    for s in $SEEDS; do
      echo "${rb%:*}_b${rb#*:}_s$s|--real ${rb%:*} --real_batch ${rb#*:} --seeds $s --s2 floor --particles 1024 --M_query 1024 --mc_scale auto --horizon 6 --borrow v52"
    done
  done
}
{ cat "$O/jobs.txt" 2>/dev/null; jobs; } | awk '!seen[$0]++' > "$O/jobs.txt.tmp$$" && mv "$O/jobs.txt.tmp$$" "$O/jobs.txt"
echo "START $(date) jobs $(jobs | grep -c .) seeds $SEEDS workers $WORKERS" >> "$LOG"
jobs | xargs -P "$WORKERS" -I{} bash -c 'n="${1%%|*}"; o="${1#*|}"; [ -s "$O/$n.json" ] && exit 0
  .venv/Scripts/python -m calib.recall.dim_screen $o --json "$O/$n.json" > "$O/$n.txt" 2>&1
  echo "DONE $n rc=$? $(date)" >> "$LOG"' _ {}
missing=0
for n in $(jobs | cut -d'|' -f1); do
  [ -s "$O/$n.json" ] || { echo "MISSING $n" >> "$LOG"; missing=1; }
done
echo "ALLDONE $(date)" >> "$LOG"
exit $missing
