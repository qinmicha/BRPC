"""The frozen emulator of v5.19: what stage 2 imports (specification docs/notes/v519_spec.md).  numpy and scipy only; no PyTorch, no calib/, no data
file.

    from tools.recall_emulator.frozen import Frozen
    em = Frozen.load("figs/recall/s19/select/emulator.npz", sha256="..")        # the digest select.md and final.json name; another file is refused
    mean, var = em.mean_var(x_s, theta_s)                                       # [M, N] each

Everything is in the units of the old emulator (calib/recall/dim_real.PlantSimEmulator), so that both arms score the same standardised response:
    x_s      [N, 5]   the batch's inputs (W, R, M1, M2, Q) as PlantSimEmulator.x_s gives them; em.x_s(X) is the same function
    theta_s  [M]      the theta grid, standardised (or [M, 1]); em.theta_s(minutes) is the same function; from 1 to 30 min only
    mean     [M, N]   the predicted y_s, orientation of PlantSimEmulator.y_sim(x_s, theta_s); em.y_sim(x_s, theta_s) returns it alone
    var      [M, N]   v_i(t) = the total predictive variance of y_s (variance.py): simulator variability included, floor applied.  Nothing is to be
                      added to it (no 0.10 floor, no minimum SSE), and its logarithm stays in the likelihood:
                      sum_i -(log v_i(t) + (y_s,i - mean_i(t))^2 / v_i(t)) / 2
em.y_s(dollars) is PlantSimEmulator.y_s.  mean_var_raw(X, minutes) takes raw inputs and minutes.  Cost on one core of the M1: about 0.011 ms per input
and theta (0.26 s for 20 inputs on 1,201 values), half of that for candidate 2; the same inputs and grid always give the same numbers, so they can be
kept."""
from __future__ import annotations

import hashlib
import io
import json
from pathlib import Path
from typing import NamedTuple

import numpy as np

from .data import LEVELS, Rows, Scale, signed_log
from .learners import GP, Fit, blend_weight, features, forward
from .variance import Variance

PARTS = {2: (2,), 3: (3,), 4: (2, 3)}                    # what a candidate is made of; candidate 1 is never frozen
OLD = ("c", "x_mean", "x_sd", "theta_mean", "theta_sd", "y_mean", "y_sd")
EDGE = 1e-6                                              # minutes a grid point may lie outside 1 .. 30 through rounding


