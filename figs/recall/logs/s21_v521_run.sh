#!/bin/bash
# v5.21: the nine-feature ensembles as PlantSim emulator, with fresh training seeds (specification docs/notes/v521_spec.md, binding; consultation 45 of the
# consultation log in docs/notes; workdoc "v5.21 nine-feature ensembles with fresh training seeds").  Exploratory: calib/, nn_std.bundle.joblib, v5.12 and the
# other tools/ stay as they are; all new code is in tools/recall_nine/, which also holds v5.12's companion (s21_companion_run.sh).
# Four parts, one after the other; a part starts only when every JSON of the one before is there:
#   fit      20 jobs   fit_<first seed>: the five networks of E (nine features) and the five of F (six inputs, matched to E's) of one ensemble, training seeds
#                      52100-52199 in fives; no physical row is read
#   freeze    1 job    freeze.json: the digests of the 200 networks, of data, code and both specifications (the companion's too); refused after any filter job
#                      COMMIT IT as soon as the log says "DONE freeze rc=0", while the filter jobs run: v5.12's companion starts only from a freeze record and
#                      network files that HEAD holds:  git add -f figs/recall/s21/freeze.json figs/recall/s21/manifest.json figs/recall/s21/E_*.npz
#   filter  121 jobs   <R4 | R20 | P4 | P20>_s<stream seed>_k<split id> (seeds 3700-3702, splits 830-859) and mode0: one stream under every emulator (A, B, 20 E,
#                      20 F); every job first compares all files of the freeze record with their digests
#   report    1 job    report.json, then report.md (read this one, its first sentence is the verdict)
# The study starts only from committed files: calib, the six packages tools/recall_*, both specifications, the data files and both launchers equal to HEAD (they
# sit in a gitignored folder: git add -f; .DS_Store files do not count).  run_v521 checks that at the launch and at every job, and every job compares its code,
# data, constants, seeds and library versions with the folder's manifest, so an edit or an update during the study stops the jobs that have not started.  After an
# edit: restore the file.  After "chmod +x" on a launcher, which git counts as a change: chmod 644.  After a library update: bring back the versions that
# manifest.json names.  Then the same command again; finished jobs stay (workdoc, "When something changed during a launch").
#   BRPC_V521_WORKERS  parallel jobs, default 6
#   development only (all four together, "DEVELOPMENT" in the START line): BRPC_V521_ENSEMBLES, the first training seeds of the ensembles, from 9400 to 9495;
#   BRPC_V521_STREAMS, stream seeds from 9500 to 9599; BRPC_V521_SPLITS, splits per stream seed, 1 to 10 (ids from 900 on); BRPC_V521_OUT, a folder outside
#   figs/recall/s21 and s21_companion (the log is then <folder>/s21_v521_run.log).  A development run has ARTIFICIAL responses in training and streams: it tests
#   the machinery and the time and holds no score of an ensemble on the plant's rows.
# Run (detached, resumes after a reboot; job.sh saves these variables):
#   bash tools/mac/job.sh start v521 -- bash figs/recall/logs/s21_v521_run.sh
# Output in figs/recall/s21: manifest.json (seeds, constants, digests of code and data, versions, jobs; a later launch with others is refused), one <job>.json per
# job, written only at its end, its arrays <job>.npz and its text; a job whose JSON exists is skipped, so rerunning resumes.  Log: START (date, commit,
# uncommitted files, workers), PART <part>, DONE <job> rc=<code> <date>, MISSING <job>, then ALLDONE; exit code 1 if a JSON is missing: the later parts do not
# start, so a failed job never ends as a verdict.  report.md is written after report.json, and a report job begins by removing both: a text without its record is
# no verdict, a record without its text counts as MISSING.  To make the report again: delete both, the same command.  The log never holds a result.  Stop it
# with "job.sh stop v521".
# Internal: "s21_v521_run.sh --one <job>" runs one job (the xargs workers).
cd "$(dirname "$0")/../../.." || exit 1
export OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 NUMEXPR_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 CUDA_VISIBLE_DEVICES="" PYTHONDONTWRITEBYTECODE=1
SELF=figs/recall/logs/s21_v521_run.sh
CODE="calib tools/recall_nine tools/recall_refit tools/recall_emulator tools/recall_grid tools/recall_const tools/recall_explore docs/notes/v521_spec.md
  docs/notes/v521_companion_spec.md physical_data.csv factory_aggregated.npz nn_std.bundle.joblib figs/recall/s06/tuned_v56_wflat0.25.json $SELF
  figs/recall/logs/s21_companion_run.sh"
PY=".venv/Scripts/python -W ignore::FutureWarning -m tools.recall_nine.run_v521"
WORKERS=${BRPC_V521_WORKERS:-6}
O=${BRPC_V521_OUT:-figs/recall/s21}
stop() { echo "s21_v521_run.sh: $* Nothing started." >&2; exit 1; }
there() { [ -s "$O/$1.json" ] && { [ "$1" != report ] || [ -s "$O/report.md" ]; }; }      # has this job ended?  The report's text comes after its record
nset=0; for v in ENSEMBLES STREAMS SPLITS OUT; do eval "[ -n \"\${BRPC_V521_$v:-}\" ]" && nset=$((nset + 1)); done
[ $nset -ne 0 ] && [ $nset -ne 4 ] && stop "a development run needs BRPC_V521_ENSEMBLES, _STREAMS, _SPLITS and _OUT together."
if [ $nset -eq 0 ]; then KIND=--study; LOG=figs/recall/logs/s21_v521_run.log; else KIND=""; LOG=$O/s21_v521_run.log; fi

if [ "${1:-}" = --one ]; then         # one job
  there "$2" && exit 0
  $PY run "$2" --out "$O" $KIND > "$O/$2.txt" 2>&1
  echo "DONE $2 rc=$? $(date)" >> "$LOG"
  exit 0
fi

case "$WORKERS" in ''|*[!0-9]*|0) stop "BRPC_V521_WORKERS $WORKERS is not a number >= 1." ;; esac
if [ $nset -eq 0 ]; then MAN=--study; else MAN="--ensembles $BRPC_V521_ENSEMBLES --streams $BRPC_V521_STREAMS --splits $BRPC_V521_SPLITS"; fi
# seeds, folder, committed files, the specification's constants and the manifest: written once, checked on every later launch
if ! err=$($PY manifest --out "$O" $MAN 2>&1 >/dev/null); then
  echo "$err" >&2
  stop "the seeds, the folder, the committed files, the precheck or the manifest was refused (words above)."
fi
dev=""
[ $nset -ne 0 ] && dev=" DEVELOPMENT ensembles $BRPC_V521_ENSEMBLES streams $BRPC_V521_STREAMS splits $BRPC_V521_SPLITS out $O"
DIRTY=$(git status --porcelain --no-renames --untracked-files=all -- $CODE | grep -Evc '/\.DS_Store"?$')
echo "START $(date) commit $(git rev-parse HEAD) dirty $DIRTY workers $WORKERS$dev" >> "$LOG"
for part in fit freeze filter report; do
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
