#!/bin/bash
# v5.29: does borrowing the discrepancy of regimes that come back beat the paper's code in predicting the response one batch ahead, when nobody is given a change point (specification docs/notes/v529_spec.md,
# binding).  calib/ and the other tools/ stay as they are and are imported; the new code is tools/recall_borrow/.
# Six parts, one after the other; a part starts only when every JSON of the one before is there:
#   kernel       6   kernel_<emulator>: length and noise of the discrepancy from the rows of mode 0
#   ours       216   ours_<run>_<emulator>: v5.28's filter, with memory and without, and the forecasts of all arms; 24 new R4 redraws and 12 new R20 redraws, A and five ensembles
#   rivals     216   rivals_<method>_<run>_<emulators>: the paper's code with its own detectors and its forecasts, every configuration on the first 12 R4 and the first 6 R20 redraws
#   selection    1   per kind, under A and under E, the rival for the response and the one for theta, chosen on these and written once; it is never made again
#   winner     108   winner_<run>_<emulator>: these two alone on the other 12 R4 and 6 R20 redraws
#   report       1   report.json, then report.md (read this one)
# The study WAITS for v5.28: it starts only when figs/recall/s28/report.json is there and the reading R in it, particles against the grid, agrees (".venv/Scripts/python -m tools.recall_borrow.run_v529 waits" says so).
# It starts only from committed files: calib, tools/recall_borrow, the packages it imports, the specifications, the data files and the launchers equal to HEAD (this one sits in a gitignored folder: git add -f),
# v5.21's freeze.json and E_*.npz too.  run_v529 checks that at the launch and at every job, and every job compares what makes records (code, constants, streams, networks, data, library versions) with the
# folder's manifest; an edit there stops the jobs that have not started: restore the file, then the same command again; finished jobs stay.  After "chmod +x" on a launcher: chmod 644.  readings.py and
# report.py only read records and may be corrected and committed; the report names them.
#   BRPC_V529_WORKERS  parallel jobs, default 6
#   development only: BRPC_V529_DEV, the settings of a development launch for run_v529 manifest, and BRPC_V529_OUT, a folder outside the studies' own, both together ("DEVELOPMENT" in the START
#   line; the log is then <folder>/s29_v529_run.log).  For example BRPC_V529_DEV="--streams 2 --full 1 --kinds R20 --methods C-E --emulators A"
# Run (detached, resumes after a reboot; job.sh saves these variables):
#   bash tools/mac/job.sh start v529 -- bash figs/recall/logs/s29_v529_run.sh
# Output in figs/recall/s29: manifest.json, one <job>.json per job, written only at its end, and <job>.txt with the job's words; a job whose JSON exists is skipped, so rerunning resumes, after the choice of the
# rivals with that choice.  Log:
# START (date, commit, uncommitted files, workers), PART <part>, DONE <job> rc=<code> <date>, MISSING <job>, then ALLDONE; exit code 1 if a file is missing.  To make the report again: delete
# report.json and report.md, the same command.  The log, figs/recall/logs/s29_v529_run.log, never holds a result.  Stop it with "job.sh stop v529".
# Internal: "s29_v529_run.sh --one <job>" runs one job (the xargs workers).
cd "$(dirname "$0")/../../.." || exit 1
export OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 NUMEXPR_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 CUDA_VISIBLE_DEVICES="" PYTHONDONTWRITEBYTECODE=1
SELF=figs/recall/logs/s29_v529_run.sh
CODE="calib tools/recall_borrow tools/recall_memory tools/recall_static tools/recall_multi tools/recall_compare tools/compare_brpc_plantsim.py tools/recall_nine tools/recall_refit tools/recall_emulator tools/recall_grid
  tools/recall_const tools/recall_explore docs/notes/v529_spec.md docs/notes/v528_spec.md $SELF"
PY=".venv/Scripts/python -W ignore::FutureWarning -m tools.recall_borrow.run_v529"
WORKERS=${BRPC_V529_WORKERS:-6}
O=${BRPC_V529_OUT:-figs/recall/s29}
stop() { echo "s29_v529_run.sh: $* Nothing started." >&2; exit 1; }
if [ -z "${BRPC_V529_DEV:-}" ] && [ -z "${BRPC_V529_OUT:-}" ]; then KIND=--study; LOG=figs/recall/logs/s29_v529_run.log
elif [ -n "${BRPC_V529_DEV:-}" ] && [ -n "${BRPC_V529_OUT:-}" ]; then KIND=""; LOG=$O/s29_v529_run.log
else stop "a development run needs BRPC_V529_DEV and BRPC_V529_OUT together."; fi

if [ "${1:-}" = --one ]; then         # one job
  $PY run "$2" --out "$O" $KIND > "$O/$2.txt" 2>&1
  echo "DONE $2 rc=$? $(date)" >> "$LOG"
  exit 0
fi

case "$WORKERS" in ''|*[!0-9]*|0) stop "BRPC_V529_WORKERS $WORKERS is not a number >= 1." ;; esac
mkdir -p "$O"
# settings, folder, committed files, the specification's constants, v5.28's reading R and the manifest: written once, checked on every later launch
if ! err=$(eval "$PY manifest --out \"\$O\" $KIND ${BRPC_V529_DEV:-}" 2>&1 >/dev/null); then
  echo "$err" >&2
  stop "the settings, the folder, the committed files, v5.28's reading R, the precheck or the manifest was refused (words above)."
fi
dev=""
[ -z "$KIND" ] && dev=" DEVELOPMENT $BRPC_V529_DEV out $O"
DIRTY=$(git status --porcelain --no-renames --untracked-files=all -- $CODE | grep -Evc '/\.DS_Store"?$')
echo "START $(date) commit $(git rev-parse HEAD) dirty $DIRTY workers $WORKERS$dev" >> "$LOG"
BAD=0
for part in kernel ours rivals selection winner report; do
  JOBS=$($PY jobs $part --missing --out "$O" 2>/dev/null) || { echo "MISSING the jobs of $part" >> "$LOG"; echo "ALLDONE $(date)" >> "$LOG"; exit 1; }
  echo "PART $part $(echo "$JOBS" | grep -c .) jobs to do $(date)" >> "$LOG"
  [ -n "$JOBS" ] || continue
  echo "$JOBS" | xargs -P "$WORKERS" -I{} /bin/bash "$SELF" --one {}
  LEFT=$($PY jobs $part --missing --out "$O" 2>/dev/null) || LEFT="the jobs of $part"
  if [ -n "$LEFT" ]; then
    BAD=1
    echo "$LEFT" | while read -r n; do echo "MISSING $n" >> "$LOG"; done
    break
  fi
done
echo "ALLDONE $(date)" >> "$LOG"
exit $BAD
