#!/bin/bash
# Fast end-to-end check of the macOS setup (about 3 minutes on a 4-core Linux container; an M1 Pro should be faster).
#     bash tools/mac/smoke.sh          (after bash tools/mac/setup_env.sh)
# Prints PASS / FAIL per step (INFO lines never fail); exit status 1 if a step failed.  Writes nothing in the repository
# but a temporary jobs file and two job folders, removed at exit; outputs go to a temporary folder (SMOKE_KEEP=1 keeps
# the folders and the step logs for a look).
#  1. .venv/Scripts/python (the shim) runs;
#  2. py_compile of calib/recall/*.py and calib/run_recall_multiregime.py;
#  3. the fast checks: pytest calib/recall/test_quick_theta_screen.py test_theta_fuse.py test_theta_fuse_pf.py
#     test_tf_report.py test_screen_v44.py test_theta_gate_v42.py (without test_defaults), and
#     python -m calib.recall.test_dim_screen --quick.  Left out: the slow ones (test_recall_v4, _v41a, _v42f, _v4o,
#     test_alpha_rules_v43: 1 to 2.5 minutes each) and the checks against digests pinned on the Windows machine
#     (test_recall_v41g, test_theta_gate_v42::test_defaults, parts of _v42f and _v43): floating-point bit patterns
#     differ across CPUs and math libraries; on Linux x86 they fail even with the pinned numpy / scipy / torch / pandas.
#     None of these needs a data file outside the repository.  So none of the 7 known failures of the full
#     pytest calib/recall on the M1 Pro (94 passed, 7 failed) can fail this script (step 4 runs one as INFO only):
#     the 5 digest checks test_alpha_rules_v43::
#     test_pinned, test_recall_v41g::test_existing_unchanged / test_special_values / test_validation,
#     test_theta_gate_v42::test_defaults, and test_alpha_rules_v43::test_engine / test_formula (alpha >= checks that are
#     equalities when s_t^2 sits at its floor 0.2^2; there they miss by 1 ulp, s_t^2 = 0.04000000000000001: float bits,
#     not a regression);
#  4. INFO: are the generated streams bit-identical to the Windows ones (test_recall_v41g::test_existing_unchanged)?
#  5. ProcessPoolExecutor with spawn (the start method on macOS and Windows): workers import the full runner, and
#     _peak_rss_mb gives a plausible number of MB (ru_maxrss is in bytes on macOS, KB on Linux);
#  6. the launcher path: figs/recall/logs/s02_v44_run.sh unchanged, with a temporary jobs file (3 jobs: a line longer
#     than 255 bytes, one with its own --n_segments, one with [ ]), seed 1020, 32 particles, 8 segments, 2 workers,
#     output and log in the temporary folder.  On macOS the first run goes through the BSD xargs translation of
#     tools/mac/bin/xargs; checks the JSONs, rc=0 lines and that the long line arrived whole.  Then a rerun (xargs shim
#     in auto mode) must skip every finished JSON;
#  7. tools/mac/job.sh with --no-resume: a short job (status, EXIT rc=0, done marker, PATH with the xargs shim; resume
#     of a done job does nothing), a long job with a child process (on macOS under caffeinate: the runner pid itself,
#     or a "caffeinate -i -s ..." child of the runner as on macOS 14, with a power assertion naming the runner pid in
#     pmset -g assertions): stop kills the child and caffeinate, resume relaunches it, stop again; a job's V44_* /
#     BRPC_* / thread variables (spaces, quotes, $, *, a newline, non-ASCII) come back exactly on a resume under env -i
#     (launchd's empty environment after a reboot), and other values exported at resume do not leak in; a start with
#     other values is refused; status counts the rc=[1-9] lines.
# shellcheck disable=SC2329   # the functions below are called through step and trap
cd "$(dirname "$0")/../.." || exit 1
REPO=$(pwd -P)
PY=.venv/Scripts/python
TAG="smoke$$"
BATCH="mac_$TAG"
JOBS="figs/recall/logs/s02_v44_$BATCH.jobs"
TMP=$(mktemp -d "${TMPDIR:-/tmp}/brpc_smoke.XXXXXX") || exit 1
J() { bash "$REPO/tools/mac/job.sh" "$@"; }
cleanup() {
  rm -f "$JOBS"
  if [ "${SMOKE_KEEP:-0}" = 1 ]; then
    echo "SMOKE_KEEP=1: kept $TMP and figs/recall/logs/mac_jobs/${TAG}_*"
    return
  fi
  for n in "${TAG}_a" "${TAG}_b" "${TAG}_c"; do
    [ -d "figs/recall/logs/mac_jobs/$n" ] || continue
    J stop "$n" >/dev/null 2>&1
    rm -rf "figs/recall/logs/mac_jobs/$n"
  done
  rm -rf "$TMP"
}
trap cleanup EXIT
trap 'exit 130' INT TERM

