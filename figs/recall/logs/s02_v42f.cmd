@echo off
cd /d C:\Users\qin79\Desktop\Online_Bayesian_Experiment\BRPC
set OMP_NUM_THREADS=1
set MKL_NUM_THREADS=1
set OPENBLAS_NUM_THREADS=1
set NUMEXPR_NUM_THREADS=1
set CUDA_VISIBLE_DEVICES=
echo START %date% %time% >> figs\recall\logs\s02_v42f.log
.venv\Scripts\python -m calib.run_recall_multiregime --profile p42H --seeds 10 11 12 --workers 6 >> figs\recall\logs\s02_v42f.log 2>&1
echo DONE p42H %date% %time% >> figs\recall\logs\s02_v42f.log
.venv\Scripts\python -m calib.run_recall_multiregime --profile p42Hk --seeds 10 11 12 --workers 6 >> figs\recall\logs\s02_v42f.log 2>&1
echo DONE p42Hk %date% %time% >> figs\recall\logs\s02_v42f.log
.venv\Scripts\python -m calib.run_recall_multiregime --profile p42Hg --seeds 10 11 12 --workers 6 >> figs\recall\logs\s02_v42f.log 2>&1
echo DONE p42Hg %date% %time% >> figs\recall\logs\s02_v42f.log
.venv\Scripts\python -m calib.run_recall_multiregime --profile p42P --seeds 10 11 12 --workers 6 >> figs\recall\logs\s02_v42f.log 2>&1
echo DONE p42P %date% %time% >> figs\recall\logs\s02_v42f.log
.venv\Scripts\python -m calib.run_recall_multiregime --profile p42Pk --seeds 10 11 12 --workers 6 >> figs\recall\logs\s02_v42f.log 2>&1
echo DONE p42Pk %date% %time% >> figs\recall\logs\s02_v42f.log
.venv\Scripts\python -m calib.run_recall_multiregime --profile p42Pg --seeds 10 11 12 --workers 6 >> figs\recall\logs\s02_v42f.log 2>&1
echo DONE p42Pg %date% %time% >> figs\recall\logs\s02_v42f.log
echo ALLDONE >> figs\recall\logs\s02_v42f.log
