@echo off
cd /d C:\Users\qin79\Desktop\Online_Bayesian_Experiment\BRPC
set OMP_NUM_THREADS=1
set MKL_NUM_THREADS=1
set OPENBLAS_NUM_THREADS=1
set NUMEXPR_NUM_THREADS=1
set CUDA_VISIBLE_DEVICES=
set SEEDS=30 31 32 33 34 35 36 37 38 39
set LOG=figs\recall\logs\s02_v42f10.log
set OUT=figs\recall\s02\v4.2\full10
echo START %date% %time% >> %LOG%
for %%C in (H Hk Hg P Pk Pg) do (
  .venv\Scripts\python -m calib.run_recall_multiregime --profile p42%%C --seeds %SEEDS% --workers 6 --out_dir %OUT%\%%C >> %LOG% 2>&1
  echo DONE p42%%C >> %LOG%
)
echo ALLDONE >> %LOG%
