"""Checks of v5.39 (docs/notes/v539_spec.md).  Run from the repository root:

    python -m tools.recall_floor.test_v539 [t_streams ...]

On development streams and made-up records alone.  No check can build a stream of the study: streams.guard refuses while CHECKS is set, and numpy's generator is replaced here by one that refuses the
study's numbers, so that it holds with streams.py broken too."""
from __future__ import annotations

import json
import math
import os
import re
import subprocess
import sys
import tempfile
import time
from dataclasses import replace
from pathlib import Path

import numpy as np

from tools.recall_multi import jump, model
from tools.recall_noise import arms as A36
from tools.recall_noise import filters as F36
from tools.recall_prior import filters as F32
from tools.recall_prior import laws
from tools.recall_several import filters as F31
from tools.recall_several.filters import Settings

from . import arms as A
from . import readings as X
from . import report as T
from . import run_v539 as V
from . import streams as S
from . import unused as U

STUDY, ASKED = {*range(39000, 39300)}, []                # written out: not what streams.py says
TRUE_RNG, SEED = np.random.default_rng, 39949
CELLS = ("BFQ", "WFQ", "IFQ", "BSQ", "WSQ", "BFM", "WFM", "IFM", "BSM", "WSM")


def watched(key=None):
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


near = lambda a, b, tol=1e-9: np.shape(a) == np.shape(b) and float(np.abs(np.asarray(a, float) - np.asarray(b, float)).max()) < tol
SMALL = Settings(stay=512, jump=128, start=512, floor=32)


