"""python -m tools.recall_fast.test_fast: the fast functions against the finished ones, on small cases and on runs over the first batches of development streams, two of `mix learned` over all 150.  About 8 minutes."""
from __future__ import annotations

import functools
import sys
import tempfile
import time

import numpy as np
from scipy.special import ndtr

from tools.recall_multi import jump as J
from tools.recall_multi.model import Likelihood
from tools.recall_noise import filters as F
from tools.recall_prior import laws
from tools.recall_several import filters as F5
from tools.recall_share import arms as A40
from tools.recall_share import streams as S40
from tools.recall_switch import arms as A42
from tools.recall_switch import breakeven
from tools.recall_switch import streams as S42
from tools.recall_switch import switch as W

from . import filters as Q
from . import kernels as K
from . import screened

FLOOR, BATCHES, failed = A42.NOISE ** 2, 40, []


def ok(what: str, true) -> None:
    print("ok  " if true else "FAIL", what, flush=True)
    if not true:
        failed.append(what)


def clouds(r) -> list:
    """Narrow, wide, curved, two-humped, one point copied, and one in a corner of the box."""
    n, u = K.ATOMS, r.random((K.ATOMS, 1))
    v = [1.5 + 0.05 * r.standard_normal((n, 5)), 1.5 + 0.5 * r.standard_normal((n, 5)), np.concatenate([3 * u, 3 * u ** 2, u, 1 - u, u], 1), 0.7 + 1.5 * (u > 0.5) + 0.08 * r.standard_normal((n, 5)),
         np.full((n, 5), 1.234), 0.05 * r.random((n, 5))]
    return [np.clip(x, 0.0, 3.0)[r.integers(n, size=n)] for x in v]


def t_density() -> None:
    r = np.random.default_rng(1)
    C = clouds(r)
    x = np.concatenate([3 * r.random((3000, 5)), *[np.clip(c + s * r.standard_normal(c.shape), 0, 3) for c in C for s in (0.05, 0.15, 0.3)]])
    a, b = F5.cloud_density(x, C), K.cloud_density(x, C, 2.0)
    unit = 0.25 / F5.BOX ** 5                             # the uniform part of `mix`; the clouds have 1/2 together
    ok("the prior of `mix` differs by less than 1e-11 of its value, whichever cloud has the mass", (np.abs(a - b) * 0.5 / (unit + 0.5 * a)).max() < 1e-11)
    far = (a > 0) & (b == 0)
    ok("something is skipped, and what is skipped is below 1e-12 of the uniform part", far.any() and (a[far] * 0.5).max() < 1e-12 * unit)
    q = K.Q * F5.BOX
    c, peak = K.cut(5, 2.0), (q * np.sqrt(2 * np.pi) * (ndtr(F5.BOX / q) - 0.5)) ** -5.0
    ok("the cut keeps the promise of the module text in the worst case", abs(0.5 * peak * np.exp(-c * c / 2) / (1e-12 * unit) - 1) < 1e-9)
    e = K.cloud_density(x, C)
    ok("a remembered cloud is read-only", not any(c.flags.writeable for c in C))
    ok("nothing is skipped by default", (e[a > 1e-250] > 0).all() and np.abs(np.log(e[a > 1e-250] / a[a > 1e-250])).max() < 1e-9)


def t_proposals(st, family: str) -> None:
    like, r = Likelihood(st), np.random.default_rng(2)
    c, cov, w = J.explore(like, 7, r, 2048, 256)
    x = np.concatenate([3 * r.random((9000, 5)), c])
    p, f = (J.Student(c, cov, w), K.mixture) if family == "B" else (J.Profile(like, 7, c, w), K.profile)
    ok(f"{type(p).__name__}: the same log density", np.abs(p.log_density(x) - f(p, x)).max() < 1e-10)
    if family == "B":
        x[5] = 1e70
        ok("... also where the plain sum is too small, for a Mixture too", np.array_equal(p.log_density(x), Q.Mixture(c, cov, w).log_density(x)))


def t_noise() -> None:
    r = np.random.default_rng(3)
    a = r.choice([0.5, 1.0, 2.5, 3.0, 11.0, 41.0, 199.0, 250.0], 40000)
    x = a * r.choice([0.01, 0.9, 1.0, 1.1, 3.0, 30.0], len(a)) * r.uniform(0.9, 1.1, len(a))
    u, v = F.log_lower(a, x), K.log_lower(a, x)
    ok("log P(a, x): the same to 1e-12, or to 1e-7 of its value", (np.abs(u - v) <= np.maximum(1e-12, 1e-7 * np.abs(u))).all())
    ok("... and at x = inf", np.array_equal(K.log_lower([3.0, 2.5], np.inf), F.log_lower([3.0, 2.5], np.inf)))
    ok("... for shapes that broadcast", np.allclose(K.log_lower(np.array([3.0, 4.0]), 9.0), F.log_lower(np.array([3.0, 4.0]), 9.0), rtol=1e-12) and K.log_lower(3.0, 9.0).shape == ())


def t_simulator(st, name: str) -> None:
    X, th = st.X[:30].reshape(-1, st.X.shape[2]), np.concatenate([3 * np.random.default_rng(4).random((3000, 5)), np.zeros((1, 5))])
    a, b, c = st.fam.ysim(X, th), st.fam.ysim32(X, th), K.simulate(st.fam, X, th)
    ok(f"{name}: the simulator of torch is as near to float64 as the finished one", np.abs(c - a).max() < 1.5 * np.abs(b - a).max() < 1e-5 and abs((c - a).mean()) < 1e-7)


    class Other(type(st.fam)):
        def ysim32(self, X, TH):
            return np.zeros((len(TH), len(X)), np.float32)

    other = Other.__new__(Other)
    other.__dict__.update(vars(st.fam))
    ok("... and a subclass is asked itself", not K.simulate(other, X, th).any())


