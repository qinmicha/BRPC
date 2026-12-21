"""Runs the 3,600 rows of design.csv in Siemens Plant Simulation (Windows; Python standard library + pywin32 only).

    py -3 run_plantsim.py [--model DBCsystem_v3.spp] [--prog_id ID] [--limit N]          (or double-click RUN.bat)

What it does, in this order:
1. checks that design.csv and verify_rows.csv are the files that were sent;
2. verification: runs the twelve rows of verify_rows.csv, whose NetRevenue is known, then the first of them once more (is the
   model repeatable?), and notes the random number and run length settings it can read.  A NetRevenue that differs from the
   recorded one, or a simulation time at the end that cannot be read or is not the same in all of them, stops everything
   before the first new row;
3. restarts Plant Simulation (so that reading the settings cannot touch the new rows);
4. runs the rows of design.csv that outputs/panels.csv does not have yet, and writes each one to disk when it is done.

Each run, as the original data were driven: ResetSimulation, SetValue Q, R, W, M1, M2 (whole numbers) and CustomerLbd (seconds),
StartSimulation without animation, wait until it has stopped, GetValue NetRevenue.  A run that fails or takes longer than
TIMEOUT_S is tried once more after a restart of Plant Simulation; if that fails too the row stays missing and is reported (a
later start tries it again).  Two more kinds of failed run: one that was never seen running and whose simulation time did not
advance (NetRevenue would be that of the run before), and one that ended at another simulation time than the verification runs
(it stopped early).  The model file is never saved.

outputs/panels.csv        the result, one line per finished run
outputs/panels.meta.json  model file name and sha256, versions, settings read, verification, failed rows, times
outputs/run_log.txt       everything that was printed, and one line per run
outputs/lock              keeps a second copy of the program from running; of no interest

Exit code: 0 done (all rows, or --limit reached), 1 stopped with a message, 2 stopped by the verification, 3 rows are missing.
"""
import argparse
import csv
import datetime
import hashlib
import io
import json
import math
import os
import platform
import subprocess
import sys
import threading
import time
import traceback

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "outputs")
MODEL = "DBCsystem_v3.spp"
PROG_ID = "Tecnomatix.PlantSimulation.RemoteControl.24.4"
FIELD = ".Models.Field"
CONTROLLER = ".Models.Field.EventController"
COLUMNS = ["panel_id", "t", "mode", "W", "R", "M1", "M2", "Q", "NetRevenue", "CustomerLbd_sec", "CustomerLbd_min"]
INPUTS = ("Q", "R", "W", "M1", "M2")                # set in this order, CustomerLbd last
RANDOM_SETTINGS = ("RandomNumbersVariant", "IncrementVariantOnReset")            # of the EventController, read if they exist
OTHER_SETTINGS = ("End", "EndTime", "Start", "Statistics", "StartStat")
TIMEOUT_S = 300.0                                   # of one run
BEGIN_S = 30.0                                      # until a run is seen running, or its simulation time advances
POLL_S = 0.1
START_S, GRACE_S, CLOSE_S = 600.0, 60.0, 60.0       # a call that does not return: loading, beyond a run's timeout, quitting
TOLERANCE = 0.5                                     # the recorded NetRevenue are whole numbers
ALL_DONE = ("FINISHED: all 3600 rows are done. Please send back panels.csv, panels.meta.json and run_log.txt from the folder "
            "outputs.")
MAX_FAILED = 5                                      # failed rows in a row: stop
REPLACE_TRIES, REPLACE_WAIT_S = 10, 1.0             # panels.meta.json open in another program
IN_USE = "outputs/panels.csv is open in another program (Excel?). Please close it and start again."


class Stop(Exception):
    """A stop with a message for the person at the PC."""

    def __init__(self, message, code=1):
        super().__init__(message)
        self.code = code


class RunError(Exception):
    """A run that gave no usable result."""


def now():
    return datetime.datetime.now().astimezone().isoformat(timespec="seconds")


# ---------------------------------------------------------------- Windows and Plant Simulation (replaced in the tests)

