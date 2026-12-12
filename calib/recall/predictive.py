"""Frozen pre-update predictives and their scores.

``freeze_*`` functions take only the inputs X_t of the next batch (never Y_t) and copy
everything the forecast needs out of the learner state. Scoring happens afterwards,
from the frozen object alone, so every batch is scored with the forecast that was saved
before its responses were seen.

Exact joint score (primary, Section 4 of the method sketch):
    p_pre(Y | X) = sum_e w_e sum_i w_i N(Y; y_sim(X, theta_i) + A m_i, R + A P_g A^T),
    R = K_XX - A K_SX + sigma_eps^2 I,
with one covariance per discrepancy group g (one per expert, or one per entrance for a
pooled recalled learner). The repository's per-point Gaussian (moment matched) score and
CRPS are computed from the same object.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import List, Optional, Tuple

import torch

from ..emulator import Emulator
from ..delta_gp import SharedFixedSupportOnlineBPCDeltaState
from ..particle_specific_discrepancy import ParticleSpecificFixedSupportOnlineBPCDeltaState

LOG2PI = math.log(2.0 * math.pi)
# Opt-in extras, switched on per pass by the driver (PassConfig.intervals).  "pit": also compute the exact
# marginal CDF of the mixture at every observed point, from which interval coverage is read.  Off: nothing
# below changes and no column is added.
OPTS = {"pit": False, "thci": False}
# "thci" (PassConfig.theta_ci): also the central 90% interval of the filtered theta posterior (th_lo90, th_hi90): the
# frozen components keep their theta atoms, stats() collects the mixture over components (thq), finish() reads the
# weighted 5% and 95% quantiles.  Off: nothing below changes and no column is added.
Z90, Z50 = 1.6448536269514722, 0.6744897501960817      # standard normal quantiles for central 90% / 50%


class VecSimulator(Emulator):
    """Vectorised y_sim(x, theta) = sin(5 theta x) + 5x.

    Element-wise identical to the repository's DeterministicSimulator loop over particles
    (same operations in the same order), only without the Python loop.
    """

    def predict(self, x: torch.Tensor, theta: torch.Tensor):
        if x.dim() == 1:
            x = x[None, :]
        th = theta[:, 0:1].reshape(1, -1)
        mu = torch.sin(5.0 * th * x[:, 0:1]) + 5.0 * x[:, 0:1]
        return mu, torch.zeros_like(mu)

    def grad_theta(self, x, theta):  # pragma: no cover - random-walk PF never asks for it
        raise NotImplementedError


@dataclass
class Component:
    log_we: float                    # expert / mixture weight (log)
    logw: torch.Tensor               # [P] normalised particle log weights
    mu: torch.Tensor                 # [N, P]
    groups: List[Tuple[torch.Tensor, torch.Tensor, float]]   # (particle idx, chol L [N,N], logdet)
    diag: List[torch.Tensor]         # per group diag of Sigma [N]
    theta_mean: float
    theta_filt: Optional[float] = None   # mean of theta under the filtered posterior, when the forecast particles
                                         # are not that posterior (HeadSpec.tf_fc = "pred"); None = theta_mean
    theta: Optional[torch.Tensor] = None     # OPTS["thci"]: the theta atoms [P] of the particles (weights exp(logw))
    th_dist: Optional[tuple] = None          # OPTS["thci"]: the filtered theta posterior (atoms, weights) when the
                                             # forecast particles are not that posterior; None = (theta, exp(logw))


@dataclass
class Frozen:
    comps: List[Component] = field(default_factory=list)
    state_tag: Optional[float] = None    # checksum of the state when frozen (timing audit)

    def theta_mean(self) -> float:
        lw = torch.tensor([c.log_we for c in self.comps], dtype=torch.float64)
        w = torch.softmax(lw, 0)
        return float(sum(float(wi) * c.theta_mean for wi, c in zip(w, self.comps)))

    def theta_filt(self) -> float:
        """The same average with every component's filtered estimate (its theta_mean unless it carries another)."""
        lw = torch.tensor([c.log_we for c in self.comps], dtype=torch.float64)
        w = torch.softmax(lw, 0)
        return float(sum(float(wi) * (c.theta_mean if c.theta_filt is None else c.theta_filt) for wi, c in zip(w, self.comps)))


