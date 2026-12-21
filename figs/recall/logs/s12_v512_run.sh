#!/bin/bash
# v5.12 joint PlantSim evaluation of the emulator correction and the veto on the fresh panels (specification
# docs/notes/v512_spec.md, design in consultation 22 of the consultation log in docs/notes; workdoc "v5.12").  It refuses to run
# the study until the delivered panels data/plantsim_v512/panels.csv exist and verify against their frozen manifest
# (python -m calib.recall.panels_v512 freeze, once, on delivery; then verify --study, here, before anything starts).
# Runs (calib/recall/dim_screen.py --row_split v512 --panels <file>; the stream seed picks the panel):
#   arms      R4 R20  plant1-replay, 4 / 20 rows per batch, real responses
#             P4 P20  plant1 (the monotone stream; P20 cross-fitted: 9 batches of 20 per level), real responses
#             E4 E20  plant1-replay, 4 / 20 rows, SYNTHETIC RESPONSE (--response emu: the emulator-response controls)
#   versions  --emu_corr V0 V15 V20 V25 V30 Vall --emu_corr_form v57 (v5.7's estimator; V0 = no correction)
#   panels    stream seeds 1090 1091 1092 (one panel each), split ids K = 500 + 10 (seed - 1090) + j, j = 0..9
#   rules     v5.8's configuration: --tuned figs/recall/s06/tuned_v56_wflat0.25.json --borrow flat original wflat:0.02
#             mix:log:0 sgate:8 pmix:1 (fixed retrieval = original (eps 0.45, W 0.25); the veto composed by the summary from
#             the same run, so its evidence is recomputed under each correction; flat and W 0.02 the matched references)
#   settings  of v5.3: --s2 floor --particles 1024 --M_query 1024 --mc_scale auto --horizon 6 --sources flat --calib
# Jobs: 6 arms x 3 panels x 10 splits x 6 versions = 1080 (derived from the lists below; "--count" prints the derivation
# and the count without running anything or needing the data).
# The study also needs a clean tree under calib (no changed or new file: git status --porcelain -- calib) and the frozen code:
# verify --study runs panels_v512.frozen_check (the manifest's tag recall-v5.12-frozen and commit; code and emulator artifacts
# equal to the tag's; a later data commit is allowed).  The START line records the tag and its commit.
#   BRPC_V512_WORKERS   parallel runs, default 4
#   BRPC_V512_ARMS      default "R4 R20 P4 P20 E4 E20"
#   BRPC_V512_VERSIONS  default "V0 V15 V20 V25 V30 Vall"
#   development only (all four together, "DEVELOPMENT" in the START line): BRPC_V512_SEEDS (stream seeds instead of
#   1090-1092, never those), BRPC_V512_IDS (the split ids of every seed, never one of 500-529), BRPC_V512_OUT (output folder,
#   never the study folder, the delivered folder or inside them; the log is then <folder>/s12_v512_run.log), BRPC_V512_PANELS
#   (development panels, e.g. from "python -m calib.recall.panels_v512 generate", verified --development; never the delivered
#   file or its folder)
# Run (detached, resumes after a reboot; job.sh saves these variables):
#   bash tools/mac/job.sh start v512 -- bash figs/recall/logs/s12_v512_run.sh
# Output in $O (default figs/recall/s12/v5.12): <arm>_s<seed>_k<K, three digits>_<version>.json (written atomically at the end
# of a run) and its text; a run whose JSON exists is skipped, so rerunning resumes.  Log (default
# figs/recall/logs/s12_v512_run.log): START (date, commit, changed files under calib, panels and their sha256, counts), DONE
# <run> rc=<code> <date>, MISSING <run>, then ALLDONE; exit code 1 if a JSON of the asked arms and versions is missing.
# Summary, when all 1080 are there: python -m calib.recall.summarize_v512
# Internal: "s12_v512_run.sh --one <name>|<arm>|<seed>|<K>|<version>" runs one job (the xargs workers).
cd "$(dirname "$0")/../../.." || exit 1
export OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 NUMEXPR_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 CUDA_VISIBLE_DEVICES=""
SELF=figs/recall/logs/s12_v512_run.sh
STUDY=figs/recall/s12/v5.12
DELIVERED=data/plantsim_v512/panels.csv
FROZEN_TAG=recall-v5.12-frozen      # = calib.recall.panels_v512.FROZEN_TAG (the tag of the frozen code)
ARMS=${BRPC_V512_ARMS:-R4 R20 P4 P20 E4 E20}
VERSIONS=${BRPC_V512_VERSIONS:-V0 V15 V20 V25 V30 Vall}
SEEDS=${BRPC_V512_SEEDS:-1090 1091 1092}
IDS=${BRPC_V512_IDS:-}
PANELS=${BRPC_V512_PANELS:-$DELIVERED}
WORKERS=${BRPC_V512_WORKERS:-4}
O=${BRPC_V512_OUT:-$STUDY}
if [ -n "${BRPC_V512_OUT:-}" ]; then LOG=$O/s12_v512_run.log; else LOG=figs/recall/logs/s12_v512_run.log; fi
canon() {   # the physical absolute path of $1 (from the repository root; it need not exist): ".", ".." and "//" resolved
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
arm() {     # the stream, rows per batch and response of an arm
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
words() { echo $#; }
ids_of() {  # the split ids of a seed (decimal): the development ids, or the study's K = 500 + 10 (seed - 1090) + j
  local s=$((10#$1)) j ks=""
  if [ -n "$IDS" ]; then for j in $IDS; do ks="$ks $((10#$j))"; done; else for j in 0 1 2 3 4 5 6 7 8 9; do ks="$ks $((500 + 10 * (s - 1090) + j))"; done; fi
  echo $ks
}
jobs() {    # name|arm|seed|K|version (seeds and split ids as decimal numbers)
  local a s k v
  for a in $ARMS; do
    for s in $SEEDS; do
      s=$((10#$s))
      for k in $(ids_of "$s"); do
        for v in $VERSIONS; do printf '%s_s%s_k%03d_%s|%s|%s|%s|%s\n' "$a" "$s" "$k" "$v" "$a" "$s" "$k" "$v"; done
      done
    done
  done
}

if [ "${1:-}" = --one ]; then         # one job: name|arm|seed|K|version
  IFS='|' read -r n a s k v <<< "$2"
  [ -s "$O/$n.json" ] && exit 0
  .venv/Scripts/python -m calib.recall.dim_screen $(arm "$a") --row_split v512 --panels "$PANELS" --split_id "$k" --seeds "$s" \
    --emu_corr "$v" --emu_corr_form v57 --s2 floor --particles 1024 --M_query 1024 --mc_scale auto --horizon 6 --sources flat \
    --calib --tuned figs/recall/s06/tuned_v56_wflat0.25.json --borrow flat original wflat:0.02 mix:log:0 sgate:8 pmix:1 \
    --json "$O/$n.json" > "$O/$n.txt" 2>&1
  echo "DONE $n rc=$? $(date)" >> "$LOG"
  exit 0
fi

for x in $ARMS; do
  arm "$x" > /dev/null || { echo "s12_v512_run.sh: no arm $x (R4 R20 P4 P20 E4 E20). Nothing started." >&2; exit 1; }
done
for x in $VERSIONS; do
  case "$x" in V0|V15|V20|V25|V30|Vall) ;; *) echo "s12_v512_run.sh: no version $x (V0 V15 V20 V25 V30 Vall). Nothing started." >&2; exit 1 ;; esac
done
for s in $SEEDS $IDS; do
  case "$s" in ''|*[!0-9]*) echo "s12_v512_run.sh: seed or split id $s is not a number. Nothing started." >&2; exit 1 ;; esac
done
if [ "${1:-}" = --count ]; then
  nk=0; for s in $SEEDS; do nk=$((nk + $(words $(ids_of "$s")))); done
  echo "s12_v512_run.sh: $(jobs | grep -c .) jobs = $(words $ARMS) arms x $nk (panel, split) pairs ($(words $SEEDS) panels) x $(words $VERSIONS) versions"
  exit 0
fi

nset=0; for v in BRPC_V512_SEEDS BRPC_V512_IDS BRPC_V512_OUT BRPC_V512_PANELS; do eval "[ -n \"\${$v:-}\" ]" && nset=$((nset + 1)); done
if [ $nset -ne 0 ]; then
  if [ $nset -ne 4 ]; then echo "s12_v512_run.sh: a development run needs BRPC_V512_SEEDS, BRPC_V512_IDS, BRPC_V512_OUT and BRPC_V512_PANELS together. Nothing started." >&2; exit 1; fi
  for s in $SEEDS; do     # 1090-1092 however written (01091 is 1091 to the screens)
    [ $((10#$s)) -ge 1090 ] && [ $((10#$s)) -le 1092 ] && { echo "s12_v512_run.sh: development runs may not use the study seeds ($s). Nothing started." >&2; exit 1; }
  done
  for k in $IDS; do       # the study's split ids 500-529 however written
    [ $((10#$k)) -ge 500 ] && [ $((10#$k)) -le 529 ] && { echo "s12_v512_run.sh: development runs may not use the study split ids 500-529 ($k). Nothing started." >&2; exit 1; }
  done
  case "$(canon "$O")/" in "$(canon "$STUDY")/"*) echo "s12_v512_run.sh: development runs may not write to the study folder or inside it ($O). Nothing started." >&2; exit 1 ;; esac
  case "$(canon "$O")/" in "$(canon "$(dirname "$DELIVERED")")/"*) echo "s12_v512_run.sh: development runs may not write to the delivered folder or inside it ($O). Nothing started." >&2; exit 1 ;; esac
  case "$(canon "$PANELS")/" in "$(canon "$(dirname "$DELIVERED")")/"*) echo "s12_v512_run.sh: development runs may not read the delivered panels or their folder ($PANELS). Nothing started." >&2; exit 1 ;; esac
  KIND=--development
else
  if [ ! -s "$DELIVERED" ] || [ ! -s "${DELIVERED%.csv}.manifest.json" ]; then
    echo "s12_v512_run.sh: the delivered panels $DELIVERED and their manifest ${DELIVERED%.csv}.manifest.json are not here: the study runs only on the delivered, manifest-verified file (on delivery: python -m calib.recall.panels_v512 freeze). Nothing started." >&2
    exit 1
  fi
  dirty=$(git status --porcelain -- calib 2>/dev/null | grep -c .)
  if [ "$dirty" -gt 0 ]; then
    echo "s12_v512_run.sh: the study runs only from committed code: $dirty changed or new files under calib (git status --porcelain -- calib). Nothing started." >&2
    exit 1
  fi
  KIND=--study
fi
if ! err=$(.venv/Scripts/python -c "import sys; from calib.recall.summarize_v512 import precheck; from calib.recall.panels_v512 import main; precheck(); sys.exit(main(['verify', sys.argv[1], sys.argv[2]]))" "$PANELS" "$KIND" 2>&1 >/dev/null); then
  echo "$err" >&2
  echo "s12_v512_run.sh: the precheck failed (the panels $PANELS do not verify against their manifest as ${KIND#--} panels, the study's code or emulator artifacts differ from the frozen tag $FROZEN_TAG, or the code lacks the v5.12 rows, the v57 form or v5.8's configuration). Nothing started." >&2
  exit 1
fi
case "$WORKERS" in ''|*[!0-9]*) WORKERS=x ;; esac
[ "$WORKERS" != x ] && [ $((10#$WORKERS)) -ge 1 ] || { echo "s12_v512_run.sh: BRPC_V512_WORKERS ${BRPC_V512_WORKERS:-} is not a positive number. Nothing started." >&2; exit 1; }
WORKERS=$((10#$WORKERS))
mkdir -p "$O"
dev=""
[ $nset -ne 0 ] && dev=" DEVELOPMENT seeds $SEEDS ids $IDS out $O"
[ $nset -eq 0 ] && dev=" frozen $FROZEN_TAG $(git rev-parse "$FROZEN_TAG^{commit}" 2>/dev/null)"
sha=$(shasum -a 256 "$PANELS" | cut -c1-64)
echo "START $(date) commit $(git rev-parse HEAD 2>/dev/null) dirty $(git status --porcelain -- calib 2>/dev/null | grep -c .) panels $PANELS sha256 $sha runs $(jobs | grep -c .) arms $ARMS versions $VERSIONS seeds $SEEDS workers $WORKERS$dev" >> "$LOG"
echo "s12_v512_run.sh: $(jobs | grep -c .) jobs (arms $ARMS; seeds $SEEDS; versions $VERSIONS)"
jobs | xargs -P "$WORKERS" -I{} /bin/bash "$SELF" --one {}
missing=0
for n in $(jobs | cut -d'|' -f1); do
  [ -s "$O/$n.json" ] || { echo "MISSING $n" >> "$LOG"; missing=1; }
done
echo "ALLDONE $(date)" >> "$LOG"
exit $missing
