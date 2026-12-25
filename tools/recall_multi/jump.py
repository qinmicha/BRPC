"""The jump sample of one batch: points and weights v_j that are properly weighted for U L_t (docs/notes/v524_derivation.md, section 3).

    explore          any look at the batch: Levenberg-Marquardt from the best 64 of 256 stratified points (for Student 512 of 2,048, as when that proposal was developed:
                     its narrow components need every end point; with 64 of 256 the log evidence of a five-parameter batch had a standard deviation of 1.7 instead of 0.04)
    frozen proposal  q = (1 - eps) sum_m w_m k_m + eps U, fixed before the weighted points are drawn;  k_m, through the end points of the search,
                       Profile   product of the one-dimensional conditionals, piecewise constant on 128 cells per coordinate
                       Student   Student t with 5 degrees of freedom and the inflated Gauss-Newton covariance
                     memory as PROPOSAL adds the stored clouds' means as profile centres with share 0.3
    weighted draws   theta_j ~ q, v_j = U(theta_j) L_t(theta_j) / (n q(theta_j)), so E sum_j v_j f(theta_j) = int f U L_t given the past and q, whatever the search found

A sample has a generator of its own, indexed by the caller with stream, repetition, batch and proposal: filters with the same proposal draw the same sample."""
from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Optional, Sequence

import numpy as np
from scipy.special import gammaln, logsumexp

from .model import Likelihood, stratified, systematic

SEARCH = dict(profile=(256, 64), student=(2048, 512))    # stratified points, how many of the best are searched from
STEPS = 12                                               # of Levenberg-Marquardt
SAME = 0.03                                              # end points in the same cell of this size are one centre
CELLS, INNER = 128, 0.05                                 # cells per coordinate; share spread evenly over the cells inside every profile
UNIFORM = dict(profile=0.05, student=0.10)               # eps
FREEDOM, WIDEN = 5, 1.5                                  # Student mixture: degrees of freedom, factor on the Gauss-Newton scale
MEMORY_SHARE = 0.3


@dataclass
class Sample:
    theta: np.ndarray                                    # [n, d]
    logv: np.ndarray                                     # [n], log v_j; sum_j v_j estimates B_t = int U L_t

    @property
    def log_evidence(self) -> float:
        return float(logsumexp(self.logv))


# ------------------------------------------------------------------------------------------------------------ explorer
def explore(like: Likelihood, t: int, rng, screen: int, starts: int) -> tuple:
    """(centres [C, d], covariances [C, d, d], weights [C]): distinct end points, inverse Gauss-Newton matrices, square roots of the Laplace masses."""
    lo, hi, d, s2, eye = like.lo, like.hi, like.d, like.st.s2[t], np.eye(like.d)
    th = stratified(screen, lo, hi, rng)
    th = th[np.argsort(-like.log(t, th), kind="stable")[:starts]]
    r, J = like.residuals(t, th)
    sse, damp = (r * r).sum(1), np.full(len(th), 1e-2)
    for _ in range(STEPS):
        A = np.einsum("mnk,mnl->mkl", J, J)
        g = np.einsum("mnk,mn->mk", J, r)
        A += (damp[:, None] * (1e-6 + np.einsum("mkk->mk", A)))[:, :, None] * eye
        new = np.clip(th + np.linalg.solve(A, g[:, :, None])[:, :, 0], lo, hi)
        r2, J2 = like.residuals(t, new)
        sse2 = (r2 * r2).sum(1)
        ok = sse2 < sse
        th, r, J, sse = np.where(ok[:, None], new, th), np.where(ok[:, None], r2, r), np.where(ok[:, None, None], J2, J), np.where(ok, sse2, sse)
        damp = np.where(ok, damp / 3.0, damp * 4.0)
    _, first = np.unique(np.round(th / SAME).astype(int), axis=0, return_index=True)
    th, J, sse = th[first], J[first], sse[first]
    cov = np.linalg.inv(np.einsum("mnk,mnl->mkl", J, J) / s2 + eye * (4.0 / (hi - lo) ** 2))          # the box as a weak prior keeps it finite
    log_mass = -0.5 * sse / s2 + 0.5 * np.linalg.slogdet(cov)[1]
    w = np.maximum(np.exp(0.5 * (log_mass - log_mass.max())), 1e-3)
    return th, cov, w / w.sum()


