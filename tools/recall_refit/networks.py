"""The emulators of v5.20 (specification docs/notes/v520_spec.md, binding).

    A   the file in use, calib/recall/dim_real.PlantSimEmulator with nn_std.bundle.joblib; the reference
    B   A plus v5.7's correction d(theta) = a h(theta), five versions (streams.corrections); descriptive
    C   the refits, primary: networks of the recorded recipe, each an emulator of its own; their predictions are never averaged in C
    D   the mean prediction of the refits; E the mean of the networks on v5.19's nine features; both descriptive

ONE INTERFACE, A's own: y_sim(x_s, theta_s) -> [M, N], x_s and theta_s standardised by A, the result on A's standardised response.  A refit IS
PlantSimEmulator with other weights (refit): the same class, transforms, single precision and call.  E gets its raw inputs back from x_s and theta_s
(as v5.19's frozen interface does) and is v5.19's learners.Fit.

TRAINING.  Rows: the 1,600 of the recorded split, inputs and responses as the recorded pipeline (calib/run_plantSim_v3_std.init_pipeline) hands them to
the training, which is A's x_s, theta_s and y_s: same_transforms() verifies that the constants fitted to these rows are A's, bit for bit.  The recipe:
v5.19's learners.train_network, bit for bit NNModelTorchStd.fit.  That function has ONE number for PyTorch (initial weights, order of the batches) and
for the draw of the 160 validation rows.  C needs two, the training seed for PyTorch and the recorded 0 for the rows (torch_seed); E keeps v5.19's
convention, its one number for both.
Development: the responses are A's own curve + 0.10 e at the same inputs (rows), so no development network has learned from the simulator's responses."""
from __future__ import annotations

import contextlib
import copy
import hashlib
import io
from pathlib import Path
from typing import Dict, NamedTuple, Optional, Sequence

import numpy as np

from calib.recall import dim_real as R
from tools.recall_emulator import choice as CH
from tools.recall_emulator import data as DA
from tools.recall_emulator import learners as L
from tools.recall_emulator.frozen import old_transforms

REFIT, NINE = "refit", "nine"                            # the kinds of networks: six inputs (C), nine features (E)
SPLIT = 0                                                # random state of the recorded validation split
EPOCHS = L.BUDGETS["full"]["epochs"]
NOISE = R.SIGMA_PLANT
TAG = 520                                                # default_rng([TAG, 1, number]): the artificial responses of the simulator rows
BANDS = ((1, 7), (8, 14), (15, 30), (17, 30))            # theta, both ends included: residuals of the diagnostics
MOVED = ((1, 14), (15, 29), (17, 29))                    # ... and displacements (at 30 min the curves end)


def fail(msg: str) -> None:
    raise SystemExit(f"recall_refit: {msg}")


# ------------------------------------------------------------------------------------------------------------ rows
def own(emu, X, theta) -> np.ndarray:
    """The emulator at the rows' own theta (raw inputs, minutes)."""
    e = R.emulator()
    levels, at = np.unique(theta, return_inverse=True)
    return emu.y_sim(e.x_s(X), e.theta_s(levels))[at, np.arange(len(at))]


def rows(artificial: Optional[int] = None) -> tuple:
    """(the 1,600 simulator rows, their standardised responses [1600]).  artificial: a development run's number (module text)."""
    r = DA.training()
    u = R.emulator().y_s(r.y)
    if artificial is not None:
        u = own(R.emulator(), r.X, r.theta) + NOISE * np.random.default_rng([TAG, 1, int(artificial)]).standard_normal(len(u))
    return r, u


def same_transforms(r: DA.Rows) -> None:
    """Stops unless the recorded pipeline's constants, fitted to these rows, are those A uses, bit for bit; and the means and sds of the nine
    features' first six are the same up to rounding."""
    e, t, F = R.emulator(), old_transforms(r), L.features(r.X, r.theta)
    a = dict(c=e.c, x_mean=e.xs.mean_, x_sd=e.xs.scale_, theta_mean=e.theta_mu, theta_sd=e.theta_sd, y_mean=e.ys.mean_[0], y_sd=e.ys.scale_[0])
    bad = [k for k, v in a.items() if not np.array_equal(t[k], v)]
    six = [np.append(t["x_mean"], t["theta_mean"]), np.append(t["x_sd"], t["theta_sd"])]
    if bad or not all(np.allclose(v[:6], w, rtol=1e-12, atol=0) for v, w in zip((F.mean(0), F.std(0)), six)):
        fail(f"the transforms of the training rows are not those of the file in use ({', '.join(bad) or 'nine features'})")


