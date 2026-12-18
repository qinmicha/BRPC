#!/bin/bash
# Night chain (2026-12-17): x dimension 10 / 20, then the v4.5 borrow rules in the 1-D screen, then on PlantSim.
# Each step is repeated (at most 6 passes) until every job of its list has a JSON: the launchers skip finished jobs, so a
# pass that was interrupted is simply continued by the next one.  Log: figs/recall/logs/s02_v45_night.log.
cd "$(dirname "$0")/../../.." || exit 1
L=figs/recall/logs/s02_v45_night.log
missing_dimx() { n=0; while IFS='|' read -r j _; do [ -s "figs/recall/s02/v4.4dimx/$j.json" ] || n=$((n+1)); done < figs/recall/s02/v4.4dimx/jobs.txt; echo $n; }
missing_borrow() { n=0; for c in H P H_nr10 P_nr10 H_nr18w P_nr18w; do for s in 1020 1021 1022; do [ -s "figs/recall/s02/v4.5/borrow/${c}__covlen4_floor__s$s.json" ] || n=$((n+1)); done; done; echo $n; }
missing_real() { [ -f figs/recall/s02/v4.5/real/jobs.txt ] || { echo 99; return; }; n=0; while IFS='|' read -r j _; do [ -s "figs/recall/s02/v4.5/real/$j.json" ] || n=$((n+1)); done < figs/recall/s02/v4.5/real/jobs.txt; echo $n; }
step() { # name, missing-function, command...
  name=$1; miss=$2; shift 2
  for pass in 1 2 3 4 5 6; do
    echo "STEP $name pass $pass $(date)" >> $L
    "$@" >> $L 2>&1
    m=$($miss); echo "STEP $name pass $pass missing $m $(date)" >> $L
    [ "$m" = 0 ] && return 0
    sleep 20
  done
  return 1
}
echo "NIGHT START $(date)" >> $L
step dimx missing_dimx bash figs/recall/logs/s02_v44dimx_run.sh
step borrow missing_borrow env V44_JOBS=figs/recall/logs/s02_v45_borrow.jobs V44_OUT=figs/recall/s02/v4.5/borrow V44_LOG=figs/recall/logs/s02_v45_borrow.log V44_P=5 bash figs/recall/logs/s02_v44_run.sh borrow
if [ "$(missing_dimx)" = 0 ]; then
  bash "$APPLY_V45" >> $L 2>&1
  step real missing_real bash figs/recall/logs/s02_v45_real_run.sh
else
  echo "real skipped: dimx incomplete" >> $L
fi
echo "NIGHT DONE $(date)" >> $L
