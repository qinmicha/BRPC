#!/bin/bash
# v5.33: when theta and the simulator's error return apart, which evidence should say that a regime is back: theta, the response, or both (specification docs/notes/v533_spec.md, binding)?
# calib/ and the other tools/ stay as they are and are imported; the new code is tools/recall_apart/.  Two parts; the second starts only when every JSON of the first is there:
#   ours        78   ours_<cell>_<seed>: 78 synthetic streams (A 24, B 24, D 30), six arms, two ordinary runs and two large runs of four of them, forecasts, the stream's audit
#   report       1   report.json, then report.md (read this one)
# The study starts only from committed files: calib, tools/recall_apart, the packages it imports, the specification and this launcher equal to HEAD (it sits in a gitignored folder: git add -f).
# run_v533 checks that at the launch and at every job, and every job compares what makes records (code, constants, streams, data, library versions) with the folder's manifest; an edit there stops the
# jobs that have not started: restore the file, then the same command again; finished jobs stay.  After "chmod +x" on this file: chmod 644.  readings.py and report.py only read records and may be
# corrected and committed; the report names them.
#   BRPC_V533_WORKERS  parallel jobs, default 6
#   development only: BRPC_V533_DEV, the settings of a development launch for run_v533 manifest, and BRPC_V533_OUT, a folder outside the studies' own, both together ("DEVELOPMENT" in the START
#   line; the log is then <folder>/s33_v533_run.log).  For example BRPC_V533_DEV="--streams 2 --cells A,D --large 0"
# Run (detached, resumes after a reboot; job.sh saves these variables):
#   bash tools/mac/job.sh start v533 -- bash figs/recall/logs/s33_v533_run.sh
# Output in figs/recall/s33: manifest.json, one <job>.json per job, written only at its end, and <job>.txt with the job's words; a job whose JSON exists is skipped, so rerunning resumes.
# Log: START (date, commit, uncommitted files, workers), PART <part>, DONE <job> rc=<code> <date>, MISSING <job>, then ALLDONE; exit code 1 if a file is missing.  To make the report again: delete
# report.json and report.md, the same command.  The log, figs/recall/logs/s33_v533_run.log, never holds a result.  Stop it with "job.sh stop v533".
# Internal: "s33_v533_run.sh --one <job>" runs one job (the xargs workers).
cd "$(dirname "$0")/../../.." || exit 1
export OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 NUMEXPR_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 CUDA_VISIBLE_DEVICES="" PYTHONDONTWRITEBYTECODE=1
SELF=figs/recall/logs/s33_v533_run.sh
CODE="calib tools/recall_apart tools/recall_prior tools/recall_several tools/recall_multi tools/recall_shared tools/recall_static tools/recall_learn tools/recall_compare tools/compare_brpc_plantsim.py tools/recall_nine tools/recall_refit
  tools/recall_emulator tools/recall_grid tools/recall_const tools/recall_explore docs/notes/v533_spec.md $SELF"
PY=".venv/Scripts/python -W ignore::FutureWarning -m tools.recall_apart.run_v533"
WORKERS=${BRPC_V533_WORKERS:-6}
O=${BRPC_V533_OUT:-figs/recall/s33}
stop() { echo "s33_v533_run.sh: $* Nothing started." >&2; exit 1; }
if [ -z "${BRPC_V533_DEV:-}" ] && [ -z "${BRPC_V533_OUT:-}" ]; then KIND=--study; LOG=figs/recall/logs/s33_v533_run.log
elif [ -n "${BRPC_V533_DEV:-}" ] && [ -n "${BRPC_V533_OUT:-}" ]; then KIND=""; LOG=$O/s33_v533_run.log
else stop "a development run needs BRPC_V533_DEV and BRPC_V533_OUT together."; fi
[ -z "$KIND" ] || unset V533_CHECKS   # set by the tests, inherited by accident: the study would refuse its own streams

if [ "${1:-}" = --one ]; then         # one job
  $PY run "$2" --out "$O" $KIND > "$O/$2.txt" 2>&1
  echo "DONE $2 rc=$? $(date)" >> "$LOG"
  exit 0
fi

case "$WORKERS" in ''|*[!0-9]*|0) stop "BRPC_V533_WORKERS $WORKERS is not a number >= 1." ;; esac
mkdir -p "$O"
# settings, folder, committed files, the specification's constants and the manifest: written once, checked on every later launch
if ! err=$(eval "$PY manifest --out \"\$O\" $KIND ${BRPC_V533_DEV:-}" 2>&1 >/dev/null); then
  echo "$err" >&2
  stop "the settings, the folder, the committed files, the precheck or the manifest was refused (words above)."
fi
dev=""
[ -z "$KIND" ] && dev=" DEVELOPMENT $BRPC_V533_DEV out $O"
DIRTY=$(git status --porcelain --no-renames --untracked-files=all -- $CODE | grep -Evc '/\.DS_Store"?$')
echo "START $(date) commit $(git rev-parse HEAD) dirty $DIRTY workers $WORKERS$dev" >> "$LOG"
for part in ours report; do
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