# ------------------------------------------------------------------------------------------------------------ networks
class Net(NamedTuple):
    """One trained network.  weights ((W [out, in], b), ..) in single precision; mean, sd of the nine features (E) or None (C: A's transforms)."""
    kind: str
    seed: int
    weights: tuple
    mean: Optional[np.ndarray] = None
    sd: Optional[np.ndarray] = None

    def content(self) -> bytes:
        """The file; equal networks give equal bytes (np.savez stores no date)."""
        a, buffer = dict(kind=self.kind, seed=self.seed), io.BytesIO()
        for k, (W, b) in enumerate(self.weights):
            a.update({f"W{k}": W, f"b{k}": b})
        if self.mean is not None:
            a.update(mean=self.mean, sd=self.sd)
        np.savez(buffer, **a)
        return buffer.getvalue()


def load(path, sha256: str) -> Net:
    """sha256: the digest the file must have (the freeze record's)."""
    try:
        content = Path(path).read_bytes()
    except OSError:
        fail(f"{path} is missing")
    if hashlib.sha256(content).hexdigest() != sha256:
        fail(f"{path} is not the file with sha256 {sha256}")
    with np.load(io.BytesIO(content), allow_pickle=False) as z:
        n = sum(k.startswith("W") for k in z.files)
        return Net(str(z["kind"]), int(z["seed"]), tuple((z[f"W{k}"], z[f"b{k}"]) for k in range(n)), *((z["mean"], z["sd"]) if "mean" in z.files else ()))


@contextlib.contextmanager
def torch_seed(seed: int):
    """Inside, torch.manual_seed(SPLIT) seeds PyTorch with `seed`: train_network(.., SPLIT, ..) then draws the recorded validation rows and has the
    training seed's initial weights and batches.  Stops unless it was called once, with SPLIT."""
    import torch
    real, calls = torch.manual_seed, []
    torch.manual_seed = lambda s: (calls.append(s), real(int(seed)))[1]
    try:
        yield
    finally:
        torch.manual_seed = real
    if calls != [SPLIT]:
        fail(f"the training seeded PyTorch with {calls}, not once with {SPLIT}")


def fit(kind: str, seed: int, r: DA.Rows, u) -> tuple:
    """(Net, record of the training) on the rows and their standardised responses (module text)."""
    if kind == REFIT:
        e = R.emulator()
        with torch_seed(seed):
            w, rec = L.train_network(np.column_stack([e.x_s(r.X), e.theta_s(r.theta)]), u, SPLIT, EPOCHS)
        return Net(kind, int(seed), w), dict(rec, seed=int(seed), split=SPLIT)
    F = L.features(r.X, r.theta)
    mean, sd = F.mean(0), F.std(0)
    w, rec = L.train_network((F - mean) / sd, u, int(seed), EPOCHS)
    return Net(kind, int(seed), w, mean, sd), dict(rec, split=int(seed))


# ------------------------------------------------------------------------------------------------------------ emulators
def refit(net: Net) -> R.PlantSimEmulator:
    """A with the weights of a refit; A itself stays as it is."""
    import torch
    e = copy.copy(R.emulator())
    e.net = copy.deepcopy(e.net)
    e.net.load_state_dict({f"{2 * k}.{n}": torch.from_numpy(v) for k, wb in enumerate(net.weights) for n, v in zip(("weight", "bias"), wb)})
    return e


class Nine:
    """E: the mean of the networks on nine features (v5.19's candidate 2), evaluated by v5.19's learners.Fit."""

    def __init__(self, nets: Sequence[Net]):
        e, a = R.emulator(), nets[0]
        if any(n.kind != NINE or not (np.array_equal(n.mean, a.mean) and np.array_equal(n.sd, a.sd)) for n in nets):
            fail("the networks of E are not all on the same nine features")
        self.fit = L.Fit(DA.Scale(e.c, float(e.ys.mean_[0]), float(e.ys.scale_[0])), a.mean, a.sd, None, tuple(n.weights for n in nets), None)

    def y_sim(self, x_s, theta_s) -> np.ndarray:
        e = R.emulator()
        X = np.asarray(x_s, float).reshape(-1, 5) * e.xs.scale_ + e.xs.mean_
        t = np.clip(np.asarray(theta_s, float).reshape(-1) * e.theta_sd + e.theta_mu, DA.LEVELS[0], DA.LEVELS[-1])          # rounding at the ends
        return self.fit.parts(np.tile(X, (len(t), 1)), np.repeat(t, len(X)))[2].reshape(len(t), len(X))


