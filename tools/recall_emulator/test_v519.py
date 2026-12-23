"""Checks of v5.19, stage 1 (data.py, learners.py, choice.py, variance.py, frozen.py, report.py, run_v519.py, the launcher; specification
docs/notes/v519_spec.md).  Run from the repository root:

    python -m tools.recall_emulator.test_v519 [t_rows ...]

Artificial responses and development seeds (9200 and above) only: no check prints or keeps a score of a candidate on the simulator's responses, none looks
at the 400 held-out ones, and the process cannot open a file of physical rows.  calib/ is imported here (never by the runner) to compare the recipe,
the transforms and the box with the frozen ones.  BRPC_V519_SMOKE = the folder of a development launch adds t_smoke.
faults_v519.py injects faults into the code and expects these checks to fail."""
from __future__ import annotations

import io
import json
import math
import os
import shutil
import subprocess
import sys
import tempfile
import time
import warnings
from contextlib import redirect_stdout
from itertools import product
from pathlib import Path

import numpy as np

from . import choice as C
from . import data as D
from . import frozen as Z
from . import learners as L
from . import report as P
from . import run_v519 as RUN
from . import variance as V

DEV = 9200
LAUNCHER = RUN.ROOT / RUN.LAUNCHER
near = lambda a, b, tol=1e-9: bool(np.shape(a) == np.shape(b) and np.all(np.abs(np.asarray(a, float) - np.asarray(b, float)) <= tol))


def ok(what: str, cond, detail: str = "") -> None:
    print(("ok    " if cond else "FAIL  ") + what + (f"  [{detail}]" if detail and not cond else ""), flush=True)
    if not cond:
        raise SystemExit(1)


def refused(f, words: str) -> bool:
    try:
        with redirect_stdout(io.StringIO()):
            f()
    except SystemExit as e:
        return words in str(e)
    return False


def quiet(f, *a):
    with redirect_stdout(io.StringIO()) as s:
        f(*a)
    return s.getvalue()


class patched:
    """Attributes set for a while: patched((module, name, value), ...)."""

    def __init__(self, *items):
        self.items = items

    def __enter__(self):
        self.old = [(m, k, getattr(m, k)) for m, k, _ in self.items]
        for m, k, v in self.items:
            setattr(m, k, v)

    def __exit__(self, *_):
        for m, k, v in self.old:
            setattr(m, k, v)


def few(rows: D.Rows, per: int, seed: int = 0) -> D.Rows:
    """`per` rows of every theta level, those inside the box first."""
    g, box = np.random.default_rng([DEV, seed]), D.in_box(rows.X)
    pick = [i for v in D.LEVELS for i in sorted(np.flatnonzero(rows.theta == v), key=lambda i: (not box[i], g.random()))[:per]]
    return rows.take(np.array(sorted(pick)))


# ------------------------------------------------------------------------------------------------ rows and folds
def t_rows():
    from calib.recall import dim_real as R
    e, T, X_te = R.emulator(), D.training(DEV), R.emulator().test
    raw = np.load(D.ROOT / D.NPZ, allow_pickle=True)
    ok("training rows: 1,600, those of the frozen network's split in its order (inputs, theta and row numbers), held-out rows the other 400",
       len(T.y) == 1600 and near(T.X, raw["X"][T.id]) and near(T.theta, raw["theta"][T.id]) and near(D.held_out(DEV).X, X_te[0])
       and near(D.held_out(DEV).theta, X_te[2]) and sorted([*T.id, *D.held_out(DEV).id]) == list(range(2000)))
    A = D.training()                                     # the responses are read here, compared, not shown
    s = D.Scale.fit(A.y)
    ok("the common scale of the 1,600 rows is the frozen network's: c, mean and sd, and its values of y",
       near([s.c, s.mean, s.sd], [e.c, float(e.ys.mean_[0]), float(e.ys.scale_[0])], 1e-9) and near(s.of(A.y), e.y_s(A.y), 1e-6)
       and near(A.y, raw["y"][A.id]))
    ok("the physical box is the design range of the frozen code; 133 training rows are inside, the ends count",
       near(D.BOX_LO, R.DESIGN_LO) and near(D.BOX_HI, R.DESIGN_HI) and D.in_box(T.X).sum() == 133 and D.in_box([D.BOX_LO, D.BOX_HI]).all()
       and not any(D.in_box(b + s * d)[0] for b, s in ((D.BOX_LO, -1), (D.BOX_HI, 1)) for d in np.eye(5)[:, None]))

    class NoResponses(dict):
        def __enter__(self):
            return self

        def __exit__(self, *_):
            pass

        def __getitem__(self, k):
            if k == "y":
                raise SystemExit("the responses were read")
            return raw[k]
    with patched((np, "load", lambda *a, **k: NoResponses())):
        ok("artificial responses: those of the simulator are not even read; without a seed they are", not refused(lambda: D.training(DEV), "")
           and not refused(lambda: D.held_out(DEV), "") and refused(D.training, "the responses were read"))
    W, R_, M1, M2, Q = T.X[7]
    a, b = 1 / T.theta[7], min(2 / W, 16 * M1 / (17 * W), M2 / W)
    s_ = (a ** -8 + b ** -8) ** (-1 / 8)
    y = 14400 * (200 * s_ - 20 * (a - s_) - 50 * s_ / Q) - 4800 * (1 + M1 + M2) - 2 * (R_ + Q / 2)
    z = [(D.training(k).y[7] - y) / (14400 * 200 * s_ * 0.01) for k in range(DEV, DEV + 300)]
    ok("... the made-up factory by hand: its formula plus 1 % noise that depends on the seed", abs(np.mean(z)) < 0.2 and abs(np.std(z) - 1) < 0.15
       and D.training(DEV).y[7] == T.y[7] != D.training(DEV + 1).y[7])
    v = np.array([-3e5, -10.0, 0.0, 5.0, 2e5])
    c = D.Scale(1e5, 0.3, 0.7)
    by = [((math.copysign(1, q) * math.log(1 + abs(q) / 1e5) if q else 0) - 0.3) / 0.7 for q in v]
    ok("the scale by hand, back to dollars, and from one scale to another through dollars", near(c.of(v), by) and near(c.dollars(c.of(v)), v, 1e-6)
       and near(s.to(c, s.of(v)), by, 1e-9) and s.to(s, v) is not None and near(s.to(s, v), v, 0))
    q = np.array([4.0, 0.0, -2.0, 0.0, 10.0])
    ok("... c = the median |y| of the non-zero responses, population sd", D.Scale.fit(q).c == 4.0
       and near(D.Scale.fit(q).sd, np.std(np.sign(q) * np.log1p(np.abs(q) / 4))))


def t_folds():
    T, g = D.training(DEV), np.random.default_rng([DEV, 1])
    X2 = T.X.copy()                                      # a harder design: 200 vectors twice, 60 three times, some of them inside the box
    pick = g.permutation(1600)[:580]
    X2[pick[200:400]], X2[pick[400:460]], X2[pick[460:520]] = X2[pick[:200]], X2[pick[520:580]], X2[pick[520:580]]
    for name, X, k, gap in (("the 1,600 rows", T.X, 5, 1), ("the 1,600 rows", T.X, 4, 1), ("a design with 260 repeated input vectors", X2, 5, 4)):
        bad, same, box = [], [], D.in_box(X)
        for s in range(6):
            f = D.folds(X, T.theta, k, np.random.default_rng([DEV + s, 2]))
            n = lambda on: np.bincount(f[on], minlength=k)
            spread = [np.ptp(n((T.theta == v) & (box == b))) for v in D.LEVELS for b in (False, True)], [np.ptp(n(T.theta == v)) for v in D.LEVELS]
            bad += [s] * bool(max(spread[0]) > gap or max(spread[1]) > gap or np.ptp(n(box)) > gap or np.ptp(n(f >= 0)) > 6 * gap or set(f) != set(range(k)))
            where = {}
            for x, v in zip(map(tuple, X), f):
                where.setdefault(x, set()).add(int(v))
            bad += [s] * any(len(v) > 1 for v in where.values())
            same.append(f)
        ok(f"{name}, {k} folds: every row in one fold, equal input vectors together, numbers per stratum, theta level and box within {gap} of each other",
           not bad and len({f.tobytes() for f in same}) == 6, str(bad))
    f = np.array([D.folds(T.X, T.theta, 5, np.random.default_rng([DEV, 3, s])) for s in range(400)])
    share, i, j = np.array([(f == k).mean(0) for k in range(5)]), *np.flatnonzero((T.theta == 9) & ~D.in_box(T.X))[:2]
    n = int(((T.theta == 9) & ~D.in_box(T.X)).sum())
    ok("... over 400 draws every row is in every fold equally often, and two rows of a stratum are as often together as chance and balance say",
       np.abs(share - 0.2).max() < 0.10 and abs((f[:, i] == f[:, j]).mean() - (n / 5 - 1) / (n - 1)) < 0.06)
    gen, bad = (lambda *v: np.random.default_rng([5192, *v])), []
    for s in (DEV + 4, DEV + 5):
        outer = RUN.outer_folds(T, s)
        bad += [] if near(outer, D.folds(T.X, T.theta, 5, gen(s, 0))) else [s]
        for k in range(6):
            out = RUN.left_out(T, s, k)
            bad += [] if np.array_equal(out, outer == k) and all(near(RUN.inner_folds(T.take(~out), s, k, r), D.folds(T.X[~out], T.theta[~out], 4, gen(s, 1 + k, r)))
                                                                 for r in range(5)) else [(s, k)]
    ok("the folds of a run: every seed's outer folds from [5192, seed, 0], left out of its training sets 0-4 one by one, nothing of set 5; the four folds of repeat r "
       "on training set k from [5192, seed, 1 + k, r]", not bad and not RUN.left_out(T, DEV + 4, 5).any(), str(bad))
    ok("... the training set of a job: cv_<seed>_<k>, and all rows for cv_all, numbered with the first seed", [
        RUN.training_set(n, (9204, 9205)) for n in RUN.jobs("cv", (9204, 9205))] == [*((v, k) for v in (9204, 9205) for k in range(5)), (9204, 5)])


# ------------------------------------------------------------------------------------------------ learners
def t_inputs():
    X = np.array([[12.0, 60, 2, 3, 70], [30.0, 150, 1, 1, 50]])
    want = [[12, 60, 2, 3, 70, 8, 100 / 8, 120 / 16, 120 / 24], [30, 150, 1, 1, 50, 1, 100, 300, 300]]
    ok("the nine inputs by hand: (W, R, M1, M2, Q, theta), 100 / theta, 10 W / (M1 theta), 10 W / (M2 theta)", near(L.features(X, [8, 1]), want))
    t = np.array([1.0, 10, 12.5, 15, 17.5, 20, 30])
    ok("the process's share in the blend by hand: 0 up to 10, 3 u^2 - 2 u^3 between, 1 from 20 min", near(L.blend_weight(t), [
        0, 0, 3 / 16 - 2 / 64, 0.5, 27 / 16 - 54 / 64, 1, 1]))
    keys = [(*RUN.training_set(n, RUN.SEEDS), r, j) for n in RUN.jobs("cv", RUN.SEEDS) for r, j in (*product(range(5), range(4)), (0, 4))]
    s = {L.seed_of(k, m) for k in keys for m in range(6)}
    ok("every network of the study has a seed of its own", len(keys) == 26 * 21 and len(s) == 6 * len(keys) and all(0 <= v < 2 ** 32 for v in s))


def recipe():
    """(module, fit(Z, u, torch seed, split seed, epochs) -> weights) of the frozen network's training code."""
    with redirect_stdout(io.StringIO()), warnings.catch_warnings():
        warnings.simplefilter("ignore")
        import torch
        from calib import run_plantSim_v3_std as R

    def fit(Z_, u, seed, epochs):
        torch.set_num_threads(1)
        torch.manual_seed(seed)
        n = R.NNModelTorchStd(input_dim=Z_.shape[1], device="cpu")
        n.fit(Z_, u, epochs=epochs, seed=seed, verbose_every=0)
        return n, [p.detach().numpy() for p in n.model.parameters()]
    return R, fit


