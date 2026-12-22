#!/bin/bash
# v5.13 matched-history retrieval audit on the real mode-1 rows (specification docs/notes/v513_spec.md, binding; consultations 24 and
# 25 of the consultation log in docs/notes; workdoc "v5.13 and v5.14 exploratory retrieval studies").  Exploratory: every row was
# seen before; nothing is adopted; calib/ stays frozen (tag recall-v5.12-frozen), all code is in tools/recall_explore/.
# One run = one redraw (python -m tools.recall_explore.run v513 --seed S --redraw J --study): every query of 5-30 min against the exact
# and each adjacent level's history, b = 4, 10, 20, one window or seven, the near-repeats, for flat, eps 0.20, 0.45 and the schedule
# with the evidence of each (the summary composes the v5.8 veto).
# Seeds 2300 2301 2302, redraws 0-9: 30 runs.
# The study starts only from committed code: calib, tools/recall_explore and both launchers equal to HEAD (the launchers sit in a
# gitignored folder: git add -f); every run checks it again, so an edit there during the study stops the runs that have not started.
#   BRPC_V513_WORKERS  parallel runs, default 5
#   development only (smoke; "DEVELOPMENT" in the START line): BRPC_V513_SEEDS (never a study seed of v5.13 or
#   v5.14: 2300-2302, 2400-2499) and BRPC_V513_OUT (output folder, never the study folder or inside it; the log is then
#   <folder>/s13_v513_run.log), both or none; with them optionally BRPC_V513_REDRAWS (redraws per seed, default 10)
# Run (detached, resumes after a reboot; job.sh saves these variables):
#   bash tools/mac/job.sh start v513 -- bash figs/recall/logs/s13_v513_run.sh
# Output in $O (default figs/recall/s13/v5.13): manifest.json (design, code and data digests, runs; a later launch with other code or
# design is refused), s<seed>_r<redraw>.json, each written only at the end of its run, and its text; a run whose JSON exists is
# skipped, so rerunning resumes.  Log: START (date, commit, uncommitted files, counts), DONE
# <run> rc=<code> <date>, MISSING <run>, then ALLDONE; exit code 1 if a JSON is missing.  Stop it with "job.sh stop v513".
# Summary, when all 30 are there: python -m tools.recall_explore.summarize_v513
# Internal: "s13_v513_run.sh --one <name>|<seed>|<redraw>" runs one job (the xargs workers).
cd "$(dirname "$0")/../../.." || exit 1
export OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 NUMEXPR_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 CUDA_VISIBLE_DEVICES="" PYTHONDONTWRITEBYTECODE=1
SELF=figs/recall/logs/s13_v513_run.sh
STUDY=figs/recall/s13/v5.13
SEEDS=${BRPC_V513_SEEDS:-2300 2301 2302}
REDRAWS=${BRPC_V513_REDRAWS:-10}
WORKERS=${BRPC_V513_WORKERS:-5}
O=${BRPC_V513_OUT:-$STUDY}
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
nset=0; for v in BRPC_V513_SEEDS BRPC_V513_OUT; do eval "[ -n \"\${$v:-}\" ]" && nset=$((nset + 1)); done
if [ -n "${BRPC_V513_REDRAWS:-}" ] && [ $nset -eq 0 ]; then echo "s13_v513_run.sh: BRPC_V513_REDRAWS is for development runs only (with BRPC_V513_SEEDS and BRPC_V513_OUT). Nothing started." >&2; exit 1; fi
case "$REDRAWS" in ''|*[!0-9]*|0) echo "s13_v513_run.sh: BRPC_V513_REDRAWS $REDRAWS is not a number >= 1. Nothing started." >&2; exit 1 ;; esac
for s in $SEEDS; do
  case "$s" in ''|*[!0-9]*) echo "s13_v513_run.sh: seed $s is not a number. Nothing started." >&2; exit 1 ;; esac
