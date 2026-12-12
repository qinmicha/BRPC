"""Checkpoint archive and the pooled (labelled) recalled learner.

Checkpoint (Section 1.2(a)): the local learner's anchor-expert state right after B_b:
theta particles, log weights, per-particle discrepancy means on that expert's fixed
support, one shared covariance, plus the support and kernel hyper-parameters the
repository fitted for that expert. Stored in float32, one covariance per checkpoint.

Recalled learner (Section 1.2(e)-(f), init flag ``PART``): particles pooled from several
checkpoints, each with a source label. The discrepancy is a list of repository
``ParticleSpecificFixedSupportOnlineBPCDeltaState`` objects, one per entrance (its own
support, hypers and covariance), holding the per-particle means of the particles with that
label. PF weights stay discrepancy-free: the PF step is the repository's
``ParticleFilter.step_batch`` with ``use_discrepancy=False``.
"""
from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Dict, List, Optional, Sequence, Tuple

import torch

from ..configs import PFConfig
from ..likelihood import loglik_and_grads
from ..particle_specific_discrepancy import KernelHyperSpec, ParticleSpecificFixedSupportOnlineBPCDeltaState
from ..particles import ParticleSet
from ..pf import ParticleFilter
from .predictive import delta_ready

F32 = torch.float32
F64 = torch.float64


@dataclass
class Checkpoint:
    theta: torch.Tensor          # [P] f32
    logw: torch.Tensor           # [P] f32
    means: Optional[torch.Tensor]   # [J, P] f32 or None (discrepancy not initialised yet)
    cov: Optional[torch.Tensor]     # [J, J] f32
    Z: Optional[torch.Tensor]       # [J, dx] f32
    ls: Optional[torch.Tensor]
    var: float = float("nan")
    noise: float = float("nan")

    def nbytes(self) -> int:
        n = self.theta.numel() + self.logw.numel()
        for t in (self.means, self.cov, self.Z, self.ls):
            if t is not None:
                n += t.numel()
        return 4 * n


def snapshot(expert) -> Checkpoint:
    ps = expert.pf.particles
    ds = expert.delta_state
    th = ps.theta[:, 0].detach().to(F32).clone()
    lw = (ps.logw - torch.logsumexp(ps.logw, 0)).detach().to(F32).clone()
    if isinstance(ds, ParticleSpecificFixedSupportOnlineBPCDeltaState) and delta_ready(ds):
        return Checkpoint(theta=th, logw=lw, means=ds.mean_particles.detach().to(F32).clone(),
                          cov=ds.cov_u.detach().to(F32).clone(), Z=ds.Z.detach().to(F32).clone(),
                          ls=torch.as_tensor(ds.hyper_spec.lengthscale).detach().to(F32).clone(),
                          var=float(ds.hyper_spec.variance), noise=float(ds.hyper_spec.noise))
    return Checkpoint(theta=th, logw=lw, means=None, cov=None, Z=None, ls=None)


@dataclass
class DeltaKw:
    rho: float
    num_support: int = 20
    lambda_delta: float = 1.0
    obs_noise_var: float = 0.0025
    markov_enabled: bool = True
    markov_rho: float = 1.0
    markov_process_noise_scale: float = 1e-5
    markov_process_noise_type: str = "kernel"


_KERNEL_CACHE: Dict[tuple, tuple] = {}
_MAP_CACHE: Dict[str, object] = {"ptr": None, "n": None, "ref": None, "tab": {}}


