# Plant Simulation runs: 3,600 rows

This folder runs a fixed list of 3,600 input settings through the model `DBCsystem_v3.spp` and writes the NetRevenue of each.
Everything is decided already; there is nothing to choose or fill in.

## Set up (once)

1. A Windows PC with Siemens Plant Simulation (the earlier data were driven with version 24.4) and a licence that lets other
   programs control it.
2. Python 3.8 or newer from python.org (tick "Add python.exe to PATH") and its package pywin32: `py -3 -m pip install pywin32`.
   If the package is missing, RUN.bat prints the exact command for your PC.
3. Copy this whole folder to the PC and put `DBCsystem_v3.spp` into it: the same copy, unchanged, that produced the earlier data.
4. Open the model once by hand to see that it loads without questions, and close it without saving.
5. Switch off sleep mode for the time of the run.

## Run

**How to type a command:** open the folder in the Explorer, click into its address bar, type `cmd`, press Enter; then type the
command in the black window. Windows may warn "Windows protected your PC" when RUN.bat is double-clicked, because the folder came
from another computer. If you have it directly from us: "More info", then "Run anyway"; or type the command instead.

1. **Trial first:** type `RUN.bat --limit 5`. It repeats 12 earlier runs with a known result (the first of them twice), then does
   5 new rows and shows the time the rest will take. Please send us `outputs\panels.meta.json` now, and wait for our OK.
2. **All rows:** double-click RUN.bat. It repeats the 12 checks and goes on after the 5 rows, one line per run with the time left.
   Plant Simulation stays invisible.

**Success** looks like this: `Verification passed` near the start, and at the end `FINISHED: all 3600 rows are done.`

- Leave the files in `outputs` as they are until the end: every start checks that the finished rows are unchanged.
- Stop with Ctrl+C at any time; nothing is lost if the PC restarts. Start RUN.bat again and it goes on where it was. If the window
  was closed instead, first end a leftover "Plant Simulation" in the Task Manager.
- A run that fails twice is left out, never filled in. If rows are missing at the end, start RUN.bat once more.
- If a message asks you to end a Plant Simulation in the Task Manager: the one without a window, not one you opened yourself.
- If Plant Simulation is not found, the message shows the name to use: `RUN.bat --prog_id <name>`.
- A model file in another place: `RUN.bat --model "D:\folder\DBCsystem_v3.spp"`.

**Time:** not known in advance. At 5 seconds a run it is about 5 hours, at 30 seconds about 30 hours.

## If a check fails

If it says `VERIFICATION FAILED`, `SIMULATION TIME CHECK FAILED`, `INPUTS CANNOT BE READ BACK` or `RANDOM NUMBER SETTINGS CHANGED`,
it has stopped to keep wrong numbers out; finished rows are safe. Please do not adjust the model. Send back
`panels.meta.json` and `run_log.txt` from `outputs`, and tell us, as far as known: which copy of the model file this is; how the
earlier data were produced (by a Python script, or inside Plant Simulation); how many replications one value stands for; which
random number seed or variant was used.

## Send back at the end

From the folder `outputs`, as they are: `panels.csv` (the results), `panels.meta.json` (model file fingerprint, versions, checks)
and `run_log.txt`. The file `lock` there is not needed.

Please do not open and save `panels.csv` in Excel (it changes numbers); look at a copy. The results are reserved for one planned
evaluation, so please do not use them for anything else before that.

`make_design.py` and `test_generate.py` are not needed on the PC.
