"""The emulator of the coarse factory (specification docs/notes/v518_spec.md, section Emulator).  It never sees a fine run.

Response: sign(Y) log(1 + |Y| / c), c = median |Y| of the non-zero single responses of the training split, then minus their mean, divided by
their population SD.  Target: the mean over the replications of a design.  Inputs (W, R, M1, M2, Q, theta): minus the mean, divided by the
population SD, of the designs of the training split.  Network 6-256-256-128-1 with ReLU.

Random numbers: the split is default_rng([net seed, 0, 0, 0]), its first 1,800 designs are the training split; initial weights (PyTorch's
default) and the order of the batches come from torch.Generator / torch.manual_seed(net seed) on the CPU, one thread, deterministic kernels.
The artefact is an .npz with weights and transforms; Emulator evaluates it with numpy in double precision, so using it needs no torch."""
from __future__ import annotations

import math
import time
from typing import NamedTuple

import numpy as np

from .factory import generator

WIDTHS = (6, 256, 256, 128, 1)
N_FIT = 1800
LR, DECAY, BATCH, EPOCHS, PATIENCE = 1e-3, 1e-6, 128, 400, 30


class Emulator(NamedTuple):
    """weights: (W, b) of every layer; c, mean, sd: of the response; xmean, xsd: of the inputs."""
    weights: tuple
    c: float
    mean: float
    sd: float
    xmean: np.ndarray
    xsd: np.ndarray

    def transform(self, Y) -> np.ndarray:
        """Dollars -> transformed standardised units."""
        return (signed_log(Y, self.c) - self.mean) / self.sd

    def predict(self, X) -> np.ndarray:
        """Designs [n, 6] -> the emulated response in transformed standardised units."""
        h = (np.asarray(X, float) - self.xmean) / self.xsd
        for k, (W, b) in enumerate(self.weights):
            h = h @ W.astype(float).T + b.astype(float)
            if k < len(self.weights) - 1:
                h = np.maximum(h, 0.0)
        return h[:, 0]

    def save(self, path) -> None:
        layers = {f"{n}{k}": v for k, wb in enumerate(self.weights) for n, v in zip("Wb", wb)}
        with open(path, "wb") as f:                      # np.savez writes no date: equal content, equal bytes
            np.savez(f, **layers, c=self.c, mean=self.mean, sd=self.sd, xmean=self.xmean, xsd=self.xsd)

    @classmethod
    def load(cls, path) -> "Emulator":
        with np.load(path, allow_pickle=False) as z:
            return cls(tuple((z[f"W{k}"], z[f"b{k}"]) for k in range(len(WIDTHS) - 1)), *(float(z[k]) for k in ("c", "mean", "sd")),
                       z["xmean"], z["xsd"])


def signed_log(Y, c: float) -> np.ndarray:
    Y = np.asarray(Y, float)
    return np.sign(Y) * np.log1p(np.abs(Y) / c)


def split(seed: int, n: int, n_fit: int = N_FIT) -> tuple:
    """(training, validation) row numbers, ascending."""
    order = generator(seed, 0, 0, "design").permutation(n)
    return np.sort(order[:n_fit]), np.sort(order[n_fit:])


def scales(X, Y) -> tuple:
    """(c, mean, sd, xmean, xsd) from the training split's designs X [n, 6] and single responses Y [n, replications]."""
    Y, X = np.asarray(Y, float), np.asarray(X, float)
    c = float(np.median(np.abs(Y[Y != 0])))
    T = signed_log(Y, c)
    return c, float(T.mean()), float(T.std()), X.mean(0), X.std(0)


def fit(X, Y, seed: int, n_fit: int = N_FIT) -> tuple:
    """(Emulator, record) from all designs X [n, 6] and their single responses Y [n, replications]: AdamW, mean squared error, at most EPOCHS
    epochs, stopped when the validation error has had no new minimum for PATIENCE epochs, weights of the earliest minimum."""
    import torch
    t0 = time.perf_counter()
    torch.set_num_threads(1)
    torch.use_deterministic_algorithms(True)
    a, b = split(seed, len(X), n_fit)
    s = scales(np.asarray(X)[a], np.asarray(Y)[a])
    probe = Emulator((), *s)
    ten = lambda v: torch.tensor(np.asarray(v), dtype=torch.float32)
    x, y = ten((np.asarray(X, float) - probe.xmean) / probe.xsd), ten(probe.transform(Y).mean(1))
    xa, ya, xb, yb = x[a], y[a], x[b], y[b]
    torch.manual_seed(seed)
    layers = []
    for p, q in zip(WIDTHS[:-1], WIDTHS[1:]):
        layers += [torch.nn.Linear(p, q), torch.nn.ReLU()]
    net = torch.nn.Sequential(*layers[:-1])
    opt = torch.optim.AdamW(net.parameters(), lr=LR, weight_decay=DECAY)
    order = torch.Generator().manual_seed(seed)
    mse = lambda u, v: ((net(u)[:, 0] - v) ** 2).mean()
    best, best_epoch, kept, curve = math.inf, 0, None, []
    for epoch in range(1, EPOCHS + 1):
        for i in torch.randperm(len(a), generator=order).split(BATCH):
            opt.zero_grad()
            mse(xa[i], ya[i]).backward()
            opt.step()
        with torch.no_grad():
            v = float(mse(xb, yb))
        curve.append(v)
        if v < best:
            best, best_epoch, kept = v, epoch, [p.detach().numpy().copy() for p in net.parameters()]
        elif epoch - best_epoch >= PATIENCE:
            break
    em = Emulator(tuple(zip(kept[0::2], kept[1::2])), *s)
    return em, dict(epochs=len(curve), best_epoch=best_epoch, validation_mse=best, curve=curve, fit=a.tolist(), validation=b.tolist(),
                    c=em.c, mean=em.mean, sd=em.sd, torch=torch.__version__, seconds=time.perf_counter() - t0)
