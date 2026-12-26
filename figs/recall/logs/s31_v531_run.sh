#!/bin/bash
# v5.31: the complete method with several parameters (v5.30's filter with a guided move, v5.29's borrowed discrepancy when theta may move) against the paper's code on synthetic streams
# (specification docs/notes/v531_spec.md, binding).  calib/ and the other tools/ stay as they are and are imported; the new code is tools/recall_several/.
# Five parts, one after the other; a part starts only when every JSON of the one before is there:
#   ours       114   grid_<unit>: `learn` on a grid, 6 streams with d = 2; ours_<unit>: `learn` and `learn m=0`, ordinary and large runs, 108 streams with d = 5
#   rivals      48   rivals_<unit>: the eleven configurations of the paper's code on the first 12 streams of every cell with d = 5
#   selection    1   the rivals of every cell, chosen on these and written once; it is never made again
#   winner      60   winner_<unit>: the chosen configurations on the held-out streams
#   report       1   report.json, then report.md (read this one)
# The study starts only from committed files: calib, tools/recall_several, the packages it imports, the specification and this launcher equal to HEAD (it sits in a gitignored folder: git add -f).
# run_v531 checks that at the launch and at every job, and every job compares what makes records (code, constants, streams, library versions) with the folder's manifest; an edit there stops the
# jobs that have not started: restore the file, then the same command again; finished jobs stay.  After "chmod +x" on this file: chmod 644.  report.py only reads records and may be corrected and
# committed; the report names it.
#   BRPC_V531_WORKERS  parallel jobs, default 6
#   development only: BRPC_V531_DEV, the settings of a development launch for run_v531 manifest, and BRPC_V531_OUT, a folder outside the studies' own, both together ("DEVELOPMENT" in the START
#   line; the log is then <folder>/s31_v531_run.log).  For example BRPC_V531_DEV="--streams 2 --full 1 --cells C5 --configs 'BRPC-F 1024'"
# Run (detached, resumes after a reboot; job.sh saves these variables):
#   bash tools/mac/job.sh start v531 -- bash figs/recall/logs/s31_v531_run.sh
# Output in figs/recall/s31: manifest.json, one <job>.json per job, written only at its end, and <job>.txt with the job's words; a job whose JSON exists is skipped, so rerunning resumes, after the
# choice of the rivals with that choice.  Log: START (date, commit, uncommitted files, workers), PART <part>, DONE <job> rc=<code> <date>, MISSING <job>, then ALLDONE; exit code 1 if a file is
# missing.  To make the report again: delete report.json and report.md, the same command.  The log, figs/recall/logs/s31_v531_run.log, never holds a result.  Stop it with "job.sh stop v531".
# Internal: "s31_v531_run.sh --one <job>" runs one job (the xargs workers).
cd "$(dirname "$0")/../../.." || exit 1
export OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 NUMEXPR_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 CUDA_VISIBLE_DEVICES="" PYTHONDONTWRITEBYTECODE=1
SELF=figs/recall/logs/s31_v531_run.sh
CODE="calib tools/recall_several tools/recall_multi tools/recall_shared tools/recall_static tools/recall_learn tools/recall_compare tools/compare_brpc_plantsim.py tools/recall_nine tools/recall_refit
  tools/recall_emulator tools/recall_grid tools/recall_const tools/recall_explore docs/notes/v531_spec.md $SELF"
PY=".venv/Scripts/python -W ignore::FutureWarning -m tools.recall_several.run_v531"
WORKERS=${BRPC_V531_WORKERS:-6}
O=${BRPC_V531_OUT:-figs/recall/s31}
stop() { echo "s31_v531_run.sh: $* Nothing started." >&2; exit 1; }
if [ -z "${BRPC_V531_DEV:-}" ] && [ -z "${BRPC_V531_OUT:-}" ]; then KIND=--study; LOG=figs/recall/logs/s31_v531_run.log
elif [ -n "${BRPC_V531_DEV:-}" ] && [ -n "${BRPC_V531_OUT:-}" ]; then KIND=""; LOG=$O/s31_v531_run.log
else stop "a development run needs BRPC_V531_DEV and BRPC_V531_OUT together."; fi
[ -z "$KIND" ] || unset V531_CHECKS   # set by the tests, inherited by accident: the study would refuse its own streams

if [ "${1:-}" = --one ]; then         # one job
  $PY run "$2" --out "$O" $KIND > "$O/$2.txt" 2>&1
  echo "DONE $2 rc=$? $(date)" >> "$LOG"
  exit 0
fi

case "$WORKERS" in ''|*[!0-9]*|0) stop "BRPC_V531_WORKERS $WORKERS is not a number >= 1." ;; esac
mkdir -p "$O"
# settings, folder, committed files, the specification's constants and the manifest: written once, checked on every later launch
if ! err=$(eval "$PY manifest --out \"\$O\" $KIND ${BRPC_V531_DEV:-}" 2>&1 >/dev/null); then
  echo "$err" >&2
  stop "the settings, the folder, the committed files, the precheck or the manifest was refused (words above)."
fi
dev=""
[ -z "$KIND" ] && dev=" DEVELOPMENT $BRPC_V531_DEV out $O"
DIRTY=$(git status --porcelain --no-renames --untracked-files=all -- $CODE | grep -Evc '/\.DS_Store"?$')
echo "START $(date) commit $(git rev-parse HEAD) dirty $DIRTY workers $WORKERS$dev" >> "$LOG"
for part in ours rivals selection winner report; do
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
