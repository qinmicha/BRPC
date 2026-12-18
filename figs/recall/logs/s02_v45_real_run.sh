#!/bin/bash
# v4.5 "when to borrow" (calib/recall/dim_borrow.py via dim_screen.py --borrow; workdoc "v4.5 borrow rules (PlantSim)"):
# every borrow rule on the PlantSim streams, evaluated on the same stream and random numbers as the existing sources
# (distance, all, all-always, flat, carry).  Streams: plant0 (drift example, not a recall test), plant1 (non-recurring
# control), plant1-replay (recurrence test, SEMI-SYNTHETIC) at 4 rows per batch (the runner's default), and the 20-row
# control (the original paper's main PlantSim experiment uses 20 points per batch): plant1 and plant1-replay at 20 rows
# (replay: 2 chunks per level, 6 + 4 batches; plant0 at 20 rows has no window of m = 6 batches, so it is not run).
# Settings: s2 = floor (sigma 0.10), --cov none, response scale auto (scaled mean curves, as v4.4), history and query
# M = 1024, --horizon 6 (the rules with lambda are read at n = 4..6 too; the others at n <= 3); --borrow all = 16 rules.
# One JSON per stream (atomic write); a job whose JSON exists is skipped, so rerunning this script resumes.  To add seeds
# later, extend SEEDS and rerun.  The job list is written to $O/jobs.txt (the summary checks completeness against it).
# Log: DONE <job> rc=<code> <date> per job, ALLDONE at the end.  Stop it by stopping this script AND its python workers:
# killing only this bash leaves the workers running, and a restart would start their unfinished jobs a second time.
# Summary afterwards:
#   .venv/Scripts/python -m calib.recall.dim_borrow_summarize --dir figs/recall/s02/v4.5/real --seeds $SEEDS --out figs/recall/s02/v4.5/real/summary.md
cd "$(dirname "$0")/../../.." || exit 1
export OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 NUMEXPR_NUM_THREADS=1 CUDA_VISIBLE_DEVICES=""
# the v4.5 hooks must be in the code (dim_screen.screen_stream(borrow=...), dim_real.REPLAY_CHUNKS for 20-row replay)
if ! .venv/Scripts/python -c "import inspect; from calib.recall import dim_screen as D, dim_real as R; assert 'borrow' in inspect.signature(D.screen_stream).parameters and hasattr(R, 'REPLAY_CHUNKS')" 2>/dev/null; then
  echo "s02_v45_real_run.sh: calib/recall/dim_screen.py and dim_real.py do not have the v4.5 changes (--borrow, 20-row replay); apply them first. Nothing started." >&2
  exit 1
fi
SEEDS="1020 1021 1022"
WORKERS=5
PARTICLES=1024
RULES="all"
export O=figs/recall/s02/v4.5/real LOG=figs/recall/logs/s02_v45_real_run.log
mkdir -p "$O"
jobs() {
  # heaviest first (4-row streams: many candidates for pred)
  for rb in plant1-replay:4 plant0:4 plant1:4 plant1-replay:20 plant1:20; do
    r=${rb%:*}; b=${rb#*:}
    for s in $SEEDS; do
      echo "${r}_b${b}_s${s}|--real $r --real_batch $b --seeds $s --s2 floor --particles $PARTICLES --M_query $PARTICLES --mc_scale auto --horizon 6 --borrow $RULES"
    done
  done
}
jobs > "$O/jobs.txt"
echo "START $(date) jobs $(wc -l < "$O/jobs.txt")" >> "$LOG"
xargs -P "$WORKERS" -I{} bash -c 'n="${1%%|*}"; o="${1#*|}"; [ -s "$O/$n.json" ] && exit 0
  .venv/Scripts/python -m calib.recall.dim_screen $o --json "$O/$n.json" > "$O/$n.txt" 2>&1
  echo "DONE $n rc=$? $(date)" >> "$LOG"' _ {} < "$O/jobs.txt"
echo "ALLDONE $(date)" >> "$LOG"
