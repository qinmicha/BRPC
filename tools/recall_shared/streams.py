"""The streams of v5.27 (docs/notes/v527_spec.md, "Streams").  Eight inputs, 20 rows a batch, 5 regimes x 3 visits x 10 batches, box [0, 3]^d, noise sd 0.2.

    S<d>, D<d>       v5.24's sharp and discrepant families, as they are (tools/recall_multi/streams.py)
    V<d>_<share>     y = f(x, theta_r) + b(x) + c_r(x) + e;  theta_r uniform on the box;  b, c_r additive: per input a line and the four lowest cosines, Gaussian coefficients, expected
                     mean squares share x 0.327 and (1 - share) x 0.327;  target = L2 projection;  a regime whose projection is ambiguous or extreme is drawn again (family D's rule)
    V5R              as V5_55, but b and c_r are cosines of degree 11, 13, 16, 19, 23: outside a small basis, and they do move theta
    V5I              half of the mean square of b and of c_r sits in products of cosines of two inputs: outside every additive basis, orthogonal to the simulator's tangent
    V5T              b turns by 90 degrees over the stream, in equal steps at the segment borders;  every visit has its own target
    V5M              regimes 0-2 share one b, regimes 3-4 an independent one
    V5U              15 regimes, one visit each
    V5Q              the noise sd is log-uniform on [0.1, 0.4], one number per stream; every arm is told 0.2
    V5W              the ambiguous regimes are kept

The noise scale s_t^2 of every arm follows the project's rule from the batch itself.  `info` holds what no arm may see: the noiseless responses, b on the rows, the generating theta, the
shared and the own mean square that the convention (projection) leaves.  The generators are those of the pilot (tag 9650).  Its rows, responses and order come
out number for number where the same regimes are kept (checked at seed 9531), its targets only to about 0.01: the search here runs until it stands still, the pilot's stopped after eight steps.
Where that moves a regime over the ambiguity rule another one is kept, and the stream is a different one (one of four compared, seed 9533)."""
from __future__ import annotations

import functools
import math

import numpy as np

from tools.recall_multi import streams as S
from tools.recall_multi.model import Family

from .shared import Search

TAG, TOTAL = 9650, 0.327                                  # 0.327: the mean square of family D's discrepancy at d = 5
SHARE = 0.55                                              # of the cells with a letter
VARIANTS = "RITMUQW"
ROUGH = (11, 13, 16, 19, 23)
PRODUCTS, TURN, SOUND = 12, 0.5 * math.pi, (0.1, 0.4)
GAP, INSIDE = 0.2, (0.2, 2.8)                             # family D's rule
REFERENCE, COARSE = 4000, 1000                            # uniform rows of the projection; those of its global search
NOISE = 0.2                                               # what every arm is told


def split(cell: str) -> tuple:
    """(family letter, d, share, variant)"""
    head, _, share = cell.partition("_")
    if head[0] in "SD":
        return head[0], int(head[1:]), None, ""
    return "V", int(head[1]), int(share) / 100.0 if share else SHARE, head[2:]


# ------------------------------------------------------------------------------------------------------------ discrepancies
def smooth(X) -> np.ndarray:
    """Per input a line and the four lowest cosines, 5 dx features of variance 1.  A line and the lowest cosine are nearly collinear (correlation -0.99): the mean square of F u is |u|^2 in the mean
    over independent coefficients, not curve by curve."""
    k = np.arange(1, 5) * np.pi
    return np.concatenate([np.concatenate([np.sqrt(12.0) * (X[:, j:j + 1] - 0.5), np.sqrt(2.0) * np.cos(X[:, j:j + 1] * k[None, :])], 1) for j in range(X.shape[1])], 1)


def rough(X) -> np.ndarray:
    k = np.array(ROUGH) * np.pi
    return np.concatenate([np.sqrt(2.0) * np.cos(X[:, j:j + 1] * k[None, :]) for j in range(X.shape[1])], 1)


def products(X, pairs) -> np.ndarray:
    """2 cos(j pi x_a) cos(k pi x_b), a != b: variance 1, orthogonal to every function that is additive in the inputs."""
    return np.stack([2.0 * np.cos(j * np.pi * X[:, a]) * np.cos(k * np.pi * X[:, b]) for a, b, j, k in pairs], 1)


def gap(fam, X, z, th, grid, tables) -> float:
    """Family D's gap_rel: the smallest relative gap, over the coordinates, to a local minimum of the profile farther than 0.05 from th."""
    r = z - fam.ysim(X, th)[0]
    J1, own, best = float(r @ r), fam.own_parts(X, th[None])[0], math.inf
    for k in range(fam.dth):
        J = ((r + own[k] - tables[k]) ** 2).sum(1)
        low = np.flatnonzero(np.r_[True, J[1:] < J[:-1]] & np.r_[J[:-1] < J[1:], True])
        low = low[np.abs(grid[low] - th[k]) > 0.05]
        if len(low):
            best = min(best, float(J[low].min()) / J1 - 1.0)
    return best


def shares(curves: np.ndarray) -> tuple:
    """(shared, own) mean square of the regimes' curves [regimes, rows], both unbiased (one-way random effects)."""
    G, mean = len(curves), curves.mean(0)
    own = float(((curves - mean) ** 2).mean(1).sum() / (G - 1))
    return float((mean ** 2).mean()) - own / G, own


