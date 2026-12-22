"""Runs the 3,600 rows of design.csv in Siemens Plant Simulation (Windows; Python standard library + pywin32 only).

    py -3 run_plantsim.py [--model DBCsystem_v3.spp] [--prog_id ID] [--limit N]          (or double-click RUN.bat)

What it does, in this order:
1. checks that design.csv and verify_rows.csv are the files that were sent, and that the rows of an earlier start are unchanged;
2. verification: runs the twelve rows of verify_rows.csv, whose NetRevenue is known, then the first of them once more.  It stops
   before the first new row if a NetRevenue differs from the recorded one by more than TOLERANCE (the recorded ones are whole
   numbers), if the row run twice does not give exactly the same number, or if the simulation time at the end is not one common
   number greater than the simulation time after a reset;
3. runs the rows of design.csv that outputs/panels.csv does not have yet, and writes each one to disk when it is done.

Each run, as the original data were driven: ResetSimulation, SetValue Q, R, W, M1, M2 (whole numbers) and CustomerLbd (seconds),
StartSimulation without animation, wait until it has stopped, GetValue NetRevenue.  In between, the six inputs are read back and
must be the ones set.  A run that fails or takes longer than TIMEOUT_S is tried once more after a restart of Plant Simulation; if
that fails too the row stays missing and is reported (a later start tries it again).  Two more kinds of failed run: one that was
never seen running and whose simulation time did not advance (NetRevenue would be that of the run before), and one that ended at
another simulation time than the verification runs (it stopped early).  The model file is never saved.

Random numbers: the settings of the EventController are read after every start of Plant Simulation, the first one included, and
shown; one that cannot be read is "unreadable".  If they are not those of the verification (and of the rows done already) it stops.

outputs/panels.csv        the result, one line per finished run
outputs/panels.meta.json  model file name and sha256, versions, settings read, verification, failed rows, times
outputs/run_log.txt       everything that was printed, one line per run, and records (lines with RECORD and JSON) of the state of
                          panels.csv before each new row, and of each start with its verification: what a later start checks
                          panels.csv with, and restores panels.meta.json from
outputs/lock              keeps a second copy of the program from running; of no interest

Exit code: 0 done (all rows, or --limit reached), 1 stopped with a message, 2 stopped by the verification, 3 rows are missing.
"""
import argparse
import csv
import datetime
import decimal
import hashlib
import io
import json
import math
import os
import platform
import re
import subprocess
import sys
import threading
import time
import traceback
from collections import namedtuple

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "outputs")
MODEL = "DBCsystem_v3.spp"
PROG_ID = "Tecnomatix.PlantSimulation.RemoteControl.24.4"
FIELD = ".Models.Field"
CONTROLLER = ".Models.Field.EventController"
COLUMNS = ["panel_id", "t", "mode", "W", "R", "M1", "M2", "Q", "NetRevenue", "CustomerLbd_sec", "CustomerLbd_min"]
HEADER = (",".join(COLUMNS) + "\n").encode()
INPUTS = ("Q", "R", "W", "M1", "M2")                # set in this order, CustomerLbd last
RANDOM_SETTINGS = ("RandomNumbersVariant", "IncrementVariantOnReset")            # of the EventController, read if they exist
OTHER_SETTINGS = ("End", "EndTime", "Start", "Statistics", "StartStat")
UNREADABLE = "unreadable"
TIMEOUT_S = 300.0                                   # of one run
BEGIN_S = 30.0                                      # until a run is seen running, or its simulation time advances
POLL_S = 0.1
START_S, GRACE_S, CLOSE_S = 600.0, 60.0, 60.0       # a call that does not return: loading, beyond a run's timeout, quitting
QUIT_S = 15.0                                       # until the process is gone after quitting
TOLERANCE = 0.5                                     # against the recorded NetRevenue only: these are whole numbers
SECONDS_TOLERANCE = 0.01                            # CustomerLbd read back as a time or a date (rounded there)
ALL_DONE = ("FINISHED: all 3600 rows are done. Please send back panels.csv, panels.meta.json and run_log.txt from the folder "
            "outputs.")
