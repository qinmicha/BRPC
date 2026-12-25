#!/bin/bash
# v5.22: the paper's methods (B-E, C-E, RRA) and ours with two emulators (specification docs/notes/v522_spec.md, binding; consultation 47 of the consultation log in
# docs/notes; workdoc "v5.22 the paper's methods and ours with two emulators").  Descriptive, no pass or fail.  calib/, nn_std.bundle.joblib, the other tools/ and
# tools/compare_brpc_plantsim.py stay as they are; all new code is in tools/recall_compare/.
# One stage per launch (the specification's fourth amendment; tools/recall_compare/stages.py), named by BRPC_V522_STAGE, no default:
#   1   emulators A and Ac; the paper's methods with their own detectors, all settings; ten particle seeds on PAPER and MODE0
#   2   A and Ac again with the five ensembles 1, 5, 9, 13, 17; three particle seeds, no other settings.  Run after stage 1 whatever that shows; it starts only when stage 1 is
#       over beside it, with its text, and its summary gives the overall verdict
#   3   the full design: development alone
# Six parts, one after the other; a part starts only when every JSON of the one before is there (jobs in stage 1, stage 2):
#   ours      26  12   ours_<run>: our particle filter without change points, free and free-q, the grid beside it (a numerical reference), the noise, the projected targets
#   ends      48 108   ends_<method>_<run>_<emulators>: the paper's methods as published
#   settings  48   0   settings_<method>_<run>_A: other settings of the methods' own detectors
#   drift     30  36   drift_<method>_MODE0_<particle seed>_<emulators>: the paper's drifting mode, as published and with the wide prior
#   cells     48 108   cells_<method>_<run>_<emulators>: own detector with the wide prior and noise 0.05, 0.10, adaptive
#   summary    1   1   summary.json, then tables.md (read this one)
# The study starts only when v5.21 is over (figs/recall/s21/report.json and report.md are there; they are not opened) and only from committed files: calib, the
# packages tools/recall_*, tools/compare_brpc_plantsim.py, the specifications, the data files and the launchers equal to HEAD (this one sits in a gitignored folder: git
# add -f), v5.21's freeze.json and E_*.npz too.  run_v522 checks that at the launch and at every job, and every job compares its code, data, constants, networks and
# library versions with the folder's manifest, so an edit or an update during the study stops the jobs that have not started.  After an edit: restore the file.  After
# "chmod +x" on a launcher, which git counts as a change: chmod 644.  After a library update: bring back the versions that manifest.json names.  Then the same command
# again; finished jobs stay.
#   BRPC_V522_WORKERS  parallel jobs, default 6
#   development only: BRPC_V522_DEV, the settings of a development launch for run_v522 manifest (its module text), and BRPC_V522_OUT, a folder outside the studies' own,
#   both together ("DEVELOPMENT" in the START line; output and log are then in <folder>/stage<N>).  For example
#       BRPC_V522_DEV="--plant --methods C-E" or BRPC_V522_DEV="--networks <development folder of v5.21> --streams 9600"
# Run (detached, resumes after a reboot; job.sh saves these variables), the second when the first has ended:
#   BRPC_V522_STAGE=1 bash tools/mac/job.sh start v522-1 -- bash figs/recall/logs/s22_v522_run.sh
#   BRPC_V522_STAGE=2 bash tools/mac/job.sh start v522-2 -- bash figs/recall/logs/s22_v522_run.sh
# Output in figs/recall/s22/stage<N>: manifest.json (a later launch with other seeds, constants, digests or versions is refused), one <job>.json per job, written only at its end,
# and its text <job>.txt; a job whose JSON exists is skipped, so rerunning resumes.  Log: START (date, commit, uncommitted files, workers), PART <part>, DONE <job>
# rc=<code> <date>, MISSING <job>, then ALLDONE; exit code 1 if a JSON is missing: the later parts do not start.  tables.md is written after summary.json, and a summary job
# begins by removing both.  To make the tables again, also after a committed correction in scores.py, report.py or summary.py, which are not in the manifest: delete both, the same
# command.  The log, figs/recall/logs/s22_v522_stage<N>.log, never holds a result.  Stop it with "job.sh stop v522-<N>".
# Internal: "s22_v522_run.sh --one <job>" runs one job (the xargs workers).
cd "$(dirname "$0")/../../.." || exit 1
export OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 NUMEXPR_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 CUDA_VISIBLE_DEVICES="" PYTHONDONTWRITEBYTECODE=1
SELF=figs/recall/logs/s22_v522_run.sh
CODE="calib tools/recall_compare tools/compare_brpc_plantsim.py tools/recall_nine tools/recall_refit tools/recall_emulator tools/recall_grid tools/recall_const
  tools/recall_explore docs/notes/v522_spec.md docs/notes/v521_spec.md docs/notes/v521_companion_spec.md physical_data.csv factory_aggregated.npz nn_std.bundle.joblib
  figs/recall/s06/tuned_v56_wflat0.25.json $SELF figs/recall/logs/s21_v521_run.sh figs/recall/logs/s21_companion_run.sh"