class Windows:
    """Everything that needs Windows."""

    def dispatch(self, prog_id):
        try:
            import win32com.client
        except ImportError:
            raise Stop("The Python package pywin32 is not installed (or this is not Windows). In a command window run\n"
                       f"    \"{sys.executable}\" -m pip install pywin32\nand start this program again.")
        return win32com.client.DispatchEx(prog_id)

    def prog_ids(self):
        """The Plant Simulation remote control names registered on this PC."""
        try:
            import winreg
            out = []
            with winreg.OpenKey(winreg.HKEY_CLASSES_ROOT, "") as root:
                for i in range(winreg.QueryInfoKey(root)[0]):
                    name = winreg.EnumKey(root, i)
                    if name.lower().startswith("tecnomatix.plantsimulation.remotecontrol"):
                        out.append(name)
            return sorted(out)
        except (ImportError, OSError):
            return []

    def version(self, prog_id):
        """The file version of the program behind the name, or None."""
        try:
            import win32api
            import winreg
            clsid = winreg.QueryValue(winreg.HKEY_CLASSES_ROOT, prog_id + "\\CLSID")
            exe = winreg.QueryValue(winreg.HKEY_CLASSES_ROOT, "CLSID\\" + clsid + "\\LocalServer32")
            exe = exe.split('"')[1] if exe.startswith('"') else exe[:exe.lower().index(".exe") + 4]
            v = win32api.GetFileVersionInfo(exe, "\\")
            return "%d.%d.%d.%d" % (v["FileVersionMS"] >> 16, v["FileVersionMS"] & 65535,
                                    v["FileVersionLS"] >> 16, v["FileVersionLS"] & 65535)
        except Exception:
            return None

    def pywin32(self):
        try:
            from importlib import metadata
            return metadata.version("pywin32")
        except Exception:
            return None

    def pids(self):
        """The process ids of every running Plant Simulation."""
        try:
            text = subprocess.run(["tasklist", "/FO", "CSV", "/NH"], capture_output=True, text=True, errors="replace").stdout
        except OSError:
            return set()
        return {int(r[1]) for r in csv.reader(io.StringIO(text))
                if len(r) > 1 and "plantsim" in r[0].lower().replace(" ", "") and r[1].isdigit()}

    def kill(self, pid):
        subprocess.run(["taskkill", "/PID", str(pid), "/F"], capture_output=True)