def t_proposal_leaves(st, family: str) -> None:
    a, b = A42.world(st, family, F5.Settings(), 0), Q.world(st, family, F5.Settings(), 0, exact=False)
    gap = 0.0
    for t in (0, 7, 33):
        v, u = a.sample(t, 0), b.sample(t, 0)
        i = np.isfinite(v.logv)
        gap = max(gap, np.abs((v.logv[i] - a.log(t, v.theta)[i]) - (u.logv[i] - b.log(t, u.theta)[i])).max())
    ok(f"exact=False: the proposal's likelihood leaves the weights whole ({gap:.0e})", gap < 1e-9)


def t_law(st) -> None:
    with breakeven.watching():
        try:
            Q.run(Q.world(st, "B"), "mix", "learned", FLOOR)
        except RuntimeError:
            return ok("a replaced law `learned` is refused", True)
    ok("a replaced law `learned` is refused", False)


def t_screened(S, u, st, folder: str) -> None:
    asked, real = [], S.identified
    S.identified = functools.wraps(real)(lambda *a: asked.append(1) or real(*a))         # with the name of its module, which the fingerprint follows
    try:
        screened.make(S, u, folder)
        ok("kept answers are not asked again", not asked)
        if hasattr(S, "KNOWN"):
            S.KNOWN["A", u.seed] = []                     # would refuse every theta for ever
            ok("v5.42's own look-up is not used", screened.make(S, u, folder).digest == st.digest)
            S.KNOWN.clear()
    finally:
        S.identified = real
    a, step = screened.fingerprint(S), screened.modules(S)
    S5 = next(m for m in step if m.__name__ == "tools.recall_several.streams")
    gap, S5.GAP = S5.GAP, 2 * S5.GAP
    b, S5.GAP = screened.fingerprint(S), gap
    ok("the fingerprint follows the screen's settings and covers the simulators' files", a != b and a == screened.fingerprint(S) and {"calib.recall.dim_screen", "tools.recall_multi.model", "tools.recall_range.streams", "tools.recall_share.simulator"} <= {m.__name__ for m in step})
    th = st.theta[0]
    ok("another process with the same theta is another question", screened.of_process(st.info["truth"], th) != screened.of_process(S40.Truth((1, 2, 3)), th))


def old(st, family: str, arm: str, size: W.Size, rep: int = 0, a: F5.Settings = F5.Settings()):
    if arm == "SW":
        return W.run(A42.place(st, family, size, rep), "hdp", "shared", size, FLOOR)
    if arm != "pool":
        return F.run(A42.world(st, family, a, rep), arm, "learned", FLOOR)
    with A40.pooling():
        return F.run(A42.world(st, family, F5.Settings(), rep), arm, "learned", FLOOR)


def new(st, family: str, arm: str, size: W.Size, rep: int = 0, exact: bool = False, a: F5.Settings = F5.Settings()):
    if arm == "SW":
        return Q.switching(Q.world(st, family, F5.Settings()._replace(start=size.start), rep, exact), "hdp", "shared", size, FLOOR)
    return Q.run(Q.world(st, family, a, rep, exact), arm, "learned", FLOOR)


def t_runs(st, family: str) -> None:
    kept = [vars(m).copy() for m in (F, W, laws, J, A40, F5)]
    for arm in ("mix", "reset", "pool", "SW"):
        size = A42.SIZE[family]["ordinary"]
        a, b = old(st, family, arm, size), new(st, family, arm, size, exact=True)
        ok(f"{st.name} {arm}: the estimates of the finished filter, to 1e-8 ({a.seconds:.1f} s, now {b.seconds:.1f} s)", np.abs(a.mean - b.mean).max() < 1e-8 and np.abs(a.lz - b.lz).max() < 1e-8)
    ok("no name of a finished module has changed", all(vars(m) == k for m, k in zip((F, W, laws, J, A40, F5), kept)))


def t_whole(st, family: str, a: F5.Settings, what: str) -> None:
    u, v = old(st, family, "mix", None, a=a), new(st, family, "mix", None, exact=True, a=a)
    ok(f"{st.name} mix, {what}all {len(st.X)} batches: to 1e-8 ({np.abs(u.mean - v.mean).max():.0e}; {u.seconds:.0f} s, now {v.seconds:.0f} s)", np.abs(u.mean - v.mean).max() < 1e-8 and np.abs(u.lz - v.lz).max() < 1e-8)


def main() -> None:
    import torch
    torch.set_num_threads(1)
    t0 = time.time()
    t_density(), t_noise()
    with tempfile.TemporaryDirectory() as folder:
        for S, cell, seed, family in ((S40, "S7", 40903, "B"), (S42, "A10", 44903, "A")):
            u = S.Unit(cell, seed)
            whole, t = S.make(u), time.process_time()
            screened.make(S, u, folder)
            t1 = time.process_time()
            st = screened.make(S, u, folder)
            ok(f"{u.name}: the same stream from the kept answers ({t1 - t:.1f} s, now {time.process_time() - t1:.1f} s)", st.digest == whole.digest and time.process_time() - t1 < 0.5 * (t1 - t))
            t_simulator(st, u.name)
            t_proposals(st, family)
            t_proposal_leaves(st, family)
            t_screened(S, u, st, folder)
            t_runs(S.cut(st, BATCHES), family)
            large = family == "B"
            t_whole(st, family, F5.Settings()._replace(**F5.LARGE) if large else F5.Settings(), "large, " * large)
            if large:
                t_law(st)
    print(f"{len(failed)} failed, {time.time() - t0:.0f} s")
    sys.exit(bool(failed))


if __name__ == "__main__":
    main()
