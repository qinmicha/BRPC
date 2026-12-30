#!/bin/bash
# v5.40: how often must regimes return before borrowing pays against the paper's code, on a second simulator family (specification docs/notes/v540_spec.md, binding).
# calib/ and the other tools/ stay as they are and are imported; the new code is tools/recall_share/.  Six parts; one starts only when every JSON of the one before is there:
#   choice      60   choice_<cell>_<seed>: every configuration of the paper's code on 12 streams of 5 cells that nothing else uses
#   shortlist    1   per cell, the best 3 for RET and the best 3 for ALL
#   again       60   again_<cell>_<seed>: a second repetition of these on the same streams, and both of the best one for each score with half and double the motion scale
#   selection    1   per cell, for RET and for ALL, the best configuration over both repetitions, written once
#   test       216   test_<cell>_<seed>: 48 streams in each of the 4 cells with 4 rows, 24 in the one with 20; our arms and the chosen configurations
#   report       1   report.json, then report.md (read this one)
# The study starts only from committed files: calib, tools/recall_share, the packages it imports, the specification and this launcher equal to HEAD (it sits in a gitignored folder: git add -f).
# run_v540 checks that at the launch and at every job, and every job compares what makes records (code, constants, streams, data, library versions) with the folder's manifest; an edit there stops the
# jobs that have not started: restore the file, then the same command again; finished jobs stay.  After "chmod +x" on this file: chmod 644.  readings.py and report.py only read records and may be
# corrected and committed; the report names them.
#   BRPC_V540_WORKERS  parallel jobs, default 6
#   development only: BRPC_V540_DEV, the settings of a development launch for run_v540 manifest, and BRPC_V540_OUT, a folder outside the studies' own, both together ("DEVELOPMENT" in the START
#   line; the log is then <folder>/s40_v540_run.log).  For example BRPC_V540_DEV="--streams 2 --cells S10,S0"
# Run (detached, resumes after a reboot; job.sh saves these variables):
#   bash tools/mac/job.sh start v540 -- bash figs/recall/logs/s40_v540_run.sh
# Output in figs/recall/s40: manifest.json, one <job>.json per job, written only at its end, and <job>.txt with the job's words; a job whose JSON exists is skipped, so rerunning resumes.
# Log: START (date, commit, uncommitted files, workers), PART <part>, DONE <job> rc=<code> <date>, MISSING <job>, then ALLDONE; exit code 1 if a file is missing.  To make the report again: delete
# report.json and report.md, the same command.  The log, figs/recall/logs/s40_v540_run.log, never holds a result.  Stop it with "job.sh stop v540".
# Internal: "s40_v540_run.sh --one <job>" runs one job (the xargs workers).
cd "$(dirname "$0")/../../.." || exit 1
export OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 NUMEXPR_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 CUDA_VISIBLE_DEVICES="" PYTHONDONTWRITEBYTECODE=1
SELF=figs/recall/logs/s40_v540_run.sh
CODE="calib tools/recall_share tools/compare_brpc_plantsim.py tools/recall_apart tools/recall_compare tools/recall_const tools/recall_emulator tools/recall_explore tools/recall_grid tools/recall_learn tools/recall_multi tools/recall_nine tools/recall_noise tools/recall_prior tools/recall_range tools/recall_refit tools/recall_several tools/recall_shared tools/recall_static tools/recall_versus docs/notes/v540_spec.md $SELF"
PY=".venv/Scripts/python -W ignore::FutureWarning -m tools.recall_share.run_v540"
WORKERS=${BRPC_V540_WORKERS:-6}
O=${BRPC_V540_OUT:-figs/recall/s40}
stop() { echo "s40_v540_run.sh: $* Nothing started." >&2; exit 1; }
if [ -z "${BRPC_V540_DEV:-}" ] && [ -z "${BRPC_V540_OUT:-}" ]; then KIND=--study; LOG=figs/recall/logs/s40_v540_run.log
elif [ -n "${BRPC_V540_DEV:-}" ] && [ -n "${BRPC_V540_OUT:-}" ]; then KIND=""; LOG=$O/s40_v540_run.log
else stop "a development run needs BRPC_V540_DEV and BRPC_V540_OUT together."; fi
[ -z "$KIND" ] || unset V540_CHECKS   # set by the tests, inherited by accident: the study would refuse its own streams

if [ "${1:-}" = --one ]; then         # one job
  $PY run "$2" --out "$O" $KIND > "$O/$2.txt" 2>&1
  echo "DONE $2 rc=$? $(date)" >> "$LOG"
  exit 0
fi

case "$WORKERS" in ''|*[!0-9]*|0) stop "BRPC_V540_WORKERS $WORKERS is not a number >= 1." ;; esac
mkdir -p "$O"
# settings, folder, committed files, the specification's constants and the manifest: written once, checked on every later launch
if ! err=$(eval "$PY manifest --out \"\$O\" $KIND ${BRPC_V540_DEV:-}" 2>&1 >/dev/null); then
  echo "$err" >&2
  stop "the settings, the folder, the committed files, the precheck or the manifest was refused (words above)."
fi
dev=""
[ -z "$KIND" ] && dev=" DEVELOPMENT $BRPC_V540_DEV out $O"
DIRTY=$(git status --porcelain --no-renames --untracked-files=all -- $CODE | grep -Evc '/\.DS_Store"?$')
echo "START $(date) commit $(git rev-parse HEAD) dirty $DIRTY workers $WORKERS$dev" >> "$LOG"
for part in choice shortlist again selection test report; do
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
