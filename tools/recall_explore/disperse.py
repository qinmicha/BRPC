"""The dispersed prior of v5.15 (specification docs/notes/v515_spec.md, binding): a borrowed law H_j says "this level", the arms here say
"this level up to a between-visit shift".

Prior of a segment at the query after its batch n (the refresh: selection and weights a_jn of that n, prefix replayed once from it):
    P_n = (1 - W) sum_j a_jn (1/K) sum_k H_jk + W U,      W = 0.25,
    H_jk:  x ~ H_j (the entrance's smoothed law),  theta | x, k ~ N(x, tau_k^2) truncated to the prior box [1, 30] min.
Arms (ARMS, minutes): fixed = one tau, sqrt(1.3125) = 1.146; mixture = tau 0, 0.5, 1, 2 with masses 1/4.  tau = 0 is H_j itself, so
the arm (0,) is the original rule.  theta is standardised in the filter (theta = (minutes - 15.59) / 8.39): tau is divided by the
sd (err_scale) before use and lo, hi are the filter's own box.

One filter of 1,024 particles per arm; every particle carries its component (j, k), or U, through the resampling (its ancestry).
  draw     x, the entrance j and the share of U come from dim_screen.ThetaPF.prior_sample with the original rule's generator: the
           same systematic draw, so the same x and the same number of particles per entrance as the original rule.  What is new
           (k and the shift) has a generator of its own (T_DISP): no number of an existing arm moves.  k: a random order of the K
           values in every K consecutive borrowed particles, so component (j, k) holds its share of the 1,024 to within a
           particle or two and every mass is unbiased, however small.  The shift: one uniform v per particle by inversion of the
           truncated normal (trunc_normal), v = the van der Corput sequence along the particles of a k, turned by one random
           number (spread): each v is uniform, neighbouring x get evenly spread shifts.  Monte Carlo sd of the posterior mean,
           minutes, 120 repeats on development streams, original / fixed / mixture (in brackets fixed, mixture with independent
           k and v): v5.14's streams n = 1 0.010 / 0.014 / 0.014 (0.025, 0.029), n = 3 0.017 / 0.018 / 0.019 (0.019, 0.020); R4
           with 17-32 entrances, so up to 128 components, n = 1 0.014 / 0.014 / 0.014 (0.026, 0.023), n = 3 0.024 / 0.029 /
           0.029 (the same): from n = 2 on the filter's own resampling dominates.
  replay   dim_borrow.Borrow.run after its prior draw, line by line, with the component carried along: the same transitions,
           likelihood, predictive values and generator.  test_v515 and every record (gen_v515.ask) check that tau = (0,) gives
           Borrow.run's numbers bit for bit.
Estimate, interval and evidence are those of the pooled weighted particles (U's included), as for every rule of the screen.
Component weights: the final weight on a component's descendants estimates (1 - W) a_jn Z_n(H_jk) / K over the sum of these and
W Z_n(U) (Z_n(P) = the prefix normalising constant under prior P): nothing is averaged over entrances or levels before the filter,
and two neighbouring levels compete through their evidence only."""
from __future__ import annotations

import math
from typing import Sequence

import numpy as np
from scipy.special import ndtr, ndtri

from calib.recall import dim_borrow as B
from calib.recall import dim_screen as D

from . import core as C

TAUS = (0.0, 0.5, 1.0, 2.0)                      # minutes, equal masses
TAU_FIXED = math.sqrt(sum(t * t for t in TAUS) / len(TAUS))       # the mixture's added variance: sqrt(1.3125) = 1.146 min
ARMS = {"fixed": (TAU_FIXED,), "mixture": TAUS}
T_DISP = 721                                     # tag of the generator of k and the shifts (alpha_rules' bootstrap also uses 721, in another position)


def trunc_normal(x, tau: float, v, lo: float, hi: float) -> np.ndarray:
    """The quantile v of N(x, tau^2) truncated to [lo, hi] (normalised for every x: no mass collects at an edge; the clip only guards
    the last bit of the inversion, as in dim_screen.ThetaPF.move)."""
    a, b = ndtr((lo - x) / tau), ndtr((hi - x) / tau)
    return np.clip(x + tau * ndtri(a + v * (b - a)), lo, hi)


def spread(m: int, u: float) -> np.ndarray:
    """m numbers in (0, 1): the van der Corput sequence (the binary digits of 0 .. m - 1 mirrored at the point) + u, modulo 1.  For
    u uniform each is uniform; any run of consecutive ones is evenly spread."""
    i, v, f = np.arange(m), np.zeros(m), 0.5
    while i.any():
        v += f * (i & 1)
        i, f = i >> 1, 0.5 * f
    return np.clip((v + u) % 1.0, 1e-15, 1.0 - 1e-15)