def t_network():
    R, theirs = recipe()
    T = D.training(DEV)
    r = T.take(np.arange(1280))
    gt = R.GlobalTransformSep().fit(r.X, r.theta, r.y)
    Z6 = np.concatenate([gt.X_base_to_s(r.X), gt.theta_raw_to_s(r.theta).reshape(-1, 1)], axis=1)
    u = gt.y_raw_to_s(r.y)
    F = L.features(r.X, r.theta)
    mine = (F - F.mean(0)) / F.std(0)
    ok("the recipe's transforms: standardised inputs and responses of calib/run_plantSim_v3_std.GlobalTransformSep", near(mine[:, :6], Z6, 1e-6)
       and near(D.Scale.fit(r.y).of(r.y), u, 1e-6))
    stops = []
    for what, Z_, n, seed, epochs in (("1,280 rows", Z6, 1280, 11, 200), ("150 rows", Z6[:150], 150, 12, 200), ("300 rows, three epochs", Z6[:300], 300, 13, 3),
                                      ("300 rows, pure noise", Z6[:300], 300, 14, 200)):
        v = u[:n] if "noise" not in what else np.random.default_rng([DEV, 5]).standard_normal(n)
        w, rec = L.train_network(Z_, v, seed, epochs)
        model, p = theirs(Z_, v, seed, epochs)
        same = all(np.array_equal(a, b) for a, b in zip([x for wb in w for x in wb], p)) and len(p) == 8
        stops.append((rec["epochs"], rec["best_epoch"], epochs))
        ok(f"{what}: the weights are those of calib's NNModelTorchStd.fit bit for bit (split, initial weights, batches, stopping rule, best epoch)", same)
        ok("... and the numpy forward pass is its network", near(L.forward(w, Z_, chunk=64), model.predict_y_s_from_Xfull_s(Z_), 2e-6))
    ok("... these trainings ended by the stopping rule (30 epochs without a fall of more than 1e-6) and at the last epoch", any(
        a < c and a == b + 30 for a, b, c in stops) and any(a == c for a, b, c in stops))
    ok("the recipe's own numbers: defaults of NNModelTorchStd.fit and of init_pipeline", _defaults(R) == dict(
        val_frac=L.VAL_SHARE, batch_size=L.BATCH, lr=L.LR, epochs=L.BUDGETS["full"]["epochs"], hidden=L.HIDDEN, dropout=0.0, weight_decay=L.DECAY, seed=0))
    f, rec = L.fit(r, (DEV, 1, 2), "small", (1, 2))
    seeds = [L.seed_of((DEV, 1, 2), m) for m in range(6)]
    b = L.BUDGETS["small"]["epochs"]
    ok("a fit: candidate 1 on six inputs with member 0's seed, candidate 2 five networks on nine inputs with those of members 1-5, the mean of them",
       _same(f.nn, L.train_network(mine[:, :6], D.Scale.fit(r.y).of(r.y), seeds[0], b)[0]) and len(f.nets) == 5 and all(
           _same(w, L.train_network(mine, D.Scale.fit(r.y).of(r.y), s, b)[0]) for w, s in zip(f.nets, seeds[1:]))
       and near(f.parts(r.X[:9], r.theta[:9])[2], np.mean([L.forward(w, mine[:9]) for w in f.nets], axis=0), 1e-12)
       and near(f.parts(r.X[:9], r.theta[:9])[1], L.forward(f.nn, mine[:9, :6]), 1e-12) and rec["nn"]["seed"] == seeds[0])


def _defaults(R) -> dict:
    import inspect
    p = inspect.signature(R.NNModelTorchStd.fit).parameters
    d = {k: p[k].default for k in ("val_frac", "batch_size", "lr", "hidden", "dropout", "weight_decay", "seed")}
    return dict(d, epochs=inspect.signature(R.init_pipeline).parameters["epochs"].default)


def _same(a, b) -> bool:
    return len(a) == len(b) and all(np.array_equal(x, y) for p, q in zip(a, b) for x, y in zip(p, q))


def t_process():
    from sklearn.gaussian_process import GaussianProcessRegressor
    from sklearn.gaussian_process.kernels import ConstantKernel, Matern, WhiteKernel
    T = D.training(DEV)
    r = T.take(np.random.default_rng([DEV, 6]).permutation(1600)[:260])
    F, smooth = L.features(r.X, r.theta), D.artificial(r.X, r.theta, DEV, noise=0.0)
    Z9 = (F - F.mean(0)) / F.std(0)
    bounds = [math.log(v) for v in L.GP_BOUNDS]
    for name, y in (("noisy responses", r.y), ("a noise-free function", smooth)):
        u = D.Scale.fit(y).of(y)
        g, rec = L.fit_gp(Z9, u, 15000)
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            s = GaussianProcessRegressor(ConstantKernel(1.) * Matern(np.ones(9) * 3, nu=2.5) + WhiteKernel(1e-3), normalize_y=True,
                                         n_restarts_optimizer=0).fit(Z9, u)
        q = L.features(T.X[:40], T.theta[:40])
        q = (q - F.mean(0)) / F.std(0)
        # an input that is switched off has a length scale the likelihood does not determine: compared are the inputs' strengths, 1 / length
        strength = lambda p: np.r_[p[0], np.exp(-p[1:-1]), p[-1]]
        ok(f"{name}: hyperparameters, marginal likelihood and predictions of the diagnostic's scikit-learn process", near(
            strength(g.p), strength(s.kernel_.theta), 1e-3) and near(rec["log_marginal_likelihood"], s.log_marginal_likelihood_value_, 1e-4)
           and near(g.predict(q), s.predict(q), 1e-4),
           f"{np.abs(strength(g.p) - strength(s.kernel_.theta)).max():.2g} {np.abs(g.predict(q) - s.predict(q)).max():.2g}")
        same = L.GP(Z9, s.kernel_.theta, _solve(s.kernel_.theta, Z9, u))
        ok("... at its hyperparameters the same predictions to rounding, whatever the chunk", near(same.predict(q), s.predict(q), 1e-6)
           and near(same.predict(q, chunk=7), same.predict(q), 1e-10))
        at = {n for n, v in zip(rec["parameters"], g.p) if min(abs(v - b) for b in bounds) < 1e-6}
        ok("... parameters that ended at a bound are named" + (": the noise variance at 1e-5" if name[0] == "a" else ""), set(rec["at_bound"]) == at
           and (name[0] == "n" or (rec["at_bound"].get("noise") == "lower" and near(rec["parameters"]["noise"], 1e-5, 1e-15))))
        ok("... K a = y is solved, its condition number recorded", rec["residual"] < 1e-7 and near(
            np.linalg.cond(L.gp_matrix(g.p, Z9)[0], 1) * rec["reciprocal_condition"], 1.0, 0.7))
    p, u = np.log([2.0, *np.linspace(0.5, 4, 9), 0.01]), D.Scale.fit(r.y).of(r.y)
    f, g = L.gp_objective(p, Z9, u)
    from scipy.stats import multivariate_normal
    K = np.array([[2.0 * _matern(a, b, np.exp(p[1:-1])) + (0.01 + 1e-10) * (i == j) for j, b in enumerate(Z9)] for i, a in enumerate(Z9)])
    ok("the marginal likelihood is the normal density with a covariance matrix built entry by entry", near(-f, multivariate_normal(
        np.zeros(260), K, allow_singular=False).logpdf(u), 1e-6))
    e = 1e-5 * np.eye(11)
    ok("... and its gradient that of finite differences", near(g, [(L.gp_objective(p + d, Z9, u)[0] - L.gp_objective(p - d, Z9, u)[0]) / 2e-5 for d in e],
                                                              2e-3))
    with patched((L, "RESIDUAL", 1e-30)):
        ok("a solution that is not one stops the job", refused(lambda: L.fit_gp(Z9, u, 1), "K a = y is solved to"))
    import scipy.optimize as O
    T, stays = D.training(DEV), lambda f, x, **_: O.OptimizeResult(x=np.log([1e5, *[100.0] * 9, 1e-5]), nit=0, nfev=1, success=True, message="", fun=0.0)
    F9 = L.features(T.X, T.theta)
    with patched((O, "minimize", stays)):                # the worst conditioned corner of the bounds
        rec = L.fit_gp((F9 - F9.mean(0)) / F9.std(0), D.Scale.fit(T.y).of(T.y), 0)[1]
    ok("... rounding does not stop it, not even with all 1,600 rows at the worst conditioned corner of the bounds", set(rec["at_bound"]) == {"constant", "noise"}
       and 1e-6 < rec["residual"] < 1e-4, str(rec["residual"]))
    singular = L.gp_objective(np.log([1e5, *[1e5] * 9, 1e-5]) + np.array([0] * 10 + [-40.0]), np.repeat(Z9[:20], 3, axis=0), np.repeat(u[:20], 3))
    ok("a matrix that is not positive definite counts as infinitely bad", singular[0] == math.inf and not singular[1].any())


def _solve(p, Z9, u):
    return np.linalg.solve(L.gp_matrix(p, Z9)[0], (u - u.mean()) / u.std()) * u.std() if abs(u.mean()) > 1e-9 else np.linalg.solve(L.gp_matrix(p, Z9)[0], u)


def _matern(a, b, length) -> float:
    d = math.sqrt(sum(((x - y) / l) ** 2 for x, y, l in zip(a, b, length)))
    return (1 + math.sqrt(5) * d + 5 / 3 * d * d) * math.exp(-math.sqrt(5) * d)


def small_fit(rows, seed=DEV, which=(1, 2, 3)):
    return L.fit(rows, (seed, 0, 0), "small", which)[0]


def t_evaluate():
    T = few(D.training(DEV), 6)
    a, b = T.take(np.arange(len(T.y)) % 3 != 0), T.take(np.arange(len(T.y)) % 3 == 0)
    f, common = small_fit(a), D.Scale(9e4, 0.2, 0.8)
    grid = np.arange(1, 30.01, 0.5)
    pred, sse = L.evaluate(f, b, common, grid, chunk=5)
    p1 = f.predict(b.X, b.theta)
    ok("candidate 4 = (1 - g) x candidate 2 + g x candidate 3 on the fit's scale", near(p1[4], [(1 - g) * u + g * v for g, u, v in zip(
        L.blend_weight(b.theta), p1[2], p1[3])], 1e-12))
    want, own = np.zeros((4, 30, len(grid))), np.zeros((4, len(b.y)))
    for i, (x, t, y) in enumerate(zip(b.X, b.theta, b.y)):
        w = 4 if all(lo <= v <= hi for v, lo, hi in zip(x, (10, 50, 1, 1, 50), (15, 100, 3, 3, 100))) else 1
        one = f.predict(np.array([x] * len(grid)), grid)
        for c in range(4):
            dollars = f.scale.dollars(one[c + 1])
            want[c, int(t) - 1] += w * (common.of([y])[0] - common.of(dollars)) ** 2
            own[c, i] = common.of(f.scale.dollars(f.predict(x[None], [t])[c + 1]))[0]
    ok("predictions of new rows on the common scale: from the fit's scale through dollars, one row at a time", near(pred, own, 1e-9))
    ok("the squared errors per candidate, theta level and grid point by loops, rows inside the box four times", near(sse, want, 1e-7)
       and D.in_box(b.X).sum() > 5)
    with patched((L, "curves", lambda f_, X, m, to: {c: np.full((len(X), len(m)), np.nan) for c in (1, 2, 3, 4)})):
        ok("a prediction that is no number stops the job", refused(lambda: L.evaluate(f, b, common, grid), "not a finite number"))


# ------------------------------------------------------------------------------------------------ the measure and the choice, by loops
def d_by_hand(theta, w, y, curve, grid) -> list:
    """d_L in minutes: curve[i][t]; the first smallest."""
    out = []
    for level in range(1, 31):
        best, at = math.inf, None
        for k, t in enumerate(grid):
            s = math.fsum(w[i] * (y[i] - curve[i][k]) ** 2 for i in range(len(y)) if theta[i] == level)
            if s < best:
                best, at = s, t
        out.append(at - level)
    return out


