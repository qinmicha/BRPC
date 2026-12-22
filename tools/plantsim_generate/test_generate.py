"""Checks of this folder with a stand-in for Plant Simulation.  From the repository root (a few seconds, one process):

    .venv/Scripts/python tools/plantsim_generate/test_generate.py

design      make_design.py gives the shipped files; panels_v512's checks pass (placeholder response, temporary); no response
            column; t is the place in the run order within the panel; levels and panels are spread evenly over the run order
stand-alone run_plantsim.py imports only the standard library and pywin32, parses as Python 3.8, all files are plain ASCII
inputs      the calls of a run are those of calib/project2_plantsim.PlantSimulationRunner on the same stand-in: order, values, types
            (whole numbers; CustomerLbd in seconds)
values      numbers and times as Plant Simulation may give them: numbers, texts, durations, Windows dates; doubtful ones refused
verify      a model with other numbers, or two different numbers for one row (also within the tolerance), stops before the first
            new row, settings on screen and in the meta file; so does a simulation time that is unreadable, empty, always zero or
            not the same
random      the random number settings are read at every start of Plant Simulation: other ones after a restart, during the
            verification or on a later day stop; unreadable ones are shown and must stay unreadable
read back   an input that was not taken fails the run; one that reads back as something unknown stops the verification
full        an interrupted start, a cut-off last line and a second start give a complete file that passes panels_v512's checks,
            each row run once, inputs and responses in the right rows
faults      a run that hangs, a call that never returns, a run that stops early, a failing call and a value that is no number: run
            again after a restart; twice: the row stays missing, is reported, and the next start runs it; five in a row stop;
            a run that never starts, with the NetRevenue of the run before still there, writes nothing; a run that is over before
            it is seen running counts
unchanged   a changed, removed or added row, an old copy or a missing panels.csv stops the next start, also when all rows are done
crash       the program killed before, while and after a row is written (a real process): no false alarm, the file is completed
ownership   the list of processes: failed is not empty; a Plant Simulation is ended only if both lists were read and one is new
locked      files open in another program: panels.csv stops before Plant Simulation starts; panels.meta.json is tried again, then
            left with a message, and the next start restores every session from the log, as when the file is lost; Plant
            Simulation is closed whatever happens
refusals    another model file on the second start, a changed design file, a panels.csv changed by hand, a missing model, a wrong
            ProgID (the installed ones are named), a second copy running
RUN.bat     its text only: no change of folder, both ways to call Python with the full path, the hint if there is no Python

What this cannot show (it needs Plant Simulation and the model file): that the names .Models.Field.* and SimTime exist in the
model and how their values come through, that the recorded values come back, that an ended Plant Simulation really frees a blocked
call, the name of its process, the names of the random number settings, the time of a run, RUN.bat itself.
"""
import ast
import contextlib
import csv
import datetime
import hashlib
import importlib.util
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
import threading
import types
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path[:0] = [str(HERE), str(ROOT)]

import make_design as D  # noqa: E402
from calib.recall import panels_v512 as P  # noqa: E402

FIELD, EC = ".Models.Field", ".Models.Field.EventController"
KNOWN = {tuple(int(r[c]) for c in D.X) + (float(r["CustomerLbd_sec"]),): float(r["NetRevenue"])
         for r in csv.DictReader(open(HERE / "verify_rows.csv", newline=""))}


def response(x: tuple) -> float:
    """The stand-in model's NetRevenue: the recorded one for a verification row, else a number that depends on every input."""
    return KNOWN.get(x, int(hashlib.sha256(repr(x).encode()).hexdigest()[:8], 16) / 1000.0)


