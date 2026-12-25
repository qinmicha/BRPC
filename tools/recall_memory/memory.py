"""The remembered discrepancy of v5.25 (docs/notes/v525_spec.md with its amendment, binding): forecasts, the memory of closed segments, the check of the history, the arms.

THE FORECAST of a row x* from the rows D = (X_D, y_D) and the theta law {theta_i, w_i} (kernel.py has c, rho and the prior of tau^2):

    C = c(X_D, X_D) + rho I     a = C^-1 c(X_D, x*)     u = 1 + rho - c(x*, X_D) a     r_i = y_D - f(X_D, theta_i)
    mu_i = f(x*, theta_i) + a' r_i          b_i = 0.10^2 + r_i' C^-1 r_i / 2          nu = 2 + |D|
    law       sum_i w_i Student-t_nu(centre mu_i, squared scale 2 b_i u / nu)          (nu / 2 = 1 + |D| / 2 is the shape of tau^2 given D, so 2 b_i / nu = b_i / shape)
    point     sum_i w_i mu_i          interval   the 5 % and 95 % points of the mixture, thinned to 128 equally weighted particles by one systematic draw with offset 1/2, by bisection.
              The draw goes through the particles in the order of their theta: in the order of their numbers it misses the specification's own check (no end moves by more than 0.005).
              Without rows D (reference S) all particles are used: the mixture is wide there, and 128 miss that check by a little
A row of D enters through r_i alone, with the theta_i of the forecast on both sides: what theta explains of it is not added again by the discrepancy.

THE MEMORY.  A closed segment leaves its rows and a label.  Candidate after batch t: the closed segment with the largest summed weight of its retained entrances (ties: the earliest); the candidate
rows H = all rows of the closed segments that carry its label, but for a row whose other copy is in the current segment or in the batch to forecast.  No selection, no candidate.
THE CHECK, after every batch, with fbar = sum_i w_i f(., theta_i) of the LOCAL law and the segment's rows so far (X, y):

    S_hist = mean (y - fbar(X) - c(X, X_H) (c(X_H, X_H) + rho I)^-1 (y_H - fbar(X_H)))^2          S_sim = mean (y - fbar(X))^2          borrow H iff S_hist < max(0.10^2, S_sim)
The responses it uses have also shaped the LOCAL law: it is causal, but in-sample.  One decision per batch, for arms 3 and 4.  At a segment's close its label is the candidate's if the check
accepted after its last batch, otherwise a new one.  Segments of every length leave rows and a label.

THE ARMS (law; borrowed rows; D = borrowed rows, then the current segment's rows through batch t):
    1 local                 LOCAL;  none                                 3 borrow discrepancy    LOCAL;   H when the check accepts
    2 borrow theta          BORROW; none                                 4 borrow both           BORROW;  H when the check accepts
    S simulator only        LOCAL, D empty                               O known level           BORROW;  all closed rows of the true level, no check
    V veto as the gate      BORROW; H whenever the veto borrows, with labels given by the veto           W wrong level      LOCAL; all closed rows of the nearest other level (ties: the lower), through the check
    1k, 3k                  arms 1 and 3 with the kernel of the stream's own first segment, in their check and labels too.  They exist from the end of that segment on (nan before)
The forecast of batch t + 1 is made from the state after batch t and the inputs of t + 1, also when t + 1 opens a segment: that it does is known only when its responses are there.
Only O and W read the level of a segment; nothing of the other arms changes if the levels do (tested)."""
from __future__ import annotations

import math
import time
from types import SimpleNamespace
from typing import Dict, List, Optional

import numpy as np
from scipy.linalg import cholesky, solve_triangular
from scipy.special import stdtr

from . import kernel as K
from .streams import COPIES, fail, to_raw, without_copies

MAIN = {"1": "local", "2": "borrow theta", "3": "borrow discrepancy", "4": "borrow both"}
REFERENCES = {"S": "simulator only", "O": "known level", "V": "veto as the gate", "W": "wrong level"}
OWN_KERNEL = {"1k": "local, kernel of the first segment", "3k": "borrow discrepancy, kernel of the first segment"}
ARMS = {**MAIN, **REFERENCES, **OWN_KERNEL}
FLOOR2 = 0.10 ** 2                                       # the filter's own noise scale, squared
THIN, STEPS, TAILS = 128, 40, (0.05, 0.95)               # particles of an interval, halvings, its ends
NONE = np.zeros(0, int)