MAX_FAILED = 5                                      # failed rows in a row: stop
INPUT_KEYS = ("design", "model", "plant_simulation", "random_settings", "end_time")        # one and the same for all rows
REPLACE_TRIES, REPLACE_WAIT_S = 10, 1.0             # panels.meta.json open in another program
IN_USE = "outputs/panels.csv is open in another program (Excel?). Please close it and start again."


class Stop(Exception):
    """A stop with a message for the person at the PC."""

    def __init__(self, message, code=1):
        super().__init__(message)
        self.code = code


class RunError(Exception):
    """A run that gave no usable result."""


class NotUnderstood(RunError):
    """An input that reads back as something this program cannot compare."""


# of one run: NetRevenue, the same as read, simulation time after the reset and at the end (seconds, None if not a number), as read
Result = namedtuple("Result", "value read start end times_read")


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
        """The process ids of every running Plant Simulation; None if the list of processes could not be read."""
        try:
            r = subprocess.run(["tasklist", "/FO", "CSV", "/NH"], capture_output=True, text=True, errors="replace", timeout=60)
        except (OSError, subprocess.SubprocessError):
            return None
        rows = [x for x in csv.reader(io.StringIO(r.stdout or "")) if len(x) > 1 and x[1].isdigit()]
        if r.returncode or not rows:                 # some process always runs: an empty list is a failed one
            return None
        return {int(x[1]) for x in rows if "plantsim" in x[0].lower().replace(" ", "")}

    def kill(self, pid):
        subprocess.run(["taskkill", "/PID", str(pid), "/F"], capture_output=True)


def to_number(value):
    """A value read from Plant Simulation as a finite float (a number, or a text with one), else None."""
    if isinstance(value, str):
        value = value.strip()
        if re.fullmatch(r"[+-]?\d+,(\d{1,2}|\d{4,})", value):       # decimal comma; 1,800 could be either and is refused
            value = value.replace(",", ".")
    elif isinstance(value, bool) or not isinstance(value, (int, float, decimal.Decimal)):
        return None
    try:
        value = float(value)
    except (ValueError, OverflowError):
        return None
    return value if math.isfinite(value) else None


def to_seconds(value):
    """A time read from Plant Simulation in seconds, else None: a number of seconds; a text [[[days:]hours:]minutes:]seconds; a
    duration; a time of day; a Windows date (days since 1899-12-30, as Windows passes times on)."""
    if isinstance(value, datetime.timedelta):
        return value.total_seconds()
    if isinstance(value, datetime.datetime):
        return (value.replace(tzinfo=None) - datetime.datetime(1899, 12, 30)).total_seconds()
    if isinstance(value, datetime.time):
        return value.hour * 3600.0 + value.minute * 60 + value.second + value.microsecond / 1e6
    if isinstance(value, str) and ":" in value:
        parts = value.strip().split(":")
        if len(parts) > 4 or not all(re.fullmatch(r"\d+", x) for x in parts[:-1]) or not re.fullmatch(r"\d+([.,]\d*)?", parts[-1]):
            return None
        numbers = [float(x.replace(",", ".")) for x in parts]
        if any(x >= top for x, top in zip(numbers[:0:-1], (60, 60, 24))):        # all but the leading one
            return None
        return sum(x * unit for x, unit in zip(reversed(numbers), (1, 60, 3600, 86400)))
    return to_number(value)