class PlantSim:
    """One Plant Simulation at a time, started when needed."""

    def __init__(self, system, model, prog_id, log):
        self.system, self.model, self.prog_id, self.log = system, model, prog_id, log
        self.plant = self.pid = None

    def _guarded(self, seconds, call, *args):
        """call(*args); if it has not returned after that time, ends the Plant Simulation started here, which makes the call
        fail (a call blocked in Plant Simulation cannot be interrupted from Python)."""
        def end():
            if self.pid is None:
                self.log(f"Plant Simulation has not answered for {seconds:.0f} s, and this program cannot tell which one on this "
                         "PC is its own, so it ends none.\nPlease end the one without a window in the Task Manager (not one you "
                         "have open yourself). This program then tries\nonce more, or stops with a message.")
            else:
                self.log(f"Plant Simulation has not answered for {seconds:.0f} s: ending it")
                self.system.kill(self.pid)
        timer = threading.Timer(seconds, end)
        timer.daemon = True
        timer.start()
        try:
            return call(*args)
        finally:
            timer.cancel()

    def start(self):
        if self.plant is None:
            self._guarded(START_S, self._start)

    def _start(self):
        before = self.system.pids()
        self.plant = self.system.dispatch(self.prog_id)
        new = self.system.pids() - before
        self.pid = new.pop() if len(new) == 1 else None      # only a process known to be ours is ever ended
        self.plant.SetVisible(False)
        self.plant.LoadModel(self.model)
        self.plant.ResetSimulation(CONTROLLER)

    def close(self):
        plant, self.plant = self.plant, None
        if plant is None:
            return
        try:
            self._guarded(CLOSE_S, plant.Quit)
        except Exception as e:
            self.log(f"Plant Simulation did not quit normally ({e})", screen=False)
        del plant
        if self.pid is not None:
            end = time.monotonic() + 15
            while self.pid in self.system.pids():
                if time.monotonic() > end:
                    self.system.kill(self.pid)
                    break
                time.sleep(0.5)
            self.pid = None

    def run(self, row):
        """(NetRevenue, simulation time at the end as text or None) of one run."""
        self.start()
        return self._guarded(TIMEOUT_S + GRACE_S, self._run, row)

    def _run(self, row):
        self.plant.ResetSimulation(CONTROLLER)
        for name in INPUTS:
            self.plant.SetValue(f"{FIELD}.{name}", int(row[name]))
        self.plant.SetValue(f"{FIELD}.CustomerLbd", float(row["CustomerLbd_sec"]))
        before = self.read(f"{CONTROLLER}.SimTime")
        self.plant.StartSimulation(FIELD, True)
        begin, started = time.monotonic(), False
        while True:
            # the time first, then whether it runs: a run that began in between is then seen running, not taken as finished
            if not started:
                sim_time = self.read(f"{CONTROLLER}.SimTime")
                started = None not in (before, sim_time) and sim_time != before
            running = self.plant.IsSimulationRunning()
            started = started or bool(running)
            if started and not running:
                break
            passed = time.monotonic() - begin
            if not started and passed > BEGIN_S:
                raise RunError(f"the run did not start: not seen running in {BEGIN_S:.0f} s, simulation time still {before}")
            if passed > TIMEOUT_S:
                raise RunError(f"not finished after {TIMEOUT_S:.0f} s")
            time.sleep(POLL_S)
        value = self.plant.GetValue(f"{FIELD}.NetRevenue")
        try:
            value = float(value)
        except (TypeError, ValueError):
            raise RunError(f"NetRevenue is not a number: {value!r}")
        if not math.isfinite(value):
            raise RunError(f"NetRevenue is not finite: {value!r}")
        return value, self.read(f"{CONTROLLER}.SimTime")

    def read(self, path):
        """A value as text, None if it cannot be read."""
        try:
            value = self.plant.GetValue(path)
        except Exception:
            return None
        return None if value is None else str(value)

    def settings(self):
        """{name: text or None} of the EventController settings."""
        return self._guarded(GRACE_S, lambda: {n: self.read(f"{CONTROLLER}.{n}") for n in RANDOM_SETTINGS + OTHER_SETTINGS})


# ---------------------------------------------------------------- files

def text_of(path):
    """The text of a file, line ends as LF."""
    with open(path, encoding="utf-8", newline="") as f:
        return f.read().replace("\r\n", "\n")


def sha_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def read_inputs():
    """(design_meta.json, rows of design.csv, rows of verify_rows.csv), the values as text; stops if a file was changed."""
    try:
        meta = json.loads(text_of(os.path.join(HERE, "design_meta.json")))
        texts = {n: text_of(os.path.join(HERE, n)) for n in ("design.csv", "verify_rows.csv")}
    except OSError as e:
        raise Stop(f"A file of this folder is missing: {os.path.basename(e.filename)}. Please copy the whole folder again.")
    for name, text in texts.items():
        if hashlib.sha256(text.encode()).hexdigest() != meta["sha256"][name]:
            raise Stop(f"{name} is not the file that was sent (saved by Excel, perhaps). Please copy it again.")
    design, verify = ([dict(r) for r in csv.DictReader(io.StringIO(t))] for t in texts.values())
    return meta, design, verify


def key(row):
    return row["panel_id"], row["t"]


def read_done(path, design, log):
    """{(panel_id, t): NetRevenue text} of the rows panels.csv has.  A last line cut off by an interruption is removed; any
    other line that is not one of ours stops."""
    if not os.path.exists(path):
        return {}
    try:
        with open(path, "rb") as f:
            raw = f.read()
    except PermissionError:
        raise Stop(IN_USE)
    whole = raw[:raw.rfind(b"\n") + 1]
    if whole != raw:
        try:
            with open(path, "r+b") as f:
                f.truncate(len(whole))
        except PermissionError:
            raise Stop(IN_USE)
        log("The last line of panels.csv was not complete (interrupted while writing): removed, that row is run again")
    if not whole:
        return {}
    rows = list(csv.reader(io.StringIO(whole.decode("utf-8", errors="replace"))))
    known, done = {key(r): r for r in design}, {}
    good = rows[0] == COLUMNS
    for r in rows[1:]:
        d = dict(zip(COLUMNS, r))
        good = good and len(r) == len(COLUMNS) and key(d) in known and key(d) not in done and is_number(d["NetRevenue"]) \
            and all(d[c] == known[key(d)][c] for c in COLUMNS if c != "NetRevenue")
        if not good:
            break
        done[key(d)] = d["NetRevenue"]
    if not good:
        raise Stop("outputs/panels.csv is not as this program wrote it (saved by Excel, perhaps). Please put back an unchanged "
                   "copy, or ask before doing anything else; run_log.txt has every finished run as well.")
    return done


