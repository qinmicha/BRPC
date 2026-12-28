"""Checks of v5.37 (docs/notes/v537_spec.md).  Run from the repository root:

    python -m tools.recall_versus.test_v537 [t_streams ...]

On development streams and made-up records alone.  No check can build a stream of the study: streams.guard refuses while CHECKS is set, and numpy's generator is replaced here by one that refuses the
study's numbers, so that it holds with streams.py broken too."""
from __future__ import annotations

import json
import math
import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path

import numpy as np
import torch

from tools.recall_noise import arms as A36
from tools.recall_several import rivals as R31
from tools.recall_several import streams as S5
from tools.recall_several.filters import Settings

from . import arms as A
from . import readings as X
from . import report as T
from . import rivals as B
from . import run_v537 as V
from . import streams as S
from . import unused as U

STUDY, ASKED = {*range(37000, 37300)}, []                # written out: not what streams.py says
TRUE_RNG, SEED = np.random.default_rng, 37900


def watched(key=None):
    """numpy's generator without the study's numbers in the place of a seed."""
    if key is not None and any(int(v) in STUDY for v in np.atleast_1d(key).ravel()):
        ASKED.append(key)
        raise SystemExit("a generator was asked for a stream of the study by a check")
    return TRUE_RNG(key)


np.random.default_rng = watched
os.environ[S.CHECKS] = "1"


def ok(what: str, holds) -> None:
    print(f"{'ok  ' if holds else 'FAIL'}  {what}", flush=True)
    if not holds:
        raise AssertionError(what)


def refused(f, *words) -> bool:
    try:
        f()
    except SystemExit as e:
        return all(w in str(e) for w in words)
    return False


def stopped_by(kind, f) -> bool:
    try:
        f()
    except kind:
        return True
    return False


near = lambda a, b, tol=1e-9: np.shape(a) == np.shape(b) and float(np.abs(np.asarray(a, float) - np.asarray(b, float)).max()) < tol
stream = lambda cell, batches=0: S.cut(S.make(S.Unit(cell, SEED)), batches)
SMALL = Settings(stay=512, jump=128, start=512, floor=32)


# ------------------------------------------------------------------------------------------------------------ streams
def t_streams():
    u, c = S.units(True), S.choice(True)
    ok("the study: 24 test streams in each of 7 cells, 12 others for the choice in the 5 with a rival", len(u) == 168 and len(c) == 60 and {v.seed for v in u if v.cell in ("C1", "S1")} == {*range(37100, 37124)} and {v.seed for v in u if v.cell not in ("C1", "S1")} == {*range(37000, 37024)}
       and {v.seed for v in c} == {*range(37200, 37212)} and {v.cell for v in c} == {"R20", "R4", "N20", "N4", "S4"} and not {v.seed for v in S.choice(False, 6)} & {v.seed for v in S.units(False, 6)})
    ok("no stream of the study is built by a check, nor by anybody but the study", all(refused(lambda: S.make(S.Unit("C1", k), r)) for r in (True, False) for k in (37000, 37200)) and refused(lambda: S.guard(False, 37299), "alone") and refused(lambda: S.guard(True, 37000), "checks") and refused(lambda: S.make(S.Unit("C1", 35900)), "not a stream"))
    r20, r4, n4, s4, c1, s1 = (stream(k) for k in ("R20", "R4", "N4", "S4", "C1", "S1"))
    ok("R4 has the first four rows of R20, the same thetas and responses", r4.X.shape == (150, 4, 8) and r20.X.shape == (150, 20, 8) and near(r4.X, r20.X[:, :4]) and near(r4.Y, r20.Y[:, :4]) and near(r4.theta, r20.theta) and c1.theta.shape == (150, 1))
    ok("5 levels x 3 visits x 10 batches, exact returns", near(np.bincount(r4.order), [3] * 5) and all(len(np.unique(r4.theta[r4.info["segments"][i][0]:][:10], axis=0)) == 1 for i in range(15)) and len(np.unique(r4.theta, axis=0)) == 5)
    ok("the noise has the sd that both sides are told", abs((r20.Y - r20.info["clean"]).std() / 0.2 - 1) < 0.05)          # 3000 draws
    first = [i for i, o in enumerate(r4.order) if o not in r4.order[:i]]
    ok("N4: 15 different thetas, R4's first visits among them, the same inputs and noise", len(np.unique(n4.theta, axis=0)) == 15 == len({*n4.order.tolist()}) and all(near(n4.theta[10 * i], r4.theta[10 * i]) for i in first) and near(n4.X, r4.X) and near(n4.Y - n4.info["clean"], r4.Y - r4.info["clean"])
       and min(np.abs(a - b).max() for i, a in enumerate(n4.theta[::10]) for b in n4.theta[::10][:i]) >= 0.15)
    cell = np.floor(s4.X * 10)
    ok("S4: the rows of a batch lie in one tenth of every input, the batches everywhere; thetas and noise are R4's", (cell == cell[:, :1]).all() and near(np.bincount(cell[:, 0].astype(int).ravel(), minlength=10) / 1200, np.full(10, 0.1), 0.04) and near(s4.theta, r4.theta) and near(s4.Y - s4.info["clean"], r4.Y - r4.info["clean"])
       and near(s4.X * 10 - cell, r4.X, 1e-9))
    ok("the rows of a batch share their error in S4 and S1, and not in R4 and C1", s4.info["share"] > 0.85 < s1.info["share"] and abs(r4.info["share"]) < 0.1 > abs(c1.info["share"]))
    e = TRUE_RNG(3)
    z = e.standard_normal((40000, 1)) * 2 + e.standard_normal((40000, 4))
    ok("... measured as an intraclass correlation", abs(S.shared(z) - 0.8) < 0.01)
    x = TRUE_RNG(5).random((40000, 8))
    want = [float((r4.info["truth"].delta(x, th) ** 2).mean()) + 0.04 for th in r4.theta[::10]]
    ok("the true residual variance is that of noise and simulator's error over uniform inputs, in S4 too", near(r4.info["told"][::10], want, 0.006) and near(s4.info["told"], r4.info["told"]))
    ok("s2 of a stream is the noise rule's", near(r4.s2[:20], S5.noise(r4.fam, r4.X[:20], r4.Y[:20])) and len(stream("R4", 7).info["told"]) == 7 == len(stream("R4", 7).X))