class PlantSim:
    """One Plant Simulation at a time, started when needed.  random: the random number settings every start must have (None:
    those of the first start); starts: time and random number settings of every start; settings: all of the last one."""

    def __init__(self, system, model, prog_id, log, random=None):
        self.system, self.model, self.prog_id, self.log, self.random = system, model, prog_id, log, random
        self.plant = self.pid = self.settings = None
        self.starts = []

    def _end_ours(self):
        """Ends the Plant Simulation started here if it is known and in the list of processes now; False otherwise."""
        if self.pid is None or self.pid not in (self.system.pids() or ()):
            return False
        self.system.kill(self.pid)
        return True

    def _guarded(self, seconds, call, *args):
        """call(*args); if it has not returned after that time, ends the Plant Simulation started here, which makes the call
        fail (a call blocked in Plant Simulation cannot be interrupted from Python)."""
        def end():
            if self._end_ours():
                self.log(f"Plant Simulation has not answered for {seconds:.0f} s: ended it")
            else:
                self.log(f"Plant Simulation has not answered for {seconds:.0f} s, and this program cannot tell which one on this "
                         "PC is its own, so it ends none.\nPlease end the one without a window in the Task Manager (not one you "
                         "have open yourself). This program then tries\nonce more, or stops with a message.")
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
            random = {n: self.settings[n] for n in RANDOM_SETTINGS}
            self.starts.append(dict(time=now(), **random))
            self.log("Random number settings of the model: " + ", ".join(f"{n} {v}" for n, v in random.items()))
            self.check_random(random)

    def check_random(self, random):
        self.random = self.random or random
        if random != self.random:
            raise Stop(f"RANDOM NUMBER SETTINGS CHANGED: they were {self.random} at the verification or for the rows done already, "
                       f"now {random}.\nThe finished rows are safe, and no row was run with the new settings. Please do not change "
                       "anything; send back outputs/panels.meta.json and\noutputs/run_log.txt.", 2)

    def check_random_again(self):
        """After the verification: the runs did not change the settings either."""
        def look():
            random = self.read_settings(RANDOM_SETTINGS)
            self.plant.IsSimulationRunning()         # as in _start
            return random
        self.check_random(self._guarded(GRACE_S, look))

    def _start(self):
        before = self.system.pids()
        self.plant = self.system.dispatch(self.prog_id)
        after = self.system.pids()
        # Ours is running when dispatch returns.  It is known only if both lists could be read and just one process is new; only
        # a process known to be ours is ever ended.
        new = set() if before is None or after is None else after - before
        self.pid = new.pop() if len(new) == 1 else None
        self.plant.SetVisible(False)
        self.plant.LoadModel(self.model)
        self.plant.ResetSimulation(CONTROLLER)
        self.settings = self.read_settings(RANDOM_SETTINGS + OTHER_SETTINGS)
        self.plant.IsSimulationRunning()             # fails if Plant Simulation is gone: then "unreadable" means nothing

    def close(self):
        plant, self.plant = self.plant, None
        if plant is None:
            return
        try:
            self._guarded(CLOSE_S, plant.Quit)
            gone = True
        except Exception as e:
            self.log(f"Plant Simulation did not quit normally ({e})", screen=False)
            gone = False
        del plant
        if self.pid is not None:
            end = time.monotonic() + QUIT_S
            running = self.system.pids()
            while running is not None and self.pid in running:
                if time.monotonic() > end:
                    self._end_ours()
                    break
                time.sleep(0.5)
                running = self.system.pids()
            gone = gone or running is not None
            self.pid = None
        if not gone:
            self.log("Plant Simulation did not quit normally. Please look in the Task Manager whether one without a window is left "
                     "over, and end it.")

    def run(self, row):
        """The Result of one run."""
        self.start()
        return self._guarded(TIMEOUT_S + GRACE_S, self._run, row)

    def _run(self, row):
        self.plant.ResetSimulation(CONTROLLER)
        for name in INPUTS:
            self.plant.SetValue(f"{FIELD}.{name}", int(row[name]))
        self.plant.SetValue(f"{FIELD}.CustomerLbd", float(row["CustomerLbd_sec"]))
        self._read_back(row)
        before = self.read(f"{CONTROLLER}.SimTime")
        self.plant.StartSimulation(FIELD, True)
        begin, started = time.monotonic(), False
        while True:
            # the time first, then whether it runs: a run that began in between is then seen running, not taken as finished
            if not started:
                times = to_seconds(before), to_seconds(self.read(f"{CONTROLLER}.SimTime"))
                started = None not in times and times[1] > times[0]
            running = self.plant.IsSimulationRunning()
            started = started or bool(running)
            if started and not running:
                break
            passed = time.monotonic() - begin
            if not started and passed > BEGIN_S:
                raise RunError(f"the run did not start: not seen running in {BEGIN_S:.0f} s, simulation time still {before!r}")
            if passed > TIMEOUT_S:
                raise RunError(f"not finished after {TIMEOUT_S:.0f} s")
            time.sleep(POLL_S)
        read = self.plant.GetValue(f"{FIELD}.NetRevenue")
        value = to_number(read)
        if value is None:
            raise RunError(f"NetRevenue is not a finite number: {read!r}")
        end = self.read(f"{CONTROLLER}.SimTime")
        return Result(value, repr(read), to_seconds(before), to_seconds(end), (repr(before), repr(end)))

    def _read_back(self, row):
        """The six inputs are the ones set: a SetValue without effect would give the result of other inputs."""
        for name in INPUTS + ("CustomerLbd",):
            is_time = name == "CustomerLbd"
            want = float(row["CustomerLbd_sec" if is_time else name])
            read = self.plant.GetValue(f"{FIELD}.{name}")
            got = to_seconds(read) if is_time else to_number(read)
            if got is None:
                raise NotUnderstood(f"{FIELD}.{name} was set to {want:g} and reads back as {read!r} (type {type(read).__name__}), "
                                    "which this program cannot compare")
            if abs(got - want) > (SECONDS_TOLERANCE if is_time else 0):
                raise RunError(f"{FIELD}.{name} was set to {want:g} but reads back as {read!r}")

    def read(self, path):
        """A value, None if it cannot be read."""
        try:
            return self.plant.GetValue(path)
        except Exception:
            return None

    def read_settings(self, names):
        """{name: text} of EventController settings, "unreadable" for one that is not there."""
        values = {n: self.read(f"{CONTROLLER}.{n}") for n in names}
        return {n: UNREADABLE if v is None else str(v) for n, v in values.items()}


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