def by_hand(sets, ref=0):
    """Choice, kept candidates and values from raw predictions; sets: list of (X, theta, y, pred [C][n], curves [C][n][T], grid)."""
    vals = []
    for c in range(len(sets[0][3])):
        up, lo, e2 = [], [], {k: [] for k in ("a", "b", "c", "box")}
        for X, theta, y, pred, curve, grid in sets:
            box = [bool(10 <= x[0] <= 15 and 50 <= x[1] <= 100 and 50 <= x[4] <= 100) for x in X]
            d = d_by_hand(theta, [4 if q else 1 for q in box], y, curve[c], grid)
            up += [d[v - 1] ** 2 for v in range(15, 30)]
            lo += [d[v - 1] ** 2 for v in range(1, 15)]
            for i, t in enumerate(theta):
                r = (y[i] - pred[c][i]) ** 2
                e2["a" if t <= 7 else "b" if t <= 14 else "c"].append(r)
                e2["box"] += [r] * box[i]
        mean = lambda v: math.sqrt(math.fsum(v) / len(v))
        vals.append(dict(upper=mean(up), lower=mean(lo), **{k: mean(v) for k, v in e2.items()}))
    kept = [c for c, v in enumerate(vals) if all(v[k] <= 1.05 * vals[ref][k] + 1e-12 for k in ("lower", "a", "b", "c", "box"))]
    chosen = min(kept, key=lambda c: (round(vals[c]["upper"], 9), c))
    return chosen + 1, [c + 1 for c in kept], vals


def made_up(seed: int, n: int = 150, shift=(0.5, 0.3, 0.2, 0.25), noise=(0.10, 0.08, 0.10, 0.09)):
    """Rows with made-up curves around a decreasing function of t; candidate c is displaced by shift[c] and has errors of sd noise[c]."""
    g = np.random.default_rng([DEV, 7, seed])
    grid = C.minutes()
    theta = np.r_[np.arange(1, 31), g.integers(1, 31, n - 30)].astype(float)
    X = np.column_stack([g.integers(10, 31, n), g.integers(50, 151, n), g.integers(1, 4, n), g.integers(1, 4, n), g.integers(50, 151, n)]).astype(float)
    X[:40] = np.column_stack([g.integers(10, 16, 40), g.integers(50, 101, 40), g.integers(1, 4, 40), g.integers(1, 4, 40), g.integers(50, 101, 40)])
    curve = lambda t: 3.0 * np.exp(-np.asarray(t) / 12.0)
    y = curve(theta) + 0.02 * g.standard_normal(n)
    f = np.array([curve(grid + s)[None] + e * g.standard_normal((n, 1)) + 0.1 * e * g.standard_normal((n, 1)) * np.sin(grid) for s, e in zip(shift, noise)])
    at = np.abs(grid[None] - theta[:, None]).argmin(1)
    pred = f[:, np.arange(n), at]
    w = np.where(D.in_box(X), 4.0, 1.0)
    sse = np.array([[(w[:, None] * (y[:, None] - c) ** 2)[theta == v].sum(0) for v in D.LEVELS] for c in f])
    return (X, theta, y, pred, sse), (X, theta, y, pred, f, grid)


def t_measure():
    with patched((C, "STEPS", 5)):
        ok("the grid of the measure: 1 to 30 min, whole minutes on it", near(C.minutes()[[0, 5, -1]], [1, 2, 30]) and len(C.minutes()) == 146)
        cases = [dict(), dict(shift=(0.5, 0.1, 0.6, 0.0), noise=(0.1, 0.3, 0.05, 0.1)), dict(shift=(0.2, 0.4, 0.5, 0.6)),
                 dict(noise=(0.1, 0.11, 0.12, 0.4)), dict(noise=(0.02, 0.3, 0.3, 0.3)), dict(shift=(1.0, -0.8, 0.0, 0.1), noise=(0.1, 0.1, 0.13, 0.05))]
        seen = []
        for k, kw in enumerate(cases):
            for reps in (1, 3):
                pairs = [made_up(100 * k + s, **kw) for s in range(reps)]
                p = C.pool([C.measures(*a) for a, _ in pairs])
                g, (chosen, kept, vals) = C.choose(p), by_hand([b for _, b in pairs])
                same = g["chosen"] == chosen and g["kept"] == kept and all(
                    near(r["upper"], v["upper"], 1e-9) and near([s["value"] for s in r["safeguards"]], [v[q] for q in ("a", "b", "c", "box", "lower")], 1e-9)
                    for r, v in zip(g["candidates"], vals))
                seen.append(chosen)
                if not same:
                    ok(f"case {k + 1}, {reps} set(s): d_L, RMSE, safeguards and choice from the raw curves by loops", False, f"{g['chosen']} {chosen} {g['kept']} {kept}")
        ok(f"{len(cases)} made-up cases with one set and with three pooled: d_L, the RMSE, the safeguards and the choice = loops over the raw curves",
           True)
        ok("... among them cases that end with candidate 1 because no other keeps the safeguards, and every other choice", set(seen) == {1, 2, 3, 4}, str(seen))
        d, theta = C.displacement(made_up(1)[0][4]), np.arange(1, 31)
        ok("d in whole grid steps", d.dtype.kind == "i" and near((d / 5 + theta)[0], np.array(d_by_hand(*_raw(made_up(1)[1], 0))) + theta, 1e-9))
        flat = np.ones((30, 146))
        ok("equal minima: the smallest theta", (C.displacement(flat) == -5 * (theta - 1)).all())


def _raw(b, c):
    X, theta, y, _, curve, grid = b
    return theta, [4 if q else 1 for q in D.in_box(X)], y, curve[c], grid


def pooled(upper, lower, mse, levels=(75, 70)) -> dict:
    return dict(upper=np.array(upper), lower=np.array(lower), mse=np.array(mse, float), upper_levels=levels[0], lower_levels=levels[1])


def t_choice():
    one = [1.0, 1.0, 1.0, 1.0]
    base = pooled([1000, 500, 400, 300], [100, 100, 100, 100], [one] * 4)
    ok("all keep the safeguards: the smallest RMS of d over 15-29", C.choose(base)["chosen"] == 4 and C.choose(base)["kept"] == [1, 2, 3, 4])
    for k in range(4):
        m = [list(one) for _ in range(4)]
        m[3][k] = 1.05 ** 2 * (1 + 1e-9)
        at, over = [list(v) for v in m], C.choose(pooled(base["upper"], base["lower"], m))
        at[3][k] = 1.05 ** 2 * (1 - 1e-12)
        ok(f"candidate 4 just beyond 1.05 times the network's RMSE at {list(C.REGIONS)[k]}: out, the next best is chosen; at the limit: in",
           over["chosen"] == 3 and over["kept"] == [1, 2, 3] and C.choose(pooled(base["upper"], base["lower"], at))["chosen"] == 4)
    low = lambda v: C.choose(pooled(base["upper"], [40000, 100, 100, v], [one] * 4))["chosen"]
    ok("... and for the RMS of d over 1-14: exactly 1.05 times is in, one step more is out", low(44100) == 4 and low(44101) == 3)
    ok("ties: the lower number, also between 1 and others", C.choose(pooled([9, 5, 5, 5], [1] * 4, [one] * 4))["chosen"] == 2
       and C.choose(pooled([5, 5, 5, 5], [1] * 4, [one] * 4))["chosen"] == 1)
    none = C.choose(pooled([1000, 1, 1, 1], [1, 9, 9, 9], [one] * 4))
    ok("no candidate keeps the safeguards: candidate 1", none["chosen"] == 1 and none["kept"] == [1])
    check = lambda up, lo=(1, 1), m=(one, one): C.outer_check(pooled(up, lo, m))
    ok("the outer check: RMS of d over 15-29 exactly 0.8 times the network's passes, a little more does not", check((64, 100))["passed"]
       and not check((6401, 10000))["passed"] and check((640000, 1000000))["passed"] and not check((640001, 1000000))["passed"])
    ok("... with every safeguard: each one alone fails it", all(not check((1, 100), m=([1.2 if j == k else 1.0 for j in range(4)], one))["passed"]
                                                               for k in range(4)) and not check((1, 100), lo=(12, 10))["passed"])
    ok("... the procedure that is the network everywhere fails it, and only at the gain", [r["ok"] for r in check((100, 100))["conditions"]]
       == [False, True, True, True, True, True])
    ok("... it compares the first with the second", check((10, 100))["passed"] and not check((100, 10))["passed"]
       and near(C.outer_check(pooled((64, 100), (1, 1), (one, one)))["conditions"][0]["value"], math.sqrt(64 / 75) / 50))
    x = np.array([[12, 60, 1, 1, 60], [12, 60, 1, 1, 140], [12, 60, 2, 1, 60], [30, 60, 1, 1, 60.0]])
    m = C.measures(x, np.array([7, 8, 14, 15.0]), np.zeros(4), [[1.0, 2, 3, 4]], np.ones((1, 30, 1451)))
    ok("the regions by hand: 1-7, 8-14, 15-30 min, the box; every row counts once", m["squares"].tolist() == [[1.0, 13.0, 16.0, 10.0]]
       and m["rows"].tolist() == [1, 2, 1, 2])
    two = C.pool([dict(d=np.full((1, 30), 1), rows=np.array([1, 2, 1, 2]), squares=np.array([[1.0, 8, 3, 2]])),
                  dict(d=np.full((1, 30), 3), rows=np.array([3, 2, 1, 2]), squares=np.array([[7.0, 0, 5, 2]]))])
    ok("pooling: sums over the sets before the root", two["upper"].tolist() == [15 * 10] and two["lower"].tolist() == [14 * 10] and two["upper_levels"] == 30
       and two["lower_levels"] == 28 and two["mse"].tolist() == [[2.0, 2.0, 4.0, 1.0]])


# ------------------------------------------------------------------------------------------------ leakage
class Small:
    """The runner on few rows with artificial responses, tiny budgets and a coarse grid; with a folder also stand-ins for the study's seeds, folder and
    committed code: nothing of the study can run.  y: responses instead of the artificial ones (by row number of the npz)."""

    def __init__(self, folder=None, per=8, seeds=(9250, 9251), y=None, X=None):
        self.folder, self.per, self.seeds, self.y, self.X, self.held = folder, per, seeds, y, X, []

    def __enter__(self):
        made, held, tiny = few(D.training(DEV), self.per), D.held_out(DEV), dict(epochs=2, gp_iterations=2)

        def rows(seed=None):
            r = made
            return r._replace(y=r.y if self.y is None else self.y, X=r.X if self.X is None else self.X)

        def other(seed=None):
            self.held.append(seed)
            return few(held, 3)
        items = [(D, "training", rows), (D, "held_out", other), (L, "BUDGETS", dict(full=tiny, small=tiny)), (L, "MEMBERS", 2), (C, "STEPS", 5),
                 (RUN, "REPEATS", dict(full=3, small=2)),
                 (RUN, "precheck", lambda: None), (RUN, "versions", RUN.versions)]
        if self.folder:
            items += [(RUN, "SEEDS", self.seeds), (RUN, "DIR", str(self.folder)), (RUN, "HOME", str(self.folder)), (RUN, "uncommitted", lambda root=None: [])]
        self.p = patched(*items)
        self.p.__enter__()
        return self

    def __exit__(self, *a):
        self.p.__exit__(*a)


