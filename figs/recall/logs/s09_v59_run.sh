#!/bin/bash
# v5.9 calibration audit of the 1-D recall prior (eps, W) = (0.45, 0.25) (specification docs/notes/v59_spec.md, binding; design in
# consultation 16 of the consultation log in docs/notes; workdoc "v5.9 calibration audit").  An audit: no method selection, veto,
# threshold search or recalibration.  No new screen code: the 1-D screen already records the central 90 % filtered theta interval
# of every query (streams[].steps), which calib/recall/summarize_v59.py reads.
# 1-D only (calib/recall/quick_theta_screen.py): the eight settings of v5.2 (figs/recall/logs/s02_v52.jobs with the options of
# s02_v44_run.sh, as in s06_v56_run.sh / s08_v58_run.sh: cov-len:4, s2 floor, 1024 particles, both phases, --borrow_horizon 6
# --borrow_full, --steps --priors distance all flat --by_n --v44) with --horizon 6 (not 3: interval records of n = 1..6):
#   H P H_nr10 P_nr10 H_nr18w P_nr18w H_stairs80 P_stairs80
# each in two configurations that differ only in tf.wflat of the tuned file (summarize_v56.check_tuned), both eps 0.45:
#   w02  the method's tuned file figs/recall/s02/v4o/tuned_v4o.json (W = 0.02)   --borrow flat original
#   w25  figs/recall/s06/tuned_v56_wflat0.25.json (W = 0.25)                    --borrow flat original
# Stream seeds 1100 1101 1102: 8 x 3 x 2 = 48 runs.
#   BRPC_V59_WORKERS  parallel runs, default 5
#   BRPC_V59_PARTS    default "H P H_nr10 P_nr10 H_nr18w P_nr18w H_stairs80 P_stairs80" (any of them)
#   development only (smoke; "DEVELOPMENT" in the START line; both or none): BRPC_V59_SEEDS (stream seeds instead of
#   1100-1102, never those), BRPC_V59_OUT (output folder, never the study folder or inside it; the log is then
#   <folder>/s09_v59_run.log)
# Run (detached, resumes after a reboot; job.sh saves these variables):
#   bash tools/mac/job.sh start v59 -- bash figs/recall/logs/s09_v59_run.sh
# Output in $O (default figs/recall/s09/v5.9): <setting>_s<seed>_<w02|w25>.json, each written only when its run ends with rc 0,
# and its text; a run whose JSON exists is skipped, so rerunning resumes.  Log: START (date, commit, changed files under calib,
# counts), DONE <run> rc=<code> <date>, MISSING <run>, then ALLDONE; exit code 1 if a JSON of the asked parts is missing.  Stop
# it with "job.sh stop v59".
# Summary, when all 48 are there: python -m calib.recall.summarize_v59
# Internal: "s09_v59_run.sh --one <name>|<part>|<seed>|<configuration>" runs one job (the xargs workers).
cd "$(dirname "$0")/../../.." || exit 1
export OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 NUMEXPR_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 CUDA_VISIBLE_DEVICES=""
SELF=figs/recall/logs/s09_v59_run.sh
STUDY=figs/recall/s09/v5.9
ONED_PARTS="H P H_nr10 P_nr10 H_nr18w P_nr18w H_stairs80 P_stairs80"
LONG_FIRST="H P H_stairs80 P_stairs80 H_nr18w P_nr18w H_nr10 P_nr10"     # the order of the jobs (the longest first)
PARTS=${BRPC_V59_PARTS:-$ONED_PARTS}
SEEDS=${BRPC_V59_SEEDS:-1100 1101 1102}
WORKERS=${BRPC_V59_WORKERS:-5}
O=${BRPC_V59_OUT:-$STUDY}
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
lower() { printf '%s' "$1" | tr '[:upper:]' '[:lower:]'; }
in_study() {   # folder $1 is the study folder or inside it: canonical paths compared without case (the volume may ignore case,
               # and a part that does not exist yet keeps the case it is written in), and, when the study folder exists, $1 and
               # each of its existing ancestors against it by identity (-ef)
  local p q
  p=$(canon "$1"); q=$(canon "$STUDY")
  case "$(lower "$p")/" in "$(lower "$q")/"*) return 0 ;; esac
  if [ -d "$STUDY" ]; then
    while :; do
      [ -e "$p" ] && [ "$p" -ef "$STUDY" ] && return 0
      [ "$p" = / ] && break
      p=${p%/*}; p=${p:-/}
    done
  fi
  return 1
}
nset=0; for v in BRPC_V59_SEEDS BRPC_V59_OUT; do eval "[ -n \"\${$v:-}\" ]" && nset=$((nset + 1)); done
if [ "${1:-}" != "--one" ] && [ $nset -ne 0 ]; then
  if [ $nset -ne 2 ]; then echo "s09_v59_run.sh: a development run needs BRPC_V59_SEEDS and BRPC_V59_OUT together. Nothing started." >&2; exit 1; fi
  for s in $SEEDS; do     # 1100-1102 however written (01101 is 1101 to the screen)
    case "$s" in ''|*[!0-9]*) ;; *) [ $((10#$s)) -ge 1100 ] && [ $((10#$s)) -le 1102 ] && { echo "s09_v59_run.sh: development runs may not use the study seeds ($s). Nothing started." >&2; exit 1; } ;; esac
  done
  if in_study "$O"; then echo "s09_v59_run.sh: development runs may not write to the study folder or inside it ($O). Nothing started." >&2; exit 1; fi
fi
if [ -n "${BRPC_V59_OUT:-}" ]; then LOG=$O/s09_v59_run.log; else LOG=figs/recall/logs/s09_v59_run.log; fi
TUNED25=figs/recall/s06/tuned_v56_wflat0.25.json
OC="--kappa cov-len:4 --s2 floor --borrow_horizon 6 --borrow_full --particles 1024 --horizon 6 --steps --priors distance all flat --by_n --v44"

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
    w02) echo "--borrow flat original" ;;
    w25) echo "--tuned $TUNED25 --borrow flat original" ;;
    *) return 1 ;;
  esac
}

if [ "${1:-}" = --one ]; then         # one job: name|part|seed|configuration
  IFS='|' read -r n p s c <<< "$2"
  [ -s "$O/$n.json" ] && exit 0
  .venv/Scripts/python -m calib.recall.quick_theta_screen --seeds "$s" $(oned "$p") $OC $(config "$c") \
    --json "$O/$n.json.part" > "$O/$n.txt" 2>&1
  rc=$?
  if [ $rc -eq 0 ] && [ -s "$O/$n.json.part" ]; then mv -f "$O/$n.json.part" "$O/$n.json"; else rm -f "$O/$n.json.part"; fi
  echo "DONE $n rc=$rc $(date)" >> "$LOG"
  exit 0
fi

if ! err=$(.venv/Scripts/python -c "from calib.recall.summarize_v59 import precheck; precheck()" 2>&1 >/dev/null); then
  echo "$err" >&2
  echo "s09_v59_run.sh: the precheck failed ($TUNED25 is not the method's tuned file with tf.wflat = 0.25 only, or the rules flat original do not parse to original, flat). Nothing started." >&2
  exit 1
fi
for p in $PARTS; do
  oned "$p" > /dev/null || { echo "s09_v59_run.sh: no part $p ($ONED_PARTS). Nothing started." >&2; exit 1; }
done
for s in $SEEDS; do
  case "$s" in ''|*[!0-9]*) echo "s09_v59_run.sh: seed $s is not a number. Nothing started." >&2; exit 1 ;; esac
done
jobs() {    # name|part|seed|configuration, the longest settings first
  local p q s c
  for p in $LONG_FIRST; do
    for q in $PARTS; do
      [ "$q" = "$p" ] || continue
      for s in $SEEDS; do
        for c in w02 w25; do echo "${p}_s${s}_${c}|$p|$s|$c"; done
      done
      break
    done
  done
}
mkdir -p "$O"
dev=""
[ $nset -ne 0 ] && dev=" DEVELOPMENT seeds $SEEDS out $O"
echo "START $(date) commit $(git rev-parse HEAD) dirty $(git status --porcelain -- calib | grep -c .) runs $(jobs | grep -c .) parts $PARTS workers $WORKERS$dev" >> "$LOG"
jobs | xargs -P "$WORKERS" -I{} /bin/bash "$SELF" --one {}
missing=0
for n in $(jobs | cut -d'|' -f1); do
  [ -s "$O/$n.json" ] || { echo "MISSING $n" >> "$LOG"; missing=1; }
done
echo "ALLDONE $(date)" >> "$LOG"
exit $missing
