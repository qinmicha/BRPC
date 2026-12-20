# Running the recall experiments on an Apple Silicon Mac

The launchers in `figs/recall/logs/` and `calib.run_recall_multiregime` run unchanged on macOS (arm64). `tools/mac/`:
`setup_env.sh` (conda env, shims), `bin/xargs` (GNU options on BSD `xargs`), `job.sh` (detached runs that keep going
with the screen off and resume after a reboot), `nosleep.sh` (lid closed). No experiment code changes.

Tested on: M1 Pro, 8 cores (6 performance + 2 efficiency), 16 GB, macOS 14.6.1, conda `~/anaconda3` (osx-arm64), env
`BRPC`: Python 3.11.18, numpy 2.4.6, scipy 1.17.1, torch 2.15.0 (conda-forge, cpu_generic), gpytorch 1.15.2. numpy
uses OpenBLAS 0.3.34 (OpenMP), not Accelerate.

## 1. Where the repository goes

Not inside `~/Desktop`, `~/Documents` or `~/Downloads`. macOS privacy protection (TCC) stops LaunchAgents and
background shells from reading those folders, so auto-resume fails with "Operation not permitted". With iCloud
"Desktop & Documents" on, iCloud would also upload thousands of output files. The path must be ASCII only (no Chinese
or accented folder names): `job.sh` recognises a running job by its path in `ps` output, which macOS escapes
otherwise; `setup_env.sh` and `job.sh` refuse such a path.

Move the existing clone out of the Desktop (first `bash tools/mac/job.sh list`; `stop` any running job). The
`grep` must print nothing (no file lost on the way):

```bash
mkdir -p ~/Projects/Online_Bayesian_Experiment
mv ~/Desktop/Online_Bayesian_Experiment/BRPC ~/Projects/Online_Bayesian_Experiment/
cd ~/Projects/Online_Bayesian_Experiment/BRPC && git status --short | grep '^ D'
bash tools/mac/setup_env.sh --shims-only
```