def t_leak():
    base = few(D.training(DEV), 8)
    m = dict(seeds=[9250], budget="small", development=True)
    digests = lambda y=None, X=None, k="1": _run_cv(m, f"cv_9250_{k}", y, X)
    with Small():
        outer = RUN.outer_folds(base, 9250)
        inside = np.flatnonzero(outer != 1)
        inner = [RUN.inner_folds(base.take(inside), 9250, 1, r) for r in range(2)]
    rec, arr = digests()
    again = digests()[0]
    ok("the same job twice: the same fits bit for bit", [f["digest"] for f in rec["fits"]] == [f["digest"] for f in again["fits"]]
       and len({f["digest"] for f in rec["fits"]}) == 9)
    ok("fits: four per cross-validation on the rows of its other three folds, the refit on all rows outside the outer fold", [f["rows"] for f in rec["fits"]]
       == [int((v != j).sum()) for v in inner for j in range(4)] + [len(inside)] and [f["key"] for f in rec["fits"]] == [
           [9250, 1, r, j] for r in range(2) for j in range(4)] + [[9250, 1, 0, 4]] and not np.array_equal(*inner))
    g = np.random.default_rng([DEV, 8])
    out = np.flatnonzero(outer == 1)
    y, X = base.y.copy(), base.X.copy()
    y[out] = y[out] * 3.0 + 5e4 * g.standard_normal(len(out))
    X[out, 1] += np.where((D.in_box(X[out]) & (X[out, 1] >= 100)) | (X[out, 1] >= 150), -1, 1)               # every row, and each stays in its stratum
    assert np.array_equal(D.in_box(X), D.in_box(base.X)) and (X[out] != base.X[out]).any(1).all()
    r2, a2 = digests(y, X)
    ok("other responses and inputs of the rows of the outer fold: not one fit on the other rows moves, nor a prediction or an error the choice is made from, by a bit", r2["fits"] == rec["fits"]
       and np.array_equal(a2["pred"], arr["pred"]) and np.array_equal(a2["sse"], arr["sse"]))
    one = D.Scale.fit(base.y[inside])
    with Small():
        f0, f1 = L.fit(base.take(inside[inner[0] != 0]), (9250, 1, 0, 0), "small")[0], L.fit(base.take(inside), (9250, 1, 0, 4), "small")[0]
        p0, s0 = L.evaluate(f0, base.take(inside[inner[0] == 0]), one, C.minutes())
        p1, s1 = L.evaluate(f1, base.take(out), D.Scale.fit(base.y), C.minutes())
    ok("... the measures of a choice are on the scale of the training set's own rows, the refit's on that of all rows", one != D.Scale.fit(base.y)
       and np.array_equal(arr["pred"][0][:, inner[0] == 0], p0) and np.array_equal(arr["pred_out"], p1) and np.array_equal(arr["sse_out"], s1))
    for j in (0, 3):
        y = base.y.copy()
        y[inside[inner[0] == j]] += 1e4
        r3 = digests(y)[0]
        same = [a["digest"] == b["digest"] for a, b in zip(r3["fits"], rec["fits"])]
        ok(f"other responses in fold {j} of the first cross-validation: only the fit that leaves it out stays, its other three, the second one's and the refit "
           "move", same == [i == j for i in range(9)])
    y = base.y.copy()
    k = out[0]
    y[k] += 1e4
    r4, a4 = _run_cv(m, "cv_9250_0", y, None), None
    r5 = _run_cv(m, "cv_9250_0", None, None)
    moved = [a["digest"] != b["digest"] for a, b in zip(r4[0]["fits"], r5[0]["fits"])]
    ok("one row changed: in another outer fold every fit that may use it moves, the one of each cross-validation that leaves it out does not", [
        sum(moved[:4]), sum(moved[4:8]), moved[8]] == [3, 3, True])
    f = lambda rows: L.fit(rows, (9250, 1, 2), "small", (1, 3))[0]
    with patched((L, "BUDGETS", dict(small=dict(epochs=2, gp_iterations=2)))):
        a = f(base.take(inside))
        b = f(base.take(inside)._replace(y=np.where(np.arange(len(inside)) == 5, base.y[inside] + 1e4, base.y[inside])))
    ok("a fit is a function of the rows it is given: one other response moves the scale, the network and the process", a.scale != b.scale
       and not _same(a.nn, b.nn) and not np.array_equal(a.gp.a, b.gp.a))


def _run_cv(m, name, y, X):
    with Small(y=y, X=X):
        return RUN.cv_job(name, m)