class Plant:
    """The remote control object: the methods used, refusing what the real driver does not do."""

    def __init__(self, world):
        self.w, self.values, self.state, self.left, self.result = world, {}, "new", 0, world.result

    def _call(self, *a):
        self.w.calls.append(a)

    def SetVisible(self, v):
        self._call("SetVisible", v)

    def LoadModel(self, path):
        self._call("LoadModel", path)
        self.state = "loaded"

    def ResetSimulation(self, path):
        self._call("ResetSimulation", path)
        assert path == EC and self.state != "new"
        self.state, self.sim_time = "reset", "0"                         # NetRevenue is still that of the run before

    def SetValue(self, path, value):
        self._call("SetValue", path, value)
        assert self.state == "reset", "inputs are set after a reset"
        name = path[len(FIELD) + 1:]
        assert type(value) is (float if name == "CustomerLbd" else int) and name in D.X + ("CustomerLbd",)
        self.values[name] = value

    def StartSimulation(self, path, without_animation):
        self._call("StartSimulation", path, without_animation)
        assert path == FIELD and without_animation is True and self.state == "reset" and len(self.values) == 6
        x = tuple(self.values[c] for c in D.X) + (self.values["CustomerLbd"],)
        self.w.runs.append(x)
        fault = self.w.fault(x)
        if fault == "never":
            return
        self.state, self.result, self.sim_time = "started", response(x) + self.w.shift, "86400"
        if self.w.drift:
            self.result += len(self.w.runs)
        if len(self.w.runs) == 13:                                       # the first verification row once more
            self.result += self.w.again
        self.w.result = self.result
        if fault == "interrupt":
            raise KeyboardInterrupt
        if fault == "error":
            raise RuntimeError("call failed")
        if fault == "blocked":
            assert self.w.killed.wait(20), "nobody ended the blocked process"
            self.w.killed.clear()
            raise RuntimeError("the RPC server is unavailable")
        self.left = {"hang": 10 ** 9, "quick": 0}.get(fault, 1)
        if fault == "early":
            self.sim_time = "1234"
        if fault == "text":
            self.result = "n/a"

    def IsSimulationRunning(self):
        self.left -= 1
        return self.left >= 0

    def GetValue(self, path):
        name = path.rsplit(".", 1)[1]
        if path == FIELD + ".NetRevenue":
            return self.result
        if path == FIELD + "." + name and name in self.values:
            value = 2 if name == self.w.ignored and len(self.w.runs) >= 13 else self.values[name]
            return self.w.shown(name, value)
        if path == EC + ".SimTime" and self.w.sim_time != "unreadable":
            return {None: self.sim_time, "zero": "0", "empty": "", "different": self.sim_time if self.sim_time == "0" else
                    f"{86400 + len(self.w.runs)}"}[self.w.sim_time]
        if path == EC + ".RandomNumbersVariant":
            value = self.w.variants[min(self.w.starts, len(self.w.variants)) - 1]
            if value != "unreadable":
                return value + (len(self.w.runs) if self.w.moving else 0)
        raise RuntimeError(f"unknown {path}")

    def Quit(self):
        self._call("Quit")
        self.w.running.discard(self.w.pid)


class World:
    """Stands for Windows (run_plantsim.Windows) and its Plant Simulation.  shift: added to every NetRevenue; drift: one more in
    every run; again: added when the first verification row is run again; faults: {inputs: list of faults, one per run};
    sim_time: "unreadable", "empty", "zero" or "different" (in each run); variants: the random number setting at each start (the
    last one stays), "unreadable" possible; moving: it changes with every run; shown(name, value): how an input reads back;
    ignored: an input that stays 2 in the new rows; hidden: the process list does not show our process; lists: what happens to
    the process lists, one per call ("fails" or None), then always the last; foreign: Plant Simulations of other people, late:
    one more that they start together with our first."""

    def __init__(self, shift=0.0, drift=False, again=0.0, faults=None, installed="Tecnomatix.PlantSimulation.RemoteControl.24.4",
                 sim_time=None, variants=(1,), moving=False, shown=lambda name, value: value, ignored=None, hidden=False,
                 lists=(None,), late=None):
        self.sim_time, self.hidden, self.result, self.again = sim_time, hidden, 0.0, again
        self.variants, self.moving, self.shown, self.ignored = variants, moving, shown, ignored
        self.shift, self.drift, self.faults, self.installed = shift, drift, faults or {}, installed
        self.calls, self.runs, self.pid, self.starts, self.ended = [], [], 100, 0, []
        self.lists, self.late, self.foreign = list(lists), late, {7}
        self.running = set(self.foreign)
        self.killed = threading.Event()

    def fault(self, x):
        return self.faults[x].pop(0) if self.faults.get(x) else None

    def dispatch(self, prog_id):
        if prog_id != self.installed:
            raise OSError("invalid class string")
        self.pid, self.starts = self.pid + 1, self.starts + 1
        if not self.hidden:
            self.running.add(self.pid)
        if self.late is not None:
            self.foreign.add(self.late)
            self.running.add(self.late)
        return Plant(self)

    def prog_ids(self):
        return [self.installed]

    def version(self, prog_id):
        return "24.4.0.0"

    def pywin32(self):
        return "0"

    def pids(self):
        how = self.lists.pop(0) if len(self.lists) > 1 else self.lists[0]
        return None if how == "fails" else set(self.running)

    def kill(self, pid):
        self.ended.append(pid)
        self.running.discard(pid)
        self.killed.set()


