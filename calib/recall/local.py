"""Repository learners used as baselines and as the local (restart) learner of SR-*.

The configuration mirrors ``calib/run_synthetic_cpd_suite.py`` (``_base_bocpd_meta`` +
``_controller_meta``) and the ``type == "bocpd"`` branch of
``calib/run_synthetic_suddenCmp_tryThm.run_one_sudden``; no repository class is modified.

Opt-in variant (P2 step 2): a method name with the suffix ``-Refl`` (for example
``PS-Oracle-BRPC-F-Refl``) is the same method with ``PFConfig.theta_reflect_bounds = (0, 3)``:
after the particle filter's random-walk move, particles that left the prior range [0, 3] are
reflected back into it.  Names without the suffix are built exactly as before.

Opt-in variant (2026-12-08): the suffix ``-Gate`` (for example ``PS-Oracle-BRPC-F-Gate``) is the same method with
``PFConfig.theta_gate_x = (0, 1)``: a batch whose inputs do not reach all four quarters of [0, 1] does not reweight
(or move) the theta particles; it still enters the discrepancy and the run-length evidence.

Opt-in variant (v4.2 full): the suffix ``-Gk<K>`` (for example ``PS-Oracle-BRPC-F-Gk4``; K a number >= 0 or inf,
written as ``tgate_suffix`` writes it) is the same method with the tempered gate, ``PFConfig.theta_gate_x = (0, 1)``
and ``PFConfig.theta_gate_kappa = K``: the theta log-likelihood of a batch whose inputs reach q of the four quarters
of [0, 1] is multiplied by alpha = (q / 4) ** K (calib/pf.py); everything else as with ``-Gate``.  K = inf gives the
``-Gate`` learner and K = 0 the learner without suffix, bit for bit; the names (and so the stream numbers of the
particle draws, theta_fuse_pf.stream_id) of every earlier method are unchanged.  Not combined with ``-Gate``.
"""
from __future__ import annotations

import math
import re
from typing import Dict, Optional, Sequence

import torch

from ..configs import CalibrationConfig
from ..online_calibrator import OnlineBayesCalibrator
from ..run_synthetic_cpd_suite import _base_bocpd_meta, _controller_meta
from ..single_segment_controller import SingleSegmentController

# method name -> (controller, particle-specific discrepancy?)
BASELINES: Dict[str, tuple] = {
    "BRPC-F": ("None", False),
    "C-BRPC-F": ("wCUSUM", False),
    "B-BRPC-F": ("BOCPD", False),
    "Oracle-BRPC-F": ("Oracle", False),
    "PS-BRPC-F": ("None", True),
    "PS-C-BRPC-F": ("wCUSUM", True),
    "PS-B-BRPC-F": ("BOCPD", True),
    "PS-Oracle-BRPC-F": ("Oracle", True),
}


REFL = "-Refl"                 # method-name suffix of the reflected-random-walk variant
THETA_RANGE = (0.0, 3.0)       # support of prior_sampler below


GATE = "-Gate"                 # method-name suffix of the variant with the gated theta step
X_RANGE = (0.0, 1.0)           # input range of the synthetic environments


def split_variant(name: str) -> tuple:
    """(repository method name, reflected variant?)"""
    return (name[: -len(REFL)], True) if name.endswith(REFL) else (name, False)


TGATE = "-Gk"                  # v4.2 full: method-name suffix -Gk<K> of the variant with the tempered theta step
_TGATE_K = re.compile(r"(?:0|[1-9][0-9]*)(?:\.[0-9]*[1-9])?|inf")      # the form of K in the suffix


def _tgate_text(kappa) -> str:
    """v4.2 full: K as the suffix writes it: "inf", or the shortest decimal form that reads back as the same float
    (repr) without an exponent, a sign or a trailing ".0" (4, 0.5, 2.25, 0.3333333333333333).  ValueError for a value
    without one: not a number >= 0 or inf (configs.check_theta_gate_kappa), or a number whose shortest form needs an
    exponent (1e-09, 1e+20)."""
    from ..configs import check_theta_gate_kappa
    try:
        k = check_theta_gate_kappa(kappa)
    except ValueError:
        k = None
    if k is None:
        raise ValueError(f"tempered gate: kappa={kappa!r} (a number >= 0 or inf)")
    s = "inf" if math.isinf(k) else repr(k)
    s = s[:-2] if s.endswith(".0") else s
    if not _TGATE_K.fullmatch(s) or float(s) != k:
        raise ValueError(f"tempered gate: kappa={kappa!r} has no suffix (its shortest form {k!r} needs an exponent)")
    return s


