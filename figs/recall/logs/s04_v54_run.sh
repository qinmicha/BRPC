#!/bin/bash
# v5.4 frozen emulator intercept (PlantSim; specification docs/notes/v54_spec.md): arms A3-A7 of v5.3 with
# calib/recall/dim_screen.py --emu_intercept, the same stream seeds 1040 1041 1042, the same 10 splits K = 10 (seed - 1040)
# + 0..9 each, the same rules and settings: 150 runs, paired with those of figs/recall/s03/v5.3 (same names).
# Settings as v5.3: s2 = floor, --cov none, scaled mean curves, history and query M = 1024, --horizon 6, --sources flat, --calib.
#   BRPC_V54_WORKERS   parallel runs, default 4
#   BRPC_V54_ARMS      default "A3 A4 A5 A6 A7"
# Run (detached, resumes after a reboot; job.sh saves these two variables):
#   bash tools/mac/job.sh start v54 -- bash figs/recall/logs/s04_v54_run.sh
# Output in $O: <arm>_s<seed>_k<K, two digits>.json (atomic write) and its text; a run whose JSON exists is skipped, so
# rerunning resumes.  Log: DONE <run> rc=<code> <date>, MISSING <run>, then ALLDONE; exit code 1 if a JSON of the asked arms
# is missing.  A4 and A6 have a SYNTHETIC RESPONSE (their intercept from synthetic calibration errors).  Stop it with
# "job.sh stop v54".
# Summary, when all 150 are there (and the 150 v5.3 pairs): python -m calib.recall.summarize_v54
cd "$(dirname "$0")/../../.." || exit 1
export OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 NUMEXPR_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 CUDA_VISIBLE_DEVICES=""
if ! .venv/Scripts/python -c "from calib.recall.dim_borrow import Borrow; from calib.recall.dim_screen import lik_sim; from calib.recall.dim_real import emu_intercept; assert Borrow(['flat'], calib=True).calib" 2>/dev/null; then
  echo "s04_v54_run.sh: calib/recall/dim_screen.py does not know --emu_intercept (or dim_borrow.py --calib). Nothing started." >&2
  exit 1
fi
ARMS=${BRPC_V54_ARMS:-A3 A4 A5 A6 A7}
WORKERS=${BRPC_V54_WORKERS:-4}
export O=figs/recall/s04/v5.4 LOG=figs/recall/logs/s04_v54_run.log
export C="--s2 floor --particles 1024 --M_query 1024 --mc_scale auto --horizon 6 --sources flat --borrow original flat wflat:0.1 wflat:0.25 wflat:0.5 sgate:8 oracle-switch --calib --emu_intercept"
arm() {   # the stream, rows per batch, row split and response of an arm (those of v5.3)
  case "$1" in
    A3) echo "--real plant1-replay --real_batch 20 --row_split both --response real" ;;
    A4) echo "--real plant1-replay --real_batch 20 --row_split both --response emu" ;;
    A5) echo "--real plant1-replay --real_batch 4 --row_split both --response real" ;;
    A6) echo "--real plant1-replay --real_batch 4 --row_split both --response emu" ;;
    A7) echo "--real plant1 --real_batch 4 --row_split both --response real" ;;
    *) return 1 ;;
  esac
}
for a in $ARMS; do
  arm "$a" > /dev/null || { echo "s04_v54_run.sh: no arm $a (A3 ... A7). Nothing started." >&2; exit 1; }
done
jobs() {   # name|arguments
  local a s j k
  for a in $ARMS; do
    for s in 1040 1041 1042; do
      for j in 0 1 2 3 4 5 6 7 8 9; do
        k=$((10 * (s - 1040) + j))
        printf '%s_s%s_k%02d|%s --split_id %d --seeds %s\n' "$a" "$s" "$k" "$(arm "$a")" "$k" "$s"
      done
    done
  done
}
mkdir -p "$O"
echo "START $(date) runs $(jobs | grep -c .) arms $ARMS workers $WORKERS" >> "$LOG"
jobs | xargs -P "$WORKERS" -I{} bash -c 'n="${1%%|*}"; o="${1#*|}"; [ -s "$O/$n.json" ] && exit 0
  .venv/Scripts/python -m calib.recall.dim_screen $o $C --json "$O/$n.json" > "$O/$n.txt" 2>&1
  echo "DONE $n rc=$? $(date)" >> "$LOG"' _ {}
missing=0
for n in $(jobs | cut -d'|' -f1); do
  [ -s "$O/$n.json" ] || { echo "MISSING $n" >> "$LOG"; missing=1; }
done
echo "ALLDONE $(date)" >> "$LOG"
exit $missing