def _chol(S: torch.Tensor) -> Tuple[torch.Tensor, float]:
    S = 0.5 * (S + S.T)
    eye = torch.eye(S.shape[0], dtype=S.dtype)
    jit = 0.0
    for _ in range(6):
        L, info = torch.linalg.cholesky_ex(S + jit * eye)
        if int(info) == 0:
            return L, float(2.0 * torch.log(torch.diagonal(L)).sum())
        jit = 1e-10 if jit == 0.0 else jit * 100
    raise RuntimeError("predictive covariance not PD")


def _delta_group(state, X, rho_sim_mu, idx_cols, sigma_eps2):
    """Return (mu_delta [N, P_sel], Sigma [N, N]) for one fixed-support state."""
    A, cond_cov, _ = state._mapping(X)
    mean_prior, cov_prior = state._markov_prior_state()
    N = X.shape[0]
    Sig = cond_cov + A @ cov_prior @ A.T + sigma_eps2 * torch.eye(N, dtype=X.dtype)
    if mean_prior.dim() == 1:
        mud = (A @ mean_prior)[:, None].expand(-1, len(idx_cols) if idx_cols is not None else rho_sim_mu.shape[1])
    else:
        mud = A @ (mean_prior if idx_cols is None else mean_prior[:, idx_cols])
    return mud, Sig


def delta_ready(ds) -> bool:
    if ds is None:
        return False
    if isinstance(ds, ParticleSpecificFixedSupportOnlineBPCDeltaState):
        return ds.hyper_spec is not None and ds.mean_particles is not None and ds._chol_zz is not None
    return isinstance(ds, SharedFixedSupportOnlineBPCDeltaState)


def freeze_expert(theta: torch.Tensor, logw: torch.Tensor, delta_state, X: torch.Tensor,
                  emulator: Emulator, rho: float, sigma_eps: float, log_we: float = 0.0,
                  theta_filt: Optional[float] = None, th_dist: Optional[tuple] = None) -> Component:
    X = X.to(torch.float64)
    mu_sim, _ = emulator.predict(X, theta)
    mu = rho * mu_sim
    lw = logw - torch.logsumexp(logw, 0)
    N, P = mu.shape
    s2 = float(sigma_eps) ** 2
    groups, diags = [], []
    if hasattr(delta_state, "components"):          # pooled recalled learner
        mu = mu.clone()
        for c, comp in enumerate(delta_state.components):
            sel = torch.nonzero(delta_state.labels == c).reshape(-1)
            if sel.numel() == 0:
                continue
            if comp is not None and delta_ready(comp):     # a source without a discrepancy keeps its particles:
                                                           # simulator mean and observation noise
                mud, Sig = _delta_group(comp, X, mu, delta_state.cols[sel], s2)
                mu[:, sel] = mu[:, sel] + mud
            else:
                Sig = s2 * torch.eye(N, dtype=X.dtype)
            L, ld = _chol(Sig)
            groups.append((sel, L, ld)); diags.append(torch.diagonal(Sig).clone())
    elif delta_ready(delta_state):
        mud, Sig = _delta_group(delta_state, X, mu, None, s2)
        mu = mu + mud
        L, ld = _chol(Sig)
        groups.append((torch.arange(P), L, ld)); diags.append(torch.diagonal(Sig).clone())
    else:
        Sig = s2 * torch.eye(N, dtype=X.dtype)
        L, ld = _chol(Sig)
        groups.append((torch.arange(P), L, ld)); diags.append(torch.diagonal(Sig).clone())
    th_mean = float((torch.exp(lw) * theta[:, 0]).sum())
    ci = bool(OPTS.get("thci"))
    return Component(log_we=float(log_we), logw=lw, mu=mu, groups=groups, diag=diags, theta_mean=th_mean,
                     theta_filt=None if theta_filt is None else float(theta_filt),
                     theta=theta[:, 0].detach().to(torch.float64).clone() if ci else None,
                     th_dist=th_dist if ci else None)


