"""The emulators of v5.22 (docs/notes/v522_spec.md, binding), in the two forms its filters ask for.

    A    the file in use.  In the paper's runner: nothing is replaced, the legacy path
    Ac   A at theta clipped to [1, 30] min (sensitivity): inside the range its numbers are A's bit for bit
    E    one of v5.21's twenty ensembles of five, "E 52100": the mean prediction of its five networks, theta clipped to [1, 30] min, double precision;
         the networks are v5.21's files, by the digests of its freeze record (recall_nine.runner.load_networks)

FOR OUR FILTERS (ours.py): on the grid recall_nine.networks.Emulators as it is, at the particles class Ensemble below, the same numbers.  Both lie in [1, 30], so Ac is A
there (ours.py checks it).

FOR THE PAPER'S RUNNER (calib/run_plantSim_v3_std.py): installed() replaces, for one run, what the runner takes its emulator from.  All its paths start at the
module's globals nn_std and emu:

    emu.predict(x [B, 5], theta [N, 1]) -> (mean [B, N], variance 0)        B-E, C-E, RRA: likelihood, discrepancy, detector (PlantEmulatorNNStd)
    nn_std.predict_y_s_from_Xfull_s([M, 6]) -> [M]                         inside emu; _sim_func_std_np of the runner's da, bc and paper_pf
    PlantEmulatorNNStdTorch(nn_std, gt, ..).predict, .sim_func             the runner's OGP methods, through nn_std.model

StandIn has nn_std's interface; emu is the runner's own class PlantEmulatorNNStd around it (E: RowCached, the same numbers, module text below); the torch class
is the runner's with its last step in double precision (E) or behind the clipping (Ac).  A row for the runner is (x_s [5], theta_s), standardised by the
runner's transforms, which are A's (dim_real.PlantSimEmulator's, bit for bit); E's stand-in takes them back to raw units, W, R, M1, M2, Q and minutes, clips the
minutes and gives E's prediction of the runner's standardised response, by recall_nine's own functions (learners.features, learners.forward): the numbers of
recall_nine.networks.Emulators.at bit for bit.
PlantEmulatorNNStd.predict documents a second shape, theta [B, 1] row by row, but its first case catches every such call and gives [B, N] with N = B; the
replacement does the same.

A IS OUT OF REACH while an E is installed: every evaluation of A's network, the runner's or dim_real's, raises, and is counted, because the runner's ump_batch
catches exceptions; installed() stops at the end if there was one.

RowCached.  RRA asks for its whole history under the same particles after every batch, B-E and C-E ask two or three times for the same batch.  The values of a row
x under a set of particles are kept, for the last KEPT sets, and only rows that are new are evaluated.  A value does not depend on the rows evaluated with it
(tested bit for bit; the runs have 1,024 particles), so the cache changes nothing."""
from __future__ import annotations

import contextlib
from collections import OrderedDict
from typing import Dict, Sequence

import numpy as np

from calib.recall import dim_real as D
from tools.recall_emulator import data as DA
from tools.recall_emulator import learners as L
from tools.recall_nine import networks as N
from tools.recall_nine.networks import NINE

A, AC = "A", "Ac"
LOW, HIGH = float(DA.LEVELS[0]), float(DA.LEVELS[-1])    # minutes: the simulator's range of theta, where E is clipped (recall_nine) and Ac
KEPT = 12                                                # sets of particles in RowCached: at most five experts and the new one, before and after a move

BLOCK = 512                                              # rows of E evaluated at once: a fifth faster than recall_nine's 4,096 (cache), the same bits (tested)


def fail(msg: str) -> None:
    raise SystemExit(f"recall_compare: {msg}")


def clip_s(theta_s, mu: float, sd: float) -> np.ndarray:
    """Standardised theta clipped to [1, 30] min; a value inside comes back as it is, bit for bit."""
    return np.clip(np.asarray(theta_s, float), (LOW - mu) / sd, (HIGH - mu) / sd)


class Clipped:
    """nn_std for Ac: A's network behind the clipping of theta."""

    def __init__(self, nn_std, gt):
        self.a, self.mu, self.sd, self.model = nn_std, gt.theta_mu, gt.theta_sd, nn_std.model

    def predict_y_s_from_Xfull_s(self, X_full_s) -> np.ndarray:
        X = np.array(X_full_s, float)
        X[:, 5] = clip_s(X[:, 5], self.mu, self.sd)
        return self.a.predict_y_s_from_Xfull_s(X)