# ------------------------------------------------------------------------------------------------ variance
def t_variance():
    from scipy.interpolate import BSpline
    from scipy.optimize import minimize
    T = D.training(DEV)
    c = V.columns(T.X, T.theta)
    knots = [1.0] * 4 + [5, 10, 15, 20, 25] + [30.0] * 4
    want = np.array([[float(BSpline.basis_element(knots[j:j + 5], extrapolate=False)(t)) if knots[j] <= t < knots[j + 4] or (t == 30 and j == 8)
                      else 0.0 for j in range(9)] for t in range(1, 31)])
    want[29] = np.eye(9)[8]
    ok("the splines: nine cubic B-splines with inner knots 5, 10, 15, 20, 25 that add up to one", c.shape == (1600, 13) and near(
        c[:, :9], want[T.theta.astype(int) - 1], 1e-12) and near(c[:, :9].sum(1), np.ones(1600), 1e-12))
    ok("... both load ratios as log(1 + W / (M theta)) and the machine counts", near(c[:, 9:], [[math.log(1 + x[0] / (x[2] * t)), math.log(
        1 + x[0] / (x[3] * t)), x[2], x[3]] for x, t in zip(T.X, T.theta)]))
    g = np.random.default_rng([DEV, 9])
    truth = lambda X, t: np.exp(-6.0 + 3.0 * np.exp(-np.asarray(t) / 6.0) + 0.8 * np.log1p(np.asarray(X)[:, 0] / (np.asarray(X)[:, 2] * t)))
    v = truth(T.X, T.theta)
    u = v * g.standard_normal(1600) ** 2
    a = V.regress(T.X, T.theta, u)
    A = np.column_stack([np.ones(1600), (c - c.mean(0)) / c.std(0)])
    f = lambda b: 0.5 * float((A @ b + u * np.exp(-(A @ b))).sum()) + 0.5 * float(b[1:] @ b[1:])
    o = minimize(f, np.r_[math.log(u.mean()), np.zeros(13)], method="BFGS", jac=lambda b: 0.5 * A.T @ (1 - u * np.exp(-(A @ b))) + np.r_[0, b[1:]],
                 options=dict(gtol=1e-8))
    ok("the regression minimises sum (log v + u / v) / 2 + |b|^2 / 2, the intercept free: scipy's optimiser ends at the same place", near(a.b, o.x, 1e-5)
       and f(a.b) <= f(o.x) + 1e-9)
    worst, far = 0.0, 0                                  # squares of all sizes, light and heavy tails, flat and steep variances, some exactly zero
    for k in range(300):
        on = g.permutation(1600)[:(1200, 1600, 90)[k % 3]]
        z = g.standard_t((2.5, 5, 60)[k // 3 % 3], len(on)) ** 2 * 10.0 ** g.uniform(-9, 3) * np.exp(g.uniform(0, 6) * np.cos(T.theta[on] / 3)) * (g.random(len(on)) > 0.02)
        q = V.regress(T.X[on], T.theta[on], z)
        B = np.column_stack([np.ones(len(on)), (V.columns(T.X[on], T.theta[on]) - q.mean) / q.sd])
        worst = max(worst, np.abs(0.5 * B.T @ (1 - z * np.exp(-(B @ q.b))) + np.r_[0, q.b[1:]]).max())
        far += abs(q.b[1:]).max() > 1
    ok("... in 300 random cases, some far from where the search starts, it converges and the gradient there vanishes", worst < 1e-5 and far > 30, f"{worst:.1e} {far}")
    many = V.regress(T.X, T.theta, v * np.mean(g.standard_normal((400, 1600)) ** 2, axis=0))
    err = lambda q: np.log(q.of(T.X, T.theta) / v)
    ok("... it finds a variance that has its form, and roughly from one residual per row", np.abs(err(many)).max() < 0.35 and err(many).std() < 0.06
       and err(a).std() < 0.35, f"{np.abs(err(many)).max():.2f} {err(many).std():.3f} {err(a).std():.2f}")
    fold = D.folds(T.X, T.theta, 4, np.random.default_rng([DEV, 10]))
    var, own = V.fit(T.X, T.theta, u, fold)
    by = np.empty(1600)
    for k in range(4):
        q = V.regress(T.X[fold != k], T.theta[fold != k], u[fold != k])
        for i in np.flatnonzero(fold == k):
            by[i] = math.sqrt(math.exp(q.log(T.X[i:i + 1], T.theta[i:i + 1])[0]))
    s = sorted(by)
    ok("the cross-fitted sds: each row from the regression on the other three folds; the floor is their tenth percentile", near(own, by, 1e-10)
       and near(var.floor, s[159] + 0.9 * (s[160] - s[159]), 1e-12))
    u2 = np.where(fold == 2, u * 50, u)
    o2 = V.fit(T.X, T.theta, u2, fold)[1]
    ok("... other residuals in a fold leave its own sds as they are and move the others", np.array_equal(o2[fold == 2], own[fold == 2])
       and not near(o2[fold != 2], own[fold != 2], 1e-3))
    used = np.sqrt(var.of(T.X, T.theta))
    ok("the variance used: never below the floor, above it the regression's on all rows", near(used, np.maximum(np.sqrt(a.of(T.X, T.theta)), var.floor), 1e-12)
       and (used >= var.floor).all() and (used == var.floor).any() and (used > var.floor * 1.5).any() and near(var.b, a.b, 0))
    ok("squared residuals that are no numbers, or all zero, are refused", refused(lambda: V.regress(T.X, T.theta, np.where(np.arange(1600) == 3, np.nan, u)),
                                                                                  "not finite") and refused(lambda: V.regress(T.X, T.theta, u * 0), "not finite"))
    r = np.array([np.sqrt(v), -np.sqrt(v) / 2]) * g.standard_normal((2, 1600))
    rows, box = V.audit(T.X, T.theta, D.in_box(T.X), r, used), D.in_box(T.X)
    load = [max(x[0] / (x[2] * t), x[0] / (x[3] * t)) for x, t in zip(T.X, T.theta)]
    member = dict(zip([q["group"] for q in rows], [*(lambda i, a=a_, b=b_: a <= load[i] < b for a_, b_ in zip(V.LOADS, V.LOADS[1:])),
                                                   *(lambda i, a=a_, b=b_: a <= T.theta[i] <= b for a_, b_ in ((1, 7), (8, 14), (15, 30))),
                                                   lambda i: box[i], lambda i: True]))
    bad = []
    for q in rows:
        i = [k for k in range(1600) if member[q["group"]](k)]
        z = [r[s][k] / used[k] for s in range(2) for k in i]
        cover = [sum(abs(w) <= h for w in z) / len(z) for h in (0.6744897501960817, 1.2815515655446004, 1.959963984540054)]
        want = [math.sqrt(sum(r[s][k] ** 2 for s in range(2) for k in i) / len(z)), math.sqrt(sum(used[k] ** 2 for k in i) / len(i)),
                sum(w * w for w in z) / len(z), sum(z) / len(z)]
        bad += [q["group"]] * (q["rows"] != len(i) or not near([q["rms"], q["sd"], q["ratio"], q["signed"]], want, 1e-9) or not near(q["coverage"], cover, 1e-12))
    ok("the audit by loops: seven classes of load = the larger of W / (M theta), three theta bands, the box, all; RMS, r^2 / v, coverage at 50, 80, 95 %",
       not bad and len(rows) == 12 and sum(q["rows"] for q in rows[:7]) == 1600, str(bad))
    e = V.audit(T.X[:3], T.theta[:3], box[:3], r[:, :3], used[:3])
    ok("... an empty class is shown as such", any(q["rows"] == 0 and q["rms"] is None and q["coverage"] == [None] * 3 for q in e) and "nan" not in P.audit(e))


# ------------------------------------------------------------------------------------------------ the frozen emulator
def t_frozen():
    from calib.recall import dim_real as R
    e, T = R.emulator(), D.training(DEV)
    old = Z.old_transforms(D.training())                 # of the simulator's responses: constants only, compared with the frozen ones
    probe = Z.Frozen(3, None, None, old, {})
    held, g = D.held_out(DEV), np.random.default_rng([DEV, 11])
    dollars = np.r_[0.0, g.normal(0, 2e5, 500)]
    ok("the transforms are the old emulator's bit for bit: x_s, theta_s, y_s", np.array_equal(probe.x_s(held.X), e.x_s(held.X))
       and np.array_equal(probe.theta_s(np.linspace(1, 30, 1201)), e.theta_s(np.linspace(1, 30, 1201))) and np.array_equal(probe.y_s(dollars), e.y_s(dollars)))
    rows = few(T, 7)
    own = Z.old_transforms(rows)
    fit3 = L.fit(rows, (DEV, 5, 4), "small", (2, 3))[0]
    var = V.fit(rows.X, rows.theta, g.standard_normal(210) ** 2 * 0.01, np.arange(210) % 4)[0]
    X, minutes = held.X[:7], np.linspace(1, 30, 41)
    with tempfile.TemporaryDirectory() as td:
        for c in (2, 3, 4):
            f = fit3._replace(nets=fit3.nets if c != 3 else None, gp=fit3.gp if c != 2 else None)
            em = Z.Frozen(c, f, var, own, dict(version="x", candidate=str(c)))
            p = Path(td) / f"{c}.npz"
            digest = em.save(p)
            back = Z.Frozen.load(p, digest)
            m, v = back.mean_var(em.x_s(X), em.theta_s(minutes))
            direct = np.array([[fit3.predict(x[None], [t])[c][0] for x in X] for t in minutes])
            ok(f"candidate {c}: the file read back, its interface in standardised units = the fit evaluated pair by pair, [thetas, inputs]",
               m.shape == v.shape == (41, 7) and near(m, direct, 2e-5) and np.abs(direct).max() > 0.5, f"{np.abs(m - direct).max():.2g}")
            r, w = back.mean_var_raw(X, minutes)
            byv = np.array([[max(math.exp(var.log(x[None], [t])[0]), var.floor ** 2) for x in X] for t in minutes])
            ok("... from raw inputs to rounding; the variance is the regression's with its floor", near(r, direct, 1e-9) and near(w, byv, 1e-12)
               and near(v, byv, 1e-6) and near(back.y_sim(em.x_s(X), em.theta_s(minutes)[:, None]), m, 0))
            ok("... equal content, equal bytes; another digest is refused; the file carries its candidate and origin", back.save(Path(td) / "b.npz") == digest
               == RUN.sha256(p) and refused(lambda: Z.Frozen.load(p, "0" * 64), "is not the file") and back.candidate == c
               and back.about == dict(version="x", candidate=str(c)) and (back.fit.nets is None) == (c == 3) and (back.fit.gp is None) == (c == 2))
    e1 = back.theta_s([1.0, 30.0])
    bad = 0
    for t in ([0.99], [30.01], [15.0, 31.0], [math.nan]):
        try:
            back.mean_var_raw(X, t)
        except ValueError as err:
            bad += "from 1 to 30 min only" in str(err)
    ok("theta outside 1-30 min is refused, the ends after rounding are not", bad == 4 and np.isfinite(back.mean_var(em.x_s(X), e1 + [-1e-9, 1e-9])[0]).all())
    seen = []
    parts = back.fit._replace(gp=type("G", (), dict(predict=lambda self, z: (seen.append(("gp", len(z))), np.zeros(len(z)))[1]))())
    with patched((Z, "forward", lambda w, z: (seen.append(("net", len(z))), np.zeros(len(z)))[1])):
        back._replace(fit=parts).mean_var_raw(X[:1], [5.0, 10.0, 15.0, 20.0, 25.0])
    ok("the blend evaluates only what counts: the networks below 20 min, the process above 10", sorted(set(seen)) == [("gp", 3), ("net", 3)], str(seen))
    out = subprocess.run([sys.executable, "-c", "import sys, tools.recall_emulator.frozen\nprint(any(m.split('.')[0] in ('torch', 'calib', 'sklearn') "
                          "for m in sys.modules))"], capture_output=True, text=True, cwd=RUN.ROOT)
    ok("importing it needs neither PyTorch nor scikit-learn nor calib", out.stdout.strip() == "False", out.stderr)


# ------------------------------------------------------------------------------------------------ the runner
def everything(out, *kind) -> list:
    seeds = json.loads((Path(out) / "manifest.json").read_text())["seeds"]
    names = [n for p in RUN.PARTS for n in RUN.jobs(p, seeds)]
    for n in names:
        RUN.main(["run", n, "--out", str(out), *kind])
    return names


def forced(passed: bool, chosen=None):
    """choice.outer_check with this verdict; chosen: the choice on all rows (the only one from several sets with all rows of the small study) replaced by
    this."""
    check, choose, measures = C.outer_check, C.choose, C.measures
    outer = lambda p: (lambda r: dict(conditions=[dict(r["conditions"][0], ok=passed), *(dict(q, ok=True) for q in r["conditions"][1:])], passed=passed))(check(p))
    full = lambda p: p["mse"].shape[0] == 4 and p["rows"] == [240] * p["sets"] and p["sets"] > 1
    return patched((C, "outer_check", outer), (C, "measures", lambda X, *a: dict(measures(X, *a), n=len(X))),
                   (C, "pool", lambda sets, pool=C.pool: dict(pool(sets), rows=[v["n"] for v in sets], sets=len(sets))),
                   (C, "choose", lambda p: dict(choose(p), chosen=chosen) if chosen and full(p) else choose(p)))


def t_runner():
    go = lambda *v: RUN.main([str(x) for x in v])
    with tempfile.TemporaryDirectory() as td:
        home = Path(td).resolve()
        out, dev, base = home / "study", home / "dev", few(D.training(DEV), 8)
        rows = base._replace(y=D.artificial(base.X, base.theta, DEV, noise=0.2))       # noisy enough for choices to differ between folds and repeats
        with Small(out, y=rows.y) as small, forced(True, 4):
            quiet(go, "manifest", "--out", out, "--study")
            names = [n for p in RUN.PARTS for n in RUN.jobs(p, small.seeds)]
            ok("a small study with stand-in seeds: " + ", ".join(names), names == [*(f"cv_{s}_{k}" for s in (9250, 9251) for k in range(5)), "cv_all",
                                                                                  "choice", "final", "report"])
            early = {n: refused(lambda: go("run", n, "--out", out, "--study"), "jobs are not there yet") for n in ("choice", "final", "report")}
            ok("... a job refuses to start before the parts before it are there", all(early.values()), str(early))
            said = quiet(everything, out, "--study")
            recs = {n: json.loads((out / f"{n}.json").read_text()) for n in names}
            ok("... the output of the jobs names no result", all(v.startswith("v5.19 stage 1: ") and v.endswith(" s") and len(v.split()) == 6
                                                                for v in said.strip().splitlines()))
            _oracle(out, recs, small, rows, frozen=4)
            time0 = {n: (out / f"{n}.json").stat().st_mtime_ns for n in names}
            quiet(go, "manifest", "--out", out, "--study")
            ok("... a resumed launch finds its manifest", {n: (out / f"{n}.json").stat().st_mtime_ns for n in names} == time0)
            _tampered(out, go, recs)
        with Small(out, y=rows.y) as small:
            for passed, chosen, words in ((False, 4, "Outer check failed"), (True, 1, "the choice on all 1,600 rows is candidate 1")):
                for n in ("choice", "final", "report"):
                    (out / f"{n}.json").unlink()
                for f in ("emulator.npz", "select.md", "select.json"):
                    (out / f).unlink(missing_ok=True)
                small.held.clear()
                with forced(passed, chosen):
                    for n in ("choice", "final", "report"):
                        quiet(go, "run", n, "--out", out, "--study")
                rec, text = json.loads((out / "final.json").read_text()), (out / "select.md").read_text()
                ok(f"{words}: nothing is fitted or frozen, the 400 rows are not read, the report says that v5.19 stops here", not rec["frozen"]
                   and not (out / "emulator.npz").exists() and not small.held and words in text.split("\n")[2] and "stops here" in text.split("\n")[2]
                   and "held-out simulator rows (" not in text and whole(text) and not json.loads((out / "choice.json").read_text())["passed"])
                old = (out / "choice.json").read_text()
                (out / "choice.json").write_text(json.dumps(dict(json.loads(old), passed=True)))
                ok("... a choice.json whose verdict contradicts its conditions is not frozen", refused(
                    lambda: go("run", "final", "--out", out, "--study"), "contradicts itself") and not (out / "emulator.npz").exists())
                (out / "choice.json").write_text(old)
            with forced(True, 2):
                for n in ("choice", "final", "report"):
                    quiet(go, "run", n, "--out", out, "--study")
            f = json.loads((out / "final.json").read_text())
            em = Z.Frozen.load(out / "emulator.npz", f["sha256"])
            ok("candidate 2 chosen: frozen are its networks alone, fitted to all rows", f["candidate"] == em.candidate == 2 and em.fit.gp is None
               and em.fit.digest() == L.fit(rows, (9250, 5, 0, 4), "full", (2,))[1]["digest"] and "candidate 2 (five networks" in (out / "select.md").read_text())
        with Small() as small, forced(True, 3):
            quiet(go, "manifest", "--out", dev, "--seeds", 9201, 9202)
            quiet(everything, dev)
            text = (dev / "select.md").read_text()
            ok("a development run: artificial responses from its first seed, said at the top and in every record; no go-ahead", "ARTIFICIAL" in text.split("\n")[0].upper()
               and "nothing about the simulator" in text and "Stage 2" not in text and whole(text) and json.loads((dev / "cv_9201_0.json").read_text())["artificial"]
               and small.held == [9201] and json.loads((dev / "manifest.json").read_text())["budget"] == "small")
            ok("... its folder is no study folder, and its records no study records", refused(lambda: RUN.read_manifest(dev, True), "that of a development folder"))
    ok("artificial responses exactly in development", RUN.artificial_seed(dict(development=True, seeds=[9207, 9208])) == 9207
       and RUN.artificial_seed(dict(development=False, seeds=[3600])) is None)


def _oracle(out, recs, small, rows, frozen) -> None:
    """The records of a small study from its arrays, by loops, and the frozen file from its residuals."""
    y, box, n = D.Scale.fit(rows.y).of(rows.y), D.in_box(rows.X), len(rows.y)
    cv = {f.stem[3:]: dict(np.load(f)) for f in out.glob("cv_*.npz")}
    sets = lambda a, i: [C.measures(rows.X[i], rows.theta[i], D.Scale.fit(rows.y[i]).of(rows.y[i]), a["pred"][r], a["sse"][r]) for r in range(3)]
    proc, picks, alone, values = [], {}, [], {}
    for s in small.seeds:
        outer, pred, sse = RUN.outer_folds(rows, s), np.full((2, n), np.nan), np.zeros((2, 30, 146))
        for k in range(5):
            one, a = sets(cv[f"{s}_{k}"], np.flatnonzero(outer != k)), cv[f"{s}_{k}"]
            made = C.choose(C.pool(one))
            picks[s, k], values[s, k] = made["chosen"], [[q["upper"], *([v["value"], v["reference"]] for v in q["safeguards"])] for q in made["candidates"]]
            alone.append([C.choose(C.pool([v]))["chosen"] for v in one])
            for q, w in enumerate((picks[s, k], 1)):
                pred[q, outer == k] = a["pred_out"][w - 1]
                sse[q] += a["sse_out"][w - 1]
        proc.append(C.measures(rows.X, rows.theta, y, pred, sse))
    c, pairs = recs["choice"], lambda r: [[v["value"], v["reference"]] for v in r]
    ok("... the outer check: in every outer fold the refit of the candidate chosen on the other rows, against the refitted network, both on rows they have not "
       "seen, pooled over the seeds", near(pairs(c["outer"]["conditions"]), pairs(C.outer_check(C.pool(proc))["conditions"]), 1e-12)
       and {(r["seed"], r["outer"]): r["chosen"] for r in c["inner"]} == picks and len({*picks.values()}) > 1, str(picks))
    ok("... the numbers every inner choice was made from, on the scale of its own training rows", all(near(q["upper"], w[0], 1e-12) and near(
        pairs(q["safeguards"]), w[1:], 1e-12) for r in c["inner"] for q, w in zip(r["candidates"], values[r["seed"], r["outer"]])) and len(c["inner"]) == len(values))
    ok("... a choice pools its cross-validations: alone they do not all choose the same", [v for v in picks.values()] != [v[0] for v in alone]
       and any(len({*v}) > 1 for v in alone), str(alone))
    ok("... every seed alone beside it", [r["seed"] for r in c["seeds_alone"]] == list(small.seeds) and all(
        r["outer"] == [picks[r["seed"], k] for k in range(5)] and near(pairs(r["conditions"]), pairs(C.outer_check(C.pool([v]))["conditions"]), 1e-12)
        for r, v in zip(c["seeds_alone"], proc)))
    every = []
    for s in small.seeds:                                # all candidates, refitted in every outer fold
        outer, a = RUN.outer_folds(rows, s), [cv[f"{s}_{k}"] for k in range(5)]
        pred = np.array([[a[outer[i]]["pred_out"][q, (outer[:i] == outer[i]).sum()] for i in range(n)] for q in range(4)])
        every.append(C.measures(rows.X, rows.theta, y, pred, sum(v["sse_out"] for v in a)))
    ok("... every candidate on the rows outside the outer folds beside it, and how often each was chosen", [[r["upper"], *pairs(r["safeguards"])]
       for r in c["candidates_outside"]] == [[r["upper"], *pairs(r["safeguards"])] for r in C.choose(C.pool(every))["candidates"]]
       and "| chosen | " + " | ".join(str([*picks.values()].count(q)) for q in (1, 2, 3, 4)) + " |" in (out / "select.md").read_text())
    last = sets(cv["all"], np.arange(n))
    ok("... the same choice on all rows, and what each of its cross-validations would have chosen", near([r["upper"] for r in c["choice"]["candidates"]], [
        r["upper"] for r in C.choose(C.pool(last))["candidates"]], 1e-12) and c["repeats_alone"] == [C.choose(C.pool([v]))["chosen"] for v in last])
    f = recs["final"]; em = Z.Frozen.load(out / "emulator.npz", f["sha256"])
    r = np.array([y - v[frozen - 1] for v in cv["all"]["pred"]])
    var, own = V.fit(rows.X, rows.theta, (r ** 2).mean(0), RUN.inner_folds(rows, small.seeds[0], 5, 0))
    ok("... the variance: from the frozen candidate's residuals in these folds, squares averaged over the three, cross-fitted in the first one's", near(
        em.variance.b, var.b, 1e-9) and near(em.variance.floor, var.floor, 1e-12) and near(f["variance"]["floor"], var.floor, 1e-12))
    ok("... its audit with the cross-fitted sds and the floor", near([[q["rms"], q["sd"], q["ratio"]] for q in f["variance"]["audit"][-3:]], [
        [q["rms"], q["sd"], q["ratio"]] for q in V.audit(rows.X, rows.theta, box, r, np.maximum(own, var.floor))[-3:]], 1e-9))
    want, rec = L.fit(rows, (small.seeds[0], 5, 0, 4), "full", (2, 3))
    ok("... the frozen fit: the parts of the chosen candidate on all rows, first seed; the file is the one final.json names", em.fit.digest() == rec["digest"]
       == f["fit"]["digest"] and f["sha256"] == RUN.sha256(out / "emulator.npz") and em.candidate == f["candidate"] == frozen and f["frozen"])
    ok("... the 400 rows were read once, by the report, after the file was there", small.held == [None])
    held = few(D.held_out.__wrapped__(DEV) if hasattr(D.held_out, "__wrapped__") else _held(), 3)
    e = em.fit.scale.of(held.y) - em.at(held.X, held.theta)
    got, text = json.loads((out / "select.json").read_text()), (out / "select.md").read_text()
    ok("... their audit is that of the frozen file", near(got["held_out"][-1]["rms"], math.sqrt((e ** 2).mean()), 1e-9) and got["held_out"][-1]["rows"] == 90)
    t30 = rows.theta == 30
    ok("... the residuals at 30 min apart, signed", near(next(q["mean"] for q in c["at30"] if q["what"] == "candidate 3"), np.mean([
        (y - _outside(cv, RUN.outer_folds(rows, s), s, 2))[t30].mean() for s in small.seeds]), 1e-12) and "Signed residuals at 30 min" in text)
    first = text.split("\n")[2]
    ok("... the report begins with the verdict, the digest in it; every table whole; seeds, commit, versions", first.startswith("**Outer check passed; candidate 4")
       and f["sha256"] in first and whole(text) and all(v in text for v in ("9250, 9251", f"numpy {np.__version__}", "physical rows: none was read")))


def _held() -> D.Rows:
    return D._rows(True, DEV)


def _outside(cv, outer, seed, c):
    p = np.empty(len(outer))
    for k in range(5):
        p[outer == k] = cv[f"{seed}_{k}"]["pred_out"][c]
    return p


def _tampered(out, go, recs) -> None:
    run = lambda n: go("run", n, "--out", out, "--study")

    def stopped(name, change, again, words) -> bool:
        p = out / f"{name}.json"
        old = p.read_text()
        rec = json.loads(old)
        change(rec)
        p.write_text(json.dumps(rec))
        r = refused(lambda: run(again), words)
        p.write_text(old)
        return r
    ok("changed records stop the next step: another manifest, name, seed, training set or kind, other arrays than the ones written",
       stopped("cv_9250_1", lambda r: r.update(manifest="0"), "choice", "manifest") and stopped("cv_9250_1", lambda r: r.update(name="cv_9250_2"), "choice", "name")
       and stopped("cv_9251_1", lambda r: r.update(seed=9250), "choice", "seed") and stopped("cv_all", lambda r: r.update(outer=4), "choice", "outer")
       and stopped("cv_9251_1", lambda r: r.update(artificial=True), "choice", "artificial")
       and stopped("cv_9250_0", lambda r: r.update(arrays="0"), "choice", "arrays are not the ones"))
    p, old = out / "cv_9250_3.npz", (out / "cv_9250_3.npz").read_bytes()
    a = dict(np.load(p))
    r = []
    for k, v in (("fold", a["fold"][:, ::-1]), ("fold", a["fold"][[0, 0, 2]]), ("inside", a["inside"] + 1), ("pred", np.where(a["pred"] > a["pred"].max() - 1e-9, np.nan, a["pred"])), ("sse", a["sse"][:2]), ("sse", a["sse"][:, :3])):
        np.savez(p, **dict(a, **{k: v}))
        r.append(stopped("cv_9250_3", lambda q: q.update(arrays=RUN.sha256(p)), "choice", "does not hold the rows, folds and finite predictions"))
    p.write_bytes(old)
    ok("... arrays with other folds, rows, shapes or without numbers too", all(r))
    q, em = out / "emulator.npz", (out / "emulator.npz").read_bytes()
    q.write_bytes(em[:-1] + b"x")
    r = [refused(lambda: run("report"), "is not the file with sha256")]
    q.write_bytes(em)
    r.append(stopped("choice", lambda c: c.update(seconds=0), "report", "made from another choice"))
    ok("... the report refuses a frozen file that is not final.json's, and one made from another choice", all(r))
    mf = out / "manifest.json"
    old, r = mf.read_text(), {}
    for what, change in (("key", dict(key="0" * 64)), ("spec", dict(spec=dict(file=RUN.SPEC, sha256="0" * 64))), ("budget", dict(budget="small"))):
        mf.write_text(json.dumps(dict(json.loads(old), **change)))
        r[what] = refused(lambda: run("cv_9250_0"), "changed since the launch")
    for part, name in (("code", "tools/recall_emulator/learners.py"), ("data", D.NPZ), ("versions", "torch"), ("versions", "sklearn"), ("versions", "scipy"),
                       ("design", "variance")):
        m = json.loads(old)
        m[part][name] = "0"
        mf.write_text(json.dumps(m))
        r[name] = refused(lambda: go("manifest", "--out", out, "--study"), f"{part} {name}") and refused(lambda: run("report"), f"{part} {name}")
    mf.write_text(old)
    ok("an edit of code, data, specification or constants, or another library, during a launch stops the jobs that have not started and a later launch", all(
        r.values()), str(r))
    RUN.uncommitted, keep = (lambda root=None: [" M tools/recall_emulator/data.py"]), RUN.uncommitted
    r = all(refused(lambda: go(*v, "--out", out, "--study"), "equal to HEAD):  M tools/recall_emulator/data.py") for v in (("manifest",), ("run", "cv_9250_0"),
                                                                                                                        ("run", "report")))
    RUN.uncommitted = keep
    ok("--study with uncommitted files: refused at the launch and at every job", r)
    ok("... in another folder than the study's: refused; its folder as a development folder: refused; a small budget: refused",
       refused(lambda: go("manifest", "--out", out.parent / "x", "--study"), "writes to")
       and refused(lambda: go("manifest", "--out", out / "x", "--seeds", 9201), "may not write") and refused(lambda: run_dev(go, out), "may not write")
       and refused(lambda: go("manifest", "--out", out, "--study", "--budget", "small"), "full budget"))


def run_dev(go, out):
    go("run", "cv_9250_0", "--out", out)


def whole(md: str) -> bool:
    """Every table row has its header's number of cells."""
    n = None
    for line in md.splitlines():
        if line.startswith("|"):
            if n not in (None, line.count("|")):
                return False
            n = line.count("|")
        else:
            n = None
    return "nan" not in md


def t_guards():
    bad = lambda *s: refused(lambda: RUN.check_seeds(s, False), "different numbers from 9200 on")
    ok("development seeds: different ones from 9200 on; the study's 3600-3604, stage 2's 3610-3612, v5.12's 1090-1092 and any other below are refused",
       RUN.check_seeds((9200, 9207), False) == (9200, 9207) and all(bad(*s) for s in ((3600,), (3604, 9200), (3610,), (1090,), (9199,), (9200, 9200), ()))
       and RUN.check_seeds((), True) == (3600, 3601, 3602, 3603, 3604) and refused(lambda: RUN.check_seeds((9200,), True), "the study's seeds"))
    n = RUN.jobs("cv", RUN.SEEDS)
    ok("the study's jobs: five per seed and one on all rows, then one each of choice, final, report", len(n) == 26 and n[-1] == "cv_all"
       and n[:6] == ["cv_3600_0", "cv_3600_1", "cv_3600_2", "cv_3600_3", "cv_3600_4", "cv_3601_0"] and RUN.REPEATS["full"] == 5
       and [RUN.jobs(p, RUN.SEEDS) for p in RUN.PARTS[1:]] == [["choice"], ["final"], ["report"]] and RUN.PARTS == ("cv", "choice", "final", "report"))
    ok("names that are no job: refused", all(refused(lambda: RUN.part_of(v, RUN.SEEDS), "not a job") for v in ("cv_3605_0", "cv_3600_5", "cv_3600_all", "cv_3600", "x", "")))
    for f in ("figs/recall/s19", "figs/recall/s19/select", "figs/recall/s19/other/deeper", "FIGS/recall/S19/select"):
        ok(f"a development folder {f}: refused", refused(lambda: RUN.check_launch(RUN.ROOT / f, False), "may not write"))
    ok("... a neighbour's is not", RUN.check_launch(RUN.ROOT / "figs/recall/s19b", False) is None)
    code = ("import os, sys\nimport numpy, pandas\nfrom tools.recall_emulator import run_v519 as R\nmade_up = os.path.join(sys.argv[1], 'physical_data.csv')\n"
            "with open(made_up, 'w') as f:\n    f.write('1\\n2\\n')\nassert numpy.loadtxt(made_up).tolist() == [1, 2]\nR.no_physical()\n"
            "for f in (made_up, os.fsencode(made_up), 'Physical_x', '/a/panels.csv'):\n    try:\n        open(f)\n        print('opened', f)\n"
            "    except SystemExit as e:\n        print('no physical row' in str(e))\n    except OSError:\n        print('tried', f)\n"
            "for g in (pandas.read_csv, numpy.loadtxt, numpy.fromfile, lambda f: os.open(f, os.O_RDONLY)):\n    try:\n        g(made_up)\n"
            "        print('opened')\n    except SystemExit:\n        print(True)\nprint(open('factory_aggregated.npz', 'rb').read(2) == b'PK')")
    with tempfile.TemporaryDirectory() as td:            # a made-up file of that name: the check does not go near the real one
        out = subprocess.run([sys.executable, "-c", code, td], capture_output=True, text=True, cwd=RUN.ROOT)
    ok("a process of the runner cannot open a file of physical rows, by open, pandas, numpy or os", out.stdout.split() == ["True"] * 9, out.stdout + out.stderr)
    text = {f: (RUN.ROOT / f).read_text() for f in RUN.CODE}
    ok("... main() switches that on, no module names such a file as a source, and only data.py opens a data file", "\n    no_physical()\n    sys.exit(main())"
       in text["tools/recall_emulator/run_v519.py"] and not any("physical_data" in t for t in text.values())
       and [f for f, t in text.items() if "np.load(ROOT / NPZ" in t] == ["tools/recall_emulator/data.py"]
       and all("ROOT / D.NPZ" not in t.replace("sha256(ROOT / D.NPZ)", "") for t in text.values()))
    run = text["tools/recall_emulator/run_v519.py"]
    ok("... the held-out rows have one caller, after the check that a frozen file is there", [f for f, t in text.items() if "held_out(" in t]
       == ["tools/recall_emulator/data.py", "tools/recall_emulator/run_v519.py"] and run.count("held_out(") == 1
       and 'if f["frozen"]:' in run.split("D.held_out(")[0].split("def report_job")[1])


def t_spec():
    """The constants are the specification's: another value in the code is refused."""
    ok("precheck", RUN.precheck() is None)
    other = {
        D: dict(N_TRAIN=[1500], TEST_SHARE=[0.25], SPLIT_STATE=[1], BOX_LO=[np.array([10, 50, 1, 1, 60.0])], BOX_HI=[np.array([16, 100, 3, 3, 100.0])],
                LEVELS=[np.arange(1, 30)]),
        L: dict(MEMBERS=[4], BLEND=[(10.0, 8.0), (12.0, 10.0)], IN_BOX_WEIGHT=[3.0], blend_weight=[lambda t: np.clip((np.asarray(t) - 10) / 10, 0, 1)],
                features=[lambda X, t, f=L.features: f(X, t)[:, :8], lambda X, t, f=L.features: f(X, t) * [1, 1, 1, 1, 1, 1, .1, 1, 1]]),
        C: dict(UPPER=[(15, 30), (14, 29)], LOWER=[(2, 14)], SAFE=[(110, 100)], GAIN=[(85, 100)], REGIONS=[{**C.REGIONS, "theta 1-7": (1, 6)}]),
        V: dict(PERCENTILE=[5.0]), RUN: dict(SEEDS=[(3600, 3601, 3602, 3603), (3600, 3602, 3601, 3603, 3604)], OUTER=[4], INNER=[5])}
    stops = lambda: refused(RUN.precheck, "")
    for mod, name, v in ((m, k, v) for m, d in other.items() for k, vs in d.items() for v in vs):
        with patched((mod, name, v)):
            r = stops()
        ok(f"... {mod.__name__.split('.')[-1]}.{name} = {str(v)[:60]}: refused", r)
    with tempfile.TemporaryDirectory() as td:
        text = (RUN.ROOT / RUN.SPEC).read_text()
        for old, new in (("seeds 3600-3604", "seeds 3600-3603"), ("five outer, four inner", "four outer, four inner"), ("weighted fourfold", "weighted twofold"),
                         ("at least 20 % below", "at least 30 % below"), ("random state 0", "random state 1"), ("tenth percentile", "fifth percentile"),
                         ("<= 1.05 times", "<= 1.10 times"), ("## Question", "## The question")):
            assert old in text
            p = Path(td) / "spec.md"
            p.write_text(text.replace(old, new))
            with patched((RUN, "SPEC", str(p))):
                r = stops()
            ok(f"another specification ({new}): " + ("refused" if old[0] != "#" else "a word without a number changes nothing here (the digest does)"),
               r == (old[0] != "#"))
    d = RUN.design()
    ok("the manifest holds the constants", d["measure"]["gain"] == [80, 100] and d["process"]["bounds"] == [1e-5, 1e5] and d["network"]["patience"] == 30
       and d["variance"]["ridge"] == 1.0 and d["budgets"]["full"]["epochs"] == 200 and d["folds"] == dict(outer=5, inner=4, repeats=dict(full=5, small=2)) and d["measure"]["steps"] == 50)


def t_imports():
    """The runner stands alone, and what a record depends on is digested."""
    code = ("import sys\nfrom tools.recall_emulator import run_v519 as R\nR.precheck()\nR.basis((9200,), 'small', False)\n"
            "print('\\n'.join(m.__file__ for n, m in sys.modules.items() if getattr(m, '__file__', None) and 'recall_emulator' in m.__file__ "
            "or n.split('.')[0] in ('calib', 'torch')))")
    out = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, cwd=RUN.ROOT).stdout.split()
    ok("a launch loads nothing of calib and no torch, only this package; its modules are the ones the manifest digests",
       {Path(f).name for f in out} == {"__init__.py", *(Path(c).name for c in RUN.CODE)}, str(out))
    b, real = RUN.basis((9200, 9201), "small", False), RUN.versions
    with patched((RUN, "versions", lambda: dict(real(), scipy="0.0"))):
        other = RUN.basis((9200, 9201), "small", False)["key"]
    ok("... the key depends on the seeds, the budget, the kind of launch, the versions, the code and the data", len({
        b["key"], RUN.basis((9200, 9202), "small", False)["key"], RUN.basis((9200, 9201), "full", False)["key"], RUN.basis((9200, 9201), "small", True)["key"],
        other}) == 5 and set(b["code"]) == set(RUN.CODE) and all(v == RUN.sha256(RUN.ROOT / k) for k, v in {**b["code"], **b["data"]}.items())
       and set(b["versions"]) == {"python", "numpy", "scipy", "sklearn", "torch"})
    code = ("import json, sys\nimport numpy as np\nfrom tools.recall_emulator import data as D, learners as L\nT = D.training(9200)\n"
            "f, r = L.fit(T.take(np.arange(400)), (9200, 0, 1), 'small')\nprint(r['digest'])")
    two = [subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, cwd=RUN.ROOT, env=dict(os.environ, OMP_NUM_THREADS="1")).stdout.strip()
           for _ in range(2)]
    here = L.fit(D.training(DEV).take(np.arange(400)), (9200, 0, 1), "small")[1]["digest"]
    ok("the same fit in three processes: the same bytes", len(two[0]) == 64 and two[0] == two[1] == here)