class CachedPSState(ParticleSpecificFixedSupportOnlineBPCDeltaState):
    """The repository state plus two memo tables.  Pure caching: the cached tensors are exactly what the
    repository methods return, and nothing mutates them in place.

    * kernel matrices (Kzz, its Cholesky factor and inverse) per (support, lengthscale, variance):
      every checkpoint of one archived expert has the same support and hyperparameters;
    * the mapping (A, cond_cov, cond_var) per (kernel, X): at each batch the same X is used by the
      forecast and by the update, and several recalled learners hold the same entrance.
    """
    kernel_key: Optional[tuple] = None

    def _build_kernel_cache(self) -> None:
        key = self.kernel_key
        if key is None:
            return super()._build_kernel_cache()
        hit = _KERNEL_CACHE.get(key)
        if hit is None:
            super()._build_kernel_cache()
            if len(_KERNEL_CACHE) > 50000:
                _KERNEL_CACHE.clear()
            _KERNEL_CACHE[key] = (self._eye_z, self.Kzz, self._chol_zz, self._Kzz_inv)
        else:
            self._eye_z, self.Kzz, self._chol_zz, self._Kzz_inv = hit

    def _mapping(self, X: torch.Tensor):
        key = self.kernel_key
        if key is None or self._chol_zz is None:
            return super()._mapping(X)
        mc = _MAP_CACHE
        ptr, n = X.data_ptr(), X.numel()
        if mc["ptr"] != ptr or mc["n"] != n:
            # a new batch; keeping a reference to X keeps its storage alive, so the pointer cannot be reused
            mc["ptr"], mc["n"], mc["ref"], mc["tab"] = ptr, n, X, {}
        hit = mc["tab"].get(key)
        if hit is None:
            hit = super()._mapping(X)
            mc["tab"][key] = hit
        return hit


def _kernel_key(ck: "Checkpoint") -> tuple:
    k = getattr(ck, "_kkey", None)
    if k is None:
        k = (ck.Z.numpy().tobytes(), ck.ls.numpy().tobytes(), float(ck.var), tuple(ck.Z.shape))
        ck._kkey = k
    return k


def make_component(ck: Checkpoint, cols: torch.Tensor, theta_sel: torch.Tensor, emulator, kw: DeltaKw):
    if ck.means is None:
        return None
    st = CachedPSState(
        theta_particles=theta_sel, emulator=emulator, rho=kw.rho,
        hyper_spec=None, min_points=3, num_support=kw.num_support, lambda_delta=kw.lambda_delta,
        obs_noise_var=kw.obs_noise_var, add_kernel_noise_to_predict=False,
        markov_enabled=kw.markov_enabled, markov_rho=kw.markov_rho,
        markov_process_noise_scale=kw.markov_process_noise_scale,
        markov_process_noise_type=kw.markov_process_noise_type)
    st.kernel_key = _kernel_key(ck)
    st.dx = int(ck.Z.shape[1])
    st.Z = ck.Z.to(F64).clone()
    st.set_hyper_spec(KernelHyperSpec(lengthscale=ck.ls.to(F64), variance=ck.var, noise=ck.noise))
    st.mean_particles = ck.means[:, cols].to(F64).clone()
    st.cov_u = ck.cov.to(F64).clone()
    return st


def fresh_component(local_ck: Optional[Checkpoint], theta: torch.Tensor, emulator, kw: DeltaKw, batches: Sequence[tuple]):
    """A discrepancy block that holds nothing from history (ablation borrow="theta"): the local learner's
    support and kernel hyperparameters (``local_ck``), mean 0 and the kernel covariance on the support,
    then updated with ``batches`` (earlier batches of the current segment) under the given particles.
    None while the local learner's own discrepancy is not initialised."""
    if local_ck is None or local_ck.means is None:
        return None
    st = make_component(local_ck, torch.zeros(theta.shape[0], dtype=torch.long), theta, emulator, kw)
    st.mean_particles = torch.zeros(int(st.Z.shape[0]), theta.shape[0], dtype=F64)
    st.cov_u = st.Kzz.clone()
    for Xb, Yb in batches:
        st.append_batch(X_batch=Xb, Y_batch=Yb, theta_particles=theta, ancestor_indices=None, emulator=emulator)
    return st


class PooledDelta:
    """Per-entrance fixed-support discrepancy blocks; particle i -> (labels[i], cols[i])."""

    def __init__(self, components: List, labels: torch.Tensor, cols: torch.Tensor, entrances: List[int]):
        self.components = components
        self.labels = labels
        self.cols = cols
        self.entrances = entrances

    def resample(self, anc: torch.Tensor) -> None:
        anc = anc.long()
        new_lab = self.labels[anc]
        new_cols = torch.empty_like(self.cols)
        for c, comp in enumerate(self.components):
            sel = torch.nonzero(new_lab == c).reshape(-1)
            if sel.numel() == 0:
                self.components[c] = None
                continue
            if comp is not None:
                comp.mean_particles = comp.mean_particles[:, self.cols[anc[sel]]]
            new_cols[sel] = torch.arange(sel.numel())
        self.labels, self.cols = new_lab, new_cols

    def append(self, X, Y, theta: torch.Tensor, emulator) -> None:
        for c, comp in enumerate(self.components):
            if comp is None:
                continue
            sel = torch.nonzero(self.labels == c).reshape(-1)
            if sel.numel() == 0:
                continue
            comp.append_batch(X_batch=X, Y_batch=Y, theta_particles=theta[sel], ancestor_indices=None, emulator=emulator)

    def label_weights(self, w: torch.Tensor) -> Dict[int, float]:
        out = {}
        for c, a in enumerate(self.entrances):
            m = self.labels == c
            if bool(m.any()):
                out[a] = float(w[m].sum())
        return out


