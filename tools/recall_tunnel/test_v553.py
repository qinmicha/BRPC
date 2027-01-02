"""Checks of v5.53.  python -m tools.recall_tunnel.test_v553 [--long] [--path FOLDER]   Nothing here opens a test file: --path rehearses choice, freeze, test and report in a copy of the repository under FOLDER, beside a zip that is made
of TRAIN files under the test's names."""
from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path

import numpy as np

os.environ["V553_CHECKS"] = "1"
from . import arms as A                                   # noqa: E402
from . import data, gate, model as M, scores as C, streams as S          # noqa: E402

POSE = dict(regime_jumps_multi="regime_jumps_single", **{f"loads_hatch_mix_{k}_run_{n}": f"loads_hatch_mix_{k}_run_{m}" for k in ("slow", "fast") for n, m in ((3, 1), (4, 2), (5, 1))},
            **{f"actuators_random_walk_{n}": f"actuators_random_walk_{2 + (n - 9) % 7}" for n in range(9, 17)})
CELL, LONG = "square4", False                             # the cell of the rehearsal; the adapter's identity on a whole stream, not on its first 120 batches
bad = []


def ok(what: str, good) -> None:
    print(("ok    " if good else "FAIL  ") + what, flush=True)
    bad.extend([] if good else [what])


def refused(f, word: str = "") -> bool:
    try:
        f()
    except SystemExit as e:
        return word in str(e)
    return False


def unfit(f, word: str) -> bool:
    try:
        f()
    except data.Unfit as e:
        return word in str(e)
    return False


def parts() -> None:
    f, g = M.Tunnel(), np.random.default_rng(1)
    x, th = g.random((7, 1)), g.uniform(0, 3, (5, 1))
    ok("the unit follows the plant evaluation's rule", abs(M.unit() / M.UNIT - 1) < 0.005)
    ok("the simulator: 32 bits, derivative, parts", np.allclose(f.ysim(x, th), f.ysim32(x, th), atol=1e-5) and np.allclose(f.jacobian(x, th)[:, :, 0], (f.ysim(x, th + 1e-6) - f.ysim(x, th)) / 1e-6, atol=1e-5) and np.allclose(f.own_parts(x, th)[:, 0], f.parts(x, th[:, 0])[0][0]))
    ok("the projection finds theta", abs(M.projection(x, f.ysim(x, np.array([1.3]))[0]) - 1.3) < 1e-9)
    t = np.cumsum(g.uniform(0.2, 0.4, 300))
    u = g.random(300)
    a, b = M.lagged(u, t), M.lagged(np.append(u[:200], g.random(100)), t)
    ok("the lag uses no later row", np.array_equal(a[:200], b[:200]) and not np.array_equal(a[200:], b[200:]))
    ok("the map of the hatch angle is the fitted one", np.allclose(S.fitted(), S.MAP, atol=1e-4))
    i = S.drawn(100, 1723, 8, 20, g)
    ok("rows of a batch: in order, inside, none twice", (np.diff(i.ravel()) > 0).all() and i.min() >= 100 and i.max() < 1723)
    for c in S.CELLS:
        st = S.trial(S.Unit(c, 58900))
        n = sum(k for _, k, _ in st.info["segments"])
        ok(f"{c}: every batch belongs to a segment of at least 6", len(st.X) == n and min(k for _, k, _ in st.info["segments"]) >= 6)
    runs = [data.train(n) for n in S.SCENES["square"].train]
    n, flip = [len(S.stretches("square", r)) for r in runs], runs[1]._replace(hatch=45.0 - runs[1].hatch)
    a, b = S.built("square4", runs, 58900), S.built("square4", [runs[0], flip], 58900)
    first = sum(m for _, m, _ in a.info["segments"][:n[0] - 1])
    ok("a join at the same hatch position is no change and no return", len(a.info["segments"]) == sum(n) - 1 and a.info["segments"][n[0] - 1] == (first, 16, 1) and a.info["kinds"].count("return") == sum(n) - 3 and len(a.info["mr"].segments) == sum(n) - 1
       and a.info["mr"].segments[n[0] - 1]["len"] == 16 and [v["n_in_seg"] for v in a.info["mr"].batches[first:first + 17]] == [*range(1, 17), 1])
    ok("a join at another position is a change, and the rows are the same", len(b.info["segments"]) == sum(n) and np.array_equal(a.X, b.X))
    early = runs[0]._replace(hatch=np.where(np.arange(len(runs[0].x)) < 300, 45.0, np.where(np.arange(len(runs[0].x)) < 1150, 0.0, runs[0].hatch + 45.0 * (runs[0].hatch == 0) * (np.arange(len(runs[0].x)) < 1223))))
    ok("the zero's rows end before the first scored one", min(c[0] for c in S.stretches("square", early)) >= 1000 and all(min(c[0] for c in S.stretches(k, data.train(v.train[0]))) >= v.zero[1] for k, v in S.SCENES.items()))
    keep, S.stretches = S.stretches, lambda *_: [(999, 2300, 8)]
    try:
        ok("a stretch inside the zero's rows is refused", unfit(lambda: S.built("square4", runs, 58900), "rows of the zero"))
    finally:
        S.stretches = keep
    ok("names: a test file, an unknown file, a path are refused as train files", all(refused(lambda: data.train(n), "no train file") for n in ("regime_jumps_multi", "x", "../raw/wt_walks_v1")))
    ok("the study's seeds are refused here, and seeds of nobody", refused(lambda: S.trial(S.Unit("jumps4", 58000)), "study") and refused(lambda: S.trial(S.Unit("jumps4", 1)), "neither"))
    ok("the real test is closed", refused(lambda: gate.test("regime_jumps_multi", "x"), "not been opened") and not gate.INTO.exists())