@contextlib.contextmanager
def folder():
    """A copy of only what the colleague needs, in a temporary folder, with a stand-in model file; gives the module from there."""
    with tempfile.TemporaryDirectory() as d:
        for n in ("run_plantsim.py", "design.csv", "design_meta.json", "verify_rows.csv"):
            shutil.copy(HERE / n, d)
        (Path(d) / "DBCsystem_v3.spp").write_bytes(b"stand-in")
        spec = importlib.util.spec_from_file_location("run_plantsim_copy", Path(d) / "run_plantsim.py")
        m = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(m)
        m.POLL_S, m.TIMEOUT_S, m.GRACE_S, m.BEGIN_S, m.REPLACE_WAIT_S, m.QUIT_S = 0.0, 0.05, 0.1, 0.03, 0.0, 0.0
        yield m


def start(m, world, *args):
    """(exit code, printed text) of one start."""
    s = io.StringIO()
    with contextlib.redirect_stdout(s):
        code = m.main([str(a) for a in args], world)
    assert world.running == world.foreign and not world.foreign & set(world.ended), "ours is gone, those of others are left alone"
    return code, s.getvalue()


def out(m, name="panels.csv") -> Path:
    return Path(m.OUT) / name


def meta(m) -> dict:
    return json.loads(out(m, "panels.meta.json").read_text())


def rows_of(m) -> list:
    return list(csv.DictReader(open(out(m), newline=""))) if out(m).exists() else []


def inputs(r) -> tuple:
    return tuple(int(r[c]) for c in D.X) + (float(r["CustomerLbd_sec"]),)


def design() -> list:
    return list(csv.DictReader(open(HERE / "design.csv", newline="")))


def test_design():
    files = D.build()                                                   # build runs panels_v512's checks
    assert all(D.same(n, s) for n, s in files.items())
    rows = design()
    assert "NetRevenue" not in rows[0] and [int(r["run"]) for r in rows] == list(range(1, 3601))
    for p in "123":
        assert [int(r["t"]) for r in rows if r["panel_id"] == p] == list(range(1, 1201))
    for i in range(0, 3600, 600):                                       # 600 runs: about 33 of each panel and level
        n = [sum((r["panel_id"], r["CustomerLbd_min"]) == (p, f"{L}.0") for r in rows[i:i + 600]) for p in "123" for L in P.LEVELS]
        assert min(n) >= 15 and max(n) <= 55, n
    known = list(csv.DictReader(open(HERE / "verify_rows.csv", newline="")))
    physical = list(csv.DictReader(open(ROOT / P.PHYSICAL, newline="")))
    assert len(known) == 12 and all(k in physical and k["mode"] == "1" for k in known)
    assert sorted(float(k["CustomerLbd_min"]) for k in known) == sorted(2 * [float(L) for L in P.LEVELS])


def test_stand_alone():
    tree = ast.parse((HERE / "run_plantsim.py").read_text(), feature_version=(3, 8))
    names = {a.name.split(".")[0] for n in ast.walk(tree) if isinstance(n, ast.Import) for a in n.names}
    names |= {n.module.split(".")[0] for n in ast.walk(tree) if isinstance(n, ast.ImportFrom)}
    assert names - set(sys.stdlib_module_names) == {"win32com", "win32api"}, names
    for f in HERE.iterdir():
        if f.is_file():
            f.read_bytes().decode("ascii")


def test_run_bat():
    raw = (HERE / "RUN.bat").read_bytes()
    assert b"\n" not in raw.replace(b"\r\n", b""), "line ends of Windows"
    lines = raw.decode("ascii").splitlines()
    assert not any(x.split()[:1] in (["cd"], ["pushd"]) for x in lines), "cmd cannot change to a network folder (UNC)"
    assert 'py -3 "%~dp0run_plantsim.py" %*' in lines and 'python "%~dp0run_plantsim.py" %*' in lines
    labels = {x[1:] for x in lines if x.startswith(":")}
    assert labels == {x.split("goto ")[1] for x in lines if "goto " in x} == {"python", "none", "end"}
    assert any(x.startswith("echo") and "README.md" in x and "Python was not found" in x for x in lines) and lines[-1] == "pause"


