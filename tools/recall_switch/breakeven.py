"""Part C of v5.42 (docs/notes/v542_spec.md, no claim): what a break-even share of returns would need.

    M, Z      the estimates of `mix learned` and `reset learned` after a batch;  M = w A + (1 - w) F, w the posterior mass of the particles whose regime came from a stored one, A their mean, F the mean of the others
              (born from U or from the broad law T; all of it by responsibilities, as the filter has them)
    E_B       the mean over a balanced population: half over the batches of returns, half over those of new regimes, the opening one left out; error = squared distance summed over the coordinates
    C, G      extra MSE of M on new regimes; MSE that it saves on returns;  d^2 = E_B |M - Z|^2;  cross = E_B (M - Z)'(M - theta)
Exact, whatever the filters do:  (C - G) / 2 = -d^2 + 2 cross.  With e^2 = E_B |M - E_B[theta | w, A, F, Z]|^2, Cauchy and Schwarz give |cross| <= d e, so |G - C - 2 d^2| <= 4 d e, which says something about the sign
of G - C only if e < d / 2.  e is not observed.  Two LOWER bounds are: |cross| / d, and the distance of M from its projection on the span of FEATURES of (w, A, F, Z), found by least squares with whole streams left
out.  If one of them is above d / 2 the bound says nothing; if neither is, it is not known whether it does.  An upper bound without assumptions is only the root of M's own error."""
from __future__ import annotations

import contextlib
import sys
from typing import Dict, Sequence

import numpy as np

from tools.recall_noise import filters as F
from tools.recall_prior.scores import FIRST, RETURN, visits

RIDGE = 1e-3


class Watched(F.Learned):
    """v5.36's learned noise.  After every batch it reads, and changes nothing, what the filter's loop holds: its call has the particles' theta, weights and origins."""
    seen: list = []

    def after(self, t, w, sse, a, b):
        at = sys._getframe(1).f_locals
        th, old = at["th"], 1.0 - at["origin"][:, 0]
        p = float(w @ old)
        Watched.seen.append((p, (w * old) @ th / p if p > 1e-12 else w @ th, (w * (1.0 - old)) @ th / (1.0 - p) if p < 1.0 - 1e-12 else w @ th))
        return super().after(t, w, sse, a, b)


@contextlib.contextmanager
def watching():
    """The filter with Watched in the place of Learned, for the time of one run: yields the list [(w, A, F) of every batch]."""
    own, Watched.seen = F.LAWS["learned"], []
    F.LAWS["learned"] = Watched
    try:
        yield Watched.seen
    finally:
        F.LAWS["learned"] = own


def rows(run: dict, other: dict, truth, segments, stream: int) -> Dict[str, np.ndarray]:
    """The post-change batches of one run of `mix` and one of `reset`: kind (1 return, 0 new), stream, w, A, F, M, Z, theta."""
    kind = np.full(len(truth), -1)
    for v in visits(segments):
        if v.kind in (FIRST, RETURN):
            kind[v.first:v.first + v.batches] = int(v.kind == RETURN)
    on = kind >= 0
    take = lambda x: np.asarray(x, float)[on]
    w, A, B = (take(run["split"][k]) for k in ("w", "A", "F"))
    return dict(kind=kind[on], stream=np.full(on.sum(), stream), w=w, A=A, F=B, M=take(run["theta"]), Z=take(other["theta"]), theta=take(truth))


def joined(parts: Sequence[dict]) -> dict:
    return {k: np.concatenate([p[k] for p in parts]) for k in parts[0]}


def balanced(kind: np.ndarray) -> np.ndarray:
    """Weights of E_B."""
    n = np.array([(kind == 0).sum(), (kind == 1).sum()], float)
    return 0.5 / n[kind]


def features(q: dict) -> np.ndarray:
    """[rows, coordinates, 9]: for every coordinate what a recalibration may use: 1, M, Z, w, F, w (A - F), w^2 (A - F), w (Z - F), w^2."""
    w, one = q["w"][:, None], np.ones_like(q["M"])
    return np.stack([one, q["M"], q["Z"], w * one, q["F"], w * (q["A"] - q["F"]), w ** 2 * (q["A"] - q["F"]), w * (q["Z"] - q["F"]), w ** 2 * one], 2)


def projection(q: dict, p: np.ndarray, folds: int = 8) -> float:
    """The root of E_B |M - P theta|^2, P theta the least-squares recalibration fitted without the row's own stream; corrected for the gain that it does not have: E|M - P|^2 estimates e^2 from below only as far as P
    is better than M, so the number is sqrt(max(0, E|M - theta|^2 - E|P - theta|^2)).  One stream has no other to fit on: 0, the bound that says nothing."""
    x, y, out = features(q), q["theta"] - q["M"], np.zeros_like(q["M"])
    names = np.unique(q["stream"])
    if len(names) == 1:
        return 0.0
    fold = np.searchsorted(names, q["stream"]) % min(folds, len(names))
    for f in np.unique(fold):
        a, b = fold != f, fold == f
        for k in range(y.shape[1]):
            u = x[a, k] * p[a, None]
            c = np.linalg.solve(u.T @ x[a, k] + RIDGE * p[a].sum() * np.eye(x.shape[2]), u.T @ y[a, k])
            out[b, k] = x[b, k] @ c
    gain = p @ (y ** 2).sum(1) - p @ ((y - out) ** 2).sum(1)
    return float(np.sqrt(max(gain, 0.0)))


def quantities(q: dict) -> dict:
    """Of one cell.  Without returns C and the part of d^2 on new regimes alone."""
    sq = lambda v: (v ** 2).sum(1)
    loss, far = sq(q["M"] - q["theta"]) - sq(q["Z"] - q["theta"]), sq(q["M"] - q["Z"])
    new, back = q["kind"] == 0, q["kind"] == 1
    mean = lambda v, on: float(v[on].mean()) if on.any() else None
    out = dict(C=mean(loss, new), G=None if not back.any() else -mean(loss, back), d2_new=mean(far, new), d2_back=mean(far, back), w_new=mean(q["w"], new), w_back=mean(q["w"], back), gain=-float(loss.mean()), share=float(back.mean()))
    if not back.any():
        return out
    p = balanced(q["kind"])
    d2, cross = float(p @ far), float(p @ ((q["M"] - q["Z"]) * (q["M"] - q["theta"])).sum(1))
    d = d2 ** 0.5
    low = dict(cross=abs(cross) / d, projection=projection(q, p)) if d > 0 else dict(cross=0.0, projection=0.0)
    high = float(p @ sq(q["M"] - q["theta"])) ** 0.5
    e = max(low.values())
    return dict(out, d2=d2, cross=cross, identity=(out["C"] - out["G"]) / 2.0 + d2 - 2.0 * cross, d=d, low=low, high=high, left=abs(out["G"] - out["C"] - 2.0 * d2), informative="YES" if high < d / 2.0 else "NO" if e >= d / 2.0 else "NOT KNOWN")


def predicted(top: dict, bottom: dict, share: float) -> float:
    """The MSE that borrowing saves over all post-change batches at a share of returns, if returns save what they save in `top` and new regimes cost what they cost in `bottom`."""
    return share * top["G"] - (1.0 - share) * bottom["C"]