def t_streams():
    u = S.units(True)
    ok("the study: 40 seeds in 10 cells", len(u) == 400 == len({*u}) and {v.seed for v in u} == {*range(39000, 39040)} and {v.cell for v in u} == {*CELLS})
    ok("no stream of the study is built by a check, nor by anybody but the study", all(refused(lambda: S.make(S.Unit("BFQ", 39000), r)) for r in (True, False)) and refused(lambda: S.guard(False, 39299), "alone") and refused(lambda: S.guard(True, 39000), "checks run"))
    st = {c: S.make(S.Unit(c, SEED)) for c in CELLS}
    a = st["BFQ"]
    level = np.repeat(a.order, 8)
    minutes = lambda c: 1 + 29 / 3 * st[c].theta[:, 0]
    ok("136 batches of 4 rows, 3 visits of 8 batches of four levels and 5 of the end level, never twice running", a.X.shape == (136, 4, 1) and np.bincount(a.order).tolist() == [3, 3, 3, 3, 5] and (np.diff(a.order) != 0).all())
    ok("the levels are 5, 10, 12, 20 min and 30, or 27 inside", all(near(minutes(c), np.array([5, 10, 12, 20, 27.0 if c[0] == "I" else 30])[level]) for c in CELLS) and st["BFQ"].theta.max() == 3.0)
    ok("the box ends at 30 min, the wide one at 36", all(near(1 + 29 / 3 * st[c].fam.hi, [36.0 if c[0] == "W" else 30.0]) for c in CELLS))
    ok("the two boxes see the same observations, bit by bit", all((st["B" + r].Y == st["W" + r].Y).all() and (st["B" + r].X == st["W" + r].X).all() and (st["B" + r].theta == st["W" + r].theta).all() for r in ("FQ", "FM", "SQ", "SM")))
    ok("the ten cells of a seed share order, inputs, signs", all((v.X == a.X).all() and (v.order == a.order).all() and (v.info["sign"] == a.info["sign"]).all() for v in st.values()))
    draws = lambda v: (v.Y - v.info["clean"] - (0.03 * v.info["sign"][np.repeat(v.order, 8)])[:, None]) / np.sqrt(v.info["told"] - 0.0009)[:, None]
    ok("... and the normal draws", all(near(draws(v), draws(a), 1e-9) for v in st.values()) and abs(draws(a).std() - 1) < 0.1)
    slope = lambda c, m: st[c].fam.slope((np.array(m, float) - 1) / (29 / 3)) * 3 / 29 / 2
    ok("in the plant's units the end is flat 0.04 or steep 0.27 per min, the same at 27 and 30 and up to 36", near(slope("BFQ", [24.5, 27, 30]), [0.04] * 3) and near(slope("WFQ", [24.5, 30, 36]), [0.04] * 3) and near(slope("WSQ", [24.5, 30, 36]), [0.27] * 3) and all(near(slope(c, [5, 10, 20]), [0.05, 0.27, 0.04]) for c in CELLS))
    ok("every stream has the step from 10 to 12 min", all("12" in "".join(map(str, S.make(S.Unit("BFQ", k)).order)) for k in range(39900, 39950)))
    f = a.fam
    th = np.array([0.4, 0.95, 2.9])
    ok("curve and derivative belong together", near((f.curve(th + 1e-4) - f.curve(th - 1e-4)) / 2e-4, f.slope(th), 1e-2) and near(f.jacobian(a.X[0], th[:, None])[:, :, 0], (f.ysim(a.X[0], th[:, None] + 1e-4) - f.ysim(a.X[0], th[:, None] - 1e-4)) / 2e-4, 1e-2))
    x = TRUE_RNG(2).random((400000, 1))
    signs = {S.make(S.Unit("BFQ", k)).info["sign"][4]: k for k in range(39900, 39949)}
    off = lambda c, k: float(((lambda s: (s.info["best"] - s.theta[:, 0])[np.repeat(s.order, 8) == 4])(S.make(S.Unit(c, signs[k]))) * 29 / 3).mean())
    ok("the simulator's error moves the best fit at a flat 30 min by 0.36 min, up only where the box allows it", near([off("BFQ", 1.0), off("BFQ", -1.0), off("WFQ", 1.0), off("WFQ", -1.0)], [0.0, -0.36, 0.36, -0.36], 0.001))
    u = float(f.curve(1.2)) + 0.03 * float(f.m(x).mean()) / float((f.m(x) ** 2).mean())
    ok("... which is the least squares fit of endless data", abs(float(f.curve(f.best(1.2, 0.03))) - u) < 1e-3)
    table_, trend = f.parts(a.X[0], th)
    ok("the parts give the response", near(table_[0] + trend, f.ysim(a.X[0], th[:, None])) and near(f.own_parts(a.X[0], th[:, None]).sum(1) + trend, f.ysim(a.X[0], th[:, None])))
    ok("m has mean square 1", abs((f.m(TRUE_RNG(1).random((400000, 1))) ** 2).mean() - 1) < 0.004)
    many = [S.make(S.Unit(c, k)) for c in ("BFQ", "BFM") for k in range(39900, 39920)]
    ms = lambda c, l: np.mean([((s.Y - s.info["clean"])[np.repeat(s.order, 8) == l] ** 2).mean() for s in many if s.family == c]) / 4
    ok("the residual's mean square is 0.03^2 at every level, and 0.20^2 at 10 min in a mixed cell", all(abs(ms("BFQ", l) / 0.0009 - 1) < 0.1 for l in range(5)) and abs(ms("BFM", 1) / 0.04 - 1) < 0.1 and all(abs(ms("BFM", l) / 0.0009 - 1) < 0.1 for l in (0, 2, 3, 4)))
    ok("... and the filter's judge is told that", near(a.info["told"], np.full(136, 0.0036)) and near(st["WSM"].info["told"], np.where(level == 1, 0.16, 0.0036)))
    e = np.array([[(s.Y - s.info["clean"])[np.repeat(s.order, 8) == l].mean() / 2 * s.info["sign"][l] for l in range(5)] for s in many[:20]])
    ok("the simulator's error is 0.015 at every level with the sign of the seed, the same at every visit", near(e.mean(0), [0.015] * 5, 0.0025) and {*np.concatenate([s.info["sign"] for s in many]).tolist()} == {-1.0, 1.0})
    b = st["BFM"]
    y = np.array([min(((v - b.fam.ysim(x, np.linspace(0, 3, 30001)[:, None])) ** 2).sum(1)) for x, v in zip(b.X[:40], b.Y[:40])]) / 4
    ok("s2 is the noise rule's: least SSE over the box, not below the floor", near(b.s2[:40], np.maximum(y, 0.04), 1e-5) and abs(b.s2.min() - 0.04) < 1e-12 and b.s2.max() > 0.05)
    top = b.fam.ysim(b.X[0], np.array([[3.0]]))[0]
    ok("... and data beyond the bound are judged from the bound", near(b.fam.least(b.X[0], top + b.fam.m(b.X[0])), (b.fam.m(b.X[0]) ** 2).sum()))
    ok("a cut stream has the first batches of everything", len(S.cut(b, 20).info["told"]) == 20 == len(S.cut(b, 20).info["best"]) == len(S.cut(b, 20).X) and S.cut(b, 0) is b)


def t_unused():
    with tempfile.TemporaryDirectory() as d:
        def look(name, text):
            f = Path(d, name)
            f.parent.mkdir(parents=True, exist_ok=True)
            f.write_text(text)
            r = U.used(d)
            f.unlink()
            return len(r["used"]), len(r["named"])
        ok("the search finds seeds in names, records and code, and names notes", look("a_39007.json", "{}") == (1, 0) and look("x.json", '{"seed": 39299}') == (1, 0) and look("x.py", "seed = 39949") == (1, 0) and look("x.md", "seeds 39100") == (0, 1))
        ok("... and nothing else", look("x.py", "seed = 39300") == (0, 0) and look("x.json", '{"seed": 37000}') == (0, 0) and look("tools/recall_floor/x.py", "seed = 39000") == (0, 0))