class RecalledLearner:
    def __init__(self, pf: ParticleFilter, delta: PooledDelta):
        self.pf = pf
        self.delta_state = delta
        self.theta_post_mean = None     # posterior mean of theta kept by fuse_forecast (tf_fc = "pred"), valid until the
                                        # next step; None = the particles are the posterior (their mean is the estimate)
        self.th_dist = None             # opt-in theta interval: the filtered theta posterior (atoms, weights) when the
                                        # particles are not it (set by the driver / theta_fuse_pf after the step)

    @classmethod
    def from_checkpoints(cls, cks: Sequence[Checkpoint], entrances: Sequence[int], q: Sequence[float],
                         M: int, pf_cfg: PFConfig, emulator, kw: DeltaKw,
                         pre: Optional[Sequence[tuple]] = None, sigma_eps: Optional[float] = None,
                         borrow: str = "both", local_ck: Optional[Checkpoint] = None,
                         seg: Optional[Sequence[tuple]] = None) -> "RecalledLearner":
        """pre (opt-in): earlier batches (X, Y) of the current segment.  The pooled particles are then
        weighted by q_a * w_i * prod_b p(Y_b | X_b, theta_i) before the M particles are drawn, with the
        same discrepancy-free likelihood the particle filter uses.  pre = None: weights q_a * w_i as before.

        borrow (opt-in ablation; "both" is the method):
          "theta"  the theta particles are pooled from history exactly as for "both" (same draws), the
                   discrepancy is not borrowed: one block with the local learner's support and kernel
                   hyperparameters at this batch (``local_ck``), started from its prior and updated with the
                   earlier batches of the current segment (``seg``) under the pooled particles;
          "delta"  the theta particles are the local learner's own (``local_ck``, already updated with the
                   newest batch), the discrepancy is borrowed: every local particle is assigned to an entrance
                   (in proportion to q) and gets the discrepancy mean of that checkpoint's particle with the
                   nearest theta, together with the checkpoint's support, hyperparameters and covariance."""
        if borrow == "delta":
            return cls._delta_only(cks, entrances, q, pf_cfg, emulator, kw, local_ck)
        if borrow not in ("both", "theta"):
            raise ValueError(borrow)
        th, lw, lab, col = [], [], [], []
        for c, (ck, qa) in enumerate(zip(cks, q)):
            P = ck.theta.numel()
            th.append(ck.theta.to(F64))
            lw.append(ck.logw.to(F64) + math.log(max(qa, 1e-300)))
            lab.append(torch.full((P,), c, dtype=torch.long))
            col.append(torch.arange(P))
        th = torch.cat(th); lw = torch.cat(lw); lab = torch.cat(lab); col = torch.cat(col)
        if pre:
            lw = lw + pool_loglik(th, pre, emulator, kw.rho, sigma_eps)
        w = torch.softmax(lw, 0)
        idx = systematic(w, M)
        # diagnostics of the draw (no effect on it): pool size, ESS of the pool weights, distinct particles drawn
        diag = dict(pool_n=int(w.numel()), pool_ess=float(1.0 / (w * w).sum()), n_unique=int(torch.unique(idx).numel()))
        th, lab, col = th[idx], lab[idx], col[idx]
        if borrow == "theta":
            comp = fresh_component(local_ck, th[:, None], emulator, kw, seg or [])
            pf = ParticleFilter(ParticleSet(theta=th[:, None].clone(), logw=torch.full((M,), -math.log(M), dtype=F64)), pf_cfg, "cpu", F64)
            obj = cls(pf, PooledDelta([comp], torch.zeros(M, dtype=torch.long), torch.arange(M), [-1]))
            obj.build_diag = diag
            return obj
        comps = []
        new_cols = torch.empty(M, dtype=torch.long)
        for c, ck in enumerate(cks):
            sel = torch.nonzero(lab == c).reshape(-1)
            new_cols[sel] = torch.arange(sel.numel())
            comps.append(make_component(ck, col[sel], th[sel][:, None], emulator, kw) if sel.numel() > 0 else None)
        pf = ParticleFilter(ParticleSet(theta=th[:, None].clone(), logw=torch.full((M,), -math.log(M), dtype=F64)), pf_cfg, "cpu", F64)
        obj = cls(pf, PooledDelta(comps, lab, new_cols, list(entrances)))
        obj.build_diag = diag
        return obj

    @classmethod
    def _delta_only(cls, cks, entrances, q, pf_cfg: PFConfig, emulator, kw: DeltaKw, local_ck: Checkpoint) -> "RecalledLearner":
        th = local_ck.theta.to(F64)
        P = th.numel()
        qq = torch.tensor(list(q), dtype=F64)
        lab = systematic(qq, P)[torch.randperm(P)]
        cols = torch.empty(P, dtype=torch.long)
        comps = []
        for c, ck in enumerate(cks):
            sel = torch.nonzero(lab == c).reshape(-1)
            cols[sel] = torch.arange(sel.numel())
            if sel.numel() == 0 or ck.means is None:
                comps.append(None)
                continue
            near = torch.argmin((th[sel][:, None] - ck.theta.to(F64)[None, :]).abs(), dim=1)
            comps.append(make_component(ck, near, th[sel][:, None], emulator, kw))
        lw = local_ck.logw.to(F64)
        pf = ParticleFilter(ParticleSet(theta=th[:, None].clone(), logw=lw - torch.logsumexp(lw, 0)), pf_cfg, "cpu", F64)
        obj = cls(pf, PooledDelta(comps, lab, cols, list(entrances)))
        obj.build_diag = dict(pool_n=int(P), pool_ess=float("nan"), n_unique=int(P))
        obj.skip_pf_once = True      # its particles already hold the newest batch: the next step only updates delta
        return obj

    @classmethod
    def from_fused(cls, cks, entrances, q, theta: torch.Tensor, pf_cfg: PFConfig, emulator, kw: DeltaKw,
                   delta: str = "borrow", local_ck: Optional[Checkpoint] = None,
                   seg: Optional[Sequence[tuple]] = None) -> "RecalledLearner":
        """Opt-in (HeadSpec.th_fuse): theta particles given (draws from the fused grid posterior, equal weights);
        the discrepancy is borrowed from the pooled checkpoints exactly as for borrow="delta".  The next step only
        updates the discrepancy.

        delta="fresh" (opt-in, HeadSpec.tf_delta): nothing is borrowed: one discrepancy block (label 0, entrance -1)
        with the local learner's support and kernel hyperparameters (``local_ck``), mean 0 and covariance K_ZZ,
        updated with the batches ``seg`` (tau..t-1 of the current segment) at the given theta particles
        (``fresh_component``, as borrow="theta"); None while the local discrepancy is not initialised (the driver
        then retries at the next batch, ``refresh_fresh``).  cks / entrances / q are not read and no random number
        is drawn."""
        P = theta.numel()
        if delta == "fresh":
            th = theta.to(F64).reshape(-1)
            comp = fresh_component(local_ck, th[:, None], emulator, kw, seg or [])
            pf = ParticleFilter(ParticleSet(theta=th[:, None].clone(), logw=torch.full((P,), -math.log(P), dtype=F64)), pf_cfg, "cpu", F64)
            obj = cls(pf, PooledDelta([comp], torch.zeros(P, dtype=torch.long), torch.arange(P), [-1]))
            obj.build_diag = dict(pool_n=0, pool_ess=float("nan"), n_unique=int(torch.unique(th).numel()))
            obj.skip_pf_once = True
            return obj
        if delta != "borrow":
            raise ValueError(delta)

        class _Ck:                       # the two fields _delta_only reads from the "local" checkpoint
            pass
        ck = _Ck()
        ck.theta = theta.to(F64)
        ck.logw = torch.full((P,), -math.log(P), dtype=F64)
        return cls._delta_only(cks, entrances, q, pf_cfg, emulator, kw, ck)

    def fuse_move(self, draws: torch.Tensor) -> None:
        """Opt-in (HeadSpec.th_fuse), after the search phase: the theta particles become ``draws`` (a sample of the new
        fused posterior), assigned by rank, so the particle with the k-th smallest theta gets the k-th smallest draw
        and keeps its discrepancy (a deterministic move; weights stay equal).  The next step only updates the
        discrepancy."""
        ps = self.pf.particles
        order = torch.argsort(ps.theta[:, 0], stable=True)     # stable: tied particles keep their order
        th = ps.theta.clone()
        th[order, 0] = torch.sort(draws.reshape(-1)).values.to(th.dtype)
        ps.theta = th
        self.skip_pf_once = True

    def fuse_forecast(self, draws: torch.Tensor) -> None:
        """Opt-in (HeadSpec.tf_fc = "pred"), after a step: the theta particles become a sample of the fused forecast
        distribution of the next batch, by the same rank assignment as ``fuse_move`` (each particle keeps its
        discrepancy, which was updated with its posterior theta).  Does not touch the skip flag.  The posterior
        mean is kept in ``theta_post_mean`` (reported as theta_filt) until the next step."""
        ps = self.pf.particles
        self.theta_post_mean = float((ps.weights() * ps.theta[:, 0]).sum())
        order = torch.argsort(ps.theta[:, 0], stable=True)     # stable: tied particles keep their order
        th = ps.theta.clone()
        th[order, 0] = torch.sort(draws.reshape(-1)).values.to(th.dtype)
        ps.theta = th

    def step(self, X, Y, emulator, rho: float, sigma_eps: float) -> dict:
        self.theta_post_mean = None     # the step makes a new posterior: only a fuse_forecast after it may set the mean
        self.th_dist = None             # likewise the filtered theta posterior (atoms, weights) of the theta interval
        if getattr(self, "skip_pf_once", False):
            self.skip_pf_once = False
            self.delta_state.append(X, Y, self.pf.particles.theta, emulator)
            return {}
        diag = self.pf.step_batch(X, Y, emulator, None, rho, sigma_eps, grad_info=False, use_discrepancy=False)
        anc = diag.get("ancestor_indices")
        if anc is not None:
            self.delta_state.resample(anc)
        self.delta_state.append(X, Y, self.pf.particles.theta, emulator)
        return diag

    def label_weights(self) -> Dict[int, float]:
        return self.delta_state.label_weights(self.pf.particles.weights())


