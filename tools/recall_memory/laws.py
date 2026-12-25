"""The theta laws of v5.25 (docs/notes/v525_spec.md, "Streams and theta filters"): v5.22's particle filter as it is, and the grid beside it as a reference.

    particles   tools.recall_grid.arms.run over tools.recall_refit.filters.Shared(batches, recall_nine.networks.Emulators()) with one tools.recall_compare.particles.Arm, key
                particles.key(arm, seed, split, 0): 1,024 particles, redraw share 0.25, the veto lam > 1/3 of summarize_v58.veto_choice, kept from n = 6 on
    grid        the same run with recall_grid.arms.GridArm on 1,201 points, the veto log Z(H) - log Z(U) > log 1/3 (recall_const.arms.borrows): no random numbers, no arm of the study

Laws, after every batch t:
    local[t]    the flat run's law, (theta [M] standardised, weights [M]) ; borrow[t]   the borrowing run's where the veto takes it, elsewhere local[t] itself, the same object
    used[t]     did the veto let the history in; selection[t]   the retained entrances and their weights, or None
    at(law, rows)   the emulator at the law's thetas for these physical rows, [M, len(rows)]: every value is computed once per law
No weight, evidence or distance knows of the discrepancy: this module is not told that there is one."""
from __future__ import annotations

import math
import time
from types import SimpleNamespace

import numpy as np

from calib.recall import dim_real as D
from calib.recall import summarize_v58 as S8
from tools.recall_compare import particles as PF
from tools.recall_const import arms as A16
from tools.recall_const import grid as G
from tools.recall_grid import arms as A
from tools.recall_nine import networks as N
from tools.recall_refit import filters as F

from .streams import fail

POINTS = 1201


class Law:
    """A weighted set of thetas and what the emulator says there; curves {row: [M]}: a table that several laws with the same thetas share, or its own, kept until forget()."""

    def __init__(self, theta: np.ndarray, w: np.ndarray, x: np.ndarray, curves=None):
        self.theta, self.w, self.x, self.shared, self.curves = theta, w, x, curves is not None, {} if curves is None else curves

    def at(self, rows) -> np.ndarray:
        rows = [int(r) for r in rows]
        new = [r for r in dict.fromkeys(rows) if r not in self.curves]
        if new:
            self.curves.update(zip(new, D.emulator().y_sim(self.x[new], self.theta).T))
        return np.stack([self.curves[r] for r in rows], 1) if rows else np.zeros((len(self.w), 0))

    def mean(self) -> float:
        return float(self.w @ self.theta)

    def forget(self) -> None:
        """Gives the memory of its own table back (1,024 numbers per row)."""
        if not self.shared:
            self.curves = {}


class Kept(PF.Arm):
    """v5.22's arm; beside its numbers, the particles and weights of both runs after the batch."""

    def query(self, tau, n, sel, fresh):
        out = super().query(tau, n, sel, fresh)
        both = [(self.loc, True), (self.rec, True)] if sel else [(self.loc, True)]
        return dict(out, laws=[(q.th[:, 0].copy(), q.w.copy()) for q, _ in both])


class KeptGrid(A.GridArm):
    """The grid's arm; beside its numbers, the masses of both laws."""

    def query(self, tau, n, sel, fresh):
        out = super().query(tau, n, sel, fresh)
        logs = [self.U, G.mix(self.U, self.H, A.W)] if sel else [self.U]
        return dict(out, laws=[(self.g.x, np.exp(a - a.max()) / np.exp(a - a.max()).sum()) for a in logs])


def run(s, how: str = "particles") -> SimpleNamespace:
    """The laws of a Stream (module text)."""
    t0, sh = time.perf_counter(), F.Shared(s.st.batches, N.Emulators())
    sh.arrive(len(s.rows) - 1)                           # as v5.22: a filter reads a batch only when it has come (the look-ahead check covers it)
    if how == "particles":
        arm = Kept(sh, "A", None, PF.key(s.unit.arm, s.unit.seed, s.unit.split, 0))
    elif how == "grid":
        arm = KeptGrid(sh, POINTS)
    else:
        fail(f"no theta law {how!r}")
    rows, _ = A.run(sh, s.segments, {"A": arm})
    if [(r["t"], r["seg"], r["n"]) for r in rows] != list(zip(range(len(s.rows)), s.seg.tolist(), s.n.tolist())):
        fail(f"{s.unit.name}: the filter's queries are not the batches of the stream")
    fired, none = [r["sel"] is not None for r in rows], 0.0 if how == "particles" else -math.inf
    ev = [none if r["out"]["A"]["ev"] is None else r["out"]["A"]["ev"] for r in rows]
    used = (S8.veto_choice if how == "particles" else A16.borrows)(s.n, fired, ev, s.seg.tolist())
    table = {} if how == "grid" else None                # the points of the grid never move
    local = [Law(*r["out"]["A"]["laws"][0], s.x, table) for r in rows]
    borrow = [Law(*r["out"]["A"]["laws"][1], s.x, table) if u else loc for r, u, loc in zip(rows, used, local)]
    minutes = lambda laws: np.array([sh.prob.err_zero + sh.prob.err_scale * v.mean() for v in laws])
    return SimpleNamespace(local=local, borrow=borrow, used=np.asarray(used, bool), selection=[r["sel"] for r in rows], theta=dict(local=minutes(local), borrow=minutes(borrow)),
                           seconds=time.perf_counter() - t0)