def t_unused():
    with tempfile.TemporaryDirectory() as d:
        def look(name, text):
            f = Path(d, name)
            f.parent.mkdir(parents=True, exist_ok=True)
            f.write_text(text)
            r = U.used(d)
            f.unlink()
            return len(r["used"]), len(r["named"])
        ok("the search finds seeds in names, records and code, and names notes", look("a_37007.json", "{}") == (1, 0) and look("x.json", '{"seed": 37299}') == (1, 0) and look("x.py", "seed = 37949") == (1, 0) and look("m/manifest.json", '["R4", 37123]') == (1, 0) and look("x.md", "seeds 37100") == (0, 1))
        ok("... and nothing else", look("x.py", "seed = 37300") == (0, 0) and look("x.json", '{"seed": 36900}') == (0, 0) and look("tools/recall_versus/x.py", "seed = 37000") == (0, 0))


# ------------------------------------------------------------------------------------------------------------ the rival and our arms
def t_rivals():
    for cell, method, hazard in (("R20", "B-BRPC-F", 0.05), ("R4", "C-BRPC-F", None), ("S4", "B-BRPC-E", None)):
        st = stream(cell, 25)
        a, b = B.run(st, B.Config(method, 1024, hazard, "rule"), 7), R31.run(st, R31.Config(method, 1024, hazard), 7)
        ok(f"{cell}, {method}: with the noise rule theta is that of v5.31's rival, without its forecasts", near(a["theta"], b["theta"], 1e-12) and a["restarts"] == b["restarts"] and a["broke"] is None)
    a, b = B.run(st, B.Config("B-BRPC-F", 1024, None, 0.2), 7), R31.run(st, R31.Config("B-BRPC-F", 1024, None, 0.2), 7)
    ok("a fixed noise is v5.31's fixed noise", near(a["theta"], b["theta"], 1e-12) and near(a["noise"], np.full(25, 0.2)))
    kept, left = [], B.left

    def spy(st, calib, t):
        kept.append([(e.log_mass, e.pf.particles.theta.numpy().copy(), e.pf.particles.logw.numpy().copy()) for e in calib.bocpd.experts])
        return left(st, calib, t)
    B.left, st = spy, stream("R4", 25)
    try:
        r = B.run(st, B.Config("B-BRPC-F", 1024, 0.1, "running"), 7)
    finally:
        B.left = left
    total, sd = 0.08, []
    for t, experts in enumerate(kept):
        sd.append(math.sqrt(max(0.04, total / (2 + 4 * t))))
        m = np.array([math.exp(v[0]) for v in experts])
        e = [np.average(((st.Y[t][None] - st.fam.ysim(st.X[t], th)) ** 2).sum(1), weights=np.exp(lw - lw.max())) for _, th, lw in experts]
        total += float(m @ e / m.sum())
    ok("`running` is made from the batches before, by the rival's own particles", len(kept) == 25 and near(r["noise"], sd, 1e-5) and max(len(v) for v in kept) > 1 and r["noise"][-1] > 0.25)
    seen, noise = [], B.P.set_noise
    B.P.set_noise = lambda calib, v: (seen.append(v), noise(calib, v))
    step = B.OnlineBayesCalibrator.step_batch
    calls, planted = [0], [torch.linalg.LinAlgError("planted")]

    def breaks(self, x, y):
        calls[0] += 1
        if calls[0] == 6:
            raise planted[0]
        return step(self, x, y)
    B.OnlineBayesCalibrator.step_batch = breaks
    try:
        r = B.run(st, B.Config("C-BRPC-F", 1024, None, 0.5), 7)
        calls[0] = 5
        r0 = B.run(st, B.Config("C-BRPC-F", 1024, None, 0.5), 7)

        def stops(e):
            calls[0], planted[0] = 5, e
            try:
                return B.run(st, B.Config("C-BRPC-F", 1024, None, 0.5), 7)["broke"] is None
            except type(e):
                return True
        hard = [stops(e) for e in (MemoryError("x"), ValueError("the simulator gave (3,) for 4 parameter vectors"), RuntimeError("[enforce fail] not enough memory: you tried to allocate"), KeyError("x"), TypeError("x"), OSError("x"))]
        soft = [stops(e) for e in (np.linalg.LinAlgError("x"), RuntimeError("probability tensor contains either `inf`, `nan` or element < 0"), ValueError("Expected parameter loc to satisfy the constraint Real(), but found invalid values"))]
    finally:
        B.OnlineBayesCalibrator.step_batch, B.P.set_noise = step, noise
    ok("a breakdown keeps the last theta, or the middle of the box, and is reported", r["broke"] is not None is not r0["broke"] and r["broke"][0] == 5 and "planted" in r["broke"][1] and len(r["theta"]) == 25 and near(r["theta"][5:], np.tile(r["theta"][4], (20, 1))) and r0["broke"][0] == 0 and near(r0["theta"], np.full((25, 5), 1.5)) and {*seen} == {0.5})
    ok("only numerical failures of the paper's code are breakdowns; memory, shapes, keys and files stop the job", all(hard) and not any(soft))
    state = B.P.state
    try:
        B.P.state = lambda *a: dict(state(*a), theta=np.full(5, np.nan))
        bad = B.run(st, B.Config("C-BRPC-F", 1024, None, 0.5), 7)
        B.P.state = lambda *a: {}["x"]
        ok("an estimate that is no number is a breakdown; an error of our wrapper is not", bad["broke"] is not None and bad["broke"][0] == 0 and "not finite" in bad["broke"][1] and stopped_by(KeyError, lambda: B.run(st, B.Config("C-BRPC-F", 1024, None, 0.5), 7)))
    finally:
        B.P.state = state
    st, seen = stream("R20", 40), []
    try:
        B.P.state = lambda *a: (seen.append(state(*a)), seen[-1])[1]
        r = B.run(st, B.Config("B-BRPC-F", 1024, 0.2, 0.5), 7)
    finally:
        B.P.state = state
    ok("the experts' mass is kept beside theta, and theta / mass is the posterior's mean", r["broke"] is None and near(r["mass"], [v["mass"] for v in seen]) and near(r["theta"] / r["mass"][:, None], [v["theta_norm"] for v in seen], 1e-9) and r["mass"].min() < 0.9999)
    names = [c.name for c in B.CONFIGS]
    ok("the grid: hazards and noises of B- fully crossed, noises and particles of C- too", len(names) == 33 == len({*names}) and {(c.hazard, c.noise) for c in B.CONFIGS if c.method == "B-BRPC-F" and c.particles == 16384} == {(h, q) for h in (0.05, 0.1, 0.2, 0.4) for q in ("rule", "running", 0.35, 0.5, 0.7)}
       and {(c.particles, c.noise) for c in B.CONFIGS if c.method == "C-BRPC-F"} == {(n, q) for n in (1024, 16384) for q in ("rule", "running", 0.35, 0.5, 0.7, 1.0)} and B.LARGE == 4 * B.MANY == 65536)
    cal = B.P.settings("B-BRPC-F", B.P.Config(noise=[0.3], particles=1024, hazard=0.1))
    ok("the hazard is a constant for every batch", cal.bocpd.hazard_type == "constant" and abs(cal.bocpd.hazard_lambda - 10.0) < 1e-12)
    a = torch.random.get_rng_state()
    B.run(stream("R4", 3), B.Config("C-BRPC-F", 1024), 7)
    ok("a run leaves torch's random numbers as they were", torch.equal(a, torch.random.get_rng_state()))


