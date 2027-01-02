#!/bin/bash
# v5.55, a diagnosis: why Entrance loses to POP in v5.52, and where the order flips (specification docs/notes/v555_spec.md).  New code: tools/recall_why/.
# 432 jobs, one a stream of a cell; a finished JSON is not run again; then report.md (read this one).
#   BRPC_V555_WORKERS  parallel jobs, default 6
# Run (detached), after "git add -f" of this file and the commit:   bash tools/mac/job.sh start v555 -- bash figs/recall/logs/s55_v555_run.sh
# Output in figs/recall/s55; log figs/recall/logs/s55_v555_run.log.  Stop it with "job.sh stop v555".
cd "$(dirname "$0")/../../.." || exit 1
export OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 NUMEXPR_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 CUDA_VISIBLE_DEVICES="" PYTHONDONTWRITEBYTECODE=1
SELF=figs/recall/logs/s55_v555_run.sh
O=figs/recall/s55; LOG=figs/recall/logs/s55_v555_run.log
PY=".venv/Scripts/python -W ignore -m tools.recall_why.run_v555"
if [ "${1:-}" = --one ]; then
  $PY run "$2" --out "$O" > "$O/$2.txt" 2>&1
  echo "DONE $2 rc=$? $(date)" >> "$LOG"
  exit 0
fi
WORKERS=${BRPC_V555_WORKERS:-6}
case "$WORKERS" in ''|*[!0-9]*|0) echo "BRPC_V555_WORKERS $WORKERS is not a number >= 1.  Nothing started." >&2; exit 1 ;; esac
DIRTY=$(git status --porcelain --untracked-files=all -- calib tools/compare_brpc_plantsim.py 'tools/recall_*/*.py' tools/recall_why/brpc_choice.json docs/notes/v555_spec.md "$SELF" | grep -Ev '^\?\? tools/recall_(pool|tunnel)/')
if [ -n "$DIRTY" ] || ! git ls-files --error-unmatch "$SELF" docs/notes/v555_spec.md tools/recall_why/arms.py tools/recall_why/brpc_choice.json > /dev/null 2>&1; then
  echo "s55_v555_run.sh: the code is not committed.  Nothing started." >&2; echo "$DIRTY" >&2; exit 1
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