def is_number(text):
    try:
        return math.isfinite(float(text))
    except ValueError:
        return False


class Table:
    """panels.csv, open for appending during the whole session; every row is on disk before the next run starts.  The header
    comes with the first row; a file without any row is removed at the end."""

    def __init__(self, path):
        self.path = path
        try:
            self.f = open(path, "a", encoding="utf-8", newline="")
        except PermissionError:
            raise Stop(IN_USE)

    def _line(self, values):
        self.f.write(",".join(values) + "\n")
        self.f.flush()
        os.fsync(self.f.fileno())

    def add(self, row, value):
        if os.path.getsize(self.path) == 0:
            self._line(COLUMNS)
        self._line([repr(value) if c == "NetRevenue" else row[c] for c in COLUMNS])

    def close(self):
        self.f.close()
        if os.path.getsize(self.path) == 0:
            try:
                os.remove(self.path)
            except OSError:
                pass                                 # an empty file does no harm


def write_json(path, data, log):
    """Replaces the file in one step.  If another program keeps it open the old one stays, with a message: the next start of
    this program, also with nothing left to run, writes it anew."""
    with open(path + ".tmp", "w", encoding="utf-8", newline="") as f:
        f.write(json.dumps(data, indent=1) + "\n")
        f.flush()
        os.fsync(f.fileno())
    for i in range(REPLACE_TRIES):
        try:
            os.replace(path + ".tmp", path)
            return
        except PermissionError:
            if i < REPLACE_TRIES - 1:
                time.sleep(REPLACE_WAIT_S)
    os.remove(path + ".tmp")
    log(f"outputs/{os.path.basename(path)} is open in another program and could not be updated. Please close it, and start this "
        "program\nonce more at the end: that brings the file up to date.")


def update_meta(path, meta, status, n_done, n_all, log, table_path=None):
    """Writes panels.meta.json with the status and counts, and the fingerprint of panels.csv (table_path) if there is one."""
    meta.update(status=status, rows_expected=n_all, rows_done=n_done, rows_missing=n_all - n_done)
    if table_path is not None:
        meta.pop("panels_csv", None)
        if os.path.exists(table_path) and os.path.getsize(table_path):
            meta["panels_csv"] = dict(bytes=os.path.getsize(table_path), sha256=sha_file(table_path))
    write_json(path, meta, log)


def read_meta(path, needed):
    """panels.meta.json; None if it is not there or not readable, which stops if rows are there already (needed)."""
    try:
        meta = json.loads(text_of(path))
        if isinstance(meta, dict) and isinstance(meta.get("sessions"), list):
            return meta
    except (OSError, ValueError):
        pass
    if needed:
        raise Stop("outputs/panels.meta.json of the finished rows is missing, damaged or open in another program. Please close or "
                   "put it back,\nor ask before doing anything else.")
    return None


def lock(path):
    """Holds a lock until the program ends; stops if another copy of the program has it."""
    f = open(path, "a+")
    try:
        if os.name == "nt":
            import msvcrt
            f.seek(0)
            msvcrt.locking(f.fileno(), msvcrt.LK_NBLCK, 1)
        else:
            import fcntl
            fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        f.close()
        raise Stop("This program is already running in another window.")
    return f


class Log:
    def __init__(self, path):
        self.f = open(path, "a", encoding="utf-8", newline="")

    def __call__(self, message, screen=True, file=True):
        if screen:
            print(message, flush=True)
        if file:
            self.f.write(f"{now()}  {message}\n")
            self.f.flush()


# ---------------------------------------------------------------- the work

def describe(row):
    return " ".join(f"{c} {row[c]}" for c in ("W", "R", "M1", "M2", "Q")) + f" CustomerLbd {row['CustomerLbd_min']} min"


