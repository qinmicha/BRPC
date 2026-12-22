"""The arms of v5.17 on one stream (specification docs/notes/v517_spec.md, binding): one model, one selection, several implementations.

Shared by every arm (class Shared; v5.8's method unchanged): mean curves, min SSE on its own 1,201-point grid and so the noise scale, the batch
likelihood, distances and selection (eps 0.45, weights a_jn; refreshed at n = 1 .. 6, then kept).  The arms get inputs, responses and segment
boundaries, never a truth, a level or the kind of a stream.
Prior of a segment at the query after its batch n:  R_n = 0.25 U + 0.75 H_n, H_n = sum_j a_jn (stored law of entrance j).  Each arm runs flat
(prior U) and, where the rule fires, the borrowing filter, as if the veto let it; the summary composes the veto from the arm's own evidence.

  GridArm      v5.16's moving dynamics on `points` points (grid.Dynamics: predict, run, stored), exact interval ends (exact.py).  Flat goes on
               from batch to batch; H_n is replayed from its prior at n = 1 .. 6 and goes on afterwards.  Evidence: log Z_n(H_n) / Z_n(U).
  ParticleArm  particles.Filter with M history and M query particles.  At n = 1 .. 6 flat and R_n are replayed from their priors with the
               existing implementation's generator of that batch, (seed, stream number, batch, 712): the same numbers bit for bit (scheme
               systematic).  From n = 7 on both go on, one step per batch, where the existing code replays the segment with a new generator:
               other random numbers, the same law of every single estimate.  Evidence: v5.8's lam = Z(R) / (Z(R) + Z(U)), of n = 6 later on.
               once: the version for the timing.  Flat in one pass from n = 1 on with the generator of the segment's first batch, the replays
               of R_n from the same generator (common random numbers with flat); 27 + 12 instead of 27 + 27 steps in a segment of 12.
  Existing     tools/recall_explore/core.Bank as it is: every query replayed from the prior.
run() drives any set of arms over the segments, selects once for all of them, and clocks every call."""
from __future__ import annotations

import math
import time
from typing import Dict, Optional, Sequence

import numpy as np
from scipy.special import logsumexp

from calib.recall import dim_borrow as B
from calib.recall import dim_screen as D
from tools.recall_const import grid as G
from tools.recall_explore import core as C

from . import exact as E
from . import particles as P

W = C.W25                                        # flat weight of the borrowed prior
_GRID: Dict[int, G.Grid] = {}


def grid_of(prob, points: int) -> G.Grid:
    """The grid on the prior box; one per process (it keeps its transition matrix, 184 MB at 4,801 points)."""
    if points not in _GRID:
        _GRID[points] = E.Grid(prob.lo[0], prob.hi[0], points)
    return _GRID[points]


class Shared:
    """What the arms share of a stream (module text).  xy: batches with "x" and "y"; whatever else they hold is not read."""

    def __init__(self, xy: Sequence[dict]):
        c = C.context()
        self.prob, self.S, self.mc, self.m = c.prob, c.S, c.mc, int(c.S["m"])
        self.xy = [(np.asarray(b["x"], float), np.asarray(b["y"], float)) for b in xy]
        self.mu, self.mse = np.full((len(self.xy), len(c.mc.P)), np.nan), np.full(len(self.xy), np.nan)
        self.lik = D.ThetaPF(c.prob, c.prob.sigma_floor, "floor", q=c.S["q"], hazard=c.S["h"], M=1)      # its data and loglik are every arm's

    def arrive(self, t: int) -> None:
        """Batches up to t: mean curve, min SSE, noise scale."""
        for i in range(len(self.lik.data), int(t) + 1):
            x, y = self.xy[i]
            self.mu[i], self.mse[i] = self.mc.mean(x, y), D.min_sse(self.prob, x, y)
            self.lik.add_batch(x, y, self.mse[i])

    def select(self, ents, tau: int, n: int) -> tuple:
        """((entrances, weights) or None, facts) of the query after batch tau + n - 1: dim_screen.rule on core.Bank's distances."""
        D2 = C.Bank.dist2(self, ents, tau, n)    # reads mu only
        g, _, inQ = D.rule(D2, n, self.S)
        return ((np.asarray(ents)[g["pos"]], g["w"]) if g else None), dict(d2=float(D2.min()), win=int(inQ.sum()), k=int(g["k"]) if g else 0)

    def minutes(self, s: tuple) -> tuple:
        """(mean, sd, lower, upper) in minutes."""
        z, u = self.prob.err_zero, self.prob.err_scale
        return z + u * s[0], u * s[1], z + u * s[2], z + u * s[3]


