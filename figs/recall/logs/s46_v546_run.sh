#!/bin/bash
# v5.46: the switching filter with a learned population of thetas (specification docs/notes/v546_spec.md, binding).  The launcher of v5.45 with other names: the comments of v5.43's on the freeze, resuming, the log
# and corrections of the report hold here too.  New code: tools/recall_pop/; queue.c is compiled by cc into the system's temporary folder.  The parts, each starts only when every JSON of the one before is there:
#   levels       75   levels_<A, B or D>_<seed>: every stream of a seed is built once; which thetas are identified and what is true of the queue's products are kept in <folder>/known
#   walk0        30   BRPC's first list on 5 choice streams of the 6 cells where products are alike
#   list1, walk1 .. list4, walk4   1 and 30 each: the neighbours of the best; in rounds 3 and 4 a job of a cell whose choice is inside its list ends at once
#   pick          1   the choices, written once
#   test        304   test_<cell>_<seed>: SW, POP, mix learned, BRPC, BRPC-pool, POP half where nothing returns; in Am0 and Bm0 the first three alone, no BRPC-pool in Au10, Bu10, Du10
# The manifest of the study is refused unless figs/recall/s45/report.json passes kill rule K1.
#   report        1   report.json, then report.md (read this one)
#   BRPC_V546_WORKERS  parallel jobs, default 6
#   development only: BRPC_V546_DEV, the settings for run_v546 manifest, and BRPC_V546_OUT, a folder outside the studies' own, both together
# Run (detached, resumes after a reboot; job.sh saves these variables), after "git add -f" of this file:
#   bash tools/mac/job.sh start v546 -- bash figs/recall/logs/s46_v546_run.sh
# Output in figs/recall/s46; log figs/recall/logs/s46_v546_run.log.  Stop it with "job.sh stop v546".
cd "$(dirname "$0")/../../.." || exit 1
export OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 NUMEXPR_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 CUDA_VISIBLE_DEVICES="" PYTHONDONTWRITEBYTECODE=1
SELF=figs/recall/logs/s46_v546_run.sh
CODE="calib tools/recall_pop tools/recall_queue tools/recall_direct tools/recall_fast tools/recall_switch tools/recall_share tools/compare_brpc_plantsim.py tools/recall_apart tools/recall_compare tools/recall_const tools/recall_emulator tools/recall_explore tools/recall_grid tools/recall_learn tools/recall_multi tools/recall_nine tools/recall_noise tools/recall_prior tools/recall_range tools/recall_refit tools/recall_several tools/recall_shared tools/recall_static tools/recall_versus figs/recall/s43/pick.json docs/notes/v546_spec.md $SELF"
PY=".venv/Scripts/python -W ignore::FutureWarning -m tools.recall_pop.run_v546"
WORKERS=${BRPC_V546_WORKERS:-6}
O=${BRPC_V546_OUT:-figs/recall/s46}
stop() { echo "s46_v546_run.sh: $* Nothing started." >&2; exit 1; }
if [ -z "${BRPC_V546_DEV:-}" ] && [ -z "${BRPC_V546_OUT:-}" ]; then KIND=--study; LOG=figs/recall/logs/s46_v546_run.log
elif [ -n "${BRPC_V546_DEV:-}" ] && [ -n "${BRPC_V546_OUT:-}" ]; then KIND=""; LOG=$O/s46_v546_run.log
else stop "a development run needs BRPC_V546_DEV and BRPC_V546_OUT together."; fi
[ -z "$KIND" ] || unset V546_CHECKS V545_CHECKS V544_CHECKS V543_CHECKS V542_CHECKS V540_CHECKS   # set by the tests, inherited by accident: the study would refuse its own streams

if [ "${1:-}" = --one ]; then         # one job
  $PY run "$2" --out "$O" $KIND > "$O/$2.txt" 2>&1
  echo "DONE $2 rc=$? $(date)" >> "$LOG"
  exit 0
fi

case "$WORKERS" in ''|*[!0-9]*|0) stop "BRPC_V546_WORKERS $WORKERS is not a number >= 1." ;; esac
mkdir -p "$O"
# settings, folder, committed files, the specification's constants and the manifest: written once, checked on every later launch
if ! err=$(eval "$PY manifest --out \"\$O\" $KIND ${BRPC_V546_DEV:-}" 2>&1 >/dev/null); then
  echo "$err" >&2
  stop "the settings, the folder, the committed files, the precheck or the manifest was refused (words above)."
fi
dev=""
[ -z "$KIND" ] && dev=" DEVELOPMENT $BRPC_V546_DEV out $O"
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
