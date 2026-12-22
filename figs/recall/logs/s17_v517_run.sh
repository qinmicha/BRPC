#!/bin/bash
# v5.17 numerical audit of the moving grid filter (specification docs/notes/v517_spec.md, binding; consultation 34 of the consultation log in
# docs/notes; workdoc "v5.17 numerical audit of the moving grid filter").  Exploratory: v5.12 and calib/ stay frozen (tag recall-v5.12-frozen),
# all code is in tools/recall_grid/ (particles.py, exact.py, arms.py, gen_v517.py, timing.py, run_v517.py).
# One run = one JSON (python -m tools.recall_grid.run_v517 run NAME --out FOLDER --study).  78 runs and the timing:
#   four_s2700 .. four_s2723      fresh, four rows, eight segments (SYNTHETIC RESPONSES), true, late and missed boundaries
#   drift_s2700 .. drift_s2723    fresh, 50 uninterrupted batches of 20 rows (SYNTHETIC RESPONSES)
#   R4_ R20_ P4_ P20_s2800_k600 .. s2805_k605   historical rows, descriptive (R4 also late and missed)
#   mode0_s2800 .. mode0_s2805    PlantSim mode 0, uninterrupted, descriptive (one data set, other particles)
# each with the grid at 1,201 and 4,801 points and four repetitions of the six particle filters and of the existing implementation.
#   timing                        reading 4: the grid and the efficient 1,024 filter on the first four fresh seeds, ONE process after all the
#                                 others are done (run_v517 refuses it while a run is going on, or while one is missing).  Leave the machine alone then.
# The study starts only from committed code: calib, tools/recall_explore, tools/recall_const, tools/recall_grid, the specification and this
# launcher equal to HEAD (it sits in a gitignored folder: git add -f).  run_v517 checks that at the launch and at every run, and every run
# compares its code, data and design with the folder's manifest, so an edit during the study, or a commit of other code, stops the runs that
# have not started.  The summary refuses a specification other than the one of the launch.
#   BRPC_V517_WORKERS  parallel runs, default 6 (up to 1.3 GB of memory each: fewer if the machine starts to swap)
#   development only (smoke; "DEVELOPMENT" in the START line; both together): BRPC_V517_SEEDS (each once in every part, split ids 950, 951, ..;
#   never a study seed of v5.8, v5.13-v5.17 or v5.12: run_v517 refuses them), BRPC_V517_OUT (output folder, never the study folder or inside
#   it; the log is then <folder>/s17_v517_run.log)
# Run (detached, resumes after a reboot; job.sh saves these variables):
#   bash tools/mac/job.sh start v517 -- bash figs/recall/logs/s17_v517_run.sh
# Output in $O (default figs/recall/s17/v5.17): manifest.json (design, code and data digests, runs; a later launch with other code or
# design is refused), <run>.json, each written only at the end of its run, and its text; a run whose JSON exists is skipped, so
# rerunning resumes.  Log: START (date, commit, uncommitted files, counts), DONE <run> rc=<code> <date>, MISSING <run>, then ALLDONE;
# exit code 1 if a JSON is missing.  Stop it with "job.sh stop v517".
# Summary, when all 79 are there: python -m tools.recall_grid.summarize_v517
# Internal: "s17_v517_run.sh --one <run>" runs one job (the xargs workers; "timing": the last step).
cd "$(dirname "$0")/../../.." || exit 1
export OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 NUMEXPR_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 CUDA_VISIBLE_DEVICES="" PYTHONDONTWRITEBYTECODE=1
SELF=figs/recall/logs/s17_v517_run.sh
CODE="calib tools/recall_explore tools/recall_const tools/recall_grid docs/notes/v517_spec.md $SELF"
PY=".venv/Scripts/python -m tools.recall_grid.run_v517"
WORKERS=${BRPC_V517_WORKERS:-6}
O=${BRPC_V517_OUT:-figs/recall/s17/v5.17}
stop() { echo "s17_v517_run.sh: $* Nothing started." >&2; exit 1; }
nset=0; for v in BRPC_V517_SEEDS BRPC_V517_OUT; do eval "[ -n \"\${$v:-}\" ]" && nset=$((nset + 1)); done
[ $nset -eq 1 ] && stop "a development run needs BRPC_V517_SEEDS and BRPC_V517_OUT together."
if [ $nset -eq 0 ]; then KIND=--study; LOG=figs/recall/logs/s17_v517_run.log; else KIND=""; LOG=$O/s17_v517_run.log; fi

if [ "${1:-}" = --one ]; then         # one job: the run's name
  [ -s "$O/$2.json" ] && exit 0
  if [ "$2" = timing ]; then $PY timing --out "$O" $KIND > "$O/$2.txt" 2>&1; else $PY run "$2" --out "$O" $KIND > "$O/$2.txt" 2>&1; fi
  echo "DONE $2 rc=$? $(date)" >> "$LOG"
  exit 0
fi

case "$WORKERS" in ''|*[!0-9]*|0) stop "BRPC_V517_WORKERS $WORKERS is not a number >= 1." ;; esac
if [ $nset -eq 0 ]; then MAN=--study; else MAN="--seeds $BRPC_V517_SEEDS"; fi
# seeds, folder, committed code, the precheck and the manifest: written once, checked on every later launch
if ! err=$($PY manifest --out "$O" $MAN 2>&1 >/dev/null); then
  echo "$err" >&2
  stop "the seeds, the folder, the committed code, the precheck or the manifest was refused (words above)."
fi
JOBS=$($PY jobs --out "$O" 2>/dev/null)
[ -n "$JOBS" ] || stop "$O/manifest.json lists no runs."
dev=""
[ $nset -ne 0 ] && dev=" DEVELOPMENT seeds $BRPC_V517_SEEDS out $O"
echo "START $(date) commit $(git rev-parse HEAD) dirty $(git status --porcelain --untracked-files=all -- $CODE | grep -c .) runs $(echo "$JOBS" | grep -c .) and the timing workers $WORKERS$dev" >> "$LOG"
echo "$JOBS" | xargs -P "$WORKERS" -I{} /bin/bash "$SELF" --one {}
/bin/bash "$SELF" --one timing        # after the last worker, alone
missing=0
for n in $JOBS timing; do
  [ -s "$O/$n.json" ] || { echo "MISSING $n" >> "$LOG"; missing=1; }
done
echo "ALLDONE $(date)" >> "$LOG"
exit $missing
