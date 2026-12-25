#!/bin/bash
# v5.26: a network that returns theta directly (inverse) beside the emulator, each batch alone and in our particle filter without change points (specification docs/notes/v526_spec.md, its
# amendment wins; consultation 54 of the consultation log in docs/notes; what was built: tools/recall_inverse/WORKDOC.md).  Exploratory and descriptive, limits fixed before the run.
# calib/, nn_std.bundle.joblib and the other tools/ stay as they are; all new code is in tools/recall_inverse/.
# Five parts, one after the other; a part starts only when every JSON of the one before is there:
#   crossfit  5 jobs   fold_<k>: twenty networks on four fifths of the simulator's rows, their errors on batches of the other fifth
#   train     5 jobs   train_<d>: the twenty networks of a training draw (INV0, INV10, NAIVE, FWD, five each), simulator rows alone
#   freeze    1 job    every network by the digest of its file, and the out-of-fold tables, before any network meets a stream
#   streams   4 jobs   stream_PAPER (particle seeds 0-2), stream_R4_s1080_k400, _s1081_k410, _s1082_k420: the plant's responses
#   report    1 job    report.json, then tables.md (read this one)
# The study starts only from committed files: calib, tools/recall_inverse, v5.22's filter (tools/recall_compare/__init__.py, emulators.py, particles.py), the packages tools/recall_nine, recall_refit,
# recall_emulator, recall_grid, recall_const, recall_explore, tools/compare_brpc_plantsim.py, the specification, the data files and this launcher equal to HEAD (it sits in a gitignored folder: git add
# -f).  run_v526 checks that at the launch and at every job, and every job compares its code, data, constants and library versions with the folder's manifest.  After "chmod +x" on this launcher, which
# git counts as a change: chmod 644.  After an edit or a library update: bring the old state back, then the same command again; finished jobs stay.
#   BRPC_V526_WORKERS  parallel jobs, 1 or 2 (default), the specification's limit
#   development only: BRPC_V526_DEV, the settings of a development launch for run_v526 manifest, and BRPC_V526_OUT, a folder outside figs/recall, both together ("DEVELOPMENT" in the START line; the
#   log is then <folder>/s26_v526_run.log): artificial responses.  For example BRPC_V526_DEV="--streams 1 --particles 1 --epochs 30"
# Run (detached, resumes after a reboot):  bash tools/mac/job.sh start v526 -- bash figs/recall/logs/s26_v526_run.sh
# Output in figs/recall/s26: manifest.json, one <job>.json per job, written only at its end, its text <job>.txt, one .npz per network; a job whose JSON exists is skipped, so rerunning resumes.  Log:
# START (date, commit, uncommitted files, workers), PART <part>, DONE <job> rc=<code> <date>, MISSING <job>, then ALLDONE; exit code 1 if a JSON is missing: the later parts do not start.  The log
# never holds a result.  To make the tables again (v5.22's records have come): delete report.json and tables.md, the same command.
# Internal: "s26_v526_run.sh --one <job>" runs one job (the xargs workers).
cd "$(dirname "$0")/../../.." || exit 1
export OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 NUMEXPR_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 CUDA_VISIBLE_DEVICES="" PYTHONDONTWRITEBYTECODE=1
SELF=figs/recall/logs/s26_v526_run.sh
CODE="calib tools/recall_inverse tools/recall_compare/__init__.py tools/recall_compare/emulators.py tools/recall_compare/particles.py tools/compare_brpc_plantsim.py tools/recall_nine
  tools/recall_refit tools/recall_emulator tools/recall_grid tools/recall_const tools/recall_explore docs/notes/v526_spec.md physical_data.csv factory_aggregated.npz nn_std.bundle.joblib
  figs/recall/s06/tuned_v56_wflat0.25.json $SELF"
PY=".venv/Scripts/python -W ignore::FutureWarning -m tools.recall_inverse.run_v526"
WORKERS=${BRPC_V526_WORKERS:-2}
O=${BRPC_V526_OUT:-figs/recall/s26}
stop() { echo "s26_v526_run.sh: $* Nothing started." >&2; exit 1; }
there() { [ -s "$O/$1.json" ] && { [ "$1" != report ] || [ -s "$O/tables.md" ]; }; }      # has this job ended?  The report's text comes after its record
if [ -z "${BRPC_V526_DEV:-}" ] && [ -z "${BRPC_V526_OUT:-}" ]; then KIND=--study; LOG=figs/recall/logs/s26_v526_run.log
elif [ -n "${BRPC_V526_DEV:-}" ] && [ -n "${BRPC_V526_OUT:-}" ]; then KIND=""; LOG=$O/s26_v526_run.log
else stop "a development run needs BRPC_V526_DEV and BRPC_V526_OUT together."; fi

if [ "${1:-}" = --one ]; then         # one job
  there "$2" && exit 0
  $PY run "$2" --out "$O" $KIND > "$O/$2.txt" 2>&1
  echo "DONE $2 rc=$? $(date)" >> "$LOG"
  exit 0
fi

case "$WORKERS" in 1|2) ;; *) stop "BRPC_V526_WORKERS $WORKERS: one or two workers, the specification's limit." ;; esac
# settings, folder, committed files, the specification's constants and the manifest: written once, checked on every later launch
if ! err=$($PY manifest --out "$O" $KIND ${BRPC_V526_DEV:-} 2>&1 >/dev/null); then
  echo "$err" >&2
  stop "the settings, the folder, the committed files, the precheck or the manifest was refused (words above)."
fi
dev=""
[ -z "$KIND" ] && dev=" DEVELOPMENT $BRPC_V526_DEV out $O"
DIRTY=$(git status --porcelain --no-renames --untracked-files=all -- $CODE | grep -Evc '/\.DS_Store"?$')
echo "START $(date) commit $(git rev-parse HEAD) dirty $DIRTY workers $WORKERS$dev" >> "$LOG"
for part in crossfit train freeze streams report; do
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