def state_of(content):
    """What is recorded of panels.csv: {rows, bytes, sha256}; the header alone counts as nothing."""
    return dict(rows=max(content.count(b"\n") - 1, 0), bytes=len(content), sha256=hashlib.sha256(content).hexdigest())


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


def altered(what):
    return Stop(f"outputs/panels.csv is not as this program wrote it: {what}. (Edited, or saved by Excel?)\nPlease put back an "
                "unchanged copy, or ask us before doing anything else.")


def check_unchanged(content, records):
    """Stops if panels.csv is not in the last recorded state or the one before.  The state with a new row is recorded before the
    row is written, so whenever the program is cut off the file is in one of the two."""
    state = state_of(content)
    if state in records[-2:] or (not records and not content):
        return
    if not records:
        raise Stop("outputs/panels.csv has rows, but outputs/run_log.txt and outputs/panels.meta.json have no record of them.\n"
                   "Please put both back as they were, or ask us before doing anything else.")
    lines, recorded, h = content.splitlines(keepends=True), {r["rows"]: r["sha256"] for r in records}, hashlib.sha256()
    for i, line in enumerate(lines):
        h.update(line)
        if (line != HEADER) if i == 0 else (i in recorded and h.hexdigest() != recorded[i]):
            raise altered(f"line {i + 1} differs from what was recorded")
    raise altered(f"it has {state['rows']} rows, but {records[-1]['rows']} were recorded")


