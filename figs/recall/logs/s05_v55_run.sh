#!/bin/bash
# v5.5 cross-fitted theta-dependent emulator correction (PlantSim; specification docs/notes/v55_spec.md): the arms B3-B7 on the
# cross-fitting rows of calib/recall/dim_screen.py --row_split v55, each in six versions --emu_corr V0 V15 V20 V25 V30 Vall
# (V0 = no correction, the baseline), stream seeds 1050 1051 1052 with the 10 splits K = 100 + 10 (seed - 1050) + j, j = 0..9
# (the calibration block is K mod 10 = j): 5 x 3 x 10 x 6 = 900 runs.
# Settings as v5.3 / v5.4: s2 = floor, --cov none, scaled mean curves, history and query M = 1024, --horizon 6, --sources flat,
# the rules original flat wflat:0.1 wflat:0.25 wflat:0.5 sgate:8 oracle-switch, --calib; --emu_intercept off.
#   BRPC_V55_WORKERS    parallel runs, default 5
#   BRPC_V55_ARMS       default "B3 B4 B5 B6 B7"
#   BRPC_V55_VERSIONS   default "V0 V15 V20 V25 V30 Vall"
# Run (detached, resumes after a reboot; job.sh saves these variables):
#   bash tools/mac/job.sh start v55 -- bash figs/recall/logs/s05_v55_run.sh
# Output in $O: <arm>_s<seed>_k<K, three digits>_<version>.json (atomic write) and its text; a run whose JSON exists is
# skipped, so rerunning resumes.  Log: DONE <run> rc=<code> <date>, MISSING <run>, then ALLDONE; exit code 1 if a JSON of the
# asked arms and versions is missing.  B4 and B6 have a SYNTHETIC RESPONSE (their correction from synthetic calibration
# rows).  Stop it with "job.sh stop v55".
# Summary, when all 900 are there: python -m calib.recall.summarize_v55
cd "$(dirname "$0")/../../.." || exit 1
export OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 NUMEXPR_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 CUDA_VISIBLE_DEVICES=""
if ! .venv/Scripts/python -c "from calib.recall.dim_borrow import Borrow; from calib.recall.dim_real import emu_corr, v55_rows, V55_CHUNKS; assert Borrow(['flat'], calib=True).calib" 2>/dev/null; then
  echo "s05_v55_run.sh: calib/recall/dim_screen.py does not know --row_split v55 / --emu_corr (or dim_borrow.py --calib). Nothing started." >&2
  exit 1
fi
ARMS=${BRPC_V55_ARMS:-B3 B4 B5 B6 B7}
VERSIONS=${BRPC_V55_VERSIONS:-V0 V15 V20 V25 V30 Vall}
WORKERS=${BRPC_V55_WORKERS:-5}
export O=figs/recall/s05/v5.5 LOG=figs/recall/logs/s05_v55_run.log
export C="--s2 floor --particles 1024 --M_query 1024 --mc_scale auto --horizon 6 --sources flat --borrow original flat wflat:0.1 wflat:0.25 wflat:0.5 sgate:8 oracle-switch --calib"
arm() {   # the stream, rows per batch, rows and response of an arm
  case "$1" in
    B3) echo "--real plant1-replay --real_batch 20 --row_split v55 --response real" ;;
    B4) echo "--real plant1-replay --real_batch 20 --row_split v55 --response emu" ;;
    B5) echo "--real plant1-replay --real_batch 4 --row_split v55 --response real" ;;
    B6) echo "--real plant1-replay --real_batch 4 --row_split v55 --response emu" ;;
    B7) echo "--real plant1 --real_batch 4 --row_split v55 --response real" ;;
    *) return 1 ;;
  esac
}
for a in $ARMS; do
  arm "$a" > /dev/null || { echo "s05_v55_run.sh: no arm $a (B3 ... B7). Nothing started." >&2; exit 1; }
done
for v in $VERSIONS; do
  case "$v" in V0|V15|V20|V25|V30|Vall) ;; *) echo "s05_v55_run.sh: no version $v (V0 V15 V20 V25 V30 Vall). Nothing started." >&2; exit 1 ;; esac
done
jobs() {   # name|arguments
  local a s j k v
  for a in $ARMS; do
    for s in 1050 1051 1052; do
      for j in 0 1 2 3 4 5 6 7 8 9; do
        k=$((100 + 10 * (s - 1050) + j))
        for v in $VERSIONS; do
          printf '%s_s%s_k%03d_%s|%s --split_id %d --seeds %s --emu_corr %s\n' "$a" "$s" "$k" "$v" "$(arm "$a")" "$k" "$s" "$v"
        done
      done
    done
  done
}
mkdir -p "$O"
echo "START $(date) commit $(git rev-parse HEAD) dirty $(git status --porcelain -- calib | grep -c .) runs $(jobs | grep -c .) arms $ARMS versions $VERSIONS workers $WORKERS" >> "$LOG"
jobs | xargs -P "$WORKERS" -I{} bash -c 'n="${1%%|*}"; o="${1#*|}"; [ -s "$O/$n.json" ] && exit 0
  .venv/Scripts/python -m calib.recall.dim_screen $o $C --json "$O/$n.json" > "$O/$n.txt" 2>&1
  echo "DONE $n rc=$? $(date)" >> "$LOG"' _ {}
missing=0
for n in $(jobs | cut -d'|' -f1); do
  [ -s "$O/$n.json" ] || { echo "MISSING $n" >> "$LOG"; missing=1; }
done
echo "ALLDONE $(date)" >> "$LOG"
exit $missing