def draw(pf, ents, w, W: float, taus: Sequence[float], M: int, rng, rng_flat, rng_new) -> tuple:
    """(theta [M, 1], key [M], component [M]) of the prior (module text); entrances ents with weights w > 0, taus in the filter's
    unit.  component = j K + k, or -1 for U.  Equal keys = equal rows (the first likelihood is evaluated once per key)."""
    w, J, K = np.asarray(w, float), len(ents), len(taus)
    if not (w > 0.0).all() or pf.d != 1:
        raise ValueError("draw: entrances of weight 0, or theta of more than one dimension")
    th, key = pf.prior_sample(ents, w, W, False, M, rng, rng_flat=rng_flat, return_keys=True)
    j = key >> 40                                # prior_sample's component: 0 .. J - 1, then U
    at = np.flatnonzero(j < J)                   # the borrowed particles, entrance by entrance, along each law
    k = np.zeros(len(at), int)
    if K > 1:
        k = rng_new.permuted(np.tile(np.arange(K), (len(at) // K + 1, 1)), axis=1).reshape(-1)[:len(at)]
    comp = np.full(M, -1)
    comp[at] = j[at] * K + k
    th, key = th.copy(), key.copy()
    for q, tau in enumerate(taus):
        i = at[k == q]
        if tau > 0.0 and len(i):
            th[i, 0] = trunc_normal(th[i, 0], tau, spread(len(i), rng_new.random()), pf.lo[0], pf.hi[0])
            key[i] = ((J + 3) << 40) + i         # all different, and none of prior_sample's
    return th, key, comp


def replay(bo, pf, th, key, comp, tau: int, t: int, rng) -> dict:
    """The query filter over the batches tau..t from the particles of draw: dim_borrow.Borrow.run's lines after its prior draw,
    with the components carried through the resampling.  est, steps (predictive values), ess_end, law as Borrow.run's; comp."""
    _, first, inv = np.unique(key, return_index=True, return_inverse=True)
    inv = inv.reshape(-1)
    ll_d, ys_d = bo._ll(pf, tau, th[first])
    ll = ll_d[inv]
    cnt = np.bincount(inv, minlength=len(first)).astype(float)
    steps = [bo._step(pf, tau, ll_d, ys_d, w=cnt / cnt.sum())]
    wt = D.norm_w(ll)
    for s in range(tau + 1, t + 1):
        i = D.systematic(wt, len(th), rng.random())
        th, comp = pf.move(th[i], rng), comp[i]
        ll, ys = bo._ll(pf, s, th)
        steps.append(bo._step(pf, s, ll, ys))
        wt = D.norm_w(ll)
    return dict(est=wt @ th, steps=steps, ess_end=D.ess(wt) / len(th), law=(th[:, 0], wt), comp=comp)


def run(bank, ents, w, tau: int, t: int, taus: Sequence[float], W: float = C.W25) -> dict:
    """The filter of the query after batch t from the dispersed prior of the entrances ents with weights w (module text), taus in
    MINUTES.  Adds the posterior weights of the components: mass [entrances, taus], mass_U."""
    bo, pf = bank.bo, bank.pf
    gen = lambda tag: np.random.default_rng([bo.seed, bo.sid, int(t), tag])
    rng, sd = gen(D.T_FILTER), bank.prob.err_scale
    th, key, comp = draw(pf, ents, w, W, [v / sd for v in taus], bo.Mq, rng, gen(D.T_FLAT), gen(T_DISP))
    out = replay(bo, pf, th, key, comp, int(tau), int(t), rng)
    m = np.bincount(out["comp"] + 1, weights=out["law"][1], minlength=1 + len(ents) * len(taus))
    return dict(out, mass_U=float(m[0]), mass=m[1:].reshape(len(ents), len(taus)))


def log_z(out: dict) -> float:
    """log Z_n of a run: the sum of its log predictive values."""
    return float(sum(s[0] for s in out["steps"]))


def lam(out: dict, loc: dict) -> float:
    """Z_n(P) / (Z_n(P) + Z_n(U)) of a run and the flat filter: the veto's number (dim_borrow.lam_after, as core.Bank.query).  With W =
    0.25 a veto recomputed from it borrows iff it exceeds 1/3, i.e. iff Z_n(P) / Z_n(U) > 1/2 (summarize_v58.LAM_CUT)."""
    return B.lam_after(out["steps"], loc["steps"], "log", 0.0, log_odds=True)


def select(bank, D2, n: int):
    """The unchanged selection at eps 0.45 (dim_screen.rule): positions pos among the candidates and weights w, or None."""
    return D.rule(np.asarray(D2, float), int(n), dict(bank.S, eps=C.EPS))[0]