def tgate_suffix(kappa) -> str:
    """v4.2 full: the method-name suffix of the tempered gate with exponent kappa (-Gk4, -Gk0.5, -Gkinf).  The inverse of
    split_tgate: split_tgate(name + tgate_suffix(k)) == (name, k), and every suffix that split_tgate accepts is
    tgate_suffix of its K."""
    return TGATE + _tgate_text(kappa)


def split_tgate(name: str) -> tuple:
    """v4.2 full: (method name without the suffix -Gk<K>, K) for a name with the suffix, else (name, None): every name
    without "-Gk", as every earlier method name.  The suffix is the last part of the name and K is written as
    tgate_suffix writes it; any other text from "-Gk" on (a malformed K, a K that reads back as another number, a suffix
    after it, a second "-Gk") raises a ValueError that says what is wrong."""
    i = name.find(TGATE)
    if i < 0:
        return name, None
    base, s = name[:i], name[i + len(TGATE):]
    if TGATE in s:
        raise ValueError(f"{name}: two tempered gate suffixes {TGATE}<K>")
    if GATE in s:
        raise ValueError(f"{name}: the suffixes {GATE} and {TGATE}<K> are not combined")
    if not _TGATE_K.fullmatch(s):
        raise ValueError(f"{name}: malformed tempered gate suffix {TGATE}{s}: {TGATE}<K> is the last part of the name, K "
                         f"written as tgate_suffix writes it (0, 4, 0.5, inf: no sign, leading zero, trailing zero or "
                         f"exponent)")
    k = float(s)
    try:
        t = _tgate_text(k)
    except ValueError:
        t = None
    if t != s:
        raise ValueError(f"{name}: the tempered gate suffix {TGATE}{s} reads as K = {k!r}, " +
                         (f"written {TGATE}{t}" if t else "which has no suffix"))
    return base, k


def split_gate(name: str) -> tuple:
    """(method name without the suffix, gated variant?)"""
    return (name[: -len(GATE)], True) if name.endswith(GATE) else (name, False)


class OracleSegmentController(SingleSegmentController):
    """Single-segment controller that restarts from the prior at supplied batch indices."""

    def __init__(self, *args, restart_batches: Sequence[int] = (), **kwargs):
        super().__init__(*args, **kwargs)
        self.restart_batches = set(int(b) for b in restart_batches)
        self._batch_idx = 0

    def update_batch(self, X_batch, Y_batch, emulator, model_cfg, pf_cfg, prior_sampler, verbose=False):
        restart = self._batch_idx in self.restart_batches and len(self.experts) > 0
        if restart:
            self.restart_start_time = int(self.t)
            self.experts = [self._spawn_new_expert(model_cfg, pf_cfg, prior_sampler, int(X_batch.shape[1]), log_mass=0.0)]
            self._reset_detector_state()
            self._call_restart_hook(int(self.t))
        out = super().update_batch(X_batch, Y_batch, emulator, model_cfg, pf_cfg, prior_sampler, verbose=verbose)
        if restart:
            out["did_restart"] = True
            out["restart_mode"] = "oracle"
        self._batch_idx += 1
        return out


def method_meta(name: str, num_particles: int = 1024) -> dict:
    full = name
    name, tkap = split_tgate(name)          # v4.2 full (opt-in): (name, None) for every earlier method
    name, gate = split_gate(name)
    if tkap is not None and gate:
        raise ValueError(f"{full}: the suffixes {GATE} and {TGATE}<K> are not combined")
    name, refl = split_variant(name)
    ctrl, ps = BASELINES[name]
    base = _base_bocpd_meta(num_particles=num_particles, delta_bpc_lambda=1.0)
    meta = dict(base, **_controller_meta("None" if ctrl == "Oracle" else ctrl),
                delta_update_mode="online_bpc_fixedsupport_exact",
                delta_bpc_obs_noise_mode="sigma_eps", delta_bpc_predict_add_kernel_noise=False)
    if ps:
        meta["particle_delta_mode"] = "particle_gp_fixedsupport_online_bpc_shared_hyper"
    meta["oracle"] = ctrl == "Oracle"
    if refl:
        meta["pf_theta_reflect_bounds"] = THETA_RANGE
    if gate:
        meta["pf_theta_gate_x"] = X_RANGE
    if tkap is not None:                    # v4.2 full: the tempered gate (absent for every earlier method)
        meta["pf_theta_gate_x"] = X_RANGE
        meta["pf_theta_gate_kappa"] = tkap
    return meta