def rescaled(st, arm, a, rep):
    """The run in a box to 36 min by another route: the filter's own box, 3 units, and every width that is not a share of it, and the simulator, rescaled."""
    r = 29 / 35

    class Fam:
        dth, lo, hi = 1, np.zeros(1), np.full(1, 3.0)
        letter = st.fam.letter
        ysim = staticmethod(lambda X, th: st.fam.ysim(X, np.atleast_2d(th) / r))
        ysim32 = staticmethod(lambda X, th: st.fam.ysim(X, np.atleast_2d(th) / r).astype(np.float32))
        jacobian = staticmethod(lambda X, th: st.fam.jacobian(X, np.atleast_2d(th) / r) / r)
        parts = staticmethod(lambda X, mid: st.fam.parts(X, np.asarray(mid) / r))
        own_parts = staticmethod(lambda X, c: st.fam.own_parts(X, np.asarray(c) / r))
    old = [(m, k, getattr(m, k)) for m, k in ((F31, "Q"), (model, "Q"), (laws, "SAME_REGIME"), (F32, "LEAST"), (F31, "FARTHEST"), (jump, "SAME"))]
    try:
        for m, k, v in old:
            setattr(m, k, v * r)
        return A36.one(replace(st, fam=Fam, theta=st.theta * r), *arm.split(), a._replace(scales=tuple(v * r for v in a.scales)), rep).mean[:, 0] / r
    finally:
        for m, k, v in old:
            setattr(m, k, v)


def t_arms():
    u = S.Unit("BFM", SEED)
    st = S.cut(S.make(u), 20)
    many = dict(stay=768, jump=192, start=768, floor=48)
    r = A.ours(st, u, SMALL, many)
    ok("four arms, one ordinary and one large run of each", list(r["ordinary"]) == list(r["large"]) == ["reset rule", "mix rule", "reset learned", "mix learned"])
    ok("in the box to 30 min every arm is v5.36's filter with its prior and noise law, in minutes", all(near(r["ordinary"][k]["theta"], 1 + 29 / 3 * A36.one(st, *k.split(), SMALL, 0).mean[:, 0]) and near(r["large"][k]["theta"], 1 + 29 / 3 * A36.one(st, *k.split(), SMALL._replace(**many), 1).mean[:, 0]) for k in A.ARMS))
    ok("the floor is the plant's 0.10 in these units", min(min(v["noise"][t]) for v in r["ordinary"].values() for t in range(20)) >= 0.04 - 1e-12 and near(A36.NOISE, 0.2))
    ok("the record has both targets in minutes", near(r["truth"], 1 + 29 / 3 * st.theta[:, 0]) and near(r["best"], 1 + 29 / 3 * st.info["best"]))
    full = S.make(S.Unit("WFM", SEED))
    wide, known = S.cut(full, 60), lambda: [getattr(m, k) for m, k in A.KNOW]
    w = A.ours(S.cut(full, 20), S.Unit("WFM", SEED), SMALL, many)
    ok("the two boxes have the same observations by the record's own number", w["observed"] == r["observed"] and w["digest"] != r["digest"] and A.ours(S.cut(S.make(S.Unit("IFM", SEED)), 20), S.Unit("IFM", SEED), SMALL, many)["observed"] != r["observed"])
    ok("a run in the wide box is the one with everything else rescaled, for every arm", all(near(A.run(wide, k, SMALL, 0, 36.0).mean[:, 0], rescaled(wide, k, SMALL, 0), 1e-8) for k in A.ARMS))
    ok("... the record's too", all(near(w["ordinary"][k]["theta"], 1 + 29 / 3 * rescaled(S.cut(full, 20), k, SMALL, 0), 1e-7) for k in A.ARMS))
    ok("... and is another one than in the box to 30 min", np.abs(np.array(w["ordinary"]["mix rule"]["theta"]) - r["ordinary"]["mix rule"]["theta"]).max() > 0.01)
    before = known()
    with A.boxed(36.0) as less:
        ok("motions keep their width in minutes, the box is wider", near(less * F36.BOX, 3.0) and near(F31.Q * F31.BOX, 0.05) and near(model.Q * F31.BOX, 0.05) and near([F31.BOX, F32.BOX, F36.BOX, laws.BOX], [35 * 3 / 29] * 4))
    try:
        with A.boxed(36.0):
            raise KeyError
    except KeyError:
        pass
    ok("... and everything is put back, after a crash too", known() == before == [3.0] * 4 + [0.05 / 3] * 2)
    # one batch at 30 min, against the posterior on a grid, in both boxes
    t = int(np.flatnonzero(np.repeat(full.order, 8) == 4)[0])
    for c, top in (("BFQ", 30.0), ("WFQ", 36.0)):
        st = S.make(S.Unit(c, SEED))
        one = S.MS.Stream(c, SEED, st.fam, st.X[t:t + 1], st.Y[t:t + 1], st.theta[t:t + 1], st.s2[t:t + 1], np.array([4]), 1, 1, 0.0, {})
        g = np.linspace(0, (top - 1) * 3 / 29, 60001)
        lw = -0.5 * ((st.Y[t] - st.fam.ysim(st.X[t], g[:, None])) ** 2).sum(1) / 0.04
        w = np.exp(lw - lw.max())
        ok(f"after one batch at 30 min the estimate is the grid's, box to {top:.0f}", abs(A.run(one, "reset rule", Settings(), 0, top).mean[0, 0] - (w @ g) / w.sum()) < 0.015)


