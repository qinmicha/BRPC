"""The paper's own methods on synthetic streams with several calibration parameters: the comparison arms P of v5.24 (docs/notes/v524_spec.md).

    from tools.recall_multi import paper_arms as P
    r = P.run("C-BRPC-F", P.Config(), stream, seed)          # published settings
    r = P.run("C-BRPC-F", P.Config(noise=s), stream, seed)   # s [batches]: the noise sd of every batch, from the caller's rule
    r = P.run("B-BRPC-F", P.Config(hazard=0.02), stream, seed)

Everything statistical is the paper's code (OnlineBayesCalibrator with the settings of calib/run_synthetic_highdim_projected_diag.py, its runner for
several parameters); no file of calib/ is changed.  This module supplies the stream, the prior, the seed, the noise of every batch and the given
boundaries, and reads the state after every batch.  test_paper_arms.py reproduces the runner itself number for number.

METHODS.  B-: restarted BOCPD, C-: window-limited CUSUM, no prefix: no detector.  -E: expanding support, -F: fixed support, -RRA: Gaussian process
refitted to all rows since the last restart.  "BRPC-E true", "BRPC-F true": no detector and a real restart at every batch the stream flags: new
particles from the prior, no discrepancy and an empty score history before that batch is processed, which is what an alarm of C- does.
They are NOT an upper bound for the detectors: the batch after a restart leaves hardly more than one of the prior's particles with weight, the cloud
then stays near it, and a detector that restarts again within a regime gets a new draw (Amendment 1 of the specification has the numbers).
The particles' weights never use the discrepancy.  Without a detector it therefore changes no estimate: BRPC-E and BRPC-F give the same theta for
the same seed, and so do the two arms with true boundaries.

STREAM, a mapping: X [batches][rows, dx], Y [batches][rows], f(X, TH) -> [M, rows] for TH [M, d] (AddSinFamily.ysim), box = (lo [d], hi [d]) and,
for the arms with true boundaries, change [batches]: True at the first batch of a new regime (the entry of batch 0 has no effect).

PUBLISHED SETTINGS (Config()).  Appendix F.10 of the paper: 1,024 particles, 128 support points, lambda_delta 1; the runner's own defaults are 32
and 2.  Appendix E.4: noise sd 0.05 inside the model, although the synthetic data have 0.2; hazard 1 / (200 + r); margin 1, cooldown 10; CUSUM window
4, threshold, drift and floor 0.25, 3 warm-up batches; at most 5 experts.  With several parameters the paper reports BRPC-F and C-BRPC-F only (F.10);
the B-, -E and -RRA arms carry its one-parameter settings over.  Config(noise=s, particles=8192) is configuration 3 of Amendment 1 (equal cost).

WHERE THE RUNNER IS NOT THE PAPER (kept as it is, with switches where the runner has them)
  constants  random walk 0.08, kernel lengthscale 0.75 and variance 0.10 before the fit on the first batch.  E.4 has 0.1 "in the main synthetic runs"
             and 1.0 and 0.01 "unless otherwise stated", and F.10 states nothing else.  The random walk is not bounded by the box.
  support    the 128 points are taken from the rows an expert has when its discrepancy is built, normally its first batch: 20 rows, 20 points.
             Only a refresh (below) can bring more.  `support` has the number in use.
  margin     a restart needs more than 1 + 1 = 2 times the anchor's mass; Eqs. 20 and 31 with the default of 1 ask for more than the anchor's.
  cooldown   10 is compared with a count of rows, not of batches: with 10 rows or more per batch it never binds.
  hazard     r counts rows, the hazard is applied once per batch.
  new expert its mass is the hazard times the OLD experts' predictive likelihoods, not its own (Eqs. 19 and 30).
  evidence   the predictive likelihood of a batch treats its rows as independent (Eq. 80 has the full covariance); the score of C- is
             log(1 + max(-log p, 0)) of the whole batch, not divided by its rows (Eq. 22).
  particles  they move only after a resampling, which happens below half of the effective size, and after the weighting (Algorithm 1 moves first).
  partial_restart, refresh   steps of the B- arms that the paper does not describe.  They are ON here, as in this runner; the paper's one-parameter
             suite switches both OFF (calib/run_synthetic_cpd_suite.py:202, hybrid_partial_restart, and :204, use_cusum).  A restart may renew the
             discrepancy alone ("delta_only"), and the discrepancy is rebuilt when the posterior mean has moved far enough ("cusum_refresh": from
             all rows of the expert, RRA from its last 20, the older ones being dropped for good).  A refresh gives all those rows the noise of
             the CURRENT batch, not that of the batches they came in (RRA fits its own); this matters only when `noise` varies.
  mean       theta is the sum of the experts' means times their masses.  A dropped expert's mass is not given to the others until the next batch, so
             the sum is too small by that share: theta is the runner's number, theta_norm = theta / mass the mean of the posterior.
  seed       the runner's seed never reaches the particles (torch's global generator).  Here `seed` sets that generator, and the caller's state is
             put back afterwards.

RESULT, arrays over the batches; every state is read AFTER the batch has been assimilated.
  theta, var [batches, d]   posterior mean and variances as the runner reports them; theta_norm (above); mass, the experts' total mass.  With
                            several experts var is not quite the mixture's variance: the runner centres each expert at the mean summed so far
  restart                   what happened in the batch, in the code's words: none, full (B-), wcusum (C-), given (true boundaries), delta_only,
                            cusum_refresh.  The runner counts every word but "none" as a restart.
  restarted                 True for full, wcusum and given: the particles were drawn from the prior again and then met this batch
  outside                   posterior mass outside the box
  experts, support          number of experts; support points (rows for RRA) of the discrepancy of the heaviest expert
  noise, noise_delta        noise sd the batch was processed with; the one kept inside that discrepancy (nan: it fits its own, or there is none)
  cpu                       processor seconds
  evals, points             simulator work as the code asks for it, repeated requests included: parameter vectors, and parameter vectors x rows
  forecast_mean, _var       only with Config(forecast=True): the runner's forecast of the batch before it is assimilated (nan for batch 0).  It
                            changes no estimate and is there for the comparison with the runner."""
