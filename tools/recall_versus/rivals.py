"""The paper's code on the streams of v5.37: its own detectors, several noise laws, theta alone (docs/notes/v537_spec.md, The rival).  tools/recall_several/rivals.py is v5.31's version.

NOISE, the one number sigma that weighs its particles in batch t:
    rule      sqrt(s_t^2) of our noise rule, made from batch t itself (v5.31's rival)
    running   the law `running` of v5.36 (tools/recall_noise/filters.py: Running) fed by the rival's own particles: s_t^2 = max(0.04, (2 x 0.04 + sum over s < t of E_s) / (2 + rows before t)), E_s = the mean
              of SSE_s over its particles and experts after batch s
    a number  fixed: 0.2 is the true noise sd; larger ones make room for the simulator's error
The noise is set before the batch; no forecast is made, which changes no estimate."""
from __future__ import annotations

import contextlib
import io
import time
from typing import NamedTuple, Optional, Union

import numpy as np
import torch

from calib.online_calibrator import OnlineBayesCalibrator
from tools.recall_multi import paper_arms as P
from tools.recall_several.streams import NOISE

PUBLISHED, MANY, LARGE = 1024, 16384, 65536           # particles; LARGE: of the chosen configurations, beside our large runs
BEST = 3                                                  # configurations per cell and score that get a second repetition in the choice
START = 2.0                                               # rows that the start value of `running` is worth


class Config(NamedTuple):
    method: str
    particles: int = MANY
    hazard: Optional[float] = None                        # None: the published 1 / (200 + rows)
    noise: Union[str, float] = "running"

    @property
    def name(self) -> str:
        return f"{self.method} {self.particles}" + (f" h {self.hazard:.2f}" if self.hazard else "") + f" noise {self.noise}"


# the hazards and noises of the grid; hazard and noise are fully crossed.  B- and C- as published come with the noise rule, as v5.31 had them.  Left out after development: no detector, -E, B- 16384 with the published hazard or 0.02
HAZARDS, NOISES = (0.05, 0.1, 0.2, 0.4), ("rule", "running", 0.35, 0.5, 0.7)
CONFIGS = (Config("B-BRPC-F", PUBLISHED, None, "rule"), *(Config("B-BRPC-F", MANY, h, q) for h in HAZARDS for q in NOISES), *(Config("C-BRPC-F", n, None, q) for n in (PUBLISHED, MANY) for q in (*NOISES, 1.0)))
BY_NAME = {c.name: c for c in CONFIGS}


class Broken(Exception):
    """The paper's code has broken down numerically."""


WORDS = ("probability tensor contains either", "to satisfy the constraint", "non-finite refresh score")      # torch's and the code's own words for numbers that are none


def numerical(e: Exception) -> bool:
    """Is this error, out of a step of the paper's code, a numerical failure of its own?  A matrix that cannot be factorised, a number that is none.  Everything else (memory, shapes, our wrapper) is not, and stops the job."""
    return isinstance(e, (np.linalg.LinAlgError, torch.linalg.LinAlgError, FloatingPointError)) or (type(e) in (RuntimeError, ValueError) and any(w in str(e) for w in WORDS))


def step(calib, st, t: int) -> tuple:
    """(theta, mass, the word of its detector) after batch t; Broken where the code gives no numbers."""
    x, y = torch.tensor(st.X[t]), torch.tensor(st.Y[t])
    try:
        rec = calib.step_batch(x, y)
    except Exception as e:
        if numerical(e):
            raise Broken(f"{type(e).__name__}: {e}"[:300]) from e
        raise
    logs = np.array([e.log_mass for e in calib.bocpd.experts], float)
    if not np.isfinite(np.exp(logs)).all() or not np.exp(logs).sum() > 0:
        raise Broken("the experts have no mass")
    s = P.state(calib, st.fam.lo, st.fam.hi)
    if not np.isfinite(s["theta"]).all():
        raise Broken("an estimate is not finite")
    return s["theta"], s["mass"], P.event(rec)


def left(st, calib, t: int) -> float:
    """The mean SSE of batch t over the particles of all experts, by their weights."""
    total = mass = 0.0
    top = max(e.log_mass for e in calib.bocpd.experts)
    for e in calib.bocpd.experts:
        th, lw = e.pf.particles.theta.numpy(), e.pf.particles.logw.numpy()
        w = np.exp(lw - lw.max())
        r = st.Y[t].astype(np.float32)[None] - st.fam.ysim32(st.X[t], th)
        m = np.exp(e.log_mass - top)
        total, mass = total + m * float((r * r).astype(float).sum(1) @ w / w.sum()), mass + m
    return total / mass


def run(st, c: Config, seed: int) -> dict:
    """theta [batches, d], after the batch, as the code reports it: the sum of the experts' means by their masses; mass [batches], the total mass, which is below 1 when an expert has just been dropped:
    theta / mass is the mean of the posterior; noise [batches], the sigmas; restarts; seconds; broke: None, or the batch in which the code broke down numerically and its words: from there on theta stays
    the last valid one (the middle of the box if there is none).  Any other failure stops the job."""
    T, rows, broke, total, n = len(st.X), [], None, START * NOISE ** 2, START
    began = time.process_time()
    with torch.random.fork_rng(devices=[]):
        torch.manual_seed(int(seed))
        for t in range(T):
            sd = float(np.sqrt(st.s2[t])) if c.noise == "rule" else float(np.sqrt(max(total / n, NOISE ** 2))) if c.noise == "running" else float(c.noise)
            if not t:
                with contextlib.redirect_stdout(io.StringIO()):      # the constructor prints its mode
                    calib = OnlineBayesCalibrator(P.settings(c.method, P.Config(noise=[sd], particles=c.particles, hazard=c.hazard)), P.Simulator(st.fam.ysim, st.d), P.box_prior(st.fam.lo, st.fam.hi))
            P.set_noise(calib, sd)
            try:
                theta, mass, word = step(calib, st, t)
                if c.noise == "running":
                    total, n = total + left(st, calib, t), n + st.X.shape[1]
                    if not np.isfinite(total):
                        raise Broken("the running variance is not finite")
            except Broken as e:
                broke = (t, str(e))
                break
            rows.append((theta, mass, sd, word))
    last = rows[-1][:3] if rows else (0.5 * (st.fam.lo + st.fam.hi) * np.ones(st.d), 1.0, NOISE)
    rows += [(*last, "none")] * (T - len(rows))
    return dict(theta=np.array([r[0] for r in rows]), mass=np.array([r[1] for r in rows]), noise=np.array([r[2] for r in rows]), restarts=int(np.isin([r[3] for r in rows], P.THETA_RESTARTS).sum()),
                broke=broke, seconds=time.process_time() - began)
