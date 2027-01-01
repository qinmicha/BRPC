"""BRPC's forecast, from the state that the paper's code holds before the batch: its experts by their masses; in an expert theta's particles and the discrepancy's Gaussian process.  The youngest expert was started with
the batch before and has seen it, so the code's forecast has no mass on a regime that begins now.  For a row: y ~ N(rho f(x, theta) + the discrepancy's mean, its variance + sigma^2), calib/likelihood.py: predictive_stats.

    mixture   that law over particles and experts: log density and mean from all of them, CRPS and interval from two independent sets of COMPONENTS
    normal    what the code itself reports, calib/online_calibrator.py: predict_batch: one mean and one variance a row; the variance leaves out how far the experts' means lie apart
    change    OUR ADDITION: with the configuration's hazard an expert as the code starts one, theta from the prior and an empty discrepancy, and the mixture with the rest.  C-BRPC has one expert and no hazard: there it is the
              mixture
Which of the three speaks for BRPC is chosen with its configuration on the choice streams.  The forecast changes no estimate.  After a numerical breakdown: f at its last estimate and sigma."""
from __future__ import annotations

import numpy as np
import torch

from tools.recall_fast.filters import own
from tools.recall_multi.model import systematic
from tools.recall_share.motion import by_scale
from tools.recall_versus import rivals

from . import fail, scores

KINDS, COMPONENTS, FRESH, PURPOSE = ("mixture", "normal", "change"), 2000, 1000, 548      # FRESH: components of the new expert in each set


def laws(calib, st, t: int, experts) -> tuple:
    """(means of the rows, sds of the rows, weights that sum to 1), for every particle of these experts."""
    x, m = torch.tensor(st.X[t]), calib.cfg.model
    W, TH, mean, var, of = [], [], [], [], []
    top = max(e.log_mass for e in experts)
    for k, e in enumerate(experts):
        mu, v = (q.numpy() for q in calib._predict_expert_delta(e, x))
        if mu.shape != (len(x),):
            fail("a discrepancy that differs between particles")
        lw = e.pf.particles.logw.numpy().astype(float)
        w = np.exp(lw - lw.max())
        for to, q in ((W, np.exp(e.log_mass - top) * w / w.sum()), (TH, e.pf.particles.theta.numpy()), (mean, mu), (var, v), (of, np.full(len(w), k))):
            to.append(q)
    W, TH, of = (np.concatenate(v) for v in (W, TH, of))
    return m.rho * st.fam.ysim(st.X[t], TH) + np.array(mean)[of], np.sqrt(np.array(var) + m.sigma_eps ** 2)[of], W / W.sum()


def fresh(calib, dx: int):
    """An expert as the code starts one; the code's own random numbers stay where they are."""
    with torch.random.fork_rng(devices=[]):
        return calib.bocpd._spawn_new_expert(model_cfg=calib.cfg.model, pf_cfg=calib.cfg.pf, prior_sampler=calib.prior_sampler, dx=dx, log_mass=0.0)


def ahead(calib, st, t: int, g, hazard: float) -> dict:
    """{kind: scores}; hazard: None without one"""
    y, p = st.Y[t], calib.predict_batch(torch.tensor(st.X[t]))
    m, s, w = laws(calib, st, t, calib.bocpd.experts)
    some = lambda m, s, w, n: [(m[i], s[i], np.full(n, 1.0 / n)) for _ in range(2) for i in [systematic(w, n, g)]]
    sets, log = some(m, s, w, COMPONENTS), scores.logs(m, s, w, y)
    out = dict(mixture=dict(scores.mixture(sets, y, g, log), se=float(((w @ m - y) ** 2).mean())), normal=scores.normal(p["mu"].numpy(), np.sqrt(np.maximum(p["var"].numpy(), 1e-12)), y))
    if not hazard:
        return dict(out, change=out["mixture"])
    m2, s2, w2 = laws(calib, st, t, [fresh(calib, st.X.shape[2])])
    both = [tuple(np.concatenate([(1.0 - hazard) * a if k == 2 else a, hazard * b if k == 2 else b]) for k, (a, b) in enumerate(zip(old, new))) for old, new in zip(sets, some(m2, s2, w2, FRESH))]
    return dict(out, change=dict(scores.mixture(both, y, g, np.logaddexp(log + np.log(1.0 - hazard), scores.logs(m2, s2, w2, y) + np.log(hazard))), se=float((((1.0 - hazard) * (w @ m) + hazard * (w2 @ m2) - y) ** 2).mean())))


def run(st, c, seed: int, watch: bool = True) -> dict:
    """tools/recall_versus/rivals.py: run, and `ahead` {kind: {score: [batches from batch 1 on]}}"""
    rows = []

    def step(calib, st_, t):
        if t and watch:
            try:
                rows.append(ahead(calib, st_, t, np.random.default_rng([seed, PURPOSE, t]), c.hazard))
            except Exception as e:
                if rivals.numerical(e):
                    raise rivals.Broken(f"forecast: {e}"[:300]) from e
                raise
        return rivals.step(calib, st_, t)
    r = own(rivals.run, step=step)(st, c, seed)
    at = r["theta"] / r["mass"][:, None]
    for t in range(len(rows) + 1, len(st.X) if watch else 0):
        one = scores.normal(st.fam.ysim(st.X[t], at[t - 1][None])[0], np.full(len(st.Y[t]), float(r["noise"][t - 1])), st.Y[t])
        rows.append({k: one for k in KINDS})
    return dict(theta=r["theta"].tolist(), mass=r["mass"].tolist(), noise=r["noise"].tolist(), restarts=r["restarts"], broke=r["broke"], seconds=r["seconds"], ahead={k: scores.columns([v[k] for v in rows]) for k in KINDS} if watch else None)


def runs(st, configs, seeds) -> dict:
    """{configuration: [a run for every seed]}"""
    return by_scale(lambda st_, cs, ss: {c.name: [run(st_, c, s) for s in ss] for c in cs}, st, configs, seeds)
