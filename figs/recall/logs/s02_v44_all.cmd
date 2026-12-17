@echo off
rem v4.4 screen: every batch in order, seeds 1020-1022. Safe to rerun: finished JSONs are skipped; does nothing if finished or already running.
cd /d C:\Users\qin79\Desktop\Online_Bayesian_Experiment\BRPC
set LNK=%APPDATA%\Microsoft\Windows\Start Menu\Programs\Startup\BRPC_v44_resume.lnk
findstr /c:"ALLBATCHES" figs\recall\logs\s02_v44_all.log >nul 2>&1
if not errorlevel 1 (
  if exist "%LNK%" del "%LNK%"
  exit /b 0
)
powershell -NoProfile -Command "if (Get-CimInstance Win32_Process -Filter \"Name='bash.exe'\" | Where-Object { $_.CommandLine -like '*s02_v44_run.sh*' }) { exit 1 } else { exit 0 }"
if errorlevel 1 exit /b 0
echo START %DATE% %TIME% >> figs\recall\logs\s02_v44_all.log
for %%B in (batch1 batch2_noise batch2_noncyclic batch2_cycle) do "C:\Program Files\Git\bin\bash.exe" -l figs/recall/logs/s02_v44_run.sh %%B
echo ALLBATCHES %DATE% %TIME% >> figs\recall\logs\s02_v44_all.log
if exist "%LNK%" del "%LNK%"