def state_tag(cal_or_list) -> float:
    s = 0.0
    for th, lw in cal_or_list:
        s += float(th.sum()) * 1.000001 + float(lw.sum())
    return s


def freeze_calibrator(cal, X: torch.Tensor, emulator: Emulator, rho: float, sigma_eps: float,
                      substitute: Optional[Tuple[int, Component]] = None, base: Optional[Frozen] = None) -> Frozen:
    """Freeze the BOCPD/controller mixture of a repository calibrator.

    substitute=(k, comp) replaces expert k's component by ``comp`` (keeping expert k's mass);
    used by SR-B to put the recalled learner in place of the restarted anchor expert.
    base: the calibrator already frozen on the same X in the same state; its components are reused
    for the experts that are not substituted (pure caching: the values are identical).
    """
    experts = cal.bocpd.experts
    lm = torch.tensor([float(e.log_mass) for e in experts], dtype=torch.float64)
    lm = lm - torch.logsumexp(lm, 0)
    comps = []
    reuse = base is not None and len(base.comps) == len(experts)
    for k, e in enumerate(experts):
        if substitute is not None and substitute[0] == k:
            c = substitute[1]
            c = Component(log_we=float(lm[k]), logw=c.logw, mu=c.mu, groups=c.groups, diag=c.diag, theta_mean=c.theta_mean,
                          theta_filt=c.theta_filt, theta=c.theta, th_dist=c.th_dist)
        elif reuse:
            c = base.comps[k]
        else:
            c = freeze_expert(e.pf.particles.theta, e.pf.particles.logw, e.delta_state, X, emulator, rho, sigma_eps, float(lm[k]))
        comps.append(c)
    fr = Frozen(comps=comps)
    fr.state_tag = state_tag([(e.pf.particles.theta, e.pf.particles.logw) for e in experts])
    return fr


def mix(frozens: List[Frozen], log_pis: List[float]) -> Frozen:
    out = Frozen()
    for fr, lp in zip(frozens, log_pis):
        for c in fr.comps:
            out.comps.append(Component(log_we=c.log_we + lp, logw=c.logw, mu=c.mu, groups=c.groups, diag=c.diag, theta_mean=c.theta_mean,
                                       theta_filt=c.theta_filt, theta=c.theta, th_dist=c.th_dist))
    return out


def widen(fr: Frozen, c: float) -> Frozen:
    """The same forecast with every component's conditional covariance multiplied by c^2 (opt-in, used by the
    widened-baseline and "wide" mixture heads).  Each particle's Gaussian N(mu_p, Sigma) becomes N(mu_p, c^2 Sigma);
    the particle means and all weights are unchanged, so the predictive mean (and RMSE) is that of ``fr`` and
    only the spread grows.  c = 1 returns the same numbers as ``fr``."""
    c = float(c)
    out = Frozen(state_tag=fr.state_tag)
    for comp in fr.comps:
        N = comp.mu.shape[0]
        out.comps.append(Component(log_we=comp.log_we, logw=comp.logw, mu=comp.mu,
                                   groups=[(idx, L * c, ld + 2.0 * N * math.log(c)) for idx, L, ld in comp.groups],
                                   diag=[d * (c * c) for d in comp.diag], theta_mean=comp.theta_mean, theta_filt=comp.theta_filt,
                                   theta=comp.theta, th_dist=comp.th_dist))
    return out


def theta_atoms(fr: Frozen):
    """OPTS["thci"]: the filtered theta posterior of a frozen forecast as one weighted atom set (numpy atoms,
    normalised weights): the mixture over components with their weights softmax(log_we); a component contributes
    its th_dist when it carries one, else its particles with weights exp(logw).  None when an atom set is missing."""
    import numpy as np
    lwe = torch.tensor([c.log_we for c in fr.comps], dtype=torch.float64)
    we = torch.softmax(lwe, 0).numpy()
    A, W = [], []
    for c, w_e in zip(fr.comps, we):
        if c.th_dist is not None:
            a, v = np.asarray(c.th_dist[0], float).reshape(-1), np.asarray(c.th_dist[1], float).reshape(-1)
        elif c.theta is not None:
            a, v = c.theta.numpy(), torch.exp(c.logw).numpy()
        else:
            return None
        A.append(a)
        W.append(w_e * v / v.sum())
    w = np.concatenate(W)
    return np.concatenate(A), w / w.sum()


