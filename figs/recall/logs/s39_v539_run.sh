#!/bin/bash
# v5.39: learned noise and borrowing where the residual lies below the floor and a level lies at the bound of the box (specification docs/notes/v539_spec.md, binding).
# The new code is tools/recall_floor/; everything else is imported.  Two parts: test, 400 jobs test_<cell>_<seed>, 40 seeds in 10 cells, seed by seed; report, report.json and then report.md (read this one).
# The study starts only from committed files (this launcher sits in a gitignored folder: git add -f); every job compares what makes records with the folder's manifest, as in v5.37.
# readings.py and report.py only read records and may be corrected and committed; the report names them.
#   BRPC_V539_WORKERS  parallel jobs, default 6
#   development only: BRPC_V539_DEV, the settings of a development launch ("--streams 2 [--batches N]"), and BRPC_V539_OUT, a folder outside the studies' own, both together
# Run (detached, resumes after a reboot):
#   bash tools/mac/job.sh start v539 -- bash figs/recall/logs/s39_v539_run.sh
# Output in figs/recall/s39: manifest.json, one <job>.json per job, written only at its end, and <job>.txt; a job whose JSON exists is skipped, so rerunning resumes.
# Log, never a result: START, PART, DONE <job> rc=<code>, MISSING <job>, ALLDONE; exit code 1 if a file is missing.  Stop it with "job.sh stop v539".
# Internal: "s39_v539_run.sh --one <job>" runs one job (the xargs workers).
cd "$(dirname "$0")/../../.." || exit 1
export OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 NUMEXPR_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 CUDA_VISIBLE_DEVICES="" PYTHONDONTWRITEBYTECODE=1
SELF=figs/recall/logs/s39_v539_run.sh
CODE="calib tools/recall_floor tools/compare_brpc_plantsim.py tools/recall_apart tools/recall_compare tools/recall_const tools/recall_emulator tools/recall_explore tools/recall_grid tools/recall_learn tools/recall_multi tools/recall_nine tools/recall_noise tools/recall_prior tools/recall_range tools/recall_refit tools/recall_several tools/recall_shared tools/recall_static docs/notes/v539_spec.md $SELF"
PY=".venv/Scripts/python -W ignore::FutureWarning -m tools.recall_floor.run_v539"
WORKERS=${BRPC_V539_WORKERS:-6}
O=${BRPC_V539_OUT:-figs/recall/s39}
stop() { echo "s39_v539_run.sh: $* Nothing started." >&2; exit 1; }
if [ -z "${BRPC_V539_DEV:-}" ] && [ -z "${BRPC_V539_OUT:-}" ]; then KIND=--study; LOG=figs/recall/logs/s39_v539_run.log
elif [ -n "${BRPC_V539_DEV:-}" ] && [ -n "${BRPC_V539_OUT:-}" ]; then KIND=""; LOG=$O/s39_v539_run.log
else stop "a development run needs BRPC_V539_DEV and BRPC_V539_OUT together."; fi
[ -z "$KIND" ] || unset V539_CHECKS   # set by the tests, inherited by accident: the study would refuse its own streams

if [ "${1:-}" = --one ]; then         # one job
  $PY run "$2" --out "$O" $KIND > "$O/$2.txt" 2>&1
  echo "DONE $2 rc=$? $(date)" >> "$LOG"
  exit 0
fi

case "$WORKERS" in ''|*[!0-9]*|0) stop "BRPC_V539_WORKERS $WORKERS is not a number >= 1." ;; esac
mkdir -p "$O"
# settings, folder, committed files, the specification's constants and the manifest: written once, checked on every later launch
if ! err=$(eval "$PY manifest --out \"\$O\" $KIND ${BRPC_V539_DEV:-}" 2>&1 >/dev/null); then
  echo "$err" >&2
  stop "the settings, the folder, the committed files, the precheck or the manifest was refused (words above)."
fi
dev=""
[ -z "$KIND" ] && dev=" DEVELOPMENT $BRPC_V539_DEV out $O"
DIRTY=$(git status --porcelain --no-renames --untracked-files=all -- $CODE | grep -Evc '/\.DS_Store"?$')
echo "START $(date) commit $(git rev-parse HEAD) dirty $DIRTY workers $WORKERS$dev" >> "$LOG"
for part in test report; do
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
