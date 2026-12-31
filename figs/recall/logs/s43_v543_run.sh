#!/bin/bash
# v5.43: the switching filter SW directly against BRPC, and where its assumptions break (specification docs/notes/v543_spec.md, binding).
# calib/ and the other tools/ stay as they are and are imported; the new code is tools/recall_direct/.  The parts, each starts only when every JSON of the one before is there:
#   levels       64   levels_<family>_<seed>: every stream of a seed is built once, the answers which thetas are identified are kept in <folder>/known
#   walk0        56   BRPC's first list on 8 choice streams of 7 cells
#   list1, walk1 .. list4, walk4   1 and 56 each: the neighbours of the best; in rounds 3 and 4 a job of a cell whose choice is inside its list ends at once
#   pick          1   the choice, written once
#   test        256   test_<cell>_<seed>: SW, reset learned, mix learned (not in the cells of the claims) and BRPC on 24 streams of the 6 cells of the claims and 16 of 7 others
#   report        1   report.json, then report.md (read this one)
# It needs v5.42's figs/recall/s42/pick.json, reads it and writes nothing there.
# The study starts only from committed files: calib, tools/recall_direct, the packages it imports, the specification and this launcher equal to HEAD (it sits in a gitignored folder: git add -f).
# run_v543 checks that at the launch and at every job, and every job compares what makes records (code, constants, streams, v5.42's choice, library versions) with the folder's manifest; an edit there
# stops the jobs that have not started: restore the file, then the same command again; finished jobs stay.  After "chmod +x" on this file: chmod 644.  readings.py and report.py only read records and may be
# corrected and committed; the report names them.
#   BRPC_V543_WORKERS  parallel jobs, default 6
#   development only: BRPC_V543_DEV, the settings of a development launch for run_v543 manifest, and BRPC_V543_OUT, a folder outside the studies' own, both together ("DEVELOPMENT" in the START
#   line; the log is then <folder>/s43_v543_run.log).  For example BRPC_V543_DEV="--streams 1"
# Run (detached, resumes after a reboot; job.sh saves these variables):
#   bash tools/mac/job.sh start v543 -- bash figs/recall/logs/s43_v543_run.sh
# Output in figs/recall/s43: manifest.json, one <job>.json per job, written only at its end, and <job>.txt with the job's words; a job whose JSON exists is skipped, so rerunning resumes.
# Log: START (date, commit, uncommitted files, workers), PART <part>, DONE <job> rc=<code> <date>, MISSING <job>, then ALLDONE; exit code 1 if a file is missing.  To make the report again: delete
# report.json and report.md, the same command.  The log, figs/recall/logs/s43_v543_run.log, never holds a result.  Stop it with "job.sh stop v543".
# Internal: "s43_v543_run.sh --one <job>" runs one job (the xargs workers).
cd "$(dirname "$0")/../../.." || exit 1
export OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 NUMEXPR_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 CUDA_VISIBLE_DEVICES="" PYTHONDONTWRITEBYTECODE=1
SELF=figs/recall/logs/s43_v543_run.sh
CODE="calib tools/recall_direct tools/recall_fast tools/recall_switch tools/recall_share tools/compare_brpc_plantsim.py tools/recall_apart tools/recall_compare tools/recall_const tools/recall_emulator tools/recall_explore tools/recall_grid tools/recall_learn tools/recall_multi tools/recall_nine tools/recall_noise tools/recall_prior tools/recall_range tools/recall_refit tools/recall_several tools/recall_shared tools/recall_static tools/recall_versus docs/notes/v543_spec.md $SELF"
PY=".venv/Scripts/python -W ignore::FutureWarning -m tools.recall_direct.run_v543"
WORKERS=${BRPC_V543_WORKERS:-6}
O=${BRPC_V543_OUT:-figs/recall/s43}
stop() { echo "s43_v543_run.sh: $* Nothing started." >&2; exit 1; }
if [ -z "${BRPC_V543_DEV:-}" ] && [ -z "${BRPC_V543_OUT:-}" ]; then KIND=--study; LOG=figs/recall/logs/s43_v543_run.log
elif [ -n "${BRPC_V543_DEV:-}" ] && [ -n "${BRPC_V543_OUT:-}" ]; then KIND=""; LOG=$O/s43_v543_run.log
else stop "a development run needs BRPC_V543_DEV and BRPC_V543_OUT together."; fi
[ -z "$KIND" ] || unset V543_CHECKS V542_CHECKS V540_CHECKS   # set by the tests, inherited by accident: the study would refuse its own streams

if [ "${1:-}" = --one ]; then         # one job
  $PY run "$2" --out "$O" $KIND > "$O/$2.txt" 2>&1
  echo "DONE $2 rc=$? $(date)" >> "$LOG"
  exit 0
fi

case "$WORKERS" in ''|*[!0-9]*|0) stop "BRPC_V543_WORKERS $WORKERS is not a number >= 1." ;; esac
mkdir -p "$O"
# settings, folder, committed files, the specification's constants and the manifest: written once, checked on every later launch
if ! err=$(eval "$PY manifest --out \"\$O\" $KIND ${BRPC_V543_DEV:-}" 2>&1 >/dev/null); then
  echo "$err" >&2
  stop "the settings, the folder, the committed files, the precheck or the manifest was refused (words above)."
fi
dev=""
[ -z "$KIND" ] && dev=" DEVELOPMENT $BRPC_V543_DEV out $O"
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