# ------------------------------------------------------------------------------------------------------------ the forecast
def ends(law, mu: np.ndarray, scale: np.ndarray, nu: float, thin: Optional[int] = THIN) -> np.ndarray:
    """[2, rows]: the points TAILS of the mixtures sum_i w_i t_nu(mu [M, rows], scale [M, rows]) (module text).  thin None: all particles."""
    w = law.w
    if thin is not None:
        order = np.argsort(law.theta, kind="stable")
        cum = np.cumsum(w[order])
        at = order[np.minimum(np.searchsorted(cum / cum[-1], (np.arange(thin) + 0.5) / thin, side="right"), len(w) - 1)]
        w, mu, scale = np.full(thin, 1.0 / thin), mu[at], scale[at]
    out = []
    for q in TAILS:
        lo, hi = (mu - 40 * scale).min(0), (mu + 40 * scale).max(0)
        for _ in range(STEPS):
            mid = 0.5 * (lo + hi)
            below = w @ stdtr(nu, (mid - mu) / scale) < q
            lo, hi = np.where(below, mid, lo), np.where(below, hi, mid)
        out.append(0.5 * (lo + hi))
    return np.array(out)


def particles(law, y: np.ndarray, D: np.ndarray, new: np.ndarray, k: K.Kernel) -> tuple:
    """(mu [M, rows], squared scale [M, rows], nu) of the forecast of the rows `new` from the rows D (module text).  y [1200]: the stream's responses by row."""
    f = law.at(new)
    if not len(D):
        return f, np.full(f.shape, 2 * K.SCALE * (1 + k.rho) / (2 * K.SHAPE)), 2 * K.SHAPE
    L = cholesky(K.c(law.x[D], law.x[D], k) + k.rho * np.eye(len(D)), lower=True)
    half = solve_triangular(L, K.c(law.x[D], law.x[new], k), lower=True)                # a' r = half' (L^-1 r)
    r = solve_triangular(L, (y[D] - law.at(D)).T, lower=True)
    u, b, nu = 1 + k.rho - (half ** 2).sum(0), K.SCALE + 0.5 * (r ** 2).sum(0), 2 * K.SHAPE + len(D)
    return f + r.T @ half, 2 * np.outer(b, u) / nu, nu


def forecast(law, y: np.ndarray, D: np.ndarray, new: np.ndarray, k: K.Kernel = K.MODE0) -> np.ndarray:
    """[3, rows]: point forecast, lower and upper end of the central 90 % interval, standardised."""
    mu, s2, nu = particles(law, y, D, new, k)
    return np.vstack([law.w @ mu, ends(law, mu, np.sqrt(s2), nu, THIN if len(D) else None)])


# ------------------------------------------------------------------------------------------------------------ the memory
class Labels:
    """The labels of the closed segments, in their order, and the rows that a label stands for."""

    def __init__(self):
        self.of: List[int] = []

    def rows(self, top: Optional[int], closed: List[np.ndarray]) -> np.ndarray:
        return NONE if top is None else np.concatenate([r for r, label in zip(closed, self.of) if label == self.of[top]])

    def close(self, top: Optional[int], accepted: bool) -> None:
        self.of.append(self.of[top] if accepted and top is not None else max(self.of, default=-1) + 1)


def candidate(selection, segment_of: np.ndarray) -> Optional[int]:
    """The closed segment with the largest summed weight of its retained entrances (module text)."""
    if selection is None:
        return None
    total: Dict[int, float] = {}
    for a, w in zip(*selection):
        total[int(segment_of[int(a)])] = total.get(int(segment_of[int(a)]), 0.0) + float(w)
    return max(total, key=lambda g: (total[g], -g))


