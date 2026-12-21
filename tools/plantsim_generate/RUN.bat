@echo off
rem Runs run_plantsim.py beside this file; options are passed on, e.g.  RUN.bat --limit 5
py -3 -c "import sys" >nul 2>nul
if errorlevel 1 goto python
py -3 "%~dp0run_plantsim.py" %*
goto end
:python
python -c "import sys" >nul 2>nul
if errorlevel 1 goto none
python "%~dp0run_plantsim.py" %*
goto end
:none
echo Python was not found on this PC. Please see "Set up", step 2, in README.md, then start RUN.bat again.
:end
pause
