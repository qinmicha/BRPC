"""The four candidates of v5.19, stage 1 (specification docs/notes/v519_spec.md).  fit() is given the training rows of one fit and nothing else; the
input means and sds, the response scale, the networks (their early stopping rows too) and the Gaussian process all come from these rows.

  1  the frozen network's recipe, refitted: network 6-128-64-32-1 on (W, R, M1, M2, Q, theta)
  2  the mean of five networks 9-128-64-32-1 on these six and 100 / theta, 10 W / (M1 theta), 10 W / (M2 theta)
  3  a Gaussian process on the same nine: constant x Matern-5/2 with one length scale per input + white noise
  4  (1 - g) x (2) + g x (3), g = 3 u^2 - 2 u^3, u = clip((theta - 10) / 10, 0, 1), theta = the value the curve is evaluated at

Inputs: minus the mean, divided by the population sd.  Response: data.Scale of the rows; the mean of 2 and the blend are taken on this scale.

THE NETWORK RECIPE (calib/run_plantSim_v3_std.py: init_pipeline and NNModelTorchStd.fit; the shapes in nn_std.bundle.joblib are its 128-64-32): 10 %
of the training rows, drawn at random, stop the training and are not trained on; ReLU, PyTorch's default initial weights, single precision; AdamW,
learning rate 1e-3, weight decay 1e-6, mean squared error, batches of 128 in a new random order every epoch, the last smaller one kept; at most 200
epochs, stopped when the validation error has not fallen by more than 1e-6 for 30 epochs in a row; the weights of the best epoch.  The input scaling
is fitted before the 10 % are drawn, as there.  The same function trains the five networks of candidate 2.
NOT RECORDED for the frozen file, and chosen here: PyTorch's seed (the code sets none before training: initial weights and batch order cannot be
reproduced; here one number per network, seed_of(), seeds both PyTorch and the draw of the 10 %, for which the recipe has 0); the device (the file
holds CUDA tensors; here CPU, one thread, deterministic kernels); the versions, the epoch that was kept, and whether 200 epochs (the default) was
used.

THE GAUSSIAN PROCESS (tools/diag_emulator_bias.py): start and bounds as there, constant 1, length scales 3, noise variance 1e-3, all between 1e-5 and
1e5, one L-BFGS-B run on the log marginal likelihood in the logs, 1e-10 added to the diagonal; the numbers are scikit-learn's, computed about three
times faster (the checks compare them).  BOUND HANDLING, decided without looking at any score: the bounds stay the diagnostic's, and a value that ends
at one is kept and recorded (at_bound), never moved, refitted or restarted.  For the noise variance the lower bound 1e-5 (0.3 % of the response's sd)
is then a numerical nugget and not an estimate.  It is not free of effect: on artificial responses without noise a bound of 1e-7 moved the predictions
at 15-30 min by .001 sd of the response, but by .1 to .3 over all theta, and there it was the better one; it also left the matrix singular to double
precision (reciprocal condition 2e-16 against 2e-11), so it is no alternative.  The process's own variance is not used anywhere (variance.py has the
emulator's).  A length scale at its upper bound switches its input off.  Every fit records the reciprocal condition number and the largest residual of
K a = y; above RESIDUAL = 1e-3, 0.1 % of the response's sd, the job stops: rounding alone reaches 2e-5 at the worst corner of the bounds with smooth
responses, 6e-4 with white noise."""
from __future__ import annotations

import hashlib
import math
from typing import Dict, NamedTuple, Optional, Sequence

import numpy as np

from .data import LEVELS, Rows, Scale, in_box

CANDIDATES = (1, 2, 3, 4)
NAMES = {1: "network recipe, refitted", 2: "five networks, nine features", 3: "Gaussian process, nine features", 4: "blend of 2 and 3"}
HIDDEN = (128, 64, 32)
VAL_SHARE, BATCH, LR, DECAY, PATIENCE, MARGIN = 0.10, 128, 1e-3, 1e-6, 30, 1e-6
MEMBERS = 5
BLEND = (10.0, 10.0)                                     # u = clip((theta - 10) / 10, 0, 1)
GP_START, GP_BOUNDS, JITTER, RESIDUAL = dict(constant=1.0, length=3.0, noise=1e-3), (1e-5, 1e5), 1e-10, 1e-3
BUDGETS = dict(full=dict(epochs=200, gp_iterations=15000), small=dict(epochs=30, gp_iterations=6))     # small: development only
FIT_TAG = 5191                                           # seed_of
IN_BOX_WEIGHT = 4.0


