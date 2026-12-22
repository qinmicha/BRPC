"""The arms of v5.16 on one stream (specification docs/notes/v516_spec.md, binding; the filter: grid.py).

What is reused.  Mean curves, min SSE, noise scale, likelihood, particle filter and smoother, distances and their generators: core.Bank of
tools/recall_explore, so calib's own functions; the selection dim_screen.rule at eps 0.45 (top 32, weights a_jn); the dispersion scales
of v5.15 (disperse.ARMS).  New here: the same likelihoods on the grid under the three dynamics.
Prior of a segment at the query after its batch n:  P_n = 0.25 U + 0.75 sum_j a_jn H_j', H_j' = the stored law of entrance j, or that law
dispersed once at entrance:  theta_1 | x, k ~ N(x, tau_k^2) truncated to the box, x ~ H_j, tau = 1.146 min (fixed) or 0, 0.5, 1, 2 min
with masses 1/4 (mixture).  Entrances of one segment have different stored laws under moving dynamics and share one under constant
dynamics, where their weights therefore add up; posteriors are never multiplied and a law always starts flat (nothing borrowed is stored).
Refresh: at n = 1 .. 6 the selection is that of n and the prefix is replayed once from P_n; from n = 7 on selection and veto are those of
n = 6 and the filter goes on.  Veto of a dynamics (borrows): the rule fires and Z_n(H_n) / Z_n(U) > 1/3 with that dynamics' own
undispersed H_n; the dispersed arms of the same dynamics keep this decision.  Equivalent to v5.8's Z_n(0.75 H_n + 0.25 U) / Z_n(U) > 1/2.
The truth never enters: Stream takes inputs and responses only, and nothing here knows a level, a regime or the kind of a stream.
Units: theta as the problem states it (PlantSim standardised, saved in minutes; the 1-D synthetic problem in theta units on [0, 3]).  The
scales tau are stated in minutes of the 29-minute box and used as that share of any box, like the filter's own q (0.05 of a third)."""
from __future__ import annotations

import math
from types import SimpleNamespace
from typing import Dict, Sequence

import numpy as np
from scipy.special import logsumexp

from calib.recall import dim_borrow as B
from calib.recall import dim_screen as D
from tools.recall_explore import core as C
from tools.recall_explore import disperse as P

from . import grid as G

BOX_MIN = 29.0                                   # minutes: the length of the box the scales tau are stated for
TAUS = {"veto": (0.0,), **P.ARMS}                # the three laws a borrowing arm can start from, minutes
STORED = ("moving", "constant")                  # the dynamics with memory; hazard is run flat only
DYNAMICS = (*STORED, "hazard")
CUT = math.log(1.0 / 3.0)                        # the veto: log Z_n(H_n) - log Z_n(U) above it
RAW = tuple(f"{d} {a}" for d in STORED for a in ("flat", *TAUS)) + ("hazard flat", "pf flat", "pf veto")      # the filters that are run
LZ_MIN = -700.0                                  # log evidence ratios are saved no lower than this


# ------------------------------------------------------------------------------------------------------------ problems
class Toy(D.AddSinFamily):
    """The 1-D problem of the paper's synthetic streams: y_sim = sin(5 theta x) + 5 x on x in [0, 1], theta in [0, 3], noise sd 0.2."""
    err_zero = 0.0

    def __init__(self):
        super().__init__(1, 1)


_TOY = None


def plant() -> SimpleNamespace:
    """PlantSim, prior [1, 30] min, with v5.8's settings (core.context)."""
    return C.context()


def toy() -> SimpleNamespace:
    """The 1-D synthetic problem with the same settings, its mean curves on the screen's 64 points (response scale 1)."""
    global _TOY
    if _TOY is None:
        prob = Toy()
        pts = D.eval_points(prob, "sobol", 64)
        c = D.mc_scale_for(prob, pts, "auto")[0]
        _TOY = SimpleNamespace(prob=prob, S=C.context().S, mc=D.MeanCurves(prob, pts, scale=c), c=c)
    return _TOY


def bank(problem, xy: Sequence, segments, seed: int, sid: int, M: int) -> C.Bank:
    """core.Bank for any problem (its constructor reads core's global context: replaced while it runs) from inputs and responses alone."""
    blind = [None if b is None else dict(x=np.asarray(b["x"], float), y=np.asarray(b["y"], float), th=np.zeros(1), reg=-1) for b in xy]
    keep, C._CTX = C.context(), problem
    try:
        return C.Bank(blind, segments, seed, sid, M)
    finally:
        C._CTX = keep


