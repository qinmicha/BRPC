#!/bin/bash
# v5.51: a supplement to the forecasts (specification docs/notes/v551_spec.md, binding).  The launcher of v5.48 with other names: the comments of v5.43's on the freeze, resuming, the log and corrections
# of the report hold here too.  New code: tools/recall_supplement/; queue.c is compiled by cc into the system's temporary folder.  The parts, each starts only when every JSON of the one before is there:
#   levels      100   levels_<D, E, A or B>_<seed>: the streams of a seed are built once; which thetas are identified and what is true of the queue's products is kept in <folder>/known
#   test        200   test_<cell>_<seed>: two runs of POP, which give the three arms of ours, and two of BRPC; one in Enear; no BRPC in Eown and Bown
#   report        1   report.json, then report.md (read this one)
#   BRPC_V551_WORKERS  parallel jobs, default 6
#   development only: BRPC_V551_DEV, the settings for run_v551 manifest, and BRPC_V551_OUT, a folder outside the studies' own, both together
# Run (detached, resumes after a reboot; job.sh saves these variables), after "git add -f" of this file:
#   bash tools/mac/job.sh start v551 -- bash figs/recall/logs/s51_v551_run.sh
# Output in figs/recall/s51; log figs/recall/logs/s51_v551_run.log.  Stop it with "job.sh stop v551".
cd "$(dirname "$0")/../../.." || exit 1
export OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 NUMEXPR_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 CUDA_VISIBLE_DEVICES="" PYTHONDONTWRITEBYTECODE=1
SELF=figs/recall/logs/s51_v551_run.sh
CODE="calib tools/recall_supplement tools/compare_brpc_plantsim.py tools/recall_apart tools/recall_compare tools/recall_const tools/recall_direct tools/recall_emulator tools/recall_explore tools/recall_fast tools/recall_final tools/recall_forecast tools/recall_grid tools/recall_learn tools/recall_multi tools/recall_nine tools/recall_noise tools/recall_pop tools/recall_prior tools/recall_queue tools/recall_range tools/recall_refit tools/recall_rivals tools/recall_several tools/recall_share tools/recall_shared tools/recall_static tools/recall_switch tools/recall_versus docs/notes/v551_spec.md figs/recall/s47/pick.json $SELF"
PY=".venv/Scripts/python -W ignore::FutureWarning -m tools.recall_supplement.run_v551"
WORKERS=${BRPC_V551_WORKERS:-6}
O=${BRPC_V551_OUT:-figs/recall/s51}
stop() { echo "s51_v551_run.sh: $* Nothing started." >&2; exit 1; }
if [ -z "${BRPC_V551_DEV:-}" ] && [ -z "${BRPC_V551_OUT:-}" ]; then KIND=--study; LOG=figs/recall/logs/s51_v551_run.log
elif [ -n "${BRPC_V551_DEV:-}" ] && [ -n "${BRPC_V551_OUT:-}" ]; then KIND=""; LOG=$O/s51_v551_run.log
else stop "a development run needs BRPC_V551_DEV and BRPC_V551_OUT together."; fi
[ -z "$KIND" ] || unset V551_CHECKS V550_CHECKS V549_CHECKS V548_CHECKS V547_CHECKS V546_CHECKS V545_CHECKS V544_CHECKS V543_CHECKS V542_CHECKS V540_CHECKS   # set by the tests, inherited by accident: the study would refuse its own streams

if [ "${1:-}" = --one ]; then         # one job
  $PY run "$2" --out "$O" $KIND > "$O/$2.txt" 2>&1
  echo "DONE $2 rc=$? $(date)" >> "$LOG"
  exit 0
fi

case "$WORKERS" in ''|*[!0-9]*|0) stop "BRPC_V551_WORKERS $WORKERS is not a number >= 1." ;; esac
mkdir -p "$O"
# settings, folder, committed files, the specification's constants and the manifest: written once, checked on every later launch
if ! err=$(eval "$PY manifest --out \"\$O\" $KIND ${BRPC_V551_DEV:-}" 2>&1 >/dev/null); then
  echo "$err" >&2
  stop "the settings, the folder, the committed files, the precheck or the manifest was refused (words above)."
fi
dev=""
[ -z "$KIND" ] && dev=" DEVELOPMENT $BRPC_V551_DEV out $O"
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