def mix_atoms(parts):
    """Mixture of weighted atom sets: parts = [(pi, (atoms, weights)), ...] -> (atoms, normalised weights); None
    if a part is None."""
    import numpy as np
    if any(p is None for _, p in parts):
        return None
    tot = sum(pi for pi, _ in parts)
    a = np.concatenate([np.asarray(p[0], float) for _, p in parts])
    w = np.concatenate([(pi / tot) * np.asarray(p[1], float) / float(np.sum(p[1])) for pi, p in parts])
    return a, w


def wquantile(atoms, w, p: float) -> float:
    """Lower weighted quantile: the smallest atom whose cumulative weight (atoms sorted) reaches p."""
    import numpy as np
    o = np.argsort(atoms, kind="stable")
    c = np.cumsum(np.asarray(w, float)[o])
    c = c / c[-1]
    return float(np.asarray(atoms, float)[o][min(int(np.searchsorted(c, p, side="left")), len(c) - 1)])


def _norm_cdf(z):
    return 0.5 * (1.0 + torch.erf(z / math.sqrt(2.0)))


def stats(fr: Frozen, Y: torch.Tensor, joint_only: bool = False) -> dict:
    """Sufficient quantities of one frozen forecast on Y: total joint log density of the exact mixture
    (lp), the mixture's first and second moments per point (m1, m2) and its mean theta.  With
    OPTS["pit"] also pit[i] = P(Y_i' <= Y_i) under the exact per-point marginal of the mixture,
    sum_e w_e sum_p w_p Phi((Y_i - mu_ip) / sqrt(Sigma_ii))."""
    Y = Y.to(torch.float64).reshape(-1)
    N = Y.shape[0]
    want_pit = bool(OPTS["pit"]) and not joint_only
    pit = torch.zeros(N, dtype=torch.float64) if want_pit else None
    lwe = torch.tensor([c.log_we for c in fr.comps], dtype=torch.float64)
    lwe = lwe - torch.logsumexp(lwe, 0)
    terms = []
    m1 = torch.zeros(N, dtype=torch.float64)
    m2 = torch.zeros(N, dtype=torch.float64)
    for c, lw_e in zip(fr.comps, lwe):
        for (idx, L, ld), dg in zip(c.groups, c.diag):
            r = Y[:, None] - c.mu[:, idx]
            z = torch.linalg.solve_triangular(L, r, upper=False)
            logN = -0.5 * ((z * z).sum(0) + ld + N * LOG2PI)
            terms.append(lw_e + c.logw[idx] + logN)
            if joint_only:
                continue
            w = torch.exp(lw_e + c.logw[idx])
            m1 += c.mu[:, idx] @ w
            m2 += (c.mu[:, idx] ** 2) @ w + dg * w.sum()
            if want_pit:
                pit += _norm_cdf(r / dg.clamp_min(1e-300).sqrt()[:, None]) @ w
    lp = float(torch.logsumexp(torch.cat(terms), 0))
    if joint_only:
        return dict(lp=lp)
    out = dict(lp=lp, m1=m1, m2=m2, theta=fr.theta_mean(), theta_filt=fr.theta_filt())
    if want_pit:
        out["pit"] = pit
    if OPTS.get("thci"):
        out["thq"] = theta_atoms(fr)
    return out