def test_inputs():
    from calib import project2_plantsim as old
    row = design()[0]
    w = World()
    com = types.ModuleType("win32com.client")
    com.DispatchEx = w.dispatch
    package = types.ModuleType("win32com")
    package.client = com
    sys.modules.update({"win32com": package, "win32com.client": com})
    try:
        cfg = old.PlantSimConfig(model_path="m.spp", poll_interval_s=0.0)
        with old.PlantSimulationRunner(cfg) as r:
            value = r.evaluate_one([int(row[c]) for c in ("Q", "R", "W", "M1", "M2")], float(row["CustomerLbd_min"]))
    finally:
        del sys.modules["win32com"], sys.modules["win32com.client"]
    with folder() as m:
        w2 = World()
        sim = m.PlantSim(w2, "m.spp", m.PROG_ID, print)
        got = sim.run(row)
        sim.close()
    assert w2.calls == w.calls and [type(c[-1]) for c in w2.calls] == [type(c[-1]) for c in w.calls]
    assert (got.value, got.start, got.end) == (value, 0.0, 86400.0) and value == response(inputs(row))
    assert ("SetValue", FIELD + ".CustomerLbd", 60.0 * float(row["CustomerLbd_min"])) in w2.calls


def test_values():
    with folder() as m:
        for value, seconds in ((300, 300), (300.0, 300), ("300", 300), (" 300.0000 ", 300), ("300,5", 300.5), ("0", 0),
                               ("5:00.0000", 300), ("5:00", 300), ("90:00.0", 5400), ("1:05:00.25", 3900.25), ("0:30,5", 30.5),
                               ("30:00:00:00.0000", 2592000),
                               (datetime.timedelta(minutes=5), 300), (datetime.time(0, 5), 300),
                               (datetime.datetime(1899, 12, 30, 0, 5, tzinfo=datetime.timezone.utc), 300),
                               (datetime.datetime(1900, 1, 29), 2592000)):
            assert m.to_seconds(value) == seconds, value
        for value in (None, "", " ", "1,800", "a", "1:2:3:4:5", "5:61", "1:-5", "nan", "inf", float("nan"), float("inf"), True,
                      (300,), b"300"):
            assert m.to_seconds(value) is None, value
        assert m.to_number(3) == m.to_number("3") == m.to_number(3.0) == 3 and m.to_number("5:00") is None


def test_verify():
    for w, word in ((World(shift=1.0), "another version of the model file"), (World(drift=True), "random numbers change"),
                    (World(shift=-0.4, again=0.8), "0 of 13 runs do not give the recorded NetRevenue, and the model is not repeat"),
                    (World(again=1e-9), "not repeatable")):
        with folder() as m:
            code, text = start(m, w)
            assert code == 2 and "VERIFICATION FAILED" in text and word in " ".join(text.split()), text
            assert "how the earlier data were produced" in text and "replications" in text and "seed" in text
            assert "RandomNumbersVariant 1, IncrementVariantOnReset unreadable" in text
            assert len(w.runs) == 13 and set(w.runs) == set(KNOWN) and not out(m).exists()
            k = meta(m)
            assert k["status"] == "verification failed" and k["rows_done"] == 0 and "panels_csv" not in k
            assert k["sessions"][0]["settings_read"]["RandomNumbersVariant"] == "1"
            (Path(m.HERE) / "DBCsystem_v3.spp").write_bytes(b"the right one")           # the failed start stays on record
            assert start(m, World(), "--limit", 1)[0] == 0
            a, b = meta(m)["sessions"]
            assert a["status"] == "verification failed" and b["status"] == "incomplete" and (a["rows_run"], b["rows_run"]) == (0, 1)
            assert a["model"] != b["model"] == meta(m)["model"]
    for how, word in (("unreadable", "is not a number"), ("empty", "is not a number"), ("zero", "did not advance"),
                      ("different", "ended at different simulation times")):
        with folder() as m:
            w = World(sim_time=how)
            code, text = start(m, w)
            assert code == 2 and "SIMULATION TIME CHECK FAILED" in text and word in text and "VERIFICATION FAILED" not in text, text
            assert len(w.runs) == 13 and not out(m).exists() and meta(m)["status"] == "simulation time check failed"
            assert meta(m)["sessions"][0]["settings_read"]["RandomNumbersVariant"] == "1"
    with folder() as m:                                                 # recorded values are whole numbers: rounding passes
        w = World(shift=0.4)
        code, text = start(m, w, "--limit", 0)
        v = meta(m)["sessions"][0]
        assert code == 0 and v["verification"]["same"] and v["verification"]["repeatable"] and len(w.runs) == 13
        assert v["settings_read"]["RandomNumbersVariant"] == "1" and v["settings_read"]["End"] == "unreadable"
        assert "RandomNumbersVariant 1" in text and meta(m)["end_time"] == 86400