def read_done(path, design, records, log):
    """(content, {(panel_id, t) of its rows}) of panels.csv, after checking it against the records.  A last line cut off by an
    interruption is removed."""
    try:
        with open(path, "rb") as f:
            raw = f.read()
    except FileNotFoundError:
        raw = b""
    except PermissionError:
        raise Stop(IN_USE)
    content = raw[:raw.rfind(b"\n") + 1]
    if content == HEADER:
        content = b""
    check_unchanged(content, records)
    if content != raw:
        try:
            with open(path, "r+b") as f:
                f.truncate(len(content))
        except PermissionError:
            raise Stop(IN_USE)
        log("The last line of panels.csv was not complete (interrupted while writing): removed, that row is run again")
    known, done = {key(r): r for r in design}, set()
    for i, r in enumerate(csv.reader(io.StringIO(content.decode("utf-8", errors="replace")))):
        d = dict(zip(COLUMNS, r))
        if i and not (len(r) == len(COLUMNS) and key(d) in known and key(d) not in done and to_number(d["NetRevenue"]) is not None
                      and all(d[c] == known[key(d)][c] for c in COLUMNS if c != "NetRevenue")):
            raise altered(f"line {i + 1} is not a row of the design, or is there twice")
        if i:
            done.add(key(d))
    return content, done


class Table:
    """panels.csv, open for appending during the whole session; every row is on disk before the next run starts.  The header
    comes with the first row; a file without any row is removed at the end.  state: that of the file, see check_unchanged."""

    def __init__(self, path, content, log):
        self.path, self.log = path, log
        try:
            self.f = open(path, "ab", buffering=0)
        except PermissionError:
            raise Stop(IN_USE)
        self.h, self.state = hashlib.sha256(content), state_of(content)
        log.record("rows", self.state)

    def add(self, row, value):
        line = (",".join(repr(value) if c == "NetRevenue" else row[c] for c in COLUMNS) + "\n").encode()
        if not self.state["bytes"]:
            line = HEADER + line
        h = self.h.copy()
        h.update(line)
        state = dict(rows=self.state["rows"] + 1, bytes=self.state["bytes"] + len(line), sha256=h.hexdigest())
        self.log.record("rows", state)               # first the record, then the row: see check_unchanged
        if self.f.write(line) != len(line):
            raise OSError("panels.csv: a row could not be written completely (disk full?)")
        os.fsync(self.f.fileno())
        self.h, self.state = h, state

    def check(self):
        """The file on disk is what was written."""
        with open(self.path, "rb") as f:
            if state_of(f.read()) != self.state:
                raise altered("it was changed while this program was running")

    def close(self):
        self.log.record("rows", self.state)
        self.f.close()
        if not os.path.getsize(self.path):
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


def write_meta(path, inputs, sessions, status, state, n_all, log):
    """panels.meta.json; state: that of panels.csv."""
    meta = dict(inputs, sessions=sessions, status=status, rows_expected=n_all, rows_done=state["rows"],
                rows_missing=n_all - state["rows"])
    if state["rows"]:
        meta["panels_csv"] = state
    write_json(path, meta, log)


def read_meta(path):
    """panels.meta.json, {} if it is not there or not readable (run_log.txt has the same records)."""
    try:
        meta = json.loads(text_of(path))
        return meta if isinstance(meta, dict) and isinstance(meta.get("sessions"), list) else {}
    except (OSError, ValueError):
        return {}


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
    """run_log.txt: messages, and records for the next start."""

    def __init__(self, path):
        self.path = path
        try:
            self.f = open(path, "a+b")
        except PermissionError:
            raise Stop("outputs/run_log.txt is open in another program. Please close it and start again.")
        self.f.seek(0)
        old = self.f.read()
        if old and not old.endswith(b"\n"):
            self.f.write(b"\n")                      # a line cut off by an interruption
        self.records = {"rows": [], "session": [], "inputs": []}
        for line in old.decode("utf-8", errors="replace").splitlines():
            m = re.match(r"\S+  RECORD (\w+) (\{.*\})$", line)
            if m and m.group(1) in self.records:
                try:
                    self.records[m.group(1)].append(json.loads(m.group(2)))
                except ValueError:
                    pass

    def __call__(self, message, screen=True, file=True):
        if screen:
            print(message, flush=True)
        if file:
            self.f.write(f"{now()}  {message}\n".encode("utf-8", errors="backslashreplace"))
            self.f.flush()

    def record(self, kind, data):
        self(f"RECORD {kind} {json.dumps(data)}", screen=False)
        os.fsync(self.f.fileno())


