#!/bin/bash
# v5.42: our filter against an ordinary recurrent switching model, and BRPC with a wider list (specification docs/notes/v542_spec.md, binding).
# calib/ and the other tools/ stay as they are and are imported; the new code is tools/recall_switch/.  The parts, each starts only when every JSON of the one before is there:
#   list1, walk1 .. list3, walk3   1 and 60 each: part B first, the walk of BRPC's configurations on v5.40's choice streams; a round without a new configuration has empty jobs of seconds
#   finals, final, pick            1, 60, 1: second repetitions and the choice, written once
#   wide        216   the choice on v5.40's test streams
#   levels       88   levels_<family>_<seed>: the thetas of a seed's levels, which its cells share
#   choice       84   choice_<cell>_<seed>: the 8 settings of the switching filter on 12 streams of 7 cells that nothing else uses
#   setting       1   the setting of every cell, written once
#   test        224   test_<cell>_<seed>: our three arms and the switching filter on 32 streams of 7 cells
#   report        1   report.json, then report.md (read this one)
# It needs v5.40's records in figs/recall/s40, reads them and writes nothing there.
# The study starts only from committed files: calib, tools/recall_switch, the packages it imports, the specification and this launcher equal to HEAD (it sits in a gitignored folder: git add -f).
# run_v542 checks that at the launch and at every job, and every job compares what makes records (code, constants, streams, v5.40's records, library versions) with the folder's manifest; an edit there
# stops the jobs that have not started: restore the file, then the same command again; finished jobs stay.  After "chmod +x" on this file: chmod 644.  readings.py and report.py only read records and may be
# corrected and committed; the report names them.
#   BRPC_V542_WORKERS  parallel jobs, default 6
#   development only: BRPC_V542_DEV, the settings of a development launch for run_v542 manifest, and BRPC_V542_OUT, a folder outside the studies' own, both together ("DEVELOPMENT" in the START
#   line; the log is then <folder>/s42_v542_run.log).  For example BRPC_V542_DEV="--old <a finished development folder of v5.40> --streams 2"
# Run (detached, resumes after a reboot; job.sh saves these variables):
#   bash tools/mac/job.sh start v542 -- bash figs/recall/logs/s42_v542_run.sh
# Output in figs/recall/s42: manifest.json, one <job>.json per job, written only at its end, and <job>.txt with the job's words; a job whose JSON exists is skipped, so rerunning resumes.
# Log: START (date, commit, uncommitted files, workers), PART <part>, DONE <job> rc=<code> <date>, MISSING <job>, then ALLDONE; exit code 1 if a file is missing.  To make the report again: delete
# report.json and report.md, the same command.  The log, figs/recall/logs/s42_v542_run.log, never holds a result.  Stop it with "job.sh stop v542".
# Internal: "s42_v542_run.sh --one <job>" runs one job (the xargs workers).
cd "$(dirname "$0")/../../.." || exit 1
export OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 NUMEXPR_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 CUDA_VISIBLE_DEVICES="" PYTHONDONTWRITEBYTECODE=1
SELF=figs/recall/logs/s42_v542_run.sh
CODE="calib tools/recall_switch tools/recall_share tools/compare_brpc_plantsim.py tools/recall_apart tools/recall_compare tools/recall_const tools/recall_emulator tools/recall_explore tools/recall_grid tools/recall_learn tools/recall_multi tools/recall_nine tools/recall_noise tools/recall_prior tools/recall_range tools/recall_refit tools/recall_several tools/recall_shared tools/recall_static tools/recall_versus docs/notes/v542_spec.md $SELF"
PY=".venv/Scripts/python -W ignore::FutureWarning -m tools.recall_switch.run_v542"
WORKERS=${BRPC_V542_WORKERS:-6}
O=${BRPC_V542_OUT:-figs/recall/s42}
stop() { echo "s42_v542_run.sh: $* Nothing started." >&2; exit 1; }
if [ -z "${BRPC_V542_DEV:-}" ] && [ -z "${BRPC_V542_OUT:-}" ]; then KIND=--study; LOG=figs/recall/logs/s42_v542_run.log
elif [ -n "${BRPC_V542_DEV:-}" ] && [ -n "${BRPC_V542_OUT:-}" ]; then KIND=""; LOG=$O/s42_v542_run.log
else stop "a development run needs BRPC_V542_DEV and BRPC_V542_OUT together."; fi
[ -z "$KIND" ] || unset V542_CHECKS V540_CHECKS   # set by the tests, inherited by accident: the study would refuse its own streams

if [ "${1:-}" = --one ]; then         # one job
  $PY run "$2" --out "$O" $KIND > "$O/$2.txt" 2>&1
  echo "DONE $2 rc=$? $(date)" >> "$LOG"
  exit 0
fi

case "$WORKERS" in ''|*[!0-9]*|0) stop "BRPC_V542_WORKERS $WORKERS is not a number >= 1." ;; esac
mkdir -p "$O"
# settings, folder, committed files, the specification's constants and the manifest: written once, checked on every later launch
if ! err=$(eval "$PY manifest --out \"\$O\" $KIND ${BRPC_V542_DEV:-}" 2>&1 >/dev/null); then
  echo "$err" >&2
  stop "the settings, the folder, the committed files, the precheck or the manifest was refused (words above)."
fi
dev=""
[ -z "$KIND" ] && dev=" DEVELOPMENT $BRPC_V542_DEV out $O"
DIRTY=$(git status --porcelain --no-renames --untracked-files=all -- $CODE | grep -Evc '/\.DS_Store"?$')
echo "START $(date) commit $(git rev-parse HEAD) dirty $DIRTY workers $WORKERS$dev" >> "$LOG"
for part in $(for k in 1 2 3; do echo "list$k walk$k"; done) finals final pick wide levels choice setting test report; do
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