def test_random_settings():
    x = [inputs(r) for r in design()[:9]]
    word = "RANDOM NUMBER SETTINGS CHANGED"
    for after in (2, "unreadable"):                                      # another setting after a restart
        with folder() as m:
            w = World(variants=[1, after], faults={x[3]: ["error"]})
            code, text = start(m, w)
            assert code == 2 and word in text and len(rows_of(m)) == 3 and w.runs[13:] == x[:4] and w.starts == 2
            assert [v["RandomNumbersVariant"] for v in meta(m)["sessions"][0]["starts"]] == ["1", str(after)]
            w = World(variants=[after])                                  # and on another day, from the start
            code, text = start(m, w)
            assert code == 2 and word in text and not w.runs and len(rows_of(m)) == 3
            assert start(m, World(faults={x[5]: ["error"]}), "--limit", 6)[0] == 0 and len(rows_of(m)) == 9
    with folder() as m:                                                 # never readable: shown, and no reason to stop
        w = World(variants=["unreadable"], faults={x[1]: ["error"]})
        code, text = start(m, w, "--limit", 2)
        assert code == 0 and len(rows_of(m)) == 2 and w.starts == 2
        assert text.count("of the model: RandomNumbersVariant unreadable, IncrementVariantOnReset unreadable") == 2
    with folder() as m:                                                 # every run changes it
        w = World(moving=True)
        code, text = start(m, w)
        assert code == 2 and word in text and len(w.runs) == 13 and not out(m).exists()


def test_read_back():
    x = [inputs(r) for r in design()[:9]]
    zero = datetime.datetime(1899, 12, 30, tzinfo=datetime.timezone.utc)
    for shown in (lambda n, v: float(v), lambda n, v: str(v), lambda n, v: f"{int(v) // 60}:00.0000" if n == "CustomerLbd" else v,
                  lambda n, v: zero + datetime.timedelta(seconds=v) if n == "CustomerLbd" else v):
        with folder() as m:
            assert start(m, World(shown=shown), "--limit", 2)[0] == 0 and len(rows_of(m)) == 2
    for name in ("M1", "CustomerLbd"):                                   # an input that is not taken in the new rows
        with folder() as m:
            w = World(ignored=name)
            code, text = start(m, w, "--limit", 4)
            good = [k for k in x[:4] if name == "M1" and k[2] == 2]
            assert code == 3 and f"{name} was set to" in text and "but reads back as 2" in text
            assert [inputs(r) for r in rows_of(m)] == good and w.runs[13:] == good, "a run with a wrong input is not even started"
    with folder() as m:
        w = World(shown=lambda n, v: ("odd", v) if n == "CustomerLbd" else v)
        code, text = start(m, w)
        assert code == 2 and "INPUTS CANNOT BE READ BACK" in text and "type tuple" in text and not w.runs and w.starts == 1


def test_full():
    rows = design()
    with folder() as m:
        w = World(faults={inputs(rows[40]): ["interrupt"]})
        code, text = start(m, w)
        assert code == 1 and "Interrupted" in text and len(rows_of(m)) == 40 and meta(m)["rows_missing"] == 3560
        with open(out(m), "a", newline="") as f:
            f.write("3,14,1,12")                                        # the machine went down while writing
        w2 = World()
        code, text = start(m, w2, "--limit", 100)
        assert code == 0 and "not complete" in text and len(rows_of(m)) == 140 and meta(m)["status"] == "incomplete"
        w3 = World()
        code, text = start(m, w3)
        assert code == 0 and "all 3600 rows are done" in text
        ran = w.runs[13:-1] + w2.runs[13:] + w3.runs[13:]
        assert ran == [inputs(r) for r in rows], "each row once, in the run order"
        got = rows_of(m)
        assert out(m).read_text().splitlines()[0] == ",".join(P.COLUMNS)
        assert [{c: r[c] for c in P.COLUMNS if c != "NetRevenue"} for r in got] \
            == [{c: r[c] for c in P.COLUMNS if c != "NetRevenue"} for r in rows]
        assert all(float(r["NetRevenue"]) == response(inputs(r)) for r in got)
        bad, facts = P.check_frame(P.read_csv(out(m)))
        assert not bad and facts["rows"] == 3600 and facts["panels"] == ["1", "2", "3"] and not facts["extra_columns"], bad
        k = meta(m)
        assert k["status"] == "complete" and k["rows_missing"] == 0 and len(k["sessions"]) == 3
        assert k["design"]["design_seed"] == D.SEED and k["panels_csv"]["sha256"] == P.sha256_file(out(m))
        assert k["model"]["sha256"] == hashlib.sha256(b"stand-in").hexdigest()
        assert k["panels_csv"]["rows"] == 3600 and k["random_settings"]["RandomNumbersVariant"] == "1" and k["end_time"] == 86400
        stale = dict(k, status="running", rows_done=3590, rows_missing=10, panels_csv=dict(bytes=1, sha256="old"))
        out(m, "panels.meta.json").write_text(json.dumps(stale))         # the last start ended before it wrote the meta file
        w4 = World()
        code, text = start(m, w4)
        assert code == 0 and "FINISHED" in text and w4.starts == 0, "nothing left to do: Plant Simulation is not started"
        assert meta(m) == k, "status, counts and sha256 are up to date again"
        whole = out(m).read_text()                                       # all rows there, one revenue changed: not accepted
        lines = whole.splitlines()
        lines[1800] = lines[1800].replace(lines[1800].split(",")[8], "1.0")
        out(m).write_text("\n".join(lines) + "\n")
        code, text = start(m, World())
        assert code == 1 and "line 1801 differs from what was recorded" in text and "FINISHED" not in text and meta(m) == k


