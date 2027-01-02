"""Entrance of v5.52 with parts of it switched, by its own pass (tools/recall_matched/entrance.py: run).  A switch is a letter:

    v   the residual variance of a batch is TOLD: noise plus the mean square of the simulator's error at the true theta.  The method takes max(0.04, least SSE over theta / rows), batch by batch
    m   no motion of theta to speak of: sd 0.002 a batch in the place of 0.05 (0 would leave the filter without new places)
    r   no reset: the 2 % a batch of fresh particles, and the same term in the smoother
    f   no flat part in the prior that a match gives: 2 % uniform
    t   the TRUE theta of an entrance's batch is lent in the place of the smoothed estimate; which entrances, and their weights, stay
v, m, r act in two places, where history is stored (the smoother at a segment's end) and where the present segment is filtered; `store` and `now` name the letters of each.

How: the letters of a head are a number k that is added to its motion as k 1e-12, so that all heads have the seeds of v5.52's Entrance; during a pass the class of the filter is `Switched`, which reads k and is the finished
class but for the letters.  Without letters it is the finished class, and the run is v5.52's to the last bit (test_v555.py).  Every variant runs in both forms, `hard` (the recalled learner alone) and `mixed` (with BRPC, v5.52's)."""
from __future__ import annotations

import contextlib
from dataclasses import replace
from typing import NamedTuple, Sequence

import numpy as np

from calib.recall import driver, theta_fuse, theta_fuse_pf
from calib.recall import multiregime as MR
from tools.recall_fast.filters import own
from tools.recall_matched import arms as A52
from tools.recall_matched import entrance as E

from . import fail

STILL, UNIT = 0.002, 1e-12


class Switch(NamedTuple):
    store: str = ""                                       # of v, m, r
    now: str = ""
    f: bool = False
    t: bool = False

    @property
    def name(self) -> str:
        same = self.store == self.now
        return "".join(((self.now if same else f"[store {self.store or '-'}, now {self.now or '-'}]"), "f" * self.f, "t" * self.t)) or "-"


def switch(letters: str) -> Switch:
    if set(letters) - set("vmrft"):
        fail(f"no switches {letters!r}")
    both = "".join(c for c in "vmr" if c in letters)
    return Switch(both, both, "f" in letters, "t" in letters)


def told_variance(mr) -> np.ndarray:
    """[batches], noise variance + mean over the inputs of (truth - simulator at the true theta)^2"""
    th = np.array([b["th"] for b in mr.batches])[:, None]
    return E.SIGMA ** 2 + ((mr.f_grid - np.sin(5.0 * th * MR.GRID) - 5.0 * MR.GRID) ** 2).mean(1)


class NoGrid:
    """In the place of the grid filter that only serves the particle heads' diagnostics."""
    def __init__(self, *a, **k):
        self.smo = {}
    add_batch = close_segment = posterior = advance = lambda self, *a, **k: None


def switched(mr, table: Sequence[Switch], made: dict):
    """The filter's class for one pass.  made: {number: the filter}, each with `lent`: of every search (batch, weighted |error| of the thetas lent, each against its own batch's truth, |weighted mean lent - the present theta|)"""
    var, truth = told_variance(mr), np.array([b["th"] for b in mr.batches])

    class Switched(theta_fuse_pf.ParticleThetaFuser):
        def __init__(self, sigma_eps, q, **k):
            base = round(q, 6)
            at = int(round((q - base) / UNIT))
            super().__init__(sigma_eps, q=base, **k)
            self.how, self.usual, self.lent = table[at], (self.q, self.h), []
            made[at] = self
            self.turn(self.how.now)

        def turn(self, letters: str) -> None:
            self.told = "v" in letters
            self.q, self.h = STILL if "m" in letters else self.usual[0], 0.0 if "r" in letters else self.usual[1]

        def loglik(self, t, th):
            d = self.data[t]
            if not self.told or d is None:
                return super().loglik(t, th)
            self.data[t] = (d[0], d[1], float(var[t]))
            try:
                return super().loglik(t, th)
            finally:
                self.data[t] = d

        def close_segment(self, s, e):
            self.turn(self.how.store)
            try:
                super().close_segment(s, e)
            finally:
                self.turn(self.how.now)

        def prior_sample(self, ents, qs, w_flat, flat_only, M, rng):
            own_smo = self.smo
            if self.how.t:
                self.smo = {int(a): (truth[[int(a)]], np.ones(1)) for a in ents}
            try:
                if not flat_only:
                    each, w = np.array([self.smo[int(a)][0] @ self.smo[int(a)][1] for a in ents]), np.asarray(qs, float)
                    self.next = (float(w @ np.abs(each - truth[np.asarray(ents, int)]) / w.sum()), float(w @ each / w.sum()))
                return super().prior_sample(ents, qs, 0.0 if self.how.f else w_flat, flat_only, M, rng)
            finally:
                self.smo = own_smo

        def filter_from(self, th0, tau, t, rng):
            self.lent.append((int(t), self.next[0], abs(self.next[1] - float(truth[t]))))
            return super().filter_from(th0, tau, t, rng)
    return Switched