# ---------------------------------------------------------------- the work

def describe(row):
    return " ".join(f"{c} {row[c]}" for c in ("W", "R", "M1", "M2", "Q")) + f" CustomerLbd {row['CustomerLbd_min']} min"


def time_problem(got):
    """What is wrong with the simulation time of a run, or None."""
    if got.start is None or got.end is None:
        return (f"the simulation time is not a number (after the reset {got.times_read[0]}, at the end {got.times_read[1]}; None: "
                "it cannot be read)")
    if got.end <= got.start:
        return f"the simulation time did not advance (after the reset {got.times_read[0]}, at the end {got.times_read[1]})"
    return None


def run_row(sim, row, name, log, end_time=None):
    """The Result of a row, tried again once after a restart of Plant Simulation; None if both fail.  end_time: that of the
    verification runs; None during the verification, which looks at the times itself and stops at once on an input that
    cannot be compared (it would be the same in every row)."""
    for attempt in (1, 2):
        begin = time.monotonic()
        try:
            got = sim.run(row)
            if end_time is not None:
                problem = time_problem(got)
                if problem is None and got.end != end_time:
                    problem = f"stopped at simulation time {got.end:g}, not {end_time:g}"
                if problem:
                    raise RunError(f"{problem} (NetRevenue then {got.read}, not used)")
        except Stop:
            raise
        except Exception as e:
            log(f"{name}, attempt {attempt}: failed after {time.monotonic() - begin:.1f} s: {type(e).__name__}: {e}")
            if end_time is None and isinstance(e, NotUnderstood):
                raise Stop(f"INPUTS CANNOT BE READ BACK: {e}.\nNo new row was run. Please send back outputs/panels.meta.json and "
                           "outputs/run_log.txt; we adapt the program.", 2)
            sim.close()
            continue
        log(f"{name}: {describe(row)}: NetRevenue {got.read}, {time.monotonic() - begin:.1f} s, simulation time "
            f"{got.times_read[1]}", screen=False)
        return got
    return None


def first_start(sim, system, log):
    """Starts Plant Simulation and loads the model, with an explanation if that does not work."""
    running = system.pids()
    if running is None:
        log("Note: the list of running programs cannot be read on this PC. This program then never ends a Plant Simulation that "
            "hangs, but asks you.")
    if running:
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
    """The report of the verification runs (module text): same (as recorded), repeatable, time_problem (None: none), end_time."""
    log(f"Verification: {len(verify)} runs with a known result, then the first one again")
    rows, results = [], []
    for i, row in enumerate(verify + verify[:1], 1):
        got = run_row(sim, row, f"verification {i}", log)
        if got is None:
            raise Stop(f"Verification run {i} gave no result (see above), so nothing else was run. Please send back "
                       "outputs/run_log.txt.", 2)
        recorded = float(row["NetRevenue"])
        results.append(got)
        rows.append(dict({c: row[c] for c in ("W", "R", "M1", "M2", "Q", "CustomerLbd_sec")}, recorded=recorded, got=got.value,
                         same=abs(got.value - recorded) <= TOLERANCE, times_read=got.times_read))
        log(f"  {i:2d}  {describe(row)}: recorded {recorded:.0f}, now {got.read}"
            + ("" if rows[-1]["same"] else "   <-- DIFFERENT"))
    problem = next(filter(None, map(time_problem, results)), None)
    ends = sorted({r.end for r in results if r.end is not None})
    if problem is None and len(ends) > 1:
        problem = f"the runs ended at different simulation times ({', '.join(f'{x:g}' for x in ends)})"
    first, again = results[0], results[-1]
    return dict(same=all(r["same"] for r in rows), repeatable=(first.value, first.read) == (again.value, again.read),
                tolerance=TOLERANCE, time_problem=problem, end_time=None if problem else ends[0], runs=rows)


