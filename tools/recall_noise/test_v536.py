"""Checks of v5.36 (docs/notes/v536_spec.md).  Run from the repository root:

    python -m tools.recall_noise.test_v536 [t_streams ...]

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
from dataclasses import replace
from pathlib import Path
from types import SimpleNamespace

import numpy as np
from scipy.integrate import quad
from scipy.special import gammainc, gammaln
from scipy.stats import gamma as Gamma

from tools.recall_apart import arms as A33
from tools.recall_compare import run_v522 as V22
from tools.recall_compare import streams as S4
from tools.recall_multi import streams as MS
from tools.recall_prior import filters as F2
from tools.recall_several import filters as F5
from tools.recall_several import streams as S5

from . import arms as A
from . import filters as F
from . import readings as X
from . import report as T
from . import run_v536 as V
from . import scores as C
from . import streams as S
from . import unused as U

STUDY, ASKED = {*range(36000, 36300), *range(4800, 4840)}, []            # written out: not what streams.py says
TRUE_RNG = np.random.default_rng


def watched(key=None):
    """numpy's generator without the study's numbers in the place of a seed (4800 and more may be anything elsewhere, so only whole keys and seeds are looked at)."""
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
SMALL = F5.Settings(stay=512, jump=128, start=512, floor=32)
FLAT = F5.Settings()._replace(scales=(0.0,), stay=1024, start=1024, floor=1024)                         # constant regimes alone, for the exact comparisons
FLOOR, SEED = 0.04, 36900


def stream(cell: str, batches: int = 0):
    st = S.make(S.Unit(cell, SEED))
    return replace(S5.cut(st, batches), info=dict(S5.cut(st, batches).info, told=st.info["told"][:batches])) if batches else st


# ------------------------------------------------------------------------------------------------------------ streams
def t_streams():
    u = S.units(True)
    ok("the study is 24 streams in each of four cells and 4 redraws", len(u) == 100 and [sum(v.cell == c for v in u) for c in ("R4", "R20", "V4", "C4", "PLANT")] == [24] * 4 + [4] and {v.seed for v in u if v.cell != "C4" and v.cell != "PLANT"} == {*range(36000, 36024)}
       and {v.seed for v in u if v.cell == "C4"} == {*range(36200, 36224)} and {(v.seed, v.split) for v in u if v.cell == "PLANT"} == {(k, k) for k in range(4800, 4804)})
    ok("no stream of the study is built by a check, nor by anybody but the study", all(refused(lambda: S.make(S.Unit("R4", 36000), r)) for r in (True, False)) and all(refused(lambda: S.plant(S.Unit("PLANT", 4800, 4800), r)) for r in (True, False))
       and refused(lambda: S.guard(False, 36299), "alone") and refused(lambda: S.guard(True, 4839), "checks") and refused(lambda: S.make(S.Unit("R4", 35900)), "not a stream"))
    a, b, v, c = (stream(k) for k in ("R4", "R20", "V4", "C4"))
    ok("R4 and V4 have the first four rows of R20, the same thetas and responses without noise", a.X.shape == (150, 4, 8) and b.X.shape == (150, 20, 8) and near(a.X, b.X[:, :4]) and near(a.theta, b.theta) and near(a.Y, b.Y[:, :4]) and near(v.X, a.X) and near(v.info["clean"], a.info["clean"]))
    ratio = (v.Y - v.info["clean"]) / (a.Y - a.info["clean"])
    level = np.repeat(a.order, 10)
    by = [np.unique(ratio[level == k].round(6)) for k in range(5)]
    ok("V4: noise three times as large in two levels, in all their visits, and equal in the others", all(len(x) == 1 for x in by) and sorted(float(x[0]) for x in by) == [1.0, 1.0, 1.0, 3.0, 3.0])
    ok("5 levels x 3 visits x 10 batches", near(np.bincount(a.order), [3] * 5) and a.theta.shape == (150, 5) and c.theta.shape == (150, 1) and c.X.shape == (150, 4, 8) and all(len(np.unique(a.theta[i:i + 10], axis=0)) == 1 for i in range(0, 150, 10)))
    x = TRUE_RNG(5).random((40000, 8))
    want = [float((a.info["truth"].delta(x, th) ** 2).mean()) for th in a.theta[::10]]
    ok("`told` is the mean square of noise and simulator's error, regime by regime", near(a.info["told"][::10], np.array(want) + 0.04, 0.006) and near(v.info["told"][::10], np.array(want) + np.where(np.array([float(by[k][0]) for k in a.order]) > 2, 0.36, 0.04), 0.006)
       and 0.8 < ((b.Y - b.fam.ysim(b.X.reshape(-1, 8), b.theta[:1]).reshape(1, 150, 20))[0][level == a.order[0]] ** 2).mean() / a.info["told"][0] < 1.25)
    ok("s2 of a stream is the noise rule's", near(a.s2, [MS.noise_rule(a.fam, x, y, 0.2) for x, y in zip(a.X, a.Y)]))


def t_unused():
    with tempfile.TemporaryDirectory() as d:
        def look(name, text):
            f = Path(d, name)
            f.parent.mkdir(parents=True, exist_ok=True)
            f.write_text(text)
            r = U.used(d)
            f.unlink()
            return len(r["used"]), len(r["named"])
        ok("the search finds seeds and redraws in names, records and code, and names notes", look("a_36007.json", "{}") == (1, 0) and look("x.json", '{"seed": 36299}') == (1, 0) and look("x.py", "seed = 36949") == (1, 0) and look("m/manifest.json", '["PLANT", 4839, 4839]') == (1, 0)
           and look("x.py", "split=4800") == (1, 0) and look("x.md", "seeds 36100") == (0, 1))
        ok("... and nothing else", look("x.py", "seed = 36300") == (0, 0) and look("x.py", "seed = 4840") == (0, 0) and look("x.json", '{"seed": 35900}') == (0, 0) and look("x.py", '"SPLITS", 9), (F, "POINTS", 4801') == (0, 0) and look("tools/recall_noise/x.py", "seed = 36000") == (0, 0))


# ------------------------------------------------------------------------------------------------------------ the filter
def t_same():
    for cell, told in (("R4", False), ("R20", False), ("V4", True), ("C4", False)):
        st = stream(cell, 34)
        for p in A.PRIORS:
            o, r = A33.one(A.told(st) if told else st, p, F5.Settings(), 1), A.one(st, p, "told" if told else "rule", F5.Settings(), 1)
            ok(f"{cell}, `{p}`: `{'told' if told else 'rule'}` gives v5.35's numbers, also after a stored regime", near(o.mean, r.mean, 1e-10) and near(o.lz, r.lz, 1e-10) and near(o.hazard, r.hazard) and near(o.now.sum(1), r.now.sum(1)) and o.changes == r.changes and [c[:3] for c in o.closures] == [c[:3] for c in r.closures] and len(r.closures) > 0)


def cut_gamma(a: float, b: float, floor: float = FLOOR):
    """density of the precision: Gamma(a, rate b) cut to 1 / s^2 <= 1 / floor"""
    whole = Gamma.cdf(1 / floor, a, scale=1 / b)
    return lambda lam: Gamma.pdf(lam, a, scale=1 / b) / whole


def t_density():
    law = F.Learned(SimpleNamespace(s2=np.ones(1), rows=4), FLOOR)
    for a, b, n, s in ((1.0, 0.04, 4, 0.3), (5.0, 0.6, 20, 1.1), (2.5, 0.2, 40, 9.0), (5.0, 0.21, 20, 0.5)):
        pdf = cut_gamma(a, b)
        f = lambda lam: float(pdf(lam)) * math.exp(0.5 * n * math.log(lam / (2 * math.pi)) - 0.5 * s * lam)
        top = min((a + n / 2) / (b + s / 2), 24.9)
        want = quad(f, 0, top, epsabs=0, epsrel=1e-10)[0] + quad(f, top, 25.0, epsabs=0, epsrel=1e-10)[0]
        ok(f"the batch density with a = {a}, b = {b}, {n} rows is the integral over s^2 >= 0.04", abs(math.exp(law.log(a, b, n, s)) / want - 1) < 1e-7)
    ok("batch after batch is all rows at once", near(law.log(1.0, 0.04, 4, 0.3) + law.log(3.0, 0.19, 4, 0.5), law.log(1.0, 0.04, 8, 0.8)))
    a, x = np.array([3.0, 40.0, 150.0, 700.0]), np.array([2.0, 9.0, 25.0, 60.0])
    want = [math.log(quad(lambda v: math.exp((k - 1) * math.log(v / y) - (v - y)), 0, y, epsabs=0, epsrel=1e-11, points=[y * 0.9], limit=400)[0]) + (k - 1) * math.log(y) - y - gammaln(k) for k, y in zip(a, x)]
    ok("log P(a, x) where P is no number any more", gammainc(700.0, 60.0) == 0.0 and near(F.log_lower(a, x), want, 1e-6))
    pa, pb = law.passed(np.array([11.0, 2.0]), np.array([1.7, 0.3]))
    ok("a change keeps the centre and at most KEEP = 5; a law that knows less stays", near(pa, [5.0, 2.0]) and near(pb, [1.7 * 5 / 11, 0.3]))
    w = SimpleNamespace(s2=np.full(2, 0.05), rows=4, gen=lambda t, k: TRUE_RNG(k))
    q = F.Learned(w, FLOOR).after(0, np.ones(1), None, np.array([5.0]), np.array([0.3]))
    want = [1 / Gamma.ppf((1 - v) * Gamma.cdf(25, 5.0, scale=1 / 0.3), 5.0, scale=1 / 0.3) for v in F.LEVELS]
    q2 = F.Learned(w, FLOOR).after(0, np.ones(1), None, np.array([700.0]), np.array([2.4]))
    ok("the quantiles for the record are those of the cut law, and at the floor where the rows say less than the floor", (np.abs(np.log(q / want)) < 0.12).all() and (q2 >= FLOOR).all() and q2[2] < 1.01 * FLOOR)


def brute(st, h: float, keep: float = 5.0, m: int = 400, q: int = 500) -> np.ndarray:
    """[batches: log evidence of batches 0 .. t, E theta, P(birth at t)] of `learned` with `reset` and constant regimes: every sequence of births, with theta and b at birth on grids.  The density of the
    rows is the one that t_density holds against quadrature, written again."""
    T, n = st.Y.shape
    th, lb = (np.arange(m) + 0.5) * 3 / m, np.linspace(math.log(FLOOR), math.log(400.0), q)
    sse = np.array([((st.Y[t][None] - st.fam.ysim(st.X[t], th[:, None])) ** 2).sum(1) for t in range(T)])
    Z = lambda a, b: gammaln(a) + np.log(gammainc(a, b / FLOOR)) - a * np.log(b)

    def joint(mass, a, b, t):                             # [b at birth, theta], with the rows of b .. t
        N, S = n * (t - b + 1), sse[b:t + 1].sum(0)[None]
        B = np.exp(lb)[:, None]
        return mass[:, None] / m * np.exp(Z(a + N / 2, B + S / 2) - Z(a, B) - N / 2 * math.log(2 * math.pi)), a + N / 2, B + S / 2

    def rebinned(j, b):                                   # masses at values b, shared between their two neighbours on the grid
        at = np.clip((np.log(b) - lb[0]) / (lb[1] - lb[0]), 0, q - 1.000001)
        i, f = at.astype(int), at - at.astype(int)
        return np.bincount(i.ravel(), (j * (1 - f)).ravel(), q) + np.bincount(i.ravel() + 1, (j * f).ravel(), q)
    H, out = [(0.0, np.eye(q)[0], 1.0, 0)], []                                                      # (log weight, masses of b at birth, a at birth, birth); the first b is 0.04
    for t in range(T):
        if t:
            new = []
            for lw, mass, a, b in H:
                j, a2, b2 = joint(mass, a, b, t - 1)
                phi = min(1.0, keep / a2)
                new.append((lw + math.log(h * j.sum()), rebinned(j / j.sum(), phi * b2), phi * a2, t))
            H = [(lw + math.log(1 - h), mass, a, b) for lw, mass, a, b in H] + new
        J = [joint(mass, a, b, t)[0] for _, mass, a, b in H]
        lw = np.array([x[0] + math.log(j.sum()) for x, j in zip(H, J)])
        z = np.logaddexp.reduce(lw)
        p = np.exp(lw - z)
        out.append((z, sum(v * float(j.sum(0) @ th) / j.sum() for v, j in zip(p, J)), sum(v for v, x in zip(p, H) if x[3] == t)))
    return np.array(out)


def t_brute():
    st = stream("C4")
    own = slice(7, 13)
    st = replace(st, X=st.X[own], Y=st.Y[own], theta=st.theta[own], s2=st.s2[own], order=st.order[:2])
    want, runs = brute(st, 0.15), 30
    R = [F.run(F.Several(st, FLAT._replace(hazard=0.15, stay=4096, start=4096, floor=4096), r), "reset", "learned", FLOOR) for r in range(runs)]
    got = np.array([np.stack([np.cumsum(r.lz), r.mean[:, 0], r.now.sum(1)], 1) for r in R])
    print("     exact, mean of the runs, sd of one run\n" + "\n".join(f"     {a} {b} {c}" for a, b, c in zip(want.round(4), got.mean(0).round(4), got.std(0).round(4))))
    ok("`learned` is the brute-force integral: evidence, theta, P(birth), over a true change", want[3, 2] > 0.9 and (np.abs(got.mean(0) - want) < 5 * got.std(0) / runs ** 0.5 + 1e-3).all() and (got.std(0) < 0.05).all())
    own = slice(0, 9)                                    # one regime of ten batches: resampling leaves few thetas, so the Metropolis step works
    s9 = stream("C4")
    s9 = replace(s9, X=s9.X[own], Y=s9.Y[own], theta=s9.theta[own], s2=s9.s2[own], order=s9.order[:1])
    a, moved, count = FLAT._replace(hazard=0.01), F.Several.proposed, []
    F.Several.proposed = lambda self, *v: count.append(1) or moved(self, *v)
    try:
        L = [F.run(F.Several(s9, a, r), "reset", "learned", FLOOR) for r in range(60)]
    finally:
        F.Several.proposed = moved
    exact, G = brute(s9, 0.01, m=1500, q=120), np.array([np.stack([np.cumsum(r.lz), r.mean[:, 0]], 1) for r in L])
    print("     long regime, last batch: exact", exact[-1].round(4), "runs", G.mean(0)[-1].round(4), "sd", G.std(0)[-1].round(4), "Metropolis steps", len(count))
    ok("a regime of nine batches with Metropolis steps: evidence and theta", len(count) > 60 and (np.abs(G.mean(0) - exact[:, :2]) < 5 * G.std(0) / 60 ** 0.5 + 1e-3).all())
    base = F.Learned.start

    def other(self, t, w, a, b):
        base(self, t, w, a, b)
        self.world.s2[t] *= 2.0
    F.Learned.start = other
    try:
        G = np.array([np.cumsum(F.run(F.Several(st, FLAT._replace(hazard=0.15, stay=4096, start=4096, floor=4096), r), "reset", "learned", FLOOR).lz) for r in range(runs)])
    finally:
        F.Learned.start = base
    ok("another plug for the proposals: the same evidence", (np.abs(G.mean(0) - want[:, 0]) < 5 * G.std(0) / runs ** 0.5 + 1e-3).all())
    wide = replace(st, fam=st.fam)
    r, s = (F.run(F.Several(wide, F5.Settings(hazard=0.15, blind=False), k), "reset", "learned", FLOOR) for k in (0, 1))
    ok("with moving regimes too two runs agree", abs(r.lz.sum() - s.lz.sum()) < 0.3 and near(r.mean, s.mean, 0.1))


def drawn(st, batches: int, h: float, rows: int, r) -> tuple:
    """(a stream with one parameter from `learned`'s own model, births, true variances)"""
    x, y, th, s2, born, a, b = r.random((batches, rows, 8)), np.zeros((batches, rows)), np.zeros((batches, 1)), np.zeros(batches), np.zeros(batches, bool), 1.0, FLOOR
    for t in range(batches):
        if t == 0 or r.random() < h:
            v, born[t] = r.uniform(0, 3, 1), t > 0
            phi = min(1.0, 5.0 / a)
            a, b = phi * a, phi * b
            var = 1 / Gamma.ppf(r.random() * Gamma.cdf(1 / FLOOR, a, scale=1 / b), a, scale=1 / b)
        e = math.sqrt(var) * r.standard_normal(rows)
        th[t], s2[t], y[t], a, b = v, var, st.fam.ysim(x[t], v[None])[0] + e, a + rows / 2, b + e @ e / 2
    return replace(st, X=x, Y=y, theta=th, s2=S5.noise(st.fam, x, y)), born, s2


def t_ancestors():
    """The particles lie regime by regime, and so would ancestors that are not shuffled: then a place for theta (they come in order too) would go with one regime's variance.  The shape a tells the regimes apart."""
    seen, passed = [], F.Learned.passed

    def passing(self, a, b):
        p = np.unique(a, return_counts=True)[1] / len(a)
        seen.append((float((a[1:] != a[:-1]).sum()), (len(a) - 1) * (1 - float((p ** 2).sum()))))
        return passed(self, a, b)
    F.Learned.passed = passing
    try:
        A.one(stream("C4", 34), "theta", "learned", F5.Settings(), 1)
    finally:
        F.Learned.passed = passed
    got, want = np.sum(seen, 0)
    ok(f"new particles take their ancestors in random order: neighbours from different regimes {got:.0f} times, {want:.0f} by chance", len(seen) > 33 and want > 500 and 0.85 < got / want < 1.15)


def t_calibrated():
    st, P, B, H = stream("C4"), dict(learned=[], rule=[]), [], []
    for i in range(200):
        s, b, s2 = drawn(st, 20, 0.1, 4, np.random.default_rng([536, 1, i]))
        B.append(b[1:])
        for q in P:
            r = F.run(F.Several(s, FLAT._replace(hazard=0.1), i), "reset", q, FLOOR)
            P[q].append(r.now.sum(1)[1:])
            H += [(r.noise[:, 0] < s2) & (s2 < r.noise[:, 2])] if q == "learned" else []
    b = np.concatenate(B)
    z = {q: float((np.concatenate(p) - b).sum() / np.sqrt((np.concatenate(p) * (1 - np.concatenate(p))).sum())) for q, p in P.items()}
    print(f"     true births {b.sum()}; sum of P(birth) minus them, in its sd: {z}; the 90 % interval has the variance in {np.mean(H):.3f} of the batches")
    ok("on streams from its own model `learned` declares as many births as there are, and its 90 % interval holds", abs(z["learned"]) < 3.5 and 0.87 < np.mean(H) < 0.93)
    ok("... which `rule` does not", z["rule"] > 6)


def t_running():
    w = SimpleNamespace(s2=np.full(4, 9.0), rows=4)
    r = F.Running(w, FLOOR)
    r.start(0, None, None, None)
    a = w.s2[0]
    r.after(0, np.array([0.25, 0.75]), np.array([1.0, 2.0]), None, None)
    r.start(1, None, None, None)
    ok("`running`: the known noise worth 2 rows, then the mean SSE of the particles", near(a, 0.04) and near(w.s2[1], (0.08 + 1.75) / 6) and near(1 / r.v[1], w.s2[1]))
    r.after(1, np.ones(1), np.zeros(1), None, None)
    r.n = 1e9
    r.start(2, None, None, None)
    ok("... never below the known noise", near(w.s2[2], 0.04))
    st, y = stream("R20", 14), None
    y = st.Y.copy()
    y[9] += TRUE_RNG(3).normal(size=20)
    r, q = (F.run(F.Several(v, SMALL, 0), "theta", "running", FLOOR) for v in (st, replace(st, Y=y)))
    ok("... a batch does not set its own s^2, but the next one's", near(r.noise[:10], q.noise[:10]) and abs(r.noise[10, 1] - q.noise[10, 1]) > 1e-4)


def t_arms():
    st = stream("V4", 14)
    other = replace(st, info=dict(st.info, told=st.info["told"] * 3), theta=st.theta + 0.1)
    for q in A.NOISES:
        a, b = (A.one(v, "mix", q, SMALL, 0) for v in (st, other))
        ok(f"`{q}`: {'the told numbers reach it' if q == 'told' else 'the truth changes nothing'}", near(a.mean, b.mean) == (q != "told"))
    before = st.s2.copy()
    r = A.several(st, S.Unit("V4", SEED), SMALL, dict(stay=600), dict(V4=("rule", "learned")))
    ok("twelve arms, two ordinary runs each, large runs of the named laws, and the stream is left as it was", list(r["runs"]) == [f"{p} {q}" for q in ("rule", "learned", "running", "told") for p in ("reset", "theta", "mix")] and all(len(v) == 2 for v in r["runs"].values())
       and list(r["large"]) == [f"{p} {q}" for q in ("rule", "learned") for p in ("reset", "theta", "mix")] and near(st.s2, before) and near(r["told"], st.info["told"]) and near(r["rule"], st.s2))
    x = A.one(st, "theta", "learned", SMALL, 1)
    ok("a record's run is that arm with that repetition", near(r["runs"]["theta learned"][1]["theta"], x.mean) and not near(r["runs"]["theta learned"][0]["theta"], x.mean) and near(r["runs"]["theta learned"][1]["change"], x.now.sum(1)) and near(r["large"]["mix rule"][1]["theta"], A.one(st, "mix", "rule", SMALL._replace(stay=600), 3).mean))
    ok("the large runs of the study: `rule`, `learned` and `running` at 4 and 20 rows", A.MANY == dict.fromkeys(("R4", "R20"), ("rule", "learned", "running")))
    ok("the law of the variance after a batch: three rising quantiles; one number for a given law", (np.diff(x.noise, axis=1) > 0).all() and near(A.one(st, "reset", "told", SMALL, 0).noise, np.repeat(st.info["told"][:, None], 3, 1)))


def t_plant():
    u = S.Unit("PLANT", *S.OLD[0])
    emu, sets, freeze = V22.loaded({}, ["A"])
    v = S4.seen(S.plant(u))
    o = A.O.Ours(v, emu, freeze)
    like, key = A.Seen(o.sh, "A", None), A.PF.key(v.part, v.seed, v.split, v.repetition)
    w, x = F.Plant(like, 24, key, A.Few()), np.linspace(0.1, 2.9, 7)[:, None]
    direct = [sum(1.0 * ((o.sh.xy[s][1][None] - like.pf.curves(o.sh.xy[s][0], like.own(x))) ** 2).sum(1) for s in range(3, 6))]
    ok("the plant's SSE without any s^2", near(w.sse(3, 5, x, np.ones(24)), direct[0], 1e-6) and w.rows == 4)
    before = list(o.sh.s2["A"])
    r = F.run(w, "theta", "learned", float(o.sh.lik.s2f))
    ok("the filter leaves the shared numbers of the plant as they were", before == list(o.sh.s2["A"]) and np.isfinite(r.mean).all())

    class Same(F2.One):                                  # v5.32's world with this study's number of tries
        def sample(self, t, more):
            return super().sample(t, F.tries(self.a, t) - self.a.jump if t else 0)
    a, b = F2.run(Same(like, 24, key, A.Few()), "reset"), F.run(F.Plant(like, 24, key, A.Few()), "reset", "rule", float(o.sh.lik.s2f))
    ok("`reset` with `rule` gives v5.32's numbers", near(a.mean, b.mean, 1e-10) and near(a.lz, b.lz, 1e-10))
    p = A.plant(S.plant(u), u, "A", emu, sets, freeze, batches=16)
    ok("a record of the plant: nine arms, one run each, minutes, nothing told", list(p["runs"]) == [f"{p} {q}" for q in ("rule", "learned", "running") for p in ("reset", "theta", "mix")] and all(len(v) == 1 for v in p["runs"].values()) and np.array(p["truth"]).min() > 3.5 and p["width"] > 5 and "told" not in p and near(p["floor"], o.sh.lik.s2f)
       and near(p["runs"]["theta learned"][0]["theta"], np.asarray(like.minutes(F.run(F.Plant(like, 16, key, A.Few()), "theta", "learned", p["floor"]).mean)), 1e-9))


# ------------------------------------------------------------------------------------------------------------ scores, readings, report
def t_scores():
    seg = [(0, 3, 0), (3, 3, 1), (6, 3, 0)]
    told = np.array([1.0] * 3 + [2.0] * 3 + [1.0] * 3)
    run = lambda q, p, n: dict(noise=q, change=p, recorded=n)
    q = np.array([[0.5 * v, v * f, 1.5 * v] for v, f in zip(told, [9, 9, 9, 2, 2, 1, 2, 2, 1])])
    q[4] = [3.0, 4.0, 5.0]
    r = C.variance([run(q.tolist(), None, 0)], told, seg)
    ok("the variance's law: early and late batches, without the opening regime", near(r["early"], [2.0, 0.75]) and near(r["late"], [1.0, 1.0]))
    c = C.change([run(None, [1, 0, .2, .8, .3, 0, .6, .5, .1], 4), run(None, [1, 0, .2, .8, .3, 0, .6, .5, .1], 6)], seg)
    ok("P(birth) at a change, one batch later, elsewhere; recorded changes", near([c[k] for k in ("true", "after", "elsewhere", "recorded")], [0.7, 0.4, 0.075, 5.0]))


def t_readings():
    g = X.ratio([1.0, 2.0, 3.0], [2.0, 2.0, 4.0])
    v = np.log([0.5, 1.0, 0.75])
    ok("a ratio is a geometric mean with Student's interval", near(g["ratio"], math.exp(v.mean())) and near(g["high"], math.exp(v.mean() + 4.302652729911275 * v.std(ddof=1) / 3 ** 0.5)) and g["below"] == 2)
    lo, mid, hi = ([dict(low=a, high=b)] for a, b in ((0.7, 0.9), (0.9, 1.08), (1.02, 1.3)))
    ok("words", [X.word(k[0]) for k in (lo, mid, hi)] == ["BETTER", "UNDECIDED", "WORSE"] and X.word(X.ratio([1.0], [1.0])) == "no reading")
    ok("large runs must say the same", X.judged(lo[0], lo[0]) == "BETTER" and X.judged(lo[0], mid[0]) == "WITHHELD" and X.judged(hi[0]) == "WORSE")
    ok("a 10 % loss is excluded by both kinds of runs", X.within(mid[0]) and X.within(mid[0], lo[0]) and X.within(mid[0], hi[0]) is False and X.within(dict(low=0.9, high=1.101)) is False and X.within(X.ratio([1.0], [1.0])) is None)
    ok("... whatever the words are: ordinary [0.81, 0.99] and large [0.95, 1.04] pass", X.within(dict(low=0.81, high=0.99), dict(low=0.95, high=1.04)) is True and X.judged(dict(low=0.81, high=0.99), dict(low=0.95, high=1.04)) == "WITHHELD" and X.within(dict(low=1.01, high=1.09)) is True)
    ok("three priors, one word", X.together(["BETTER"] * 3) == "BETTER" and X.together(["BETTER", "BETTER", "UNDECIDED"]) == "UNDECIDED" and X.together(["BETTER", "WITHHELD", "WORSE"]) == "WITHHELD" and X.together(["WORSE"] * 3) == "WORSE")
    ok("a claim ends at the first cell that fails", X.chain(dict(a="BETTER", b="UNDECIDED", c="BETTER"), "abc") == (["a"], "b") and X.chain(dict(a="BETTER"), "a") == (["a"], None))

    def say(**k):
        d = dict(gain={(q, c): "BETTER" for q in X.NEW for c in X.FEW}, share=dict(learned="BETTER", running="UNDECIDED", told="BETTER"), borrow={(q, l, c): "BETTER" for q in X.NEW for l in X.LAWS for c in S.CELLS}, safe={(q, p): True for q in X.NEW for p in A.PRIORS}, plenty={(q, p): "UNDECIDED" for q in X.NEW for p in A.PRIORS}, harm=dict(learned=[], running=[]),
                 dumb=dict(learned=[], running=[]), rival={(p, c): "UNDECIDED" for c in S.CELLS for p in A.PRIORS}, bare=dict(learned=("V4", "C4"), running=("V4", "C4")))
        for key, more in k.items():
            d[key] = {**d[key], **more}
        return X.answers(**d)
    a = say()
    ask = lambda a, k: next(v for q, v in a.items() if q.startswith(k))
    ok("everything well: the claims, the marks of ordinary runs, and the simpler law", ask(a, "Q1 `learned`")[0] == "YES in R4, V4*, C4*" and ask(a, "Q1 `running`")[0] == "YES in R4, V4*, C4*" and ask(a, "Q2 `learned`")[0] == "LOSS ABOVE 10 % EXCLUDED"
       and ask(a, "Q3 `learned`")[0].startswith("YES") and ask(a, "Q3 `running`")[0].startswith("NOT SHOWN") and ask(a, "HARM `learned`")[0] == "HARM NOT SHOWN" and ask(a, "Fixed rule")[0] == "`running`")
    rule, cell = (lambda **k: ask(say(**k), "Fixed rule")), lambda c, w="BETTER": {(p, c): w for p in A.PRIORS}
    ok("`learned` is recommended where it beats `running` with all three priors in R4 or V4 and loses with none", all(rule(rival=cell(c))[0] == "`learned`" for c in ("R4", "V4")) and all(rule(rival=cell(c))[0] == "`running`" for c in ("C4", "R20"))
       and rule(rival={**cell("V4"), ("mix", "V4"): "UNDECIDED"})[0] == "`running`" and rule(rival=cell("R4", "WORSE"))[0] == "`running`")
    k = rule(rival={**cell("V4"), ("mix", "C4"): "WORSE", ("reset", "R4"): "WORSE"})
    ok("better in one cell and worse for a single prior in another is a conflict: none, and both are listed", k[0] == "NONE" and k[1].startswith("CONFLICT") and "all three priors in V4" in k[1] and "WORSE for `reset` R4, `mix` C4" in k[1] or print(k))
    ok("the conflict matters only if both are eligible", rule(rival={**cell("V4"), ("mix", "C4"): "WORSE"}, gain={("running", "R4"): "UNDECIDED"})[0] == "`learned`")
    ok("Q1 in R4 and the bound of Q2 decide, for both laws alike", all(rule(**{key: {at(q): v}})[0] == f"`{r}`" for q, r in (X.NEW, X.NEW[::-1]) for key, at, v in (("gain", lambda q: (q, "R4"), "UNDECIDED"), ("gain", lambda q: (q, "R4"), "WITHHELD"), ("safe", lambda q: (q, "mix"), False), ("safe", lambda q: (q, "mix"), None)))
       and rule(gain={(q, "R4"): "UNDECIDED" for q in X.NEW})[0] == "NONE" and rule(gain={("learned", "V4"): "WORSE"}, rival=cell("R4"))[0] == "`learned`")
    for q in X.NEW:
        v = say(plenty={(q, "theta"): "WORSE", (q, "reset"): "WITHHELD", (q, "mix"): "BETTER"}, harm={q: ["x", "y", "z"]}, rival=cell("R4", "BETTER" if q == "learned" else "UNDECIDED"))
        ok(f"`{q}`: a shown loss within 10 % is no veto, and is named with the number of harm places", ask(v, f"Q2 `{q}`")[0] == "LOSS ABOVE 10 % EXCLUDED" and "`theta` WORSE although within the bound" in ask(v, f"Q2 `{q}`")[1] and "`reset` WITHHELD, " in ask(v, f"Q2 `{q}`")[1] and "`mix` BETTER" in ask(v, f"Q2 `{q}`")[1]
           and ask(v, "Fixed rule")[0] == f"`{q}`" and "WORSE than `rule` for `theta`, within 10 %" in ask(v, "Fixed rule")[1] and "3 HARM places, of 80" in ask(v, "Fixed rule")[1])
    ok("one prior beyond the bound is enough, and is named", (lambda v: v[0] == "NOT EXCLUDED" and "`mix` UNDECIDED (bound not kept)" in v[1])(ask(say(safe={("learned", "mix"): False}), "Q2 `learned`")) and ask(say(safe={("learned", "mix"): None}), "Q2 `learned`")[0] == "no reading")
    ok("Q5 names the priors where they differ and promises nothing for all cells at once", (lambda v: "R4 UNDECIDED; " in v[0] and "C4* `reset` UNDECIDED, `theta` UNDECIDED, `mix` WORSE" in v[0] and "no simultaneous guarantee" in v[1])(ask(say(rival={("mix", "C4"): "WORSE"}), "Q5")))
    b = say(gain={("learned", "V4"): "WITHHELD"}, share=dict(told="UNDECIDED"), harm=dict(learned=["`theta` C4 RET against `rule`"]), dumb=dict(running=["`mix` R4 ALL against `rule`"]), borrow={("learned", "mix", "R4"): "UNDECIDED"})
    ok("what is withheld is said, and is no 'no harm'", ask(b, "Q1 `learned`")[0] == "YES in R4" and "Ends at V4" in ask(b, "Q1 `learned`")[1] and "nothing is said" in ask(b, "Q1 `learned`")[1] and ask(b, "Q3 `learned`")[0] == "NOT ASKED")
    ok("harm is listed place by place", ask(b, "HARM `learned`") == ("HARM at the places listed", "`theta` C4 RET against `rule`.") and ask(b, "HARM `running`")[0] == "HARM NOT SHOWN where there is a word" and "`mix` R4 ALL" in ask(b, "HARM `running`")[1])
    ok("no word anywhere is no reading of harm", ask(say(dumb=dict(running=["x"] * 80)), "HARM `running`") == ("no reading", "Nothing is said about 80 places."))
    ok("borrowing under the new noise ends where it is not shown", ask(b, "Q4 `learned`: does `mix`")[0] == "YES in R20" and ask(b, "Q4 `learned`: does `theta`")[0].startswith("YES in R20, R4, C4*"))


ERR = dict(rule=1.0, learned=0.7, running=0.9, told=0.6)
BY = dict(reset=1.0, theta=0.8, mix=0.75)


def records(d, noisy: float = 1.0, cells: str = None) -> dict:
    """A folder with made-up records: the error of an arm is ERR x BY in every batch, `learned` with R20's large runs `noisy` times as large."""
    m = dict(study=V.VERSION, development=True, commit="c" * 40, key="k" * 64, plan=V.launch(dict(streams="3", **(dict(cells=cells) if cells else {})), False))
    V.write_json(f"{d}/manifest.json", m)
    seg = [[i * 4, 4, [0, 1, 0, 2, 1][i]] for i in range(5)]
    for name, (u, e) in V.jobs("ours", m["plan"]).items():
        r = TRUE_RNG([1, u.seed, len(u.cell)])
        told = [0.1, 0.2, 0.1, 0.1, 0.2]

        def run(arm, big):
            p, q = arm.split()
            size = 0.2 * ERR[q] * BY[p] * (noisy if big and q == "learned" and u.cell == "R20" else 1.0) * math.exp(0.01 * r.standard_normal())
            ch = [0.9 if t in (4, 8, 12, 16) else 0.05 for t in range(20)]
            return dict(theta=(np.full((20, 1), 1.0) + size).tolist(), noise=[[v * 0.5, v * (0.5 if q == "rule" else 1.0), v * 2] for v in np.repeat(told, 4).tolist()], change=ch, recorded=9 if q == "rule" else 4, evidence=0.0, closures=[], seconds=1.0, brier=0.1,
                        change_bins=[[0, 0, 0]] * 9 + [[4, 3.8, 3]], label=None)
        arms = lambda v: [A.name(p, q) for q in v for p in A.PRIORS]
        x = dict(unit=list(u), digest=f"{u.cell}{u.seed}", truth=np.ones((20, 1)).tolist(), segments=seg, rule=[0.04] * 20, runs={a: [run(a, False) for _ in range(1 if e else 2)] for a in arms(A.NOISES[:3] if e else A.NOISES)})
        x.update(dict(emulator=e, width=9.0) if e else dict(told=np.repeat(told, 4).tolist(), drawn=dict(levels=7, refused=2), large={a: [run(a, True) for _ in range(2)] for a in arms(A.MANY.get(u.cell, ()))}))
        V.write_json(f"{d}/{name}.json", dict(x, version=V.VERSION, name=name, manifest=m["key"], development=True, job_seconds=3600.0))
    return m


def t_report():
    with tempfile.TemporaryDirectory() as d:
        m = records(d)
        r = T.make(d, m, {"docs/notes/v536_spec.md": "x"})
        a, md, q = r["answers"], r["markdown"], r["comparisons"]
        ask = lambda k: next(v for n, v in a.items() if n.startswith(k))
        ok("the answers of made-up runs", ask("Q1 `learned`")[0] == "YES in R4, V4*, C4*" and ask("Q2 `running`")[0].startswith("LOSS ABOVE") and ask("Q3 `learned`")[0].startswith("YES") and ask("Q3 `running`")[0].startswith("LESS THAN HALF") and ask("Q4 `learned`: does `mix`")[0].startswith("YES in R20, R4, C4*")
           and ask("HARM `learned`")[0] == "HARM NOT SHOWN" and ask("Q5")[0].startswith("R4 BETTER; R20 BETTER; V4* BETTER; C4* BETTER") and ask("Fixed rule")[0] == "`learned`")
        ok("the ratios are ours over theirs, ordinary and large", abs(q["theta learned | theta rule | R4 | ALL"]["ordinary"]["ratio"] - 0.7) < 0.05 and abs(q["mix learned | reset learned | R4 | RET"]["large"]["ratio"] - 0.75) < 0.05 and abs(q["mix running | mix rule | R4 | ALL"]["large"]["ratio"] - 0.9) < 0.05 and q["mix running | mix rule | V4 | ALL"]["large"] is None and abs(r["halfway"]["learned | theta | R4"]["ratio"] - 0.7 / 0.6 ** 0.5) < 0.04)
        ok("the noise and the changes are in the text", "| R4 | `theta rule` | 0.50 | 0.50 | 0.90 | 0.05 | 0.050 | 18 of 24 |" in md and "| R4 | `theta learned` | 1.00, 100 % | 1.00, 100 % |" in md)
        ok("the plant rows are there, exploratory, under both emulators", "EXPLORATORY, no word" in md and "| A | `theta learned` / `theta rule` |" in md and "| E | `mix running` / `mix rule` |" in md and set(r["plant"]) == {"A", "E 52100"} and "PLANT" not in " ".join(a))
        part = md[md.index("## The old plant rows"):md.index("## The streams")]
        ok("... as ratios without intervals, and they cannot test the floor", "[" not in part and "cannot test the floor" in part and "without intervals" in part)
        ok("the shares have no cutoff, and the benchmark is named", "told gains nothing" not in md and "the shares are of the stronger one" in md and "| cell | prior | `told` / `rule` |" in md and "| R4 | theta | 0." in md)
        ok("harm by chance is an expected count, over all places of a law", "about 2 would be called harm by chance on average, an expected count and no ceiling" in md and "under `rule` and `told` are in the tables without one" in md)
        two = T.pooled({"E 1": {"x": {"7": dict.fromkeys(C.THETA, 0.2)}}, "E 2": {"x": {"7": dict.fromkeys(C.THETA, 0.8)}}})
        ok("... several ensembles as a geometric mean", set(two) == {"E"} and abs(two["E"]["x"]["7"]["ALL"] - 0.4) < 1e-12)
        ok("development and changed files are named; the report is short", "DEVELOPMENT, no result" in md and "Changed since the launch" in md and md.index("## The answers") < 700 and len(md.split("\n")) < 240)
        man, f = V.read_json(f"{d}/manifest.json"), Path(d) / "ours_R4_36901.json"
        old = f.read_text()
        for new, words in ((old.replace("R436901", "R436900"), "same stream"), (old.replace(man["key"], "0" * 64), "not that job"), (old.replace('"theta told"', '"theta told!"'), "not the runs")):
            f.write_text(new)
            ok(f"refused: {words}", refused(lambda: T.gather(Path(d), man), words))
        x = json.loads(old)
        x["runs"]["theta rule"][0]["theta"][3][0] = None
        f.write_text(json.dumps(x))
        ok("an estimate that is no number is refused", refused(lambda: T.gather(Path(d), man), "not a number"))
    with tempfile.TemporaryDirectory() as d:
        r = T.make(d, records(d, noisy=1.8), {})
        a = r["answers"]
        ok("ordinary and large runs that disagree: the word is withheld", r["comparisons"]["theta learned | theta rule | R20 | ALL"]["word"] == "WITHHELD" and "`theta` WITHHELD (bound not kept)" in next(v for k, v in a.items() if k.startswith("Q2 `learned`"))[1])
        ok("large runs beyond the bound at 20 rows: the loss is not excluded, and the law is not recommended", next(v for k, v in a.items() if k.startswith("Q2 `learned`"))[0] == "NOT EXCLUDED" and next(v for k, v in a.items() if k.startswith("Fixed"))[0] == "`running`")
    with tempfile.TemporaryDirectory() as d:
        r = T.make(d, records(d, cells="R4,PLANT"), {})
        ok("without all cells there are numbers and no answer", r["answers"] == {} and "not every cell" in r["markdown"] and "### R4" in r["markdown"])


def launcher(out, dev: str) -> subprocess.CompletedProcess:
    env = dict(os.environ, BRPC_V536_DEV=dev, BRPC_V536_OUT=str(out), BRPC_V536_WORKERS="1", PATH=f"{V.ROOT}/tools/mac/bin:{os.environ['PATH']}")
    return subprocess.run(["/bin/bash", str(V.ROOT / V.LAUNCHER)], env=env, capture_output=True, text=True, cwd=V.ROOT)


def t_launch():
    ok("the constants are the specification's", not refused(V.precheck))
    ok("the study is 104 jobs and the report, and takes no settings", (lambda p: len(V.jobs("ours", p)) == 104 and p["large"] == 1 and not p["batches"])(V.launch({}, True)) and refused(lambda: V.launch({"streams": "1"}, True), "specification"))
    ok("development may not write into a study's folder, the study not elsewhere", refused(lambda: V.check_launch(V.ROOT / "figs/recall/s35/x", False), "may not write") and refused(lambda: V.check_launch("/tmp/x", True), "writes to"))
    b = V.basis({"streams": "1"}, False)
    code = {*b["code"]}
    ok("the key has every file that makes a record, the plant's data and networks, and none that only reads records", all((V.ROOT / f).is_file() for f in (*V.RUNS, *V.SUMMARY, *V.USED)) and ("tools/recall_apart/filters.py" in V.USED or (V.ROOT / "tools/recall_apart").is_symlink())
       and {*V.RUNS, *V.USED} <= code and not {*V.SUMMARY} & code and b["source"] and b["data"] and {f.name for f in (V.ROOT / "tools/recall_noise").glob("*.py")} == {Path(f).name for f in (*V.RUNS, *V.SUMMARY)} | {"test_v536.py", "faults_v536.py"})
    text = (V.ROOT / V.LAUNCHER).read_text()
    ok("the launcher counts uncommitted files of every package that is used", {"tools/" + m.split(".")[1] for m in sys.modules if m.startswith("tools.recall_")} <= {*text.split()})
    with tempfile.TemporaryDirectory() as d:
        dev = "--streams 1 --cells C4,PLANT --emulators A --batches 12 --large 0"
        name = f"ours_C4_{SEED}"
        Path(d, f"{name}.json").mkdir()                  # the record cannot be written
        r = launcher(d, dev)
        log = Path(d, "s36_v536_run.log").read_text()
        ok("a failed job ends the launcher with 1, and there is no report", r.returncode == 1 and f"DONE {name} rc=1" in log and f"MISSING {name}" in log and not Path(d, "report.json").exists())
        Path(d, f"{name}.json").rmdir()
        r = launcher(d, dev)
        log = Path(d, "s36_v536_run.log").read_text()
        ok("the same command resumes: records, report, exit code 0", r.returncode == 0 and Path(d, "report.md").is_file() and log.count(f"DONE {name} rc=0") == 1 and Path(d, "ours_PLANT_1080_A.json").is_file() and "DEVELOPMENT, no result" in Path(d, "report.md").read_text())
        made = Path(d, f"{name}.json").stat().st_mtime_ns
        ok("... and again: nothing is made twice", launcher(d, dev).returncode == 0 and Path(d, f"{name}.json").stat().st_mtime_ns == made)
        ok("other settings are refused in the same folder", (lambda r: r.returncode == 1 and "other runs" in r.stderr)(launcher(d, dev.replace("12", "13"))))
        m = json.loads(Path(d, "manifest.json").read_text())
        m["code"]["tools/recall_noise/filters.py"] = "0" * 64
        Path(d, "manifest.json").write_text(json.dumps(m))
        r = subprocess.run([sys.executable, "-W", "ignore", "-m", "tools.recall_noise.run_v536", "run", name, "--out", d], capture_output=True, text=True, cwd=V.ROOT)          # as a job is started
        ok("changed code is refused by a job", r.returncode == 1 and "changed since the launch: code tools/recall_noise/filters.py;" in r.stderr)


TESTS = [t_streams, t_unused, t_same, t_density, t_brute, t_ancestors, t_calibrated, t_running, t_arms, t_plant, t_scores, t_readings, t_report, t_launch]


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