def t_arms():
    u, st = S.Unit("R4", SEED), stream("R4", 14)
    many = dict(stay=768, jump=192, floor=48)
    r = A.ours(st, u, SMALL, many)
    ok("the main method, the candidate, and both without history, in every cell", (A.PRESENT, A.CANDIDATE) == ("mix rule", "mix learned") and {*A.ARMS} == {"mix rule", "mix learned", "reset rule", "reset learned"} and list(T.NAMED) == ["mix rule", "mix learned"])
    ok("every arm is v5.36's filter with its prior and noise law, two runs and a large one with random numbers of its own", list(r["runs"]) == list(A.ARMS) == list(r["large"]) and all(near(r["runs"][k][n]["theta"], A36.one(st, *k.split(), SMALL, n).mean) for k in A.ARMS for n in (0, 1))
       and all(len(v) == 1 and near(v[0]["theta"], A36.one(st, *k.split(), SMALL._replace(**many), 2).mean) for k, v in r["large"].items()))
    p = A.paper(st, [B.Config("C-BRPC-F", 1024, None, 0.5)], [3, 4])
    ok("the rival's runs differ in their seeds alone", [len(v) for v in p.values()] == [2] and near(p["C-BRPC-F 1024 noise 0.5"][1]["theta"], B.run(st, B.Config("C-BRPC-F", 1024, None, 0.5), 4)["theta"]) and not near(p["C-BRPC-F 1024 noise 0.5"][0]["theta"], p["C-BRPC-F 1024 noise 0.5"][1]["theta"], 1e-6))
    big, B.LARGE = B.LARGE, 2048
    try:
        a, b, c = B.Config("C-BRPC-F", 1024, None, 0.5), B.Config("C-BRPC-F", 16384, None, 0.5), B.Config("C-BRPC-F", 1024, None, 0.7)
        p, went, run = None, [], B.run
        B.run = lambda st, c, s: (went.append((c, s)), run(st, c, s))[1]
        p = A.large(st, [a, b, c], [5])
    finally:
        B.LARGE, B.run = big, run
    ok("large runs: two configurations that differ in their particles alone both have the same run", list(p) == [a.name, b.name, c.name] and went == [(a._replace(particles=2048), 5), (c._replace(particles=2048), 5)] and p[a.name] == p[b.name] != p[c.name] and all(len(v) == 1 for v in p.values())
       and near(p[a.name][0]["theta"], B.run(st, a._replace(particles=2048), 5)["theta"]))
    ok("clipping is to the box", near(A.clipped([[-1.0, 4.0, 1.0]]), [[0.0, 3.0, 1.0]]))


# ------------------------------------------------------------------------------------------------------------ readings and report
def two(a, b=None, w=None) -> dict:
    g = lambda v: dict(ratio=math.sqrt(v[0] * v[1]), low=v[0], high=v[1])
    p = dict(ordinary=g(a), large=g(b or a))
    return dict(p, word=w or X.judged(p["ordinary"], p["large"]))


GOOD, FAINT, FLAT, BAD, SPLIT = two((0.4, 0.7)), two((0.8, 0.95)), two((0.93, 1.04)), two((1.02, 1.3)), two((0.9, 0.99), (0.9, 1.03))


