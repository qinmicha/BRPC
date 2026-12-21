#!/bin/bash
# v5.6 confirmation of the retrieval threshold eps 0.20 (PlantSim and 1-D; specification docs/notes/v56_spec.md, design in
# consultation 8 of the consultation log in docs/notes; workdoc "v5.6 retrieval threshold"): flat and the factorial eps {0.20, 0.45}
# x W {0.02, 0.25} (W = the flat weight of the prior, 0.02 the method's own), eps 0.15 and 0.25 at W = 0.25, as two
# configurations of every stream that differ only in tf.wflat of the tuned file (summarize_v56.check_tuned):
#   w02  figs/recall/s02/v4o/tuned_v4o.json (W = 0.02)        --borrow flat original strict:0.20
#   w25  figs/recall/s06/tuned_v56_wflat0.25.json (W = 0.25)  --borrow flat original strict:0.20 strict:0.15 strict:0.25
# (original = eps 0.45, strict:E = eps E; the primary challenger is strict:0.20 of w25, cells in summarize_v56.CELLS).
# PlantSim (calib/recall/dim_screen.py; settings of v5.3: s2 = floor, --cov none, scaled mean curves, M = M_query = 1024,
# --horizon 6, --sources flat, --calib; --row_split both with split ids K = 200 + 10 (seed - 1060) + j, j = 0..9):
#   R4 R20  plant1-replay, 4 / 20 rows per batch, real responses
#   P4 P20  plant1, 4 / 20 rows per batch, real responses
#   E4 E20  plant1-replay, 4 / 20 rows per batch, SYNTHETIC RESPONSE (--response emu; diagnostic)
# 1-D (calib/recall/quick_theta_screen.py): the eight settings of v5.2 (figs/recall/logs/s02_v52.jobs with the options of
# s02_v44_run.sh: cov-len:4, s2 floor, 1024 particles, both phases, --borrow_horizon 6 --borrow_full; --borrow v52 replaced by
# the rules above): H P H_nr10 P_nr10 H_nr18w P_nr18w H_stairs80 P_stairs80.
# Stream seeds 1060 1061 1062: 6 x 3 x 10 x 2 + 8 x 3 x 2 = 408 runs.
#   BRPC_V56_WORKERS  parallel runs, default 5
#   BRPC_V56_PARTS    default "R4 R20 P4 P20 E4 E20 H P H_nr10 P_nr10 H_nr18w P_nr18w H_stairs80 P_stairs80" (any of them)
#   development only (smoke; "DEVELOPMENT" in the START line): BRPC_V56_SEEDS (stream seeds instead of 1060-1062),
#   BRPC_V56_IDS (the split ids of every seed instead of the study's), BRPC_V56_OUT (output folder; the log is then
#   <folder>/s06_v56_run.log)
# Run (detached, resumes after a reboot; job.sh saves these variables):
#   bash tools/mac/job.sh start v56 -- bash figs/recall/logs/s06_v56_run.sh
# Output in $O (default figs/recall/s06/v5.6): <arm>_s<seed>_k<K, three digits>_<w02|w25>.json (PlantSim) and
# <setting>_s<seed>_<w02|w25>.json (1-D), each written only when its run ends with rc 0, and its text; a run whose JSON exists
# is skipped, so rerunning resumes.  Log: START (date, commit, changed files under calib, counts), DONE <run> rc=<code> <date>,
# MISSING <run>, then ALLDONE; exit code 1 if a JSON of the asked parts is missing.  Stop it with "job.sh stop v56".
# Summary, when all 408 are there: python -m calib.recall.summarize_v56
# Internal: "s06_v56_run.sh --one <name>|<part>|<seed>|<K>|<configuration>" runs one job (the xargs workers).
cd "$(dirname "$0")/../../.." || exit 1
export OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 NUMEXPR_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 CUDA_VISIBLE_DEVICES=""
SELF=figs/recall/logs/s06_v56_run.sh
PLANT_PARTS="R4 R20 P4 P20 E4 E20"
ONED_PARTS="H P H_nr10 P_nr10 H_nr18w P_nr18w H_stairs80 P_stairs80"
PARTS=${BRPC_V56_PARTS:-$PLANT_PARTS $ONED_PARTS}
SEEDS=${BRPC_V56_SEEDS:-1060 1061 1062}
IDS=${BRPC_V56_IDS:-}
WORKERS=${BRPC_V56_WORKERS:-5}
O=${BRPC_V56_OUT:-figs/recall/s06/v5.6}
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
nset=0; for v in BRPC_V56_SEEDS BRPC_V56_IDS BRPC_V56_OUT; do eval "[ -n \"\${$v:-}\" ]" && nset=$((nset + 1)); done
if [ "$1" != "--one" ] && [ $nset -ne 0 ]; then
  if [ $nset -ne 3 ]; then echo "s06_v56_run.sh: a development run needs BRPC_V56_SEEDS, BRPC_V56_IDS and BRPC_V56_OUT together. Nothing started." >&2; exit 1; fi
  for s in $SEEDS; do     # 1060-1062 however written (01061 is 1061 to the screens)
    case "$s" in ''|*[!0-9]*) ;; *) [ $((10#$s)) -ge 1060 ] && [ $((10#$s)) -le 1062 ] && { echo "s06_v56_run.sh: development runs may not use the study seeds ($s). Nothing started." >&2; exit 1; } ;; esac
  done
  case "$(canon "$O")/" in "$(canon figs/recall/s06/v5.6)/"*) echo "s06_v56_run.sh: development runs may not write to the study folder or inside it ($O). Nothing started." >&2; exit 1 ;; esac
fi
if [ -n "${BRPC_V56_OUT:-}" ]; then LOG=$O/s06_v56_run.log; else LOG=figs/recall/logs/s06_v56_run.log; fi
TUNED25=figs/recall/s06/tuned_v56_wflat0.25.json
PC="--s2 floor --particles 1024 --M_query 1024 --mc_scale auto --horizon 6 --sources flat --calib"
OC="--kappa cov-len:4 --s2 floor --borrow_horizon 6 --borrow_full --particles 1024 --horizon 3 --steps --priors distance all flat --by_n --v44"

plant() {   # the stream, rows per batch and response of a PlantSim arm
  case "$1" in
    R4) echo "--real plant1-replay --real_batch 4 --response real" ;;
    R20) echo "--real plant1-replay --real_batch 20 --response real" ;;
    P4) echo "--real plant1 --real_batch 4 --response real" ;;
    P20) echo "--real plant1 --real_batch 20 --response real" ;;
    E4) echo "--real plant1-replay --real_batch 4 --response emu" ;;
    E20) echo "--real plant1-replay --real_batch 20 --response emu" ;;
    *) return 1 ;;
  esac
}
oned() {    # the stream options of a 1-D setting (figs/recall/logs/s02_v52.jobs)
  case "$1" in
    H) echo "--design H" ;;
    P) echo "--design H --cfg partial_share=1.0" ;;
    H_nr10) echo "--design H --cfg no_reuse=0.45 --n_segments 10" ;;
    P_nr10) echo "--design H --cfg partial_share=1.0 no_reuse=0.45 --n_segments 10" ;;
    H_nr18w) echo "--design H --cfg no_reuse=0.45 b0_lo=3.5 b0_hi=11.5 --n_segments 18" ;;
    P_nr18w) echo "--design H --cfg partial_share=1.0 no_reuse=0.45 b0_lo=3.5 b0_hi=11.5 --n_segments 18" ;;
    H_stairs80) echo "--design H --cfg trend=stairs" ;;
    P_stairs80) echo "--design H --cfg partial_share=1.0 trend=stairs" ;;
    *) return 1 ;;
  esac
}
config() {  # the tuned file and rules of a configuration
  case "$1" in
    w02) echo "--borrow flat original strict:0.20" ;;
    w25) echo "--tuned $TUNED25 --borrow flat original strict:0.20 strict:0.15 strict:0.25" ;;
    *) return 1 ;;
  esac
}

