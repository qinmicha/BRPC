"""Checks of this folder with a stand-in for Plant Simulation.  From the repository root (a few seconds, one process):

    .venv/Scripts/python tools/plantsim_generate/test_generate.py

design      make_design.py gives the shipped files; panels_v512's checks pass (placeholder response, temporary); no response
            column; t is the place in the run order within the panel; levels and panels are spread evenly over the run order
stand-alone run_plantsim.py imports only the standard library and pywin32, parses as Python 3.8, all files are plain ASCII
inputs      the calls of a run are those of calib/project2_plantsim.PlantSimulationRunner on the same stand-in: order, values, types
            (whole numbers; CustomerLbd in seconds)
verify      a model with other numbers, or with random numbers that go on from run to run, stops before the first new row, with the
            random number settings on screen and in the meta file; so does a simulation time that is unreadable or not the same
full        an interrupted start, a cut-off last line and a second start give a complete file that passes panels_v512's checks,
            each row run once, inputs and responses in the right rows
faults      a run that hangs, a call that never returns, a run that stops early, a failing call and a value that is no number: run
            again after a restart; twice: the row stays missing, is reported, and the next start runs it; five in a row stop;
            a run that never starts, with the NetRevenue of the run before still there, writes nothing; a run that is over before
            it is seen running counts
refusals    another model file on the second start, a changed design file, a panels.csv changed by hand, a missing model, a wrong
            ProgID (the installed ones are named), a second copy running
locked      files open in another program: panels.csv stops before Plant Simulation starts; panels.meta.json is tried again, then
            left with a message, and the next start brings it up to date; Plant Simulation is closed whatever happens
RUN.bat     its text only: no change of folder, both ways to call Python with the full path, the hint if there is no Python

What this cannot show (it needs Plant Simulation and the model file): that the names .Models.Field.* and SimTime exist in the
model, that the recorded values come back, that an ended Plant Simulation really frees a blocked call, the name of its process, the
names of the random number settings, the time of a run, RUN.bat itself.
"""
import ast
import contextlib
import csv
import hashlib
import importlib.util
import io
import json
import shutil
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
        if path == FIELD + ".NetRevenue":
            return self.result
        if path == EC + ".SimTime" and self.w.sim_time != "unreadable":
            return self.sim_time if self.w.sim_time is None or self.sim_time == "0" else f"{86400 + len(self.w.runs)}"
        if path == EC + ".RandomNumbersVariant":
            return 1
        raise RuntimeError(f"unknown {path}")

    def Quit(self):
        self._call("Quit")
        self.w.running.discard(self.w.pid)


class World:
    """Stands for Windows (run_plantsim.Windows) and its Plant Simulation.  faults: {inputs: list of faults, one per run};
    sim_time: "unreadable" or "different" at the end of each run; hidden: the process list does not show our process."""

    def __init__(self, shift=0.0, drift=False, faults=None, installed="Tecnomatix.PlantSimulation.RemoteControl.24.4",
                 sim_time=None, hidden=False):
        self.sim_time, self.hidden, self.result = sim_time, hidden, 0.0
        self.shift, self.drift, self.faults, self.installed = shift, drift, faults or {}, installed
        self.calls, self.runs, self.running, self.pid, self.starts, self.ended = [], [], {7}, 100, 0, []
        self.killed = threading.Event()

    def fault(self, x):
        return self.faults[x].pop(0) if self.faults.get(x) else None

    def dispatch(self, prog_id):
        if prog_id != self.installed:
            raise OSError("invalid class string")
        self.pid, self.starts = self.pid + 1, self.starts + 1
        if not self.hidden:
            self.running.add(self.pid)
        return Plant(self)

    def prog_ids(self):
        return [self.installed]

    def version(self, prog_id):
        return "24.4.0.0"

    def pywin32(self):
        return "0"

    def pids(self):
        return set(self.running)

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
        m.POLL_S, m.TIMEOUT_S, m.GRACE_S, m.BEGIN_S, m.REPLACE_WAIT_S = 0.0, 0.05, 0.1, 0.03, 0.0
        yield m


def start(m, world, *args):
    """(exit code, printed text) of one start."""
    s = io.StringIO()
    with contextlib.redirect_stdout(s):
        code = m.main([str(a) for a in args], world)
    assert world.running == {7} and 7 not in world.ended, "our Plant Simulation is gone, the one already running is left alone"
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
    assert got == (value, "86400") and value == response(inputs(row))
    assert ("SetValue", FIELD + ".CustomerLbd", 60.0 * float(row["CustomerLbd_min"])) in w2.calls