def check(law, y: np.ndarray, H: np.ndarray, now: np.ndarray, k: K.Kernel = K.MODE0) -> tuple:
    """(accepted, S_hist, S_sim) of the history H against the segment's rows `now` (module text); law: LOCAL."""
    if not len(H):
        return False, math.nan, math.nan
    e, e_h = y[now] - law.w @ law.at(now), y[H] - law.w @ law.at(H)
    L = cholesky(K.c(law.x[H], law.x[H], k) + k.rho * np.eye(len(H)), lower=True)
    told = solve_triangular(L, K.c(law.x[H], law.x[now], k), lower=True).T @ solve_triangular(L, e_h, lower=True)
    s_hist, s_sim = float(((e - told) ** 2).mean()), float((e ** 2).mean())
    return bool(s_hist < max(FLOOR2, s_sim)), s_hist, s_sim


def unique(D: np.ndarray, new: np.ndarray, copies: bool) -> None:
    """Stops if a row is there twice, or, with `copies`, if a borrowed observation came back as its copy; D: (borrowed, own) rows."""
    borrowed, own = (set(map(int, v)) for v in D)
    near = own | set(map(int, new))
    if len(borrowed) + len(own) != len(D[0]) + len(D[1]) or borrowed & near or own & set(map(int, new)):
        fail("a row is used twice in one forecast")
    if copies and any(a in borrowed and b in near for a, b in (COPIES, COPIES[::-1])):
        fail("a borrowed row is the repeated observation of the segment or of the batch to forecast")


# ------------------------------------------------------------------------------------------------------------ a stream
def in_order(values: dict, late: np.ndarray, failed: dict, name: str) -> None:
    """Every forecast is a number and the ends of its interval are in order (1k and 3k: in the rows `late`).  In an arm of 1-4, S, O, V, W it stops where that is not so; 1k and 3k go into failed."""
    for a, v in values.items():
        on = v[:, late] if a in OWN_KERNEL else v
        if a not in failed and not (np.isfinite(on).all() and (on[1] < on[2]).all()):
            if a not in OWN_KERNEL:
                fail(f"{name}, arm {a}: a forecast is not finite, or the ends of an interval are not in order")
            failed[a] = "a forecast is not finite, or the ends of an interval are not in order"