def t_readings():
    ok("large runs must say the same", [v["word"] for v in (GOOD, FAINT, FLAT, BAD, SPLIT)] == ["BETTER", "BETTER", "UNDECIDED", "WORSE", "WITHHELD"] and X.said(GOOD) == "BETTER BY AT LEAST 15 %" and X.said(FAINT) == "BETTER" and X.said(two((0.4, 0.7), (0.4, 0.9))) == "BETTER")
    ok("the claims are asked in the order of the specification", X.RETURNS == (("R20", "RET"), ("R20", "ALL"), ("R4", "RET"), ("R4", "ALL")) and X.NEW == (("N20", "ALL"), ("N4", "ALL")) and X.CLUSTERED == (("S4", "R4", ("ALL",)), ("S1", "C1", ("RET", "ALL"))) and X.MUTE == (("S4", "RET"),))
    c = lambda *v: X.claims(dict(zip(X.RETURNS, v)), X.RETURNS)
    ok("a claim ends at the first cell that fails", c(GOOD, GOOD, FAINT, GOOD) == ("YES, everywhere asked", "By at least 15 %: R20 RET, R20 ALL, R4 ALL.") and c(GOOD, FLAT, GOOD, GOOD)[0] == "YES in R20 RET" and "Ends at R20 ALL: not shown" in c(GOOD, FLAT, GOOD, GOOD)[1] and c(BAD, GOOD, GOOD, GOOD)[0] == "WORSE" and c(FLAT, BAD, BAD, BAD)[0] == "NOT SHOWN"
       and "nothing is said" in c(GOOD, SPLIT, GOOD, GOOD)[1] and c(FAINT, FLAT, FLAT, FLAT)[1].startswith("By at least 15 %: nowhere."))
    ok("the price of borrowing has its word and its bound in both cells", X.cost({("N20", "ALL"): FLAT, ("N4", "ALL"): two((1.01, 1.12))}) == ("N20 ALL UNDECIDED; N4 ALL WORSE", "N20: a loss above 10 % excluded; N4: a loss above 10 % NOT excluded."))
    g = lambda *v, s=FLAT: X.guess(dict(zip(("RET", "ALL"), v)), dict(RET=s, ALL=FLAT))
    ok("Q4: a loss is shown on RET or on ALL", g(BAD, GOOD)[0] == "IT LOSES on RET" and g(FLAT, BAD)[0] == "IT LOSES on ALL" and g(BAD, BAD)[0] == "IT LOSES on RET, ALL" and g(SPLIT, FLAT)[0] == "REFUTED HERE: a loss above 5 % is excluded on RET and ALL")
    ok("... is refuted only if a loss above 5 % is excluded everywhere", g(FLAT, GOOD)[0].startswith("REFUTED HERE") and g(two((0.9, 1.06)), GOOD)[0] == "OPEN" and g(GOOD, two((0.9, 1.0), (0.9, 1.06)))[0] == "OPEN" and "RET less favourable, ALL UNDECIDED" in g(FLAT, FLAT, s=BAD)[1] and X.guess(dict(ALL=FLAT), dict(ALL=FLAT))[0] == "REFUTED HERE: a loss above 5 % is excluded on ALL")
    ok("too sure: the coverage lies under 80 % beyond doubt", X.sure([0.5, 0.6, 0.55, 0.5])[0] == "TOO SURE" and X.sure([0.9, 0.95, 0.92])[0] == "NOT TOO SURE" and X.sure([0.6, 0.95, 0.7])[0] == "UNDECIDED" and X.sure([0.5])[0] == "no reading" and abs(X.sure([0.5, 0.7])[3] - 0.6 - 12.706 * 0.1) < 1e-3)
    h = X.harm({"a": BAD, "b": SPLIT, "c": GOOD, "d": FLAT})
    ok("harm is listed place by place, and what has no word too", h[0] == "HARM at 1 of 4 places" and h[1].startswith("a 1.15.") and "Nothing is said about: b." in h[1] and X.harm({"c": GOOD, "b": SPLIT})[0] == "HARM NOT SHOWN at 1 places" and X.harm({"b": SPLIT})[0] == "no reading")
    d = {(q, s): FLAT for q in S.CELLS for s in S.scores(q)}
    change = lambda q, v, h=None: X.change(q, v, h or {"R4 FIRST against BRPC": FLAT})
    won = {**d, ("R20", "ALL"): GOOD, ("R4", "ALL"): FAINT}
    ok("the fixed rule: all claims against BRPC, better than the present method in R20 and R4, worse nowhere", change(True, won)[0] == "SUPPORTED" and change(False, won)[0] == "NOT SUPPORTED" and change(True, {**won, ("R4", "ALL"): FLAT})[0] == "NOT SUPPORTED" and change(True, {**won, ("S4", "RET"): BAD})[0] == "CONFLICT" and "S4 RET" in change(True, {**won, ("S4", "RET"): BAD})[1]
       and change(True, {**won, ("R4", "FIRST"): BAD})[0] == "SUPPORTED" and "N4 ALL" in change(False, {**won, ("N4", "ALL"): BAD})[1] and all("owner" in change(q, won)[1] for q in (True, False)))
    ok("... and SUPPORTED says in the same line where the candidate is worse than BRPC", "Against BRPC the candidate has HARM at 1 of 2 places.  R4 FIRST against BRPC 1.15." in change(True, won, {"R4 FIRST against BRPC": BAD, "x": FLAT})[1] and "HARM NOT SHOWN at 1 places" in change(True, won)[1])
    e = X.choose({"a": {"1": 0.2, "2": 0.4}, "b": {"1": 0.1, "2": float("nan")}, "c": {"1": 0.3, "2": 0.3}})
    ok("the choice is the lowest geometric mean of those that never broke down", e["winner"] == "a" and list(e["gone"]) == ["b"])


