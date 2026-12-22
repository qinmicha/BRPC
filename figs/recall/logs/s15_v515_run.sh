#!/bin/bash
# v5.15 between-visit dispersion of borrowed history (specification docs/notes/v515_spec.md, binding; consultation 29 of the
# consultation log in docs/notes; workdoc "v5.15 between-visit dispersion").  Exploratory: v5.12 and calib/ stay frozen (tag
# recall-v5.12-frozen), all code is in tools/recall_explore/ (disperse.py, gen_v515.py, run_v515.py).
# One run = one JSON (python -m tools.recall_explore.run_v515 run NAME --out FOLDER --study).  150 runs:
#   syn_s2500 .. syn_s2559       v5.14's generator on fresh seeds, 36 settings x 2 orders with controls, n = 1..3 (SYNTHETIC RESPONSES)
#   near_s2300_r00 .. s2302_r09  v5.13's 30 near-repeat redraws (real rows)
#   R4_, P4_s1080_k400 .. s1082_k429   v5.8's 30 redraws each (real rows), n = 1..6
# with flat, (0.45, 0.25) and its evidence, (0.45, 0.02), and the dispersed arms fixed and mixture.
# The study starts only from committed code: calib, tools/recall_explore and this launcher equal to HEAD (it sits in a gitignored
# folder: git add -f).  run_v515 checks that at the launch and at every run, and every run compares its code, data and design with
# the folder's manifest, so an edit or a commit during the study stops the runs that have not started.
#   BRPC_V515_WORKERS  parallel runs, default 6
#   development only (smoke; "DEVELOPMENT" in the START line; the first two together): BRPC_V515_SEEDS (each once in syn and in every
#   real part; never a study seed of v5.8, v5.13, v5.14, v5.15 or v5.12: run_v515 refuses them), BRPC_V515_OUT (output folder,
#   never the study folder or inside it; the log is then <folder>/s15_v515_run.log), BRPC_V515_REAL (redraws per seed in the real
#   parts, default 1)
# Run (detached, resumes after a reboot; job.sh saves these variables):
#   bash tools/mac/job.sh start v515 -- bash figs/recall/logs/s15_v515_run.sh
# Output in $O (default figs/recall/s15/v5.15): manifest.json (design, code and data digests, runs; a later launch with other code or
# design is refused), <run>.json, each written only at the end of its run, and its text; a run whose JSON exists is skipped, so
# rerunning resumes.  Log: START (date, commit, uncommitted files, counts), DONE <run> rc=<code> <date>, MISSING <run>, then ALLDONE;
# exit code 1 if a JSON is missing.  Stop it with "job.sh stop v515".
# Summary, when all 150 are there: python -m tools.recall_explore.summarize_v515
# Internal: "s15_v515_run.sh --one <run>" runs one job (the xargs workers).
cd "$(dirname "$0")/../../.." || exit 1
export OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 NUMEXPR_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 CUDA_VISIBLE_DEVICES="" PYTHONDONTWRITEBYTECODE=1
SELF=figs/recall/logs/s15_v515_run.sh
PY=".venv/Scripts/python -m tools.recall_explore.run_v515"
WORKERS=${BRPC_V515_WORKERS:-6}
O=${BRPC_V515_OUT:-figs/recall/s15/v5.15}
stop() { echo "s15_v515_run.sh: $* Nothing started." >&2; exit 1; }
nset=0; for v in BRPC_V515_SEEDS BRPC_V515_OUT; do eval "[ -n \"\${$v:-}\" ]" && nset=$((nset + 1)); done
[ $nset -eq 1 ] && stop "a development run needs BRPC_V515_SEEDS and BRPC_V515_OUT together."
[ -n "${BRPC_V515_REAL:-}" ] && [ $nset -eq 0 ] && stop "BRPC_V515_REAL is for development runs only (with BRPC_V515_SEEDS and BRPC_V515_OUT)."
if [ $nset -eq 0 ]; then KIND=--study; LOG=figs/recall/logs/s15_v515_run.log; else KIND=""; LOG=$O/s15_v515_run.log; fi

if [ "${1:-}" = --one ]; then         # one job: the run's name
  [ -s "$O/$2.json" ] && exit 0
  $PY run "$2" --out "$O" $KIND > "$O/$2.txt" 2>&1
  echo "DONE $2 rc=$? $(date)" >> "$LOG"
  exit 0
fi

case "$WORKERS" in ''|*[!0-9]*|0) stop "BRPC_V515_WORKERS $WORKERS is not a number >= 1." ;; esac
if [ $nset -eq 0 ]; then MAN=--study; else MAN="--seeds $BRPC_V515_SEEDS --real ${BRPC_V515_REAL:-1}"; fi
# seeds, folder, committed code, the precheck and the manifest: written once, checked on every later launch
if ! err=$($PY manifest --out "$O" $MAN 2>&1 >/dev/null); then
  echo "$err" >&2
  stop "the seeds, the folder, the committed code, the precheck or the manifest was refused (words above)."
fi
JOBS=$($PY jobs --out "$O" 2>/dev/null)
[ -n "$JOBS" ] || stop "$O/manifest.json lists no runs."
dev=""
[ $nset -ne 0 ] && dev=" DEVELOPMENT seeds $BRPC_V515_SEEDS real ${BRPC_V515_REAL:-1} out $O"
echo "START $(date) commit $(git rev-parse HEAD) dirty $(git status --porcelain --untracked-files=all -- calib tools/recall_explore $SELF | grep -c .) runs $(echo "$JOBS" | grep -c .) workers $WORKERS$dev" >> "$LOG"
echo "$JOBS" | xargs -P "$WORKERS" -I{} /bin/bash "$SELF" --one {}
missing=0
for n in $JOBS; do
  [ -s "$O/$n.json" ] || { echo "MISSING $n" >> "$LOG"; missing=1; }
done
echo "ALLDONE $(date)" >> "$LOG"
exit $missing