if [ "${1:-}" = --one ]; then         # one job: name|part|seed|K|configuration
  IFS='|' read -r n p s k c <<< "$2"
  [ -s "$O/$n.json" ] && exit 0
  if a=$(plant "$p"); then
    .venv/Scripts/python -m calib.recall.dim_screen $a --row_split both --split_id "$k" --seeds "$s" $PC $(config "$c") \
      --json "$O/$n.json" > "$O/$n.txt" 2>&1
    rc=$?
  else
    .venv/Scripts/python -m calib.recall.quick_theta_screen --seeds "$s" $(oned "$p") $OC $(config "$c") \
      --json "$O/$n.json.part" > "$O/$n.txt" 2>&1
    rc=$?
    if [ $rc -eq 0 ] && [ -s "$O/$n.json.part" ]; then mv -f "$O/$n.json.part" "$O/$n.json"; else rm -f "$O/$n.json.part"; fi
  fi
  echo "DONE $n rc=$rc $(date)" >> "$LOG"
  exit 0
fi

if ! err=$(.venv/Scripts/python -c "from calib.recall import dim_borrow as B; from calib.recall.summarize_v56 import check_tuned; assert 'strict:0.20' in B.CALIB_RECORD; check_tuned()" 2>&1 >/dev/null); then
  echo "$err" >&2
  echo "s06_v56_run.sh: calib/recall/dim_borrow.py does not record strict:0.20 (CALIB_RECORD), or $TUNED25 is not the method's tuned file with tf.wflat = 0.25 only. Nothing started." >&2
  exit 1