class Frozen(NamedTuple):
    """candidate (2, 3 or 4); fit: learners.Fit of all 1,600 training rows; variance; old: the old emulator's transform constants; about: where it
    comes from (text)."""
    candidate: int
    fit: Fit
    variance: Variance
    old: dict
    about: dict

    # ---- the old emulator's transforms (single precision and back, as there)
    def x_s(self, X) -> np.ndarray:
        return ((np.asarray(X, float) - self.old["x_mean"]) / self.old["x_sd"]).astype(np.float32).astype(np.float64)

    def theta_s(self, minutes) -> np.ndarray:
        return (np.asarray(minutes, float) - self.old["theta_mean"]) / self.old["theta_sd"]

    def y_s(self, dollars) -> np.ndarray:
        z = (signed_log(np.asarray(dollars, float).reshape(-1), self.old["c"]) - self.old["y_mean"]) / self.old["y_sd"]
        return z.astype(np.float32).astype(np.float64)

    # ---- predictions
    def mean_var(self, x_s, theta_s) -> tuple:
        x_s = np.asarray(x_s, float).reshape(-1, 5)
        minutes = np.asarray(theta_s, float).reshape(-1) * self.old["theta_sd"] + self.old["theta_mean"]
        return self.mean_var_raw(x_s * self.old["x_sd"] + self.old["x_mean"], minutes)

    def y_sim(self, x_s, theta_s) -> np.ndarray:
        return self.mean_var(x_s, theta_s)[0]

    def mean_var_raw(self, X, minutes) -> tuple:
        X, t = np.asarray(X, float).reshape(-1, 5), np.asarray(minutes, float).reshape(-1)
        if not ((t >= LEVELS[0] - EDGE) & (t <= LEVELS[-1] + EDGE)).all():
            raise ValueError(f"the frozen emulator knows theta from {LEVELS[0]} to {LEVELS[-1]} min only")
        t = np.clip(t, LEVELS[0], LEVELS[-1])
        XX, tt = np.tile(X, (len(t), 1)), np.repeat(t, len(X))
        return self.at(XX, tt).reshape(len(t), len(X)), self.variance.of(XX, tt).reshape(len(t), len(X))

    def at(self, X, theta) -> np.ndarray:
        """The mean at the pairs (X[i], theta[i]); a part of the blend is evaluated only where its share is not 0."""
        f, g = self.fit, {2: 0.0, 3: 1.0}.get(self.candidate)
        g = blend_weight(theta) if g is None else np.full(len(X), g)
        Z, out = (features(X, theta) - f.mean) / f.sd, np.zeros(len(g))
        for share, part in ((1.0 - g, lambda z: np.mean([forward(w, z) for w in f.nets], axis=0)), (g, lambda z: f.gp.predict(z))):
            on = share > 0
            if on.any():
                out[on] += share[on] * part(Z[on])
        return out

    # ---- the file
    def save(self, path) -> str:
        """Writes the file and returns its sha256; equal content gives equal bytes (np.savez stores no date)."""
        f, v = self.fit, self.variance
        a = dict(candidate=self.candidate, about=json.dumps(self.about, sort_keys=True), scale=np.array(f.scale), mean=f.mean, sd=f.sd,
                 var_b=v.b, var_mean=v.mean, var_sd=v.sd, var_floor=v.floor)
        for m, w in enumerate(f.nets or ()):
            a.update({f"net{m}_{n}{k}": v for k, wb in enumerate(w) for n, v in zip("Wb", wb)})
        if f.gp is not None:
            a.update(gp_Z=f.gp.Z, gp_p=f.gp.p, gp_a=f.gp.a)
        a.update({f"old_{k}": self.old[k] for k in OLD})
        buffer = io.BytesIO()
        np.savez(buffer, **a)
        Path(path).write_bytes(buffer.getvalue())
        return hashlib.sha256(buffer.getvalue()).hexdigest()

    @classmethod
    def load(cls, path, sha256: str) -> "Frozen":
        """sha256: the digest the file must have."""
        content = Path(path).read_bytes()
        if hashlib.sha256(content).hexdigest() != sha256:
            raise SystemExit(f"recall_emulator: {path} is not the file with sha256 {sha256}")
        with np.load(io.BytesIO(content), allow_pickle=False) as z:
            c = int(z["candidate"])
            nets = tuple(tuple((z[f"net{m}_W{k}"], z[f"net{m}_b{k}"]) for k in range(sum(n.startswith(f"net{m}_W") for n in z.files)))
                         for m in range(sum(n.startswith("net") and n.endswith("_W0") for n in z.files)))
            gp = GP(z["gp_Z"], z["gp_p"], z["gp_a"]) if "gp_Z" in z.files else None
            fit = Fit(Scale(*(float(v) for v in z["scale"])), z["mean"], z["sd"], None, nets or None, gp)
            old = {k: z[f"old_{k}"] if z[f"old_{k}"].ndim else float(z[f"old_{k}"]) for k in OLD}
            return cls(c, fit, Variance(z["var_b"], z["var_mean"], z["var_sd"], float(z["var_floor"])), old, json.loads(str(z["about"])))


def old_transforms(rows: Rows) -> dict:
    """The transform constants of the old emulator, fitted as calib/recall/dim_real.PlantSimEmulator fits them (scikit-learn's scalers)."""
    from sklearn.preprocessing import StandardScaler
    c = Scale.fit(rows.y).c
    x, t, y = (StandardScaler().fit(v) for v in (rows.X, rows.theta.reshape(-1, 1), signed_log(rows.y, c).reshape(-1, 1)))
    return dict(c=c, x_mean=x.mean_, x_sd=x.scale_, theta_mean=float(t.mean_[0]), theta_sd=float(t.scale_[0]), y_mean=float(y.mean_[0]),
                y_sd=float(y.scale_[0]))
