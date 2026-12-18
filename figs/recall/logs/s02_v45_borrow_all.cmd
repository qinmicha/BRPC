@echo off
rem v4.5 borrow rules, 1-D screen (6 conditions x seeds 1020-1022). Safe to rerun: finished JSONs are skipped.
cd /d C:\Users\qin79\Desktop\Online_Bayesian_Experiment\BRPC
set V44_JOBS=figs/recall/logs/s02_v45_borrow.jobs
set V44_OUT=figs/recall/s02/v4.5/borrow
set V44_LOG=figs/recall/logs/s02_v45_borrow.log
if "%V44_P%"=="" set V44_P=4
"C:\Program Files\Git\bin\bash.exe" -l figs/recall/logs/s02_v44_run.sh borrow
