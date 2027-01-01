"""Entrance recall, the proposed method, and the arms that share its estimator, all by the early studies' own code (calib/run_recall_multiregime.py: heads_v41a, heads_v4o; calib/recall/driver.py: run_pass), which is not
changed.  A pass runs the local learner, BRPC with 1024 particles and the noise sd 0.2, and the arms beside it on the same change points:

    BRPC           the local learner itself, restarted at a change, without a memory: the original method
    Flat           the fused estimator at every batch, uniform prior, nothing from history                           (:tfploc)
    Flat, delta    as Entrance, but the prior of theta is uniform: the discrepancy alone is borrowed                 (:tfpflat)
    Pooled         as Entrance, but the prior is made of ALL entrances with equal weights, no distance is read       (:tfp:hallA)
    Entrance       distance of the mean curves over n batches, softmax over the entrances within eps, smoothed theta and the discrepancy from them, then the learner's own updates       (:tfp)
    Oracle         as Entrance, but the entrances are those nearest in the true theta and the true discrepancy, as many and with the same weights; it recalls only where Entrance does    (:tfp:oth:odl)

Form: `hard`, the recalled learner replaces the local one; `mixed` (:M1), a mixture of the two whose weights follow their forecasts.  Sources of change points: `given`, the true ones; `BOCPD` and `CUSUM`, the detectors of the
local learner."""
from __future__ import annotations

import contextlib
import functools
import io
import json
import time
from dataclasses import replace
from pathlib import Path
from typing import NamedTuple, Sequence

import numpy as np

from calib.recall import driver, fastfit
from calib.recall.fingerprint import fingerprints, pair_sqdist
from calib.run_recall_multiregime import PS_LOCAL, _sr_name, heads_v4o, heads_v41a

TUNED, SIGMA = "figs/recall/s02/v4/tuned_v4.json", 0.2
SOURCES = {"given": "oracle", "BOCPD": "bocpd", "CUSUM": "wcusum"}
HEADS = {"Flat": ":tfploc", "Flat, delta": ":e0.45:tfpflat", "Pooled": ":e0.45:tfp:hallA", "Entrance": ":e0.45:tfp", "Oracle": ":e0.45:tfp:oth:odl"}
FORMS = {"hard": "", "mixed": ":M1"}


class Setting(NamedTuple):
    """What may be chosen: eps, beta and the window's length m.  The defaults are the early studies'."""
    eps: float = 0.45
    beta: float = 1.0
    m: int = 6

    @property
    def name(self) -> str:
        return f"eps {self.eps:g}, beta {self.beta:g}, m {self.m}"


@functools.lru_cache(1)
def tuned() -> dict:
    return json.loads((Path(__file__).resolve().parents[2] / TUNED).read_text())


@functools.lru_cache(8)
def specs(source: str) -> dict:
    """{suffix of a head: the early studies' HeadSpec}"""
    local, base = PS_LOCAL[SOURCES[source]], _sr_name(SOURCES[source])
    known = {h.name[len(base):]: h for h in (*heads_v4o("p4oS6", base, tuned(), local), *heads_v41a("p41aS6", base, tuned(), local))}
    return {k: known[k] for h in HEADS.values() for f in FORMS.values() for k in [h + f]}


def chosen(source: str, arm: str, form: str, a: Setting) -> driver.HeadSpec:
    return replace(specs(source)[HEADS[arm] + FORMS[form]], name=f"{arm}|{form}|{a.name}", eps=a.eps, beta=a.beta, m=a.m)


def run(mr, batches: int, source: str, wanted: Sequence[tuple], seed: int) -> dict:
    """wanted [(arm, form, Setting)].  {runs {"BRPC" or the head's name: {theta [batches], se [batches - 1], of the forecasts of batches 1 ..}}, restarts, seconds of the pass, by: seconds of every head}.
    The pass runs one batch more: its row of batch t + 1 has the estimate after batch t."""
    local = PS_LOCAL[SOURCES[source]]
    heads = [driver.HeadSpec("off", disabled=True), *(chosen(source, *w) for w in wanted)]
    began = time.process_time()
    fastfit.install()                                     # as their runner does
    try:
        with contextlib.redirect_stdout(io.StringIO()):
            rows, found, _, meta = driver.run_pass(mr, driver.PassConfig(local_method=local, sigma_eps=SIGMA, tau_source=SOURCES[source], max_batches=batches + 1), heads, seed=seed)
    finally:
        fastfit.uninstall()
    out, by = {}, {}
    for r in rows:
        by.setdefault(r["method"], []).append(r)
    for k, v in by.items():
        if [r["t"] for r in v] != [*range(1, batches + 1)]:
            raise RuntimeError(f"{k} has not a row for every batch")
        if k != "off":
            out["BRPC" if k == local else k] = dict(theta=[float(r["theta_filt"]) for r in v], se=[float(r["rmse_y"]) ** 2 for r in v[:-1]])
    return dict(runs=out, restarts=[int(v) for v in meta["detected_taus"] if v < batches], seconds=time.process_time() - began, by={k: float(sum(v)) for k, v in meta.get("timing_heads", {}).items()})


def matches(mr, batches: int, restarts: Sequence[int], a: Setting) -> list:
    """Every search of every segment that had entrances to look at, in order, at n = 1 .. m batches after the restart: dict(tau, n, looked: how many entrances, near: how many within eps, kept: the entrances, weights, distances:
    of the mean curves, as the method sees them).  The driver's own functions, asked again, since its rows do not name the entrances."""
    mu, tr = fingerprints(mr.batches[:batches]), driver.Tracker(mr)
    spec = driver.HeadSpec("Entrance", eps=a.eps, beta=a.beta, m=a.m)
    out, starts = [], [0, *restarts]
    for s, e in zip(starts, [*starts[1:], batches]):
        tr.tau = s
        for n in range(1, min(a.m, e - s) + 1):
            ents = tr.entrances(a.m, s, 0, n)
            if len(ents):
                r = np.arange(n)
                away = pair_sqdist(mu, (ents[:, None] + r).reshape(-1), np.repeat((s + r)[None], len(ents), 0).reshape(-1)).reshape(len(ents), n).mean(1)
                near = away <= a.eps ** 2
                keep, w = driver.select_q(spec, -a.beta * n * away, near)[1:] if near.any() else (np.zeros(0, int), np.zeros(0))
                out.append(dict(tau=int(s), n=int(n), looked=len(ents), near=int(near.sum()), kept=ents[near][keep].tolist(), weights=w.round(6).tolist(), distances=np.sqrt(away[near][keep]).round(5).tolist()))
        tr.completed.append((s, e - 1))
    return out