def build_cfg(meta: dict, sigma_eps: float) -> CalibrationConfig:
    """Same field-by-field mapping as run_one_sudden's bocpd branch (defaults unchanged)."""
    cfg = CalibrationConfig()
    cfg.bocpd.bocpd_mode = meta["mode"]
    cfg.bocpd.use_restart = True
    cfg.bocpd.restart_impl = meta.get("restart_impl", "debug_260115")
    cfg.bocpd.hazard_lambda = float(meta.get("hazard_lambda", cfg.bocpd.hazard_lambda))
    cfg.bocpd.max_experts = int(meta.get("max_experts", cfg.bocpd.max_experts))
    cfg.bocpd.restart_cooldown = int(meta.get("restart_cooldown", cfg.bocpd.restart_cooldown))
    cfg.bocpd.restart_margin = float(meta.get("restart_margin", cfg.bocpd.restart_margin))
    cfg.bocpd.use_backdated_restart = bool(meta.get("use_backdated_restart", False))
    cfg.bocpd.controller_name = str(meta.get("controller_name", "none"))
    cfg.bocpd.controller_stat = str(meta.get("controller_stat", "surprise_mean"))
    for k in ("controller_wcusum_warmup_batches", "controller_wcusum_window"):
        setattr(cfg.bocpd, k, int(meta.get(k, getattr(cfg.bocpd, k))))
    for k in ("controller_wcusum_threshold", "controller_wcusum_kappa", "controller_wcusum_sigma_floor"):
        setattr(cfg.bocpd, k, float(meta.get(k, getattr(cfg.bocpd, k))))
    cfg.bocpd.hybrid_partial_restart = bool(meta.get("use_dual_restart", meta.get("hybrid_partial_restart", True)))
    cfg.bocpd.hybrid_tau_delta = 0.05
    cfg.bocpd.hybrid_tau_theta = 0.05
    cfg.bocpd.hybrid_tau_full = 0.05
    cfg.bocpd.hybrid_delta_share_rho = 0.75
    cfg.bocpd.hybrid_pf_sigma_mode = "fixed"
    cfg.bocpd.use_cusum = bool(meta.get("use_cusum", False))
    cfg.bocpd.cusum_threshold = 10.0
    cfg.bocpd.cusum_recent_obs = 20
    cfg.bocpd.cusum_cov_eps = 1e-6
    cfg.bocpd.cusum_mode = "cumulative"
    cfg.bocpd.particle_delta_mode = str(meta.get("particle_delta_mode", "shared_gp"))
    cfg.pf.num_particles = int(meta.get("num_particles", cfg.pf.num_particles))
    if meta.get("pf_theta_reflect_bounds") is not None:      # opt-in; absent for every earlier method
        lo, hi = meta["pf_theta_reflect_bounds"]
        cfg.pf.theta_reflect_bounds = (float(lo), float(hi))
    if meta.get("pf_theta_gate_x") is not None:              # opt-in; absent for every earlier method
        lo, hi = meta["pf_theta_gate_x"]
        cfg.pf.theta_gate_x = (float(lo), float(hi))
    if meta.get("pf_theta_gate_kappa") is not None:          # opt-in (v4.2 full); absent for every earlier method
        from ..configs import check_theta_gate_kappa
        cfg.pf.theta_gate_kappa = check_theta_gate_kappa(meta["pf_theta_gate_kappa"])
    cfg.model.sigma_eps = float(sigma_eps)
    cfg.model.use_discrepancy = meta.get("use_discrepancy", False)
    cfg.model.bocpd_use_discrepancy = meta.get("bocpd_use_discrepancy", cfg.model.use_discrepancy)
    cfg.model.delta_update_mode = str(meta.get("delta_update_mode", "refit"))
    cfg.model.delta_online_min_points = 3
    cfg.model.delta_online_init_max_iter = 80
    cfg.model.delta_bpc_lambda = float(meta.get("delta_bpc_lambda", cfg.model.delta_bpc_lambda))
    cfg.model.delta_bpc_obs_noise_mode = str(meta.get("delta_bpc_obs_noise_mode", "kernel"))
    cfg.model.delta_bpc_predict_add_kernel_noise = bool(meta.get("delta_bpc_predict_add_kernel_noise", True))
    return cfg


def prior_sampler(N: int) -> torch.Tensor:
    return torch.rand(N, 1) * 3.0


def build_calibrator(name: str, emulator, sigma_eps: float, num_particles: int = 1024,
                     restart_batches: Optional[Sequence[int]] = None):
    meta = method_meta(name, num_particles)
    cfg = build_cfg(meta, sigma_eps)
    cal = OnlineBayesCalibrator(cfg, emulator, prior_sampler)
    if meta["oracle"]:
        cal.bocpd = OracleSegmentController(config=cfg.bocpd, device=cfg.model.device, dtype=cfg.model.dtype,
                                            restart_batches=restart_batches or ())
    return cal, cfg


def anchor_index(cal) -> int:
    """Index of the anchor (current-segment) expert, by the repository's own rule."""
    b = cal.bocpd
    if len(b.experts) <= 1:
        return 0
    e = b._anchor_expert_after_update()
    return next(i for i, x in enumerate(b.experts) if x is e)