def two(a, b=None) -> dict:
    g = lambda v: dict(ratio=math.sqrt(v[0] * v[1]), low=v[0], high=v[1])
    p = dict(ordinary=g(a), large=g(b or a))
    return dict(p, word=X.judged(p["ordinary"], p["large"]))


GOOD, FAINT, FLAT, WIDE, BAD, LITTLE, SPLIT = two((0.6, 0.8)), two((0.96, 0.99)), two((0.97, 1.03)), two((0.9, 1.1)), two((1.1, 1.3)), two((1.01, 1.04)), two((1.01, 1.2), (0.99, 1.2))


def t_readings():
    ok("large runs must say the same", [v["word"] for v in (GOOD, FLAT, BAD, SPLIT)] == ["BETTER", "UNDECIDED", "WORSE", "WITHHELD"])
    r = X.paired(dict(ordinary=[1, 2, 4], large=[1, 2, 4]), dict(ordinary=[2, 4, 8], large=[2, 4, 4]))
    ok("a ratio is paired by stream, for both kinds of runs", near(r["ordinary"]["ratio"], 0.5) and near(r["large"]["ratio"], 0.5 ** (2 / 3)))
    m = X.mean(dict(ordinary=[-0.1, -0.2, -0.15], large=[-0.1, -0.2, 0.3]))
    ok("the interval of a mean is Student's", near(m["ordinary"]["high"], -0.15 + 4.302652729911275 * 0.05 / math.sqrt(3)) and m["word"] == "WITHHELD" and X.mean(dict(ordinary=[-0.1, -0.2, -0.15], large=[-0.1, -0.2, -0.15]))["word"] == "LOWER")
    ok("Q1: a loss anywhere is a loss", X.q1({"a": FLAT, "b": BAD})[0] == "IT LOSES at 1 of 2 places" and X.q1({"a": FLAT, "b": GOOD})[0] == "NO LOSS ABOVE 5 % ANYWHERE" and X.q1({"a": FLAT, "b": WIDE})[0] == "UNDECIDED")
    ok("... gains and withheld places are named", "Smaller error: b." in X.q1({"a": FLAT, "b": GOOD})[1] and "Withheld: b." in X.q1({"a": FLAT, "b": SPLIT})[1])

    cases = {"A LOSS WITHOUT THE BOUND, LARGER AT IT": [(BAD, BAD, LITTLE), (WIDE, BAD, BAD)], "A LOSS WITHOUT THE BOUND, NOT SHOWN TO BE LARGER AT IT": [(WIDE, FLAT, LITTLE), (BAD, GOOD, BAD), (FLAT, SPLIT, BAD), (SPLIT, FLAT, BAD)],
             "A SMALL LOSS AT THE BOUND: above 5 % excluded": [(LITTLE, BAD, FLAT), (LITTLE, FLAT, WIDE)],
             "THE BOUND: a loss there, larger than without it, and without it a loss above 5 % excluded": [(BAD, BAD, FLAT), (BAD, LITTLE, GOOD)],
             "A LOSS AT THE BOUND, ITS CAUSE NOT SETTLED": [(BAD, BAD, WIDE), (BAD, FLAT, FLAT), (BAD, SPLIT, FLAT), (BAD, BAD, SPLIT)],
             "NO LOSS ABOVE 5 % AT THE BOUND": [(FLAT, BAD, FLAT), (GOOD, FLAT, WIDE)], "UNDECIDED": [(WIDE, BAD, FLAT), (SPLIT, BAD, FLAT), (two((0.97, 1.03), (0.97, 1.08)), BAD, FLAT)]}
    ok("Q2: every outcome, and only by its condition", tuple(cases) == X.Q2 and all(X.q2(*e) == k for k, v in cases.items() for e in v))
    every = (GOOD, FAINT, FLAT, WIDE, BAD, LITTLE, SPLIT)
    ok("... the bound is said only where all three steps hold", all((X.q2(b, c, w) == X.BOUND) == (b["word"] == c["word"] == "WORSE" and w["word"] != "WORSE" and not X.under(b, 1.05) and X.under(w, 1.05)) for b in every for c in every for w in every))
    ok("... and a loss shown without it is never hidden", all((X.q2(b, c, w) in (X.BOTH, X.FLATNESS)) == (w["word"] == "WORSE") for b in every for c in every for w in every))
    d = lambda lo, hi, w=None: dict(ordinary=dict(low=lo, high=hi), large=dict(low=lo, high=hi), word=w or ("LOWER" if hi < 0 else "HIGHER" if lo > 0 else "UNDECIDED"))
    low, none, open_, up = d(-0.1, -0.01), d(-0.04, 0.02), d(-0.06, 0.02), d(0.01, 0.02)
    cases = {"UNDECIDED": [(d(-0.1, 0.1, "WITHHELD"), low), (low, d(-0.1, 0.1, "WITHHELD"))], "SLOWED, AND MORE THAN `mix rule`": [(low, low)], "SLOWED, NOT SHOWN TO BE MORE THAN `mix rule`": [(low, none), (low, up)],
             "NOT SHOWN TO BE SLOWED ITSELF, ONLY AGAINST `mix rule`": [(none, low), (up, low)], "NO SLOWING FOUND, and more than 0.05 excluded": [(none, none), (up, none)], "NO SLOWING FOUND, more than 0.05 not excluded": [(open_, none), (none, open_)]}
    ok("Q3: every outcome; learned that improves less than rule is not called slowed", tuple(cases) == X.Q3 and all(X.q3(*e) == k for k, v in cases.items() for e in v))
    cases = {"BORROWING LOSES AT THE BOUND": [(BAD, c, LITTLE) for c in (GOOD, BAD)], "NO GAIN SHOWN AT THE BOUND": [(WIDE, GOOD, FLAT), (SPLIT, GOOD, FLAT)],
             "A GAIN AT THE BOUND, LARGER THAN WITHOUT IT, and without it a gain above 5 % excluded": [(GOOD, GOOD, FAINT), (GOOD, GOOD, FLAT), (GOOD, FAINT, BAD)], "A GAIN AT THE BOUND, LARGER THAN WITHOUT IT": [(GOOD, GOOD, GOOD), (GOOD, GOOD, WIDE)],
             "A GAIN AT THE BOUND, SMALLER THAN WITHOUT IT (nominal)": [(GOOD, BAD, GOOD)], "A GAIN AT THE BOUND, NOT SHOWN TO DIFFER FROM THAT WITHOUT IT": [(GOOD, FLAT, GOOD), (GOOD, SPLIT, FAINT)]}
    ok("Q4: every outcome; two losses are never a gain", tuple(cases) == X.Q4 and all(X.q4(*e) == k for k, v in cases.items() for e in v))
    h = X.harm({"a": BAD, "b": SPLIT, "c": GOOD, "d": two((math.nan, math.nan))})
    ok("harm is listed place by place, and what is withheld is counted apart", h[0] == "HARM at 1 of 4 places; 1 WITHHELD, 1 without an interval" and h[1] == "a 1.20.  Withheld: b.  No interval: d." and X.harm({"b": SPLIT})[0] == "HARM NOT SHOWN at any of 1 places; 1 WITHHELD, 0 without an interval")
    ok("the largest loss that is shown, and where one on all batches is excluded", X.cost({("x", "ALL"): FLAT, ("y", "ALL"): WIDE, ("x", "END"): LITTLE, ("y", "END"): BAD, ("z", "END"): SPLIT}) == (("y", "END"), ["x"], ["y"]) and X.cost({("x", "ALL"): FLAT})[0] is None)