# ------------------------------------------------------------------------------------------------------------ inputs
def features(X, theta) -> np.ndarray:
    """[n, 9]; the first six are the recipe's inputs."""
    X, t = np.asarray(X, float), np.asarray(theta, float)
    return np.column_stack([X, t, 100.0 / t, 10.0 * X[:, 0] / (X[:, 2] * t), 10.0 * X[:, 0] / (X[:, 3] * t)])


def blend_weight(theta) -> np.ndarray:
    """The Gaussian process's share in candidate 4."""
    u = np.clip((np.asarray(theta, float) - BLEND[0]) / BLEND[1], 0.0, 1.0)
    return 3.0 * u ** 2 - 2.0 * u ** 3


def seed_of(key: Sequence[int], member: int) -> int:
    """The seed of a network: key = the numbers of the fit (run_v519), member 0 = candidate 1, 1 .. 5 = candidate 2."""
    return int(np.random.SeedSequence([FIT_TAG, *(int(v) for v in key), int(member)]).generate_state(1)[0])


# ------------------------------------------------------------------------------------------------------------ networks
def epoch_order(torch, n: int):
    """The order of the rows in one epoch, from PyTorch's global generator as DataLoader(shuffle=True) takes it (two numbers, then a permutation)."""
    draw = lambda: int(torch.empty((), dtype=torch.int64).random_())
    draw()
    return torch.randperm(n, generator=torch.Generator().manual_seed(draw()))


def train_network(Z, u, seed: int, epochs: int) -> tuple:
    """(weights ((W, b), ..), record) of the recipe (module text) on standardised inputs Z and responses u."""
    import torch
    from sklearn.model_selection import train_test_split
    torch.set_num_threads(1)
    torch.use_deterministic_algorithms(True)
    a, b = train_test_split(np.arange(len(u)), test_size=VAL_SHARE, random_state=seed, shuffle=True)
    ten = lambda v: torch.from_numpy(np.asarray(v, np.float32))
    x, y, xv, yv = ten(np.asarray(Z)[a]), ten(np.asarray(u)[a]), ten(np.asarray(Z)[b]), ten(np.asarray(u)[b])
    torch.manual_seed(seed)
    layers, widths = [], (x.shape[1], *HIDDEN, 1)
    for p, q in zip(widths[:-1], widths[1:]):
        layers += [torch.nn.Linear(p, q), torch.nn.ReLU()]
    net = torch.nn.Sequential(*layers[:-1])
    opt, mse = torch.optim.AdamW(net.parameters(), lr=LR, weight_decay=DECAY), torch.nn.functional.mse_loss
    best, best_epoch, kept, bad = math.inf, 0, None, 0
    for epoch in range(1, epochs + 1):
        for i in epoch_order(torch, len(a)).split(BATCH):
            opt.zero_grad()
            mse(net(x[i]).squeeze(-1), y[i]).backward()
            opt.step()
        with torch.no_grad():
            v = mse(net(xv).squeeze(-1), yv).item()
        if v < best - MARGIN:
            best, best_epoch, bad = v, epoch, 0
            kept = [p.detach().numpy().copy() for p in net.parameters()]
        else:
            bad += 1
        if bad >= PATIENCE:
            break
    if kept is None:
        raise SystemExit("recall_emulator: a network's validation error is not a finite number")
    return tuple(zip(kept[0::2], kept[1::2])), dict(seed=seed, epochs=epoch, best_epoch=best_epoch, validation_mse=best, validation_rows=len(b))


def forward(weights, Z, chunk: int = 4096) -> np.ndarray:
    """The network at standardised inputs, in double precision."""
    Z, out = np.asarray(Z, float), np.empty(len(Z))
    layers = [(W.astype(float).T, b.astype(float)) for W, b in weights]
    for s in range(0, len(Z), chunk):
        h = Z[s:s + chunk]
        for k, (W, b) in enumerate(layers):
            h = h @ W + b
            if k < len(layers) - 1:
                np.maximum(h, 0.0, out=h)
        out[s:s + chunk] = h[:, 0]
    return out


# ------------------------------------------------------------------------------------------------------------ Gaussian process
class GP(NamedTuple):
    """Z [n, 9] standardised training inputs; p = log (constant, nine length scales, noise variance); a = K^-1 y."""
    Z: np.ndarray
    p: np.ndarray
    a: np.ndarray

    def predict(self, Z, chunk: int = 256) -> np.ndarray:
        """k(Z, training inputs) a; the arrays of a chunk are used again for the next one (faster, same numbers)."""
        C, length = math.exp(self.p[0]), np.exp(self.p[1:-1])
        A, B = np.asarray(Z, float) / length, self.Z / length
        a2, b2, out = (A * A).sum(1), (B * B).sum(1), np.empty(len(A))
        one, two, three = (np.empty((min(chunk, len(A)), len(B))) for _ in range(3))
        for s in range(0, len(A), chunk):
            n = len(A[s:s + chunk])
            r = root5(A[s:s + chunk], B, a2[s:s + chunk], b2, one[:n])
            f = np.multiply(r, 1.0 / 3.0, out=two[:n])   # (1 + r + r^2 / 3) exp(-r)
            f += 1.0
            f *= r
            f += 1.0
            e = np.negative(r, out=three[:n])
            f *= np.exp(e, out=e)
            out[s:s + chunk] = C * (f @ self.a)
        return out