def test_verify():
    for w, word in ((World(shift=1.0), "another version of the model file"), (World(drift=True), "random numbers change")):
        with folder() as m:
            code, text = start(m, w)
            assert code == 2 and "VERIFICATION FAILED" in text and word in " ".join(text.split()), text
            assert "how the earlier data were produced" in text and "replications" in text and "seed" in text
            assert "RandomNumbersVariant 1, IncrementVariantOnReset not readable" in text
            assert len(w.runs) == 13 and set(w.runs) == set(KNOWN) and not out(m).exists()
            k = meta(m)
            assert k["status"] == "verification failed" and k["rows_done"] == 0 and "panels_csv" not in k
            assert k["sessions"][0]["settings_read"]["RandomNumbersVariant"] == "1"
            (Path(m.HERE) / "DBCsystem_v3.spp").write_bytes(b"the right one")           # the failed start stays on record
            assert start(m, World(), "--limit", 1)[0] == 0
            a, b = meta(m)["sessions"]
            assert not a["verification"]["passed"] and b["verification"]["passed"] and a["model"] != b["model"] == meta(m)["model"]
    for how, word in (("unreadable", "could not be read after 13 of 13 runs"),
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
        assert code == 0 and v["verification"]["passed"] and v["verification"]["repeatable"] and len(w.runs) == 13
        assert v["settings_read"]["RandomNumbersVariant"] == "1" and "End" in v["settings_read"]["not_readable"]
        assert "RandomNumbersVariant 1" in text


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
        stale = dict(k, status="running", rows_done=3590, rows_missing=10, panels_csv=dict(bytes=1, sha256="old"))
        out(m, "panels.meta.json").write_text(json.dumps(stale))         # the last start ended before it wrote the meta file
        w4 = World()
        code, text = start(m, w4)
        assert code == 0 and "FINISHED" in text and w4.starts == 0, "nothing left to do: Plant Simulation is not started"
        assert meta(m) == k, "status, counts and sha256 are up to date again"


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
        assert "not finished after" in text and "ending it" in text and "stopped at simulation time 1234" in text
        assert len(w.ended) == 1 and w.starts == 1 + 1 + 5 + 2          # verification, study, one after each failed run
        failed = meta(m)["sessions"][0]["failed_rows"]
        assert [(f["panel_id"], f["t"]) for f in failed] == [(rows[6]["panel_id"], rows[6]["t"])]
        w = World()
        assert start(m, w, "--limit", 1)[0] == 0 and w.runs[13:] == [x[6]] and len(rows_of(m)) == 10
        w = World(faults={k: ["error", "error"] for k in x[10:20]})
        code, text = start(m, w)
        assert code == 1 and "5 rows in a row failed" in text and len(rows_of(m)) == 10 and len(w.runs) == 13 + 10
    with folder() as m:
        code, text = start(m, World(faults={k: ["error", "error"] for k in KNOWN}))
        assert code == 1 and "gave no result" in text and not out(m).exists()


def test_never_started():
    x = [inputs(r) for r in design()[:3]]
    with folder() as m:                                                 # NetRevenue is still that of the run before
        w = World(faults={x[1]: ["never", "never"], x[2]: ["quick", "quick"]})
        code, text = start(m, w, "--limit", 3)
        assert code == 3 and "did not start" in text and [inputs(r) for r in rows_of(m)] == [x[0], x[2]]
        assert [float(r["NetRevenue"]) for r in rows_of(m)] == [response(x[0]), response(x[2])]


def test_hidden_process():
    x = inputs(design()[0])
    with folder() as m:                                                 # our process is not known: the person ends it
        w = World(faults={x: ["blocked"]}, hidden=True)
        by_hand = threading.Timer(0.6, w.killed.set)
        by_hand.start()
        code, text = start(m, w, "--limit", 1)
        by_hand.cancel()
        assert code == 0 and "ends none" in text and "Task Manager" in text and not w.ended and len(rows_of(m)) == 1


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
        assert start(m, World(), "--limit", 1)[0] == 0 and meta(m)["rows_done"] == 5
        for mode in (0o000, 0o400):                                     # panels.csv not readable; readable, not writable
            out(m).chmod(mode)
            w = World()
            code, text = start(m, w)
            out(m).chmod(0o600)
            assert code == 1 and "panels.csv is open in another program" in text and w.starts == 0 and len(rows_of(m)) == 5
        with replace_fails(m, 10 ** 6, OSError):                        # another disk error: start() checks that Plant
            code, text = start(m, World(), "--limit", 1)                # Simulation is closed all the same
        assert code == 1 and "Unexpected error" in text and len(rows_of(m)) == 5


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