def run(s, laws, drop: bool = True) -> SimpleNamespace:
    """All arms on a Stream with its theta laws.  drop False: the repeated observation stays among the borrowed rows, as in the pilot (for the comparison with it).

    A stop inside the sensitivity arms 1k and 3k does not lose the stream: the arm is left out (nan everywhere) and failed {arm: reason} says why.  In every other arm it stops the stream.

    values {arm: [3, forecast rows]}, standardised: point, lower, upper, for the rows of the batches 1 .. T - 1 in stream order;   gates: one dict per batch 0 .. T - 1;
    labels {"check", "veto", "own kernel"}: per closed segment (the last one None if 3k has failed);   fit: the first segment's kernel, or None"""
    t0, T, segment_of = time.perf_counter(), len(s.rows), s.seg
    of_segment = [np.concatenate(s.rows[a:a + length]) for a, length in s.segments]
    level, keep = s.truth.level, (lambda H, *near: without_copies(H, *near)) if drop else (lambda H, *near: H)
    by_check, by_veto, by_own, own, fit = Labels(), Labels(), Labels(), None, None
    values, gates, failed = {a: [] for a in ARMS}, [], {}

    def sensitive(arms, what, f, other):
        """f(), a step of the sensitivity arms `arms`; `other` if one of them has failed before or fails here."""
        if any(a in failed for a in arms):
            return other
        try:
            return f()
        except (Exception, SystemExit) as e:
            failed.update({a: f"{what}: {type(e).__name__}: {e}" for a in arms})
            return other
    for t in range(T):
        g, (first, length) = int(s.seg[t]), s.segments[int(s.seg[t])]
        now, new, closed = np.concatenate(s.rows[first:t + 1]), s.rows[t + 1] if t + 1 < T else NONE, of_segment[:g]
        local, borrow, y = laws.local[t], laws.borrow[t], s.y
        top = candidate(laws.selection[t], segment_of)
        if top is not None and top >= g:
            fail(f"{s.unit.name}, batch {t}: the candidate is not a closed segment")

        # what is offered and what is taken
        pool = by_check.rows(top, closed)
        H = keep(pool, now, new)
        ok, s_hist, s_sim = check(local, y, H, now)
        H_veto = keep(by_veto.rows(top, closed), now, new) if laws.used[t] else NONE
        H_own = sensitive(("3k",), f"batch {t}, its candidate rows", lambda: keep(by_own.rows(top, closed), now, new), NONE) if own else NONE
        ok_own = sensitive(("3k",), f"batch {t}, its check", lambda: check(local, y, H_own, now, own)[0], False) if own else False
        same = np.concatenate([NONE, *(r for r, v in zip(closed, level) if v == level[g])])
        others = sorted({v for v in level[:g] if v != level[g]}, key=lambda v: (abs(v - level[g]), v))
        wrong = keep(np.concatenate([r for r, v in zip(closed, level) if v == others[0]]), now, new) if others else NONE
        ok_wrong = check(local, y, wrong, now)[0]

        last = t + 1 == first + length
        if last and g == 0:                              # the first segment has ended: from here on its own kernel is known
            fit = sensitive(tuple(OWN_KERNEL), "the kernel's fit to the first segment", lambda: K.fit_segment(s.x[now], y[now] - local.w @ local.at(now)), None)
            own = K.Kernel(fit["l"], fit["rho"]) if fit else None

        if len(new):
            plan = {"1": (local, NONE, True), "2": (borrow, NONE, True), "3": (local, H if ok else NONE, True), "4": (borrow, H if ok else NONE, True), "S": (local, NONE, False),
                    "O": (borrow, keep(same, now, new), True), "V": (borrow, H_veto, True), "W": (local, wrong if ok_wrong else NONE, True)}
            done: dict = {}
            for a, (law, borrowed, with_own) in plan.items():
                D = (borrowed, now if with_own else NONE)
                unique(D, new, drop)
                key = id(law), np.concatenate(D).tobytes()                                # the same law and rows: the same numbers, computed once
                if key not in done:
                    done[key] = forecast(law, y, np.concatenate(D), new)
                values[a].append(done[key])
            for a, borrowed in (("1k", NONE), ("3k", H_own if ok_own else NONE)):
                def of_own_kernel():
                    unique((borrowed, now), new, drop)
                    return forecast(local, y, np.concatenate([borrowed, now]), new, own)
                nothing = np.full((3, len(new)), np.nan)
                values[a].append(sensitive((a,), f"batch {t}, its forecast", of_own_kernel, nothing) if own else nothing)

        gates.append(dict(n=int(s.n[t]), segment=g, fired=laws.selection[t] is not None, candidate=top, candidate_true=None if top is None else level[top] == level[g],
                          pure=None if top is None else all(level[q] == level[g] for q in range(g) if by_check.of[q] == by_check.of[top]), check=ok, s_hist=s_hist, s_sim=s_sim, veto=bool(laws.used[t]),
                          offered=len(H), dropped=len(pool) - len(H), true_rows=len(same), wrong_offered=bool(len(wrong)), wrong_level=others[0] if others else None, wrong=ok_wrong, own_check=ok_own))
        if last:
            by_check.close(top, ok)
            by_veto.close(top, bool(laws.used[t]))
            by_own.close(top, ok_own)
        local.forget()
        borrow.forget()
    values = {a: np.concatenate(v, 1) for a, v in values.items()}
    begin = s.segments[1][0] if len(s.segments) > 1 else T                                 # the batch from which 1k and 3k exist
    late = np.repeat(np.arange(1, T) >= begin, [len(r) for r in s.rows[1:]])
    in_order(values, late, failed, s.unit.name)
    for a in failed:
        values[a] = np.full_like(values[a], np.nan)
    if "3k" in failed:
        for q in gates:
            q["own_check"] = None
    return SimpleNamespace(values=values, raw={a: to_raw(v) for a, v in values.items()}, gates=gates, labels={"check": by_check.of, "veto": by_veto.of, "own kernel": None if "3k" in failed else by_own.of}, fit=fit, failed=failed,
                           seconds=time.perf_counter() - t0)