ERR = {"reset rule": 0.65, "mix rule": 0.5, "reset learned": 0.6, "mix learned": 0.3}
C1, C2 = "C-BRPC-F 1024 noise 0.5", "C-BRPC-F 16384 noise 0.5"          # they differ in their particles alone


def records(d, cells: str = None, streams: int = 3) -> dict:
    """A folder with made-up records.  The error of an arm is ERR in every batch, in N 0.5 without regard to the prior; of the rival C1 1.0 early in a regime and 0.4 later, of C2 0.8 always; its mass is 1."""
    m = dict(study=V.VERSION, development=True, commit="c" * 40, key="k" * 64, plan=V.launch(dict(streams=str(streams), configs=f"{C1},{C2}", **(dict(cells=cells) if cells else {})), False))
    V.write_json(f"{d}/manifest.json", m)

    def put(name, x):
        V.write_json(f"{d}/{name}.json", dict(x, version=V.VERSION, name=name, manifest=m["key"], development=True, job_seconds=3600.0))

    def head(u):
        seg = [[i * 4, 4, [0, 1, 0, 2, 1][i] if S.CELLS[u.cell].returns else i] for i in range(5)]
        return dict(unit=list(u), digest=f"{u.cell}{u.seed}", truth=np.ones((20, 2)).tolist(), segments=seg), TRUE_RNG([1, u.seed, len(u.cell), sum(map(ord, u.cell))])

    def paper(r, broke=None):
        early = np.arange(20) % 4 < 2
        return {c: [dict(theta=(1 + np.outer(e * math.exp(0.02 * r.standard_normal()), [1, 1])).tolist(), mass=[1.0] * 20, noise=[0.2] * 20, restarts=3, broke=broke if c == C1 else None, seconds=5.0) for _ in range(2)] for c, e in ((C1, np.where(early, 1.0, 0.4)), (C2, np.full(20, 0.8)))}
    for name, u in V.jobs("choice", m["plan"]).items():
        h, r = head(u)
        put(name, dict(h, rivals={c: v[:1] for c, v in paper(r).items()}))
    if m["plan"]["choice"]:
        put("shortlist", V.listed(d, m))
        for name, u in V.jobs("again", m["plan"]).items():
            h, r = head(u)
            put(name, dict(h, rivals={c: paper(r)[c][:1] for c in V.record(d, "shortlist", m)["names"][u.cell]}))
        put("selection", V.chosen(d, m))
    for name, u in V.jobs("test", m["plan"]).items():
        h, r = head(u)
        told = [0.1] * 20

        def go(arm):
            size = (0.5 if u.cell.startswith("N") else ERR[arm]) * math.exp(0.02 * r.standard_normal())
            return dict(theta=np.full((20, 2), 1 + size).tolist(), noise=[[0.05, 0.1, 0.2]] * 20, change=[0.9 if t in (4, 8, 12, 16) else 0.05 for t in range(20)], recorded=4, seconds=1.0)
        x = dict(h, told=told, rule=[0.04] * 20, share=0.0, drawn={}, runs={a: [go(a), go(a)] for a in A.ARMS}, large={a: [go(a)] for a in A.ARMS})
        if u.cell in S.RIVALS and m["plan"]["choice"]:
            want = [c.name for c in V.wanted(V.record(d, "selection", m), u.cell)]
            p, q = paper(r), paper(r)
            x.update(rivals={c: p[c] for c in want}, rivals_large={c: q[c][:1] for c in want}, selection=V.sha256(Path(d) / "selection.json"))
        put(name, x)
    return m