# RMSE (minutes) of made-up runs by the place in the stream: every arm its own, so that an answer that reads another arm shows another number
def error(cell, arm, place) -> float:
    e = dict(zip(A.ARMS, (1.0, 0.9, 1.5, 1.2)))[arm]      # mix rule / reset rule 0.9, mix learned / reset learned 0.8, mix learned / mix rule 1.333
    if place == "END":
        e *= {"mix rule": 0.7, "mix learned": 0.55}.get(arm, 1.0) if cell[:2] == "BF" else 1.0
    if place == "END" and arm == "mix learned":
        e *= {"IF": 1.1, "BS": 1.2, "WS": 1.3}.get(cell[:2], 1.0)
    if place == "STEP" and arm == "mix learned" and cell[2] == "M":
        e *= 1.5
    return e


BEST = {"WFQ": 10.85, "WFM": 11.15}                      # else 9: the two targets have to lead to other answers
SLOWED = {"reset rule": 0.05, "mix rule": 0.1, "reset learned": 0.2, "mix learned": 0.35}


def records(d, streams: int = 4) -> dict:
    m = dict(study=V.VERSION, development=True, commit="c" * 40, key="k" * 64, plan=V.launch(dict(streams=str(streams)), False))
    V.write_json(f"{d}/manifest.json", m)
    seg = [[i * 8, 8, l] for i, l in enumerate((4, 1, 4, 0, 1, 2, 4, 0))]
    kind = ["", "FIRST", "END", "FIRST", "OTHER", "STEP", "END", "OTHER"]
    for name, u in V.jobs("test", m["plan"]).items():
        r = TRUE_RNG([u.seed, S.CELLS.index(u.cell)])

        def go(arm):
            th = np.array([10 + (error(u.cell, arm, kind[t // 8]) if t % 8 < 2 else 0.5) * math.exp(0.0005 * r.standard_normal()) for t in range(64)])
            p = [0.9 - SLOWED[arm] * (u.cell[2] == "M" and t == 40) - 0.6 * (t == 16) + 1e-5 * r.standard_normal() if t % 8 == 0 and t else 0.02 for t in range(64)]
            return dict(theta=th.tolist(), noise=[[0.04, 0.05, 0.06]] * 64, change=p, recorded=7, seconds=1.0)
        V.write_json(f"{d}/{name}.json", dict(unit=list(u), digest=name, observed=f"{u.cell[0] == 'I'} {u.cell[1:]} {u.seed}", truth=[10.0] * 64, best=[BEST.get(u.cell, 9.0)] * 64, segments=seg, told=[0.05] * 64, rule=[0.04] * 64, sign=[1.0] * 5,
                                              ordinary={a: go(a) for a in A.ARMS}, large={a: go(a) for a in A.ARMS}, version=V.VERSION, name=name, manifest=m["key"], development=True, job_seconds=360.0))
    return m


def t_report():
    w = T.masks([[0, 8, 4], [8, 8, 1], [16, 8, 4], [24, 8, 0], [32, 8, 1], [40, 1, 2], [41, 8, 1], [49, 8, 2], [57, 8, 0], [65, 8, 2]], 73)
    ok("the scores have their batches", [np.flatnonzero(w[k]).tolist() for k in ("END", "STEP", "OTHER", "FIRST", "AFTER", "START")] == [[16, 17], [40, 49, 50], [32, 33, 41, 42, 57, 58, 65, 66], [8, 9, 24, 25], [16, 17, 40, 49, 50], [40, 49]] and w["ALL"].all())
    with tempfile.TemporaryDirectory() as d:
        m = records(d)
        r = T.make(d, m, {"docs/notes/v539_spec.md": "x"})
        a, md, q = r["answers"], r["markdown"], r["comparisons"]
        ask = lambda k: next(v for n, v in a.items() if n.startswith(k))
        has = lambda k, *words: all(x in ask(k)[1] for x in words)
        ok("a score is the RMSE of its batches, against either target", near(q["truth | BFQ | END | mix learned | mix rule"]["ordinary"]["ratio"], 1.2 * 0.55 / 0.63, 0.01) and near(q["best | BFQ | END | mix learned | mix rule"]["large"]["ratio"], 1.66 / 1.63, 0.005)
           and near(q["truth | WFM | STEP | mix learned | mix rule"]["ordinary"]["ratio"], 2.0, 0.01) and near(q["truth | IFQ | OTHER | mix rule | reset rule"]["ordinary"]["ratio"], 0.9, 0.01))
        ok("Q1 compares `mix learned` with `mix rule`, at 20 places of each noise state", ask("Q1: the residual below")[0].endswith(" of 20 places") and has("Q1: the residual below", "WFQ STEP", "BSQ END") and "FM" not in ask("Q1: the residual below")[1] and has("Q1: above", "BSM STEP") and has("Q1: above", "best fit in the box, no claim: IT LOSES"))
        e = [X.paired(*({k: list(T.values(E, "truth", c, arm, "END")[k].values()) for k in X.KINDS} for arm in ("mix learned", "mix rule"))) for E in [T.gather(Path(d), m)[0]] for c in ("BFQ", "WFQ")]
        for n in ("mixed", "quiet"):
            ok(f"Q2, {n}: a loss without the bound, although it is smaller at the bound", ask(f"Q2, {n} cells")[0] == X.FLATNESS and has(f"Q2, {n} cells", "Box to 30 1.04", "the box to 36 1.33", "their ratio 0.78", "steep 30 min, box to 30 1.60", "to 36 1.73", "27 min in place of 30, flat 1.46") and has(f"Q2, {n} cells", f"against the best fit {X.SMALL if n == 'mixed' else X.FLATNESS} ("))
        ok("... in the numbers of the right arms", near(e[0]["ordinary"]["ratio"], 1.048, 0.01) and near(e[1]["ordinary"]["ratio"], 1.333, 0.01))
        ok("Q3: every arm's own change at the step alone, and the differences", ask("Q3")[0] == X.MORE and has("Q3", "`mix learned` -0.35", "`mix rule` -0.10", "`reset learned` -0.20", "`reset rule` -0.05", "minus `mix rule` -0.25", "minus `reset rule` -0.15", "no claim: BFM ", "; WSM ") and "BFQ" not in ask("Q3")[1])
        ok("Q4 for both noise laws, each against its own `reset`", all(ask(f"Q4: does `{k}`")[0] == X.LARGER and near([float(x) for x in re.match(r"Against the truth: box to 30 ([.\d]+) .*?, to 36 ([.\d]+) .*?, their ratio ([.\d]+) ", ask(f"Q4: does `{k}`")[1]).groups()], [b, w, b / w], 0.006) for k, b, w in (("mix rule", 0.63, 0.90), ("mix learned", 0.44, 0.80))))
        ok("... and against the best fit", has("Q4: does `mix rule`", f"Against the best fit in the box: {X.SMALLER}; box to 30 {1.63 / 2:.2f}"))
        ok("the cost of learning: largest loss, place, size; no verdict on the noise law", ask("The cost")[0] in [f"at most {v} times the error, at {c}M STEP" for c in ("BF", "WF", "IF", "BS", "WS") for v in ("2.00", "2.01", "1.99")] and has("The cost", "0.90 to 1.8", "not excluded in BFQ", "has to be read with v5.36 and v5.37")
           and not any(k in md for k in ("SPEAKS FOR", "SPEAKS AGAINST", "SUPPORTED")))
        ok("harm is looked for in 150 places, borrowing's too, and only where it is", " of 150 places; 0 WITHHELD, 0 without" in ask("HARM")[0] and has("HARM", "WFQ END `mix learned` / `mix rule` 1.33") and all(re.search(rf"{c}M STEP `mix learned` / `reset learned` 1\.(19|20)", ask("HARM")[1]) for c in ("BF", "WF", "IF", "BS", "WS")) and "/ `reset rule`" not in ask("HARM")[1])
        ok("development, changed files and what was chosen after development data are named", all(k in md for k in ("DEVELOPMENT, NOT EVIDENCE", "Changed since the launch", "11, 12 and 13 min were then probed", "Q3 was narrowed", "was dropped after the review", "the level is 12 min", "The second launch (8 seeds) had it and showed", "A third launch (8 seeds) had the present design")))
        E = T.gather(Path(d), m)[0]
        of = lambda c, k: E["truth", c, "mix rule", "END"]["ordinary"][k] / E["truth", c, "reset rule", "END"]["ordinary"][k]
        ok("a contrast is a ratio of ratios, paired by seed", near(T.shift(E, "truth", "BFQ", "WFQ", "END", "mix rule", "reset rule")["ordinary"]["ratio"], float(np.exp(np.mean([math.log(of("BFQ", k) / of("WFQ", k)) for k in range(39900, 39904)])))))
        f = Path(d) / "test_WFQ_39901.json"
        old = f.read_text()
        for new, words in ((old.replace('"digest": "test_WFQ_39901"', '"digest": "test_BFQ_39901"'), "same stream"), (old.replace(m["key"], "0" * 64), "not that job"), (old.replace('"mix rule"', '"mix rule!"'), "not the runs"), (old.replace("False FQ 39901", "False FQ 39902"), "same observations")):
            f.write_text(new)
            ok(f"refused: {words}", new != old and refused(lambda: T.gather(Path(d), m), words))
        x = json.loads(old)
        x["large"]["mix rule"]["theta"][3] = None
        f.write_text(json.dumps(x))
        ok("an estimate that is no number is refused", refused(lambda: T.gather(Path(d), m), "not a number"))
    with tempfile.TemporaryDirectory() as d:
        ok("one seed gives numbers and no answer", T.make(d, records(d, 1), {})["answers"] == {})


def launcher(out, dev: str) -> subprocess.CompletedProcess:
    env = dict(os.environ, BRPC_V539_DEV=dev, BRPC_V539_OUT=str(out), BRPC_V539_WORKERS="4", PATH=f"{V.ROOT}/tools/mac/bin:{os.environ['PATH']}")
    return subprocess.run(["/bin/bash", str(V.ROOT / V.LAUNCHER)], env=env, capture_output=True, text=True, cwd=V.ROOT)


def t_launch():
    ok("the constants are the specification's", not refused(V.precheck))
    p = V.launch({}, True)
    ok("the study is 400 jobs and the report, takes no settings", [len(V.jobs(k, p)) for k in V.PARTS] == [400, 1] and p["batches"] == 0 and refused(lambda: V.launch(dict(streams="1"), True)))
    ok("development may not write into a study's folder, the study not elsewhere", refused(lambda: V.check_launch(V.ROOT / "figs/recall/s36/x", False), "may not write") and refused(lambda: V.check_launch("/tmp/x", True), "writes to"))
    code = {*V.basis({"streams": "1"}, False)["code"]}
    ok("the key has every file that makes a record, and none that only reads records", {*V.RUNS, *V.USED} <= code and not {*V.SUMMARY} & code and "tools/recall_noise/filters.py" in code
       and {f.name for f in (V.ROOT / "tools/recall_floor").glob("*.py")} == {Path(f).name for f in (*V.RUNS, *V.SUMMARY)} | {"test_v539.py", "faults_v539.py"})
    text = (V.ROOT / V.LAUNCHER).read_text()
    ok("the launcher counts uncommitted files of every package that is used", {"tools/" + n.split(".")[1] for n in sys.modules if n.startswith("tools.recall_")} <= {*text.split()})
    with tempfile.TemporaryDirectory() as d:
        dev, first = "--streams 1 --batches 12", "test_BFQ_39900"
        Path(d, f"{first}.json").mkdir()                 # the record cannot be written
        r = launcher(d, dev)
        log = Path(d, "s39_v539_run.log").read_text()
        ok("a failed job ends the launcher with 1, and no report is made", r.returncode == 1 and f"DONE {first} rc=1" in log and f"MISSING {first}" in log and "PART report" not in log)
        Path(d, f"{first}.json").rmdir()
        made = Path(d, "test_IFQ_39900.json").stat().st_mtime_ns
        r = launcher(d, dev)
        log = Path(d, "s39_v539_run.log").read_text()
        ok("the same command resumes, makes nothing twice, and ends with the report", r.returncode == 0 and Path(d, "report.md").is_file() and log.count("DONE test_IFQ_39900 rc=0") == 1 and Path(d, "test_IFQ_39900.json").stat().st_mtime_ns == made)
        x = json.loads(Path(d, f"{first}.json").read_text())
        st = S.cut(S.make(S.Unit("BFQ", 39900)), 12)
        ok("a job has the specification's particles", near(x["ordinary"]["mix learned"]["theta"], 1 + 29 / 3 * A36.one(st, "mix", "learned", Settings(stay=4096), 0).mean[:, 0]) and near(x["large"]["mix rule"]["theta"], 1 + 29 / 3 * A36.one(st, "mix", "rule", Settings(stay=16384, jump=2048, start=16384, floor=1024), 1).mean[:, 0]))
        x, st = json.loads(Path(d, "test_WFM_39900.json").read_text()), S.cut(S.make(S.Unit("WFM", 39900)), 12)
        ok("... and a wide cell its box", near(x["large"]["mix learned"]["theta"], 1 + 29 / 3 * rescaled(st, "mix learned", Settings(stay=16384, jump=2048, start=16384, floor=1024), 1), 1e-7))
        ok("other settings are refused in the same folder", (lambda r: r.returncode == 1 and "other runs" in r.stderr)(launcher(d, dev.replace("12", "13"))))
        m = json.loads(Path(d, "manifest.json").read_text())
        m["code"]["tools/recall_floor/streams.py"] = "0" * 64
        Path(d, "manifest.json").write_text(json.dumps(m))
        r = subprocess.run([sys.executable, "-W", "ignore", "-m", "tools.recall_floor.run_v539", "run", first, "--out", d], capture_output=True, text=True, cwd=V.ROOT)
        ok("changed code is refused by a job", r.returncode == 1 and "changed since the launch: code tools/recall_floor/streams.py;" in r.stderr)


TESTS = [t_streams, t_unused, t_arms, t_readings, t_report, t_launch]


def main(names) -> int:
    known = {f.__name__: f for f in TESTS}
    if bad := [n for n in names if n not in known]:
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