def same(a, b) -> bool:
    if isinstance(a, dict):
        return isinstance(b, dict) and a.keys() == b.keys() and all(same(a[k], b[k]) for k in a)
    if isinstance(a, (list, tuple)):
        return type(a) == type(b) and len(a) == len(b) and all(map(same, a, b))
    if isinstance(a, np.ndarray):
        return a.dtype == b.dtype and np.array_equal(a, b, equal_nan=a.dtype.kind == "f")
    return a == b or (isinstance(a, float) and isinstance(b, float) and a != a and b != b)


def simulator() -> None:
    """The early studies' code through the adapter: their own simulator gives their own numbers, and no other one is left in a run on the tunnel."""
    import torch

    from calib.recall import driver
    from tools.recall_matched import streams as S52

    from . import adapter
    st, kept, run, calls = S52.make(S52.Unit("exact4", 57930), batches=0 if LONG else 120), [], driver.run_pass, {}

    def watched(*a, **k):
        rows, searches, labels, meta = run(*a, **k)
        kept.append((rows, searches, labels, {q: meta[q] for q in ("audit", "detected_taus", "true_taus", "T", "pfdiag")}))
        return rows, searches, labels, meta

    def form(k, f):
        def g(*a, **b):
            calls[k] = calls.get(k, 0) + 1
            return f(*a, **b)
        return staticmethod(g)

    def under(sim):
        with adapter.under(sim):
            return A.A52.family(st, A.A52.DETECTOR)
    forms = {k: getattr(adapter.Early, k) for k in ("torch", "curves", "rows", "one", "truth")}
    driver.run_pass = watched
    try:
        a, b = A.A52.family(st, A.A52.DETECTOR), under(type("Seen", (), {k: form(k, f) for k, f in forms.items()}))
    finally:
        driver.run_pass = run
    ok(f"adapter: with the early simulator a v5.52 stream has the same rows, searches, labels and diagnostics, bit for bit ({len(st.X)} batches)", same(kept[0], kept[1]) and same(a[0], b[0]) and same(*({k: v for k, v in r[1].items() if k != "seconds"} for r in (a, b))))
    ok("adapter: every form was asked", {*calls} == {*forms})
    for k in ("torch", "curves", "rows"):
        c = under(type("Off", (), {q: staticmethod((lambda *v, f=f: f(*v) * (1 + 1e-12)) if q == k else f) for q, f in forms.items()}))
        ok(f"adapter: the comparison sees a {k} that is off by 1e-12", not same(a[0], c[0]))
    ok("adapter: afterwards the code is the old one", same(a[0], A.A52.family(st, A.A52.DETECTOR)[0]))
    st, sines = S.trial(S.Unit("square4", 58901)), (np.sin, torch.sin)

    def none(*a, **k):
        raise RuntimeError("a sine")
    np.sin = torch.sin = none
    try:
        r = [A.family(st, g)[0] for g in A.READINGS]
        ok("adapter: no sine is computed in a run on the tunnel", refusedby(lambda: np.sin(1.0)))
    finally:
        np.sin, torch.sin = sines
    mr = st.info["mr"]
    for v in mr.batches:
        v["f"] = v["f"] * 0 + 7.0
    mr.f_grid = mr.f_grid * 0 + np.arange(len(mr.f_grid))[:, None]
    ok("recall: the noiseless curves enter no estimate and no forecast", same(r, [A.family(st, g)[0] for g in A.READINGS]))
    for v in mr.batches:
        v["th"], v["phi"], v["reg"] = 1.0 + 0.01 * v["n_in_seg"], v["phi"] + v["n_in_seg"], 0
    q = [A.family(st, g)[0] for g in A.READINGS]
    ok("recall: no arm but the oracle reads the truth", all({k for k in a if not same(a[k], b[k])} == {"Oracle"} for a, b in zip(r, q)))
    S.trial.cache_clear()                                 # its stream was spoiled here


