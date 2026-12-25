"""Checks of v5.25 (docs/notes/v525_spec.md with its amendment: "Checks the code must pass before the scored run" and the amendment's points 1, 2, 4 and 7).  Run from the repository root:

    python -m tools.recall_memory.test_v525 [t_forecast ...]

DEVELOPMENT STREAMS ONLY (stream seeds 1083-1085, splits 430-459) and parts of them (some of their segments, one after the other).  This process cannot build another stream, nor open a file of the
scored ones: figs/recall/s25 and s13's records of R4 and R20 (WATCH below, set before anything is imported that could).  The one other stream is the paper's own, for the pre-flight.
BRPC_V525_QUICK=1    parts instead of whole development streams, one stream for the grid and the pilot: what the injected faults run with
BRPC_V525_SMOKE      the folder of a finished development launch of figs/recall/logs/s25_v525_run.sh: adds t_smoke, and with the pilot's streams in it the pilot's numbers for the paper's methods
faults_v525.py injects faults into the code and expects these checks to fail."""
from __future__ import annotations

import ast
import contextlib
import copy
import io
import json
import math
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from functools import lru_cache
from pathlib import Path
from types import SimpleNamespace

import numpy as np
from scipy import stats

from calib.recall import dim_real as D

BUILT = []                                               # every stream this process has made: (name, seed, split)


def _watch() -> None:
    """Module text: refuses every stream but the development ones, whatever asks for it, and the files of the scored ones."""
    real = D.make_real_stream

    def make_real_stream(name, seed, *a, **k):
        split = k.get("split_id")
        if (name, int(seed), split, a) == ("plant1", 0, None, ()):            # the paper's own stream, for the pre-flight
            return real(name, seed, **k)
        if a or int(seed) not in range(1083, 1086) or split is None or int(split) not in range(430, 460):
            raise SystemExit(f"FAIL  a check asked for stream seed {seed}, split {split}")
        BUILT.append((name, int(seed), int(split)))
        return real(name, seed, *a, **k)

    def opened(event, args):
        if event == "open" and isinstance(args[0], (str, bytes)):
            f = os.fsdecode(args[0]).replace(os.sep, "/")
            if re.search(r"figs/recall/s25/|s13/brpc_compare/runs/\w+_R(4|20)_", f):
                raise SystemExit(f"FAIL  a check opened {f}")
    D.make_real_stream = make_real_stream
    sys.addaudithook(opened)


_watch()

import tools.compare_brpc_plantsim as C                  # noqa: E402
from tools.recall_nine import networks as N              # noqa: E402

from . import kernel as K                                # noqa: E402
from . import laws as L                                  # noqa: E402
from . import memory as M                                # noqa: E402
from . import paper as P                                 # noqa: E402
from . import report as RE                               # noqa: E402
from . import run_v525 as V                              # noqa: E402
from . import scores as X                                # noqa: E402
from . import streams as S                               # noqa: E402

QUICK = bool(os.environ.get("BRPC_V525_QUICK"))
PARTS = {"R20": (S.Unit("R20", 1084, 440), (0, 1, 2, 3, 4)), "R4": (S.Unit("R4", 1085, 450), (1, 2, 6, 7))}         # 25 10 30 15 30 min, where the veto refuses all of the first 30; and 15 5 15 5
PILOT = [S.Unit(a, s, k) for a in ("R20", "R4") for s, k in ((1083, 430), (1084, 440), (1085, 450))]
CUTS = {"R20": (4, 17, 20), "R4": (7, 23, 30)}           # the batch t after which the responses are replaced; the middle one is the last batch of a segment
REAL = tuple(M.MAIN) + tuple(M.REFERENCES)


# ------------------------------------------------------------------------------------------------------------ helpers
def ok(what: str, cond, detail: str = "") -> None:
    print(("ok    " if cond else "FAIL  ") + what + (f"  [{detail}]" if detail and not cond else ""), flush=True)
    if not cond:
        raise SystemExit(1)


def refused(f, words: str) -> bool:
    try:
        with contextlib.redirect_stdout(io.StringIO()):
            f()
    except SystemExit as e:
        return words in str(e)
    return False


@contextlib.contextmanager
def patched(*items):
    """Attributes set for a while: (object, name, value) .."""
    old = [(o, k, getattr(o, k)) for o, k, _ in items]
    try:
        for o, k, v in items:
            setattr(o, k, v)
        yield
    finally:
        for o, k, v in old:
            setattr(o, k, v)


same = lambda a, b: np.array_equal(np.asarray(a), np.asarray(b), equal_nan=True)


def part(u: S.Unit, picks, raw=None) -> SimpleNamespace:
    """The Stream made of some segments of a development stream, one after the other."""
    st = copy.copy(C.rebuilt(u.arm, u.seed, u.split))
    batches, segments, seen = [], [], set()
    for i, g in enumerate(picks):
        s = st.segments[g]
        segments.append(dict(s, tau=len(batches), revisit=s["reg"] in seen))
        batches += [dict(b, seg=i) for b in st.batches[s["tau"]:s["tau"] + s["len"]]]
        seen.add(s["reg"])
    st.batches, st.segments = batches, segments
    return S.seen(st, u, raw)


@lru_cache(None)
def small(arm: str) -> SimpleNamespace:
    """A part of a development stream with its laws and arms."""
    s = part(*PARTS[arm])
    laws = L.run(s)
    return SimpleNamespace(s=s, laws=laws, a=M.run(s, laws))


@lru_cache(None)
def whole(u: S.Unit) -> SimpleNamespace:
    s = S.make(u, False)
    laws = L.run(s)
    return SimpleNamespace(s=s, laws=laws, a=M.run(s, laws))


def made_laws(s, seed: int, particles: int = 9) -> SimpleNamespace:
    """Laws that no filter has made: random thetas, weights, selections (ties and several segments of different levels among them) and veto choices.  They meet every branch of the memory."""
    g, e, T = np.random.default_rng([525, seed]), D.emulator(), len(s.rows)
    # near the truth, so that the check accepts some histories and refuses others
    law = lambda t: L.Law(e.theta_s(np.clip(s.truth.theta[t] + g.normal(0, 1.0, particles), 1, 30)), (lambda w: w / w.sum())(g.random(particles)), s.x)
    local, selection, used = [law(t) for t in range(T)], [], []
    for t in range(T):
        first = s.segments[int(s.seg[t])][0]
        if first == 0 or g.random() < 0.1:
            selection.append(None)
        else:
            like = [a for a in range(first) if s.truth.level[int(s.seg[a])] == s.truth.level[int(s.seg[t])]]
            a = np.array(like[:4] if like and g.random() < 0.7 else g.choice(first, 4))
            selection.append((a, np.full(4, 0.25) if g.random() < 0.5 else (lambda w: w / w.sum())(g.random(4))))
        used.append(selection[-1] is not None and g.random() < 0.6)
    borrow = [law(t) if u else v for t, (u, v) in enumerate(zip(used, local))]
    return SimpleNamespace(local=local, borrow=borrow, used=np.array(used), selection=selection)


# ------------------------------------------------------------------------------------------------------------ 1. guards and rows
def t_guards():
    study, dev = S.units(True), S.units(False)
    want = {(a, s, 400 + 10 * (s - 1080) + j) for a in ("R4", "R20") for s in (1080, 1081, 1082) for j in range(10)}
    ok("the study has the 60 streams of the specification, a development run only seeds 1083-1085 and splits 430-459", {tuple(u) for u in study} == want and len(study) == 60 and len(dev) == 60
       and {(u.seed, u.split) for u in dev} == {(1083 + i, 430 + 10 * i + j) for i in range(3) for j in range(10)} and [u.split % 10 for u in study] == sorted(u.split % 10 for u in study))
    asked = []
    with patched((C, "rebuilt", lambda *a: asked.append(a) or S.fail("a stream was built"))):
        never = [S.Unit(a, s, k) for a in S.ARMS for s, k in ([(s, k) for s in (1090, 1091, 1092) for k in (400, 430, 500)] + [(s, k) for s in (1080, 1083, 1090) for k in range(500, 530)])]
        bad = [(u, study_) for u in never for study_ in (True, False) if not refused(lambda: S.make(u, study_), "never used")]
        ok("stream seeds 1090-1092 and splits 500-529 are refused by name in the study and in development, before a stream is built", not bad and not asked, str(bad[:3]))
        other = [(u, False) for u in study] + [(u, True) for u in dev] + [(S.Unit("R4", 1083, 440), False), (S.Unit("R4", 1080, 410), True), (S.Unit("P4", 1083, 430), False), (S.Unit("R4", 1086, 460), False),
                                                                        (S.Unit("R4", 1083, 429), False), (S.Unit("R4", 9, 430), False)]
        bad = [v for v in other if not refused(lambda: S.make(*v), "not a")]
        ok("a scored stream is refused in development, a development stream in the study, and every pair that is neither", not bad and not asked, str(bad[:3]))
        given = [dict(seeds=[1090], splits=1), dict(seeds=[1080], splits=1), dict(seeds=[1083, 1083], splits=1), dict(seeds=[1083], splits=0), dict(seeds=[1083], splits=11), dict(splits=1), dict(seeds=[1083])]
        ok("... and by the settings of a launch; the study takes none", all(refused(lambda: V.plan(g, False), "a development launch needs") for g in given) and refused(lambda: V.plan(given[0], True), "no settings"))
    with patched((S, "DEVELOPMENT", dict(seeds=(1089, 1090, 1091), first=490))):
        ok("... also if a table of streams held one", refused(lambda: S.units(False), "never used"))
    names = {f.name: {n.attr if isinstance(n, ast.Attribute) else n.id for n in ast.walk(ast.parse(f.read_text())) if isinstance(n, (ast.Attribute, ast.Name))} for f in Path(S.__file__).parent.glob("*.py")
             if not f.name.startswith(("test_", "faults_"))}
    ok("make() is the only door: no other module of the package builds a stream", [k for k, v in names.items() if v & {"rebuilt", "make_real_stream", "make_panel_stream", "replay_order"}] == ["streams.py"])
    ok("this process refuses scored streams and their files itself", refused(lambda: C.rebuilt("R4", 1080, 400), "a check asked for") and refused(lambda: open("figs/recall/s25/report.json"), "a check opened")
       and refused(lambda: open(f"{P.S13}/brpc_R4_C-E_s1080_k400.json"), "a check opened"))


@lru_cache(None)
def crossing() -> tuple:
    """(unit, segments) of a development stream whose repeated observation lies in two visits of 5 min, with another level between them."""
    for u in S.units(False):
        if u.arm == "R4":
            s = S.make(u, False)
            at = {int(r): int(s.seg[t]) for t, rows in enumerate(s.rows) for r in rows if r in S.COPIES}
            if len(at) == 2 and len(set(at.values())) == 2:
                a, b = sorted(at.values())
                between = next(g for g in range(a + 1, b) if s.truth.level[g] != 0)
                return u, (a, between, b), at
    raise SystemExit("FAIL  no development stream has the repeated observation in two visits")