def t_choice():
    with tempfile.TemporaryDirectory() as d:
        m = records(d, streams=1)
        c = V.fixed(d, m, "selection")["cells"]
        ok("a configuration is chosen for RET and one for ALL, per cell; without returns for ALL alone", list(c) == ["R20", "R4", "N20", "N4", "S4"] and all(list(v) == (["ALL"] if k.startswith("N") else ["RET", "ALL"]) for k, v in c.items()))
        ok("the best for RET is not the best for ALL here, and both run on the test streams", c["R4"]["RET"]["winner"].startswith(C2) and c["R4"]["ALL"]["winner"].startswith(C1) and [k.name for k in V.wanted(dict(cells=c), "R4")] == [C2, C1] and len(V.wanted(dict(cells={"R4": dict(RET=dict(winner=f"{C2}, raw"), ALL=dict(winner=f"{C1}, clipped"))}), "R4")) == 2 and V.wanted(dict(cells=c), "C1") == [])
        f = Path(d) / "again_R4_37949.json"
        old = f.read_text()
        x = json.loads(old)
        x["rivals"][C2][0]["broke"] = [3, "planted"]
        f.write_text(json.dumps(x))
        g = V.chosen(d, m)["cells"]["R4"]["RET"]
        ok("a configuration that broke down in either repetition is out, and named", g["winner"].startswith(C1) and {V.config_of(k) for k in g["gone"]} == {C2})
        ok("a choice that its records do not give is refused", refused(lambda: V.fixed(d, m, "selection"), "not the choice"))
        x["rivals"][C2][0]["broke"] = None
        x["rivals"][C2][0]["theta"] = np.full((20, 2), 1 + 1.5).tolist()
        f.write_text(json.dumps(x))
        one = lambda *v: V.tables(d, m, *v)[0]["R4"]["RET"][f"{C2}, clipped"]["R4_37949"]
        first = json.loads(Path(d, "choice_R4_37949.json").read_text())["rivals"][C2][0]["theta"][0][0] - 1
        ok("the choice pools both repetitions, the shortlist has the first alone", near(one("again", V.listed(d, m)["names"]), math.sqrt((first ** 2 + 1.5 ** 2) / 2)) and near(one("choice"), first))
        f.write_text(old)
        kept, V.choose = V.choose, lambda t: dict(winner="", means={f"c{k}, {w}": 0.1 * k + (w == "raw") for k in range(6) for w in ("raw", "clipped")} | {"c9, raw": None}, gone={})
        try:
            ok("the shortlist has the 3 best configurations of every score by their best reading", V.listed(d, m)["names"]["R4"] == ["c0", "c1", "c2"] and B.BEST == 3)
        finally:
            V.choose = kept
        run = lambda *v: dict(theta=[[k] for k in v], mass=[1.0] * len(v))
        e = V.rival_errors([run(4.0, 1.0), run(1.0, 1.0)], [[3.0], [1.0]], [[0, 2, 0]])
        ok("raw and clipped, squared errors averaged over the runs", near(e["raw"]["ALL"], math.sqrt((1 + 4) / 4)) and near(e["clipped"]["ALL"], math.sqrt(4 / 4)))
        e = V.rival_errors([dict(theta=[[1.6], [2.0]], mass=[0.8, 0.5])], [[2.0], [3.0]], [[0, 2, 0]])
        ok("... and divided by the experts' mass, clipped or not; of equals the clipped one is taken", near(e["normalised"]["ALL"], math.sqrt(1 / 2)) and near(e["normalised and clipped"]["ALL"], 0.0, 1e-6) and near(e["raw"]["ALL"], math.sqrt((0.16 + 1) / 2)) and list(e)[0] == "clipped" and c["R4"]["RET"]["winner"] == f"{C2}, clipped")
        real, V.read_manifest = V.read_manifest, lambda out, r: m
        try:
            Path(d, "test_C1_37900.json").rename(Path(d, "kept.json"))
            ok("neither a choice job nor the selection is made again after the selection", all(refused(lambda: V.run(n, d, False), "has been made") for n in ("choice_R4_37949", "shortlist", "again_R4_37949", "selection")))
            Path(d, "selection.json").unlink()
            ok("... nor a job of the first round or the shortlist after the shortlist is in use", refused(lambda: V.run("choice_R4_37949", d, False), "has been made") and refused(lambda: V.run("shortlist", d, False), "after a job that uses it"))
            ok("the choice is not made after a test job", refused(lambda: V.run("selection", d, False), "after a job that uses it"))
            ok("a test job waits for the selection", refused(lambda: V.run("test_C1_37900", d, False), "not there yet"))
        finally:
            V.read_manifest = real