def explain(report):
    runs, bad = report["runs"], sum(not r["same"] for r in report["runs"])
    if report["repeatable"]:
        why = ("The model gives the same number each time, but not the recorded one. Likely reasons: another version of the "
               "model file,\nanother run length or random number setting saved in it, another Plant Simulation version, or "
               "recorded values that are\naverages over several replications.")
    else:
        why = (f"The same row run twice gave two different numbers ({runs[0]['got']!r} and {runs[-1]['got']!r}), so the random "
               "numbers change from run to run.\nLikely reasons: a random number setting of the model (variant or seeds, reset "
               "between runs), or another version of the\nmodel file.")
    return (f"VERIFICATION FAILED: {bad} of {len(runs)} runs do not give the recorded NetRevenue"
            + ("" if report["repeatable"] else ", and the model is not repeatable") + f". No new row was run.\n{why}\n"
            "Please do not change the model to make it fit. Send back outputs/panels.meta.json and outputs/run_log.txt, "
            "and tell us, as far as known:\n"
            "  - which copy of the model file this is;\n"
            "  - how the earlier data were produced: by a Python script, or inside Plant Simulation (by hand, ExperimentManager);\n"
            "  - how many replications one value stands for: a single run, or an average of several;\n"
            "  - which random number seed or variant was used, and whether it changed from run to run.")


def explain_times(report):
    return (f"SIMULATION TIME CHECK FAILED: {report['time_problem']}.\nThe NetRevenue values were right, but without one common "
            f"end time ({CONTROLLER}.SimTime) a run that stops too early\ncannot be noticed. No new row was run. Please send back "
            "outputs/panels.meta.json and outputs/run_log.txt.")


def eta(seconds):
    m = int(round(seconds / 60))
    end = datetime.datetime.now() + datetime.timedelta(seconds=seconds)
    return (f"{m // 60} h {m % 60:02d} min" if m >= 60 else f"{m} min") + f" left (until about {end:%Y-%m-%d %H:%M})"


def study(sim, todo, n_all, table, session, save, end_time, log):
    """Runs the rows; the number of failed ones."""
    failed, streak, recent = 0, 0, []
    for i, row in enumerate(todo, 1):
        begin = time.monotonic()
        got = run_row(sim, row, f"run {row['run']} (panel {row['panel_id']}, t {row['t']})", log, end_time)
        if got is None:
            failed, streak = failed + 1, streak + 1
            session["failed_rows"].append(dict(panel_id=row["panel_id"], t=row["t"], run=row["run"], time=now()))
            save()
            log("  this row stays missing")
            if streak >= MAX_FAILED:
                raise Stop(f"{MAX_FAILED} rows in a row failed, so something is wrong with Plant Simulation (licence?). The "
                           "finished rows are safe.\nOnce it works again, start this program again: it goes on where it stopped.")
        else:
            table.add(row, got.value)
            streak = 0
            session["rows_run"] += 1
        recent = (recent + [time.monotonic() - begin])[-50:]
        left = (n_all - table.state["rows"]) * sum(recent) / len(recent)  # all rows still missing, also with --limit
        log(f"[{table.state['rows']:4d}/{n_all}]  {recent[-1]:6.1f} s   {eta(left)}", file=False)
    return failed