def pool_loglik(theta: torch.Tensor, batches: Sequence[tuple], emulator, rho: float, sigma_eps: float,
                chunk: int = 16384) -> torch.Tensor:
    """sum_b log p(Y_b | X_b, theta_i) for every pooled particle: the repository's particle-filter
    likelihood with ``use_discrepancy=False`` (what ``ParticleFilter.step_batch`` adds to the log weights)."""
    if sigma_eps is None:
        raise ValueError("pool_loglik needs sigma_eps")
    out = torch.zeros_like(theta)
    for s in range(0, theta.numel(), chunk):
        ps = ParticleSet(theta=theta[s:s + chunk, None], logw=torch.zeros(theta[s:s + chunk].numel(), dtype=theta.dtype))
        for Xb, Yb in batches:
            out[s:s + chunk] += loglik_and_grads(Yb, Xb, ps, emulator, None, rho, sigma_eps, need_grads=False,
                                                 use_discrepancy=False)["loglik"]
    return out


def systematic(w: torch.Tensor, M: int) -> torch.Tensor:
    c = torch.cumsum(w / w.sum(), 0)
    c[-1] = 1.0
    u = (torch.rand(1, dtype=F64) + torch.arange(M, dtype=F64)) / M
    return torch.searchsorted(c, u).clamp_max(w.numel() - 1).long()


class TorchRNG:
    """Private torch CPU RNG stream so recalled learners never perturb the local learner's stream."""

    def __init__(self, seed: int):
        g = torch.Generator().manual_seed(int(seed))
        self.state = g.get_state()
        self._saved = None

    def __enter__(self):
        self._saved = torch.get_rng_state()
        torch.set_rng_state(self.state)
        return self

    def __exit__(self, *a):
        self.state = torch.get_rng_state()
        torch.set_rng_state(self._saved)
        return False