from __future__ import annotations

import contextlib
import io
import math
import time
from dataclasses import dataclass
from typing import Callable, Mapping, Optional, Sequence, Union

import numpy as np
import torch

from calib import run_synthetic_highdim_projected_diag as R
from calib.emulator import Emulator
from calib.online_calibrator import OnlineBayesCalibrator

# {name: (the runner's method, true boundaries)}
METHODS = {**{m: (m, False) for m in ("B-BRPC-E", "C-BRPC-E", "B-BRPC-RRA", "BRPC-E", "BRPC-F", "B-BRPC-F", "C-BRPC-F")},
           "BRPC-E true": ("BRPC-E", True), "BRPC-F true": ("BRPC-F", True)}
THETA_RESTARTS = ("full", "wcusum", "given")
OTHER_EVENTS = ("none", "delta_only", "cusum_refresh")


@dataclass(frozen=True)
class Config:
    """The published settings (module text)."""
    particles: int = 1024
    support: int = 128
    lambda_delta: float = 1.0
    noise: Union[float, Sequence[float]] = 0.05              # sd: one number, or one per batch
    hazard: Optional[float] = None                           # per batch, whatever the run length; None: 1 / (200 + rows since the start)
    partial_restart: bool = True
    refresh: bool = True
    forecast: bool = False


class Simulator(Emulator):
    """The stream's simulator for the paper's code: one vectorised call for all particles instead of one call per particle; counts the work."""

    def __init__(self, f: Callable, d: int):
        self.f, self.d, self.evals, self.points = f, int(d), 0, 0

    def predict(self, x: torch.Tensor, theta: torch.Tensor):
        x = x[None, :] if x.dim() == 1 else x
        X, TH = x.detach().numpy(), theta.detach().numpy()
        out = np.asarray(self.f(X, TH), float)
        if out.shape != (len(TH), len(X)):
            raise ValueError(f"the simulator gave {out.shape} for {len(TH)} parameter vectors and {len(X)} rows")
        self.evals += len(TH)
        self.points += out.size
        eta = torch.from_numpy(np.ascontiguousarray(out.T))
        return eta, torch.zeros_like(eta)


def settings(method: str, config: Config):
    """The runner's configuration object of a method."""
    m = R.method_specs()[METHODS[method][0]]
    first = float(np.asarray(config.noise, float).reshape(-1)[0])
    cfg = R.make_bocpd_cfg(R.HighDimDiagSpec(noise_sd=first), num_particles=config.particles, delta_bpc_lambda=config.lambda_delta,
                           num_support=config.support, delta_mode=str(m["delta_mode"]), controller=str(m["controller"]))
    cfg.bocpd.hybrid_partial_restart = bool(config.partial_restart)
    cfg.bocpd.use_cusum = bool(config.refresh)
    if config.hazard is not None:
        cfg.bocpd.hazard_type, cfg.bocpd.hazard_lambda = "constant", 1.0 / float(config.hazard)
    return cfg


def box_prior(lo, hi) -> Callable[[int], torch.Tensor]:
    lo, hi = (torch.tensor(np.asarray(v, float).reshape(-1)) for v in (lo, hi))
    return lambda n: lo + (hi - lo) * torch.rand(n, len(lo), dtype=torch.float64)


