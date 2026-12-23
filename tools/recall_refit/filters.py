"""One stream of v5.20 under every emulator (specification docs/notes/v520_spec.md, binding).

The filter is v5.17's (tools/recall_grid/arms.py): moving model on 1,201 points, exact interval ends, six-batch refresh, flat and borrowing laws, the
evidence of the veto.  Nothing of it is written again: arms.run drives one GridArm per emulator.

FROM A IN EVERY ARM (class Shared = v5.17's): the mean curves of the retrieval, the distances and the selection of the windows, computed once.
FROM THE ARM'S OWN EMULATOR: the likelihood of every batch, with f = its predictions,

    SSE_t(theta) = sum_i (y_i - f(x_i, theta))^2,   s_t^2 = max(0.10^2, min over the points of SSE_t / N),   log L_t(theta) = -SSE_t(theta) / (2 s_t^2)

and with it the stored (smoothed) laws of the closed segments, the history laws, both filters and log Z(H) / Z(U).  One evaluation at the 1,201 points
serves the minimum and the likelihood (v5.17's timing.SharedGrid: the same numbers); B and D reuse those of A and C (networks.Emulators.at).
For A this is v5.17's grid arm number for number.

PIT of a law: its share below the truth, from the same piecewise linear density as the interval ends (below = the inverse of exact.ends).  Class Arm
holds the truths for that alone, after its numbers are made.

ONLY A meets real responses without a freeze record: record() refuses refits on the plant's responses unless it is given the record of a study."""
from __future__ import annotations

import math
import time
from types import SimpleNamespace
from typing import Optional

import numpy as np

from calib.recall import dim_screen as D
from tools.recall_grid import arms as A
from tools.recall_grid import exact as E

from . import streams as S
from .networks import Emulators, fail

POINTS = E.POINTS[0]
FILTER_LAWS = ("flat", "borrow")                         # borrow: as if the veto let it; flat's numbers where the rule does not fire
STATS = ("mean", "sd", "lo", "hi", "pit")


class Shared(A.Shared):
    """v5.17's shared part of a stream (from A) and every emulator's log likelihoods L {name: {batch: [1201]}} and noise variances s2 {name: [..]}."""

    def __init__(self, batches, emu: Emulators):
        super().__init__(batches)
        self.emu, self.points = emu, A.grid_of(self.prob, POINTS).x
        self.L, self.s2 = {k: {} for k in emu.names}, {k: [] for k in emu.names}

    def arrive(self, t: int) -> None:
        for i in range(len(self.lik.data), int(t) + 1):
            x, y = self.xy[i]
            for k, f in self.emu.at(x, self.points).items():
                sse = ((y[None, :] - f) ** 2).sum(1)
                self.s2[k].append(D.s2_value("floor", sse.min(), len(y), 1, self.lik.s2f))
                self.L[k][i] = -0.5 * sse / self.s2[k][i]
                if k == "A":
                    self.mse[i] = float(sse.min())
            self.mu[i] = self.mc.mean(x, y)
            self.lik.add_batch(x, y, self.mse[i])


def below(g, a: np.ndarray, x: float) -> float:
    """P(theta <= x) of the law with log masses a [G] on the grid g: with the density f = p / w linear between the points and C_i the mass below
    point i, [C_i + f_i d + (f_{i+1} - f_i) d^2 / (2 D)] / C_last at x = x_i + d."""
    f, step = np.exp(a - a.max()) / g.w, g.x[1] - g.x[0]
    C = np.concatenate([[0.0], np.cumsum(0.5 * step * (f[1:] + f[:-1]))])
    i = int(np.clip(np.searchsorted(g.x, x, side="right") - 1, 0, len(f) - 2))
    d = min(max(x - g.x[i], 0.0), step)
    return float((C[i] + f[i] * d + (f[i + 1] - f[i]) * d * d / (2.0 * step)) / C[-1])


class Arm(A.GridArm):
    """v5.17's grid arm with one emulator's likelihoods and, beside its numbers, the PIT of its two laws.  truth: theta per batch, minutes."""

    def __init__(self, sh: Shared, name: str, truth):
        super().__init__(sh, POINTS, sh.L[name])
        self.truth = (np.asarray(truth, float) - sh.prob.err_zero) / sh.prob.err_scale

    def ll(self, t: int) -> np.ndarray:
        return self.L[t]                                 # never the parent's fallback, which would take A's likelihood

    def query(self, tau: int, n: int, sel, fresh: bool) -> dict:
        out, x = super().query(tau, n, sel, fresh), float(self.truth[int(tau) + n - 1])
        pit = below(self.g, self.U, x)
        return dict(out, pit=(pit, below(self.g, A.G.mix(self.U, self.H, A.W), x) if sel else pit))


def frozen_in(freeze: Optional[dict], emu: Emulators) -> bool:
    """Is this the freeze record of a study, and are its networks, all of them and by their digests, the ones loaded here?"""
    f = freeze or {}
    named = {k: v.get("sha256") for k, v in f["networks"].items()} if isinstance(f.get("networks"), dict) else None
    return f.get("development") is False and f.get("name") == "freeze" and named == emu.digests


def record(st: SimpleNamespace, emu: Emulators, freeze: Optional[dict] = None) -> tuple:
    """(arrays, seconds) of a stream.  Arrays: S.queries' columns, fired, win, k, d2 (nan from n = 7 on); stat [emulators, FILTER_LAWS, batches,
    STATS] in minutes; ev [emulators, batches] = log Z(H) / Z(U), -inf where the rule does not fire; s2 [emulators, batches].  freeze: the record the
    networks were loaded with."""
    if st.real and emu.refitted and not frozen_in(freeze, emu):
        fail("refits meet the plant's responses only in the study, after the freeze")
    t0, sh = time.perf_counter(), Shared(st.batches, emu)
    out, _ = A.run(sh, st.segments, {k: Arm(sh, k, st.theta) for k in emu.names})
    q = S.queries(st)
    if [(r["seg"], r["t"], r["n"]) for r in out] != list(zip(q["seg"].tolist(), q["t"].tolist(), q["n"].tolist())):
        fail(f"{st.part}: the queries are not in stream order")
    a = dict(q, fired=np.array([r["sel"] is not None for r in out]), win=np.array([r["win"] for r in out]), k=np.array([r["k"] for r in out]),
             d2=np.array([math.nan if r["d2"] is None or r["n"] > sh.m else r["d2"] for r in out]))
    two = lambda o: [(*o["flat"], o["pit"][0]), (*(o["borrow"] or o["flat"]), o["pit"][1])]
    a["stat"] = np.array([[two(r["out"][k]) for r in out] for k in emu.names]).transpose(0, 2, 1, 3)
    a["ev"] = np.array([[-math.inf if r["out"][k]["ev"] is None else r["out"][k]["ev"] for r in out] for k in emu.names])
    a["s2"] = np.array([sh.s2[k] for k in emu.names])
    if not (np.isfinite(a["stat"]).all() and np.isfinite(a["s2"]).all() and np.isfinite(a["ev"][:, a["fired"]]).all()):
        fail(f"{st.part}: a number of a filter is not finite: a defect, not a result")
    return a, time.perf_counter() - t0