def root5(A, B, a2, b2, out=None) -> np.ndarray:
    """sqrt(5) x the distances between the rows of A and B; a2, b2 their squared lengths."""
    d = np.matmul(A, B.T, out=out)
    d *= -2.0
    d += a2[:, None]
    d += b2
    np.maximum(d, 0.0, out=d)
    d *= 5.0
    return np.sqrt(d, out=d)


def gp_matrix(p, Z) -> tuple:
    """(K with noise and jitter, its signal part, r = sqrt(5) x distances, the scaled inputs A)"""
    C, noise, A = math.exp(p[0]), math.exp(p[-1]), Z / np.exp(p[1:-1])
    a2 = (A * A).sum(1)
    r = root5(A, A, a2, a2)
    np.fill_diagonal(r, 0.0)
    S = C * (1.0 + r + r * r / 3.0) * np.exp(-r)
    K = S.copy()
    K.flat[::len(K) + 1] += noise + JITTER
    return K, S, r, A


def gp_objective(p, Z, u) -> tuple:
    """(-log marginal likelihood, its gradient) at p.  With W = a a' - K^-1 the derivative by a parameter q is tr(W dK/dq) / 2; for log length scale j
    dK/dq = C (5 / 3) (1 + r) exp(-r) x (squared scaled difference in input j)."""
    from scipy.linalg import cho_solve, cholesky
    from scipy.linalg.lapack import dpotri
    K, S, r, A = gp_matrix(p, Z)
    try:
        L = cholesky(K, lower=True, check_finite=False)
    except np.linalg.LinAlgError:                        # as scikit-learn: this point is infinitely bad
        return math.inf, np.zeros(len(p))
    a = cho_solve((L, True), u, check_finite=False)
    f = 0.5 * float(u @ a) + float(np.log(np.diag(L)).sum()) + 0.5 * len(u) * math.log(2.0 * math.pi)
    W = np.tril(dpotri(L, lower=1)[0])
    W += np.tril(W, -1).T
    W = np.outer(a, a) - W
    B = W * (math.exp(p[0]) * (5.0 / 3.0) * (1.0 + r) * np.exp(-r))
    g = np.empty(len(p))
    g[0] = 0.5 * float((W * S).sum())
    g[1:-1] = (A * A).T @ B.sum(1) - ((B @ A) * A).sum(0)
    g[-1] = 0.5 * math.exp(p[-1]) * float(np.trace(W))
    return f, -g


def fit_gp(Z, u, iterations: int) -> tuple:
    """(GP, record)"""
    from scipy.linalg import cho_solve, cholesky
    from scipy.linalg.lapack import dpocon
    from scipy.optimize import minimize
    Z, u = np.asarray(Z, float), np.asarray(u, float)
    d, bounds = Z.shape[1], tuple(math.log(v) for v in GP_BOUNDS)
    start = np.log([GP_START["constant"], *[GP_START["length"]] * d, GP_START["noise"]])
    o = minimize(gp_objective, start, args=(Z, u), method="L-BFGS-B", jac=True, bounds=[bounds] * (d + 2), options=dict(maxiter=iterations))
    K = gp_matrix(o.x, Z)[0]
    try:
        L = cholesky(K, lower=True, check_finite=False)
    except np.linalg.LinAlgError:
        raise SystemExit("recall_emulator: the Gaussian process's covariance matrix is not positive definite")
    a = cho_solve((L, True), u, check_finite=False)
    residual = float(np.abs(K @ a - u).max())
    if not residual <= RESIDUAL:
        raise SystemExit(f"recall_emulator: K a = y is solved to {residual:.2g} only (limit {RESIDUAL})")
    names = ("constant", *(f"length_{j + 1}" for j in range(d)), "noise")
    ends = {n: ("lower", "upper")[int(v > 0)] for n, v in zip(names, o.x) if min(abs(v - bounds[0]), abs(v - bounds[1])) < 1e-6}
    return GP(Z, o.x.copy(), a), dict(
        parameters={n: float(v) for n, v in zip(names, np.exp(o.x))}, at_bound=ends, iterations=int(o.nit), evaluations=int(o.nfev),
        converged=bool(o.success), message=str(o.message), log_marginal_likelihood=-float(o.fun),
        reciprocal_condition=float(dpocon(L, float(np.abs(K).sum(0).max()), uplo="L")[0]), residual=residual)