fi
for p in $PARTS; do
  plant "$p" > /dev/null || oned "$p" > /dev/null || { echo "s06_v56_run.sh: no part $p ($PLANT_PARTS $ONED_PARTS). Nothing started." >&2; exit 1; }
done
for s in $SEEDS $IDS; do
  case "$s" in ''|*[!0-9]*) echo "s06_v56_run.sh: seed or split id $s is not a number. Nothing started." >&2; exit 1 ;; esac
done
jobs() {    # name|part|seed|K|configuration, the 1-D runs (the longest) first
  local p s j k c ks
  for p in $PARTS; do
    oned "$p" > /dev/null || continue
    for s in $SEEDS; do
      for c in w02 w25; do echo "${p}_s${s}_${c}|$p|$s||$c"; done
    done
  done
  for p in $PARTS; do
    plant "$p" > /dev/null || continue
    for s in $SEEDS; do
      if [ -n "$IDS" ]; then ks=$IDS; else ks=""; for j in 0 1 2 3 4 5 6 7 8 9; do ks="$ks $((200 + 10 * (s - 1060) + j))"; done; fi
      for k in $ks; do
        for c in w02 w25; do printf '%s_s%s_k%03d_%s|%s|%s|%s|%s\n' "$p" "$s" "$k" "$c" "$p" "$s" "$k" "$c"; done
      done
    done
  done
}
mkdir -p "$O"
dev=""
[ -n "${BRPC_V56_SEEDS:-}${BRPC_V56_IDS:-}${BRPC_V56_OUT:-}" ] && dev=" DEVELOPMENT seeds $SEEDS ids ${IDS:-study} out $O"
echo "START $(date) commit $(git rev-parse HEAD) dirty $(git status --porcelain -- calib | grep -c .) runs $(jobs | grep -c .) parts $PARTS workers $WORKERS$dev" >> "$LOG"
jobs | xargs -P "$WORKERS" -I{} /bin/bash "$SELF" --one {}
missing=0
for n in $(jobs | cut -d'|' -f1); do
  [ -s "$O/$n.json" ] || { echo "MISSING $n" >> "$LOG"; missing=1; }
done
echo "ALLDONE $(date)" >> "$LOG"
exit $missing