GUARDED = ("tools/recall_emulator/learners.py", "tools/recall_emulator/choice.py", RUN.SPEC, D.NPZ)


def sandbox(root: Path, add: bool = True):
    """A repository with small stand-ins for the guarded files and the launcher in a gitignored figs/; returns git."""
    git = lambda *a: subprocess.run(["git", "-C", str(root), "-c", "user.name=t", "-c", "user.email=t@example.invalid", "-c", "commit.gpgsign=false", *a],
                                    capture_output=True, text=True)
    for name, text in ((".gitignore", "figs/\n__pycache__/\n.venv/\ndev*/\ncalls\n"), *((f, "x") for f in GUARDED)):
        (root / name).parent.mkdir(parents=True, exist_ok=True)
        (root / name).write_text(text)
    (root / RUN.LAUNCHER).parent.mkdir(parents=True, exist_ok=True)
    shutil.copy(LAUNCHER, root / RUN.LAUNCHER)
    git("init", "-q")
    git("config", "core.excludesFile", "/dev/null")      # nothing depends on what this machine ignores everywhere
    git("add", "-A")
    if add:
        git("add", "-f", RUN.LAUNCHER)
    git("commit", "-q", "-m", "sandbox")
    return git


def t_committed():
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        ok("no repository: refused", RUN.uncommitted(root)[0].startswith("git status failed"))
        git = sandbox(root, add=False)
        ok("the launcher not added (figs/ is ignored, git status alone is empty): named as not in HEAD", git("status", "--porcelain").stdout == ""
           and RUN.uncommitted(root) == [f"not in HEAD: {RUN.LAUNCHER}"])
        git("add", "-f", RUN.LAUNCHER)
        git("commit", "-q", "-m", "launcher")
        (root / "docs/notes/other.md").write_text("x")
        ok("everything guarded committed: nothing, whatever else is new", RUN.uncommitted(root) == [])
        for name in (*GUARDED, RUN.LAUNCHER):
            f = root / name
            old, seen = f.read_text(), []
            f.write_text(old + "# x")
            seen.append(RUN.uncommitted(root))
            f.unlink()
            seen.append(RUN.uncommitted(root))
            f.write_text(old)
            ok(f"... {name} changed or deleted: named; restored: nothing", all(len(x) == 1 and name in x[0] for x in seen) and RUN.uncommitted(root) == [])
        for f in ("new.py", "x.DS_Store", ".DS_Store.py", ".DS_Store"):
            (root / "tools/recall_emulator" / f).write_text("x")
        ok("... new files in the package are named, Finder's .DS_Store alone is left out", sorted(RUN.uncommitted(root))
           == sorted(f"?? tools/recall_emulator/{f}" for f in ("new.py", "x.DS_Store", ".DS_Store.py")))