NFAIL=0
STEP=0
step() {   # step "<description>" <command...>: runs it, output to a log; PASS / FAIL with the time taken
  local desc=$1 t0 rc
  shift
  STEP=$((STEP + 1))
  t0=$(date +%s)
  "$@" > "$TMP/step$STEP.log" 2>&1
  rc=$?
  if [ $rc = 0 ]; then
    printf 'PASS  %-74s %4ss\n' "$desc" $(( $(date +%s) - t0 ))
  else
    printf 'FAIL  %-74s %4ss (rc %s); last lines:\n' "$desc" $(( $(date +%s) - t0 )) $rc
    tail -n 25 "$TMP/step$STEP.log" | sed 's/^/      /'
    NFAIL=$((NFAIL + 1))
  fi
  return $rc
}
check() { [ "$@" ] || { echo "check failed: [ $* ]"; return 1; }; }

echo "smoke test of $REPO on $(uname -s) $(uname -m), $(date)"
export OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 NUMEXPR_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1

# ---------------------------------------------------------------------------------------------------- 1-2
step "python shim .venv/Scripts/python runs" "$PY" -c 'import sys, numpy, scipy, torch; print(sys.executable)' || {
  echo "run bash tools/mac/setup_env.sh first"; exit 1; }
step "py_compile calib/recall/*.py calib/run_recall_multiregime.py" \
  "$PY" -m py_compile calib/recall/*.py calib/run_recall_multiregime.py

# ---------------------------------------------------------------------------------------------------- 3-4
step "pytest: fast checks (quick screen, theta fuse, tf report, v4.4 screen, v4.2 gate)" \
  "$PY" -m pytest -q -p no:cacheprovider calib/recall/test_quick_theta_screen.py calib/recall/test_theta_fuse.py \
  calib/recall/test_theta_fuse_pf.py calib/recall/test_tf_report.py calib/recall/test_screen_v44.py \
  calib/recall/test_theta_gate_v42.py --deselect calib/recall/test_theta_gate_v42.py::test_defaults
step "python -m calib.recall.test_dim_screen --quick" "$PY" -m calib.recall.test_dim_screen --quick
if "$PY" -m pytest -q -p no:cacheprovider calib/recall/test_recall_v41g.py::test_existing_unchanged > "$TMP/info.log" 2>&1; then
  echo "INFO  streams are bit-identical to the digests pinned on the Windows machine"
else
  echo "INFO  streams differ from the Windows digests in the last bits (expected across CPUs / math libraries; compare"
  echo "      results across machines statistically, not bit for bit)"
fi

# ---------------------------------------------------------------------------------------------------- 5
step "spawn pool: workers import the runner, _peak_rss_mb plausible" "$PY" -c '
import multiprocessing as mp, sys
from concurrent.futures import ProcessPoolExecutor
import calib.run_recall_multiregime as R
with ProcessPoolExecutor(2, mp_context=mp.get_context("spawn")) as ex:
    rss = [f.result() for f in [ex.submit(R._peak_rss_mb) for _ in range(2)]]
print("default start method:", mp.get_start_method(), "| peak RSS of the workers (MB):", rss)
sys.exit(0 if all(5.0 < r < 4096.0 for r in rss) else 1)'

# ---------------------------------------------------------------------------------------------------- 6
LONG="--design H --kappa 4"
i=0
while [ $i -lt 25 ]; do LONG="$LONG --s2 floor"; i=$((i + 1)); done
{
  echo "# temporary jobs file of tools/mac/smoke.sh (deleted at exit)"
  echo "H__k4_long|$LONG"
  echo "H_stairs10__k4_floor|--design H --cfg trend=stairs --n_segments 10 --kappa 4 --s2 floor"
  echo "H_cyc__k4_floor|--design H --cfg cycle=[2,2,5] --kappa 4 --s2 floor"
} > "$JOBS"
if [ "$(uname -s)" = Darwin ]; then MODE1=${BRPC_XARGS_MODE:-bsd}; else MODE1=${BRPC_XARGS_MODE:-auto}; fi
OUT="$TMP/v44"
LOG="$TMP/v44.log"
launcher() {   # $1 = xargs shim mode
  V44_SEEDS=1020 V44_OUT="$OUT" V44_LOG="$LOG" V44_EXTRA="--particles 32" V44_NSEG=8 V44_P=2 BRPC_XARGS_MODE=$1 \
    PATH="$REPO/tools/mac/bin:$PATH" bash figs/recall/logs/s02_v44_run.sh "$BATCH"
}
check_run1() {
  launcher "$MODE1" || return 1
  cat "$LOG"
  for n in H__k4_long H_stairs10__k4_floor H_cyc__k4_floor; do
    check -s "$OUT/${n}__s1020.json" || return 1
  done
  check "$(grep -c ' rc=0 ' "$LOG")" = 3 && check "$(grep -c '^ALLDONE' "$LOG")" = 1 || return 1
  "$PY" - "$OUT" <<'EOF'
import json, sys
from pathlib import Path
out = Path(sys.argv[1])
argv = {n: json.loads((out / f"{n}__s1020.json").read_text(encoding="utf-8"))["argv"]
        for n in ("H__k4_long", "H_stairs10__k4_floor", "H_cyc__k4_floor")}
print({n: " ".join(map(str, a))[:160] for n, a in argv.items()})
assert argv["H__k4_long"].count("--s2") == 25, "the long job line was cut"
assert all(a.count("--n_segments") == 1 for a in argv.values())
assert argv["H_stairs10__k4_floor"][argv["H_stairs10__k4_floor"].index("--n_segments") + 1] == "10"
assert "cycle=[2,2,5]" in argv["H_cyc__k4_floor"]
EOF
}
check_rerun() {
  touch "$TMP/marker"
  sleep 1
  launcher auto || return 1
  cat "$LOG"
  check "$(grep -c '^DONE' "$LOG")" = 3 && check "$(grep -c '^ALLDONE' "$LOG")" = 2 || return 1
  check -z "$(find "$OUT" -name '*.json' -newer "$TMP/marker")"
}
step "launcher s02_v44_run.sh, 3 jobs (xargs shim mode $MODE1): JSONs, rc=0, long line whole" check_run1
step "launcher rerun (xargs shim mode auto): every finished JSON skipped" check_rerun

# ---------------------------------------------------------------------------------------------------- 7
wait_for() {   # wait_for <seconds> <test...>
  local n=$1 k=0
  shift
  while ! "$@"; do k=$((k + 1)); [ "$k" -gt $((n * 2)) ] && return 1; sleep 0.5; done
}
job_short() {
  local d="figs/recall/logs/mac_jobs/${TAG}_a"
  (unset VECLIB_MAXIMUM_THREADS          # the runner sets it to 1 when it is not set
   J start "${TAG}_a" --no-resume -- bash -c 'echo "xargs=$(command -v xargs) veclib=$VECLIB_MAXIMUM_THREADS"; sleep 2; echo smoke-ok'
  ) || return 1
  J status "${TAG}_a" || return 1
  wait_for 30 test -f "$d/done" || { echo "no done marker"; return 1; }
  cat "$d/log"
  grep -q 'smoke-ok' "$d/log" && grep -q '^\[job\.sh\] EXIT rc=0' "$d/log" || return 1
  grep -q "xargs=$REPO/tools/mac/bin/xargs veclib=1" "$d/log" || { echo "PATH or thread variables not set"; return 1; }
  J resume "${TAG}_a" | grep -q 'nothing to resume' || return 1
  check "$(grep -c '^\[job\.sh\] START' "$d/log")" = 1
}
caffeinate_of() {   # $1 = runner pid -> "self <pid>" (caffeinate is the runner pid and runs the job as its child),
  # "child <pid>" (macOS 14: caffeinate execs the job in its own pid and forks a "caffeinate -i -s ..." child that holds
  # the assertion on behalf of that pid), or nothing
  if ps -ww -o command= -p "$1" | grep -q '^caffeinate -i -s '; then echo "self $1"; return; fi
  ps -A -ww -o pid= -o ppid= -o command= | awk -v p="$1" '
    { pid = $1; pp = $2; sub(/^[ \t]*[0-9]+[ \t]+[0-9]+[ \t]+/, "") }
    pp == p && index($0, "caffeinate -i -s ") == 1 { print "child " pid; exit }'
}
caffeinate_alive() { ps -ww -o command= -p "$1" 2>/dev/null | grep -q '^caffeinate -i -s '; }   # not a zombie
job_stop() {
  local d="figs/recall/logs/mac_jobs/${TAG}_b" marker="7$$" pid caf
  # shellcheck disable=SC2009   # exact command line match, portable across BSD and GNU ps
  child_alive() { ps -A -o command= | grep -q "^sleep $marker\$"; }
  J start "${TAG}_b" --no-resume -- bash -c "sleep $marker & wait" || return 1
  wait_for 10 child_alive || { echo "the child did not start"; return 1; }
  pid=$(cat "$d/pid")
  echo "runner: $(ps -ww -o pid=,pgid=,command= -p "$pid")"
  caf=$(caffeinate_of "$pid")
  echo "caffeinate: ${caf:-none}"
  if [ "$(uname -s)" = Darwin ]; then
    [ -n "$caf" ] || { echo "not under caffeinate (neither the runner pid $pid nor a child of it)"; return 1; }
    # shellcheck disable=SC2016   # evaluated by wait_for
    wait_for 5 eval 'pmset -g assertions | grep -Eq "pid $pid([^0-9]|\$)"' \
      || { pmset -g assertions; echo "no power assertion for the runner pid $pid in pmset -g assertions"; return 1; }
    pmset -g assertions | grep -E "caffeinate|pid $pid([^0-9]|\$)"
    pmset -g assertions | grep -q caffeinate || { echo "no caffeinate power assertion in pmset -g assertions"; return 1; }
  fi
  J stop "${TAG}_b" || return 1
  wait_for 10 eval '! child_alive' || { echo "the child survived stop"; return 1; }
  if [ -n "$caf" ]; then
    wait_for 10 eval "! caffeinate_alive ${caf#* }" || { echo "caffeinate ($caf) survived stop"; return 1; }
  fi
  J status "${TAG}_b" | grep -q 'not-running' || return 1
  J resume "${TAG}_b" || return 1
  wait_for 10 child_alive || { echo "resume did not relaunch"; return 1; }
  J stop "${TAG}_b" || return 1
  wait_for 10 eval '! child_alive' || { echo "the child survived the second stop"; return 1; }
  cat "$d/log"
  check "$(grep -c '^\[job\.sh\] START' "$d/log")" = 2 && check "$(grep -c '^\[job\.sh\] STOPPED' "$d/log")" = 2
}
job_env() {
  local d="figs/recall/logs/mac_jobs/${TAG}_c" seeds='1020 1021' nl=$'x\ny' extra want fmt show
  extra="--cfg 'a b' \$HOME \"q\" * \`x\` $(printf '\303\274')"
  fmt='S=<%s>\nE=<%s>\nN=<%s>\nO=<%s>\nX=<%s>\n'
  # shellcheck disable=SC2016   # expanded by the job
  show='printf "'"$fmt"'" "$V44_SEEDS" "$V44_EXTRA" "$BRPC_SMOKE_NL" "$OMP_NUM_THREADS" "${V44_STRAY-unset}"; sleep 2; exit 3'
  # shellcheck disable=SC2059   # fmt is the format
  want=$(printf "$fmt" "$seeds" "$extra" "$nl" 3 unset)
  V44_SEEDS=$seeds V44_EXTRA=$extra BRPC_SMOKE_NL=$nl OMP_NUM_THREADS=3 \
    bash "$REPO/tools/mac/job.sh" start "${TAG}_c" --no-resume -- bash -c "$show" || return 1
  wait_for 20 grep -q '^\[job\.sh\] EXIT rc=3' "$d/log" || { echo "the first run did not end"; return 1; }
  env -i HOME="$HOME" PATH=/usr/bin:/bin V44_SEEDS=999 V44_STRAY=leak /bin/bash "$REPO/tools/mac/job.sh" resume "${TAG}_c" \
    || return 1
  # shellcheck disable=SC2016   # evaluated by wait_for
  wait_for 20 eval '[ "$(grep -c "^\[job\.sh\] EXIT rc=3" "$d/log")" = 2 ]' || { echo "the resumed run did not end"; return 1; }
  cat "$d/env" "$d/log"
  check "$(sed -n '/^S=</,/^X=</p' "$d/log")" = "$want"$'\n'"$want" || { echo "variables differ after the resume"; return 1; }
  V44_SEEDS=1 bash "$REPO/tools/mac/job.sh" start "${TAG}_c" --no-resume -- bash -c "$show" 2>&1 \
    | grep -q 'exists with another command, folder or environment' || { echo "a start with other values was not refused"; return 1; }
  J status "${TAG}_c" | grep -q '^errors   2 line' || { echo "status does not count the rc=3 lines"; return 1; }
}
step "job.sh: short job, status, EXIT rc=0, done marker; resume of a done job does nothing" job_short
step "job.sh: stop kills the job and its child; resume relaunches; stop again" job_stop
step "job.sh: V44_* / BRPC_* / thread variables come back exactly on a resume under env -i" job_env

echo
if [ $NFAIL = 0 ]; then echo "ALL PASS"; exit 0; fi
echo "$NFAIL step(s) FAILED (step logs: $TMP/step<k>.log, removed at exit unless SMOKE_KEEP=1)"
exit 1