def run_row(sim, row, name, log, end_time=None):
    """(NetRevenue, simulation time) of a row, tried again once after a restart of Plant Simulation; None if both fail."""
    for attempt in (1, 2):
        begin = time.monotonic()
        try:
            value, sim_time = sim.run(row)
            if end_time is not None and sim_time != end_time:
                raise RunError(f"stopped at simulation time {sim_time}, not {end_time} (NetRevenue then {value!r}, not used)")
        except Stop:
            raise
        except Exception as e:
            log(f"{name}, attempt {attempt}: failed after {time.monotonic() - begin:.1f} s: {type(e).__name__}: {e}")
            sim.close()
            continue
        log(f"{name}: {describe(row)}: NetRevenue {value!r}, {time.monotonic() - begin:.1f} s, simulation time {sim_time}",
            screen=False)
        return value, sim_time
    return None


def first_start(sim, system, log):
    """Starts Plant Simulation and loads the model, with an explanation if that does not work."""
    if system.pids():
        log("Note: Plant Simulation is running already (yours, or left over from an interrupted start of this program). It is "
            "left alone;\nif you do not need it, or licences are short, end it in the Task Manager.")
    log("Starting Plant Simulation and loading the model ...")
    try:
        sim.start()
    except Stop:
        raise
    except Exception as e:
        created = sim.plant is not None
        sim.close()
        if created:
            raise Stop(f"Plant Simulation started but could not load {os.path.basename(sim.model)}: {e}\nPlease open the model "
                       "once by hand in Plant Simulation (licence, version and messages at opening), close it and start again.")
        found = system.prog_ids()
        raise Stop(f"Plant Simulation could not be started under the name {sim.prog_id}: {e}\n" + (
            "Names registered on this PC:\n" + "".join(f"    {n}\n" for n in found) +
            "Start again with the right one, for example\n" + f"    RUN.bat --prog_id {found[-1]}" if found else
            "No Plant Simulation remote control name was found on this PC. Look in the registry editor (regedit) under\n"
            "HKEY_CLASSES_ROOT for Tecnomatix.PlantSimulation.RemoteControl.<version>, then start again with\n"
            "    RUN.bat --prog_id <that name>"))


def verification(sim, verify, log):
    """The report of the verification runs (module text): passed (the values), end_time (None: the times are no use)."""
    log(f"Verification: {len(verify)} runs with a known result, then the first one again")
    rows, runs = [], verify + verify[:1]
    for i, row in enumerate(runs, 1):
        got = run_row(sim, row, f"verification {i}", log)
        if got is None:
            raise Stop(f"Verification run {i} gave no result (see above), so nothing else was run. Please send back "
                       "outputs/run_log.txt.")
        recorded = float(row["NetRevenue"])
        rows.append(dict({c: row[c] for c in ("W", "R", "M1", "M2", "Q", "CustomerLbd_sec")}, recorded=recorded, got=got[0],
                         same=abs(got[0] - recorded) <= TOLERANCE, simulation_time=got[1]))
        log(f"  {i:2d}  {describe(row)}: recorded {recorded:.0f}, now {got[0]:.10g}"
            + ("" if rows[-1]["same"] else "   <-- DIFFERENT"))
    times = {r["simulation_time"] for r in rows}            # None: could not be read
    return dict(passed=all(r["same"] for r in rows), repeatable=rows[-1]["got"] == rows[0]["got"], tolerance=TOLERANCE,
                end_time=times.pop() if len(times) == 1 else None, runs=rows)


def explain(report):
    bad = sum(not r["same"] for r in report["runs"])
    if report["repeatable"]:
        why = ("The model gives the same number each time, but not the recorded one. Likely reasons: another version of the "
               "model file,\nanother run length or random number setting saved in it, another Plant Simulation version, or "
               "recorded values that are\naverages over several replications.")
    else:
        why = ("The same row run twice gave two different numbers, so the random numbers change from run to run. Likely "
               "reasons: a random\nnumber setting of the model (variant or seeds, reset between runs), or another version of the "
               "model file.")
    return (f"VERIFICATION FAILED: {bad} of {len(report['runs'])} runs do not give the recorded NetRevenue. No new row was run.\n"
            f"{why}\nPlease do not change the model to make it fit. Send back outputs/panels.meta.json and outputs/run_log.txt, "
            "and tell us, as far as known:\n"
            "  - which copy of the model file this is;\n"
            "  - how the earlier data were produced: by a Python script, or inside Plant Simulation (by hand, ExperimentManager);\n"
            "  - how many replications one value stands for: a single run, or an average of several;\n"
            "  - which random number seed or variant was used, and whether it changed from run to run.")