The conda env, the shims (they hold the env's path) and the launchers (they `cd` relative to themselves) do not care
where the repository is. The editable install (`pip install -e .`) does: `--shims-only` sees it points to the old
folder, redoes `pip install --no-deps -e .` (needs the network) and checks that `calib` resolves to the new folder. It
also lists resume agents that still point to the old folder, with the fix for each.

## 2. Conda (arm64)

`setup_env.sh` takes the first osx-arm64 conda of: `$BRPC_CONDA`, conda on PATH, `~/miniforge3`, `~/anaconda3`,
`~/miniconda3`, `/opt/homebrew/Caskroom/miniforge/base`, `/opt/anaconda3`. Anaconda is fine: every install uses
`--override-channels -c conda-forge`, so Anaconda's default channels are not used. No conda at all: in a native
Terminal (`uname -m` prints `arm64`, not `x86_64`); `-b` asks no questions and leaves the shell profile alone:

```bash
curl -fsSLo /tmp/Miniforge3.sh https://github.com/conda-forge/miniforge/releases/latest/download/Miniforge3-MacOSX-arm64.sh
bash /tmp/Miniforge3.sh -b -p ~/miniforge3
```

## 3. Environment and smoke test

```bash
bash tools/mac/setup_env.sh
bash tools/mac/smoke.sh
```

`setup_env.sh` builds env `BRPC` (conda-forge, python 3.11), adds gpytorch, `pip install -e .` and the shims; it is safe
to rerun. An existing env `BRPC` is kept: only missing packages are added
(`--freeze-installed`). It writes `.venv/Scripts/python` and `.venv/bin/python`, small scripts that run the env's
python (the launchers call `.venv/Scripts/python`). It refuses to replace a real venv unless `--force`, and never edits
`.zshrc` or other profiles. `smoke.sh` runs `py_compile`, the fast tests, a spawn pool, `s02_v44_run.sh` on three tiny
jobs (through the BSD xargs translation, then a rerun that must skip them) and a `job.sh` round trip: a few minutes,
PASS / FAIL per step, exit 1 on a failure.

Full suite on the M1 Pro (`.venv/Scripts/python -m pytest -q calib/recall`): 94 passed, 7 failed. The 7 come from
floating-point bits, not regressions (compare machines statistically, not bit for bit); none can fail `smoke.sh`:

- 5 digest checks pinned on the Windows machine: `test_alpha_rules_v43::test_pinned`, `test_recall_v41g::`
  `test_existing_unchanged`, `test_special_values`, `test_validation`, `test_theta_gate_v42::test_defaults`. The numpy
  and scipy versions match the pins; the bits differ by CPU and BLAS.
- `test_alpha_rules_v43::test_engine` and `test_formula`: `alpha >= ...` checks that are equalities when the batch
  scale sits at its floor 0.2^2. Here s_t^2 = 0.04000000000000001, and they miss by 1 ulp.

## 4. Running

Always from the repository root, always through `job.sh`: it launches detached, keeps the Mac awake (section 6) and
installs a resume agent (`--no-resume` to skip it). The launchers write where the Windows runs put them. Finished
JSONs and jobs are skipped, so `start` again or `resume` continues a run.

```bash
j() { bash tools/mac/job.sh "$@"; }
j start v44dim -- bash -c 'bash figs/recall/logs/s02_v44dim_run.sh; bash figs/recall/logs/s02_v44dim_ess.sh'
j start v44 -- bash -c 'for b in batch1 batch2_noise batch2_noncyclic batch2_cycle; do bash figs/recall/logs/s02_v44_run.sh $b; done'
j start p42H -- .venv/Scripts/python -m calib.run_recall_multiregime --profile p42H --seeds 10 11 12 --workers 6 \
  --out_dir figs/recall/s02/v4.2/full_mac/H
```

The p42H example writes to a fresh folder on purpose: the default `--out_dir` (`figs/recall/s02/v4.2/full/H`) holds
the Windows run's tracked `meta/*.json` and `profile.json` but not its raw files, so a run there would redo all 18 jobs
and rewrite those tracked files.

Environment variables: the exported `V44_*`, `BRPC_*` and thread variables (`OMP_*`, `MKL_*`, `OPENBLAS_*`,
`NUMEXPR_*`, `VECLIB_*`) are saved at `start` (`figs/recall/logs/mac_jobs/NAME/env`), and every run of the job, a resume
after a reboot included, gets exactly those, whatever the environment of the resume. Set them on the `start` line,
`V44_P=4 bash tools/mac/job.sh start NAME -- ...`, or in the command, `j start NAME -- env V44_P=4 bash ...` (saved
with the command). To change them, `j stop NAME` and start again with `--force` (a `start` with other values is
refused). `j status NAME` shows them.

`j list`: every job, its state and resume agent, and the power source. `j status v44dim`: state, command, power, last
lines of its log. `j stop v44dim`: kills every process of the job and removes its resume agent. `j resume v44dim`:
relaunch now (no-op if done or running). `j install-resume v44dim`: auto-resume on again (also resumes now).

Job files: `figs/recall/logs/mac_jobs/NAME/` (`log` with START / EXIT rc / STOPPED lines and the command's output,
`env`, `done`, `launchd.log`).

**`done` means the command exited 0, not that every stream succeeded.** Only `s02_v44_run.sh` and `s02_v52_real_run.sh`
log `MISSING ...` and exit 1 when a JSON is missing (in a loop over batches the last one's code counts). The other launchers
exit 0 even if a stream failed (their own logs, e.g. `figs/recall/logs/s02_v44dim_run.log`, have a `DONE ... rc=` line per
stream), and
`calib.run_recall_multiregime` catches a job's exception, prints `ERROR <job key>` (traceback in the output folder's
`errors/`) and still returns 0. After a run, `j status NAME` counts the `rc=[1-9]` / `ERROR` lines of the job log;
also check the launcher's log, e.g. `grep -E 'rc=[1-9]|ERROR' figs/recall/logs/s02_v44dim_run.log` (no output: all
streams ended with rc 0).

`figs/` is gitignored, but some files in it are tracked: launcher logs (`s02_v44_batch*.log`, `s02_v43_heldout.log`,
...), `figs/recall/s02/v4.3/screen3r/jobs.txt` and the `heldout10` outputs, `meta/*.json` and `profile.json` of
`figs/recall/s02/v4.2/full/*`. A Mac run that rewrites them shows them as modified in `git status`: do not commit them
from the Mac. As the `heldout10` JSONs are in git, `s02_v43_heldout.sh` does nothing on a fresh clone. Split work by
batch or seed with the Windows PC.

## 5. Workers

6 performance cores (`sysctl -n hw.perflevel0.physicalcpu`) and 16 GB. Every worker is single-threaded (the launchers
and `job.sh` set `OMP_NUM_THREADS=1` and friends; otherwise OpenBLAS starts 8 threads per process).