# ------------------------------------------------------------------------------------------------------------ streams
@functools.lru_cache(4)
def make(cell: str, seed: int, ds: S.Design = S.Design()) -> S.Stream:
    letter, d, share, variant = split(cell)
    if letter in "SD":
        return known(letter, d, seed, ds)
    if variant and variant not in VARIANTS:
        raise ValueError(f"unknown cell {cell}")
    fam = Family(max(ds.inputs, d), d)
    r_theta, r_order, r_x, r_eps, r_b, r_c, r_ref, r_more = (np.random.default_rng([TAG, d, seed, k]) for k in range(8))
    many = ds.unseen if variant == "U" else ds.regimes
    order = np.arange(many) if variant == "U" else S.visit_order(ds.regimes, ds.visits, r_order)
    F = rough if variant == "R" else smooth
    q, part = 5 * fam.dx, 0.5 if variant == "I" else 1.0  # part: of the mean square, in the additive features
    more = 0
    if variant == "I":
        pairs = [(*r_more.choice(fam.dx, 2, replace=False), *r_more.integers(1, 3, 2)) for _ in range(PRODUCTS)]
        features, more = lambda X: np.concatenate([F(X), products(X, pairs)], 1), PRODUCTS
    else:
        features = F

    def coefficients(rng, rng2, mean_square: float) -> np.ndarray:
        u = rng.standard_normal(q) * math.sqrt(part * mean_square / q)
        return np.concatenate([u, rng2.standard_normal(more) * math.sqrt((1.0 - part) * mean_square / more)]) if more else u

    beta = coefficients(r_b, r_more, share * TOTAL)
    other = coefficients(r_more, r_more, share * TOTAL) if variant in "TM" and variant else None
    noise = math.exp(r_more.uniform(*np.log(SOUND))) if variant == "Q" else ds.noise
    segments = len(order)

    def common(r: int, s: int) -> np.ndarray:
        """b's coefficients for regime r in segment s."""
        if variant == "T":
            a = TURN * s / (segments - 1)
            return math.cos(a) * beta + math.sin(a) * other
        return other if variant == "M" and r >= 3 else beta

    Xref = r_ref.random((REFERENCE, fam.dx))
    Bref, grid, search = features(Xref), np.linspace(0.0, 3.0, 601), Search(fam)
    tables = fam.parts(Xref[:COARSE], grid)[0]

    def project(th0: np.ndarray, u: np.ndarray):
        """The target of f(., th0) + features u, None where the rule refuses it."""
        z = fam.ysim(Xref, th0)[0] + Bref @ u
        th = search.locally(Xref, z, search.globally(Xref[:COARSE], z[:COARSE], th0)[0])[0]
        sound = variant == "W" or ((th >= INSIDE[0]).all() and (th <= INSIDE[1]).all() and gap(fam, Xref[:COARSE], z[:COARSE], th, grid, tables) >= GAP)
        return th if sound else None

    regimes, gamma, visits, drawn = [], [], [], 0        # visits: {segment: target} of every regime
    while len(regimes) < many:
        th0, g, drawn = r_theta.uniform(0.0, 3.0, d), coefficients(r_c, r_more, (1.0 - share) * TOTAL), drawn + 1
        own = np.flatnonzero(order == len(regimes))
        if not S.far(th0, regimes, ds.apart):
            continue
        to, kept = {}, [t for v in visits for t in v.values()]
        for s in own if variant == "T" else own[:1]:
            th = project(th0, common(len(regimes), s) + g)
            if th is None or not S.far(th, kept, ds.apart):
                break
            to[s] = th
        else:
            regimes.append(th0), gamma.append(g), visits.append({s: to[s if variant == "T" else own[0]] for s in own})
    level = np.array([visits[r][s] for s, r in enumerate(order)])
    T = segments * ds.length
    X = np.array([fam.draw_x(ds.rows, r_x) for _ in range(T)])
    clean, b = np.empty((T, ds.rows)), np.empty((T, ds.rows))
    for t in range(T):
        s = t // ds.length
        r, Phi = order[s], features(X[t])
        b[t] = Phi @ common(r, s)
        clean[t] = fam.ysim(X[t], regimes[r])[0] + Phi @ (common(r, s) + gamma[r])
    Y = clean + noise * r_eps.standard_normal((T, ds.rows))
    s2 = np.array([S.noise_rule(fam, X[t], Y[t], ds.noise) for t in range(T)])
    first = [int(np.flatnonzero(order == r)[0]) for r in range(many)]
    left = np.array([fam.ysim(Xref, regimes[r])[0] + Bref @ (common(r, first[r]) + gamma[r]) - fam.ysim(Xref, level[first[r]])[0] for r in range(many)])
    of = np.repeat(np.array(regimes)[order], ds.length, 0)
    return S.Stream("D", int(seed), fam, X, Y, np.repeat(level, ds.length, 0), s2, order, ds.length, 1, 0.0,
                    dict(cell=cell, clean=clean, b=b, generating=of, moved=np.abs(level - np.array(regimes)[order]).max(1), drawn=drawn / many, noise=noise, shares=shares(left)))


def known(letter: str, d: int, seed: int, ds: S.Design) -> S.Stream:
    """v5.24's stream with the noiseless responses beside it."""
    st = S.make(letter, d, seed, ds)
    if letter == "S":
        clean, extra = np.array([st.fam.ysim(x, th)[0] for x, th in zip(st.X, st.theta)]), dict(generating=st.theta)
    else:
        phis, targets, _ = S.discrepant_regimes(ds.regimes, st.fam, ds, S.generator("D", d, seed, 0))
        clean = np.array([st.fam.truth(x, phis[st.order[t // ds.length]]) for t, x in enumerate(st.X)])
        X = np.random.default_rng([TAG, d, seed, 6]).random((REFERENCE, st.fam.dx))
        extra = dict(shares=shares(np.array([st.fam.truth(X, phi) - st.fam.ysim(X, th)[0] for phi, th in zip(phis, targets)])))
    st.info.update(cell=f"{letter}{d}", clean=clean, noise=ds.noise, **extra)
    return st
