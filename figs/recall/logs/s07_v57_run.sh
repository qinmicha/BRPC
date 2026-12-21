#!/bin/bash
# v5.7 rising theta-dependent emulator correction with noise-based shrinkage (PlantSim; specification docs/notes/v57_spec.md,
# design in consultation 11 of the consultation log in docs/notes; all it does not change as docs/notes/v55_spec.md): the arms
# B3-B7 of v5.5 on its cross-fitting rows (calib/recall/dim_screen.py --row_split v55), each in six versions --emu_corr V0 V15
# V20 V25 V30 Vall with --emu_corr_form v57 (d(theta) = a h(theta), h(theta) = (theta / 20) clip((theta - 12) / 3, 0, 1),
# a = sign(b) max(|b| - tau, 0); V0 = no correction, the baseline), stream seeds 1070 1071 1072 with the 10 splits
# K = 300 + 10 (seed - 1070) + j, j = 0..9 (the calibration block is K mod 10 = j): 5 x 3 x 10 x 6 = 900 runs.
# Settings of v5.5 (those of v5.3): s2 = floor, --cov none, scaled mean curves, history and query M = 1024, --horizon 6,
# --sources flat, the rules original flat wflat:0.1 wflat:0.25 wflat:0.5 sgate:8 oracle-switch, --calib; --emu_intercept off;
# the method's tuned file (retrieval eps 0.45; the primary rule wflat:0.25 carries W = 0.25).
#   BRPC_V57_WORKERS    parallel runs, default 5
#   BRPC_V57_ARMS       default "B3 B4 B5 B6 B7"
#   BRPC_V57_VERSIONS   default "V0 V15 V20 V25 V30 Vall"
#   development only (smoke; all three together, "DEVELOPMENT" in the START line; never the study seeds 1070-1072 or the
#   study folder): BRPC_V57_SEEDS (stream seeds instead of 1070-1072), BRPC_V57_IDS (the split ids of every seed instead of
#   the study's), BRPC_V57_OUT (output folder; the log is then <folder>/s07_v57_run.log)
# Run (detached, resumes after a reboot; job.sh saves these variables):
#   bash tools/mac/job.sh start v57 -- bash figs/recall/logs/s07_v57_run.sh
# Output in $O (default figs/recall/s07/v5.7): <arm>_s<seed>_k<K, three digits>_<version>.json (written atomically at the end
# of a run, so only by a run that finished) and its text; a run whose JSON exists is skipped, so rerunning resumes.  Log
# (default figs/recall/logs/s07_v57_run.log): START (date, commit, changed files under calib, counts), DONE <run> rc=<code>
# <date>, MISSING <run>, then ALLDONE; exit code 1 if a JSON of the asked arms and versions is missing.  B4 and B6 have a
# SYNTHETIC RESPONSE (their correction from synthetic calibration rows).  Stop it with "job.sh stop v57".
# Summary, when all 900 are there: python -m calib.recall.summarize_v57
# Internal: "s07_v57_run.sh --one <name>|<arm>|<seed>|<K>|<version>" runs one job (the xargs workers).
cd "$(dirname "$0")/../../.." || exit 1
export OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 NUMEXPR_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 CUDA_VISIBLE_DEVICES=""
SELF=figs/recall/logs/s07_v57_run.sh
STUDY=figs/recall/s07/v5.7
ARMS=${BRPC_V57_ARMS:-B3 B4 B5 B6 B7}
VERSIONS=${BRPC_V57_VERSIONS:-V0 V15 V20 V25 V30 Vall}
SEEDS=${BRPC_V57_SEEDS:-1070 1071 1072}
IDS=${BRPC_V57_IDS:-}
WORKERS=${BRPC_V57_WORKERS:-5}
O=${BRPC_V57_OUT:-$STUDY}
canon() {   # the physical absolute path of folder $1 (from the repository root; it need not exist): ".", ".." and "//" resolved
            # in the text, then the longest existing part by the file system (symbolic links)
  local p=$1 s t="" parts out=()
  case "$p" in /*) ;; *) p=$PWD/$p ;; esac
  IFS=/ read -ra parts <<< "$p"
  for s in "${parts[@]}"; do
    case "$s" in ''|.) ;; ..) [ ${#out[@]} -gt 0 ] && unset "out[$((${#out[@]} - 1))]" ;; *) out+=("$s") ;; esac
  done
  p=/$(IFS=/; echo "${out[*]}")
  while [ "$p" != / ] && [ ! -d "$p" ]; do t=/${p##*/}$t; p=${p%/*}; p=${p:-/}; done
  echo "$(cd "$p" && pwd -P)$t"
}
nset=0; for v in BRPC_V57_SEEDS BRPC_V57_IDS BRPC_V57_OUT; do eval "[ -n \"\${$v:-}\" ]" && nset=$((nset + 1)); done
if [ "${1:-}" != "--one" ] && [ $nset -ne 0 ]; then
  if [ $nset -ne 3 ]; then echo "s07_v57_run.sh: a development run needs BRPC_V57_SEEDS, BRPC_V57_IDS and BRPC_V57_OUT together. Nothing started." >&2; exit 1; fi
  for s in $SEEDS $IDS; do
    case "$s" in *[!0-9]*) echo "s07_v57_run.sh: seed or split id $s is not a number. Nothing started." >&2; exit 1 ;; esac
  done
  for s in $SEEDS; do     # 1070-1072 however written (01071 is 1071 to the screens)
    [ $((10#$s)) -ge 1070 ] && [ $((10#$s)) -le 1072 ] && { echo "s07_v57_run.sh: development runs may not use the study seeds ($s). Nothing started." >&2; exit 1; }
  done
  case "$(canon "$O")/" in "$(canon "$STUDY")/"*) echo "s07_v57_run.sh: development runs may not write to the study folder or inside it ($O). Nothing started." >&2; exit 1 ;; esac
fi
if [ -n "${BRPC_V57_OUT:-}" ]; then LOG=$O/s07_v57_run.log; else LOG=figs/recall/logs/s07_v57_run.log; fi
C="--emu_corr_form v57 --s2 floor --particles 1024 --M_query 1024 --mc_scale auto --horizon 6 --sources flat --borrow original flat wflat:0.1 wflat:0.25 wflat:0.5 sgate:8 oracle-switch --calib"
arm() {     # the stream, rows per batch, rows and response of an arm
  case "$1" in
    B3) echo "--real plant1-replay --real_batch 20 --row_split v55 --response real" ;;
    B4) echo "--real plant1-replay --real_batch 20 --row_split v55 --response emu" ;;
    B5) echo "--real plant1-replay --real_batch 4 --row_split v55 --response real" ;;
    B6) echo "--real plant1-replay --real_batch 4 --row_split v55 --response emu" ;;
    B7) echo "--real plant1 --real_batch 4 --row_split v55 --response real" ;;
    *) return 1 ;;
  esac
}

if [ "${1:-}" = --one ]; then         # one job: name|arm|seed|K|version
  IFS='|' read -r n a s k v <<< "$2"
  [ -s "$O/$n.json" ] && exit 0
  .venv/Scripts/python -m calib.recall.dim_screen $(arm "$a") --split_id "$k" --seeds "$s" --emu_corr "$v" $C \
    --json "$O/$n.json" > "$O/$n.txt" 2>&1
  echo "DONE $n rc=$? $(date)" >> "$LOG"
  exit 0
fi

if ! err=$(.venv/Scripts/python -c "from calib.recall.dim_borrow import Borrow; from calib.recall import dim_real as R; assert 'v57' in R.CORR_FORMS and R.emu_corr('V15', 999, 950, 'real', form='v57')[1]['form'] == 'v57' and Borrow(['flat'], calib=True).calib" 2>&1 >/dev/null); then
  echo "$err" >&2
  echo "s07_v57_run.sh: calib/recall/dim_real.py does not know the v5.7 correction (--emu_corr_form v57), or dim_borrow.py --calib is missing. Nothing started." >&2
  exit 1
fi
for x in $ARMS; do
  arm "$x" > /dev/null || { echo "s07_v57_run.sh: no arm $x (B3 ... B7). Nothing started." >&2; exit 1; }
done
for x in $VERSIONS; do
  case "$x" in V0|V15|V20|V25|V30|Vall) ;; *) echo "s07_v57_run.sh: no version $x (V0 V15 V20 V25 V30 Vall). Nothing started." >&2; exit 1 ;; esac
done
case "$WORKERS" in ''|*[!0-9]*) WORKERS=x ;; esac
[ "$WORKERS" != x ] && [ $((10#$WORKERS)) -ge 1 ] || { echo "s07_v57_run.sh: BRPC_V57_WORKERS ${BRPC_V57_WORKERS:-} is not a positive number. Nothing started." >&2; exit 1; }
WORKERS=$((10#$WORKERS))
jobs() {    # name|arm|seed|K|version (seeds and split ids as decimal numbers)
  local a s j k v ks
  for a in $ARMS; do
    for s in $SEEDS; do
      s=$((10#$s))
      if [ -n "$IDS" ]; then ks=$IDS; else ks=""; for j in 0 1 2 3 4 5 6 7 8 9; do ks="$ks $((300 + 10 * (s - 1070) + j))"; done; fi
      for k in $ks; do
        k=$((10#$k))
        for v in $VERSIONS; do printf '%s_s%s_k%03d_%s|%s|%s|%s|%s\n' "$a" "$s" "$k" "$v" "$a" "$s" "$k" "$v"; done
      done
    done
  done
}
mkdir -p "$O"
dev=""
[ $nset -ne 0 ] && dev=" DEVELOPMENT seeds $SEEDS ids $IDS out $O"
echo "START $(date) commit $(git rev-parse HEAD) dirty $(git status --porcelain -- calib | grep -c .) runs $(jobs | grep -c .) arms $ARMS versions $VERSIONS workers $WORKERS$dev" >> "$LOG"
jobs | xargs -P "$WORKERS" -I{} /bin/bash "$SELF" --one {}
missing=0
for n in $(jobs | cut -d'|' -f1); do
  [ -s "$O/$n.json" ] || { echo "MISSING $n" >> "$LOG"; missing=1; }
done
echo "ALLDONE $(date)" >> "$LOG"
exit $missing