# ------------------------------------------------------------------------------------------------------------ one fit
class Fit(NamedTuple):
    """What one fit has learned.  nn: candidate 1, nets: the networks of 2, gp: 3; what was not asked for is None."""
    scale: Scale
    mean: np.ndarray                                     # of the nine inputs
    sd: np.ndarray
    nn: Optional[tuple]
    nets: Optional[tuple]
    gp: Optional[GP]

    def parts(self, X, theta) -> Dict[int, np.ndarray]:
        """{1, 2, 3: predictions on the fit's own scale} at the pairs (X[i], theta[i]), for what was fitted."""
        Z, out = (features(X, theta) - self.mean) / self.sd, {}
        if self.nn is not None:
            out[1] = forward(self.nn, Z[:, :6])
        if self.nets is not None:
            out[2] = np.mean([forward(w, Z) for w in self.nets], axis=0)
        if self.gp is not None:
            out[3] = self.gp.predict(Z)
        return out

    def predict(self, X, theta) -> Dict[int, np.ndarray]:
        """The same and the blend (candidate 4)."""
        p = self.parts(X, theta)
        if 2 in p and 3 in p:
            g = blend_weight(theta)
            p[4] = (1.0 - g) * p[2] + g * p[3]
        return p

    def digest(self) -> str:
        """sha256 of every number the predictions depend on."""
        h = hashlib.sha256(np.array(self.scale).tobytes() + self.mean.tobytes() + self.sd.tobytes())
        for w in (self.nn or ()), *(self.nets or ()):
            for v in w:
                h.update(v[0].tobytes() + v[1].tobytes())
        for v in self.gp or ():
            h.update(v.tobytes())
        return h.hexdigest()


def fit(rows: Rows, key: Sequence[int], budget: str = "full", which: Sequence[int] = (1, 2, 3)) -> tuple:
    """(Fit, record) on these rows; which: the parts to fit (the blend needs 2 and 3)."""
    b, F = BUDGETS[budget], features(rows.X, rows.theta)
    scale, mean, sd = Scale.fit(rows.y), F.mean(0), F.std(0)
    Z, u, rec = (F - mean) / sd, scale.of(rows.y), dict(rows=len(rows.y), key=[int(v) for v in key], scale=list(scale))
    nn = nets = gp = None
    if 1 in which:
        nn, rec["nn"] = train_network(Z[:, :6], u, seed_of(key, 0), b["epochs"])
    if 2 in which:
        nets, rec["nets"] = zip(*(train_network(Z, u, seed_of(key, m), b["epochs"]) for m in range(1, MEMBERS + 1)))
    if 3 in which:
        gp, rec["gp"] = fit_gp(Z, u, b["gp_iterations"])
    f = Fit(scale, mean, sd, nn, nets, gp)
    return f, dict(rec, digest=f.digest())


# ------------------------------------------------------------------------------------------------------------ predictions of rows a fit has not seen
def curves(f: Fit, X, minutes, to: Scale) -> Dict[int, np.ndarray]:
    """{candidate: [n, T]} predictions for every input X[i] at every theta of the grid, on the scale `to`."""
    n, T = len(X), len(minutes)
    p = f.predict(np.repeat(np.asarray(X, float), T, axis=0), np.tile(np.asarray(minutes, float), n))
    return {c: f.scale.to(to, v).reshape(n, T) for c, v in p.items()}


def evaluate(f: Fit, rows: Rows, common: Scale, minutes, chunk: int = 16) -> tuple:
    """(predictions [4, n] at the rows' own theta; squared errors [4, 30, T] of the curves, summed over the rows of each theta level with weight 4
    inside the physical box and 1 outside), both on the common scale."""
    y, w = common.of(rows.y), np.where(in_box(rows.X), IN_BOX_WEIGHT, 1.0)
    p = f.predict(rows.X, rows.theta)
    pred = np.array([f.scale.to(common, p[c]) for c in CANDIDATES])
    sse = np.zeros((len(CANDIDATES), len(LEVELS), len(minutes)))
    level = np.searchsorted(LEVELS, rows.theta)
    for s in range(0, len(y), chunk):
        e = slice(s, s + chunk)
        for k, v in curves(f, rows.X[e], minutes, common).items():
            np.add.at(sse[k - 1], level[e], w[e, None] * (y[e, None] - v) ** 2)
    if not (np.isfinite(pred).all() and np.isfinite(sse).all()):
        raise SystemExit("recall_emulator: a prediction is not a finite number: a defect, not a result")
    return pred, sse
