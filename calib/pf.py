# =============================================================
# file: calib/pf.py
# =============================================================
import math
from typing import Any, Callable, Dict
import torch
from .particles import ParticleSet
from .likelihood import loglik_and_grads
from .resampling import resample_indices, random_walk_move, liu_west_move, laplace_proposal, pmcmc_move, reflect_into
from .emulator import Emulator
from .delta_gp import OnlineGPState
from .configs import PFConfig

class ParticleFilter:
    def __init__(self, particles: ParticleSet, config: PFConfig, device: str = "cpu", dtype: torch.dtype = torch.float64):
        self.particles = particles
        self.config = config
        self.device = device
        self.dtype = dtype

    @classmethod
    def from_prior(cls, prior_sampler: Callable[[int], torch.Tensor], pf_config: PFConfig,
                   device: str = "cpu", dtype: torch.dtype = torch.float64, theta_anchor=None) -> "ParticleFilter":
        try:
            theta = prior_sampler(pf_config.num_particles, theta_anchor=theta_anchor).to(device=device, dtype=dtype)
        except:
            theta = prior_sampler(pf_config.num_particles).to(device=device, dtype=dtype)
        logw = torch.full((pf_config.num_particles,), -math.log(pf_config.num_particles), dtype=dtype, device=device)
        return cls(ParticleSet(theta=theta, logw=logw), pf_config, device, dtype)

    def _maybe_move(self, emulator: Emulator, delta_state: OnlineGPState, x_t: torch.Tensor, y_t: torch.Tensor,
                    rho: float, sigma_eps: float, use_discrepancy: bool = True) -> None:
        move = self.config.move_strategy
        if move == "none":
            return
        w = self.particles.weights()
        if move == "random_walk":
            self.particles.theta = random_walk_move(self.particles.theta, self.config.random_walk_scale)
        elif move == "liu_west":
            self.particles.theta = liu_west_move(self.particles.theta, w, self.config.liu_west_a, self.config.liu_west_h2)
        elif move == "laplace":
            info = loglik_and_grads(y_t, x_t, self.particles, emulator, delta_state, rho, sigma_eps, 
                                need_grads=True, need_hessian=True, hessian_mode="fisher",
                                use_discrepancy=use_discrepancy)
            grad = info["grad"]  # [N, dÎ¸]
            hess = info["hess"]  # [N, dÎ¸, dÎ¸] - per-particle Hessian
            self.particles.theta = laplace_proposal(self.particles.theta, grad, hess, 
                                                self.config.laplace_alpha, self.config.laplace_beta, self.config.laplace_eta)
        elif move == "pmcmc":
            def logpost(th: torch.Tensor) -> torch.Tensor:
                ps = ParticleSet(theta=th, logw=torch.zeros(th.shape[0], dtype=self.dtype, device=self.device))
                ll = loglik_and_grads(
                    y_t,
                    x_t,
                    ps,
                    emulator,
                    delta_state,
                    rho,
                    sigma_eps,
                    need_grads=False,
                    use_discrepancy=use_discrepancy,
                )["loglik"]
                return ll  # flat prior
            self.particles.theta = pmcmc_move(self.particles.theta, logpost, steps=self.config.pmcmc_steps, proposal_scale=self.config.random_walk_scale)
        self._reflect_theta()

    def _reflect_theta(self) -> None:
        # opt-in (PFConfig.theta_reflect_bounds); with the default None nothing changes
        bounds = getattr(self.config, "theta_reflect_bounds", None)
        if bounds is not None:
            self.particles.theta = reflect_into(self.particles.theta, float(bounds[0]), float(bounds[1]))

    def step(self,
             x_t: torch.Tensor,
             y_t: torch.Tensor,
             emulator: Emulator,
             delta_state: OnlineGPState,
             rho: float,
             sigma_eps: float,
             grad_info: bool = False,
             use_discrepancy: bool = True) -> Dict[str, Any]:
        # Compute per-particle log-likelihood
        info = loglik_and_grads(y_t, x_t, self.particles, emulator, delta_state, rho, sigma_eps, need_grads=grad_info, use_discrepancy=use_discrepancy)
        loglik_n = info["loglik"]  # [N]
        # Evidence under current particles (mixture)
        logw = self.particles.logw
        logmix = torch.logsumexp(logw + loglik_n, dim=0)
        # Weight update
        self.particles.logw = logw + loglik_n
        self.particles.normalize_()
        ess = self.particles.ess().item()
        N = self.particles.theta.shape[0]
        resampled = False
        ancestor_indices = None
        if ess < self.config.resample_ess_ratio * N:
            idx = resample_indices(self.particles.weights(), scheme=self.config.resample_scheme)
            self.particles.theta = self.particles.theta[idx]
            self.particles.logw = torch.full_like(self.particles.logw, -math.log(N))
            resampled = True
            ancestor_indices = idx.detach().clone()
            # Optional: move step to rejuvenate diversity
            self._maybe_move(emulator, delta_state, x_t, y_t, rho, sigma_eps, use_discrepancy=use_discrepancy)
        # Return diagnostics
        return {
            "log_evidence": float(logmix),
            "ess": ess,
            "ancestor_indices": ancestor_indices,
            "resampled": resampled,
            "maybe_grad": info.get("grad", None),
        }
    def step_batch(self,
                X_batch: torch.Tensor,  # [batch_size, dx]
                Y_batch: torch.Tensor,  # [batch_size]
                emulator: Emulator,
                delta_state: OnlineGPState,
                rho: float,
                sigma_eps: float,
                grad_info: bool = False,
                use_discrepancy: bool = True) -> Dict[str, Any]:
        """æ‰¹é‡ç²’å­æ»¤æ³¢æ›´æ–°"""
        # æ‰¹é‡è®¡ç®—per-particle log-likelihood
        info = loglik_and_grads(Y_batch, X_batch, self.particles, emulator, delta_state, rho, sigma_eps, need_grads=grad_info, use_discrepancy=use_discrepancy)
        loglik_n = info["loglik"]  # [N] - å·²ç»æ˜¯sum over batch
        
        # Evidence under current particles (mixture)
        logw = self.particles.logw
        logmix = torch.logsumexp(logw + loglik_n, dim=0)

        # opt-in (PFConfig.theta_gate_x); with the default None nothing changes
        # opt-in (PFConfig.theta_gate_kappa, v4.2 full): alpha = (q / 4) ** kappa tempers the batch's theta log-likelihood;
        # alpha None (the default: no kappa) keeps the binary gate; alpha 0 is the binary gate's skip, alpha 1 the full step
        alpha = self._x_gate_alpha(X_batch)
        if (self._x_gate_skip(X_batch) if alpha is None else alpha == 0.0):
            return {
                "log_evidence": float(logmix),
                "ess": self.particles.ess().item(),
                "gini": self.particles.gini().item(),
                "ancestor_indices": None,
                "resampled": False,
                "maybe_grad": info.get("grad", None),
                "theta_step_skipped": True,
            }
        
        # Weight update
        if alpha is None or alpha == 1.0:
            self.particles.logw = logw + loglik_n
        else:
            self.particles.logw = logw + alpha * loglik_n         # opt-in tempered gate (0 < alpha < 1)
        self.particles.normalize_()
        
        ess = self.particles.ess().item()
        gini = self.particles.gini().item()
        N = self.particles.theta.shape[0]
        resampled = False
        ancestor_indices = None
        
        if ess < self.config.resample_ess_ratio * N:
            idx = resample_indices(self.particles.weights(), scheme=self.config.resample_scheme)
            self.particles.theta = self.particles.theta[idx]
            self.particles.logw = torch.full_like(self.particles.logw, -math.log(N))
            ancestor_indices = idx.detach().clone()
            resampled = True
            # æ‰¹é‡ç§»åŠ¨æ­¥éª¤
            self._maybe_move_batch(emulator, delta_state, X_batch, Y_batch, rho, sigma_eps, use_discrepancy=use_discrepancy)
        
        return {
            "log_evidence": float(logmix),
            "ess": ess,
            "gini": gini,
            "ancestor_indices": ancestor_indices,
            "resampled": resampled,
            "maybe_grad": info.get("grad", None),
        }

    def _x_gate_alpha(self, X_batch: torch.Tensor):
        """PFConfig.theta_gate_kappa = kappa with theta_gate_x = (lo, hi) (opt-in, v4.2 full): the tempering exponent of the
        batch's theta log-likelihood, alpha = (q / 4) ** kappa with q the number of quarters of [lo, hi] the inputs reach
        (the rule of _x_gate_skip); 1 when q = 4 (any kappa), 0 for q < 4 when kappa = inf, 1 when kappa = 0.  None when
        kappa is None (the default: the binary gate of theta_gate_x, or no gate).  kappa: None or a number >= 0 or inf
        (configs.check_theta_gate_kappa, else ValueError).  alpha lies in [0, 1] (no overflow); a value below the smallest
        float underflows to 0.0 and takes the binary gate's path in step_batch, so the weights never get 0 * (-inf)."""
        kap = getattr(self.config, "theta_gate_kappa", None)
        if kap is None:
            return None
        from .configs import check_theta_gate_kappa
        kap = check_theta_gate_kappa(kap)
        gate = getattr(self.config, "theta_gate_x", None)
        if gate is None:
            raise ValueError("PFConfig.theta_gate_kappa needs theta_gate_x = (lo, hi)")
        lo, hi = float(gate[0]), float(gate[1])
        x = X_batch.detach().reshape(X_batch.shape[0], -1)[:, 0]
        q = int(torch.unique(torch.clamp(torch.floor(4.0 * (x - lo) / (hi - lo)), 0, 3)).numel())
        return 1.0 if q >= 4 else float((q / 4.0) ** kap)

    def _x_gate_skip(self, X_batch: torch.Tensor) -> bool:
        """PFConfig.theta_gate_x = (lo, hi): True when the inputs of the batch do not reach all four quarters of [lo, hi]."""
        gate = getattr(self.config, "theta_gate_x", None)
        if gate is None:
            return False
        lo, hi = float(gate[0]), float(gate[1])
        x = X_batch.detach().reshape(X_batch.shape[0], -1)[:, 0]
        q = torch.clamp(torch.floor(4.0 * (x - lo) / (hi - lo)), 0, 3)
        return int(torch.unique(q).numel()) < 4

    def _maybe_move_batch(self, emulator: Emulator, delta_state: OnlineGPState, 
                        X_batch: torch.Tensor, Y_batch: torch.Tensor,
                        rho: float, sigma_eps: float, use_discrepancy: bool = True) -> None:
        """æ‰¹é‡ç§»åŠ¨ç­–ç•¥"""
        move = self.config.move_strategy
        if move == "none":
            return
        
        # å¯¹äºŽæ‰¹é‡æ•°æ®ï¼Œå¯ä»¥ä½¿ç”¨æœ€åŽä¸€ä¸ªæ•°æ®ç‚¹è¿›è¡Œç§»åŠ¨
        x_t = X_batch[-1]  # ä½¿ç”¨æœ€åŽä¸€ä¸ªç‚¹
        y_t = Y_batch[-1]
        
        # å…¶ä»–ç§»åŠ¨ç­–ç•¥ä¿æŒä¸å˜...
        w = self.particles.weights()
        if move == "random_walk":
            self.particles.theta = random_walk_move(self.particles.theta, self.config.random_walk_scale)
        elif move == "liu_west":
            self.particles.theta = liu_west_move(self.particles.theta, w, self.config.liu_west_a, self.config.liu_west_h2)
        elif move == "laplace":
            info = loglik_and_grads(Y_batch, X_batch, self.particles, emulator, delta_state, rho, sigma_eps, 
                                need_grads=True, need_hessian=True, hessian_mode="fisher",
                                use_discrepancy=use_discrepancy)
            grad = info["grad"]  # [N, dÎ¸]
            hess = info["hess"]  # [N, dÎ¸, dÎ¸] - per-particle Hessian
            self.particles.theta = laplace_proposal(self.particles.theta, grad, hess, 
                                                self.config.laplace_alpha, self.config.laplace_beta, self.config.laplace_eta)
        elif move == "pmcmc":
            def logpost(th: torch.Tensor) -> torch.Tensor:
                ps = ParticleSet(theta=th, logw=torch.zeros(th.shape[0], dtype=self.dtype, device=self.device))
                ll = loglik_and_grads(
                    Y_batch,
                    X_batch,
                    ps,
                    emulator,
                    delta_state,
                    rho,
                    sigma_eps,
                    need_grads=False,
                    use_discrepancy=use_discrepancy,
                )["loglik"]
                return ll  # flat prior
            self.particles.theta = pmcmc_move(self.particles.theta, logpost, steps=self.config.pmcmc_steps, proposal_scale=self.config.random_walk_scale)
        self._reflect_theta()
