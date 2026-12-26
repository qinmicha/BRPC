"""The paper's code on the streams of v5.31: its own detectors, the noise scale of our filters or a fixed 0.2.

As tools/recall_shared/paper.py, with one difference: a batch is forecast BEFORE anything of its responses is known to the code.  There the noise scale s_t, which is made from Y_t, was put in first.
theta and the mean forecast are the same numbers either way (test_v531 t_paper); the variance of the forecast is not."""
from __future__ import annotations

import contextlib
import io
import time
from typing import NamedTuple, Optional

import numpy as np
import torch

from calib.online_calibrator import OnlineBayesCalibrator
from tools.recall_multi import paper_arms as P

PUBLISHED, MANY = 1024, 16384


class Config(NamedTuple):
    method: str
    particles: int
    hazard: Optional[float] = None                        # None: the published 1 / (200 + rows)
    fixed: Optional[float] = None                         # noise sd; None: s_t of our filters

    @property
    def name(self) -> str:
        return f"{self.method} {self.particles}" + (f" h {self.hazard:.2f}" if self.hazard else "") + (f" noise {self.fixed:.1f}" if self.fixed else "")


CONFIGS = (*(Config(m, n) for m in ("B-BRPC-F", "C-BRPC-F", "BRPC-F") for n in (PUBLISHED, MANY)), Config("B-BRPC-F", MANY, 0.02), Config("B-BRPC-F", MANY, 0.05),
           Config("B-BRPC-E", MANY), Config("C-BRPC-E", MANY), Config("BRPC-E", MANY))
BY_NAME = {c.name: c for c in CONFIGS}
BREAKS = (FloatingPointError, np.linalg.LinAlgError, RuntimeError, ValueError)     # what the code, or the check of its numbers, ends with when it breaks down


def start(st, c: Config, noise: np.ndarray):
    sim, lo, hi = P.Simulator(st.fam.ysim, st.d), st.fam.lo, st.fam.hi
    with contextlib.redirect_stdout(io.StringIO()):      # the constructor prints its mode
        return OnlineBayesCalibrator(P.settings(c.method, P.Config(noise=noise[:1], particles=c.particles, hazard=c.hazard, forecast=True)), sim, P.box_prior(lo, hi))


def step(st, calib, noise: np.ndarray, t: int) -> dict:
    """Batch t: its forecast, then the noise scale and the batch itself."""
    x, y = torch.tensor(st.X[t]), torch.tensor(st.Y[t])
    nothing = np.full(len(y), np.nan)
    pred = calib.predict_batch(x) if t else None
    P.set_noise(calib, float(noise[t]))
    word = P.event(calib.step_batch(x, y))
    s = P.state(calib, st.fam.lo, st.fam.hi)
    r = dict(theta=s["theta"], support=s["support"], restart=word, forecast_mean=nothing if pred is None else pred["mu"].numpy().copy(), forecast_var=nothing if pred is None else pred["var"].numpy().copy())
    if not (np.isfinite(r["theta"]).all() and (pred is None or np.isfinite(r["forecast_mean"]).all())):
        raise FloatingPointError("an estimate is not finite")
    return r


def carried(st, c: Config, seed: int, noise: np.ndarray, rows: list) -> list:
    """The batches from the breakdown in batch len(rows) on: theta stays the last valid one (the middle of the box if there is none), and the code as it stood after the batch before, run again with
    the same random numbers, forecasts every later batch without learning from any.  Where that gives no number either: the simulator at that theta."""
    t0, calib = len(rows), None
    theta = rows[-1]["theta"] if rows else 0.5 * (st.fam.lo + st.fam.hi) * np.ones(st.d)
    if t0:
        torch.manual_seed(int(seed))
        calib = start(st, c, noise)
        for t in range(t0):
            step(st, calib, noise, t)
    out = []
    for t in range(t0, len(st.X)):
        f, v = st.fam.ysim(st.X[t], theta)[0], np.full(st.Y.shape[1], np.nan)
        try:
            pred = calib.predict_batch(torch.tensor(st.X[t])) if calib else None
            if pred is not None and np.isfinite(pred["mu"].numpy()).all():
                f, v = pred["mu"].numpy().copy(), pred["var"].numpy().copy()
        except BREAKS:
            pass
        out.append(dict(theta=theta, support=rows[-1]["support"] if rows else 0, restart="none", forecast_mean=f if t else np.full(len(f), np.nan), forecast_var=v))
    return out


def run(st, c: Config, seed: int) -> dict:
    """theta [batches, d] as the code reports it, after the batch; forecast_mean, forecast_var [batches, rows], before it, nan in batch 0; restarts; support; seconds; broke: None, or the batch in
    which the code broke down and its words: from there on everything is `carried`."""
    noise, rows, broke = np.full(len(st.X), c.fixed) if c.fixed else np.sqrt(np.asarray(st.s2, float)), [], None
    began = time.process_time()
    with torch.random.fork_rng(devices=[]):
        torch.manual_seed(int(seed))
        try:
            calib = start(st, c, noise)
            for t in range(len(st.X)):
                rows.append(step(st, calib, noise, t))
        except BREAKS as e:
            broke = (len(rows), f"{type(e).__name__}: {e}"[:300])
        if broke:
            rows += carried(st, c, seed, noise, rows)
    out = {k: np.array([r[k] for r in rows]) for k in rows[0]}
    return dict(theta=out["theta"], forecast_mean=out["forecast_mean"], forecast_var=out["forecast_var"], restarts=int(np.isin(out["restart"], P.THETA_RESTARTS).sum()), support=int(out["support"].max()),
                broke=broke, seconds=time.process_time() - began)