- Quick screens and full runs: 6 workers. `s02_v44_run.sh` defaults to `V44_P=6`; full runs take `--workers 6`.
- Dim screen (`s02_v44dim_run.sh`: M_QUERY = 65536, up to 5-D): 4 to 5; it hardcodes `WORKERS=5`. Watch Memory
  Pressure (Activity Monitor > Memory) in the first hour: green is fine. If it turns yellow or red, `j stop` the job
  and start it again (`--force`) with a local copy (`figs/` is gitignored), which skips the finished JSONs:
  `sed 's/^WORKERS=5$/WORKERS=4/' figs/recall/logs/s02_v44dim_run.sh > figs/recall/logs/s02_v44dim_run_w4.sh`.
- `s02_v44dim_ess.sh` hardcodes `WORKERS=4`, `s02_v43_heldout.sh` `-P 6`.

## 6. Screen off, lid closed, power

**Screen off or locked: runs continue, nothing to do.** `job.sh` runs every job under `caffeinate -i -s`: no idle
sleep (`-i`, on AC and on battery) and no system sleep on AC (`-s`), while the display may sleep and the screen lock.
A launcher started by hand without `job.sh` has no such guard: prefix it with `caffeinate -i -s`.

The job's pid (`figs/recall/logs/mac_jobs/NAME/pid`, shown by `j status`) is the bash runner,
`/bin/bash .../tools/mac/job.sh _run NAME`, not caffeinate: on macOS (seen on 14.6) `caffeinate` runs its command in
its own pid and leaves a child `caffeinate -i -s ...` in the job's process group, which holds the assertions on
behalf of the runner (`pmset -g assertions` lists `PreventUserIdleSystemSleep` and `PreventSystemSleep` of
caffeinate, on behalf of the runner's pid). `j stop` kills the whole process group, so caffeinate goes too.

**Lid closed: the Mac sleeps** whatever caffeinate says, and the job pauses until it wakes, unless an external display,
power and keyboard are connected (clamshell mode). To keep it running with the lid closed, run once in Terminal:

```bash
bash tools/mac/nosleep.sh on
```

It runs `sudo pmset -a disablesleep 1` (no sleep at all, lid closed included; asks for your password). It stays in
effect across reboots; meanwhile do not put the Mac in a bag (it keeps running and heats up). When the runs are done:
`bash tools/mac/nosleep.sh off`. `bash tools/mac/nosleep.sh status` shows `SleepDisabled 1` and the caffeinate
assertions of running jobs. `job.sh` never runs sudo; `j status` shows the setting.

**Power**: keep the Mac on AC with Low Power Mode off (System Settings > Battery; it slows the jobs). On battery only
`-i` applies, the battery drains, and at a very low battery the Mac sleeps anyway.

| Event | Effect |
| --- | --- |
| Display off, screen locked | job keeps running |
| Terminal, SSH or Remote Control session closed | job keeps running (own session, SIGHUP ignored) |
| Lid closed | job pauses until wake; keeps running with `nosleep.sh on` or in clamshell mode |
| Logout | job killed; resumes at the next login |
| Reboot or power loss | job killed; resumes at the next login via `~/Library/LaunchAgents/com.brpc.resume.NAME.plist` |

The agent runs only after a login (with FileVault, someone logs in once after each reboot) and removes itself when
its job is done. Leave `bash` allowed in System Settings > General > Login Items & Extensions ("Background Items
Added" notice). The agent has `ProcessType Interactive`, so launchd does not throttle the resumed job. A stream cut
by a reboot restarts from its beginning; `s02_v44_run.sh`, the dim launchers and `calib.run_recall_multiregime` write
each output atomically. `s02_v43_heldout.sh` does not: after a hard stop, delete a `heldout10/*.json` that does not
parse (`.venv/Scripts/python -m json.tool FILE`), or the rerun skips it.

## 7. Troubleshooting

- `j status NAME`, `figs/recall/logs/mac_jobs/NAME/launchd.log`, `launchctl print gui/$(id -u)/com.brpc.resume.NAME`
  (NAME: the job's name).
- "Operation not permitted" in `launchd.log`: the repository is in a protected folder (section 1).
- `xargs shim ... unsupported option`: `brew install findutils` (the shim then uses `gxargs`) or extend the shim.