def work(a, system, log):
    path, meta_path = os.path.join(OUT, "panels.csv"), os.path.join(OUT, "panels.meta.json")
    design_meta, design, verify = read_inputs()
    old = read_meta(meta_path)
    records = log.records["rows"] or ([old["panels_csv"]] if "panels_csv" in old else [])
    content, done = read_done(path, design, records, log)
    todo = [r for r in design if key(r) not in done]
    # What the rows were made with, and every earlier start: the log has it even if panels.meta.json could not be written.
    inputs = log.records["inputs"][-1] if log.records["inputs"] else {k: old[k] for k in INPUT_KEYS if k in old}
    sessions = {x["session"]: x for x in old.get("sessions", []) + log.records["session"]}
    sessions = [sessions[k] for k in sorted(sessions)]
    if sessions != old.get("sessions", []):
        log("panels.meta.json was missing or not up to date: its records are restored from run_log.txt")

    def same_as_before(now_with):
        for name, value in now_with.items():
            if done and inputs.get(name) != value:
                raise Stop(f"The finished rows were made with another {name.replace('_', ' ')} than now ({inputs.get(name)} then, "
                           f"{value} now).\nPlease use the same one for all rows.")

    same_as_before(dict(design=design_meta))
    if not todo:
        write_meta(meta_path, inputs, sessions, "complete", state_of(content), len(design), log)
        log(ALL_DONE)
        return 0
    model = os.path.abspath(a.model)
    if not os.path.isfile(model):
        raise Stop(f"The model file {os.path.basename(model)} is not there. Put it into this folder, or give its place:\n"
                   "    RUN.bat --model \"C:\\folder\\" + MODEL + "\"")
    what = dict(design=design_meta, model=dict(file=os.path.basename(model), bytes=os.path.getsize(model), sha256=sha_file(model)),
                plant_simulation=dict(prog_id=a.prog_id, version=system.version(a.prog_id)))
    same_as_before(what)
    if done:
        log(f"{len(done)} of {len(design)} rows are done already; going on with the others")
    session = dict(session=sessions[-1]["session"] + 1 if sessions else 1, start=now(), end=None, status=None, model=what["model"],
                   plant_simulation=what["plant_simulation"], verification=None, settings_read=None, starts=None,
                   rows_before=len(done), rows_run=0, failed_rows=[],
                   software=dict(python=platform.python_version(), pywin32=system.pywin32(), system=platform.platform()))
    sessions.append(session)
    log(f"Model {what['model']['file']}, sha256 {what['model']['sha256']}; {a.prog_id}, version "
        f"{what['plant_simulation']['version'] or 'not readable'}")
    table = Table(path, content, log)                # before the verification: a file that is in use shows now
    sim = PlantSim(system, model, a.prog_id, log, inputs.get("random_settings") if done else None)

    def save(status="running"):
        session.update(status=status, settings_read=sim.settings, starts=sim.starts)
        log.record("session", session)               # first the log: panels.meta.json may be open in another program
        write_meta(meta_path, inputs if done else what, sessions, status, table.state, len(design), log)

    status = "verification not finished"
    try:
        save(status)
        first_start(sim, system, log)
        session["verification"] = report = verification(sim, verify, log)
        save(status)
        if not (report["same"] and report["repeatable"]):
            status = "verification failed"
            raise Stop(explain(report), 2)
        if report["time_problem"]:
            status = "simulation time check failed"
            raise Stop(explain_times(report), 2)
        sim.check_random_again()
        what.update(random_settings=sim.random, end_time=report["end_time"])
        same_as_before(what)
        if not done or not log.records["inputs"]:
            log.record("inputs", what)
        log("Verification passed; the same row run twice gave exactly the same NetRevenue")
        status = "stopped"
        save()
        part = todo if a.limit is None else todo[:a.limit]
        failed = study(sim, part, len(design), table, session, save, report["end_time"], log)
        table.check()
        missing = len(design) - table.state["rows"]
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
            save(status)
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
