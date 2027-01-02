#!/bin/bash
# v5.53: the methods of v5.52 on real wind tunnel data (specification docs/notes/v553_spec.md, binding).  Two stages with a person between them:
#   bash figs/recall/logs/s53_v553_run.sh choice     train files alone: choice_<cell> (6) of BRPC's configuration, pick.  Then: V553_STUDY=1 python -m tools.recall_tunnel.run_v553 freeze --out figs/recall/s53, commit what it names, tag v553-freeze
#   bash figs/recall/logs/s53_v553_run.sh test       opens the test files, once; test_<cell>_<seed> (60), report.  Refused without the freeze, and refused when a report is there.  A run that was cut off goes on
# Detached: bash tools/mac/job.sh start v553 -- bash figs/recall/logs/s53_v553_run.sh STAGE.   BRPC_V553_WORKERS  parallel jobs, default 6.   Read figs/recall/s53/report.md; log figs/recall/logs/s53_v553_run.log
# BRPC_V553_ARGS  for a rehearsal alone (a copy of the repository whose split says "posing"): --draws, --choice, --cells
cd "$(dirname "$0")/../../.." || exit 1
export OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 NUMEXPR_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 CUDA_VISIBLE_DEVICES="" PYTHONDONTWRITEBYTECODE=1 V553_STUDY=1
unset V553_CHECKS
SELF=figs/recall/logs/s53_v553_run.sh
O=figs/recall/s53
LOG=figs/recall/logs/s53_v553_run.log
PY="${BRPC_PYTHON:-.venv/Scripts/python} -W ignore -m tools.recall_tunnel.run_v553"
ARGS="--out $O ${BRPC_V553_ARGS:-}"
stop() { echo "s53_v553_run.sh: $* Nothing started." >&2; exit 1; }
if [ "${1:-}" = --one ]; then
  $PY run "$2" $ARGS > "$O/$2.txt" 2>&1
  echo "DONE $2 rc=$? $(date)" >> "$LOG"
  exit 0
fi
case "${BRPC_V553_WORKERS:=6}" in ''|*[!0-9]*|0) stop "BRPC_V553_WORKERS is not a number >= 1." ;; esac
if [ -n "${BRPC_V553_ARGS:-}" ] && ! grep -q '"posing": true' tools/recall_tunnel/split.json; then stop "BRPC_V553_ARGS is for a rehearsal."; fi
mkdir -p "$O"
mkdir "$O/lock" 2>/dev/null || stop "a run is going.  If none is (it was cut off), remove the folder $O/lock."
trap 'rmdir "$O/lock"' EXIT
case "${1:-}" in
  choice) PARTS="choice pick"; [ ! -f docs/notes/v553_freeze.json ] || stop "the choices are frozen." ;;
  test) PARTS="test report"; [ ! -f "$O/report.json" ] || stop "the test has its report."
    if [ ! -f docs/notes/v553_opened.json ] || [ ! -d ../wind_tunnel/test ]; then $PY open $ARGS || stop "the test was refused (words above)."; fi ;;
  *) stop "a stage is missing: choice or test." ;;
esac
echo "START $1 $(date) commit $(git rev-parse HEAD) workers $BRPC_V553_WORKERS ${BRPC_V553_ARGS:-}" >> "$LOG"
for part in $PARTS; do
  TRIES=1; [ "$part" != test ] || TRIES="1 2"             # a test job without a record is run once more
  for try in $TRIES; do
    JOBS=$($PY jobs $part --missing $ARGS 2>/dev/null) || { echo "MISSING the jobs of $part" >> "$LOG"; exit 1; }
    echo "PART $part $(echo "$JOBS" | grep -c .) jobs to do $(date)" >> "$LOG"
    [ -n "$JOBS" ] || break
    echo "$JOBS" | xargs -P "$BRPC_V553_WORKERS" -I{} /bin/bash "$SELF" --one {}
  done
  LEFT=$($PY jobs $part --missing $ARGS 2>/dev/null)
  if [ -n "$LEFT" ]; then
    echo "$LEFT" | while read -r n; do echo "MISSING $n" >> "$LOG"; done
    if [ "$part" != test ] || echo "$LEFT" | grep -qv '^test_walk'; then   # the walks decide nothing and hold nothing up
      echo "ALLDONE $(date)" >> "$LOG"
      exit 1
    fi
  fi
done
echo "ALLDONE $(date)" >> "$LOG"
exit 0