done
if [ "${1:-}" != "--one" ] && [ $nset -ne 0 ]; then
  if [ $nset -ne 2 ]; then echo "s13_v513_run.sh: a development run needs BRPC_V513_SEEDS and BRPC_V513_OUT together. Nothing started." >&2; exit 1; fi
  for s in $SEEDS; do     # the seeds of both studies however written (02300 is 2300 to the runner)
    s=$((10#$s))
    if { [ "$s" -ge 2300 ] && [ "$s" -le 2302 ]; } || { [ "$s" -ge 2400 ] && [ "$s" -le 2499 ]; }; then
      echo "s13_v513_run.sh: development runs may not use the study seeds of v5.13 (2300-2302) or v5.14 (2400-2499) ($s). Nothing started." >&2; exit 1
    fi
  done
  if in_study "$O"; then echo "s13_v513_run.sh: development runs may not write to the study folder or inside it ($O). Nothing started." >&2; exit 1; fi
fi
if [ -n "${BRPC_V513_OUT:-}" ]; then LOG=$O/s13_v513_run.log; else LOG=figs/recall/logs/s13_v513_run.log; fi
if [ $nset -eq 0 ]; then KIND=--study; else KIND=""; fi

if [ "${1:-}" = --one ]; then         # one job: name|seed|redraw
  IFS='|' read -r n s j <<< "$2"
  [ -s "$O/$n.json" ] && exit 0
  .venv/Scripts/python -m tools.recall_explore.run v513 --seed "$s" --redraw "$j" $KIND --json "$O/$n.json" > "$O/$n.txt" 2>&1
  echo "DONE $n rc=$? $(date)" >> "$LOG"
  exit 0
fi

case "$WORKERS" in ''|*[!0-9]*|0) echo "s13_v513_run.sh: BRPC_V513_WORKERS $WORKERS is not a number >= 1. Nothing started." >&2; exit 1 ;; esac
jobs() {    # name|seed|redraw
  local s j
  for ((j = 0; j < 10#$REDRAWS; j++)); do
    for s in $SEEDS; do printf 's%d_r%02d|%d|%d\n' $((10#$s)) "$j" $((10#$s)) "$j"; done
  done
}
if [ $nset -eq 0 ]; then MAN=--study; else MAN="--redraws $((10#$REDRAWS)) --seeds"; for s in $SEEDS; do MAN="$MAN $((10#$s))"; done; fi
CODE="calib tools/recall_explore figs/recall/logs/s13_v513_run.sh figs/recall/logs/s14_v514_run.sh"
if [ $nset -eq 0 ]; then     # the study runs only from committed code (s12's rule); ls-files: an unadded launcher is ignored, not listed
  dirty=$(git status --porcelain --untracked-files=all -- $CODE 2>/dev/null | grep -c .)
  if [ "$dirty" -gt 0 ] || ! git ls-files --error-unmatch $CODE > /dev/null 2>&1; then
    echo "s13_v513_run.sh: the study runs only from committed code: calib, tools/recall_explore and both launchers must equal HEAD ($dirty changed or new files; git status --porcelain -- $CODE; the launchers need git add -f). Nothing started." >&2
    exit 1
  fi
fi
# the precheck and the manifest: written once, checked on every later launch (another design, code or data: refused)
if ! err=$(.venv/Scripts/python -m tools.recall_explore.run manifest v513 --out "$O" $MAN 2>&1 >/dev/null); then
  echo "$err" >&2
  echo "s13_v513_run.sh: the precheck or the manifest failed (v5.8's configuration, the specification's numbers, or $O holds the manifest of other runs or other code). Nothing started." >&2
  exit 1
fi
mkdir -p "$O"
dev=""
[ $nset -ne 0 ] && dev=" DEVELOPMENT seeds $SEEDS redraws $REDRAWS out $O"
echo "START $(date) commit $(git rev-parse HEAD) dirty $(git status --porcelain --untracked-files=all -- $CODE | grep -c .) runs $(jobs | grep -c .) workers $WORKERS$dev" >> "$LOG"
jobs | xargs -P "$WORKERS" -I{} /bin/bash "$SELF" --one {}
missing=0
for n in $(jobs | cut -d'|' -f1); do
  [ -s "$O/$n.json" ] || { echo "MISSING $n" >> "$LOG"; missing=1; }
done
echo "ALLDONE $(date)" >> "$LOG"
exit $missing