class Ensemble:
    """nn_std for one ensemble of E (module text).  nets: its five networks, in the order of their training seeds."""

    def __init__(self, name: str, nets: Sequence[N.Net]):
        emu = N.Emulators(nets)                          # its checks: consecutive seeds, one scaling
        if emu.names != [A, name] or any(n.kind != NINE for n in nets):
            fail(f"these are not the five networks of {name}")
        self.name, self.nets, self.mean, self.sd = name, emu.sets[name], emu.mean, emu.sd

    def raw(self, X_full_s) -> tuple:
        """(W, R, M1, M2, Q [M, 5]; theta [M] in minutes, clipped), as recall_nine.networks.Emulators.at."""
        e, X = D.emulator(), np.asarray(X_full_s, float).reshape(-1, 6)
        return X[:, :5] * e.xs.scale_ + e.xs.mean_, np.clip(X[:, 5] * e.theta_sd + e.theta_mu, LOW, HIGH)

    def predict_y_s_from_Xfull_s(self, X_full_s) -> np.ndarray:
        Z = (L.features(*self.raw(X_full_s)) - self.mean) / self.sd
        return np.mean([L.forward(n.weights, Z, BLOCK) for n in self.nets], axis=0)

    @property
    def model(self):
        """The same function for PyTorch, differentiable, [M, 6] -> [M, 1] in double precision."""
        import torch
        e, t = D.emulator(), lambda v: torch.tensor(np.array(v, float))
        xs, xm, mean, sd, W = t(e.xs.scale_), t(e.xs.mean_), t(self.mean), t(self.sd), [[(t(w), t(b)) for w, b in n.weights] for n in self.nets]

        class Mean(torch.nn.Module):
            def forward(self, x):
                X, m = x[:, :5].double() * xs + xm, torch.clamp(x[:, 5].double() * e.theta_sd + e.theta_mu, LOW, HIGH)
                Z = (torch.stack([*X.T, m, 100.0 / m, 10.0 * X[:, 0] / (X[:, 2] * m), 10.0 * X[:, 0] / (X[:, 3] * m)], 1) - mean) / sd
                out = []
                for net in W:
                    h = Z
                    for k, (w, b) in enumerate(net):
                        h = h @ w.T + b
                        h = torch.relu(h) if k < len(net) - 1 else h
                    out.append(h)
                return torch.stack(out).mean(0).squeeze(-1)
        return Mean()


def row_cached(R, stand_in):
    """The runner's PlantEmulatorNNStd around E's stand-in with the values of known rows kept (module text)."""
    import torch

    class RowCached(R.PlantEmulatorNNStd):
        def __init__(self, nn_std):
            super().__init__(nn_std)
            self.sets: OrderedDict = OrderedDict()       # {particles: {row: [N]}}
            self.asked = self.evaluated = 0              # rows

        def predict(self, x, theta):
            x, theta = (torch.as_tensor(v).to(torch.float64) for v in (x, theta))
            if not (theta.ndim == 2 and theta.shape[1] == 1 and x.ndim == 2 and x.shape[1] == 5):
                return super().predict(x, theta)         # its own refusal
            key, rows = theta.numpy().tobytes(), [r.tobytes() for r in x.numpy()]
            known = self.sets.setdefault(key, {})
            self.sets.move_to_end(key)
            while len(self.sets) > KEPT:
                self.sets.popitem(last=False)
            new = [i for i, r in enumerate(rows) if r not in known and rows.index(r) == i]
            if new:
                known.update(zip((rows[i] for i in new), super().predict(x[new], theta)[0].numpy()))
            self.asked, self.evaluated = self.asked + len(rows), self.evaluated + len(new)
            mu = torch.tensor(np.array([known[r] for r in rows]), dtype=torch.float64)
            return mu, torch.zeros_like(mu)
    return RowCached(stand_in)


def torch_class(R, stand_in):
    """The runner's PlantEmulatorNNStdTorch for a stand-in: Ac clips theta before A's network, E is evaluated in double precision."""
    import torch
    base = R.PlantEmulatorNNStdTorch

    class Torch(base):
        def _forward_y_s(self, x_full_s):
            if isinstance(stand_in, Ensemble):
                return self.nn(x_full_s.to(torch.float64)).to(self.dtype)
            lo, hi = ((v - self.gt.theta_mu) / self.gt.theta_sd for v in (LOW, HIGH))
            return super()._forward_y_s(torch.cat([x_full_s[:, :5], torch.clamp(x_full_s[:, 5:], lo, hi)], 1))
    return Torch


def stand_in(R, under):
    """nn_std's replacement.  under: "A", "Ac" or an Ensemble."""
    return R.nn_std if under == A else Clipped(R.nn_std, R.gt) if under == AC else under


@contextlib.contextmanager
def installed(R, under):
    """Inside, the runner's emulator is `under` ("A", "Ac" or an Ensemble) wherever the runner takes one from (module text).  Gives the replaced emu."""
    if not (under in (A, AC) if isinstance(under, str) else isinstance(under, Ensemble)):
        fail(f"no emulator: {under!r}")
    keep, reached, hooks = {k: getattr(R, k) for k in ("nn_std", "emu", "PlantEmulatorNNStdTorch")}, [], []

    def closed(*_):
        reached.append(1)
        raise RuntimeError(f"A's network was asked while {under.name} is under test")
    try:
        if under != A:
            nn_std = stand_in(R, under)
            e = isinstance(under, Ensemble)
            if e:
                hooks = [net.register_forward_pre_hook(closed) for net in (keep["nn_std"].model, D.emulator().net)]
            torch_cls, emu = torch_class(R, nn_std), row_cached(R, nn_std) if e else R.PlantEmulatorNNStd(nn_std)
            R.nn_std, R.emu, R.PlantEmulatorNNStdTorch = nn_std, emu, torch_cls
        yield R.emu
    finally:
        for h in hooks:
            h.remove()
        for k, v in keep.items():
            setattr(R, k, v)
    if reached:
        fail(f"A's network was asked {len(reached)} times in a run of {under.name}")


def ensembles(networks: Sequence[N.Net]) -> Dict[str, Ensemble]:
    """{name: Ensemble} of all networks of E that were loaded."""
    return {k: Ensemble(k, five) for k, five in N.Emulators([n for n in networks if n.kind == NINE]).sets.items()}