def finish(st: dict, Y: torch.Tensor, f_true: Optional[torch.Tensor] = None) -> dict:
    """Scores from the quantities returned by ``stats``."""
    Y = Y.to(torch.float64).reshape(-1)
    N = Y.shape[0]
    m1, m2 = st["m1"], st["m2"]
    var = (m2 - m1 ** 2).clamp_min(1e-12)
    lp_pt = -0.5 * (LOG2PI + torch.log(var) + (Y - m1) ** 2 / var)
    sd = var.sqrt()
    zz = (Y - m1) / sd
    crps = sd * (zz * (2 * _norm_cdf(zz) - 1) + 2 * torch.exp(-0.5 * zz ** 2) / math.sqrt(2 * math.pi) - 1 / math.sqrt(math.pi))
    out = dict(ls_joint=st["lp"] / N, ls_point=float(lp_pt.mean()), crps=float(crps.mean()),
               rmse_y=float(torch.sqrt(((m1 - Y) ** 2).mean())))
    if f_true is not None:
        out["rmse_f"] = float(torch.sqrt(((m1 - f_true.to(torch.float64).reshape(-1)) ** 2).mean()))
    out["theta_hat"] = st["theta"]
    # theta_filt: posterior mean of theta in the state that makes this forecast, before any transition of theta
    # (= theta_hat for every learner whose forecast particles are its posterior particles)
    out["theta_filt"] = st.get("theta_filt", st["theta"])
    if st.get("pit") is not None:
        # interval diagnostics (opt-in).  sd_pred: mean predictive sd per point (the central 90% interval of the
        # moment-matched Gaussian is m1 +- Z90 sd).  cov90, cov50: share of points inside the exact mixture's
        # central 90% / 50% interval (pit in [0.05, 0.95] / [0.25, 0.75]).  cov90_g, cov50_g: the same for the
        # moment-matched Gaussian interval.
        pit = st["pit"]
        out["sd_pred"] = float(sd.mean())
        out["cov90"] = float(((pit >= 0.05) & (pit <= 0.95)).double().mean())
        out["cov50"] = float(((pit >= 0.25) & (pit <= 0.75)).double().mean())
        out["cov90_g"] = float((zz.abs() <= Z90).double().mean())
        out["cov50_g"] = float((zz.abs() <= Z50).double().mean())
    if "thq" in st:
        # theta interval (opt-in, OPTS["thci"]): central 90% interval [Q(0.05), Q(0.95)] of the filtered theta
        # posterior of the state that makes this forecast (lower weighted quantiles of its atoms); nan if unknown
        a = st["thq"]
        out["th_lo90"] = wquantile(a[0], a[1], 0.05) if a is not None else float("nan")
        out["th_hi90"] = wquantile(a[0], a[1], 0.95) if a is not None else float("nan")
    return out


def score(fr: Frozen, Y: torch.Tensor, f_true: Optional[torch.Tensor] = None, joint_only: bool = False) -> dict:
    """joint_only=True returns only ls_joint (same arithmetic, skips the moment-matched scores)."""
    st = stats(fr, Y, joint_only=joint_only)
    if joint_only:
        return dict(ls_joint=st["lp"] / Y.numel())
    return finish(st, Y, f_true)


def mix_stats(parts: List[Tuple[float, dict]]) -> dict:
    """Quantities of the mixture sum_e pi_e p_e from the parts' own quantities (each part normalised).
    Equal to ``stats(mix([...]))`` up to floating-point rounding, without touching the components again."""
    lps = torch.tensor([math.log(max(pi, 1e-300)) + st["lp"] for pi, st in parts], dtype=torch.float64)
    tot = sum(pi for pi, _ in parts)
    out = dict(lp=float(torch.logsumexp(lps, 0)) - math.log(tot),
               m1=sum((pi / tot) * st["m1"] for pi, st in parts),
               m2=sum((pi / tot) * st["m2"] for pi, st in parts),
               theta=float(sum((pi / tot) * st["theta"] for pi, st in parts)),
               theta_filt=float(sum((pi / tot) * st.get("theta_filt", st["theta"]) for pi, st in parts)))
    if all(st.get("pit") is not None for _, st in parts):       # the CDF of a mixture is the mixture of the CDFs
        out["pit"] = sum((pi / tot) * st["pit"] for pi, st in parts)
    if all("thq" in st for _, st in parts):                     # opt-in theta atoms: the mixture with the same weights
        out["thq"] = mix_atoms([(pi, st["thq"]) for pi, st in parts])
    return out


def log_pred(fr: Frozen, Y: torch.Tensor) -> float:
    """Total (not per point) joint log predictive density, for mixture-weight updates."""
    return score(fr, Y, joint_only=True)["ls_joint"] * Y.numel()