def refusedby(f) -> bool:
    try:
        f()
    except RuntimeError:
        return True
    return False


def methods() -> None:
    from dataclasses import replace
    st, cut, name = S.trial(S.Unit("square4", 58902)), 60, "B-BRPC-F 16384 h 0.05 noise 0.25"          # the future: batches from `cut` on get other responses
    Y = st.Y.copy()
    Y[cut:] = Y[cut:][::-1]
    mr = replace(st.info["mr"], batches=[dict(b, y=Y[min(t, len(Y) - 1)]) for t, b in enumerate(st.info["mr"].batches)])
    other = replace(st, Y=Y, s2=S.S5.noise(st.fam, st.X, Y), info=dict(st.info, mr=mr))
    past = lambda p, q: p["theta"][:cut] == q["theta"][:cut] and p["theta"] != q["theta"] and ("se" not in p or p["se"][:cut - 1] == q["se"][:cut - 1])
    for g in A.READINGS:
        p, q = A.family(st, g)[0], A.family(other, g)[0]
        ok(f"recall, {g}: no later batch enters", all(past(p[k], q[k]) for k in p))
        ok(f"BRPC, {g}: no later batch enters", past(A.paper(st, name, 5, g == A.GIVEN), A.paper(other, name, 5, g == A.GIVEN)))
        ok(f"POP, {g}: no later batch enters", past(A.pop(st, A.POP, g == A.GIVEN), A.pop(other, A.POP, g == A.GIVEN)))
    ok("the setting is v5.52's", (A.A52.DETECTOR, A.A52.FORM, tuple(A.A52.SETTING)) == ("BOCPD", "mixed", (1.3, 10.0, 3)))
    seg, kinds = [(0, 4, 0), (4, 3, 1), (7, 5, 0)], ["first", "first", "return"]
    v = C.by_segment(np.arange(12.0), kinds, seg)
    ok("places: by hand", same({k: x.tolist() for k, x in v.items()}, dict(EARLY=[np.nan, np.nan, 7.5], LATE=[np.nan, np.nan, 10.0], FIRST=[np.nan, 4.5, np.nan], ALL=[1.5, 5.0, 9.0])) and C.met([5, 9], seg) == (1, 2, 2))
    ok("forecast: by hand", abs(C.forecast([(np.arange(1.0, 12), kinds, seg)], True) - np.sqrt(7.5) * M.UNIT) < 1e-12 and abs(C.forecast([(np.arange(1.0, 12), kinds, seg)], False) - np.sqrt(6.0) * M.UNIT) < 1e-12)
    g = C.ratio([(np.arange(1.0, 9), 2 * np.arange(1.0, 9), "jumps")])
    ok("a ratio of 1/2 is 1/2, with its interval", abs(g["ratio"] - 0.5) < 1e-12 and abs(g["low"] - 0.5) < 1e-9 and abs(g["high"] - 0.5) < 1e-9)


