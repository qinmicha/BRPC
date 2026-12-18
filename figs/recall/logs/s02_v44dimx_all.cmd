@echo off
rem v4.4 dim screen: x dimension 10 and 20. Safe to rerun: finished JSONs are skipped; does nothing if finished or already running.
cd /d C:\Users\qin79\Desktop\Online_Bayesian_Experiment\BRPC
set LNK=%APPDATA%\Microsoft\Windows\Start Menu\Programs\Startup\BRPC_v44dimx_resume.lnk
findstr /c:"ALLBATCHES" figs\recall\logs\s02_v44dimx_all.log >nul 2>&1
if not errorlevel 1 (
  if exist "%LNK%" del "%LNK%"
  exit /b 0
)
powershell -NoProfile -Command "if (Get-CimInstance Win32_Process -Filter \"Name='bash.exe'\" | Where-Object { $_.CommandLine -like '*v44dimx_run*' }) { exit 1 } else { exit 0 }"
if errorlevel 1 exit /b 0
echo START %DATE% %TIME% >> figs\recall\logs\s02_v44dimx_all.log
"C:\Program Files\Git\bin\bash.exe" -l figs/recall/logs/s02_v44dimx_run.sh
echo ALLBATCHES %DATE% %TIME% >> figs\recall\logs\s02_v44dimx_all.log
if exist "%LNK%" del "%LNK%"
