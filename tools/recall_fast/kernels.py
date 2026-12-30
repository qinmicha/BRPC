"""The functions in which the filters spend their time.  Each is meant to give the numbers of the one that it stands for up to rounding; tools/recall_fast/test_fast.py compares them on
the cases tried there, which is no guarantee for others.

    cloud_density    tools/recall_several/filters.py.  An atom's kernel is skipped where it cannot matter.  S_k(x) is the mean over ATOMS atoms of a normal density with sd q in every coordinate, divided by the mass that
                     each has inside the box, at least (ndtr(BOX / q) - 1/2)^d.  An atom farther than c q from x therefore adds less than peak x exp(-c^2 / 2) / ATOMS, peak = (q sqrt(2 pi) (ndtr(BOX / q) - 1/2))^-d, and
                     all that are left out together add less than peak x exp(-c^2 / 2) to S_k and to any mean of the S_k.  In the prior J(x) = a_0 U + sum_k a_k S_k + .. this is below LOST x a_0 U if
                     c^2 = 2 log(peak x BOX^d x sum_k a_k / (a_0 LOST)): `cut`.  With d = 5 and `mix`, a_0 = 1/4 and sum a_k = 1/2, c = 9.8.
                     Atoms are sorted into boxes of at most LEAF; a point looks only at boxes within c q.  Copies of an atom are counted, not computed again.
    mixture          Student.log_density of tools/recall_multi/jump.py, with matrix products and whole powers in place of einsum, log1p and logsumexp
    profile          Profile.log_density of the same file, with products in place of logarithms and logsumexp
    sse              sum of v_s SSE_s of tools/recall_noise/filters.py, in blocks that stay in the processor's cache and with the simulators of `simulate`
    log_lower        tools/recall_noise/filters.py.  P(a, x) for whole a and x >= a by its finite sum, 1 - exp(-x) sum_{k < a} x^k / k!; elsewhere as before"""
from __future__ import annotations

import math
from collections import OrderedDict

import numpy as np
import torch
from scipy.special import ndtr

from tools.recall_multi.filters import ATOMS
from tools.recall_multi.jump import CELLS, FREEDOM, Student
from tools.recall_multi.model import Q, Family
from tools.recall_noise.filters import log_lower as slow_lower
from tools.recall_several.filters import BOX
from tools.recall_share.simulator import Coupled

LOST, LEAF, BLOCK, KEEP = 1e-12, 64, 1024, 256            # share of the uniform part that may be lost; atoms in a box, points at a time, clouds remembered
WHOLE = 200                                               # largest a of the finite sum


# ------------------------------------------------------------------------------------------------------------ stored regimes
def cut(d: int, ratio: float) -> float:
    """c of the module text.  ratio: sum_k a_k / a_0."""
    q = Q * BOX
    return math.sqrt(2.0 * (d * math.log(BOX / (q * math.sqrt(2.0 * math.pi) * (ndtr(BOX / q) - 0.5))) + math.log(max(ratio, 1.0) / LOST)))