def rules() -> None:
    """The choice by the report's score, and what a choice, a job and a report refuse."""
    import tempfile
    from types import SimpleNamespace

    from . import report
    from . import run_v553 as R
    a, names = SimpleNamespace(draws=1, choice=2, cells="square4"), R.START[:3]
    seeds, kept = list(R.seeds(a)[1]), (R.stream, A.paper, R.START, R.ROUNDS)
    off = dict(zip(names, ((1.0, 9.0), (4.0, 4.5), (0.1, 0.1))))          # the first has the lower geometric mean, the second the lower arithmetic one, the third breaks down
    R.stream = lambda c, s: SimpleNamespace(seed=s, digest=f"d{s}", theta=np.zeros((9, 1)), info=dict(kinds=["first", "first", "return"], segments=[(0, 3, 0), (3, 3, 1), (6, 3, 0)]))
    A.paper = lambda st, c, seed, given: dict(theta=[off[c][seeds.index(seed)]] * 9, broke=[(1, "x")] if c == names[2] and seed == seeds[1] else [])
    R.START, R.ROUNDS = names, 0
    try:
        with tempfile.TemporaryDirectory() as d:
            d, q = Path(d), R.chosen("square4", a)
            (d / "choice_square4.json").write_text(json.dumps(q))
            ok("choice: the lowest arithmetic mean, the report's score, and not one that broke down, which is named", R.pick(a, d) == {"square4": {g: names[1] for g in A.READINGS}} and q["detected"]["broke"] == {names[2]: [seeds[1]]} and abs(q["detected"]["table"][names[0]]["posterior mean"]["all draws"] - 5.0 * C.SCALE) < 1e-12)
            (d / "choice_square4.json").write_text(json.dumps(dict(q, seeds=seeds[:1])))
            R.rebuilt(a, d)
            other = R.stream
            R.stream = lambda c, s: SimpleNamespace(**dict(vars(other(c, s)), digest="e"))
            ok("freeze: a choice made on other streams is refused", refused(lambda: R.rebuilt(a, d), "other streams"))
            R.stream = other
            ok("choice: other draws than the intended ones are refused", refused(lambda: R.pick(a, d), "is not the choice"))
            T, seg, pick = 9, [[0, 3, 0], [3, 3, 1], [6, 3, 0]], {g: "x" for g in A.READINGS}
            run = lambda arm: dict(theta=[1.0] * T, **({} if arm == A.BRPC else dict(se=[1.0] * (T - 1))))
            rec = lambda s: dict(cell="square4", seed=s, truth=[1.0] * T, kinds=["first", "first", "return"], segments=seg, pick=pick, runs={g: {k: run(k) for k in A.ARMS} for g in A.READINGS}, family={g: {} for g in A.READINGS})
            files, x, y = {("square4", s): d / f"{s}.json" for s in (1, 2)}, rec(1), rec(2)
            call = lambda *v: ([f.write_text(json.dumps(r)) for f, r in zip(files.values(), v)], report.checked(files, {"square4": pick}))[1]
            ok("report: whole records pass", len(call(x, y)[0]) == 2)
            nan, short, arm, other, config, kinds = (rec(2) for _ in range(6))
            nan["runs"]["given"][A.POP]["theta"][4] = float("nan")
            short["runs"]["detected"]["Flat"]["se"].pop()
            arm["runs"]["detected"].pop("Oracle")
            other["seed"], config["pick"], kinds["kinds"] = 3, {g: "z" for g in A.READINGS}, ["first", "return", "return"]
            ok("report: a number that is not finite, a batch or an arm that lacks, another seed, configuration or segments are refused", all(refused(lambda: call(x, v), "no report") for v in (nan, short, arm, other, config, kinds)))
            walk, walks = {("walk4", 1): d / "1.json", ("walk4", 2): d / "no.json"}, {"square4": pick, "walk4": pick}
            call(x, y)
            r, gone = report.checked({**files, **walk}, walks)
            ok("report: a walk cell with a missing or wrong record is left out whole and named, and stops nothing", {v["cell"] for v in r} == {"square4"} and {*gone} == {"walk4"})
            files["square4", 2].unlink()
            ok("report: a record that is missing is refused", refused(lambda: report.checked(files, {"square4": pick}), "is missing"))
            p = d / "x.json"
            R.write(p, 1)
            ok("a record is never written over", refused(lambda: R.write(p, 2), "there already") and p.read_text() == "1" and [*d.glob("x.*")] == [p])
    finally:
        R.stream, A.paper, R.START, R.ROUNDS = kept
    test, runs = gate.test, S.SCENES["square"].test
    def posed(n, out):
        if n == runs[1]:
            raise data.Unfit("a hole")
        return data.train(S.SCENES["square"].train[runs.index(n) // 2])
    gate.test = posed
    try:
        st = R.stream("square4", 58900, "x")
        ok("a test recording that fails a check is left out and named", st.info["left_out"] == {runs[1]: "a hole"} and len(st.info["recordings"]) == 2)
        gate.test = lambda n, out: posed(runs[1], out)
        ok("a cell without a recording is refused", refused(lambda: R.stream("square4", 58900, "x"), "no recording passes"))
    finally:
        gate.test = test
    v, w = np.array([np.nan, 1.0, 2.0]), np.array([np.nan, 1.0, np.nan])
    ok("a ratio of arms or cells with other segments is refused", refused(lambda: C.ratio([(v, w, "jumps")]), "same segments") and refused(lambda: C.ratio([(v, v, "jumps"), (w, w, "jumps")]), "same segments"))
    b = SimpleNamespace(draws=9, choice=9, cells="")
    ok("a test job or a report outside the study's launcher is refused", all(refused(lambda: R.one(j, b, Path("x")), "launcher alone") for j in ("test_square4_58900", "test_square4_58000", "report")))
    os.environ["V553_STUDY"] = "1"
    try:
        ok("the study has its own seeds and all cells, whatever it is told", R.seeds(b) == (range(58000, 58010), range(58200, 58203)) and refused(lambda: R.one("test_square4_58900", b, Path("x")), "no job") and refused(lambda: R.jobs("test", a), "all"))
    finally:
        del os.environ["V553_STUDY"]


def path(folder: Path) -> None:
    """The whole way, in a copy."""
    if folder.exists():
        sys.exit(f"{folder} is there already")
    repo, tunnel = folder / "BRPC", folder / "wind_tunnel"
    no = shutil.ignore_patterns("__pycache__", "*.pyc")
    for d in ("calib", "tools"):
        shutil.copytree(data.ROOT / d, repo / d, ignore=no)
    for d in ("docs/notes", "figs/recall/logs"):
        (repo / d).mkdir(parents=True)
    from .run_v553 import LAUNCHER, SPEC, dependencies
    for f in {*dependencies(), LAUNCHER, SPEC}:
        (repo / f).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(data.ROOT / f, repo / f)
    (tunnel / "raw").mkdir(parents=True)
    (tunnel / "train").symlink_to(data.TRAIN)
    with zipfile.ZipFile(tunnel / "raw" / "wt_walks_v1.zip", "w", zipfile.ZIP_DEFLATED, compresslevel=1) as z:
        for new, old in POSE.items():
            z.write(data.TRAIN / f"{old}.csv", f"wt_walks_v1/{new}.csv")
    s = data.split()
    if {*POSE} != {*s["test"]} or not {*POSE.values()} <= {*s["train"]}:
        sys.exit("the rehearsal's names are not the split's")
    split = repo / data.SPLIT
    split.write_text(json.dumps(dict(s, sha256=gate.digest(tunnel / "raw" / "wt_walks_v1.zip"), posing=True)))
    env = {k: v for k, v in os.environ.items() if k != "V553_CHECKS"} | dict(BRPC_PYTHON=sys.executable, BRPC_V553_WORKERS="1", BRPC_V553_ARGS=f"--draws 2 --choice 1 --cells {CELL}")
    call = lambda *a: subprocess.run(a, cwd=repo, env=env, capture_output=True, text=True)
    git = lambda *a: call("git", "-c", "user.name=check", "-c", "user.email=check@localhost", *a)
    stage, run = lambda s: call("bash", LAUNCHER, s), lambda *a: call(sys.executable, "-W", "ignore", "-m", "tools.recall_tunnel.run_v553", *a, "--out", "figs/recall/s53", "--draws", "2", "--choice", "1", "--cells", CELL)
    no_ = lambda r, word: r.returncode != 0 and word in r.stderr + r.stdout
    git("init", "-q"), git("add", "-A", "-f"), git("commit", "-q", "-m", "start")
    there = tunnel / "test"
    ok("path: a test job before the opening is refused", no_(run("run", f"test_{CELL}_58900"), "not been opened"))
    ok("path: the test stage without a freeze is refused, and nothing is unpacked", no_(stage("test"), "refused") and not there.exists() and not (repo / gate.OPENED).exists())
    (repo / "figs/recall/s53/lock").mkdir(parents=True)
    ok("path: a second launcher beside a first one is refused", no_(stage("choice"), "a run is going") and (repo / "figs/recall/s53/lock").is_dir())
    (repo / "figs/recall/s53/lock").rmdir()
    r = stage("choice")
    ok("path: the choices on train", r.returncode == 0 and (repo / "figs/recall/s53/pick.json").is_file())
    r = run("freeze")
    ok("path: the freeze is written, once", r.returncode == 0 and no_(run("freeze"), "already"))
    ok("path: a freeze without its commit and tag opens nothing", no_(stage("test"), "refused") and not there.exists())
    git("add", "-A", "-f"), git("commit", "-q", "-m", "freeze"), git("tag", gate.TAG)
    f = repo / "tools/recall_tunnel/scores.py"
    text = f.read_text()
    f.write_text(text + "\n")
    ok("path: a changed file after the freeze opens nothing", no_(stage("test"), "not the frozen one") and not there.exists() and not (repo / gate.OPENED).exists())
    git("commit", "-q", "-am", "change")
    ok("path: nor does a committed change", no_(stage("test"), "not the frozen one") and not there.exists())
    f.write_text(text)
    git("commit", "-q", "-am", "back")
    r = run("open")
    ok("path: the test is opened", r.returncode == 0 and len([*there.iterdir()]) == len(POSE) and no_(run("open"), "opened before"))
    shutil.rmtree(there)                                  # as if the unpacking had been cut off
    (tunnel / "test.part").mkdir()
    ok("path: a cut off unpacking is not for another output folder", no_(call(sys.executable, "-W", "ignore", "-m", "tools.recall_tunnel.run_v553", "open", "--out", "figs/recall/other"), "another run") and not there.exists())
    r = stage("test")
    ok(f"path: the test stage unpacks anew and runs to its report {r.stderr[-300:]}", r.returncode == 0 and (repo / "figs/recall/s53/report.md").is_file() and (repo / gate.OPENED).is_file())
    ok("path: a second run is refused", no_(stage("test"), "has its report") and no_(run("open"), "opened before") and no_(run("run", f"test_{CELL}_58900"), "there already") and not (repo / "figs/recall/s53/lock").exists())
    (repo / "figs/recall/s53").rename(repo / "figs/recall/old")
    stage("test")
    ok("path: also when its folder is moved away", no_(run("run", f"test_{CELL}_58900"), "has its report") and not [*(repo / "figs/recall/s53").glob("test_*.json")])
    print((repo / "figs/recall/old/report.md").read_text())


if __name__ == "__main__":
    q = argparse.ArgumentParser()
    q.add_argument("--path", type=Path)
    q.add_argument("--long", action="store_true")
    a = q.parse_args()
    LONG = a.long
    parts()
    simulator()
    methods()
    rules()
    if a.path:
        path(a.path.resolve())
    print(f"{len(bad)} failed" if bad else "all passed")
    sys.exit(bool(bad))