class GridArm:
    def __init__(self, sh: Shared, points: int, lik: Optional[dict] = None):
        self.sh, self.g = sh, grid_of(sh.prob, points)
        self.dyn = G.Dynamics(self.g, sh.lik.q[0], sh.lik.h)
        self.L = {} if lik is None else lik      # {batch: log likelihoods at the points}: a stream's conditions share it
        self.laws: Dict[int, np.ndarray] = {}

    def ll(self, t: int) -> np.ndarray:
        if t not in self.L:
            self.L[t] = self.sh.lik.loglik(t, self.g.x[:, None])
        return self.L[t]

    def prior(self, sel) -> np.ndarray:
        """log masses of H_n = the selection's stored laws with its weights."""
        a, w = sel
        return logsumexp(np.array([self.laws[int(e)] for e in a]) + np.log(w)[:, None], axis=0)

    def query(self, tau: int, n: int, sel, fresh: bool) -> dict:
        t = int(tau) + n - 1
        self.U = (self.g.U if n == 1 else self.dyn.predict(self.U)) + self.ll(t)
        out = dict(flat=self.sh.minutes(E.stats(self.g, self.U)), borrow=None, ev=None)
        if sel:
            self.H = self.dyn.run(self.prior(sel), [self.ll(s) for s in range(int(tau), t + 1)]) if fresh else self.dyn.predict(self.H) + self.ll(t)
            out.update(borrow=self.sh.minutes(E.stats(self.g, G.mix(self.U, self.H, W))), ev=float(G.log_z(self.H) - G.log_z(self.U)))
        return out

    def close(self, tau: int, end: int) -> None:
        """Stores the smoothed laws of the closed segment tau .. end (a segment shorter than the window leaves no entrance)."""
        if end - tau + 1 >= self.sh.m:
            self.laws.update(zip(range(int(tau), int(end) + 1), self.dyn.stored([self.ll(s) for s in range(int(tau), int(end) + 1)])))


class ParticleArm:
    def __init__(self, sh: Shared, M: int, scheme: str, seed: int, sid: int, once: bool = False):
        self.sh, self.once, self.key = sh, once, (int(seed), int(sid))
        self.pf = P.Filter(sh.prob, sh.S, M, scheme, (int(seed), D.TAG, int(sid), int(M)), data=sh.lik.data)

    def replay(self, tau: int, t: int, sel) -> P.Run:
        return P.Run(self.pf, [*self.key, int(tau) if self.once else t, D.T_FILTER]).upto(int(tau), t, sel, W)

    def query(self, tau: int, n: int, sel, fresh: bool) -> dict:
        t = int(tau) + n - 1
        self.loc = self.replay(tau, t, None) if n == 1 or (n <= self.sh.m and not self.once) else self.loc.next(t)
        out = dict(flat=self.sh.minutes(self.loc.stats()), borrow=None, ev=None, ess=self.loc.ess(), redrawn=self.loc.redrawn if n > 1 else None)
        if sel:
            self.rec = self.replay(tau, t, sel) if fresh else self.rec.next(t)
            if n <= self.sh.m:
                self.lam = P.lam(self.rec, self.loc)
            out.update(borrow=self.sh.minutes(self.rec.stats()), ev=self.lam, ess_b=self.rec.ess())
        return out

    def close(self, tau: int, end: int) -> None:
        self.pf.close_segment(int(tau), int(end))      # always, as the existing code: its generator runs on


class Existing:
    """core.Bank (module text); needs every batch at once."""

    def __init__(self, sh: Shared, segments, seed: int, sid: int, M: int = C.M_PART):
        sh.arrive(len(sh.xy) - 1)
        blind = [dict(x=x, y=y, th=np.zeros(1), reg=-1) for x, y in sh.xy]
        self.sh, self.bank = sh, C.Bank(blind, segments, seed, sid, M, mu=sh.mu, mse=sh.mse)

    def stats(self, run: dict) -> tuple:
        x, w = run["law"]
        lo, hi = B.wquantile(x, w, (0.025, 0.975))
        return self.sh.minutes((float(run["est"][0]), math.sqrt(float(w @ (x - w @ x) ** 2)), float(lo), float(hi)))

    def query(self, tau: int, n: int, sel, fresh: bool) -> dict:
        t, bo, pf = int(tau) + n - 1, self.bank.bo, self.bank.pf
        loc = bo.run({}, pf, [], [], True, int(tau), t)
        out = dict(flat=self.stats(loc), borrow=None, ev=None, ess=loc["ess_end"])
        if sel:
            rec = bo.run({}, pf, *sel, False, int(tau), t, wf=W)
            if n <= self.sh.m:
                self.lam = B.lam_after(rec["steps"], loc["steps"], "log", 0.0, log_odds=True)
            out.update(borrow=self.stats(rec), ev=self.lam, ess_b=rec["ess_end"])
        return out

    def close(self, tau: int, end: int) -> None:
        self.bank.close(int(tau), int(end))


def run(sh: Shared, segments, arms: dict) -> tuple:
    """(rows, seconds): the stream's segments (first batch, length) in order, each queried after every batch against the entrances of the
    earlier closed ones.  A row: seg, n, t, sel, d2, win, k and out {arm: its query()}.  seconds: {"arrive", "select" and per arm "query",
    "close": the seconds of every call in order}."""
    clock, ents, rows = time.perf_counter, [], []
    sec = dict(arrive=[], select=[], query={a: [] for a in arms}, close={a: [] for a in arms})
    for g, (tau, length) in enumerate(segments):
        sel, info = None, dict(d2=None, win=0, k=0)
        for n in range(1, int(length) + 1):
            t0 = clock()
            sh.arrive(tau + n - 1)
            t1 = clock()
            fresh = n <= sh.m and len(ents) > 0
            if fresh:
                sel, info = sh.select(ents, tau, n)
            t2 = clock()
            sec["arrive"].append(t1 - t0)
            sec["select"].append(t2 - t1)
            out = {}
            for a, arm in arms.items():
                t0 = clock()
                out[a] = arm.query(tau, n, sel, fresh)
                sec["query"][a].append(clock() - t0)
            rows.append(dict(info, seg=g, n=n, t=int(tau) + n - 1, sel=sel, out=out))
        if g + 1 < len(segments):
            end = int(tau) + int(length) - 1
            for a, arm in arms.items():
                t0 = clock()
                arm.close(tau, end)
                sec["close"][a].append(clock() - t0)
            ents = ents + list(range(int(tau), end - sh.m + 2))
    return rows, sec
