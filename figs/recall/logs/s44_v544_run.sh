#!/bin/bash
# v5.44: the residual variance decides how many regimes the filter sees (specification docs/notes/v544_spec.md, binding).  The launcher of v5.43 with other names: its comments on the freeze, resuming, the log
# and corrections of the report hold here too.  New code: tools/recall_variance/.  The parts, each starts only when every JSON of the one before is there:
#   levels       50   levels_<family>_<seed>: every stream of a seed is built once; which thetas are identified at both sizes of the error is kept in <folder>/known.  Family A takes minutes a job
#   walk0        40   BRPC's first lists on 5 choice streams of 8 cells
#   list1, walk1 .. list4, walk4   1 and 40 each: the neighbours of the best; in rounds 3 and 4 a job of a cell whose choices are inside their lists ends at once
#   pick          1   the choices, written once; needs v5.43's figs/recall/s43/pick.json
#   test        160   test_<cell>_<seed>: SW, SW one, SW noise, BRPC, BRPC noise
#   report        1   report.json, then report.md (read this one)
#   BRPC_V544_WORKERS  parallel jobs, default 6
#   development only: BRPC_V544_DEV, the settings for run_v544 manifest, and BRPC_V544_OUT, a folder outside the studies' own, both together
# Run (detached, resumes after a reboot; job.sh saves these variables), after "git add -f" of this file:
#   bash tools/mac/job.sh start v544 -- bash figs/recall/logs/s44_v544_run.sh
# Output in figs/recall/s44; log figs/recall/logs/s44_v544_run.log.  Stop it with "job.sh stop v544".
cd "$(dirname "$0")/../../.." || exit 1
export OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 NUMEXPR_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 CUDA_VISIBLE_DEVICES="" PYTHONDONTWRITEBYTECODE=1
SELF=figs/recall/logs/s44_v544_run.sh
CODE="calib tools/recall_variance tools/recall_direct tools/recall_fast tools/recall_switch tools/recall_share tools/compare_brpc_plantsim.py tools/recall_apart tools/recall_compare tools/recall_const tools/recall_emulator tools/recall_explore tools/recall_grid tools/recall_learn tools/recall_multi tools/recall_nine tools/recall_noise tools/recall_prior tools/recall_range tools/recall_refit tools/recall_several tools/recall_shared tools/recall_static tools/recall_versus docs/notes/v544_spec.md $SELF"
PY=".venv/Scripts/python -W ignore::FutureWarning -m tools.recall_variance.run_v544"
WORKERS=${BRPC_V544_WORKERS:-6}
O=${BRPC_V544_OUT:-figs/recall/s44}
stop() { echo "s44_v544_run.sh: $* Nothing started." >&2; exit 1; }
if [ -z "${BRPC_V544_DEV:-}" ] && [ -z "${BRPC_V544_OUT:-}" ]; then KIND=--study; LOG=figs/recall/logs/s44_v544_run.log
elif [ -n "${BRPC_V544_DEV:-}" ] && [ -n "${BRPC_V544_OUT:-}" ]; then KIND=""; LOG=$O/s44_v544_run.log
else stop "a development run needs BRPC_V544_DEV and BRPC_V544_OUT together."; fi
[ -z "$KIND" ] || unset V544_CHECKS V543_CHECKS V542_CHECKS V540_CHECKS   # set by the tests, inherited by accident: the study would refuse its own streams

if [ "${1:-}" = --one ]; then         # one job
  $PY run "$2" --out "$O" $KIND > "$O/$2.txt" 2>&1
  echo "DONE $2 rc=$? $(date)" >> "$LOG"
  exit 0
fi

case "$WORKERS" in ''|*[!0-9]*|0) stop "BRPC_V544_WORKERS $WORKERS is not a number >= 1." ;; esac
mkdir -p "$O"
# settings, folder, committed files, the specification's constants and the manifest: written once, checked on every later launch
if ! err=$(eval "$PY manifest --out \"\$O\" $KIND ${BRPC_V544_DEV:-}" 2>&1 >/dev/null); then
  echo "$err" >&2
  stop "the settings, the folder, the committed files, the precheck or the manifest was refused (words above)."
fi
dev=""
[ -z "$KIND" ] && dev=" DEVELOPMENT $BRPC_V544_DEV out $O"
DIRTY=$(git status --porcelain --no-renames --untracked-files=all -- $CODE | grep -Evc '/\.DS_Store"?$')
echo "START $(date) commit $(git rev-parse HEAD) dirty $DIRTY workers $WORKERS$dev" >> "$LOG"
for part in levels walk0 list1 walk1 list2 walk2 list3 walk3 list4 walk4 pick test report; do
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
