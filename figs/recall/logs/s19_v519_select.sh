#!/bin/bash
# v5.19 stage 1: a PlantSim emulator chosen from simulator rows only (specification docs/notes/v519_spec.md, binding; consultation 39 of the
# consultation log in docs/notes; workdoc "v5.19 a better PlantSim emulator, stage 1").  Exploratory: calib/, nn_std.bundle.joblib and the other
# tools/ stay as they are; all code is in tools/recall_emulator/.  No physical row is read.  Stage 2 (the filter study) is another launch.
# Four parts, one after the other; a part starts only when every JSON of the one before is there:
#   cv      26 jobs   cv_<seed>_<fold>, seeds 3600-3604: the choosing procedure's fits (five four-fold cross-validations) on the rows outside one outer
#                     fold, the refits there and the rows left out; cv_all: the procedure's fits on all rows
#   choice   1 job    the choice of every outer fold, the outer check of the whole procedure, and its choice on all 1,600 rows
#   final    1 job    only after a pass: the chosen emulator and its variance, frozen as emulator.npz (sha256 in final.json)
#   report   1 job    select.md (read this one), select.json; the 400 held-out rows are read here, after the freeze
# The study starts only from committed files: tools/recall_emulator, the specification, factory_aggregated.npz and this launcher equal to HEAD (it sits
# in a gitignored folder: git add -f; .DS_Store files do not count).  run_v519 checks that at the launch and at every job, and every job compares its
# code, data, design, seeds and the versions of Python, numpy, scipy, scikit-learn and PyTorch with the folder's manifest, so an edit or an update during
# the study stops the jobs that have not started.
#   BRPC_V519_WORKERS  parallel jobs, default 6 (about 0.8 GB of memory each)
#   development only ("DEVELOPMENT" in the START line; the first two together): BRPC_V519_SEEDS, one or more seeds from 9200 on, and BRPC_V519_OUT, a
#   folder outside figs/recall/s19 (the log is then <folder>/s19_v519_select.log); BRPC_V519_BUDGET, small (default) or full.  A development run uses
#   the real inputs and folds but ARTIFICIAL responses: it tests the machinery and the time and shows no score on the simulator's responses.
# Run (detached, resumes after a reboot; job.sh saves these variables):
#   bash tools/mac/job.sh start v519 -- bash figs/recall/logs/s19_v519_select.sh
# Output in figs/recall/s19/select: manifest.json (seeds, design, digests of code and data, versions, jobs; a later launch with others is refused), one
# <job>.json per job, written only at its end, its arrays <job>.npz and its text; a job whose JSON exists is skipped, so rerunning resumes.  Log: START
# (date, commit, uncommitted files, workers), PART <part>, DONE <job> rc=<code> <date>, MISSING <job>, then ALLDONE; exit code 1 if a JSON is
# missing (the later parts do not start).  The log never holds a result.  Stop it with "job.sh stop v519".
# Internal: "s19_v519_select.sh --one <job>" runs one job (the xargs workers).
cd "$(dirname "$0")/../../.." || exit 1
export OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 NUMEXPR_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 CUDA_VISIBLE_DEVICES="" PYTHONDONTWRITEBYTECODE=1
SELF=figs/recall/logs/s19_v519_select.sh
CODE="tools/recall_emulator docs/notes/v519_spec.md factory_aggregated.npz $SELF"
PY=".venv/Scripts/python -m tools.recall_emulator.run_v519"
WORKERS=${BRPC_V519_WORKERS:-6}
O=${BRPC_V519_OUT:-figs/recall/s19/select}
stop() { echo "s19_v519_select.sh: $* Nothing started." >&2; exit 1; }
nset=0; for v in BRPC_V519_SEEDS BRPC_V519_OUT; do eval "[ -n \"\${$v:-}\" ]" && nset=$((nset + 1)); done
[ $nset -eq 1 ] && stop "a development run needs BRPC_V519_SEEDS and BRPC_V519_OUT together."
[ $nset -eq 0 ] && [ -n "${BRPC_V519_BUDGET:-}" ] && stop "BRPC_V519_BUDGET is for development runs only."
if [ $nset -eq 0 ]; then KIND=--study; LOG=figs/recall/logs/s19_v519_select.log; else KIND=""; LOG=$O/s19_v519_select.log; fi

if [ "${1:-}" = --one ]; then         # one job
  [ -s "$O/$2.json" ] && exit 0
  $PY run "$2" --out "$O" $KIND > "$O/$2.txt" 2>&1
  echo "DONE $2 rc=$? $(date)" >> "$LOG"
  exit 0
fi

case "$WORKERS" in ''|*[!0-9]*|0) stop "BRPC_V519_WORKERS $WORKERS is not a number >= 1." ;; esac
if [ $nset -eq 0 ]; then MAN=--study; else MAN="--seeds $BRPC_V519_SEEDS --budget ${BRPC_V519_BUDGET:-small}"; fi
# seeds, folder, committed files, the specification's constants and the manifest: written once, checked on every later launch
if ! err=$($PY manifest --out "$O" $MAN 2>&1 >/dev/null); then
  echo "$err" >&2
  stop "the seeds, the folder, the committed files, the precheck or the manifest was refused (words above)."
fi
dev=""
[ $nset -ne 0 ] && dev=" DEVELOPMENT seeds $BRPC_V519_SEEDS budget ${BRPC_V519_BUDGET:-small} out $O"
DIRTY=$(git status --porcelain --no-renames --untracked-files=all -- $CODE | grep -Evc '/\.DS_Store"?$')
echo "START $(date) commit $(git rev-parse HEAD) dirty $DIRTY workers $WORKERS$dev" >> "$LOG"
for part in cv choice final report; do
  JOBS=$($PY jobs $part --out "$O" 2>/dev/null)
  [ -n "$JOBS" ] || { echo "MISSING the jobs of $part" >> "$LOG"; echo "ALLDONE $(date)" >> "$LOG"; exit 1; }
  echo "PART $part $(echo "$JOBS" | grep -c .) jobs $(date)" >> "$LOG"
  echo "$JOBS" | xargs -P "$WORKERS" -I{} /bin/bash "$SELF" --one {}
  missing=0
  for n in $JOBS; do
    [ -s "$O/$n.json" ] || { echo "MISSING $n" >> "$LOG"; missing=1; }
  done
  [ $missing -eq 0 ] || { echo "ALLDONE $(date)" >> "$LOG"; exit 1; }
done
echo "ALLDONE $(date)" >> "$LOG"