# ------------------------------------------------------------------------------------------------------------ one stream
class Stream:
    """Every arm on one stream (module text).  xy: batches with "x" and "y" (None = no batch at that position), whatever else they
    hold is not read; segments: (first batch, length) of the segments that are closed or queried; dynamics, particles: what is run."""

    def __init__(self, problem, xy, segments, seed: int, sid: int, M: int = C.M_PART, dynamics: Sequence[str] = DYNAMICS,
                 particles: bool = True, points: int = G.POINTS, measure: str = G.MEASURE):
        self.p, self.bank, self.particles = problem, bank(problem, xy, segments, seed, sid, M), particles
        pf = self.bank.pf
        self.m, self.W = int(self.bank.S["m"]), C.W25
        self.grid = G.Grid(pf.lo[0], pf.hi[0], points, measure)
        self.L = np.array([pf.loglik(t, self.grid.x[:, None]) for t in range(len(xy))])
        qh = dict(moving=(pf.q[0], pf.h), constant=(0.0, 0.0), hazard=(0.0, pf.h))
        self.dyn = {d: G.Dynamics(self.grid, *qh[d]) for d in dynamics}
        self.laws: Dict[str, dict] = {d: {} for d in STORED if d in self.dyn}
        self.unit = (pf.hi[0] - pf.lo[0]) / BOX_MIN                 # one minute of the 29-minute box in the problem's unit

    def close(self, tau: int, end: int) -> list:
        """Stores the closed segment tau .. end; returns its entrances (none in a segment of fewer than six batches)."""
        ents = list(range(int(tau), int(end) - self.m + 2))
        if self.particles:                       # always, as dim_screen.screen_stream: its generator runs on
            self.bank.close(tau, end)
        for d in self.laws if ents else ():
            self.laws[d].update(zip(range(int(tau), int(end) + 1), self.dyn[d].stored(self.L[tau:end + 1])))
        return ents

    def start(self, d: str, a, w) -> np.ndarray:
        """log masses [3, G] of the selection's law under dynamics d, undispersed and dispersed (TAUS)."""
        h = logsumexp(np.array([self.laws[d][int(e)] for e in a]) + np.log(w)[:, None], axis=0)
        return np.array([logsumexp([self.grid.disperse(h, t * self.unit) for t in ts], axis=0) - math.log(len(ts)) for ts in TAUS.values()])

    def summary(self, a) -> tuple:
        """(mean, sd, q025, q975) of a grid measure in the saved unit."""
        z, s = self.p.prob.err_zero, self.p.prob.err_scale
        m, sd, lo, hi = self.grid.stats(a)
        return z + s * m, s * sd, z + s * lo, z + s * hi

    def particle(self, run: dict) -> tuple:
        """The same of a particle filter's run (estimate: its weighted mean; quantiles: dim_borrow.wquantile)."""
        z, s, (x, w) = self.p.prob.err_zero, self.p.prob.err_scale, run["law"]
        lo, hi = B.wquantile(x, w, (0.025, 0.975))
        return float(z + s * run["est"][0]), s * math.sqrt(float(w @ (x - w @ x) ** 2)), float(z + s * lo), float(z + s * hi)

    def segment(self, tau: int, length: int, ents) -> list:
        """The queries after every batch of the segment (first batch tau) with the candidate entrances ents, one dict per n = 1 ..
        length: fired, win and k (candidates within eps, selected), d2 (the smallest squared distance), sel (entrances, weights), lz
        {dynamics: log Z_n(H') / Z_n(U) of the three laws}, lam (the particle filter's evidence, v5.8's number); post {filter: (mean,
        sd, q025, q975)}: the filters of RAW, borrowing ones as if the veto let them (flat's numbers where the rule does not fire)."""
        ents, L, pf, bo = np.asarray(ents, int), self.L, self.bank.pf, self.bank.bo
        U, H, out, sel, lam, info = {}, {}, [], None, 0.0, dict(d2=None, win=0, k=0)
        for n in range(1, int(length) + 1):
            t, post, lz = int(tau) + n - 1, {}, {}
            fresh = n <= self.m and len(ents) > 0
            if fresh:
                D2 = self.bank.dist2(ents, tau, n)
                g, _, inQ = D.rule(D2, n, self.bank.S)
                sel = (ents[g["pos"]], g["w"]) if g else None
                info = dict(d2=float(D2.min()), win=int(inQ.sum()), k=int(g["k"]) if g else 0)
            for d, f in self.dyn.items():
                U[d] = (self.grid.U if n == 1 else f.predict(U[d])) + L[t]
                post[f"{d} flat"] = flat = self.summary(U[d])
                if d not in self.laws:
                    continue
                if sel:
                    H[d] = f.run(self.start(d, *sel), L[tau:t + 1]) if fresh else f.predict(H[d]) + L[t]
                    lz[d] = np.maximum(G.log_z(H[d]) - G.log_z(U[d]), LZ_MIN).tolist()
                post.update({f"{d} {a}": self.summary(G.mix(U[d], H[d][i], self.W)) if sel else flat for i, a in enumerate(TAUS)})
            if self.particles:
                loc = bo.run({}, pf, [], [], True, int(tau), t)
                rec = bo.run({}, pf, *sel, False, int(tau), t, wf=self.W) if sel else loc
                lam = (B.lam_after(rec["steps"], loc["steps"], "log", 0.0, log_odds=True) if sel else 0.0) if n <= self.m else lam
                post.update({"pf flat": self.particle(loc), "pf veto": self.particle(rec)})
            out.append(dict(info, n=n, t=t, fired=bool(sel), sel=sel, lz=lz, lam=lam, post=post))
        return out


def run_stream(s: Stream, segments) -> list:
    """The stream's segments in order, each queried against every earlier closed one: the rows of segment(), with seg = its number."""
    out, ents = [], []
    for g, (tau, length) in enumerate(segments):
        out += [dict(r, seg=g) for r in s.segment(tau, length, ents)]
        if g + 1 < len(segments):
            ents = ents + s.close(tau, tau + length - 1)
    return out


# ------------------------------------------------------------------------------------------------------------ the veto
def frozen(n, x, seg, m: int = C.M_WIN) -> np.ndarray:
    """x per query, from n = 7 on that of the segment's query n = 6 (rows in stream order, seg = a key per segment)."""
    x, at = np.array(x), {}
    for i, k in enumerate(n):
        if k == m:
            at[seg[i]] = x[i]
        elif k > m:
            x[i] = at[seg[i]]
    return x


def borrows(n, fired, lz, seg) -> np.ndarray:
    """The veto's decision (module text) from the log evidence ratios lz of the undispersed law, frozen after n = 6."""
    return frozen(n, np.asarray(fired, bool) & (np.asarray(lz, float) > CUT), seg)
