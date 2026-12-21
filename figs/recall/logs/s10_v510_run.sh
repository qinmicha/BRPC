#!/bin/bash
# v5.10 explanatory audit of the 1-D filter's over-coverage and one-sided misses (specification docs/notes/v510_spec.md, binding;
# design in consultation 18 of the consultation log in docs/notes; workdoc "v5.10 explanatory audit").  Explanatory only: no winner
# selection, global narrowing or boundary correction.  No new screen code: every arm is options the 1-D screen already has.
# 1-D only (calib/recall/quick_theta_screen.py): the eight settings of v5.9 (oned() of s09_v59_run.sh, the options of s09: 1024
# particles, both phases, --borrow_horizon 6 --borrow_full --horizon 6 --steps --priors distance all flat --by_n --v44) with the
# W = 0.25 tuned file and --borrow flat original (eps 0.45):
#   H P H_nr10 P_nr10 H_nr18w P_nr18w H_stairs80 P_stairs80
# each in five arms (arm()):
#   l1k4    --lam 1 --kappa cov-len:4 --s2 floor      the v5.9 configuration (discrepant simulator, tempering, floor)
#   l1k0    --lam 1 --kappa cov-len:0 --s2 floor      no tempering
#   l0k4    --lam 0 --kappa cov-len:4 --s2 floor      correct simulator
#   l0k0    --lam 0 --kappa cov-len:0 --s2 floor      correct simulator, no tempering
#   l1k4nf  --lam 1 --kappa cov-len:4 --s2 nofloor    the v5.9 configuration without the s2 floor
# Stream seeds 1110 1111 1112: 8 x 3 x 5 = 120 runs.
#   BRPC_V510_WORKERS  parallel runs, default 5
#   BRPC_V510_PARTS    default "H P H_nr10 P_nr10 H_nr18w P_nr18w H_stairs80 P_stairs80" (any of them)
#   development only (smoke; "DEVELOPMENT" in the START line; both or none): BRPC_V510_SEEDS (stream seeds instead of
#   1110-1112, never those), BRPC_V510_OUT (output folder, never the study folder or inside it; the log is then
#   <folder>/s10_v510_run.log)
# Run (detached, resumes after a reboot; job.sh saves these variables):
#   bash tools/mac/job.sh start v510 -- bash figs/recall/logs/s10_v510_run.sh
# Output in $O (default figs/recall/s10/v5.10): <setting>_s<seed>_<arm>.json, each written only when its run ends with rc 0, and
# its text; a run whose JSON exists is skipped, so rerunning resumes.  Log: START (date, commit, changed files under calib,
# counts), DONE <run> rc=<code> <date>, MISSING <run>, then ALLDONE; exit code 1 if a JSON of the asked parts is missing.  Stop
# it with "job.sh stop v510".
# Summary, when all 120 are there: python -m calib.recall.summarize_v510
# Internal: "s10_v510_run.sh --one <name>|<part>|<seed>|<arm>" runs one job (the xargs workers).
cd "$(dirname "$0")/../../.." || exit 1
export OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 NUMEXPR_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 CUDA_VISIBLE_DEVICES=""
SELF=figs/recall/logs/s10_v510_run.sh
STUDY=figs/recall/s10/v5.10
ONED_PARTS="H P H_nr10 P_nr10 H_nr18w P_nr18w H_stairs80 P_stairs80"
LONG_FIRST="H P H_stairs80 P_stairs80 H_nr18w P_nr18w H_nr10 P_nr10"     # the order of the jobs (the longest first)
ARMS="l1k4 l1k0 l0k4 l0k0 l1k4nf"
PARTS=${BRPC_V510_PARTS:-$ONED_PARTS}
SEEDS=${BRPC_V510_SEEDS:-1110 1111 1112}
WORKERS=${BRPC_V510_WORKERS:-5}
O=${BRPC_V510_OUT:-$STUDY}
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
nset=0; for v in BRPC_V510_SEEDS BRPC_V510_OUT; do eval "[ -n \"\${$v:-}\" ]" && nset=$((nset + 1)); done
if [ "${1:-}" != "--one" ] && [ $nset -ne 0 ]; then
  if [ $nset -ne 2 ]; then echo "s10_v510_run.sh: a development run needs BRPC_V510_SEEDS and BRPC_V510_OUT together. Nothing started." >&2; exit 1; fi
  for s in $SEEDS; do     # 1110-1112 however written (01111 is 1111 to the screen)
    case "$s" in ''|*[!0-9]*) ;; *) [ $((10#$s)) -ge 1110 ] && [ $((10#$s)) -le 1112 ] && { echo "s10_v510_run.sh: development runs may not use the study seeds ($s). Nothing started." >&2; exit 1; } ;; esac
  done
  if in_study "$O"; then echo "s10_v510_run.sh: development runs may not write to the study folder or inside it ($O). Nothing started." >&2; exit 1; fi
fi
if [ -n "${BRPC_V510_OUT:-}" ]; then LOG=$O/s10_v510_run.log; else LOG=figs/recall/logs/s10_v510_run.log; fi
TUNED25=figs/recall/s06/tuned_v56_wflat0.25.json
OC="--borrow_horizon 6 --borrow_full --particles 1024 --horizon 6 --steps --priors distance all flat --by_n --v44 --tuned $TUNED25 --borrow flat original"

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
arm() {     # the options of an arm: discrepancy (lam), tempering (kappa), likelihood scale (s2)
  case "$1" in
    l1k4) echo "--lam 1 --kappa cov-len:4 --s2 floor" ;;
    l1k0) echo "--lam 1 --kappa cov-len:0 --s2 floor" ;;
    l0k4) echo "--lam 0 --kappa cov-len:4 --s2 floor" ;;
    l0k0) echo "--lam 0 --kappa cov-len:0 --s2 floor" ;;
    l1k4nf) echo "--lam 1 --kappa cov-len:4 --s2 nofloor" ;;
    *) return 1 ;;
  esac
}

