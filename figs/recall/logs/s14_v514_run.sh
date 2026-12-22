#!/bin/bash
# v5.14 the unchanged v5.8 veto on a PlantSim-like synthetic (specification docs/notes/v514_spec.md, binding; consultation 25 of the
# consultation log in docs/notes; workdoc "v5.13 and v5.14 exploratory retrieval studies").  Exploratory, SYNTHETIC RESPONSES of our own
# emulator: nothing here validates the method on the physical system; calib/ stays frozen (tag recall-v5.12-frozen), all code is in
# tools/recall_explore/.
# One run = one seed (python -m tools.recall_explore.run v514 --seed S --study): midpoints 12.5 17.5 22.5 min x gaps 1 2 3 5 min x b 4 10
# 20 x both orders, streams A(12) B(12) A'(6) and controls A(12) A'(6), n = 1..6, without and with the diagnostic discrepancy, for
# flat, (0.45, 0.25) with its evidence (the summary composes the v5.8 veto) and (0.45, 0.02).
# Seeds 2400-2499: 100 runs.
# The study starts only from committed code: calib, tools/recall_explore and both launchers equal to HEAD (the launchers sit in a
# gitignored folder: git add -f); every run checks it again, so an edit there during the study stops the runs that have not started.
#   BRPC_V514_WORKERS  parallel runs, default 5
#   development only (smoke; "DEVELOPMENT" in the START line; both or none): BRPC_V514_SEEDS (never a study seed of
#   v5.13 or v5.14: 2300-2302, 2400-2499), BRPC_V514_OUT (output folder, never the study folder or inside it; the log is then
#   <folder>/s14_v514_run.log)
# Run (detached, resumes after a reboot; job.sh saves these variables):
#   bash tools/mac/job.sh start v514 -- bash figs/recall/logs/s14_v514_run.sh
# Output in $O (default figs/recall/s14/v5.14): manifest.json (design, code and data digests, runs; a later launch with other code or
# design is refused), s<seed>.json, each written only at the end of its run, and its text; a run whose JSON exists is skipped, so
# rerunning resumes.  Log: START (date, commit, uncommitted files, counts), DONE <run>
# rc=<code> <date>, MISSING <run>, then ALLDONE; exit code 1 if a JSON is missing.  Stop it with "job.sh stop v514".
# Summary, when all 100 are there: python -m tools.recall_explore.summarize_v514
# Internal: "s14_v514_run.sh --one <name>|<seed>" runs one job (the xargs workers).
cd "$(dirname "$0")/../../.." || exit 1
export OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 NUMEXPR_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 CUDA_VISIBLE_DEVICES="" PYTHONDONTWRITEBYTECODE=1
SELF=figs/recall/logs/s14_v514_run.sh
STUDY=figs/recall/s14/v5.14
SEEDS=${BRPC_V514_SEEDS:-$(seq -s ' ' 2400 2499)}
WORKERS=${BRPC_V514_WORKERS:-5}
O=${BRPC_V514_OUT:-$STUDY}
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
nset=0; for v in BRPC_V514_SEEDS BRPC_V514_OUT; do eval "[ -n \"\${$v:-}\" ]" && nset=$((nset + 1)); done
for s in $SEEDS; do
  case "$s" in ''|*[!0-9]*) echo "s14_v514_run.sh: seed $s is not a number. Nothing started." >&2; exit 1 ;; esac
done
if [ "${1:-}" != "--one" ] && [ $nset -ne 0 ]; then
  if [ $nset -ne 2 ]; then echo "s14_v514_run.sh: a development run needs BRPC_V514_SEEDS and BRPC_V514_OUT together. Nothing started." >&2; exit 1; fi
  for s in $SEEDS; do     # the seeds of both studies however written (02300 is 2300 to the runner)
    s=$((10#$s))
    if { [ "$s" -ge 2300 ] && [ "$s" -le 2302 ]; } || { [ "$s" -ge 2400 ] && [ "$s" -le 2499 ]; }; then
      echo "s14_v514_run.sh: development runs may not use the study seeds of v5.13 (2300-2302) or v5.14 (2400-2499) ($s). Nothing started." >&2; exit 1
    fi
  done
  if in_study "$O"; then echo "s14_v514_run.sh: development runs may not write to the study folder or inside it ($O). Nothing started." >&2; exit 1; fi
fi
if [ -n "${BRPC_V514_OUT:-}" ]; then LOG=$O/s14_v514_run.log; else LOG=figs/recall/logs/s14_v514_run.log; fi
if [ $nset -eq 0 ]; then KIND=--study; else KIND=""; fi

if [ "${1:-}" = --one ]; then         # one job: name|seed
  IFS='|' read -r n s <<< "$2"
  [ -s "$O/$n.json" ] && exit 0
  .venv/Scripts/python -m tools.recall_explore.run v514 --seed "$s" $KIND --json "$O/$n.json" > "$O/$n.txt" 2>&1
  echo "DONE $n rc=$? $(date)" >> "$LOG"
  exit 0
fi

case "$WORKERS" in ''|*[!0-9]*|0) echo "s14_v514_run.sh: BRPC_V514_WORKERS $WORKERS is not a number >= 1. Nothing started." >&2; exit 1 ;; esac
jobs() {    # name|seed
  local s
  for s in $SEEDS; do printf 's%d|%d\n' $((10#$s)) $((10#$s)); done
}
if [ $nset -eq 0 ]; then MAN=--study; else MAN="--seeds"; for s in $SEEDS; do MAN="$MAN $((10#$s))"; done; fi
CODE="calib tools/recall_explore figs/recall/logs/s13_v513_run.sh figs/recall/logs/s14_v514_run.sh"
if [ $nset -eq 0 ]; then     # the study runs only from committed code (s12's rule); ls-files: an unadded launcher is ignored, not listed
  dirty=$(git status --porcelain --untracked-files=all -- $CODE 2>/dev/null | grep -c .)
  if [ "$dirty" -gt 0 ] || ! git ls-files --error-unmatch $CODE > /dev/null 2>&1; then
    echo "s14_v514_run.sh: the study runs only from committed code: calib, tools/recall_explore and both launchers must equal HEAD ($dirty changed or new files; git status --porcelain -- $CODE; the launchers need git add -f). Nothing started." >&2
    exit 1
  fi
fi
# the precheck and the manifest: written once, checked on every later launch (another design, code or data: refused)
if ! err=$(.venv/Scripts/python -m tools.recall_explore.run manifest v514 --out "$O" $MAN 2>&1 >/dev/null); then
  echo "$err" >&2
  echo "s14_v514_run.sh: the precheck or the manifest failed (v5.8's configuration, the specification's numbers, or $O holds the manifest of other runs or other code). Nothing started." >&2
  exit 1
fi
mkdir -p "$O"
dev=""
[ $nset -ne 0 ] && dev=" DEVELOPMENT seeds $SEEDS out $O"
echo "START $(date) commit $(git rev-parse HEAD) dirty $(git status --porcelain --untracked-files=all -- $CODE | grep -c .) runs $(jobs | grep -c .) workers $WORKERS$dev" >> "$LOG"
jobs | xargs -P "$WORKERS" -I{} /bin/bash "$SELF" --one {}
missing=0
for n in $(jobs | cut -d'|' -f1); do
  [ -s "$O/$n.json" ] || { echo "MISSING $n" >> "$LOG"; missing=1; }
done
echo "ALLDONE $(date)" >> "$LOG"
exit $missing