def explain_times(report):
    times = [r["simulation_time"] for r in report["runs"]]
    if None in times:
        what = f"The simulation time ({CONTROLLER}.SimTime) could not be read after {times.count(None)} of {len(times)} runs."
    else:
        what = f"The verification runs ended at different simulation times: {', '.join(sorted(set(times)))}."
    return (f"SIMULATION TIME CHECK FAILED. {what}\nThe NetRevenue values were right, but without one common end time a run that "
            "stops too early cannot be noticed.\nNo new row was run. Please send back outputs/panels.meta.json and "
            "outputs/run_log.txt.")


def eta(seconds):
    m = int(round(seconds / 60))
    end = datetime.datetime.now() + datetime.timedelta(seconds=seconds)
    return (f"{m // 60} h {m % 60:02d} min" if m >= 60 else f"{m} min") + f" left (until about {end:%Y-%m-%d %H:%M})"


def study(sim, todo, n_done, n_all, table, meta, save, end_time, log):
    """Runs the rows; the number of failed ones."""
    failed, streak, recent = 0, 0, []
    for row in todo:
        begin = time.monotonic()
        got = run_row(sim, row, f"run {row['run']} (panel {row['panel_id']}, t {row['t']})", log, end_time)
        if got is None:
            failed, streak = failed + 1, streak + 1
            meta["sessions"][-1]["failed_rows"].append(dict(panel_id=row["panel_id"], t=row["t"], run=row["run"], time=now()))
            save()
            log("  this row stays missing")
            if streak >= MAX_FAILED:
                raise Stop(f"{MAX_FAILED} rows in a row failed, so something is wrong with Plant Simulation (licence?). The "
                           "finished rows are safe.\nOnce it works again, start this program again: it goes on where it stopped.")
        else:
            table.add(row, got[0])
            n_done, streak = n_done + 1, 0
            meta["sessions"][-1]["rows_run"] += 1
        recent = (recent + [time.monotonic() - begin])[-50:]
        left = len(todo) - failed - meta["sessions"][-1]["rows_run"]
        log(f"[{n_done:4d}/{n_all}]  {recent[-1]:6.1f} s   {eta(left * sum(recent) / len(recent))}", file=False)
    return failed