def restarted(mr, restarts: Sequence[int]):
    """The stream as the early studies' code reads it under told changes, with these changes in the place of the true ones.  What it holds of the truth is of use only to their diagnostics."""
    starts = [0, *restarts]
    ends, segments, batches = [*starts[1:], len(mr.batches)], [], []
    for k, (a, b) in enumerate(zip(starts, ends)):
        true = mr.segments[mr.batches[a]["seg"]]
        segments.append(dict(true, tau=a, len=b - a))
        batches += [dict(v, seg=k, n_in_seg=j + 1) for j, v in enumerate(mr.batches[a:b])]
    return replace(mr, segments=segments, batches=batches)


def run(st, source: str, wanted: Sequence[Switch], restarts: Sequence[int] = None, own_seeds: bool = True) -> dict:
    """{BRPC: run, runs {name: {hard, mixed: {theta, se}}}, restarts, stored {store letters: errors}, lent {name: [..]}, seconds}.  source: A52.DETECTED (the local learner's detector), or A52.GIVEN with `restarts`.
    own_seeds: with restarts handed in the particles keep the seeds of the detector's pass; v5.52's `given` had others"""
    wanted = list(wanted)
    if len({*wanted}) != len(wanted):
        fail("a variant twice")
    mr = st.info["mr"] if restarts is None else restarted(st.info["mr"], restarts)
    where, made, n = A52.DETECTOR if source == A52.DETECTED else A52.GIVEN, {}, len(st.X)

    def chosen(source, arm, form, a, k=0):
        h = E.chosen(source, arm, form, a)
        return replace(h, name=f"{k}|{form}", tf_q=h.tf_q + k * UNIT)
    finished, number = (theta_fuse_pf.ParticleThetaFuser, theta_fuse.ThetaFuser), theta_fuse_pf.stream_id
    detector = E.SOURCES[A52.DETECTOR]
    if own_seeds:
        theta_fuse_pf.stream_id = lambda s, pc: number(s, replace(pc, local_method=E.PS_LOCAL[detector], tau_source=detector))
    theta_fuse_pf.ParticleThetaFuser, theta_fuse.ThetaFuser = switched(mr, wanted, made), NoGrid
    try:
        r = own(E.run, chosen=chosen)(mr, n, where, [(A52.MAIN, f, A52.SETTING, k) for k in range(len(wanted)) for f in ("hard", "mixed")], st.seed)
    finally:
        (theta_fuse_pf.ParticleThetaFuser, theta_fuse.ThetaFuser), theta_fuse_pf.stream_id = finished, number
    truth, ends = np.array([b["th"] for b in mr.batches]), [t - 1 for t in r["restarts"]]
    stored = {}
    for k, w in enumerate(wanted):
        smo = made[k].smo
        if w.store not in stored and smo:
            e = {b: float(p @ q - truth[b]) for b, (p, q) in smo.items() if b < n}
            v, last = np.array([*e.values()]), np.array([e[t] for t in ends if t in e])
            stored[w.store] = dict(mae=float(np.abs(v).mean()), mse=float((v * v).mean()), far=float((np.abs(v) > 0.3).mean()), end_mae=float(np.abs(last).mean()), end_mse=float((last * last).mean()), end_far=float((np.abs(last) > 0.3).mean()))
    return dict(BRPC=r["runs"][A52.BRPC], runs={w.name: {f: r["runs"][f"{k}|{f}"] for f in ("hard", "mixed")} for k, w in enumerate(wanted)}, restarts=r["restarts"], stored=stored, lent={w.name: made[k].lent for k, w in enumerate(wanted)}, seconds=r["seconds"])