def set_noise(calib, sd: float) -> None:
    """The noise of the coming batch, also in the copies that the experts' discrepancies keep from the batch they were born in."""
    calib.cfg.model.sigma_eps = float(sd)
    for e in calib.bocpd.experts:
        if getattr(e.delta_state, "obs_noise_var", None) is not None:
            e.delta_state.obs_noise_var = calib.bocpd._delta_bpc_obs_noise_var(calib.cfg.model)


def restart(calib, dx: int) -> None:
    """What an alarm of the single-segment controller does (calib/single_segment_controller.py, update_batch)."""
    b, cfg = calib.bocpd, calib.cfg
    b.restart_start_time = int(b.t)
    b.experts = [b._spawn_new_expert(cfg.model, cfg.pf, calib.prior_sampler, dx, log_mass=0.0)]
    b._reset_detector_state()


def state(calib, lo: np.ndarray, hi: np.ndarray) -> dict:
    """The posterior the calibrator holds now.  Only the runner's own aggregation touches the particles."""
    mean, cov = calib._aggregate_particles()
    out, masses = 0.0, [math.exp(e.log_mass) for e in calib.bocpd.experts]
    for m, e in zip(masses, calib.bocpd.experts):
        th, lw = e.pf.particles.theta.numpy(), e.pf.particles.logw.numpy()
        w = np.exp(lw - lw.max())
        out += m * float(w[((th < lo) | (th > hi)).any(1)].sum() / w.sum())
    mass = math.fsum(masses)
    ds = calib.bocpd.experts[int(np.argmax(masses))].delta_state
    points = next((len(getattr(ds, k)) for k in ("Z", "support_X", "X") if getattr(ds, k, None) is not None), 0)
    kept = getattr(ds, "obs_noise_var", None)
    theta = mean.numpy().copy()
    return dict(theta=theta, theta_norm=theta / mass, mass=mass, var=np.clip(np.diag(cov.numpy()), 1e-12, None), outside=out / mass, experts=len(masses),
                support=points, noise=float(calib.cfg.model.sigma_eps), noise_delta=math.nan if kept is None else math.sqrt(kept))


def event(rec: dict) -> str:
    """The word of the code for what its detector did (the runner's reading of a record)."""
    word = rec.get("restart_mode") or ("full" if rec.get("did_restart") else "none")
    if word not in THETA_RESTARTS + OTHER_EVENTS:
        raise ValueError(f"unknown event {word}")
    return str(word)


def run(method: str, config: Config, stream: Mapping, seed: int) -> dict:
    """One run of a method on a stream (module text)."""
    given = METHODS[method][1]
    X, Y, T = stream["X"], stream["Y"], len(stream["X"])
    lo, hi = (np.asarray(v, float).reshape(-1) for v in stream["box"])
    noise = np.full(T, float(config.noise)) if np.ndim(config.noise) == 0 else np.asarray(config.noise, float)
    change = np.asarray(stream["change"], bool) if given else np.zeros(T, bool)
    if len(Y) != T or noise.shape != (T,) or change.shape != (T,) or not (noise > 0).all() or len(lo) != len(hi):
        raise ValueError("one response vector, one positive noise and one change flag per batch, and a box with two ends")
    sim, rows = Simulator(stream["f"], len(lo)), []
    with torch.random.fork_rng(devices=[]):
        torch.manual_seed(int(seed))
        with contextlib.redirect_stdout(io.StringIO()):      # the constructor prints its mode
            calib = OnlineBayesCalibrator(settings(method, config), sim, box_prior(lo, hi))
        for t in range(T):
            t0, before = time.process_time(), (sim.evals, sim.points)
            x = torch.tensor(np.asarray(X[t], float))
            y = torch.tensor(np.asarray(Y[t], float).reshape(-1))
            set_noise(calib, noise[t])
            forced = bool(change[t]) and t > 0
            if forced:
                restart(calib, x.shape[1])
            pred = calib.predict_batch(x) if config.forecast and t > 0 else None
            word = event(calib.step_batch(x, y))
            r = state(calib, lo, hi)
            r.update(restart="given" if forced else word, cpu=time.process_time() - t0, evals=sim.evals - before[0], points=sim.points - before[1])
            if config.forecast:
                r.update({f"forecast_{k}": np.full(len(y), np.nan) if pred is None else pred[v].numpy().copy() for k, v in (("mean", "mu"), ("var", "var"))})
            rows.append(r)
    out = {k: np.array([r[k] for r in rows]) for k in rows[0]}
    out["restarted"] = np.isin(out["restart"], THETA_RESTARTS)
    if not np.isfinite(out["theta"]).all():
        raise FloatingPointError(f"{method}: an estimate is not finite")
    return out