STUB = '''#!/bin/bash
echo "$*" >> "$STUB_LOG"
out=""; a=("$@"); for ((i = 0; i < $#; i++)); do [ "${a[$i]}" = --out ] && out=${a[$((i + 1))]}; done
case "$3" in
  manifest) [ -n "$STUB_NO" ] && { echo "manifest said no" >&2; exit 1; }; mkdir -p "$out"; echo x > "$out/manifest.json"; exit 0 ;;
  jobs) case "$4" in cv) for s in 1 2 3 4 5; do for k in 0 1 2 3 4; do echo "cv_${s}_$k"; done; done; echo cv_all ;; *) echo "$4" ;; esac; exit 0 ;;
esac
[ "$4" = "$STUB_FAIL" ] && exit 3
sleep 0.02
echo "end $4" >> "$STUB_LOG"
echo x > "$out/$4.json"
'''


def t_launcher():
    cv = [*(f"cv_{s}_{k}" for s in range(1, 6) for k in range(5)), "cv_all"]
    parts = [cv, ["choice"], ["final"], ["report"]]
    every = [n for p in parts for n in p]
    with tempfile.TemporaryDirectory() as td:
        root = Path(td).resolve()
        git = sandbox(root)
        (root / ".venv/Scripts").mkdir(parents=True)
        py = root / ".venv/Scripts/python"
        py.write_text(STUB, encoding="utf-8")
        py.chmod(0o755)
        calls = root / "calls"

        def go(fail="", no="", **env):
            base = dict({k: v for k, v in os.environ.items() if not k.startswith("BRPC_")}, STUB_FAIL=fail, STUB_NO=no, STUB_LOG=str(calls))
            return subprocess.run(["/bin/bash", str(root / RUN.LAUNCHER)], capture_output=True, text=True, env=dict(base, **env))
        out, log, mod = root / RUN.DIR, root / "figs/recall/logs/s19_v519_select.log", "-m tools.recall_emulator.run_v519"
        there = lambda d=None: {p.stem for p in (d or out).glob("*.json")} - {"manifest"}
        r = go(fail="cv_3_2", BRPC_V519_WORKERS="3")
        ok("a failed job: logged, MISSING, exit code 1; the other jobs of its part are there, no later part starts", r.returncode == 1
           and there() == {*cv} - {"cv_3_2"} and "DONE cv_3_2 rc=3" in log.read_text() and log.read_text().count("MISSING") == 1
           and "PART choice" not in log.read_text(), r.stderr)
        t, n0 = (out / "cv_1_0.json").stat().st_mtime_ns, len(calls.read_text().splitlines())
        r = go()
        text, new = log.read_text(), calls.read_text().splitlines()[n0:]
        head = git("rev-parse", "HEAD").stdout.strip()
        ran = [c.split()[3] for c in new if " run " in c]
        ok("... launched again: only what is missing runs, exit code 0; START with commit, 0 uncommitted files, 6 workers by default", r.returncode == 0
           and there() == set(every) and (out / "cv_1_0.json").stat().st_mtime_ns == t and ran == ["cv_3_2", "choice", "final", "report"]
           and f"commit {head} dirty 0 workers 6" in text and f"commit {head} dirty 0 workers 3" in text and "DEVELOPMENT" not in text
           and text.count("ALLDONE") == 2)
        ok("... every job with --study into the study's folder, the manifest first", new[0] == f"{mod} manifest --out {RUN.DIR} --study"
           and all(c == f"{mod} run {c.split()[3]} --out {RUN.DIR} --study" for c in new if " run " in c))
        dev = root / "dev"
        n0 = len(calls.read_text().splitlines())
        (root / "tools/recall_emulator/new.py").write_text("x")
        (root / "tools/recall_emulator/.DS_Store").write_text("x")
        r = go(BRPC_V519_SEEDS="9200 9201", BRPC_V519_OUT=str(dev), BRPC_V519_WORKERS="4")
        new = calls.read_text().splitlines()[n0:]
        starts, ends = ({c.split()[k]: i for i, c in enumerate(new) if c.startswith(w)} for k, w in ((3, f"{mod} run"), (1, "end")))
        order = all(max(ends[n] for n in a) < min(starts[n] for n in b) for a, b in zip(parts, parts[1:]))
        dlog = (dev / "s19_v519_select.log").read_text()
        ok("a development launch: its seeds, folder and log, the small budget, no --study, marked DEVELOPMENT, uncommitted files counted; a part starts after "
           "the last job of the part before has ended", r.returncode == 0 and there(dev) == set(every) and order
           and new[0] == f"{mod} manifest --out {dev} --seeds 9200 9201 --budget small" and not any("--study" in c for c in new) and log.read_text() == text
           and "dirty 1 workers 4 DEVELOPMENT seeds 9200 9201 budget small" in dlog
           and [v.split()[1] for v in dlog.splitlines() if v.startswith("PART")] == list(RUN.PARTS))
        r = go(BRPC_V519_SEEDS="9200", BRPC_V519_OUT=str(root / "dev3"), BRPC_V519_BUDGET="full")
        ok("... with the full budget on request", r.returncode == 0 and any(c.endswith("--seeds 9200 --budget full") for c in calls.read_text().splitlines()))
        state = lambda: (log.read_text(), sorted(p.name for p in root.iterdir()), sum(" run " in c for c in calls.read_text().splitlines()))
        s = state()
        for env, w in ((dict(BRPC_V519_SEEDS="9200"), "together"), (dict(BRPC_V519_OUT=str(root / "dev2")), "together"),
                       (dict(BRPC_V519_BUDGET="small"), "development runs only"), (dict(BRPC_V519_WORKERS="0"), "WORKERS 0"),
                       (dict(BRPC_V519_WORKERS="two"), "WORKERS two")):
            r = go(**env)
            ok(f"... {' '.join(f'{k}={v}' for k, v in env.items()).replace(str(root), '.')}: refused, nothing started", r.returncode == 1 and w in r.stderr
               and "Nothing started" in r.stderr and state() == s)
        r = go(no="1")
        ok("... a refusal of the manifest step (seeds, folder, committed files, precheck, other code): its words shown, nothing started", r.returncode == 1
           and "manifest said no" in r.stderr and "Nothing started" in r.stderr and state() == s)