def test_faults():
    rows = design()
    x = [inputs(r) for r in rows]
    with folder() as m:
        faults = {x[0]: ["hang"], x[1]: ["blocked"], x[2]: ["early"], x[3]: ["error"], x[4]: ["text"], x[6]: ["hang", "early"]}
        w = World(faults=faults)
        code, text = start(m, w, "--limit", 10)
        got = rows_of(m)
        assert code == 3 and [r["t"] for r in got] == [r["t"] for i, r in enumerate(rows[:10]) if i != 6]
        assert all(float(r["NetRevenue"]) == response(inputs(r)) for r in got)
        assert "not finished after" in text and "ended it" in text and "stopped at simulation time 1234" in text
        assert len(w.ended) == 1 and w.starts == 1 + 5 + 2              # the first, one after each failed run
        failed = meta(m)["sessions"][0]["failed_rows"]
        assert [(f["panel_id"], f["t"]) for f in failed] == [(rows[6]["panel_id"], rows[6]["t"])]
        w = World()
        assert start(m, w, "--limit", 1)[0] == 0 and w.runs[13:] == [x[6]] and len(rows_of(m)) == 10
        w = World(faults={k: ["error", "error"] for k in x[10:20]})
        code, text = start(m, w)
        assert code == 1 and "5 rows in a row failed" in text and len(rows_of(m)) == 10 and len(w.runs) == 13 + 10
    with folder() as m:
        code, text = start(m, World(faults={k: ["error", "error"] for k in KNOWN}))
        assert code == 2 and "gave no result" in text and not out(m).exists()


def test_never_started():
    x = [inputs(r) for r in design()[:3]]
    with folder() as m:                                                 # NetRevenue is still that of the run before
        w = World(faults={x[1]: ["never", "never"], x[2]: ["quick", "quick"]})
        code, text = start(m, w, "--limit", 3)
        assert code == 3 and "did not start" in text and [inputs(r) for r in rows_of(m)] == [x[0], x[2]]
        assert [float(r["NetRevenue"]) for r in rows_of(m)] == [response(x[0]), response(x[2])]


def test_ownership():
    x = inputs(design()[0])
    for how in (dict(hidden=True), dict(late=8), dict(lists=["fails"]), dict(lists=[None, "fails", None]),
                dict(lists=[None, "fails", None], hidden=True), dict(lists=[None, None, "fails", None])):
        with folder() as m:                                             # ours is not known for sure: the person ends it
            w = World(faults={x: ["blocked"]}, **how)
            by_hand = threading.Timer(0.6, w.killed.set)
            by_hand.start()
            code, text = start(m, w, "--limit", 1)
            by_hand.cancel()
            assert code == 0 and "ends none" in text and "Task Manager" in text and not w.ended, (how, text)
            assert len(rows_of(m)) == 1
            assert ("cannot be read on this PC" in text) == (how == dict(lists=["fails"]))
    with folder() as m:                                                 # known, but the list cannot be read when it hangs
        w = World(faults={x: ["blocked"]}, lists=[None, None, None, "fails"])
        by_hand = threading.Timer(0.6, w.killed.set)
        by_hand.start()
        assert start(m, w, "--limit", 1)[0] == 0 and not w.ended
        by_hand.cancel()
        for out_, code, want in (('"System","4","x","0","1 K"\n"PlantSimulation.exe","12","x","1","9 K"\n', 0, {12}),
                                 ('"System","4","x","0","1 K"\n', 0, set()), ("", 0, None), ("ERROR: refused\n", 1, None),
                                 ('"System","4","x","0","1 K"\n', 1, None), (OSError("no such program"), 0, None),
                                 (subprocess.TimeoutExpired("tasklist", 60), 0, None)):
            def run(*a, **k):
                if isinstance(out_, Exception):
                    raise out_
                return types.SimpleNamespace(stdout=out_, returncode=code)
            real, m.subprocess.run = m.subprocess.run, run
            try:
                assert m.Windows().pids() == want, (out_, code)
            finally:
                m.subprocess.run = real