# ------------------------------------------------------------------------------------------------------------ frozen proposals, without their uniform part
class Profile:
    """sum_c w_c prod_k q_ck(theta_k), q_ck constant on cells and proportional to L_t(centre c with coordinate k moved to the cell's middle)."""

    def __init__(self, like: Likelihood, t: int, centres: np.ndarray, w: np.ndarray):
        self.lo, self.width, self.w = like.lo, (like.hi - like.lo) / CELLS, w
        l = like.profiles(t, centres, CELLS)
        p = np.exp(l - l.max(2, keepdims=True))
        self.p = (1.0 - INNER) * p / p.sum(2, keepdims=True) + INNER / CELLS                          # [C, d, CELLS], cell masses
        self.logp = np.log(self.p)
        self.below = np.cumsum(self.p, 2)
        self.below /= self.below[:, :, -1:]

    def draw(self, n: int, rng) -> np.ndarray:
        c, d = systematic(self.w, n, rng), len(self.lo)
        cell = np.empty((n, d), int)
        for k in range(d):                               # one search in the cumulative masses of all centres, laid end to end
            flat = (self.below[:, k] + np.arange(len(self.w))[:, None]).ravel()
            cell[:, k] = np.clip(np.searchsorted(flat, c + rng.random(n), side="right") - c * CELLS, 0, CELLS - 1)
        return self.lo + self.width * (cell + rng.random((n, d)))

    def log_density(self, th: np.ndarray) -> np.ndarray:
        cell = np.clip(((th - self.lo) / self.width).astype(int), 0, CELLS - 1)
        out = np.empty(len(th))
        for i in range(0, len(th), 8192):
            s = sum(self.logp[:, k, cell[i:i + 8192, k]] for k in range(len(self.lo)))                # [C, n]
            out[i:i + 8192] = logsumexp(s + np.log(self.w)[:, None], axis=0)
        return out - np.log(self.width).sum()


class Student:
    """sum_c w_c t_5(theta; centre c, WIDEN^2 x covariance c)."""

    def __init__(self, centres: np.ndarray, cov: np.ndarray, w: np.ndarray):
        self.c, self.w, self.chol = centres, w, WIDEN * np.linalg.cholesky(cov)
        self.inv = np.linalg.inv(self.chol)
        d = centres.shape[1]
        self.log0 = gammaln(0.5 * (FREEDOM + d)) - gammaln(0.5 * FREEDOM) - 0.5 * d * math.log(FREEDOM * math.pi) - np.log(np.diagonal(self.chol, axis1=1, axis2=2)).sum(1)

    def draw(self, n: int, rng) -> np.ndarray:
        c = systematic(self.w, n, rng)
        z = rng.standard_normal((n, self.c.shape[1])) / np.sqrt(rng.chisquare(FREEDOM, n) / FREEDOM)[:, None]
        return self.c[c] + np.einsum("nij,nj->ni", self.chol[c], z)

    def log_density(self, th: np.ndarray) -> np.ndarray:
        out = np.empty(len(th))
        for i in range(0, len(th), 4096):
            u = np.einsum("cij,ncj->nci", self.inv, th[i:i + 4096, None, :] - self.c[None])
            out[i:i + 4096] = logsumexp(-0.5 * (FREEDOM + th.shape[1]) * np.log1p((u * u).sum(2) / FREEDOM) + self.log0 + np.log(self.w), axis=1)
        return out


# ------------------------------------------------------------------------------------------------------------ the sample
def weighted_draws(like: Likelihood, t: int, inner, eps: float, n: int, rng) -> Sample:
    """n points of q = (1 - eps) inner + eps U with v_j = U L_t / (n q).  eps becomes the share that is really drawn uniformly, so the weights are exact."""
    k = max(int(round(n * eps)), 1)
    th = np.concatenate([inner.draw(n - k, rng), stratified(k, like.lo, like.hi, rng)])
    inside, logv = ((th >= like.lo) & (th <= like.hi)).all(1), np.full(n, -np.inf)
    x = th[inside]
    log_q = np.logaddexp(math.log1p(-k / n) + inner.log_density(x), math.log(k / n) - like.log_volume)
    logv[inside] = like.log(t, x) - like.log_volume - log_q - math.log(n)
    return Sample(th, logv)


def guided(like: Likelihood, t: int, n: int, rng, kind: str = "profile", clouds: Optional[Sequence[np.ndarray]] = None) -> Sample:
    """The guided jump sample of batch t.  clouds: memory as PROPOSAL; they change where the points lie, and the weights divide by the whole density."""
    c, cov, w = explore(like, t, rng, *SEARCH[kind])
    if kind == "student":
        return weighted_draws(like, t, Student(c, cov, w), UNIFORM[kind], n, rng)
    if clouds:
        c = np.concatenate([c, [x.mean(0) for x in clouds]])
        w = np.concatenate([(1.0 - MEMORY_SHARE) * w, np.full(len(clouds), MEMORY_SHARE / len(clouds))])
    return weighted_draws(like, t, Profile(like, t, c, w), UNIFORM[kind], n, rng)


def blind(like: Likelihood, t: int, n: int, rng) -> Sample:
    """The proposal q = U: stratified uniform points, v_j = L_t / n."""
    th = stratified(n, like.lo, like.hi, rng)
    return Sample(th, like.log(t, th) - math.log(n))
