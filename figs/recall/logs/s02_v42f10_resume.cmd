@echo off
rem Resume the v4.2 full 10-seed runs after a restart. Safe to run at any time: does nothing if the runs are finished or already running.
cd /d C:\Users\qin79\Desktop\Online_Bayesian_Experiment\BRPC
set LNK=%APPDATA%\Microsoft\Windows\Start Menu\Programs\Startup\BRPC_v42f10_resume.lnk
findstr /c:"ALLDONE" figs\recall\logs\s02_v42f10.log >nul 2>&1
if not errorlevel 1 (
  if exist "%LNK%" del "%LNK%"
  exit /b 0
)
powershell -NoProfile -Command "if (Get-CimInstance Win32_Process -Filter \"Name='python.exe'\" | Where-Object { $_.CommandLine -like '*run_recall_multiregime*p4*' }) { exit 1 } else { exit 0 }"
if errorlevel 1 exit /b 0
echo ==== RESUME %DATE% %TIME% >> figs\recall\logs\s02_v42f10.log
call figs\recall\logs\s02_v42f10.cmd
if exist "%LNK%" del "%LNK%"