def test_unchanged():
    with folder() as m:
        assert start(m, World(), "--limit", 3)[0] == 0
        old = out(m).read_text()
        assert start(m, World(), "--limit", 3)[0] == 0
        good = out(m).read_text()
        lines = good.splitlines(keepends=True)

        def other(i):
            r = lines[i].split(",")
            return "".join(lines[:i] + [",".join(r[:8] + ["123.0"] + r[9:])] + lines[i + 1:])
        for changed, word in ((other(2), "line 3 differs"), (other(6), "line 7 differs"),
                              ("".join(lines[:6]), "it has 5 rows, but 6"), ("".join(lines[:3] + lines[4:]), "line 4 differs"),
                              (old, "it has 3 rows, but 6"), (good[:-1], "it has 5 rows"), (None, "it has 0 rows"),
                              (good.replace("\n", "\r\n"), "line 1 differs")):
            out(m).unlink()
            if changed is not None:
                out(m).write_bytes(changed.encode())
            w = World()
            code, text = start(m, w)
            assert code == 1 and "not as this program wrote it" in text and word in text and w.starts == 0, (word, text)
            assert changed is None or out(m).read_bytes() == changed.encode(), "left as found"
            out(m).write_text(good)
        out(m, "run_log.txt").rename(out(m, "kept"))                      # the log is lost: the meta file has the last state
        out(m).write_text(other(2))
        assert "not as this program wrote it" in start(m, World())[1]
        out(m).write_text(good)
        assert start(m, World(), "--limit", 1)[0] == 0 and len(rows_of(m)) == 7 and len(meta(m)["sessions"]) == 3
        out(m, "run_log.txt").unlink()
        out(m, "panels.meta.json").unlink()
        code, text = start(m, World())
        assert code == 1 and "have no record of them" in text


def test_crash():
    if not hasattr(os, "fork"):
        print("   (not run: needs fork)")
        return
    rows = design()

    class Disk:
        """panels.csv, and the machine that goes down at its n-th row."""

        def __init__(self, f, n, how):
            self.f, self.left, self.how = f, n, how

        def write(self, data):
            self.left -= 1
            if self.left == 0:
                self.f.write({"before": b"", "during": data[:-7], "after": data}[self.how])
                os._exit(9)
            return self.f.write(data)

        def __getattr__(self, name):
            return getattr(self.f, name)
    for how, n in (("before", 1), ("during", 1), ("after", 1), ("before", 4), ("during", 4), ("after", 4)):
        with folder() as m:
            for k in range(2):                                          # twice in a row: also after a start that was cut off itself
                child = os.fork()
                if child == 0:
                    try:
                        m.Table = type("Table", (m.Table,), dict(__init__=lambda self, *a, real=m.Table.__init__: (
                            real(self, *a), setattr(self, "f", Disk(self.f, n, how)))[0]))
                        start(m, World())
                    finally:
                        os._exit(1)
                assert os.waitstatus_to_exitcode(os.waitpid(child, 0)[1]) == 9
            with open(out(m, "run_log.txt"), "a") as f:
                f.write("2026-12-21T00:00:00+00:00  RECORD rows {\"rows\": 99")      # and a cut-off line in the log
            code, text = start(m, World(), "--limit", 2)
            assert any(x.endswith('{"rows": 99') for x in out(m, "run_log.txt").read_text().splitlines()), "a line of its own"
            want = 2 * (n if how == "after" else n - 1) + 2
            assert code == 0 and "not as this program wrote it" not in text and len(rows_of(m)) == want, (how, n, text)
            assert [inputs(r) for r in rows_of(m)] == [inputs(r) for r in rows[:want]]
            assert all(float(r["NetRevenue"]) == response(inputs(r)) for r in rows_of(m))
            k = meta(m)
            assert [a["verification"]["same"] for a in k["sessions"]] == [True] * 3
            assert k["panels_csv"]["sha256"] == P.sha256_file(out(m))


@contextlib.contextmanager
def replace_fails(m, times, error=PermissionError):
    """os.replace fails that many times (another program has the file open)."""
    real, left = m.os.replace, [times]

    def replace(a, b):
        left[0] -= 1
        if left[0] >= 0:
            raise error("in use")
        real(a, b)
    m.os.replace = replace
    try:
        yield
    finally:
        m.os.replace = real


