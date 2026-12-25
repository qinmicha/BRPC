#!/bin/bash
# v5.25: a remembered discrepancy.  Does borrowed history beat the paper's methods in predicting the response one batch ahead?  (specification docs/notes/v525_spec.md with its
# amendment, binding; consultation 52 of the consultation log in docs/notes; what was built: tools/recall_memory/WORKDOC.md.)  Exploratory, limits fixed before any scored run.
# calib/, nn_std.bundle.joblib, the other tools/ and tools/compare_brpc_plantsim.py stay as they are; all new code is in tools/recall_memory/.
# Four parts, one after the other; a part starts only when every JSON of the one before is there:
#   preflight 1 job    the paper's six configurations on the paper's own stream, particle seed 0: theta has to be that of s13's records, bit for bit; no score.  If not, nothing else starts
#   ours     60 jobs   ours_<stream>: our four arms, the references, the control and the kernel sensitivity on one stream (R4 and R20, stream seeds 1080-1082, splits 400-429)
#   paper   180 jobs   <RRA | B-E | C-E>_<stream>: one of the paper's methods, noise 0.05 and 0.10, true boundaries, prediction on; its theta has to be that of s13's saved run
#   report    1 job    report.json, then tables.md (read this one)
# The study starts only from committed files: calib, tools/recall_memory, v5.22's filter (tools/recall_compare/__init__.py, emulators.py, particles.py), the packages tools/recall_nine,
# recall_refit, recall_emulator, recall_grid, recall_const, recall_explore, tools/compare_brpc_plantsim.py, the specification, the data files and this launcher equal to HEAD (it sits in a
# gitignored folder: git add -f; .DS_Store files do not count).  run_v525 checks that at the launch and at every job, and every job compares its code, data, constants and library versions
# with the folder's manifest, so an edit or an update during the study stops the jobs that have not started.  After an edit: restore the file.  After "chmod +x" on this launcher, which git
# counts as a change: chmod 644.  After a library update: bring back the versions that manifest.json names.  Then the same command again; finished jobs stay.
#   BRPC_V525_WORKERS  parallel jobs, 1 or 2 (default 2, the specification's limit); any other value is refused
#   development only: BRPC_V525_DEV, the settings of a development launch for run_v525 manifest (its module text), and BRPC_V525_OUT, a folder outside figs/recall, both together
#   ("DEVELOPMENT" in the START line; the log is then <folder>/s25_v525_run.log).  For example BRPC_V525_DEV="--seeds 1083 1084 1085 --splits 1"
# Run (detached, resumes after a reboot; job.sh saves these variables):
#   bash tools/mac/job.sh start v525 -- bash figs/recall/logs/s25_v525_run.sh
# Output in figs/recall/s25: manifest.json (the freeze record; a later launch with other constants, digests or versions is refused, and so is a folder that holds
# results but no manifest), one <job>.json per job, that is one per stream and
# method, written only at its end, and its text <job>.txt; a job whose JSON exists is skipped, so rerunning resumes.  Log: START (date, commit, uncommitted files, workers), PART <part>,
# DONE <job> rc=<code> <date>, MISSING <job>, then ALLDONE; exit code 1 if a JSON is missing: the later parts do not start, so a failed job never ends as a result.  tables.md is written
# after report.json, and a report job begins by removing both.  To make the tables again: delete both, the same command.  The log never holds a result.  Stop it with "job.sh stop v525".
# Internal: "s25_v525_run.sh --one <job>" runs one job (the xargs workers).
cd "$(dirname "$0")/../../.." || exit 1
export OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 NUMEXPR_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 CUDA_VISIBLE_DEVICES="" PYTHONDONTWRITEBYTECODE=1
SELF=figs/recall/logs/s25_v525_run.sh
CODE="calib tools/recall_memory tools/recall_compare/__init__.py tools/recall_compare/emulators.py tools/recall_compare/particles.py tools/compare_brpc_plantsim.py tools/recall_nine
  tools/recall_refit tools/recall_emulator tools/recall_grid tools/recall_const tools/recall_explore docs/notes/v525_spec.md physical_data.csv factory_aggregated.npz nn_std.bundle.joblib
  figs/recall/s06/tuned_v56_wflat0.25.json $SELF"
PY=".venv/Scripts/python -W ignore::FutureWarning -m tools.recall_memory.run_v525"
WORKERS=${BRPC_V525_WORKERS:-2}
O=${BRPC_V525_OUT:-figs/recall/s25}
stop() { echo "s25_v525_run.sh: $* Nothing started." >&2; exit 1; }
there() { [ -s "$O/$1.json" ] && { [ "$1" != report ] || [ -s "$O/tables.md" ]; }; }      # has this job ended?  The report's text comes after its record
if [ -z "${BRPC_V525_DEV:-}" ] && [ -z "${BRPC_V525_OUT:-}" ]; then KIND=--study; LOG=figs/recall/logs/s25_v525_run.log
elif [ -n "${BRPC_V525_DEV:-}" ] && [ -n "${BRPC_V525_OUT:-}" ]; then KIND=""; LOG=$O/s25_v525_run.log
else stop "a development run needs BRPC_V525_DEV and BRPC_V525_OUT together."; fi

if [ "${1:-}" = --one ]; then         # one job
  there "$2" && exit 0
  $PY run "$2" --out "$O" $KIND > "$O/$2.txt" 2>&1
  echo "DONE $2 rc=$? $(date)" >> "$LOG"
  exit 0
fi

case "$WORKERS" in 1|2) ;; *) stop "BRPC_V525_WORKERS is $WORKERS: 1 or 2, the specification allows two processes at most." ;; esac
# settings, folder, committed files, the specification's constants and the manifest: written once, checked on every later launch
if ! err=$($PY manifest --out "$O" $KIND ${BRPC_V525_DEV:-} 2>&1 >/dev/null); then
  echo "$err" >&2
  stop "the settings, the folder, the committed files, the precheck or the manifest was refused (words above)."
fi
dev=""
[ -z "$KIND" ] && dev=" DEVELOPMENT $BRPC_V525_DEV out $O"
DIRTY=$(git status --porcelain --no-renames --untracked-files=all -- $CODE | grep -Evc '/\.DS_Store"?$')
echo "START $(date) commit $(git rev-parse HEAD) dirty $DIRTY workers $WORKERS$dev" >> "$LOG"
for part in preflight ours paper report; do
  JOBS=$($PY jobs $part --out "$O" 2>/dev/null)
  [ -n "$JOBS" ] || { echo "MISSING the jobs of $part" >> "$LOG"; echo "ALLDONE $(date)" >> "$LOG"; exit 1; }
  echo "PART $part $(echo "$JOBS" | grep -c .) jobs $(date)" >> "$LOG"
  echo "$JOBS" | xargs -P "$WORKERS" -I{} /bin/bash "$SELF" --one {}
  missing=0
  for n in $JOBS; do
    there "$n" || { echo "MISSING $n" >> "$LOG"; missing=1; }
  done
  [ $missing -eq 0 ] || { echo "ALLDONE $(date)" >> "$LOG"; exit 1; }
done
echo "ALLDONE $(date)" >> "$LOG"
