#!/bin/bash
# v5.49: where the gain of the learned births ends (specification docs/notes/v549_spec.md, binding).  The launcher of v5.48 with other names: the comments of v5.43's on the freeze, resuming, the log and corrections
# of the report hold here too.  New code: tools/recall_map/; queue.c is compiled by cc into the system's temporary folder.  The parts, each starts only when every JSON of the one before is there:
#   levels       96   levels_<3, 5 or D>_<seed>: the four streams of a seed are built once; what is true of the queue's products is kept in <folder>/known
#   test        384   test_<cell>_<seed>: three arms, two runs each, and four controls in the cells of rho 0.85 and 0.97
#   report        1   report.json, then report.md (read this one)
#   BRPC_V549_WORKERS  parallel jobs, default 6
#   development only: BRPC_V549_DEV, the settings for run_v549 manifest, and BRPC_V549_OUT, a folder outside the studies' own, both together
# Run (detached, resumes after a reboot; job.sh saves these variables), after "git add -f" of this file:
#   bash tools/mac/job.sh start v549 -- bash figs/recall/logs/s49_v549_run.sh
# Output in figs/recall/s49; log figs/recall/logs/s49_v549_run.log.  Stop it with "job.sh stop v549".
cd "$(dirname "$0")/../../.." || exit 1
export OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 NUMEXPR_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 CUDA_VISIBLE_DEVICES="" PYTHONDONTWRITEBYTECODE=1
SELF=figs/recall/logs/s49_v549_run.sh
CODE="calib tools/recall_map tools/compare_brpc_plantsim.py tools/recall_apart tools/recall_compare tools/recall_const tools/recall_direct tools/recall_emulator tools/recall_explore tools/recall_fast tools/recall_grid tools/recall_learn tools/recall_multi tools/recall_nine tools/recall_noise tools/recall_pop tools/recall_prior tools/recall_queue tools/recall_range tools/recall_refit tools/recall_rivals tools/recall_several tools/recall_share tools/recall_shared tools/recall_static tools/recall_switch tools/recall_versus docs/notes/v549_spec.md $SELF"
PY=".venv/Scripts/python -W ignore::FutureWarning -m tools.recall_map.run_v549"
WORKERS=${BRPC_V549_WORKERS:-6}
O=${BRPC_V549_OUT:-figs/recall/s49}
stop() { echo "s49_v549_run.sh: $* Nothing started." >&2; exit 1; }
if [ -z "${BRPC_V549_DEV:-}" ] && [ -z "${BRPC_V549_OUT:-}" ]; then KIND=--study; LOG=figs/recall/logs/s49_v549_run.log
elif [ -n "${BRPC_V549_DEV:-}" ] && [ -n "${BRPC_V549_OUT:-}" ]; then KIND=""; LOG=$O/s49_v549_run.log
else stop "a development run needs BRPC_V549_DEV and BRPC_V549_OUT together."; fi
[ -z "$KIND" ] || unset V549_CHECKS V548_CHECKS V547_CHECKS V546_CHECKS V545_CHECKS V544_CHECKS V543_CHECKS V542_CHECKS V540_CHECKS   # set by the tests, inherited by accident: the study would refuse its own streams

if [ "${1:-}" = --one ]; then         # one job
  $PY run "$2" --out "$O" $KIND > "$O/$2.txt" 2>&1
  echo "DONE $2 rc=$? $(date)" >> "$LOG"
  exit 0
fi

case "$WORKERS" in ''|*[!0-9]*|0) stop "BRPC_V549_WORKERS $WORKERS is not a number >= 1." ;; esac
mkdir -p "$O"
# settings, folder, committed files, the specification's constants and the manifest: written once, checked on every later launch
if ! err=$(eval "$PY manifest --out \"\$O\" $KIND ${BRPC_V549_DEV:-}" 2>&1 >/dev/null); then
  echo "$err" >&2
  stop "the settings, the folder, the committed files, the precheck or the manifest was refused (words above)."
fi
dev=""
[ -z "$KIND" ] && dev=" DEVELOPMENT $BRPC_V549_DEV out $O"
DIRTY=$(git status --porcelain --no-renames --untracked-files=all -- $CODE | grep -Evc '/\.DS_Store"?$')
echo "START $(date) commit $(git rev-parse HEAD) dirty $DIRTY workers $WORKERS$dev" >> "$LOG"
for part in levels test report; do
  JOBS=$($PY jobs $part --missing --out "$O" 2>/dev/null) || { echo "MISSING the jobs of $part" >> "$LOG"; echo "ALLDONE $(date)" >> "$LOG"; exit 1; }
  echo "PART $part $(echo "$JOBS" | grep -c .) jobs to do $(date)" >> "$LOG"
  [ -n "$JOBS" ] || continue
  echo "$JOBS" | xargs -P "$WORKERS" -I{} /bin/bash "$SELF" --one {}
  LEFT=$($PY jobs $part --missing --out "$O" 2>/dev/null) || LEFT="the jobs of $part"
  if [ -n "$LEFT" ]; then
    echo "$LEFT" | while read -r n; do echo "MISSING $n" >> "$LOG"; done
    echo "ALLDONE $(date)" >> "$LOG"
    exit 1
  fi
done
echo "ALLDONE $(date)" >> "$LOG"
exit 0