def t_noise():
    """noise_v519 on 240 rows with networks of two epochs: its sums against the mixed curves themselves."""
    from . import noise_v519 as N
    w, kept, real = DEV + 99, {}, N.train_many

    def quick(fits, seed, epochs=200):
        kept[tuple(seed)] = real(fits, seed, 2)
        return kept[tuple(seed)]
    rows = few(N.world(w), 8)
    with patched((N, "train_many", quick), (N, "world", lambda _: rows), (C, "STEPS", N.STEPS),
                 (N, "KINDS", {"everywhere": (1.0, 0.5), "above 14 min": (0.35,), "ensemble": (0.6,)})):
        got = {(c["design"], c["kind"], c["factor"]): c for c in N.simulate(w)["cases"]}
        minutes, n = C.minutes(), len(rows.y)
        T, common = len(minutes), D.Scale.fit(rows.y)
        y, box = common.of(rows.y), D.in_box(rows.X)
        g = np.array([common.of(D.artificial(np.tile(x, (T, 1)), minutes, w, noise=0.0)) for x in rows.X])
        outer = [RUN.outer_folds(rows, 10 * w + o) for o in range(5)]

        def curves(inside, out, weights, kind, factor) -> np.ndarray:
            """[candidates, rows left out, T]: the network, then g + a (h - g)"""
            a = np.array([1 + (factor - 1) * (1.0 if kind == "everywhere" else min(max(t - 14, 0), 1)) for t in minutes])
            h = [N.curves(v[0], *N.prepared(rows.take(inside))[2:], common, rows.X[out], minutes) for v in weights]
            return np.array([h[0], *(g[out] + a * (q - g[out]) for q in ([np.mean(h[1:], axis=0)] if kind == "ensemble" else h[1:]))])

        def judge(parts) -> dict:
            """The measures from [(rows left out, their curves)], by loops over the rows."""
            size, seen = len(parts[0][1]), np.sort(np.concatenate([out for out, _ in parts]))
            pred, sse = np.empty((size, n)), np.zeros((size, 30, T))
            for out, f in parts:
                for q, i in enumerate(out):
                    pred[:, i] = f[:, q, int(round((rows.theta[i] - 1) * N.STEPS))]
                    sse[:, int(rows.theta[i]) - 1] += (4.0 if box[i] else 1.0) * (y[i] - f[:, q]) ** 2
            return C.measures(rows.X[seen], rows.theta[seen], y[seen], pred[:, seen], sse)
        ratios = lambda sets: [v["value"] / v["reference"] for v in C.outer_check(C.pool(sets))["conditions"]]
        far, picks = 0.0, True
        for (design, kind, factor), c in got.items():
            if design == "study":                        # candidate 2 and the network in the first seed's outer folds
                parts = [(np.flatnonzero(outer[0] == k), curves(np.flatnonzero(outer[0] != k), np.flatnonzero(outer[0] == k), kept[w, 1, 0][20 * k:20 * k + 4],
                                                                kind, factor)[[1, 0]]) for k in range(5)]
                far = max(far, np.abs(np.array(ratios([judge(parts)])) - c["one"][0]).max())
        apart = 0
        for kind, factor in (("everywhere", 1.0), ("ensemble", 0.6)):
            five, one = (got[d, kind, factor]["picks"] for d in ("study", "single"))
            differ = [q for q in range(25) if five[q] != one[q]]
            apart += len(differ)
            for o, k in {divmod(q, 5) for q in (14, *differ[:1])}:                                          # a fixed outer fold, one where the designs differ
                inside, sets = np.flatnonzero(outer[o] != k), []
                for r in range(5):
                    fold, parts = RUN.inner_folds(rows.take(inside), 10 * w + o, k, r), []
                    for j in range(4):
                        m = ((o * 5 + k) * 5 + r) * 4 + j
                        parts.append((inside[fold == j], curves(inside[fold != j], inside[fold == j], kept[w, 0, m // 50 * 50][m % 50 * 4:m % 50 * 4 + 4],
                                                                kind, factor)))
                    sets.append(judge(parts))
                picks &= [five[5 * o + k], one[5 * o + k]] == [C.choose(C.pool(sets))["chosen"], C.choose(C.pool(sets[:1]))["chosen"]]
    ok("the simulation of the outer check: its ratios are those of the mixed curves themselves", far < 1e-9, str(far))
    ok("... and so are its choices, from five cross-validations and from one, which are not all the same", picks and apart > 0, f"{apart} differ")
    size = {d: (len(c["picks"]), len(c["one"])) for (d, *_), c in got.items()}
    ok("... its designs: 25 choices and five sets, the choices of one partition only in the third; without a choice the first two are the same numbers",
       size == dict(study=(25, 5), single=(25, 5), partition=(5, 5)) and all(
           got[("study", *k)]["fixed"] == got[("single", *k)]["fixed"] and got[("study", *k)]["picks"][:5] == got[("partition", *k)]["picks"]
           for k in (("everywhere", 0.5), ("ensemble", 0.6))))
    A, B = (np.column_stack([r.X, r.theta]).T for r in (N.world(w), D.training(DEV)))
    n = [np.unique(v, return_counts=True)[1] for v in A]
    ok("... a design is as the real one: 1,600 rows, the same whole numbers, each equally often, the two ends half as often", A.shape == B.shape and all(
        np.array_equal(np.unique(a), np.unique(b)) and np.abs(c - 1600 / (len(c) - 1) * np.r_[0.5, np.ones(len(c) - 2), 0.5]).max() < 2
        for a, b, c in zip(A, B, n)))


def t_smoke():
    d = os.environ.get("BRPC_V519_SMOKE")
    if not d:
        print("SKIP  t_smoke: set BRPC_V519_SMOKE to the folder of a development launch")
        return
    d, m = Path(d), RUN.read_manifest(d, False)
    rec, rows = {n: json.loads((d / f"{n}.json").read_text()) for n in m["jobs"]}, D.training(m["seeds"][0])
    ok(f"a development launch of the launcher: {len(rec)} jobs there, all on artificial responses", len(rec) == 5 * len(m["seeds"]) + 4
       and all(r["development"] for r in rec.values()) and all(rec[n]["artificial"] for n in RUN.jobs("cv", m["seeds"])))
    y, w, grid = D.Scale.fit(rows.y).of(rows.y), np.where(D.in_box(rows.X), 4.0, 1.0), C.minutes()
    s, k = m["seeds"][0], 2
    a, outer = dict(np.load(d / f"cv_{s}_{k}.npz")), RUN.outer_folds(rows, s)
    out, fit = np.flatnonzero(outer == k), L.fit(rows.take(outer != k), (s, k, 0, 4), m["budget"])
    ok("... one refit again: the same bytes, and its predictions of the outer fold", fit[1]["digest"] == rec[f"cv_{s}_{k}"]["fits"][-1]["digest"]
       and near(a["pred_out"][2], fit[0].scale.to(D.Scale.fit(rows.y), fit[0].predict(rows.X[out], rows.theta[out])[3]), 1e-9))
    level = out[rows.theta[out] == 21]
    p = L.curves(fit[0], rows.X[level], grid, D.Scale.fit(rows.y))
    ok("... its squared errors at 21 min by loops over rows and grid points", near(a["sse_out"][3, 20], [math.fsum(
        w[i] * (y[i] - p[4][q, t]) ** 2 for q, i in enumerate(level)) for t in range(len(grid))], 1e-9))
    text = (d / "select.md").read_text()
    ok("... its report is whole and says that the responses are artificial; the log holds no number of a result", whole(text) and "ARTIFICIAL" in text
       and all(v.split()[0] in ("START", "PART", "DONE", "ALLDONE") for v in (d / "s19_v519_select.log").read_text().splitlines()))


TESTS = (t_rows, t_folds, t_inputs, t_network, t_process, t_evaluate, t_measure, t_choice, t_leak, t_variance, t_frozen, t_runner, t_guards, t_spec, t_imports,
         t_committed, t_launcher, t_noise, t_smoke)


def main(argv=None) -> int:
    RUN.no_physical()
    t0, names = time.perf_counter(), list(sys.argv[1:] if argv is None else argv)
    for fn in TESTS:
        if not names or fn.__name__ in names:
            t1 = time.perf_counter()
            fn()
            print(f"      {fn.__name__} {time.perf_counter() - t1:.0f} s", flush=True)
    print(f"{'all' if not names else 'the named'} checks passed ({time.perf_counter() - t0:.0f} s)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