def work(a, system, log):
    path, meta_path = os.path.join(OUT, "panels.csv"), os.path.join(OUT, "panels.meta.json")
    design_meta, design, verify = read_inputs()
    done = read_done(path, design, log)
    todo = [r for r in design if key(r) not in done]
    old = read_meta(meta_path, needed=bool(done))
    if done and old.get("design") != design_meta:
        raise Stop("The finished rows were made with another design than the one of this folder. Please ask before doing anything "
                   "else.")
    if not todo:
        update_meta(meta_path, old, "complete", len(done), len(design), log, path)
        log(ALL_DONE)
        return 0
    model = os.path.abspath(a.model)
    if not os.path.isfile(model):
        raise Stop(f"The model file {os.path.basename(model)} is not there. Put it into this folder, or give its place:\n"
                   "    RUN.bat --model \"C:\\folder\\" + MODEL + "\"")
    what = dict(design=design_meta, model=dict(file=os.path.basename(model), bytes=os.path.getsize(model), sha256=sha_file(model)),
                plant_simulation=dict(prog_id=a.prog_id, version=system.version(a.prog_id)))
    meta = dict(what, sessions=old["sessions"] if old else [])          # earlier starts are kept, failed ones too
    if done:
        for name, value in what.items():
            if old.get(name) != value:
                raise Stop(f"The finished rows were made with another {name.replace('_', ' ')} than now ({old.get(name)} then, "
                           f"{value} now).\nPlease use the same one for all rows.")
        log(f"{len(done)} of {len(design)} rows are done already; going on with the others")
    session = dict(start=now(), end=None, model=what["model"], plant_simulation=what["plant_simulation"], verification=None,
                   settings_read=None, rows_run=0, failed_rows=[],
                   software=dict(python=platform.python_version(), pywin32=system.pywin32(), system=platform.platform()))
    meta["sessions"].append(session)

    def save(status="running", table_path=None):
        update_meta(meta_path, meta, status, len(done) + session["rows_run"], len(design), log, table_path)

    log(f"Model {what['model']['file']}, sha256 {what['model']['sha256']}; {a.prog_id}, version "
        f"{what['plant_simulation']['version'] or 'not readable'}")
    table = Table(path)                              # before the verification: a file that is in use shows now
    sim, status = PlantSim(system, model, a.prog_id, log), "stopped"
    try:
        first_start(sim, system, log)
        session["verification"] = report = verification(sim, verify, log)
        settings = sim.settings()
        session["settings_read"] = dict({n: v for n, v in settings.items() if v is not None},
                                        not_readable=[n for n, v in settings.items() if v is None])
        save()
        log("Random number settings of the model: " + ", ".join(
            f"{n} {'not readable' if settings[n] is None else settings[n]}" for n in RANDOM_SETTINGS))
        log(f"All settings read: {session['settings_read']}", screen=False)
        if not report["passed"]:
            status = "verification failed"
            raise Stop(explain(report), 2)
        if report["end_time"] is None:
            status = "simulation time check failed"
            raise Stop(explain_times(report), 2)
        log("Verification passed; the same row run twice gave " + ("the same NetRevenue" if report["repeatable"] else
            f"slightly different NetRevenue ({report['runs'][0]['got']!r}, {report['runs'][-1]['got']!r})"))
        sim.close()
        part = todo if a.limit is None else todo[:a.limit]
        failed = study(sim, part, len(done), len(design), table, meta, save, report["end_time"], log)
        missing = len(design) - len(read_done(path, design, log))        # what is on disk, read again
        status = "incomplete" if missing else "complete"
        if failed:
            log(f"Missing because they failed twice: {failed} row(s). Please start this program again: it runs only the missing "
                "rows. If the\nsame rows fail again, send back the files of the folder outputs as they are.")
            return 3
        if missing:
            log(f"Stopped after {len(part)} rows as asked (--limit); {missing} rows are still to do.")
            return 0
        log(ALL_DONE)
        return 0
    except KeyboardInterrupt:
        raise Stop("Interrupted. The finished rows are safe; start this program again to go on.")
    finally:
        session["end"] = now()
        try:
            save(status, path)
        finally:
            try:
                table.close()
            finally:
                sim.close()                          # whatever happens to the files, no hidden Plant Simulation is left


def main(argv=None, system=None):
    p = argparse.ArgumentParser(description="Runs the rows of design.csv in Plant Simulation (see README.md).")
    p.add_argument("--model", default=os.path.join(HERE, MODEL), help=f"the model file (default: {MODEL} in this folder)")
    p.add_argument("--prog_id", default=PROG_ID, help=f"the remote control name of Plant Simulation (default: {PROG_ID})")
    p.add_argument("--limit", type=int, help="run at most this many rows now (0: only the verification)")
    a = p.parse_args(argv)
    if a.limit is not None and a.limit < 0:
        p.error("--limit: 0 or more")
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(errors="backslashreplace")       # messages of Windows in any language
    os.makedirs(OUT, exist_ok=True)
    held = log = None
    try:
        held = lock(os.path.join(OUT, "lock"))
        log = Log(os.path.join(OUT, "run_log.txt"))
        log("---- start ----", screen=False)
        return work(a, Windows() if system is None else system, log)
    except Stop as e:
        (log or print)("\n" + str(e))
        return e.code
    except Exception:
        (log or print)(traceback.format_exc() + "\nUnexpected error (above). The finished rows are safe. Please try once more; if "
                       "it comes back, send outputs/run_log.txt.")
        return 1
    finally:
        if log is not None:
            log.f.close()
        if held is not None:
            held.close()


if __name__ == "__main__":
    sys.exit(main())