if [ "${1:-}" = --one ]; then         # one job: name|part|seed|arm
  IFS='|' read -r n p s a <<< "$2"
  [ -s "$O/$n.json" ] && exit 0
  .venv/Scripts/python -m calib.recall.quick_theta_screen --seeds "$s" $(oned "$p") $(arm "$a") $OC \
    --json "$O/$n.json.part" > "$O/$n.txt" 2>&1
  rc=$?
  if [ $rc -eq 0 ] && [ -s "$O/$n.json.part" ]; then mv -f "$O/$n.json.part" "$O/$n.json"; else rm -f "$O/$n.json.part"; fi
  echo "DONE $n rc=$rc $(date)" >> "$LOG"
  exit 0
fi

if ! err=$(.venv/Scripts/python -c "from calib.recall.summarize_v510 import precheck; precheck()" 2>&1 >/dev/null); then
  echo "$err" >&2
  echo "s10_v510_run.sh: the precheck failed ($TUNED25 is not the method's tuned file with tf.wflat = 0.25 only, the rules flat original do not parse to original, flat, or the screen does not take an arm's lam, kappa or s2). Nothing started." >&2
  exit 1
fi
for p in $PARTS; do
  oned "$p" > /dev/null || { echo "s10_v510_run.sh: no part $p ($ONED_PARTS). Nothing started." >&2; exit 1; }
done
for s in $SEEDS; do
  case "$s" in ''|*[!0-9]*) echo "s10_v510_run.sh: seed $s is not a number. Nothing started." >&2; exit 1 ;; esac
done
case "$WORKERS" in ''|*[!0-9]*|0) echo "s10_v510_run.sh: BRPC_V510_WORKERS $WORKERS is not a number >= 1. Nothing started." >&2; exit 1 ;; esac
jobs() {    # name|part|seed|arm, the longest settings first
  local p q s a
  for p in $LONG_FIRST; do
    for q in $PARTS; do
      [ "$q" = "$p" ] || continue
      for s in $SEEDS; do
        for a in $ARMS; do echo "${p}_s${s}_${a}|$p|$s|$a"; done
      done
      break
    done
  done
}
mkdir -p "$O"
dev=""
[ $nset -ne 0 ] && dev=" DEVELOPMENT seeds $SEEDS out $O"
echo "START $(date) commit $(git rev-parse HEAD) dirty $(git status --porcelain -- calib | grep -c .) runs $(jobs | grep -c .) parts $PARTS arms $ARMS workers $WORKERS$dev" >> "$LOG"
jobs | xargs -P "$WORKERS" -I{} /bin/bash "$SELF" --one {}
missing=0
for n in $(jobs | cut -d'|' -f1); do
  [ -s "$O/$n.json" ] || { echo "MISSING $n" >> "$LOG"; missing=1; }
done
echo "ALLDONE $(date)" >> "$LOG"
exit $missing