def t_report():
    with tempfile.TemporaryDirectory() as d:
        m = records(d)
        r = T.make(d, m, {"docs/notes/v537_spec.md": "x"})
        a, md, q = r["answers"], r["markdown"], r["comparisons"]
        ask = lambda k: next(v for n, v in a.items() if n.startswith(k))
        ok("each named arm is compared with its own filter without history", {"R4 | ALL | mix rule | reset rule", "R4 | ALL | mix learned | reset learned"} <= {*q})
        ok("the rival on ALL and on LATE is the one chosen for ALL", abs(q["R4 | ALL | mix rule | BRPC"]["ordinary"]["ratio"] - 0.5 / 0.58 ** 0.5) < 0.02 and abs(q["R4 | LATE | mix rule | BRPC"]["ordinary"]["ratio"] - 0.5 / 0.4) < 0.05)
        ok("Q1 and Q2 of made-up runs, for the present method and the candidate apart", all(ask("Q1")[k][0] == "YES, everywhere asked" for k in ("mix rule", "mix learned")) and ask("Q2, the filter alone")["mix rule"][0] == "YES, everywhere asked" and ask("Q2, borrowing")["mix learned"][1].startswith("By at least 15 %: R20 RET, R20 ALL, R4 RET, R4 ALL")
           and abs(q["R4 | RET | reset rule | BRPC"]["ordinary"]["ratio"] - 0.65 / 0.8) < 0.04 and abs(q["R4 | ALL | mix rule | reset rule"]["large"]["ratio"] - 5 / 6.5) < 0.04)
        ok("Q3: against BRPC, and the price of borrowing", ask("Q3: smaller")["mix learned"][0] == "YES, everywhere asked" and ask("Q3, the price")["mix learned"][0].count("UNDECIDED") + ask("Q3, the price")["mix learned"][0].count("BETTER") + ask("Q3, the price")["mix learned"][0].count("WORSE") + ask("Q3, the price")["mix learned"][0].count("WITHHELD") == 2 and "N4: a loss above 10 %" in ask("Q3, the price")["mix rule"][1])
        ok("Q4: both cells, with the coverage", ask("Q4 S4: does")["both"][0].startswith("REFUTED HERE") and ask("Q4 S1: is")["both"][0] == "NOT TOO SURE" or print(a))
        ok("S4 RET is shown without a word, on Q4, in the tables and in HARM", "RET, shown without a word: " in ask("Q4 S4: does")["both"][1] and "excluded on ALL" in ask("Q4 S4: does")["both"][0] and "excluded on RET and ALL" in ask("Q4 S1: does")["both"][0] and "less than" not in md
           and not any(w in md.split("### S4")[1].split("| `mix learned` / `mix rule` |")[1].split("|")[0] for w in ("BETTER", "WORSE", "UNDECIDED")) and "BETTER" in md.split("### R4")[1].split("| `mix learned` / `mix rule` |")[1].split("|")[0])
        low = q["R4 | RET | mix rule | BRPC"]["ordinary"]["ratio"]
        ok("the middle of the box is in every table, and Q1 says how BRPC stands to it on R4 RET", md.count("| middle of the box, for reference | 0.500; 0.500") == 7 and "R4 RET 1." in ask("Q1, BRPC")["both"][0] and "BRPC is WORSE than it" in ask("Q1, BRPC")["both"][0] and low < 1)
        ok("borrowing that is not shown is called unresolved", "unresolved" not in ask("Q2, borrowing")["mix rule"][1] and "unresolved, not absent" in T.asked({**{tuple(k.split(" | ")): v for k, v in q.items()}, ("R4", "RET", "mix rule", "reset rule"): FLAT})[T.HISTORY]["mix rule"][1])
        ok("the rule compares the candidate with the present method", ask("Fixed rule")["both"][0] in ("SUPPORTED", "CONFLICT") and abs(q["S1 | ALL | mix learned | mix rule"]["ordinary"]["ratio"] - 0.6) < 0.04)
        n = {k: int(v[0].split(" of ")[1].split()[0]) if " of " in v[0] else int(v[0].split(" at ")[1].split()[0]) + (len(v[1].split(";")) if v[1] else 0) for k, v in ask("HARM").items()}
        ok("harm is looked for in every place", n == {"mix rule": 15 + 23, "mix learned": 15 + 23 + 23} or print(n))
        ok("the rival is there with its configurations, and on LATE as chosen for ALL", "## The rival's configurations" in md and C2 in md and "Numerical breakdowns on test streams, theta held at its last valid value: none" in md and "which put a configuration out for that cell: none" in md and "R4 | LATE | mix rule | BRPC" in q)
        ok("development and changed files are named; the report is short", "DEVELOPMENT, no result" in md and "Changed since the launch" in md and md.index("## The answers") < 700 and len(md.split("\n")) < 230)
        cells = T.gather(Path(d), m)[0]
        s = T.shift(cells, "S1", "C1", "ALL", "mix learned", "mix rule")
        by = lambda c, k: cells[c]["ordinary"]["mix learned"]["ALL"][k] / cells[c]["ordinary"]["mix rule"]["ALL"][k]
        ok("the shift is a ratio of ratios, paired by stream", near(s["ordinary"]["ratio"], float(np.exp(np.mean([math.log(by("S1", k) / by("C1", k)) for k in ("37900", "37901", "37902")])))))
        f = Path(d) / "test_R4_37901.json"
        old = f.read_text()
        for new, words in ((old.replace("R437901", "R437900"), "same stream"), (old.replace(m["key"], "0" * 64), "not that job"), (old.replace('"mix rule"', '"mix rule!"'), "not the runs"), (old.replace(json.loads(old)["selection"], "0" * 64), "another choice"), (old.replace("rivals_large", "rivals_big"), "not the runs")):
            f.write_text(new)
            ok(f"refused: {words}", refused(lambda: T.gather(Path(d), m), words))
        x = json.loads(old)
        x["runs"]["mix rule"][0]["theta"][3][0] = None
        f.write_text(json.dumps(x))
        ok("an estimate that is no number is refused", refused(lambda: T.gather(Path(d), m), "not a number"))
        x = json.loads(old)
        x["rivals_large"][C2][0].update(broke=[3, "planted"], theta=np.full((20, 2), 3.0).tolist())
        f.write_text(json.dumps(x))
        r = T.make(d, m, {})
        md, a, q, full = r["markdown"], r["answers"], r["comparisons"], r["complete"]
        ok("a breakdown on a test stream counts, and is reported with budget, repetition and batch", f"its last valid value: R4 37901 {C2}, large run 1, batch 4 (planted)" in md and q["R4 | RET | mix rule | BRPC"]["large"]["ratio"] < 0.5)
        ok("... its cell stands in the answers about BRPC, with the answer over complete streams beside it", all("BRPC broke down in R4 RET (1 of 3 streams); over complete streams alone: " in a[k]["mix learned"][1] for k in (T.Q1, T.ALONE)) and "R4 RET (1 of 3" in a[T.HARM]["mix rule"][1] and "R4 RET (1 of 3" in a[T.RULE]["both"][1]
           and "broke down" not in a[T.NEW]["mix rule"][1] + a[T.HISTORY]["mix rule"][1] and list(full) == [f"R4 | RET | {k} | BRPC" for k in A.ARMS] and full["R4 | RET | mix rule | BRPC"]["large"]["n"] == 2 and full["R4 | RET | mix rule | BRPC"]["large"]["ratio"] > 0.55 and "| `mix rule` / BRPC, complete streams alone |" in md)
    with tempfile.TemporaryDirectory() as d:
        r = T.make(d, records(d, cells="R4,C1"), {})
        ok("without all cells there are numbers and no answer", r["answers"] == {} and "not every cell" in r["markdown"] and "### C1" in r["markdown"])


# ------------------------------------------------------------------------------------------------------------ the launch
def launcher(out, dev: str) -> subprocess.CompletedProcess:
    env = dict(os.environ, BRPC_V537_DEV=dev, BRPC_V537_OUT=str(out), BRPC_V537_WORKERS="1", PATH=f"{V.ROOT}/tools/mac/bin:{os.environ['PATH']}")
    return subprocess.run(["/bin/bash", str(V.ROOT / V.LAUNCHER)], env=env, capture_output=True, text=True, cwd=V.ROOT)


