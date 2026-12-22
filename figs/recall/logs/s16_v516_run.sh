#!/bin/bash
# v5.16 constant theta inside a segment (specification docs/notes/v516_spec.md, binding; consultation 31 of the consultation log in
# docs/notes; workdoc "v5.16 constant theta inside a segment").  Exploratory: v5.12 and calib/ stay frozen (tag recall-v5.12-frozen),
# all code is in tools/recall_const/ (grid.py, arms.py, stress.py, gen_v516.py, run_v516.py).
# One run = one JSON (python -m tools.recall_const.run_v516 run NAME --out FOLDER --study).  260 runs:
#   stress_s2600 .. stress_s2639  slope, mixed, PlantSim mode 0 and mode 2 under every boundary condition (the detector's runs included)
#   syn_s2600 .. syn_s2639        v5.14's generator, 12 settings at 4 rows x 2 orders with controls, n = 1..6 (SYNTHETIC RESPONSES)
#   R4_ R20_ P4_ P20_s1080_k400 .. s1082_k429   v5.8's 30 redraws each (real rows), every batch
#   R4bounds_s1080_k400 .. s1082_k429   R4's redraws again with every boundary two batches late, and with every other one missed
#   near_s2300_r00 .. s2302_r09   v5.13's 30 near-repeat redraws (real rows)
# with the moving, constant and hazard-only filters on the 1,201-point grid and the two particle-filter references.
# The study starts only from committed code: calib, tools/recall_explore, tools/recall_const, tools/compare_brpc_plantsim.py, the
# specification and this launcher equal to HEAD (it sits in a gitignored folder: git add -f).  run_v516 checks that at the launch and at
# every run, and every run compares its code, data and design with the folder's manifest, so an edit during the study, or a commit of other
# code, stops the runs that have not started.  The summary refuses a specification other than the one of the launch.
#   BRPC_V516_WORKERS  parallel runs, default 6
#   development only (smoke; "DEVELOPMENT" in the START line; the first two together): BRPC_V516_SEEDS (each once in stress and syn and in
#   every real part; never a study seed of v5.8, v5.13-v5.16 or v5.12: run_v516 refuses them), BRPC_V516_OUT (output folder, never the
#   study folder or inside it; the log is then <folder>/s16_v516_run.log), BRPC_V516_REAL (redraws per seed in the real parts, default 1)
# Run (detached, resumes after a reboot; job.sh saves these variables):
#   bash tools/mac/job.sh start v516 -- bash figs/recall/logs/s16_v516_run.sh
# Output in $O (default figs/recall/s16/v5.16): manifest.json (design, code and data digests, runs; a later launch with other code or
# design is refused), <run>.json, each written only at the end of its run, and its text; a run whose JSON exists is skipped, so
# rerunning resumes.  Log: START (date, commit, uncommitted files, counts), DONE <run> rc=<code> <date>, MISSING <run>, then ALLDONE;
# exit code 1 if a JSON is missing.  Stop it with "job.sh stop v516".
# Summary, when all 260 are there: python -m tools.recall_const.summarize_v516
# Internal: "s16_v516_run.sh --one <run>" runs one job (the xargs workers).
cd "$(dirname "$0")/../../.." || exit 1
export OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 NUMEXPR_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 CUDA_VISIBLE_DEVICES="" PYTHONDONTWRITEBYTECODE=1
SELF=figs/recall/logs/s16_v516_run.sh
CODE="calib tools/recall_explore tools/recall_const tools/compare_brpc_plantsim.py docs/notes/v516_spec.md $SELF"
PY=".venv/Scripts/python -m tools.recall_const.run_v516"
WORKERS=${BRPC_V516_WORKERS:-6}
O=${BRPC_V516_OUT:-figs/recall/s16/v5.16}
stop() { echo "s16_v516_run.sh: $* Nothing started." >&2; exit 1; }
nset=0; for v in BRPC_V516_SEEDS BRPC_V516_OUT; do eval "[ -n \"\${$v:-}\" ]" && nset=$((nset + 1)); done
[ $nset -eq 1 ] && stop "a development run needs BRPC_V516_SEEDS and BRPC_V516_OUT together."
[ -n "${BRPC_V516_REAL:-}" ] && [ $nset -eq 0 ] && stop "BRPC_V516_REAL is for development runs only (with BRPC_V516_SEEDS and BRPC_V516_OUT)."
if [ $nset -eq 0 ]; then KIND=--study; LOG=figs/recall/logs/s16_v516_run.log; else KIND=""; LOG=$O/s16_v516_run.log; fi

if [ "${1:-}" = --one ]; then         # one job: the run's name
  [ -s "$O/$2.json" ] && exit 0
  $PY run "$2" --out "$O" $KIND > "$O/$2.txt" 2>&1
  echo "DONE $2 rc=$? $(date)" >> "$LOG"
  exit 0
fi

case "$WORKERS" in ''|*[!0-9]*|0) stop "BRPC_V516_WORKERS $WORKERS is not a number >= 1." ;; esac
if [ $nset -eq 0 ]; then MAN=--study; else MAN="--seeds $BRPC_V516_SEEDS --real ${BRPC_V516_REAL:-1}"; fi
# seeds, folder, committed code, the precheck and the manifest: written once, checked on every later launch
if ! err=$($PY manifest --out "$O" $MAN 2>&1 >/dev/null); then
  echo "$err" >&2
  stop "the seeds, the folder, the committed code, the precheck or the manifest was refused (words above)."
fi
JOBS=$($PY jobs --out "$O" 2>/dev/null)
[ -n "$JOBS" ] || stop "$O/manifest.json lists no runs."
dev=""
[ $nset -ne 0 ] && dev=" DEVELOPMENT seeds $BRPC_V516_SEEDS real ${BRPC_V516_REAL:-1} out $O"
echo "START $(date) commit $(git rev-parse HEAD) dirty $(git status --porcelain --untracked-files=all -- $CODE | grep -c .) runs $(echo "$JOBS" | grep -c .) workers $WORKERS$dev" >> "$LOG"
echo "$JOBS" | xargs -P "$WORKERS" -I{} /bin/bash "$SELF" --one {}
missing=0
for n in $JOBS; do
  [ -s "$O/$n.json" ] || { echo "MISSING $n" >> "$LOG"; missing=1; }
done
echo "ALLDONE $(date)" >> "$LOG"
exit $missing
