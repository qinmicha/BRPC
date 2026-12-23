#!/bin/bash
# v5.18 stage 1, FactoryDES-1: the emulator of the coarse factory and the blind numerical gate (specification docs/notes/v518_spec.md, binding;
# consultations 26, 36 and 37 of the consultation log in docs/notes; workdoc "v5.18 FactoryDES-1, stage 1").  Exploratory: calib/ stays
# frozen, all code is in tools/factory_des/ (factory.py, designs.py, emulator.py, gate.py, run_v518.py) and imports nothing of calib/ or
# tools/recall_*.  Stage 2 is written only if the gate passes.
# Six parts, one after the other; a part starts only when every JSON of the one before is there:
#   train    40 jobs   2,000 designs x 4 coarse runs, seed 3500
#   emulator  1 job    the network, seed 3501: emulator.npz, hashed (sha256 in emulator.json) before any gate run exists
#   coarse   10 jobs   the gate's 100 designs x 30 coarse runs, seed 3502
#   noise     1 job    sigma^2 of stage 2 from these runs, frozen before any fine run exists
#   fine     10 jobs   the fine runs of the same designs with the same arrivals
#   gate      1 job    the decision and the tables: gate.md (read this one), gate.json
# The study starts only from committed code: tools/factory_des, the specification and this launcher equal to HEAD (it sits in a gitignored
# folder: git add -f; .DS_Store files do not count).  run_v518 checks that at the launch and at every job, and every job compares its code,
# design, seeds and the versions of Python, numpy and torch with the folder's manifest, so an edit or an update during the study stops the jobs
# that have not started.
#   BRPC_V518_WORKERS  parallel jobs, default 6 (about 0.1 GB of memory each)
#   development only ("DEVELOPMENT" in the START line; both together): BRPC_V518_SEEDS, three different seeds from 9100 on (training runs, network,
#   gate runs), and BRPC_V518_OUT, a folder outside figs/recall/s18 (the log is then <folder>/s18_v518_gate.log).  A development run
#   simulates as the study does but writes the numbers of an ARTIFICIAL factory: it tests the machinery and the time, never the gate.
# Run (detached, resumes after a reboot; job.sh saves these variables):
#   bash tools/mac/job.sh start v518 -- bash figs/recall/logs/s18_v518_gate.sh
# Output in figs/recall/s18/gate: manifest.json (seeds, design, code digests, versions, jobs; a later launch with others is refused), one <job>.json
# per job, written only at its end, and its text; a job whose JSON exists is skipped, so rerunning resumes.  Log: START (date, commit, uncommitted
# files, workers), PART <part>, DONE <job> rc=<code> <date>, MISSING <job>, then ALLDONE; exit code 1 if a JSON is missing (the later parts do
# not start).  The log never holds a result.  Stop it with "job.sh stop v518".
# Internal: "s18_v518_gate.sh --one <job>" runs one job (the xargs workers).
cd "$(dirname "$0")/../../.." || exit 1
export OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 NUMEXPR_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 CUDA_VISIBLE_DEVICES="" PYTHONDONTWRITEBYTECODE=1
SELF=figs/recall/logs/s18_v518_gate.sh
CODE="tools/factory_des docs/notes/v518_spec.md $SELF"
PY=".venv/Scripts/python -m tools.factory_des.run_v518"
WORKERS=${BRPC_V518_WORKERS:-6}
O=${BRPC_V518_OUT:-figs/recall/s18/gate}
stop() { echo "s18_v518_gate.sh: $* Nothing started." >&2; exit 1; }
nset=0; for v in BRPC_V518_SEEDS BRPC_V518_OUT; do eval "[ -n \"\${$v:-}\" ]" && nset=$((nset + 1)); done
[ $nset -eq 1 ] && stop "a development run needs BRPC_V518_SEEDS and BRPC_V518_OUT together."
if [ $nset -eq 0 ]; then KIND=--study; LOG=figs/recall/logs/s18_v518_gate.log; else KIND=""; LOG=$O/s18_v518_gate.log; fi

if [ "${1:-}" = --one ]; then         # one job
  [ -s "$O/$2.json" ] && exit 0
  $PY run "$2" --out "$O" $KIND > "$O/$2.txt" 2>&1
  echo "DONE $2 rc=$? $(date)" >> "$LOG"
  exit 0
fi

case "$WORKERS" in ''|*[!0-9]*|0) stop "BRPC_V518_WORKERS $WORKERS is not a number >= 1." ;; esac
if [ $nset -eq 0 ]; then MAN=--study; else MAN="--seeds $BRPC_V518_SEEDS"; fi
# seeds, folder, committed code, the specification's constants and the manifest: written once, checked on every later launch
if ! err=$($PY manifest --out "$O" $MAN 2>&1 >/dev/null); then
  echo "$err" >&2
  stop "the seeds, the folder, the committed code, the precheck or the manifest was refused (words above)."
fi
dev=""
[ $nset -ne 0 ] && dev=" DEVELOPMENT seeds $BRPC_V518_SEEDS out $O"
DIRTY=$(git status --porcelain --no-renames --untracked-files=all -- $CODE | grep -Evc '/\.DS_Store"?$')
echo "START $(date) commit $(git rev-parse HEAD) dirty $DIRTY workers $WORKERS$dev" >> "$LOG"
for part in train emulator coarse noise fine gate; do
  JOBS=$($PY jobs $part --out "$O" 2>/dev/null)
  [ -n "$JOBS" ] || { echo "MISSING the jobs of $part" >> "$LOG"; echo "ALLDONE $(date)" >> "$LOG"; exit 1; }
  echo "PART $part $(echo "$JOBS" | grep -c .) jobs $(date)" >> "$LOG"
  echo "$JOBS" | xargs -P "$WORKERS" -I{} /bin/bash "$SELF" --one {}
  missing=0
  for n in $JOBS; do
    [ -s "$O/$n.json" ] || { echo "MISSING $n" >> "$LOG"; missing=1; }
  done
  [ $missing -eq 0 ] || { echo "ALLDONE $(date)" >> "$LOG"; exit 1; }
done
echo "ALLDONE $(date)" >> "$LOG"