def t_launch():
    ok("the constants are the specification's", not refused(V.precheck))
    ok("the study is 60 choice jobs, the shortlist, 60 second repetitions, the selection, 168 test jobs and the report, and takes no settings", (lambda p: [len(V.jobs(k, p)) for k in V.PARTS] == [60, 1, 60, 1, 168, 1] and len(p["configs"]) == 33 and not p["batches"])(V.launch({}, True)) and refused(lambda: V.launch({"streams": "1"}, True), "specification"))
    ok("development may not write into a study's folder, the study not elsewhere", refused(lambda: V.check_launch(V.ROOT / "figs/recall/s36/x", False), "may not write") and refused(lambda: V.check_launch("/tmp/x", True), "writes to"))
    code = {*V.basis({"streams": "1"}, False)["code"]}
    ok("the key has every file that makes a record, and none that only reads records", all((V.ROOT / f).is_file() for f in (*V.RUNS, *V.SUMMARY, *V.USED)) and all(f"tools/{f}.py" in V.USED or (V.ROOT / "tools" / f.split("/")[0]).is_symlink() for f in ("recall_noise/filters", "recall_noise/arms", "recall_multi/paper_arms", "recall_several/readings"))
       and {*V.RUNS, *V.USED} <= code and not {*V.SUMMARY} & code and {f.name for f in (V.ROOT / "tools/recall_versus").glob("*.py")} == {Path(f).name for f in (*V.RUNS, *V.SUMMARY)} | {"test_v537.py", "faults_v537.py"})
    text = (V.ROOT / V.LAUNCHER).read_text()
    ok("the launcher counts uncommitted files of every package that is used", {"tools/" + m.split(".")[1] for m in sys.modules if m.startswith("tools.recall_")} <= {*text.split()})
    with tempfile.TemporaryDirectory() as d:
        dev = f"--streams 1 --choice 1 --cells R4 --configs '{C1},{C2}' --batches 43"          # both streams have a return by then
        name, first = f"test_R4_{SEED}", "choice_R4_37949"
        Path(d, f"{first}.json").mkdir()                 # the record cannot be written
        r = launcher(d, dev)
        log = Path(d, "s37_v537_run.log").read_text()
        ok("a failed job ends the launcher with 1, and no later part starts", r.returncode == 1 and f"DONE {first} rc=1" in log and f"MISSING {first}" in log and "PART shortlist" not in log)
        Path(d, f"{first}.json").rmdir()
        r = launcher(d, dev)
        log = Path(d, "s37_v537_run.log").read_text()
        ok("the same command resumes: choice, shortlist, second repetitions, selection, test, report, exit code 0", r.returncode == 0 and Path(d, "report.md").is_file() and log.count(f"DONE {name} rc=0") == 1 and "DEVELOPMENT, no result" in Path(d, "report.md").read_text())
        x, c = json.loads(Path(d, f"{name}.json").read_text()), json.loads(Path(d, "selection.json").read_text())["cells"]["R4"]
        want = [c[s]["winner"].rsplit(", ", 1)[0] for s in ("RET", "ALL")]
        st = S.cut(S.make(S.Unit("R4", SEED)), 43)
        big = [B.BY_NAME[k]._replace(particles=65536) for k in x["rivals"]]
        ok("a test stream has the chosen configurations, twice, and once with 65,536 particles", list(x["rivals"]) == [*dict.fromkeys(want)] == list(x["rivals_large"]) and all(len(v) == 2 for v in x["rivals"].values()) and near(x["rivals_large"][want[0]][0]["theta"], B.run(st, big[0], SEED + 2000000)["theta"], 1e-9)
           and near(x["rivals"][want[0]][1]["theta"], B.run(st, B.BY_NAME[want[0]], SEED + 1000000)["theta"], 1e-9))
        x, y = (json.loads(Path(d, f"{k}_R4_37949.json").read_text())["rivals"] for k in ("choice", "again"))
        st = S.cut(S.make(S.Unit("R4", 37949)), 43)
        ok("the two repetitions of the choice have the seeds that a test stream's have", {*y} == {C1, C2} and near(x[C1][0]["theta"], B.run(st, B.BY_NAME[C1], 37949)["theta"], 1e-9) and near(y[C1][0]["theta"], B.run(st, B.BY_NAME[C1], 37949 + 1000000)["theta"], 1e-9))
        made = Path(d, f"{name}.json").stat().st_mtime_ns
        ok("... and again: nothing is made twice", launcher(d, dev).returncode == 0 and Path(d, f"{name}.json").stat().st_mtime_ns == made)
        ok("other settings are refused in the same folder", (lambda r: r.returncode == 1 and "other runs" in r.stderr)(launcher(d, dev.replace("43", "44"))))
        m = json.loads(Path(d, "manifest.json").read_text())
        m["code"]["tools/recall_versus/rivals.py"] = "0" * 64
        Path(d, "manifest.json").write_text(json.dumps(m))
        r = subprocess.run([sys.executable, "-W", "ignore", "-m", "tools.recall_versus.run_v537", "run", name, "--out", d], capture_output=True, text=True, cwd=V.ROOT)          # as a job is started
        ok("changed code is refused by a job", r.returncode == 1 and "changed since the launch: code tools/recall_versus/rivals.py;" in r.stderr)


TESTS = [t_streams, t_unused, t_rivals, t_arms, t_readings, t_choice, t_report, t_launch]


def main(names) -> int:
    known = {f.__name__: f for f in TESTS}
    bad = [n for n in names if n not in known]
    if bad:
        raise SystemExit(f"no check {' '.join(bad)}")
    for f in [known[n] for n in names] or TESTS:
        t0 = time.perf_counter()
        print(f"---- {f.__name__}", flush=True)
        f()
        print(f"     {time.perf_counter() - t0:.0f} s", flush=True)
    ok("nobody asked for a stream of the study", not ASKED)
    print("all checks passed")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