PY=".venv/Scripts/python -W ignore::FutureWarning -m tools.recall_compare.run_v522"
WORKERS=${BRPC_V522_WORKERS:-6}
export BRPC_V522_STAGE
STAGE=${BRPC_V522_STAGE:-}
O=${BRPC_V522_OUT:-figs/recall/s22}/stage$STAGE
stop() { echo "s22_v522_run.sh: $* Nothing started." >&2; exit 1; }
case "$STAGE" in 1|2|3) ;; *) stop "BRPC_V522_STAGE has to be 1 or 2 (3 in development alone)." ;; esac
there() { [ -s "$O/$1.json" ] && { [ "$1" != summary ] || [ -s "$O/tables.md" ]; }; }      # has this job ended?  The summary's text comes after its record
if [ -z "${BRPC_V522_DEV:-}" ] && [ -z "${BRPC_V522_OUT:-}" ]; then KIND=--study; LOG=figs/recall/logs/s22_v522_stage$STAGE.log
elif [ -n "${BRPC_V522_DEV:-}" ] && [ -n "${BRPC_V522_OUT:-}" ]; then KIND=""; LOG=$O/s22_v522_stage$STAGE.log
else stop "a development run needs BRPC_V522_DEV and BRPC_V522_OUT together."; fi

if [ "${1:-}" = --one ]; then         # one job
  there "$2" && exit 0
  $PY run "$2" --out "$O" $KIND > "$O/$2.txt" 2>&1
  echo "DONE $2 rc=$? $(date)" >> "$LOG"
  exit 0
fi

case "$WORKERS" in ''|*[!0-9]*|0) stop "BRPC_V522_WORKERS $WORKERS is not a number >= 1." ;; esac
# settings, folder, committed files, the end of v5.21 and of stage 1, the specification's constants and the manifest: written once, checked on every later launch
if ! err=$($PY manifest --out "$O" --stage "$STAGE" $KIND ${BRPC_V522_DEV:-} 2>&1 >/dev/null); then
  echo "$err" >&2
  stop "the settings, the folder, the committed files, v5.21, stage 1, the precheck or the manifest was refused (words above)."
fi
dev=""
[ -z "$KIND" ] && dev=" DEVELOPMENT $BRPC_V522_DEV out $O"
DIRTY=$(git status --porcelain --no-renames --untracked-files=all -- $CODE | grep -Evc '/\.DS_Store"?$')
echo "START $(date) commit $(git rev-parse HEAD) dirty $DIRTY workers $WORKERS stage $STAGE$dev" >> "$LOG"
for part in ours ends settings drift cells summary; do
  JOBS=$($PY jobs $part --out "$O" 2>/dev/null) || { echo "MISSING the jobs of $part" >> "$LOG"; echo "ALLDONE $(date)" >> "$LOG"; exit 1; }
  echo "PART $part $(echo "$JOBS" | grep -c .) jobs $(date)" >> "$LOG"
  [ -n "$JOBS" ] || continue          # stage 2 has no settings; a development launch without MODE0 has no drift, one with MODE0 alone only that
  echo "$JOBS" | xargs -P "$WORKERS" -I{} /bin/bash "$SELF" --one {}
  missing=0
  for n in $JOBS; do
    there "$n" || { echo "MISSING $n" >> "$LOG"; missing=1; }
  done
  [ $missing -eq 0 ] || { echo "ALLDONE $(date)" >> "$LOG"; exit 1; }
done
echo "ALLDONE $(date)" >> "$LOG"
