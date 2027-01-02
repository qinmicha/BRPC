#!/bin/bash
# v5.54, exploratory: the theta-only adaptation of entrance recall, with v5.52's setting, on the old PlantSim rows (specification docs/notes/v554_spec.md).  New code: tools/recall_plantold/.
# 34 jobs, one a stream; a finished JSON is not run again; then report.md (read this one).
#   BRPC_V554_WORKERS  parallel jobs, default 6
# Run (detached), after "git add -f" of this file and the commit:   bash tools/mac/job.sh start v554 -- bash figs/recall/logs/s54_v554_run.sh
# Output in figs/recall/s54; log figs/recall/logs/s54_v554_run.log.  Stop it with "job.sh stop v554".
cd "$(dirname "$0")/../../.." || exit 1
export OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 NUMEXPR_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 CUDA_VISIBLE_DEVICES="" PYTHONDONTWRITEBYTECODE=1
SELF=figs/recall/logs/s54_v554_run.sh
O=figs/recall/s54; LOG=figs/recall/logs/s54_v554_run.log
PY=".venv/Scripts/python -W ignore -m tools.recall_plantold.run_v554"
if [ "${1:-}" = --one ]; then
  $PY run "$2" --out "$O" > "$O/$2.txt" 2>&1
  echo "DONE $2 rc=$? $(date)" >> "$LOG"
  exit 0
fi
WORKERS=${BRPC_V554_WORKERS:-6}
case "$WORKERS" in ''|*[!0-9]*|0) echo "BRPC_V554_WORKERS $WORKERS is not a number >= 1.  Nothing started." >&2; exit 1 ;; esac
DIRTY=$(git status --porcelain --untracked-files=all -- calib tools/compare_brpc_plantsim.py 'tools/recall_*/*.py' docs/notes/v554_spec.md "$SELF" | grep -Ev '^\?\? tools/recall_(pool|tunnel)/')
if [ -n "$DIRTY" ] || ! git ls-files --error-unmatch "$SELF" docs/notes/v554_spec.md tools/recall_plantold/arms.py > /dev/null 2>&1; then
  echo "s54_v554_run.sh: the code is not committed.  Nothing started." >&2; echo "$DIRTY" >&2; exit 1
fi
mkdir -p "$O"
echo "START $(date) commit $(git rev-parse HEAD) workers $WORKERS" >> "$LOG"
$PY jobs --missing --out "$O" | xargs -P "$WORKERS" -I{} /bin/bash "$SELF" --one {}
LEFT=$($PY jobs --missing --out "$O")
if [ -n "$LEFT" ]; then echo "MISSING $LEFT" >> "$LOG"; echo "ALLDONE $(date)" >> "$LOG"; exit 1; fi
$PY report --out "$O" >> "$LOG" 2>&1
RC=$?
echo "ALLDONE rc=$RC $(date)" >> "$LOG"
exit $RC