def test_locked():
    with folder() as m:
        with replace_fails(m, 3):                                       # for a moment: nothing is lost
            code, text = start(m, World(), "--limit", 2)
        assert code == 0 and "could not be updated" not in text and meta(m)["rows_done"] == 2
        with replace_fails(m, 10 ** 6):                                 # all the time: the rows count, the next start updates it
            code, text = start(m, World(), "--limit", 2)
        assert code == 0 and "panels.meta.json is open in another program" in text and len(rows_of(m)) == 4
        assert meta(m)["rows_done"] == 2 and not list(Path(m.OUT).glob("*.tmp"))
        code, text = start(m, World(), "--limit", 1)
        assert code == 0 and "restored from run_log.txt" in text and meta(m)["rows_done"] == 5
        assert [(a["session"], a["rows_run"], a["verification"]["same"]) for a in meta(m)["sessions"]] \
            == [(1, 2, True), (2, 2, True), (3, 1, True)], "the session whose meta file could not be written is there"
        k = meta(m)
        out(m, "panels.meta.json").unlink()
        assert start(m, World(), "--limit", 0)[0] == 0 and meta(m)["sessions"][:3] == k["sessions"]
        assert {n: meta(m)[n] for n in m.INPUT_KEYS} == {n: k[n] for n in m.INPUT_KEYS}
        for mode in (0o000, 0o400):                                     # panels.csv not readable; readable, not writable
            out(m).chmod(mode)
            w = World()
            code, text = start(m, w)
            out(m).chmod(0o600)
            assert code == 1 and "panels.csv is open in another program" in text and w.starts == 0 and len(rows_of(m)) == 5
        with replace_fails(m, 10 ** 6, OSError):                        # another disk error: start() checks that Plant
            code, text = start(m, World(), "--limit", 1)                # Simulation is closed all the same
        assert code == 1 and "Unexpected error" in text and len(rows_of(m)) == 5


    with folder() as m:                                                 # a failed verification that only the log has
        with replace_fails(m, 10 ** 6):
            assert start(m, World(shift=1.0))[0] == 2 and not out(m, "panels.meta.json").exists()
        assert start(m, World(), "--limit", 1)[0] == 0
        a, b = meta(m)["sessions"]
        assert a["status"] == "verification failed" and len(a["verification"]["runs"]) == 13 and not a["verification"]["same"]
        assert b["verification"]["same"]


def test_refusals():
    with folder() as m:
        assert start(m, World(), "--limit", 3)[0] == 0
        here = Path(m.HERE)
        (here / "DBCsystem_v3.spp").write_bytes(b"another")
        w = World()
        code, text = start(m, w)
        assert code == 1 and "another model than now" in text and not w.runs
        (here / "DBCsystem_v3.spp").write_bytes(b"stand-in")
        good = out(m).read_text()
        for changed in (good.replace("300.0,5.0", "300,5"), good + good.splitlines()[1] + "\n", good.replace("NetRevenue", "Net")):
            out(m).write_text(changed)
            code, text = start(m, World())
            assert changed != good and code == 1 and "not as this program wrote it" in text and out(m).read_text() == changed
        out(m).write_text(good)
        held = m.lock(str(out(m, "lock")))
        code, text = start(m, World())
        held.close()
        assert code == 1 and "already running" in text
        assert start(m, World(), "--limit", 1)[0] == 0 and len(rows_of(m)) == 4
        s = (here / "design.csv").read_text()
        (here / "design.csv").write_bytes(s.replace("\n", "\r\n").encode())             # line ends of Windows: the same file
        assert start(m, World(), "--limit", 1)[0] == 0
        (here / "design.csv").write_text(s.replace("300.0", "300"))
        code, text = start(m, World())
        assert code == 1 and "not the file that was sent" in text
    with folder() as m:
        code, text = start(m, World(installed="Tecnomatix.PlantSimulation.RemoteControl.25.1"))
        assert code == 1 and "RUN.bat --prog_id Tecnomatix.PlantSimulation.RemoteControl.25.1" in text and not out(m).exists()
        code, text = start(m, World(), "--model", "nowhere.spp")
        assert code == 1 and "nowhere.spp is not there" in text
        if importlib.util.find_spec("win32com") is None:                 # the real Windows class, without pywin32
            s = io.StringIO()
            with contextlib.redirect_stdout(s):
                assert m.main([]) == 1
            assert "-m pip install pywin32" in s.getvalue() and not out(m).exists()


if __name__ == "__main__":
    for name, f in list(globals().items()):
        if name.startswith("test_"):
            f()
            print("ok", name, flush=True)