class Atoms:
    """A cloud's different atoms in boxes: [(lowest corner, highest, atoms, log of (copies / truncation))]."""

    def __init__(self, at: np.ndarray):
        q = Q * BOX
        x, copies = np.unique(at, axis=0, return_counts=True)
        l = np.log(copies) - np.log(ndtr((BOX - x) / q) - ndtr(-x / q)).sum(1)
        self.lo, self.hi, self.boxes, todo = x.min(0), x.max(0), [], [np.arange(len(x))]
        while todo:
            i = todo.pop()
            v = x[i]
            if len(i) > LEAF:
                k = int(np.argmax(np.ptp(v, axis=0)))
                i = i[np.argsort(v[:, k], kind="stable")]
                todo += [i[:len(i) // 2], i[len(i) // 2:]]
            else:
                self.boxes.append((v.min(0), v.max(0), v, l[i]))


known: "OrderedDict[int, tuple]" = OrderedDict()          # {id of an array: (the array, its Atoms)}; the array is held, so its id stays its own.  Not safe between threads: one process, one thread


def atoms(at: np.ndarray) -> Atoms:
    """The cloud's Atoms, made once.  From then on the cloud is read-only."""
    if id(at) not in known:
        at.setflags(write=False)
        known[id(at)] = at, Atoms(at)
        if len(known) > KEEP:
            known.popitem(last=False)
    return known[id(at)][1]


def near(x: np.ndarray, lo: np.ndarray, hi: np.ndarray, r2: float) -> np.ndarray:
    """Which points are within the root of r2 of a box."""
    g = np.maximum(lo - x, x - hi)
    np.maximum(g, 0.0, out=g)
    return np.flatnonzero(np.einsum("ij,ij->i", g, g) < r2)


def cloud_density(th: np.ndarray, clouds, ratio: float = 0.0) -> np.ndarray:
    """S_k(theta) [n, clouds].  ratio: sum of the clouds' shares in the prior over the uniform part's.  0, for a prior without a uniform part or an unknown one: nothing is skipped."""
    d, q, out = th.shape[1], Q * BOX, np.zeros((len(th), len(clouds)))
    r2 = (cut(d, ratio) * q) ** 2 if ratio else math.inf
    for c, at in enumerate(clouds):
        A = atoms(at)
        i = near(th, A.lo, A.hi, r2)
        if not len(i):
            continue
        x, s = th[i], np.zeros(len(i))
        for lo, hi, v, l in A.boxes:
            j = near(x, lo, hi, r2)
            mid = 0.5 * (lo + hi)
            v = (v - mid) / q
            v2 = l - 0.5 * (v * v).sum(1)
            for b in range(0, len(j), BLOCK):
                of = j[b:b + BLOCK]
                y = (x[of] - mid) / q
                e = y @ v.T
                e += v2
                e -= 0.5 * np.einsum("ij,ij->i", y, y)[:, None]
                s[of] += np.exp(e, out=e).sum(1)
        out[i, c] = s
    return out / (ATOMS * (q * math.sqrt(2.0 * math.pi)) ** d)


# ------------------------------------------------------------------------------------------------------------ the proposals for a new regime
def profile(p, th: np.ndarray) -> np.ndarray:
    """p.log_density(th); p: a Profile of tools/recall_multi/jump.py.  Its cell masses are at least INNER / CELLS, so that their products need no logarithm."""
    cell = np.clip(((th - p.lo) / p.width).astype(int), 0, CELLS - 1)
    out = np.empty(len(th))
    for i in range(0, len(th), BLOCK):
        at = cell[i:i + BLOCK]
        s = p.p[:, 0].take(at[:, 0], axis=1)
        for k in range(1, len(p.lo)):
            s *= p.p[:, k].take(at[:, k], axis=1)
        out[i:i + BLOCK] = p.w @ s
    return np.log(out) - np.log(p.width).sum()


def mixture(p, th: np.ndarray) -> np.ndarray:
    """p.log_density(th); p: a Student of tools/recall_multi/jump.py."""
    n, (C, d) = len(th), p.c.shape
    if (FREEDOM + d) % 2:
        return Student.log_density(p, th)                 # by its class: p's own log_density may be this function
    A, at = p.inv.transpose(2, 0, 1).reshape(d, C * d) / math.sqrt(FREEDOM), np.einsum("cij,cj->ci", p.inv, p.c).ravel() / math.sqrt(FREEDOM)
    l = p.log0 + np.log(p.w)
    top = float(l.max())
    w, out, m = np.exp(l - top), np.empty(n), max(BLOCK * 64 // (C * d), 16)
    for i in range(0, n, m):
        u = th[i:i + m] @ A
        u -= at
        u *= u
        g = u.reshape(-1, C, d).sum(2)
        g += 1.0
        f = g.copy()
        for _ in range((FREEDOM + d) // 2 - 1):
            f *= g
        out[i:i + m] = (1.0 / f) @ w
    if not (out > 1e-290).all():                          # too far from every centre for the plain sum
        return Student.log_density(p, th)
    return np.log(out) + top


# ------------------------------------------------------------------------------------------------------------ likelihood and noise
def normalised(lw: np.ndarray) -> tuple:
    """tools/recall_multi/model.py: (weights, log of the sum) of unnormalised log weights."""
    top = float(lw.max())
    w = np.exp(lw - top)
    s = float(w.sum())
    return w / s, top + math.log(s)


def simulate(fam, X: np.ndarray, th: np.ndarray) -> np.ndarray:
    """fam.ysim32(X, th) of the two simulator families [points, rows], with sin and exp of torch and the points along the memory: the same float32 numbers up to their rounding.
    Any other class, a subclass too, is asked itself."""
    if type(fam) not in (Family, Coupled) or type(fam) is Family and fam.dx == 1:
        return fam.ysim32(X, th)
    f, x = np.asarray(th, np.float32).T.copy(), np.asarray(X, np.float32).T[:, :, None]                   # out: [rows, points]
    if type(fam) is Coupled:
        u, p, v = (-x[2] * (0.5 + x[3])) * f[2], (3.0 * x[0]) * f[0], (3.0 * x[4]) * f[3]
        p += (2.0 * x[1]) * f[1]
        v -= (2.5 * x[5]) * f[4]
        for a, g in ((u, torch.exp_), (p, torch.sin_), (v, torch.sin_)):
            g(torch.from_numpy(a))
        u *= p
        u *= np.float32(2.6)
        np.multiply(u, 0.5 * x[7], out=p)
        p += 0.8 + x[6]
        p *= v
        p += u
        return p.T
    out, a = np.zeros((len(X), len(th)), np.float32), np.empty((len(X), len(th)), np.float32)
    X5, z, wave = (5.0 * np.asarray(X, float)).astype(np.float32), 5.0 * np.asarray(th, float), torch.from_numpy(a)
    for j in range(fam.dx):
        np.multiply(X5[:, j, None], f[fam.groups[j]], out=a)
        torch.sin_(wave)
        out += a
    out *= np.float32(fam.cs)
    out += (fam.cs * 5.0 * X.sum(1)).astype(np.float32)[:, None]
    mean = np.where(z > 1e-12, (1.0 - torch.cos(torch.from_numpy(z)).numpy()) / np.where(z > 1e-12, z, 1.0), 0.0)            # mu_sin; theta >= 0
    out += (fam.ci * (mean @ fam.n_k + 2.5 * fam.dx)).astype(np.float32)
    return out.T


def sse(st, rows: int, b: int, t: int, x: np.ndarray, v: np.ndarray, exact: bool = False) -> np.ndarray:
    sim = st.fam.ysim32 if exact else lambda X, th: simulate(st.fam, X, th)
    own = slice(b, t + 1)
    X, y, k = st.X[own].reshape(-1, st.X.shape[2]), st.Y[own].reshape(-1).astype(np.float32)[None], np.repeat(v[own], rows)
    out, m = np.empty(len(x)), max(BLOCK * 32 // len(X), 128)
    for i in range(0, len(x), m):
        r = y - sim(X, x[i:i + m])
        r *= r
        out[i:i + m] = r.astype(np.float64) @ k
    return out


def log_lower(a, x) -> np.ndarray:
    a, x = np.broadcast_arrays(np.asarray(a, float), np.asarray(x, float))
    shape, a, x = a.shape, a.ravel(), x.ravel()
    out, whole = np.empty(len(a)), np.isfinite(x) & (x >= a) & (a >= 1.0) & (a <= WHOLE) & (a == np.floor(a))
    i = np.flatnonzero(whole)
    c = a[i].astype(np.int16)
    if len(c) and c.min() != c.max():
        o = np.argsort(c, kind="stable")
        i, c = i[o], c[o]
    ends = np.append(np.flatnonzero(np.diff(c)) + 1, len(c))
    first = 0
    for end in ends if len(c) else ():
        k = int(c[first])
        for b in range(first, end, 4 * BLOCK):
            j = i[b:min(b + 4 * BLOCK, end)]
            y = x[j]
            term = np.exp((k - 1.0) * np.log(y) - y - math.lgamma(k))                                    # the largest term first, for x >= a
            total, back = term.copy(), 1.0 / y
            for r in range(k - 1, 0, -1):
                term *= back
                term *= r
                total += term
            out[j] = np.log1p(-total)
        first = end
    j = np.flatnonzero(~whole)
    if len(j):
        out[j] = slow_lower(a[j], x[j])
    return out.reshape(shape)