def t_rows():
    """The amendment's point 1."""
    p, d = S.plant(), D.plant_frame(1)
    key = [tuple(v) for v in d[["W", "R", "M1", "M2", "Q"]].to_numpy()]
    twins = [(i, j) for i in range(1200) for j in range(i + 1, 1200) if key[i] == key[j]]
    full = [(i, j) for i, j in twins if d["NetRevenue"][i] == d["NetRevenue"][j] and d["CustomerLbd_min"][i] == d["CustomerLbd_min"][j]]
    ok("mode 1 holds one observation twice, t = 47 and t = 180, and 16 rows that share their inputs with another", full == [S.COPIES] == [(46, 179)] and [int(d["t"][i]) for i in S.COPIES] == [47, 180]
       and sorted({v for q in twins for v in q}) == list(S.alike()) and len(S.alike()) == 16)
    H = np.array([5, 46, 7, 179])
    ok("a borrowed row goes if its other copy is near, and only then", S.without_copies(H, [1], [179]).tolist() == [5, 7, 179] and S.without_copies(H, [46], []).tolist() == [5, 46, 7]
       and S.without_copies(H[:2], [179, 46]).tolist() == [5] and S.without_copies(H, [5, 7], []).tolist() == H.tolist() and len(S.without_copies([], [46])) == 0)
    u, picks, at = crossing()
    s = part(u, picks)
    laws = made_laws(s, 1)
    first = s.segments[2][0]
    laws.selection = [None] * first + [(np.array([0, 1]), np.array([.5, .5]))] * (len(s.rows) - first)       # always the first visit of 5 min
    pool, seen = set(np.concatenate(s.rows[:s.segments[0][1]]).tolist()), {}
    own = [t for t, rows in enumerate(s.rows) if t >= first and set(S.COPIES) & set(rows.tolist())][0]
    with patched((M, "check", lambda law, y, H, now, k=None: (seen.setdefault(len(now) // 4 if set(now.tolist()) <= set(np.concatenate(s.rows[first:]).tolist()) else -1, H) is not None and len(H) > 0, 0.0, 1.0))):
        a, b = M.run(s, laws), M.run(s, laws, drop=False)
    off = [len(pool) - len(seen[t - first + 1]) for t in range(first, len(s.rows))]
    ok(f"{u.name}, a visit of 5 min whose batch {own - first + 1} holds the copy of a stored row: the stored row is offered until that batch is the next to forecast, and from then on it is not",
       off == [int(t + 1 >= own) for t in range(first, len(s.rows))] == [g["dropped"] for g in a.gates[first:]] and not any(g["dropped"] for g in b.gates), str((off, own - first)))
    rows = np.concatenate(s.rows[1:])
    ok("... with the forecast of the other copy it matters: nearly the response itself when the copy may be borrowed", abs(b.values["3"][0] - s.y[rows])[np.isin(rows, S.COPIES)][-1] < 0.01
       and not same(a.values["3"], b.values["3"]))
    st = C.rebuilt(*u)
    twice = copy.copy(st)
    twice.batches = [*st.batches[:-1], dict(st.batches[-1], rows=st.batches[0]["rows"], x=st.batches[0]["x"], y=st.batches[0]["y"])]
    ok("a stream with a row twice, or with other responses than its rows, stops", refused(lambda: S.seen(twice, u), "a row is used twice")
       and refused(lambda: S.seen(SimpleNamespace(**dict(vars(st), batches=[dict(b, y=b["y"] + 1e-9) for b in st.batches])), u), "does not hold the inputs and responses"))
    n = np.array
    ok("a forecast in which a row comes twice, or a borrowed copy of a near row, stops", all(refused(lambda: M.unique((n(b), n(o)), n(x), True), w) for b, o, x, w in (
        ([1, 1], [2], [3], "used twice"), ([1], [1], [3], "used twice"), ([1], [2], [1], "used twice"), ([1], [2], [2], "used twice"), ([46], [179], [3], "repeated observation"), ([179], [2], [46], "repeated observation")))
       and M.unique((n([46, 179]), n([2])), n([3]), True) is None and M.unique((n([1]), n([46, 179])), n([3]), True) is None and M.unique((n([46]), n([179])), n([3]), False) is None)


# ------------------------------------------------------------------------------------------------------------ 2. the theta laws
def t_laws():
    """Check 2: the posterior means of the LOCAL and BORROW laws and the veto's choices are v5.22's flat and veto, exactly."""
    from tools.recall_compare import ours as O22         # read by this check alone: the study does not import it (t_code), so an edit there can stop this check and nothing else
    for arm in ("R20", "R4"):
        w = small(arm) if QUICK else whole(PARTS[arm][0])
        s, laws, u = w.s, w.laws, w.s.unit
        v = SimpleNamespace(part=u.arm, seed=u.seed, split=u.split, repetition=0, real=True, batches=s.st.batches, segments=s.segments, theta=s.truth.theta)
        out = O22.Ours(v, N.Emulators()).run(s.segments, False)["A"]
        ok(f"{u.name}: our LOCAL and BORROW laws have v5.22's flat and veto as means, number for number, and its veto's choices ({int(laws.used.sum())} of {len(laws.used)} batches borrow)",
           same(laws.theta["local"], out["flat"]) and same(laws.theta["borrow"], out["veto"]) and laws.used.tolist() == out["used"] and laws.used.any() and [v is not None for v in laws.selection] == out["fired"]
           and (arm == "R4" or any(f and not u_ for f, u_ in zip(out["fired"], out["used"]))),
           f"{np.abs(laws.theta['local'] - out['flat']).max():.2e} {np.abs(laws.theta['borrow'] - out['veto']).max():.2e}")
        ok("... 1,024 particles with weights that add to 1; where the veto refuses, the BORROW law is the LOCAL one itself", all(len(q.w) == 1024 and abs(q.w.sum() - 1) < 1e-12 for q in laws.local + laws.borrow)
           and all((b is a) == (not u_) for a, b, u_ in zip(laws.local, laws.borrow, laws.used)))
    law, rows = laws.local[5], np.concatenate(s.rows[:2])
    f = D.emulator().y_sim(s.x[rows], law.theta)
    ok("a law's curves are emulator A at its thetas, in any order and from the table too", same(law.at(rows[::-1]), f[:, ::-1]) and same(law.at(rows), f) and law.at([]).shape == (1024, 0))
    law.forget()


# ------------------------------------------------------------------------------------------------------------ 5. kernel and scale
def t_scale():
    """Check 5, second half: our inverse transform is the runner's."""
    R, p = C.runner(), S.plant()
    a, b = S.to_raw(p.y), R.gt.y_s_to_raw(p.y)
    grid = np.linspace(-6, 4, 501)
    ok("all 1,200 rows and a wide grid: our way back to raw NetRevenue is the runner's to 1e-9 relative, and the rows' own revenue to their single precision", np.abs(a / b - 1).max() <= 1e-9
       and np.allclose(S.to_raw(grid), R.gt.y_s_to_raw(grid), rtol=1e-9, atol=1e-6) and np.abs(a / p.raw - 1).max() < 1e-5)
    ok("... and there again: the standardised scale", np.abs(S.to_std(p.raw) - p.y).max() < 1e-6 and np.abs(S.to_std(S.to_raw(grid)) - grid).max() < 1e-9 and S.to_raw(np.zeros((3, 2))).shape == (3, 2))


def t_kernel():
    """Check 5, first half, and the likelihood behind the sensitivity of the amendment's point 7."""
    f = K.fit_mode0()
    ok("maximum likelihood on mode 0 alone gives l in 0.94-0.98 and rho in 0.012-0.017; the constants are used as written", 0.94 <= f["l"] <= 0.98 and 0.012 <= f["rho"] <= 0.017 and not f["edge"] and f["rows"] == 1200
       and K.MODE0 == (0.96, 0.0144), str(f))
    a, b = (d[[*D.X_COLS, "CustomerLbd_min"]].to_numpy(float) for d in (D.plant_frame(0), D.plant_frame(1)))
    ok("... mode 0 has the inputs of mode 1 with other theta: no pair (inputs, theta) in common", {tuple(v[:5]) for v in a} == {tuple(v[:5]) for v in b} and not {tuple(v) for v in a} & {tuple(v) for v in b})
    g = np.random.default_rng(5)
    x, th = g.normal(size=(60, 5)), g.normal(size=60)
    r = np.sin(x[:, 0]) * 0.2 + 0.03 * g.normal(size=60)
    dx, dt = K.squares(x, x), K.squares(th[:, None], th[:, None])

    def direct(l, rho, lt=None):
        cov = np.array([[math.exp(-sum((x[i, k] - x[j, k]) ** 2 for k in range(5)) / (2 * l * l) - (0 if lt is None else (th[i] - th[j]) ** 2 / (2 * lt * lt))) + rho * (i == j) for j in range(60)] for i in range(60)])
        v = float(r @ np.linalg.solve(cov, r)) / 60
        return -stats.multivariate_normal(np.zeros(60), v * cov).logpdf(r) / 60
    ok("the likelihood is the Gaussian one at its best variance, with and without the kernel on theta", all(abs(K.objective(np.log(q), dx, r, dt if len(q) > 2 else None)[0] - direct(*q)) < 1e-9
                                                                                                         for q in ((1.0, .02), (2.5, .3), (1.0, .02, .7), (.4, 1e-3, 2.0))))
    step = lambda p, i: (K.objective(p + 1e-5 * np.eye(len(p))[i], dx, r, dt if len(p) > 2 else None)[0] - K.objective(p - 1e-5 * np.eye(len(p))[i], dx, r, dt if len(p) > 2 else None)[0]) / 2e-5
    ok("... and its gradient is its slope", all(np.allclose(K.objective(p, dx, r, dt if len(p) > 2 else None)[1], [step(p, i) for i in range(len(p))], atol=1e-7) for p in (np.array([.1, -3.]), np.array([.5, -1., -.5]))))
    f = K.fit_segment(x, r)
    grid = min(K.objective((a, b), dx, r)[0] for a in np.linspace(*np.log(K.BOX["l"]), 45) for b in np.linspace(*np.log(K.BOX["rho"]), 45))
    ok("the fit on one segment is no worse than a fine grid over its box and says when it ends on the edge", f["value"] <= grid + 1e-12 and set(f) == {"l", "rho", "value", "rows", "edge"}
       and K.fit_segment(x, np.exp(-0.1 * K.squares(x, x[:1])[:, 0]))["edge"] != [], str((f, grid)))


# ------------------------------------------------------------------------------------------------------------ 4. the forecast
def by_formula(x, y, theta, w, D_, new, l, rho) -> tuple:
    """The specification's lines for one row after the other: (centres [M, rows], squared scales [M, rows], nu)."""
    e = D.emulator()
    c = lambda a, b: math.exp(-float(((x[a] - x[b]) ** 2).sum()) / (2 * l * l))
    f = lambda i, q: float(e.y_sim(x[q:q + 1], theta)[i, 0])                # row by row, all thetas at once: the network computes in single precision, and one theta alone rounds otherwise
    mu, s2 = np.zeros((len(theta), len(new))), np.zeros((len(theta), len(new)))
    Ci = np.linalg.inv(np.array([[c(a, b) + rho * (a == b) for b in D_] for a in D_])) if len(D_) else np.zeros((0, 0))
    for j, q in enumerate(new):
        k = np.array([c(a, q) for a in D_])
        a = Ci @ k
        for i in range(len(theta)):
            r = np.array([y[v] - f(i, v) for v in D_])
            mu[i, j] = f(i, q) + a @ r
            s2[i, j] = 2 * (0.10 ** 2 + r @ Ci @ r / 2) * (1 + rho - k @ a) / (2 + len(D_))
    return mu, s2, 2 + len(D_)


def t_forecast():
    """Check 4 and the formulas."""
    p, g, e = S.plant(), np.random.default_rng(7), D.emulator()
    rows = lambda n: g.permutation(200)[:n]
    law = L.Law(e.theta_s(np.array([4.2, 5.0, 5.5, 6.3])), np.array([.1, .4, .3, .2]), p.x)
    for n in (0, 1, 7):
        q = rows(n + 3)
        D_, new = q[:n], q[n:]
        mu, s2, nu = M.particles(law, p.y, D_, new, K.MODE0)
        a, b, c_ = by_formula(p.x, p.y, law.theta, law.w, D_, new, 0.96, 0.0144)
        out = M.forecast(law, p.y, D_, new)
        at = lambda v, j: sum(w * stats.t.cdf((v - a[i, j]) / math.sqrt(b[i, j]), c_) for i, w in enumerate(law.w))
        ok(f"|D| = {n}: centres, scales and degrees of freedom are those of the specification's lines, the point is their weighted mean", np.abs(mu - a).max() < 1e-10 and np.abs(s2 / b - 1).max() < 1e-9 and nu == c_
           and np.abs(out[0] - law.w @ a).max() < 1e-10)
        ends = M.ends(law, mu, np.sqrt(s2), nu, None)
        ok("... and without thinning the interval cuts 5 % of the mixture off at either side", all(abs(at(ends[0, j], j) - .05) < 1e-7 and abs(at(ends[1, j], j) - .95) < 1e-7 for j in range(3)))
    D_, new = rows(40)[:35], np.array([190, 191, 192])
    D_ = D_[~np.isin(D_, new)]
    Cov = K.c(p.x[D_], p.x[D_], K.MODE0) + 0.0144 * np.eye(len(D_))
    bar = lambda v: law.w @ law.at(v)
    want = bar(new) + np.linalg.solve(Cov, K.c(p.x[D_], p.x[new], K.MODE0)).T @ (p.y[D_] - bar(D_))
    ok("sum_i w_i mu_i = fbar(x*) + a' (y_D - fbar(X_D)) to 1e-10", np.abs(M.forecast(law, p.y, D_, new)[0] - want).max() < 1e-10)
    one = L.Law(law.theta[:1], np.ones(1), p.x)
    for n in (0, 12):
        mu, s2, nu = M.particles(one, p.y, D_[:n], new, K.MODE0)
        t = np.array([mu[0] + stats.t.ppf(q, nu) * np.sqrt(s2[0]) for q in (.05, .95)])
        ok(f"one particle, |D| = {n}: the interval is the Student-t's to 1e-6, {nu:g} degrees of freedom", np.abs(M.forecast(one, p.y, D_[:n], new)[1:] - t).max() < 1e-6 and nu == 2 + n)
    # a row of D with the inputs of x*: rows 93 and 739 share them
    y = p.y.copy()
    ok("a row of D with the inputs of x* gives its response back as rho goes to 0, whatever theta says", all(abs(M.forecast(law, y, np.array([93, 3, 4, 5]), np.array([739]), K.Kernel(0.96, 10.0 ** -k))[0, 0] - y[93]) < 10.0 ** (1 - k)
                                                                                                           for k in (4, 6, 8)))
    ok("only the rows of D and the inputs of x* are read", same(M.forecast(law, np.where(np.isin(np.arange(1200), D_), p.y, np.nan), D_, new), M.forecast(law, p.y, D_, new)))


def t_thin():
    """Check 4: 128 particles in place of 1,024 move no end of an interval by more than 0.005: every interval of every arm on two streams, against the one from all particles."""
    real, seen = M.ends, dict(far=0.0, ends=0, thinned=0)

    def both(law, mu, scale, nu, thin=M.THIN):
        a, b = real(law, mu, scale, nu, thin), real(law, mu, scale, nu, None)
        seen.update(far=max(seen["far"], float(np.abs(a - b).max())), ends=seen["ends"] + a.size, thinned=seen["thinned"] + a.size * (thin == 128))
        return a
    for arm in ("R20", "R4"):
        w = small(arm) if QUICK else whole(PARTS[arm][0])
        with patched((M, "ends", both)):
            a = M.run(w.s, w.laws)
        ok(f"{w.s.unit.name}: ... the arms are the same run", all(same(a.values[k], w.a.values[k]) for k in M.ARMS))
    ok(f"thinning to 128 particles moves none of {seen['ends']:,} ends ({seen['thinned']:,} thinned) by more than 0.005 (at most {seen['far']:.4f})", seen["far"] <= 0.005 and seen["thinned"] > seen["ends"] / 2, str(seen))


# ------------------------------------------------------------------------------------------------------------ the memory and the arms
def by_hand(s, laws, copies: bool = True) -> SimpleNamespace:
    """The specification's memory, check and arms written again without a function of the package: point forecasts of every arm, decisions and labels."""
    e, T = D.emulator(), len(s.rows)
    twin = {46: 179, 179: 46}
    k = lambda A, B, l: np.array([[math.exp(-float(((s.x[a] - s.x[b]) ** 2).sum()) / (2 * l * l)) for b in B] for a in A]).reshape(len(A), len(B))
    f = lambda law, rows: e.y_sim(s.x[rows], law.theta) if len(rows) else np.zeros((len(law.w), 0))
    seg_rows = [[int(r) for b in s.rows[a:a + n] for r in b] for a, n in s.segments]
    level, labels, out = s.truth.level, dict(check=[], veto=[], own=[]), {a: [] for a in M.ARMS}
    facts, own = [], None

    def judge(law, H, now, l, rho):
        if not H:
            return False, math.nan, math.nan
        fn, fh = law.w @ f(law, now), law.w @ f(law, H)
        told = k(now, H, l) @ np.linalg.inv(k(H, H, l) + rho * np.eye(len(H))) @ (s.y[H] - fh)
        hist, sim = np.mean((s.y[now] - fn - told) ** 2), np.mean((s.y[now] - fn) ** 2)
        return bool(hist < max(0.01, sim)), hist, sim

    def point(law, D_, new, l=0.96, rho=0.0144):
        if not D_:
            return law.w @ f(law, new)
        A = k(new, D_, l) @ np.linalg.inv(k(D_, D_, l) + rho * np.eye(len(D_)))
        return law.w @ (f(law, new) + (s.y[D_] - f(law, D_)) @ A.T)
    for t in range(T):
        g = int(s.seg[t])
        a, n = s.segments[g]
        now, new = [int(r) for b in s.rows[a:t + 1] for r in b], [int(r) for r in s.rows[t + 1]] if t + 1 < T else []
        near = set(now) | set(new)
        drop = lambda H: [r for r in H if not (copies and twin.get(r) in near)]
        top = None
        if laws.selection[t] is not None:
            mass = [0.0] * g
            for entrance, w in zip(*laws.selection[t]):
                mass[[i for i, (b, m) in enumerate(s.segments) if b <= entrance < b + m][0]] += float(w)
            top = mass.index(max(mass))
        pick = lambda who: [] if top is None else drop([r for i in range(g) if labels[who][i] == labels[who][top] for r in seg_rows[i]])
        H = pick("check")
        yes, *numbers = judge(laws.local[t], H, now, 0.96, 0.0144)
        Hv = pick("veto") if laws.used[t] else []
        Ho = pick("own") if own else []
        yes_own = judge(laws.local[t], Ho, now, *own)[0] if own else False
        lower = sorted({level[i] for i in range(g)} - {level[g]}, key=lambda v: abs(v - level[g]) + (0.5 if v > level[g] else 0))
        Hw = drop([r for i in range(g) if lower and level[i] == lower[0] for r in seg_rows[i]])
        yes_w = judge(laws.local[t], Hw, now, 0.96, 0.0144)[0]
        Hk = drop([r for i in range(g) if level[i] == level[g] for r in seg_rows[i]])
        if t == s.segments[0][1] - 1:
            fit = K.fit_segment(s.x[now], s.y[now] - laws.local[t].w @ f(laws.local[t], now))
            own = fit["l"], fit["rho"]
        if new:
            lo, bo = laws.local[t], laws.borrow[t]
            for arm, v in {"1": (lo, now), "2": (bo, now), "3": (lo, H * yes + now), "4": (bo, H * yes + now), "S": (lo, []), "O": (bo, Hk + now), "V": (bo, Hv + now), "W": (lo, Hw * yes_w + now)}.items():
                out[arm].append(point(*v, new))
            for arm, D_ in (("1k", now), ("3k", Ho * yes_own + now)):
                out[arm].append(point(lo, D_, new, *own) if own else np.full(len(new), np.nan))
        facts.append(((yes, yes_w, yes_own, len(H), bool(Hw), top, lower[0] if lower else None), numbers))
        if t == a + n - 1:
            for who, accepted in (("check", yes), ("veto", bool(laws.used[t])), ("own", yes_own)):
                labels[who].append(labels[who][top] if accepted and top is not None else 1 + max(labels[who], default=-1))
    return SimpleNamespace(point={a: np.concatenate(v) for a, v in out.items()}, facts=facts, labels=labels)


def agree(s, laws) -> tuple:
    """(largest difference of a point forecast between memory.run and by_hand, the decisions and labels that differ, the run)."""
    a, b = M.run(s, laws), by_hand(s, laws)
    far = {k: float(np.nanmax(np.abs(a.values[k][0] - b.point[k]))) for k in M.ARMS}
    got = [(g["check"], g["wrong"], g["own_check"], g["offered"], g["wrong_offered"], g["candidate"], g["wrong_level"]) for g in a.gates]
    bad = [t for t, (p, (q, v), g) in enumerate(zip(got, b.facts, a.gates)) if p != q or not np.allclose([g["s_hist"], g["s_sim"]], v, rtol=1e-6, atol=1e-10, equal_nan=True)] + [k for k, w in (("check", "check"), ("veto", "veto"), ("own kernel", "own")) if a.labels[k] != b.labels[w]]
    bad += [k for k in M.ARMS if not same(np.isnan(a.values[k][0]), np.isnan(b.point[k]))]
    return max(far.values()), bad, a


def t_arms():
    """The memory, the check, the labels and every arm against the specification written again (by_hand)."""
    seen = dict(accepted=0, refused=0, impure=0, veto_differs=0, wrong=0, split=0)
    u, picks, _ = crossing()
    for i, s in enumerate([part(*PARTS["R20"]), part(PARTS["R4"][0], (0, 3, 1, 6)), part(*PARTS["R4"]), part(u, picks)]):               # the second: 20 10 15 15 min, two wrong levels equally near
        laws = made_laws(s, 10 + i)
        far, bad, a = agree(s, laws)
        ok(f"random laws and selections {i + 1} on {s.unit.name}: every arm's points to 1e-8, the check's two numbers, every decision and label", far < 1e-8 and not bad, f"{far:.2e} {bad[:6]}")
        seen["apart"] = max(seen.get("apart", 0), min(np.abs(a.values[p][0] - a.values[q][0]).max() for p, q in (("4", "O"), ("4", "V"), ("O", "V"))))
        offered = [g for g in a.gates if g["offered"]]
        for k, v in dict(accepted=sum(g["check"] for g in offered), refused=sum(not g["check"] for g in offered), impure=sum(g["pure"] is False for g in a.gates), wrong=sum(g["wrong"] for g in a.gates),
                         veto_differs=sum(g["check"] != g["veto"] for g in offered), split=int(a.labels["check"] != a.labels["veto"])).items():
            seen[k] += v
    ok("... which meet every branch: histories accepted and refused, labels that mix levels, a veto that decides otherwise", all(seen[k] > 0 for k in ("accepted", "refused", "impure", "veto_differs", "split")), str(seen))
    ok("... and arms 4, O and V are three different forecasts in at least one of them", seen["apart"] > 0.01, str(seen))
    for arm in ("R20",) if QUICK else ("R20", "R4"):
        w = small(arm)
        far, bad, a = agree(w.s, w.laws)
        ok(f"{w.s.unit.name}, the filter's laws: the same", far < 1e-8 and not bad and any(g["check"] for g in a.gates), f"{far:.2e} {bad[:6]}")
    entrances = np.array([0, 0, 1, 1, 2, 2])
    ok("the candidate is the segment with the largest summed weight, the earliest of equal ones; no selection, none", M.candidate((np.array([4, 2, 3]), np.array([.4, .3, .3])), entrances) == 1
       and M.candidate((np.array([4, 5, 0, 1]), np.full(4, .25)), entrances) == 0 and M.candidate(None, entrances) is None)
    law, y = SimpleNamespace(w=np.ones(1), at=lambda r: np.zeros((1, len(r))), x=np.zeros((9, 5))), np.zeros(9)
    y[:2], y[4:] = 0.0999, 0.0
    a1 = M.check(law, y, np.array([4, 5]), np.array([0, 1]))
    y[:2] = 0.1001
    ok("the check: a history below the floor 0.10 is taken even if the simulator alone does as well; above it the history has to be better", a1[0] and a1[1] == a1[2] and not M.check(law, y, np.array([4, 5]), np.array([0, 1]))[0]
       and M.check(law, y, M.NONE, np.array([0]))[0] is False)


def t_identities():
    """Check 4: equal arms are equal bit for bit; also with laws and selections of no filter, where check and veto often disagree."""
    s = part(*PARTS["R4"])
    laws = made_laws(s, 12)
    odd = SimpleNamespace(s=s, laws=laws, a=M.run(s, laws))
    ok("the made-up case has batches where the veto borrows and the check does not, and the reverse", {(g["check"], g["veto"]) for g in odd.a.gates if g["offered"]} >= {(True, False), (False, True)})
    for w in (odd, *(small(arm) if QUICK else whole(PARTS[arm][0]) for arm in ("R20", "R4"))):
        s, a, B = w.s, w.a, len(w.s.rows[0])
        taken = np.repeat([g["check"] for g in a.gates[:-1]], B)
        first = np.repeat(s.seg[:-1] == 0, B)            # forecasts made from the first segment's state
        v = a.values
        ok(f"{s.unit.name}: arm 3 is arm 1 and arm 4 is arm 2, bit for bit, wherever no rows are borrowed ({int((~taken).sum())} rows), and nowhere else", all(same(v[p][:, ~taken], v[q][:, ~taken]) and taken.any()
                                                                                                                                                             and (v[p][0, taken] != v[q][0, taken]).all() for p, q in (("3", "1"), ("4", "2"))))
        ok("... all four are equal in the first segment; W is arm 1 where it is refused; arm 4 is arm 3 where the veto refuses", all(same(v["1"][:, first], v[k][:, first]) for k in "234VOW")
           and same(v["W"][:, ~np.repeat([g["wrong"] for g in a.gates[:-1]], B)], v["1"][:, ~np.repeat([g["wrong"] for g in a.gates[:-1]], B)])
           and same(v["4"][:, ~np.repeat(w.laws.used[:-1], B)], v["3"][:, ~np.repeat(w.laws.used[:-1], B)]))
        late = np.repeat(s.seg[1:] > 0, B)
        ok("... the kernel of the first segment exists from the end of that segment on, not before", all(np.isfinite(v[k][:, late]).all() and np.isnan(v[k][:, ~late]).all() for k in M.OWN_KERNEL) and a.fit["rows"] == s.segments[0][1] * B)
        ok("... raw NetRevenue is the transform of point and ends", all(same(a.raw[k], S.to_raw(v[k])) for k in v))


def t_blind():
    """Nobody gets a level or the kind of a visit: with other levels only O and W change."""
    w = small("R20")
    other = copy.copy(w.s)
    other.truth = SimpleNamespace(level=[0, 1, 2, 3, 4], revisit=[True] * 5, theta=w.s.truth.theta[::-1])
    b = M.run(other, w.laws)
    keep = [k for k in M.ARMS if k not in ("O", "W")]
    ok("other levels, kinds and true thetas: no arm changes but the references O and W", all(same(w.a.values[k], b.values[k]) for k in keep) and not same(w.a.values["O"], b.values["O"]) and w.a.labels == b.labels
       and [g["check"] for g in w.a.gates] == [g["check"] for g in b.gates])
    laws = L.run(other)
    ok("... nor does a theta law", all(same(laws.theta[k], w.laws.theta[k]) for k in ("local", "borrow")))


# ------------------------------------------------------------------------------------------------------------ 3. no look-ahead
def other_end(s, g: int, end) -> SimpleNamespace:
    """The Stream with the end of segment g at batch `end` in place of its own (None: segment g and the next are one); the rows, their order and everything else stay."""
    st, (a, length), (b, following) = copy.copy(s.st), s.segments[g], s.segments[g + 1]
    st.segments = [dict(q) for q in s.st.segments]
    if end is None:
        st.segments[g]["len"] = length + following
        del st.segments[g + 1]
    else:
        st.segments[g]["len"] = end - a
        st.segments[g + 1].update(tau=end, len=b + following - end)
    of = np.repeat(np.arange(len(st.segments)), [q["len"] for q in st.segments])
    st.batches = [dict(q, seg=int(v)) for q, v in zip(s.st.batches, of)]
    return S.seen(st, s.unit)


def t_boundary():
    """Nobody is told of a boundary before the responses after it: with the next boundary moved or removed, the forecasts up to batch t + 1 stay.  Arms 1k and 3k alone know the end of the first segment."""
    apart = {}
    for arm in ("R20", "R4"):
        w = small(arm)
        s, B = w.s, len(w.s.rows[0])
        (a1, n1), (a2, n2) = s.segments[1:3]                                   # of R4 the second one here is a revisit in which history is borrowed
        cases = [(a1 + n1 - 1, 1, a1 + n1 + 2, "2 batches later"), (a1 + n1 - 1, 1, None, "removed"), (a2 + 2, 2, a2 + 3, "right after t"), (a2 + 2, 2, None, "removed"), (a2 + n2 - 1, 2, None, "removed")]
        for t, g, end, what in cases if not QUICK else cases[:2] if arm == "R20" else cases[2::2]:
            q = other_end(s, g, end)
            laws = L.run(q)
            b, n = M.run(q, laws), (t + 1) * B
            for k in ("2", "3", "4", "O", "V"):
                apart[k] = max(apart.get(k, 0.0), float(np.abs(w.a.values[k][0, n - B:n] - w.a.values["1"][0, n - B:n]).max()))
            facts = lambda gates: [{k: v for k, v in x.items() if k not in ("own_check",)} for x in gates[:t + 1]]
            ok(f"{s.unit.name}, t = {t} in segment {g}, the boundary after it {what}: no forecast or interval up to batch {t + 1} changes in arms 1-4, S, O, V, W, no decision and no theta law up to {t}, exactly",
               all(same(w.a.values[k][:, :n], b.values[k][:, :n]) for k in REAL) and repr(facts(w.a.gates)) == repr(facts(b.gates)) and all(same(w.laws.theta[k][:t + 1], laws.theta[k][:t + 1]) for k in laws.theta))
            ok("... the stream is another one behind it", [tuple(v) for v in q.segments] != [tuple(v) for v in s.segments] and not all(same(w.a.values[k], b.values[k]) for k in REAL))
    ok("... in one of these cases at least, the arms that use history forecast batch t + 1 differently from arm 1", min(apart.values()) > 1e-4, str(apart))
    n0 = w.s.segments[0][1]
    q = other_end(w.s, 0, n0 + 2)
    b, now = M.run(q, L.run(q)), slice((n0 - 1) * B, n0 * B)
    ok("the end of the first segment moved: the forecast of the batch after it stays in the arms and references; 1k and 3k have one only because they know that end, as the report says",
       all(same(w.a.values[k][:, :n0 * B], b.values[k][:, :n0 * B]) for k in REAL) and all(np.isfinite(w.a.values[k][:, now]).all() and np.isnan(b.values[k][:, now]).all() for k in M.OWN_KERNEL))


# ------------------------------------------------------------------------------------------------------------ a stop in a sensitivity arm
def t_failed():
    """A stop inside 1k or 3k leaves that arm out and nothing else; a stop in any other arm stops the stream."""
    w = small("R20")

    def run_(*items):
        with patched(*items):
            return M.run(w.s, w.laws)

    def lives(what, *items):
        """The run of a stream that has to go on."""
        try:
            return run_(*items)
        except (Exception, SystemExit) as e:
            ok(f"{what}: the stream goes on", False, repr(e))
    check, forecast = M.check, M.forecast

    def raises(e):
        def f(*a, **k):
            raise e
        return f
    own = lambda k: k != K.MODE0
    main_same = lambda a: all(same(a.values[k], w.a.values[k]) and same(a.raw[k], w.a.raw[k]) for k in REAL) and a.labels["check"] == w.a.labels["check"] and a.labels["veto"] == w.a.labels["veto"]
    gone = lambda a, k: np.isnan(a.values[k]).all() and np.isnan(a.raw[k]).all()
    for e, words in ((SystemExit("recall_memory: the likelihood of the discrepancy has no maximum here"), "no maximum here"), (np.linalg.LinAlgError("not positive definite"), "not positive definite"), (ValueError("nan"), "nan")):
        a = lives("a stop in the fit", (K, "fit_segment", raises(e)))
        ok(f"the fit to the first segment stops with {type(e).__name__}: 1k and 3k are left out with the reason, every other arm is as before, number for number", set(a.failed) == {"1k", "3k"} and gone(a, "1k") and gone(a, "3k")
           and all(words in v and "first segment" in v for v in a.failed.values()) and main_same(a) and a.labels["own kernel"] is None and a.fit is None)
    a = lives("a stop in the check of 3k", (M, "check", lambda law, y, H, now, k=K.MODE0: raises(np.linalg.LinAlgError("x"))() if own(k) and len(H) else check(law, y, H, now, k)))
    ok("the check of 3k stops: 3k alone is left out, 1k stays", set(a.failed) == {"3k"} and gone(a, "3k") and same(a.values["1k"], w.a.values["1k"]) and main_same(a) and a.labels["own kernel"] is None
       and all(g["own_check"] is None for g in a.gates) and re.match(r"batch \d+, its check: LinAlgError: x", a.failed["3k"]) is not None)
    calls = []

    def once(law, y, D_, new, k=K.MODE0):
        calls.append(own(k))
        if own(k) and sum(calls) == 3:
            raise SystemExit("recall_memory: third")
        return forecast(law, y, D_, new, k)
    a = lives("a stop in a forecast of 1k", (M, "forecast", once))
    ok("one forecast of 1k stops: 1k is left out as a whole, not from there on; 3k stays", set(a.failed) == {"1k"} and gone(a, "1k") and same(a.values["3k"], w.a.values["3k"]) and main_same(a) and "its forecast" in a.failed["1k"])
    a = lives("forecasts that are no numbers", (M, "forecast", lambda law, y, D_, new, k=K.MODE0: forecast(law, y, D_, new, k) * (np.nan if own(k) else 1.0)))
    ok("forecasts of theirs that are no numbers: the same, with that reason", set(a.failed) == {"1k", "3k"} and all("not finite" in v for v in a.failed.values()) and main_same(a))
    stops = lambda *items: refused(lambda: run_(*items), "")
    ok("in the arms of the readings, the references and W a stop stays a stop: a forecast that is no number, a check or a forecast that stops",
       refused(lambda: run_((M, "forecast", lambda law, y, D_, new, k=K.MODE0: forecast(law, y, D_, new, k) * (1.0 if own(k) else np.nan))), "a forecast is not finite")
       and stops((M, "forecast", lambda law, y, D_, new, k=K.MODE0: forecast(law, y, D_, new, k) if own(k) else S.fail("a"))) and stops((M, "check", lambda law, y, H, now, k=K.MODE0: check(law, y, H, now, k) if own(k) else S.fail("b"))))
    late, bad = np.isfinite(w.a.values["1k"][0]), []
    for a in M.ARMS:
        for what, row, by in (("no number", 0, np.nan), ("an end that is infinite", 2, np.inf), ("ends the wrong way round", 1, 1e6)):
            v, failed = {k: q.copy() for k, q in w.a.values.items()}, {}
            v[a][row, -1] = by
            stopped = refused(lambda: M.in_order(v, late, failed, "x"), f"arm {a}: a forecast is not finite")
            if (stopped, set(failed)) != ((False, {a}) if a in M.OWN_KERNEL else (True, set())):
                bad.append(f"{a}, {what}")
    ok("one bad number in one arm alone: in each of arms 1-4, S, O, V, W it stops the stream and names the arm, in 1k and 3k it is recorded for that arm", not bad, str(bad))
    ok("without a stop nothing is recorded", w.a.failed == {} and all(np.isfinite(w.a.values[k][:, -20:]).all() for k in M.OWN_KERNEL))


def scrambled(s, t: int) -> np.ndarray:
    """The raw responses with those of all batches from t + 1 on replaced by random ones of the same scale."""
    raw, rows = s.raw.copy(), np.concatenate(s.rows[t + 1:])
    raw[rows] = S.to_raw(np.random.default_rng([525, t]).normal(0.0, 1.0, len(rows)))
    return raw


def t_future():
    """Check 3: nothing up to batch t + 1 depends on a response from batch t + 1 on."""
    for arm in ("R20", "R4"):
        w = small(arm) if QUICK else whole(PARTS[arm][0])
        s, B = w.s, len(w.s.rows[0])
        cuts = CUTS[arm] if QUICK else {"R20": (4, 23, 40), "R4": (35, 150, 230)}[arm]
        last = {a + n - 1 for a, n in s.segments}
        ok(f"{s.unit.name}: three batches t = {', '.join(map(str, cuts))}, one of them the last of its segment", len(cuts) == 3 and any(t in last for t in cuts) and any(t not in last for t in cuts))
        for t in cuts:
            q = S.seen(s.st, s.unit, scrambled(s, t))
            laws = L.run(q)
            b, n, closed = M.run(q, laws), (t + 1) * B, sum(v <= t for v in last)                            # the forecasts of batches 1 .. t + 1
            facts = lambda gates: [{k: v for k, v in g.items() if k not in ("pure",)} for g in gates[:t + 1]]
            ok(f"... responses from batch {t + 1} on replaced: no forecast, interval, decision or label up to batch {t + 1} changes in any arm, exactly", all(same(w.a.values[k][:, :n], b.values[k][:, :n]) for k in M.ARMS)
               and repr(facts(w.a.gates)) == repr(facts(b.gates)) and all(w.a.labels[k][:closed] == b.labels[k][:closed] for k in b.labels)
               and all(same(w.laws.theta[k][:t + 1], laws.theta[k][:t + 1]) for k in laws.theta))
            ok("... and what comes after it does", all(np.nanmax(np.abs(w.a.values[k][0, n:] - b.values[k][0, n:])) > 0.1 for k in M.ARMS))


def t_future_paper():
    """The amendment's point 4: the same for the paper's methods."""
    for arm, methods in (("R20", ("C-E",) if QUICK else P.METHODS), *(() if QUICK else (("R4", P.METHODS),))):
        s, B = part(*PARTS[arm]), S.ARMS[arm]
        for m in methods:
            noise = "0.10" if m == "C-E" else "0.05"
            a = P.run(s, m, noise)
            for t in CUTS[arm][:1] if QUICK else CUTS[arm]:
                b, n = P.run(S.seen(s.st, s.unit, scrambled(s, t)), m, noise), (t + 1) * B
                ok(f"{m} {noise} on a part of {s.unit.name}, responses from batch {t + 1} on replaced: no forecast, variance or interval up to batch {t + 1} and no theta up to {t} changes, exactly; later ones do",
                   same(a["raw"][:, :n], b["raw"][:, :n]) and same(a["std"][:, :n], b["std"][:, :n]) and same(a["theta"][:t + 1], b["theta"][:t + 1]) and np.abs(a["std"][0, n:] - b["std"][0, n:]).max() > 0.05
                   and np.abs(a["theta"][t + 1:] - b["theta"][t + 1:]).max() > 0.05)


# ------------------------------------------------------------------------------------------------------------ 6. the paper's runs
def t_preflight():
    """The comparison with s13 that runs before everything else, on the paper's own stream (not a scored one): theta alone."""
    which = ("C-E 0.05", "C-E 0.10") if QUICK else P.CONFIGURATIONS
    runs, real, stream = {}, P.run, S.paper()
    ok("the paper's own stream: mode 1 in its original order, 60 batches of 20 rows, particle seed 0", np.concatenate(stream.rows).tolist() == list(range(1200)) and {len(v) for v in stream.rows} == {20} and stream.unit == ("PAPER", 0, 0))

    def keep(s, method, noise):
        runs[method, noise] = real(s, method, noise)
        return runs[method, noise]
    with patched((P, "run", keep)):
        out = P.preflight(which)
    ok(f"{', '.join(which)}: theta is that of s13's record in every one of 60 batches, bit for bit", tuple(out) == tuple(which) and all(v["batches"] == 60 for v in out.values()) and len(runs) == len(which))
    ok("... what it says has no score", all(set(v) == {"batches", "seconds"} for v in out.values()))
    say = io.StringIO()
    with patched((P, "preflight", lambda *a: out)), contextlib.redirect_stdout(say):
        V.main(["preflight"])
    ok("... nor has the command", len(say.getvalue().splitlines()) == len(which) and all(re.fullmatch(r"\S+ 0\.\d\d: theta of all 60 batches of the paper's own stream is that of s13's record, bit for bit \(\d+ s\)", v)
                                                                                        for v in say.getvalue().splitlines()), say.getvalue())
    with tempfile.TemporaryDirectory() as td, patched((P, "run", lambda s, m, v: runs[m, v])):
        f = Path(td) / "brpc_PAPER_C-E_s00.json"
        text = (C.ROOT / P.S13 / f.name).read_text()
        f.write_text(text)
        ok("... the file it reads is s13's record of the paper's stream", P.saved(S.Unit("PAPER", 0, 0), "C-E", "0.10") == C.ROOT / P.S13 / f.name and list(P.preflight(("C-E 0.10",), td)) == ["C-E 0.10"])
        rec = json.loads(text)
        c = P.chosen(rec, "0.10")
        c["theta"][41] = float(np.nextafter(c["theta"][41], 99))
        f.write_text(json.dumps(rec))
        ok("... it stops at one theta that differs in its last bit, at another stream and without a record", refused(lambda: P.preflight(("C-E 0.10",), td), "theta is not that of the saved run")
           and (f.write_text(text.replace(rec["digest"], "0" * 64)) > 0 and refused(lambda: P.preflight(("C-E 0.10",), td), "not this method on this stream"))
           and refused(lambda: P.preflight(("C-E 0.10",), Path(td) / "none"), "s13 has no record of C-E 0.10"))


def t_paper():
    """Check 6 on a development stream: FedStream's comparison, the responses, and that the prediction changes no theta, whole trajectories, exactly."""
    s, u = part(*PARTS["R20"]), PARTS["R20"][0]
    R = C.runner()
    with tempfile.TemporaryDirectory() as td:
        for m, noise in ((("C-E", "0.05"), ("C-E", "0.10"), ("B-E", "0.10")) if QUICK else [(m, v) for m in P.METHODS for v in P.NOISE]):
            r = P.run(s, m, noise)
            off = C.run_brpc(m, u.split, s.st, "ours", "oracle", batch=20, sigma_eps_s=P.NOISE[noise])      # s13's own function: the prediction off
            ok(f"{m} {noise}: with the prediction on, the whole theta trajectory is that of s13's code with the prediction off, number for number", same(r["theta"], off["theta"]) and len(r["theta"]) == len(s.rows))
            f = Path(td) / f"{'sigma' if m != 'C-E' and noise == '0.10' else 'brpc'}_{u.arm}_{m}_s{u.seed}_k{u.split:03d}.json"
            before = json.loads(f.read_text())["configs"] if f.is_file() else [dict(off, prior="paper", theta=[9.0]), dict(off, restart="detect", theta=[9.0])]
            f.write_text(json.dumps(dict(method=m, digest=C.digest(s.st), configs=[*before, off])))
            ok("... the comparison with a saved run finds that configuration and says so", agrees(s, m, noise, r["theta"], td))
            if noise == "0.10":
                moved = r["theta"].copy()
                moved[len(moved) // 2] = np.nextafter(moved[len(moved) // 2], 99)
                text = f.read_text()
                ok("... a single theta that differs in its last bit stops the run, as do another stream and a shorter trajectory", refused(lambda: P.same_as_saved(s, m, noise, moved, td), "theta is not that of the saved run")
                   and refused(lambda: P.same_as_saved(s, m, noise, moved[:-1], td), "theta is not that")
                   and (f.write_text(text.replace(C.digest(s.st), "0" * 64)) > 0 and refused(lambda: P.same_as_saved(s, m, noise, r["theta"], td), "not this method on this stream")))
                f.write_text(text)
        ok("a stream that s13 does not have is not compared", P.same_as_saved(s, "RRA", "0.05", r["theta"], Path(td) / "empty") is False)
    n, first = np.repeat(s.n[1:], 20), np.abs(r["std"][0] - s.y[np.concatenate(s.rows[1:])])
    handed, taken, there = [], [], R._raw_pred_from_standardized
    total = R.summarize_metrics
    with patched((R, "_raw_pred_from_standardized", lambda gt, mu, var: handed.append(np.asarray(var, float).reshape(-1)) or there(gt, mu, var)), (R, "summarize_metrics", lambda v: taken.append(v) or total(v))):
        q = P.run(s, "C-E", "0.05")
    scale, var = float(R.gt.y_scaler.scale_[0]), np.asarray(taken[0]["y_var_hist"], float)
    ok("the paper's standard deviations are the runner's own ones on the standardised scale, that is the root of its raw variances divided by the scale of its response scaler", scale != 1.0
       and np.allclose(q["sd"], np.sqrt(np.concatenate(handed)), rtol=1e-12) and np.allclose(q["sd"], np.sqrt(var) / scale, rtol=1e-12), str((scale, len(handed))))
    ok("the forecasts are one batch ahead: far off in the first batch after a change, near from the second on; the interval is +- 1.645 sd on the standardised scale", first[n == 1].mean() > 3 * first[n > 1].mean()
       and np.allclose(r["std"][2] - r["std"][1], 3.29 * r["sd"], rtol=1e-12) and np.allclose(r["std"][0], S.to_std(r["raw"][0]), rtol=1e-12) and np.allclose(S.to_std(r["raw"][1:]), r["std"][1:], atol=1e-9)
       and len(r["raw"][0]) == 20 * (len(s.rows) - 1))
    lie = copy.copy(s)
    lie.raw = s.raw + 1.0
    ok("responses that are not our rows' stop the run; so does a batch that is not ours", refused(lambda: P.run(lie, "C-E", "0.05"), "responses are not those of our rows") and _caught(s))
    ok("published = the runner's default noise 0.05, matched = 0.10", [P.configuration(R, m, v)[C.METHODS[m][1]].get("sigma_eps_s") for m in P.METHODS for v in P.NOISE] == [None, 0.10] * 3
       and R._default_sigma_eps_s() == 0.05 and P.CONFIGURATIONS == ("B-E 0.05", "B-E 0.10", "C-E 0.05", "C-E 0.10", "RRA 0.05", "RRA 0.10"))
    with patched((R, "_default_sigma_eps_s", lambda: 0.06)):
        ok("... another default stops", refused(lambda: P.configuration(R, "C-E", "0.05"), "not the runner's default"))
    for f, noise in (("brpc_PAPER_C-E_s00.json", ("0.05", "0.10")), ("brpc_PAPER_RRA_s00.json", ("0.05",)), ("sigma_PAPER_RRA_s00.json", ("0.10",))):
        r = json.loads((C.ROOT / P.S13 / f).read_text())     # the paper's own stream, not a scored one
        ok(f"s13's files have this form ({f})", all(P.chosen(r, v)["sigma_eps_s"] == P.NOISE[v] for v in noise) and {"digest", "method"} <= set(r) and len(r["configs"][0]["theta"]) == 60)


def agrees(*a) -> bool:
    """same_as_saved says True and does not stop."""
    try:
        return P.same_as_saved(*a) is True
    except SystemExit:
        return False


def _caught(s) -> bool:
    """FedStream stops at a batch whose inputs are not the runner's."""
    q = copy.copy(s)
    q.st = copy.copy(s.st)
    q.st.batches = [dict(b, x=b["x"] + (i == 3) * 1e-6) for i, b in enumerate(s.st.batches)]
    try:
        P.run(q, "C-E", "0.05")
    except AssertionError as e:
        return "batch 3" in str(e)
    return False


# ------------------------------------------------------------------------------------------------------------ 7, 8. the grid and the pilot
def rmse(s, v: np.ndarray, copies: bool = False) -> dict:
    """RMSE over the rows of every stratum in raw NetRevenue, by a loop."""
    rows, out = np.concatenate(s.rows[1:]), {k: [] for k in X.STRATA}
    for i, r in enumerate(rows):
        t = 1 + i // len(s.rows[0])
        if not copies and int(r) in S.COPIES:
            continue
        n, back, e = int(s.n[t]), s.truth.revisit[int(s.seg[t])], (v[i] - s.raw[r]) ** 2
        for k in ("ALL", *(("N1",) if n == 1 else ("PRED", "REV" if back else "FIRST"))):
            out[k].append(e)
    return {k: math.sqrt(sum(v) / len(v)) for k, v in out.items()}


def off_grid(particles: dict, grid: dict) -> list:
    """The arms whose RMSE with the grid's theta laws is not within 1 % of the particles' (check 7: the particles' RMSE is the denominator), every one of 1-4, S, O, V, W."""
    return [a for a in REAL if not abs(grid[a] / particles[a] - 1) <= 0.01]


def t_grid():
    """Check 7: with the theta laws of the 1,201-point grid the RMSE on PRED of every arm is within 1 % of the particles'."""
    even = {a: 40000.0 + 1000 * i for i, a in enumerate(REAL)}
    moved = lambda a, by: off_grid(even, {**even, a: even[a] * by})
    ok("the 1 % are of the particles' RMSE and hold for each arm by itself: W off by 16.7 % is found, arm 4 off by 1.005 %, and any other arm; 0.995 % is within", moved("W", 1.167) == moved("W", 1 / 1.167) == ["W"] and moved("4", 1.01005) == ["4"]
       and all(moved(a, by) == [a] for a in REAL for by in (1.01005, 0.98995, math.nan)) and all(moved(a, by) == [] for a in REAL for by in (1.00995, 0.99005)) and {"1", "2", "3", "4", "W"} <= set(REAL))
    for u in PILOT[:1] if QUICK else PILOT:
        w = whole(u)
        laws = L.run(w.s, "grid")
        g = M.run(w.s, laws)
        ours, its = ({a: rmse(w.s, v.raw[a][0])["PRED"] for a in REAL} for v in (w.a, g))
        r = {a: its[a] / ours[a] - 1 for a in REAL}
        d = np.sqrt(np.mean((laws.theta["local"] - w.laws.theta["local"]) ** 2))
        print(f"      {u.name}: grid / particles - 1 on PRED, % " + " ".join(f"{a} {100 * v:+.2f}" for a, v in r.items()) + f"; veto decisions that differ {int((laws.used != w.laws.used).sum())}; theta {d:.3f} min", flush=True)
        ok(f"{u.name}: arms 1-4, S, O, V and W with the grid's laws within 1 % of the particles' on PRED", off_grid(ours, its) == [] and len(laws.local[0].w) == 1201 and 0 < d < 0.1, str(r))


def t_pilot():
    """Check 8: the pilot's particle runs."""
    pilot = json.loads((Path(S.__file__).parent / "pilot.json").read_text())["streams"]
    ok("the pilot's numbers are there for three streams of each type", set(pilot) == {u.name for u in PILOT})
    names, far = tuple(M.MAIN) + tuple(M.REFERENCES), 0.0
    for u in PILOT[:1] if QUICK else PILOT:
        w, p = whole(u), pilot[u.name]
        a = M.run(w.s, w.laws, drop=False)               # the pilot kept the repeated observation, in the memory and in the scores
        got = {k: rmse(w.s, a.raw[k][0], copies=True) for k in names}
        far = max(far, *(abs(got[k][s] / p["rmse"][k][s] - 1) for k in names for s in X.STRATA))
        bits = lambda key: "".join("01"[g[key]] for g in a.gates[:-1])
        ok(f"{u.name}, scored as the pilot did (the repeated observation in memory and scores): every arm and reference on every stratum to 1e-9, the same decisions and labels", far < 1e-9 and bits("check") == p["check"]
           and bits("wrong") == p["wrong"] and bits("veto") == p["veto"] and a.labels["check"] == p["regime"], f"{far:.2e}")
        new = {k: rmse(w.s, w.a.raw[k][0])["PRED"] / p["rmse"][k]["PRED"] - 1 for k in M.MAIN}
        copies = {k: rmse(w.s, w.a.raw[k][0], copies=True)["PRED"] / p["rmse"][k]["PRED"] - 1 for k in M.MAIN}
        print(f"      {u.name}: PRED against the pilot, %, as specified now " + " ".join(f"{k} {100 * v:+.3f}" for k, v in new.items()) + "; with the two copies scored but not borrowed "
              + " ".join(f"{k} {100 * v:+.3f}" for k, v in copies.items()) + f"; batches in which a stored copy is dropped {sum(g['dropped'] > 0 for g in w.a.gates)}", flush=True)
        ok("... arms 1-4 as specified now are within 0.5 % of the pilot on PRED", max(abs(v) for v in new.values()) <= 0.005, str(new))


# ------------------------------------------------------------------------------------------------------------ scores, readings, report
def made(u: S.Unit, seed: int, scale=None) -> SimpleNamespace:
    """A stream's results that no method has made: forecasts = responses + errors of a size given per method, on the rows of a small invented stream with every stratum."""
    g, p = np.random.default_rng([525, 3, seed]), S.plant()
    kinds, levels, length, B = [False, False, True, True], [5, 20, 5, 20], [6, 6, 4, 6], 4
    segment = np.repeat(np.arange(4), length)
    n = np.concatenate([np.arange(1, k + 1) for k in length])
    rows = np.concatenate([g.permutation(np.setdiff1d(np.arange(200), S.COPIES))[:len(n) * B // 2], 600 + g.permutation(200)[:len(n) * B // 2]])
    rows = g.permutation(rows)
    rows[[9, 70]] = S.COPIES
    rows, batch = rows[B:], np.repeat(np.arange(len(n)), B)[B:]
    per = lambda v: np.repeat(np.asarray(v), B)[B:]
    scale = scale or {}
    err = {m: g.normal(0, 1, len(rows)) * scale.get(m, 0.05) for m in (*X.METHODS, *M.OWN_KERNEL)}
    if "C-E 0.10" in scale:                              # one that is good in the first batch after a change and nowhere else
        err["C-E 0.10"] *= np.where(per(n) == 1, 0.1, 2.0)
    std = {m: np.vstack([p.y[rows] + e, p.y[rows] + e - 0.1, p.y[rows] + e + 0.1]) for m, e in err.items()}
    for m in M.OWN_KERNEL:
        std[m][:, per(segment) == 0] = np.nan
    gates = [dict(n=int(n[t]), segment=int(segment[t]), fired=bool(segment[t] > 0 and g.random() < .9), candidate=0, candidate_true=bool(g.random() < .8), pure=bool(g.random() < .8), check=bool(segment[t] > 1 and g.random() < .8),
                  veto=bool(g.random() < .5), own_check=bool(g.random() < .5), wrong_offered=bool(segment[t] > 0), wrong_level=None, wrong=False, offered=20 + t, dropped=int(t == 9), true_rows=24, s_hist=None, s_sim=None) for t in range(len(n))]
    return SimpleNamespace(unit=u, row=rows, batch=batch, n=per(n), segment=per(segment), revisit=np.array(kinds)[per(segment)], level=np.array(levels)[per(segment)], y=p.raw[rows], y_s=p.y[rows], std=std,
                           raw={m: S.to_raw(v) for m, v in std.items()}, gates=gates, labels={"check": [0, 1, 0, 1], "veto": [0, 1, 0, 2], "own kernel": [0, 0, 1, 2]}, kinds=kinds, levels=levels, failed={},
                           fit=dict(l=1.0 + 0.1 * seed, rho=0.01, edge=["rho"] * (seed % 2)), same={}, seconds={})


def thirty(arm: str, scale=None) -> list:
    return [made(S.Unit(arm, 1080 + i // 10, 400 + i), i, scale) for i in range(30)]


def t_scores():
    qs = thirty("R4", {**{c: 0.06 + 0.01 * i for i, c in enumerate(P.CONFIGURATIONS)}, "4": 0.03, "RRA 0.05": 0.05})
    qs[2].gates[8]["wrong"] = qs[4].gates[9]["wrong"] = True
    t, p = X.tables(qs), S.plant()
    same_inputs = {i for i in range(1200) for v in [tuple(p.inputs[i])] if sum(tuple(w) == v for w in p.inputs[[j for j in S.alike()]]) > 1}
    strata = {"PRED": lambda n, r: n >= 2, "REV": lambda n, r: n >= 2 and r, "FIRST": lambda n, r: n >= 2 and not r, "N1": lambda n, r: n == 1, "ALL": lambda n, r: True}

    def loops(q, m, s, how, scale="raw"):
        at, ys = {}, []
        for i in range(len(q.row)):
            out = {"main": (46, 179), "copies in": (), "16 out": same_inputs, X.LATE: (46, 179)}[how]
            if strata[s](q.n[i], q.revisit[i]) and q.row[i] not in out and (how != X.LATE or q.segment[i] > 1 or q.segment[i] == 1 and q.n[i] >= 2):
                y = (q.y if scale == "raw" else q.y_s)[i]
                at.setdefault(q.batch[i], []).append((getattr(q, scale)[m][0][i] - y) ** 2)
                ys.append(y)
        flat = [v for b in at.values() for v in b]
        a = math.sqrt(sum(flat) / len(flat))
        return a, sum(math.sqrt(sum(b) / len(b)) for b in at.values()) / len(at), a / math.sqrt(sum(y * y for y in ys) / len(ys))
    bad = [(how, s, m) for how in X.LEFT_OUT for s in X.STRATA for m in X.METHODS[::3] for i in (0, 17) if not np.allclose([t.values[how][k][s][m][i] for k in "abc"], loops(qs[i], m, s, how), rtol=1e-12)]
    ok("the three measures on every stratum, without the copies, with them and without the 16 rows, are those of loops over the rows", not bad, str(bad[:4]))
    ok("... on the standardised scale too, and all three for the kernel's comparison, from the second batch of the second segment on", all(np.isclose(t.std[s]["4"][5], loops(qs[5], "4", s, "main", "std")[0], rtol=1e-12) for s in X.STRATA)
       and all(np.allclose([t.late[k][s][a][5] for k in "abc"], loops(qs[5], a, s, X.LATE), rtol=1e-12) for s in X.STRATA for a in ("1", "3", "1k", "3k")))

    def shifted(n_) -> SimpleNamespace:
        """The tables when the forecasts of 1, 3, 1k and 3k for batch n_ of the second segment are far off in stream 5."""
        far = thirty("R4", {**{c: 0.06 + 0.01 * i for i, c in enumerate(P.CONFIGURATIONS)}, "4": 0.03, "RRA 0.05": 0.05})
        for a in ("1", "3", "1k", "3k"):
            far[5].raw[a][:, (far[5].segment == 1) & (far[5].n == n_)] *= 3
        return X.tables(far).late
    first, second = shifted(1), shifted(2)
    ok("the first batch after the first segment, of which 1k and 3k alone know that the segment has ended, is in no number of that comparison, for none of its four arms; the batch after it is", all(
        same(first[k][s][a], t.late[k][s][a]) for k in "abc" for s in X.STRATA for a in ("1", "3", "1k", "3k")) and all(second[k][s][a][5] > t.late[k][s][a][5] for k in "ab" for s in ("PRED", "ALL") for a in ("1", "3", "1k", "3k")))
    ok("the two copies are scored for no method, and scoring them would show", all(t.values["main"]["a"]["ALL"][m][0] != t.values["copies in"]["a"]["ALL"][m][0] for m in X.METHODS)
       and all(sorted(q.row[~X.kept(q, "main")]) == [46, 179] for q in qs) and all(X.kept(q, "copies in").all() for q in qs) and all({*q.row[~X.kept(q, "16 out")]} == {*q.row} & {*S.alike()} for q in qs))
    means = {how: {k: {s: {c: np.mean([t.values[how][k][s][c][i] for i in range(30)]) for c in P.CONFIGURATIONS} for s in X.STRATA} for k in "abc"} for how in X.LEFT_OUT}
    ok("Best: the paper's configuration with the lowest mean, chosen for every measure, column and set of rows by itself", all(t.best[h][k][s] == min(means[h][k][s], key=means[h][k][s].get) for h in means for k in "abc" for s in X.STRATA)
       and len({t.best["main"][k][s] for k in "abc" for s in X.STRATA}) > 1)
    r, a, b = X.ratio(t, "4", "Best", "REV"), t.values["main"]["a"]["REV"]["4"], t.values["main"]["a"]["REV"][t.best["main"]["a"]["REV"]]
    one = [x / y for x, y in zip(a, b)]
    ok("a ratio is paired stream by stream: mean, range, number below 1 and the means per stream seed", np.isclose(r["mean"], sum(one) / 30) and (r["low"], r["high"]) == (min(one), max(one)) and r["below"] == sum(v < 1 for v in one)
       and r["streams"] == 30 and all(np.isclose(r["seeds"][1080 + i], sum(one[10 * i:10 * i + 10]) / 10) for i in range(3)) and not np.isclose(r["mean"], np.mean(a) / np.mean(b), rtol=1e-6))
    q = qs[3]
    e = [(q.raw["2"][0][i] - q.y[i]) ** 2 * (q.row[i] not in S.COPIES) for i in range(len(q.row))]
    share = [sum(v for v, n in zip(((x.raw["2"][0] - x.y) ** 2 * ~np.isin(x.row, S.COPIES)), x.n) if n == 1) / ((x.raw["2"][0] - x.y) ** 2 * ~np.isin(x.row, S.COPIES)).sum() for x in qs]
    ok("the share of the squared error at n = 1", np.isclose(share[3], sum(v for v, n in zip(e, q.n) if n == 1) / sum(e)) and np.isclose(t.share["2"]["mean"], np.mean(share)) and np.isclose(t.share["2"]["high"], max(share)))
    cell = lambda lo, hi, back: np.mean([math.sqrt(np.mean([(x.raw["1"][0][i] - x.y[i]) ** 2 for i in range(len(x.row)) if lo <= x.n[i] <= hi and x.revisit[i] == back and x.row[i] not in S.COPIES])) for x in qs])
    ok("the RMSE by n, revisits and first visits apart", all(np.isclose(t.by_n[k][b]["1"], cell(*X.BINS[b], back)) for k, back in (("revisits", True), ("first visits", False)) for b in ("1", "2", "3", "4", "5-8"))
       and math.isnan(t.by_n["revisits"]["9-12"]["1"]))
    inside = lambda x, m, f: np.mean([x.std[m][1][i] <= x.y_s[i] <= x.std[m][2][i] for i in range(len(x.row)) if f(x, i) and x.row[i] not in S.COPIES])
    ok("coverage and width of the intervals by stratum and by level", all(np.isclose(t.coverage[k]["3"][0], np.mean([inside(x, "3", f) for x in qs])) for k, f in (
        ("REV", lambda x, i: x.n[i] >= 2 and x.revisit[i]), ("5-10 min", lambda x, i: x.n[i] >= 2 and x.level[i] <= 10), ("15-30 min", lambda x, i: x.n[i] >= 2 and x.level[i] >= 15), ("N1", lambda x, i: x.n[i] == 1)))
       and np.isclose(t.coverage["PRED"]["3"][1], 0.2))
    g = [dict(x, revisit=q.kinds[x["segment"]]) for q in qs for x in q.gates]
    ok("the facts of the gates, all batches with the last one, first visits without the stream's first segment", t.gates["all"]["batches"] == len(g) == 30 * 22 and t.gates["revisits"]["check"] == sum(x["check"] for x in g if x["revisit"])
       and t.gates["first visits"]["batches"] == 30 * 6 and t.gates["by n"]["revisits"]["2"]["fired"] == sum(x["fired"] for x in g if x["revisit"] and x["n"] == 2) and t.gates["dropped"] == 30
       and t.gates["all"]["wrong_offered"] == 30 * 16 and t.gates["wrong share"] == 2 / (30 * 16) and t.gates["labels, own kernel"] == dict(low=3, mean=3.0, high=3, mixed=30) and t.gates["labels, check"]["mixed"] == 0 and t.gates["levels"] == 2
       and np.isclose(t.gates["borrowed rows"], np.mean([x["offered"] for x in g if x["check"]])))
    some = thirty("R4")
    some[4].failed, some[7].failed = {"1k": "a", "3k": "a"}, {"3k": "b"}
    some[4].labels, some[7].labels = (dict(some[i].labels, **{"own kernel": None}) for i in (4, 7))
    u, full = X.tables(some), X.tables(thirty("R4"))
    rest = [i for i in range(30) if i not in (4, 7)]
    ok("streams on which 1k or 3k has failed are left out of the kernel's comparison, for all its columns, and of nothing else", u.failed == [(some[4].unit.name, "1k", "a"), (some[4].unit.name, "3k", "a"), (some[7].unit.name, "3k", "b")]
       and all(same(u.late[m][k][a], full.late[m][k][a][rest]) for m in "abc" for k in X.STRATA for a in ("1", "3", "1k", "3k")) and u.late_seeds == [full.seeds[i] for i in rest] and len(u.fits) == 28
       and all(same(u.values["main"]["a"][k][a], full.values["main"]["a"][k][a]) for k in X.STRATA for a in X.METHODS) and u.gates["labels, check"] == full.gates["labels, check"] and full.failed == [])
    for q in some:
        q.failed, q.labels = {"3k": "c"}, dict(q.labels, **{"own kernel": None})
    ok("... also when none is left", X.tables(some).late is None and X.tables(some).gates["labels, own kernel"] is None)
    # the runner's own summary of a run is our measures with the copies in
    R, x = C.runner(), qs[0]
    err = [math.sqrt(np.mean((x.raw["1"][0][x.batch == b] - x.y[x.batch == b]) ** 2)) for b in np.unique(x.batch)]
    own = R.summarize_metrics(dict(theta_hist=[1.0], theta_var_hist=[1.0], gt_theta_hist=[1.0], rmse_hist=[0, *err], y_true_hist=x.y, y_pred_hist=x.raw["1"][0], y_var_hist=np.ones(len(x.y))))
    runs = {"1": dict(runner={k: float(own[k]) for k in ("y_rmse", "y_rel_rmse", "y_pointwise_rmse")})}
    V.as_runner(x, runs)
    ok("with the two copies in, over the whole stream, a, b and c are the runner's y_pointwise_rmse, y_rmse and y_rel_rmse; otherwise the report stops", all(refused(
        lambda: V.as_runner(x, {"1": dict(runner=dict(runs["1"]["runner"], **{k: v * (1 + 1e-7)}))}), "not the runner's") for k, v in runs["1"]["runner"].items()))


def knobs(change=None, wrong=(0, 0)) -> dict:
    """Two stream types whose ratios are exactly the limits but for `change` {(part, arm, stratum): value}; Best = "C-E 0.10" everywhere, its RMSE 1024 or 4096."""
    arm = {("R4", "4", "PRED"): 0.85, ("R20", "4", "PRED"): 0.90, "REV": 0.80}
    types = {}
    for part_ in ("R4", "R20"):
        base = np.array([1024.0, 4096.0])                    # two streams: the mean of two equal ratios is that ratio, to the last bit
        v = {s: {c: base * (1 + 0.1 * abs(i - 3)) for i, c in enumerate(P.CONFIGURATIONS)} for s in X.STRATA}
        ratio = {("4", "PRED"): arm[part_, "4", "PRED"], ("4", "REV"): 0.80, ("1", "REV"): 1.0, ("1", "PRED"): 1.0, ("1", "FIRST"): 1.0, ("3", "FIRST"): 1.02, ("4", "FIRST"): 1.05, ("1", "ALL"): 1.0, ("4", "ALL"): 1.0,
                 ("1", "N1"): 1.0, ("4", "N1"): 1.02, ("W", "PRED"): 1.03}
        for (a, s), x in {**ratio, **{k[1:]: x for k, x in (change or {}).items() if k[0] == part_}}.items():
            v[s][a] = base * x
        types[part_] = SimpleNamespace(values={"main": {"a": v}}, best={"main": {"a": {s: X.best(v[s]) for s in X.STRATA}}}, seeds=[1080, 1081], gates={"wrong share": 0.005 if part_ == "R4" else wrong[0]})
    if wrong[1]:
        types["R4"].gates["wrong share"] = wrong[1]
    return types


def t_readings():
    """The readings are the specification's: at its limits all hold, a hair beyond each of them exactly one condition fails, on either stream type."""
    rows = X.conditions(knobs())
    v = X.verdict(rows)
    ok("18 conditions, nine on each stream type, all at their limits: all hold", len(rows) == 18 and all(c["met"] for c in rows) and v["all"] and not v["ended"] and not v["repair"]
       and [c["reading"] for c in rows].count("4") == [c["reading"] for c in rows].count("5") == [c["reading"] for c in rows].count("6") == 4 and all("Best (C-E 0.10)" in c["what"] for c in rows if c["reading"] in "12"))
    d = 1e-9
    cases = [("1", ("4", "PRED"), {"R4": 0.85 + d, "R20": 0.90 + d}), ("4", ("3", "FIRST"), 1.02 + d), ("4", ("4", "FIRST"), 1.05 + d), ("5", ("4", "ALL"), 1 + d), ("5", ("4", "N1"), 1.02 + d), ("5", ("4", "N1"), 0.98 - d),
             ("6", ("W", "PRED"), 1.03 + d)]
    for part_ in ("R4", "R20"):
        for reading, key, x in cases:
            v = X.verdict(X.conditions(knobs({(part_, *key): x[part_] if isinstance(x, dict) else x})))
            if [k for k, m in v["met"].items() if not m] != [reading] or v["ended"] != [reading] * (reading in "123") or v["repair"] != [reading] * (reading in "456") or v["all"]:
                ok(f"reading {reading} fails alone when {key} is just beyond its limit on {part_}", False, str(v))
        v2, v3 = (X.verdict(X.conditions(knobs(c))) for c in ({(part_, "4", "REV"): 0.80 + d, (part_, "1", "REV"): 1.01}, {(part_, "4", "REV"): 0.80, (part_, "1", "REV"): 1.0 - 1e-6}))
        if [k for k, m in v2["met"].items() if not m] != ["2"] or [k for k, m in v3["met"].items() if not m] != ["3"] or (v2["ended"], v3["ended"], v2["repair"], v3["repair"]) != (["2"], ["3"], [], []):
            ok(f"readings 2 (against Best) and 3 (against arm 1) are told apart on {part_}", False, str((v2, v3)))
    ok("a hair beyond its limit each condition fails on its own, on R4 and on R20, and readings 1-3 end the direction, 4-6 ask for a repair", True)
    v = X.verdict(X.conditions(knobs(wrong=(0.005 + d, 0)))), X.verdict(X.conditions(knobs(wrong=(0, 0.0051))))
    ok("... W accepted in more than 0.5 % of its batches too", all(q["repair"] == ["6"] and not q["ended"] for q in v))
    types = knobs()
    types["R20"].gates["wrong share"] = math.nan
    ok("a condition without a number stops: nothing is read; so does a missing stream type", refused(lambda: X.conditions(types), "is no number") and refused(lambda: X.conditions({"R4": types["R4"]}), "need R4 and R20"))
    m = knobs({("R4", "4", "PRED"): 0.0})["R4"]
    m.values["main"]["a"]["PRED"]["4"] = np.array([1024 * .1, 4096 * 1.5])                     # mean of the ratios 0.8, ratio of the means 1.22
    c = [c for c in X.conditions({"R4": m, "R20": knobs()["R20"]}) if c["reading"] == "1" and c["part"] == "R4"][0]
    ok("the number of a reading is the mean of the per-stream ratios, not the ratio of the means", np.isclose(c["value"], 0.80) and c["met"])


def made_report(scale, development=False, wrong=0, failed=()) -> tuple:
    qs = {a: thirty(a, scale) for a in S.ARMS}
    for i in failed:
        qs["R4"][i].failed, qs["R4"][i].labels = {"3k": "batch 9, its check: LinAlgError: x"}, dict(qs["R4"][i].labels, **{"own kernel": None})
    for q in qs["R4"][:wrong]:
        q.gates[8]["wrong"] = True
    types = {a: X.tables(v) for a, v in qs.items()}
    rows = X.conditions(types)
    v = X.verdict(rows)
    return types, rows, v, RE.report(types, rows, v, {"commit": "abc", "manifest": "def"}, {a: {"ours": 1.0, **{c: 2.0 for c in P.CONFIGURATIONS}} for a in S.ARMS}, development)


def tables_of(md: str) -> list:
    """The tables of a text, each a list of rows of cells."""
    out, on = [], False
    for line in md.splitlines():
        if line.startswith("|"):
            if not on:
                out.append([])
            if not set(line) <= set("|- "):
                out[-1].append([v.strip() for v in line.strip("|").split("|")])
        on = line.startswith("|")
    return out


def t_report():
    paper = {c: 0.05 for c in P.CONFIGURATIONS}
    types, rows, v, md = made_report({**paper, "1": 0.05, "2": 0.05, "3": 0.05, "4": 0.05})
    tabs = tables_of(md)
    ok("the report: every table is whole, no number is missing where there is one", all(len({len(r) for r in tab}) == 1 for tab in tabs) and "nan" not in md and "None" not in md and len(tabs) >= 2 + 2 * 12)
    ok("readings missed: the sentence of the specification, no claim", set(v["ended"]) >= {"1", "2", "3"} and "borrowing history gives no clear win in response prediction, and this direction ends until there are new data" in md
       and "What may be said" not in md)
    read = tabs[0]
    ok("... every condition stands there with its raw number, limit, holds or not, range, count and means per seed", len(read) == 19 and all(r[3] == (f"{c['value']:.4f}" if c["ratio"] else f"{100 * c['value']:.3f} %")
       and r[5] == ("yes" if c["met"] else "NO") and r[0] == c["reading"] and r[1] == c["part"] for r, c in zip(read[1:], rows)) and {r[4] for r in read[1:]} == {"<= 0.85", "<= 0.90", "<= 0.80", "<= 1.02", "<= 1.05", "<= 1.00", "0.98 to 1.02", "<= 0.5 %", "<= 1.03"},
       str({r[4] for r in read[1:]}))
    for i, part_ in enumerate(("R4", "R20")):
        t, r = types[part_], tabs[1][1 + i]
        want = [X.ratio(t, "4", b, s, k)["mean"] for b, s, k in (("Best", "PRED", "a"), ("Best", "ALL", "a"), ("Best", "ALL", "b"), ("1", "PRED", "a"), ("1", "ALL", "a"))]
        ok(f"{part_}: the whole stream stands beside the primary result, with the share of the first batch", r[0] == part_ and [c.split()[0] for c in r[1:6]] == [f"{x:.3f}" for x in want] and r[6] == f"{100 * t.share['4']['mean']:.1f} %"
           and tabs[1][0][1].endswith("PRED (primary)") and "whole stream" in tabs[1][0][2])
        main = next(tab for tab in tabs[2 + i * 12:] if tab[0][0] == "method")
        ok("... and in the main table of all arms, references and six configurations", [r[0].split(",")[0].replace("arm ", "") for r in main[1:]] == [m.split(",")[0] for m in X.METHODS] and [h.split()[0] for h in main[0][1:6]] == list(RE.COLUMNS)
           and all(r[4].startswith(f"{np.mean(t.values['main']['a']['ALL'][m]) / 1000:.1f} [") and f"; {np.mean(t.std['ALL'][m]):.3f}" in r[4] for r, m in zip(main[1:], X.METHODS))
           and [sum("**Best**" in r[j] for r in main[1:]) for j in range(1, 6)] == [1] * 5)
    k = [i for i, tab in enumerate(tabs) if tab[-1][0] == "arm 4 / arm 1" and len(tab) == 1 + len(X.METHODS) + 5]
    ok("measures b and c are there for every arm and method, on both stream types, with a Best of their own", len(k) == 4 and all([sum("**Best**" in r[j] for r in tabs[i][1:]) for j in range(1, 6)] == [1] * 5 for i in k))
    ok("... what the amendment asks to say: exploratory, 15 of 30 splits seen before, not predicted by any method here, in-sample check, no win over the whole stream; and what it forbids is not said", all(w in md for w in (
        "Exploratory.", "15 of the 30 scored splits", "not predicted by any method here", "causal, but in-sample", "no win is claimed whatever the outcome", "Adaptive modular prediction"))
       and not re.search("unpredictable|cannot be predicted|nobody can|significan|confidence interval|95 %", md))
    ok("... sensitivities: the copies in, the 16 rows out, the kernel without mode 0; labels, gates, intervals, seconds, commit", all(w in md for w in ("with the two copies", "without the 16 rows", "kernel without mode 0", "Labels per stream",
       "W accepted, of the batches", "The 90 % intervals", "Seconds per stream", "- commit: abc")) and "DEVELOPMENT" not in md)
    all_ = [tab for tab in tabs if [r[0] for r in tab[1:]] == [f"arm {a} / {c}" for a in ("4", "1") for c in P.CONFIGURATIONS]]
    ok("arm 4 and arm 1 against each of the six configurations, mean, range, count and seeds as against Best, on both stream types, marked as no part of a reading", len(all_) == 2 and md.count("NOT PART OF ANY READING") == 2
       and all(r[1 + j] == RE.cell(X.ratio(types[part_], a, c, k)) for part_, tab in zip(("R4", "R20"), all_) for r, (a, c) in zip(tab[1:], [(a, c) for a in ("4", "1") for c in P.CONFIGURATIONS]) for j, k in enumerate(RE.COLUMNS))
       and all(md.index("NOT PART OF ANY READING", md.index(f"## {part_}:")) < md.index("arm 4 / B-E 0.05", md.index(f"## {part_}:")) for part_ in ("R4", "R20")) and not any(c in r[2] and "Best" not in r[2] for r in read[1:] for c in P.CONFIGURATIONS))
    ok("... the report says that 1k and 3k know that the first segment has ended when they forecast the batch after it, and that this batch is left out for all four arms", md.count("when 1k and 3k forecast the first batch after it, they "
       "know that the first segment has ended") == md.count("leave out, for all four arms, the forecasts of the first segment and of the first batch after it") == 2)
    kern = [tab for tab in tabs if tab[-1][0] == "3k / 1k"]
    ok("... the kernel's comparison stands there in all three measures, on both stream types", len(kern) == 6 and all(md.count(f"Kernel without mode 0, measure {k}, {X.MEASURES[k]}") == 2 for k in "abc") and all(
        [r[0] for r in tab[1:]] == ["arm 1", "arm 3", "1k", "3k", "1k / arm 1", "3k / arm 3", "arm 3 / arm 1", "3k / 1k"]
        and all(tab[1 + i][1 + j] == (f"{v:.4f}" if k == "c" else f"{v / 1000:.1f}") for i, a in enumerate(("1", "3", "1k", "3k")) for j, s in enumerate(RE.COLUMNS) for v in [np.mean(types[part_].late[k][s][a])])
        and all(tab[-1][1 + j] == RE.cell(X.paired(types[part_].late[k][s]["3k"], types[part_].late[k][s]["1k"], types[part_].late_seeds)) for j, s in enumerate(RE.COLUMNS)) for (part_, k), tab in zip([(p, k) for p in ("R4", "R20") for k in "abc"], kern)))
    ok("... and on how many streams they failed", md.count("Arms 1k and 3k failed on 0 of 30 streams.") == 2)
    f_types, _, _, f_md = made_report(paper, failed=(3, 11))
    row = next(tab for tab in tables_of(f_md) if tab[-1][0] == "3k / 1k")[-1]
    ok("two failed streams: count, names and reasons are printed, their table is that of the other 28", "Arms 1k and 3k failed on 2 of 30 streams: R4_s1080_k403, 3k (batch 9, its check: LinAlgError: x); R4_s1081_k411, 3k (" in f_md
       and "/28; " in row[1] and row[1] == RE.cell(X.paired(f_types["R4"].late["a"]["PRED"]["3k"], f_types["R4"].late["a"]["PRED"]["1k"], f_types["R4"].late_seeds)) and "nan" not in f_md)
    n_md = made_report(paper, failed=range(30))[3]
    ok("... all failed: said, without a table", "failed on 30 of 30 streams" in n_md and "No stream is left for the comparison" in n_md and "nan" not in n_md and "own kernel -" in n_md)
    good = {**{c: 0.10 for c in P.CONFIGURATIONS}, "1": 0.05, "2": 0.05, "3": 0.05, "4": 0.05}
    types, rows, v, md = made_report(good, wrong=9)
    ok("only reading 3 of the first three missed: the direction ends all the same; W accepted too often: no claim until the gate is repaired", "3" in v["ended"] and "1" not in v["ended"] and "ends until there are new data" in md and "6" in v["repair"]
       and "no claim until the gate is repaired, on other splits" in md)
    fine = dict(met={k: True for k in X.READINGS}, ended=[], repair=[], all=True)
    said = "\n".join(RE.sentences(types, fine))
    numbers_ = (("4", "Best", "PRED"), ("4", "Best", "REV"), ("2", "1", "PRED"), ("4", "Best", "ALL"), ("4", "1", "PRED"), ("4", "1", "REV"), ("3", "1", "PRED"), ("3", "1", "REV"))
    r = {part_: [X.ratio(t, *q)["mean"] for q in numbers_] for part_, t in types.items()}
    ok("all readings met: the sentence with its four numbers and the steps from arm 1 together, per stream type, and the share of the first batch", all(all(f"{100 * (x - 1):+.1f} %" in line for x in r[part_]) and f"{100 * types[part_].share['4']['mean']:.1f} %" in line
                                                                                                                             for part_, line in zip(("R4", "R20"), [q for q in said.splitlines() if q.startswith("- ")])) and "no claim" not in said)
    # a case made by hand: every reading holds, but from the second batch on arm 4 is worse than arm 1 on R4 (+3.2 %) and better on R20 (-10 %)
    hand = knobs({("R4", "1", "PRED"): 0.85 / 1.032, ("R4", "3", "PRED"): 0.85, ("R4", "W", "PRED"): 0.85 / 1.032, ("R20", "3", "PRED"): 0.91, **{(p, "2", "PRED"): 0.99 for p in ("R4", "R20")}, **{(p, "3", "REV"): 0.81 for p in ("R4", "R20")}})
    for t in hand.values():
        t.share = {"4": dict(mean=0.9)}
    v = X.verdict(X.conditions(hand))
    r4, r20 = [q for q in RE.sentences(hand, v) if q.startswith("- ")]
    ok("the memory is credited with arm 4 / arm 1 alone: where all readings hold and it raises the RMSE from the second batch on, the sentence says that it did not help", v["all"] and "Memory did not help" in r4 and "arm 4 against arm 1, which is the "
       "same without memory, +3.2 % (-20.0 % at revisits)" in r4 and "-15.0 % against the best" in r4 and "What the memory of earlier visits gives" not in r4, r4)
    ok("... where it lowers it, by how much, with arm 3 / arm 1 beside it", "Memory did not help" not in r20 and "What the memory of earlier visits gives is the step from arm 1: arm 4 against arm 1, which is the same without memory, -10.0 % (-20.0 % at "
       "revisits); borrowing the discrepancy alone (arm 3 against arm 1) -9.0 % (-19.0 % at revisits), borrowing theta alone (arm 2 against arm 1) -1.0 %" in r20, r20)
    even = knobs({("R4", "1", "PRED"): 0.85, ("R4", "3", "PRED"): 0.85, ("R4", "W", "PRED"): 0.85, ("R20", "3", "PRED"): 0.9, **{(p, "2", "PRED"): 1.0 for p in ("R4", "R20")}, **{(p, "3", "REV"): 0.8 for p in ("R4", "R20")}})
    for t in even.values():
        t.share = {"4": dict(mean=0.9)}
    ok("... and equal is not better", "Memory did not help" in [q for q in RE.sentences(even, v) if q.startswith("- ")][0])
    ok("a development run says so in its first lines", "**DEVELOPMENT RUN" in made_report(paper, True)[3].split("\n")[2])


# ------------------------------------------------------------------------------------------------------------ the runner
def t_spec():
    said = ""
    try:
        V.precheck()
    except SystemExit as e:
        said = str(e)
    ok("the constants of the code are those of the specification", not said, said)
    text = (V.ROOT / V.SPEC).read_text()
    for a, b in (("arm 4 / Best <= 0.85 on R4", "arm 4 / Best <= 0.86 on R4"), ("l = 0.96, rho = 0.0144: one", "l = 0.97, rho = 0.0144: one"), ("rows t = 47 and t = 180", "rows t = 47 and t = 181"), ("at most 0.5 % of its", "at most 0.6 % of its"),
                 ("within 0.98-1.02", "within 0.97-1.02"), ("after thinning to 128", "after thinning to 256"), ("stream seeds 1080-1082, splits 400", "stream seeds 1080-1083, splits 400")):
        with tempfile.TemporaryDirectory() as td:
            (Path(td) / "spec.md").write_text(text.replace(a, b))
            with patched((V, "ROOT", Path(td)), (V, "SPEC", "spec.md")):
                if text.count(a) != 1 or not refused(V.precheck, "the constants are not those of"):
                    ok(f"another specification is noticed: {b}", False)
    ok("... and another number in the specification is noticed", True)


@contextlib.contextmanager
def short_launch():
    """The runner on parts of two development streams, with the paper's methods replaced by a stand-in that is quick; everything else is the runner's own."""
    R, us = C.runner(), [PARTS["R4"][0], PARTS["R20"][0]]

    def stand_in(s, method, noise):
        rows, g = np.concatenate(s.rows[1:]), np.random.default_rng([len(method), int(100 * float(noise))])
        std = s.y[rows] + g.normal(0, .06, len(rows))
        raw, batch = S.to_raw(std), np.repeat(np.arange(len(s.rows) - 1), len(s.rows[0]))
        err = [math.sqrt(np.mean((raw[batch == b] - s.raw[rows][batch == b]) ** 2)) for b in range(len(s.rows) - 1)]
        own = R.summarize_metrics(dict(theta_hist=s.truth.theta, theta_var_hist=np.ones(len(s.rows)), gt_theta_hist=s.truth.theta, rmse_hist=[0, *err], y_true_hist=s.raw[rows], y_pred_hist=raw, y_var_hist=np.ones(len(rows))))
        std = np.vstack([std, std - .1, std + .1])
        return dict(std=std, raw=S.to_raw(std), sd=np.full(len(rows), .06), theta=s.truth.theta, runner={k: float(own[k]) for k in ("y_rmse", "y_rel_rmse", "y_pointwise_rmse", "theta_rmse")}, seconds=1.0)

    def made_part(u, study):
        S.refuse(u, study)
        return part(*PARTS[u.arm])
    more, mine = V.unlisted, {"tools/recall_memory/test_v525.py", "tools/recall_compare/ours.py"}            # what this process has imported for its own checks; t_code asks a fresh one
    with patched((S, "units", lambda study, *a: us), (S, "make", made_part), (P, "run", stand_in), (P, "preflight", lambda *a: {c: dict(batches=60, seconds=1.0) for c in P.CONFIGURATIONS}), (V, "unlisted", lambda: [p for p in more() if p not in mine])):
        yield us


def t_runner():
    """Manifest, jobs, order, records and report of a launch, in this process."""
    with tempfile.TemporaryDirectory() as td, short_launch() as us:
        out, given = Path(td) / "run", dict(seeds=[1084, 1085], splits=1)
        m = V.make_manifest(out, given, False)
        names = {p: V.jobs(p, m["seeds"]) for p in V.PARTS}
        ok("one job, so one result file, per stream and method, then the report", names["ours"] == [f"ours_{u.name}" for u in us] and sorted(names["paper"]) == sorted(f"{w}_{u.name}" for u in us for w in P.METHODS) and names["report"] == ["report"] and names["preflight"] == ["preflight"]
           and m["jobs"] == [n for v in names.values() for n in v] and m["development"] is True)
        with patched((P, "preflight", lambda *a: S.fail("theta is not that of the saved run"))):
            ok("the pre-flight comes first: when it fails it leaves no record, and no other job starts", refused(lambda: V.job("preflight", out, False), "theta is not that") and not (out / "preflight.json").exists()
               and all(refused(lambda: V.job(n, out, False), "comes after preflight") for n in m["jobs"][1:]))
        rec = V.job("preflight", out, False)
        ok("... its record names the six configurations and holds no score", list(rec["identical_to_s13"]) == list(P.CONFIGURATIONS) and set(rec) == {"identical_to_s13", "version", "name", "manifest", "development", "job_seconds"})
        ok("a job of a later part does not start before the part before it is whole", refused(lambda: V.job(names["paper"][0], out, False), "comes after preflight, ours: 2 jobs") and refused(lambda: V.job("report", out, False), "comes after preflight, ours, paper"))
        for n in [*names["ours"], *names["paper"]]:
            V.job(n, out, False)
        r = json.loads((out / f"{names['ours'][1]}.json").read_text())
        w = small("R20")
        rows = np.concatenate(w.s.rows[1:])
        ok("a record of ours holds every forecast row: stream, batch, n, kind, level, response, point and interval of every arm raw and standardised, and the facts of the gates", r["row"] == rows.tolist() and r["n"] == np.repeat(w.s.n[1:], 20).tolist()
           and r["revisit"] == np.repeat(np.array(w.s.truth.revisit)[w.s.seg[1:]], 20).tolist() and r["level"] == (S.plant().minutes[rows]).astype(int).tolist() and r["response"] == S.plant().raw[rows].tolist()
           and all(same(V.read(r["forecasts"][a])[1], w.a.values[a]) and same(V.read(r["forecasts"][a])[0], w.a.raw[a]) for a in M.ARMS) and [g["check"] for g in r["gates"]] == [g["check"] for g in w.a.gates]
           and len(r["gates"]) == len(w.s.rows) and r["labels"] == w.a.labels and r["failed"] == {})
        rec = V.job("report", out, False)
        text = (out / V.TEXT).read_text()
        ok("the report job: its record, then the tables, marked as a development run", rec["name"] == "report" and "DEVELOPMENT RUN" in text and len(rec["readings"]) == 18 and all(len({len(r) for r in tab}) == 1 for tab in tables_of(text)) and "nan" not in text)
        f, n = out / f"{names['paper'][0]}.json", names["paper"][0]
        good = json.loads(f.read_text())

        def with_(change):
            bad = copy.deepcopy(good)
            change(bad)
            f.write_text(json.dumps(bad))
            return bad
        first = next(iter(good["runs"]))
        for words, change in (("not that job", lambda b: b.update(manifest="0")), ("not on its stream", lambda b: b.update(digest="0")), ("not on its stream", lambda b: b["row"].__setitem__(0, 1)), ("not the methods", lambda b: b["runs"].pop(first)),
                              ("our measures are not the runner's", lambda b: b["runs"][first]["point"].__setitem__(5, 1.0)), ("not on its stream", lambda b: b["response"].__setitem__(3, 1.0))):
            with_(change)
            if not refused(lambda: V.job("report", out, False), words):
                ok(f"a record that was changed stops the report: {words}", False)
        ok("a record of another launch, of another stream or with other rows, responses, methods or forecasts stops the report, and the old report is gone", not (out / V.TEXT).exists() and not (out / "report.json").exists())
        f.write_text(json.dumps(good))
        ok("... and with the record back it is made again", V.job("report", out, False)["readings"] == rec["readings"])
        ok("a launch with other settings, and a folder of the other kind, are refused", refused(lambda: V.make_manifest(out, dict(seeds=[1084], splits=1), False), "is the manifest of other runs") and refused(lambda: V.read_manifest(out, True), "that of a development folder"))
        away, kept_ = out / "manifest.json", (out / "manifest.json").read_text()
        away.unlink()
        ok("results without a manifest: no new one is made beside them, and no job starts", refused(lambda: V.make_manifest(out, given, False), "and no manifest.json") and not away.exists()
           and refused(lambda: V.job("report", out, False), "") and (out / "report.json").exists())
        for name_ in ("ours_x.json", "ours_x.txt", V.TEXT):
            alone = Path(td) / f"alone_{name_}"
            alone.mkdir()
            (alone / name_).write_text("{}")
            if not refused(lambda: V.make_manifest(alone, given, False), "and no manifest.json") or (alone / "manifest.json").exists():
                ok(f"a folder with nothing but {name_} is refused", False)
        away.write_text(kept_)
        ok("... with the manifest back the launch goes on; an empty folder gets a new one", V.make_manifest(out, given, False)["key"] == m["key"] and (Path(td) / "empty").mkdir() is None and V.make_manifest(Path(td) / "empty", given, False)["key"] == m["key"])
        with patched((X, "LIMITS", dict(X.LIMITS, revisit=0.9))):
            ok("another limit after the launch stops every job", refused(lambda: V.job("report", out, False), "changed since the launch: design limits"))
        old = V.sha256
        with patched((V, "sha256", lambda p: "0" * 64 if str(p).endswith("recall_memory/memory.py") else old(p))):
            ok("so does another byte of the code", refused(lambda: V.job(names["ours"][0], out, False), "changed since the launch: code tools/recall_memory/memory.py"))
        with patched((V, "unlisted", lambda: ["tools/other.py"])):
            f.unlink()
            ok("a job that has imported a module the manifest does not hold leaves no record", refused(lambda: V.job(n, out, False), "imported, but not in the manifest") and not f.exists())
        with patched((S, "units", lambda study, *a: us), (P, "same_as_saved", lambda *a: True)):
            m2 = dict(m, development=False)
            with patched((V, "gathered", lambda out, u, m: SimpleNamespace(same=dict.fromkeys(P.CONFIGURATIONS, True))), (X, "tables", lambda qs: S.fail("the report went on"))):
                ok("the study's report needs the 18 R4 and 9 R20 comparisons with s13 for each of the six configurations", refused(lambda: V.report_job("report", out, m2), "not every saved run of s13 was compared") and V.SAVED == {"R4": 18, "R20": 9})


def t_stored():
    """Every arm's own numbers, from the forecast to the tables: with laws and selections of no filter, for which arms 4, O and V are three different forecasts, against the specification written again."""
    streams = {a: part(*PARTS[a]) for a in PARTS}
    laws = {a: made_laws(s, 12) for a, s in streams.items()}
    for v in laws.values():
        v.theta, v.seconds = dict(local=np.zeros(len(v.local)), borrow=np.zeros(len(v.local))), 1.0
    hand = {a: by_hand(streams[a], laws[a]) for a in PARTS}
    apart = {a: min(np.abs(h.point[p] - h.point[q]).max() for p, q in (("4", "O"), ("4", "V"), ("O", "V"))) for a, h in hand.items()}
    ok("the made-up case: arms 4, O and V differ", apart["R4"] > 0.01, str(apart))
    with tempfile.TemporaryDirectory() as td, short_launch() as us, patched((L, "run", lambda s, *a: laws[s.unit.arm])):
        out = Path(td)
        m = V.make_manifest(out, dict(seeds=[1084, 1085], splits=1), False)
        for n in m["jobs"][:-1]:
            V.job(n, out, False)
        for u in us:
            h, q = hand[u.arm].point, V.gathered(out, u, m)
            r = json.loads((out / f"ours_{u.name}.json").read_text())["forecasts"]
            on = lambda a: slice(None) if a in REAL else slice(int(np.isnan(h[a]).sum()), None)
            bad = [a for a in M.ARMS if np.abs(np.array(r[a]["point_s"][on(a)], float) - h[a][on(a)]).max() > 1e-8 or not np.allclose(np.array(r[a]["point"][on(a)], float), S.to_raw(h[a][on(a)]), rtol=1e-6)
                   or not np.allclose(q.std[a][0][on(a)], h[a][on(a)], atol=1e-8) or not np.allclose(q.raw[a][0][on(a)], S.to_raw(h[a][on(a)]), rtol=1e-6)]
            t = X.tables([q])
            bad += [f"{a} {k}" for a in REAL for k, v in rmse(streams[u.arm], S.to_raw(h[a])).items() if abs(t.values["main"]["a"][k][a][0] / v - 1) > 1e-6]
            ok(f"{u.name}: every arm is stored, read and scored with its own numbers", not bad, str(bad))
            f = out / f"ours_{u.name}.json"
            f.write_text(json.dumps(dict(json.loads(f.read_text()), failed={"3k": "a reason"})))
            ok("... and a failed sensitivity arm reaches the report with its reason", q.failed == {} and V.gathered(out, u, m).failed == {"3k": "a reason"})


def t_command():
    """manifest and run look at the kind of the launch, its folder and the committed files before anything else, with and without --study."""
    asked = []
    with patched((V, "check_launch", lambda out, real: asked.append((out, real)) or S.fail("the launch was looked at")), (V, "job", lambda *a: S.fail("a job ran")), (V, "make_manifest", lambda *a: S.fail("a manifest was made")),
                 (V, "precheck", lambda: S.fail("precheck"))):
        for words, real in ((["run", "ours_R4_s1080_k400", "--out", "o", "--study"], True), (["run", "ours_R4_s1083_k430", "--out", "p"], False), (["manifest", "--out", "o", "--study"], True), (["manifest", "--out", "p", "--seeds", "1083", "--splits", "1"], False)):
            if not refused(lambda: V.main(words), "the launch was looked at") or asked[-1] != (words[words.index("--out") + 1], real):
                ok(f"{' '.join(words)} checks its launch first", False)
    ok("a job and a manifest are not begun before check_launch has passed, in the study and in development", len(asked) == 4)
    ran = []
    with patched((V, "check_launch", lambda out, real: None), (V, "job", lambda *a: ran.append(a) or dict(job_seconds=1.0))), contextlib.redirect_stdout(io.StringIO()):
        V.main(["run", "x", "--out", "o", "--study"])
        V.main(["run", "x", "--out", "o"])
    ok("... and then the job runs as what it was started as", ran == [("x", "o", True), ("x", "o", False)])


def t_code():
    """What a job imports is in the manifest; the study's folder and committed files."""
    code = "import sys; sys.argv=['x']; from tools.recall_memory import run_v525 as V, streams as S, paper as P; import tools.compare_brpc_plantsim as C; C.runner(); print('|'.join(V.unlisted()), '|', len(V.CODE), 'tools.recall_compare.ours' in sys.modules)"
    r = subprocess.run([sys.executable, "-W", "ignore", "-c", code], capture_output=True, text=True, cwd=os.getcwd())
    ok("a fresh process of the runner, with the paper's code loaded, has imported no repository module the manifest does not hold", r.returncode == 0 and r.stdout.startswith(" |") and r.stdout.strip().endswith("False"), r.stdout + r.stderr[-300:])
    ok("... among them v5.22's own comparison, tools/recall_compare/ours.py, which t_laws alone reads: the study neither imports it nor asks that it is committed or unchanged", not any("recall_compare/ours" in v for v in (*V.CODE, *V.COMMITTED)))
    here = {f"tools/recall_memory/{f.name}" for f in Path(S.__file__).parent.glob("*.py") if not f.name.startswith(("test_", "faults_"))}
    ok("the manifest holds every module of the package, v5.22's filter, the paper's code, calib and the launcher", here == set(V.OWN) and set(V.FILTER) == {f"tools/recall_compare/{f}.py" for f in ("__init__", "emulators", "particles")}
       and "tools/compare_brpc_plantsim.py" in V.CODE and {"calib", "tools/recall_memory", *V.FILTER, V.LAUNCHER, V.SPEC, "physical_data.csv", "nn_std.bundle.joblib"} <= set(V.COMMITTED))
    ok("the study writes to its folder alone, a development run never into figs/recall", refused(lambda: V.check_launch("/tmp/x", True), "writes to figs/recall/s25 only") and all(refused(lambda: V.check_launch(V.ROOT / d, False), "may not write")
                                                                                                                                                                                 for d in ("figs/recall/s25x", "figs/recall/s25x/a", "figs/recall")))
    with tempfile.TemporaryDirectory() as td:
        root = Path(td).resolve()
        git = lambda *a: subprocess.run(["git", "-C", str(root), "-c", "user.name=x", "-c", "user.email=x@x", *a], capture_output=True, text=True, check=True)
        for p in V.COMMITTED:
            f = root / p if "." in Path(p).name else root / p / "a.py"
            f.parent.mkdir(parents=True, exist_ok=True)
            f.write_text("1\n")
        git("init", "-q")
        (root / ".gitignore").write_text("figs/\n")
        git("add", "-f", ".")
        git("commit", "-qm", "x")
        go = lambda: V.check_launch(root / V.DIR, True)
        with patched((V, "ROOT", root)):
            go()
            bad = []
            for p in ("tools/recall_memory/a.py", V.FILTER[2], V.SPEC, V.LAUNCHER, "calib/a.py", "physical_data.csv"):
                (root / p).write_text("2\n")
                bad += [p] * (not refused(go, p))
                (root / p).write_text("1\n")
            (root / "tools/recall_memory/new.py").write_text("")
            bad += ["new"] * (not refused(go, "tools/recall_memory/new.py"))
            (root / "tools/recall_memory/new.py").unlink()
            (root / "tools/recall_compare/ours.py").write_text("another package's file\n")
            go()
            git("rm", "-q", "--cached", V.LAUNCHER)
            git("commit", "-qm", "y")
            bad += ["launcher"] * (not refused(go, f"not in HEAD: {V.LAUNCHER}"))
        ok("the study starts only if every one of these files is as in HEAD: changed, new or never added ones are named", not bad, str(bad))


STUB = """#!/bin/bash
echo "$*" >> "$STUB_LOG"
shift 4
cmd=$1; shift
[ "$cmd" = manifest ] && { [ -n "$STUB_NO" ] && { echo "manifest said no" >&2; exit 1; }; mkdir -p "$2"; echo '{}' > "$2/manifest.json"; exit 0; }
[ "$cmd" = jobs ] && { case $1 in preflight) echo preflight;; ours) echo ours_1; echo ours_2;; paper) echo C-E_1; echo RRA_1; echo RRA_2;; report) echo report;; esac; exit 0; }
sleep 0.1
[ "$1" = "$STUB_FAIL" ] && exit 3
echo '{}' > "$3/$1.json"
[ "$1" = report ] && [ -z "$STUB_CUT" ] && echo text > "$3/tables.md"
echo "end $1" >> "$STUB_LOG"
exit 0
"""


def t_launcher():
    jobs = ["preflight", "ours_1", "ours_2", "C-E_1", "RRA_1", "RRA_2", "report"]
    with tempfile.TemporaryDirectory() as td:
        root = Path(td).resolve()
        for f in (root / ".venv/Scripts", root / Path(V.LAUNCHER).parent):
            f.mkdir(parents=True)
        shutil.copy(V.ROOT / V.LAUNCHER, root / V.LAUNCHER)
        py, calls, out, log = root / ".venv/Scripts/python", root / "calls", root / V.DIR, root / "figs/recall/logs/s25_v525_run.log"
        py.write_text(STUB)
        py.chmod(0o755)

        def go(fail="", no="", cut="", **env):
            base = dict({k: v for k, v in os.environ.items() if not k.startswith("BRPC_")}, STUB_FAIL=fail, STUB_NO=no, STUB_CUT=cut, STUB_LOG=str(calls))
            return subprocess.run(["/bin/bash", str(root / V.LAUNCHER)], capture_output=True, text=True, env=dict(base, **{f"BRPC_V525_{k}": v for k, v in env.items()}))
        said = lambda n=0: calls.read_text().splitlines()[n:] if calls.is_file() else []
        there = lambda d=out: {p.stem for p in d.glob("*.json")} - {"manifest"}
        ran = lambda lines: [v.split()[5] for v in lines if " run " in v and not v.startswith("end")]
        r = go(fail="preflight")
        ok("the launcher: the pre-flight first; when it fails nothing else starts, exit code 1", r.returncode == 1 and there() == set() and ran(said()) == ["preflight"] and "MISSING preflight" in log.read_text() and "PART ours" not in log.read_text(), r.stderr)
        r = go(fail="RRA_1")
        ok("the launcher: a failed job is logged and MISSING, exit code 1, the other jobs of its part are there, the report does not start", r.returncode == 1 and there() == {*jobs} - {"RRA_1", "report"} and "DONE RRA_1 rc=3" in log.read_text()
           and "MISSING RRA_1" in log.read_text() and "PART report" not in log.read_text(), r.stderr)
        n = len(said())
        r = go()
        new = said(n)
        ok("... the same command again runs what is missing alone, two workers by default, every job with --study into the study's folder, the manifest first", r.returncode == 0 and there() == {*jobs} and ran(new) == ["RRA_1", "report"]
           and new[0].endswith(f"manifest --out {V.DIR} --study") and all(v.endswith(f"--out {V.DIR} --study") for v in new if " run " in v) and "workers 2" in log.read_text() and "DEVELOPMENT" not in log.read_text())
        (out / "tables.md").unlink()
        n, r1 = len(said()), go(cut="1").returncode
        a, n, r2 = ran(said(n)), len(said()), go().returncode
        ok("... a report without its text is not there: made again, alone", a == ["report"] and (r1, r2) == (1, 0) and ran(said(n)) == ["report"])
        dev, n = root / "dev", len(said())
        r = go(DEV="--seeds 1083 --splits 1", OUT=str(dev), WORKERS="1")
        new = said(n)
        ok("... a development launch: its settings and folder, no --study, marked; the parts in their order", r.returncode == 0 and there(dev) == {*jobs} and new[0].endswith(f"manifest --out {dev} --seeds 1083 --splits 1") and not any("--study" in v for v in new)
           and "DEVELOPMENT --seeds 1083 --splits 1" in (dev / "s25_v525_run.log").read_text() and [v.split()[1] for v in new if v.startswith("end")] == jobs, r.stderr)
        n = len(said())
        ok("... more than two workers are refused, so is what is not 1 or 2: nothing started, not even the manifest", all(q.returncode == 1 and "two processes at most" in q.stderr and "Nothing started" in q.stderr
                                                                                                                       for q in (go(WORKERS=x) for x in ("3", "4", "20", "02", "-1", "2 ", "1.5"))) and len(said()) == n)
        ok("... half of its settings, workers that are no number, a refused manifest: nothing started", all(q.returncode == 1 and "Nothing started" in q.stderr for q in (go(DEV="--splits 1"), go(OUT=str(dev)), go(WORKERS="0"), go(WORKERS="x"), go(no="1")))
           and not ran(said(n)))


def t_smoke():
    d = os.environ.get("BRPC_V525_SMOKE")
    if not d:
        print("SKIP  t_smoke: set BRPC_V525_SMOKE to the folder of a finished development launch")
        return
    d, pilot = Path(d), json.loads((Path(S.__file__).parent / "pilot.json").read_text())["streams"]
    m = json.loads((d / "manifest.json").read_text())
    rec = {n: json.loads((d / f"{n}.json").read_text()) for n in m["jobs"]}
    own = {k: V.sha256(V.ROOT / k) for k in (*V.OWN, *V.FILTER, V.LAUNCHER)}
    ok(f"a development launch of the launcher: {len(rec)} jobs, each in a process of its own, with the code as it is now", m["development"] is True and all(r["manifest"] == m["key"] for r in rec.values()) and all(m["code"][k] == v for k, v in own.items()),
       str([k for k, v in own.items() if m["code"].get(k) != v]))
    far, n = 0.0, 0
    for u in (S.Unit(*u) for u in m["seeds"]["streams"]):
        if u.name not in pilot:
            continue
        s, p = S.make(u, False), pilot[u.name]
        for w in P.METHODS:
            for c, r in rec[f"{w}_{u.name}"]["runs"].items():
                e = rmse(s, np.array(r["point"]), copies=True)
                far, n = max(far, *(abs(e[k] / p["rmse"][c][k] - 1) for k in X.STRATA)), n + 1
                theta = __import__("hashlib").sha256(np.array(r["theta"], float).tobytes()).hexdigest()
                if theta != p["theta"][c]:
                    ok(f"{c} on {u.name}: the pilot's theta trajectory", False)
        e = {a: rmse(s, np.array(rec[f"ours_{u.name}"]["forecasts"][a]["point"]), copies=True)["PRED"] / p["rmse"][a]["PRED"] - 1 for a in M.MAIN}
        ok(f"{u.name}: arms 1-4 within 0.5 % of the pilot on PRED", max(map(abs, e.values())) <= 0.005, str(e))
        own = [rmse(s, np.array(rec[f"ours_{u.name}"]["forecasts"][a]["point"]), copies=True)[k] / p["rmse"][a][k] - 1 for a in ("1", "2", "S") for k in X.STRATA]
        ok("... arms 1, 2 and S, which borrow no rows, to 1e-9 on every stratum (the copies scored, as there)", max(map(abs, own)) < 1e-9, str(own))
    ok(f"the paper's {n} runs on the pilot's streams: its theta trajectories exactly, its RMSE on every stratum to 1e-9 (the copies scored, as there)", n > 0 and far < 1e-9, f"{far:.2e}")
    text = (d / V.TEXT).read_text()
    ok("the tables are whole", all(len({len(r) for r in tab}) == 1 for tab in tables_of(text)) and "nan" not in text and "DEVELOPMENT RUN" in text)
    ok("the log and the jobs' words hold no result", all(v.split()[0] in ("START", "PART", "DONE", "MISSING", "ALLDONE") for v in (d / "s25_v525_run.log").read_text().splitlines())
       and all(re.fullmatch(rf"{re.escape(V.VERSION)}: \S+, [\d.]+ s", (d / f"{n}.txt").read_text().strip().splitlines()[-1]) for n in rec))


TESTS = (t_guards, t_rows, t_laws, t_scale, t_kernel, t_forecast, t_thin, t_arms, t_identities, t_blind, t_boundary, t_failed, t_future, t_future_paper, t_preflight, t_paper, t_grid, t_pilot, t_scores, t_readings, t_report, t_spec, t_runner, t_stored, t_command, t_code, t_launcher,
         t_smoke)


def main(argv=None) -> int:
    import torch
    torch.set_num_threads(1)
    t0, asked = time.perf_counter(), list(sys.argv[1:] if argv is None else argv)
    if {*asked} - {f.__name__ for f in TESTS}:
        raise SystemExit(f"the checks are {', '.join(f.__name__ for f in TESTS)}")
    for fn in TESTS:
        if not asked or fn.__name__ in asked:
            t1 = time.perf_counter()
            fn()
            print(f"      {fn.__name__} {time.perf_counter() - t1:.0f} s", flush=True)
    if any(s not in range(1083, 1086) or k not in range(430, 460) for _, s, k in BUILT):
        raise SystemExit("FAIL  a stream that is not a development stream was built")
    print(f"{'all' if not asked else 'the named'} checks passed ({time.perf_counter() - t0:.0f} s; {len(BUILT)} streams built, development ones alone)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