class Emulators:
    """What a filter job evaluates.  refits {training seed: Net}; nine [Net]; corrections {version: PlantProblem that holds the version's a}.
    names: "A", "B <version>" .., "C <seed>" .., "D", "E" (those there are)."""

    def __init__(self, refits: Optional[Dict[int, Net]] = None, nine: Sequence[Net] = (), corrections: Optional[dict] = None):
        if any(n.kind != REFIT or n.seed != int(s) for s, n in (refits or {}).items()):
            fail("a network of C is not the refit of its training seed")
        self.b, self.c = dict(corrections or {}), {int(s): refit(n) for s, n in (refits or {}).items()}
        self.e = Nine(nine) if nine else None
        self.digests = {f"net_{n.seed}": hashlib.sha256(n.content()).hexdigest() for n in (*(refits or {}).values(), *nine)}   # as the freeze names them
        self.names = ["A", *(f"B {v}" for v in self.b), *(f"C {s}" for s in self.c), *["D"] * bool(self.c), *["E"] * bool(nine)]

    @property
    def refitted(self) -> bool:
        return bool(self.c) or self.e is not None

    def at(self, x_s, theta_s) -> Dict[str, np.ndarray]:
        """{name: [M, N]}.  Shared work: B is A's evaluation plus d(theta) (dim_screen.lik_sim's own sum), D the mean of C's evaluations."""
        out = {"A": R.emulator().y_sim(x_s, theta_s)}
        out.update({f"B {v}": out["A"] + p.corr(theta_s)[:, None] for v, p in self.b.items()})
        out.update({f"C {s}": e.y_sim(x_s, theta_s) for s, e in self.c.items()})
        if self.c:
            out["D"] = np.mean([out[f"C {s}"] for s in self.c], axis=0)
        if self.e is not None:
            out["E"] = self.e.y_sim(x_s, theta_s)
        return out


# ------------------------------------------------------------------------------------------------------------ simulator rows only
def diagnostics(emu: Emulators, r: DA.Rows, u, names: Optional[Sequence[str]] = None, chunk: int = 50) -> Dict[str, dict]:
    """Per emulator, on the 1,600 rows C and E are trained on (tools/diag_frozen_nn.py; the other 400 stay unread): residual u - prediction at the
    row's own theta, by band mean and root mean square; the whole-level displacement of theta of v5.19 (choice.py: rows in the physical box count
    four times, theta grid 1 / 50 min), by level and as root mean squares, minutes."""
    e, grid = R.emulator(), CH.minutes()
    names, x, t, level = list(names or emu.names), e.x_s(r.X), e.theta_s(grid), np.searchsorted(DA.LEVELS, r.theta)
    w = np.where(DA.in_box(r.X), L.IN_BOX_WEIGHT, 1.0)
    res, sse = {k: np.empty(len(u)) for k in names}, {k: np.zeros((len(DA.LEVELS), len(grid))) for k in names}
    for s in range(0, len(u), chunk):
        i = np.arange(s, min(s + chunk, len(u)))
        for k, v in emu.at(x[i], t).items():
            if k in res:
                d = u[i] - v                             # [T, rows]
                res[k][i] = d[level[i] * CH.STEPS, np.arange(len(i))]
                np.add.at(sse[k], level[i], (w[i] * d ** 2).T)
    out = {}
    for k in names:
        d = CH.displacement(sse[k])
        on = lambda a, b, at: (at >= a) & (at <= b)
        band = {f"{a}-{b}": res[k][on(a, b, r.theta)] for a, b in BANDS}
        out[k] = dict(residual={b: float(v.mean()) for b, v in band.items()}, rmse={b: float(np.sqrt((v ** 2).mean())) for b, v in band.items()},
                      rmse_box=float(np.sqrt((res[k][DA.in_box(r.X)] ** 2).mean())), displacement=(d / CH.STEPS).tolist(),
                      moved={f"{a}-{b}": CH.rms(int((d[on(a, b, DA.LEVELS)] ** 2).sum()), b - a + 1) for a, b in MOVED})
    return out
