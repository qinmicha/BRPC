"""Fast, numerically equivalent replacement for ``delta_gp.fit_scale_rbf_gpytorch_hyper``.

Why.  Profiling one MultiRegime stream (2026-12-08) showed that 96% of the B-BRPC-F pass and
about 85% of the Oracle/C- passes is spent in this one function: 80 Adam steps on the exact
GP marginal likelihood of a 6-40 point data set, where each step costs about 2 ms of gpytorch
lazy-operator bookkeeping and only microseconds of arithmetic.

What.  The same objective, parameterisation and optimiser, with analytic gradients in numpy:

  * model: ZeroMean, ScaleKernel(RBF, ARD), GaussianLikelihood;
  * loss = -log N(y | 0, s R(l) + noise I) / n;
  * raw parameters with softplus transforms; noise = softplus(raw) + lower bound (the float32
    rounded 1e-4 that gpytorch holds as a buffer); raw_noise starts at 0;
  * initial raw lengthscale / outputscale are read once from the repository's own
    ``build_scale_rbf_kernel`` so that gpytorch's float32 initialisation is reproduced exactly;
  * torch.optim.Adam(lr=0.1) update rule, 80 steps by default.

The two versions agree up to floating-point rounding (see ``compare`` below and
figs/recall/speed_check/).  If the Cholesky factorisation fails or anything is non-finite,
the call falls back to the original gpytorch function, which has its own jitter handling.

Opt-in.  Nothing in the repository is modified: ``install()`` rebinds the name in the two
repository modules that call the fit, ``uninstall()`` restores the original.  The recall
runner installs it by default (``--no_fast_fit`` turns it off).
"""
from __future__ import annotations

import math
from typing import Dict, Tuple

import numpy as np
import torch
from scipy.linalg.lapack import dpotrf, dpotri, dpotrs

from calib import delta_gp as _dg

_ORIG = _dg.fit_scale_rbf_gpytorch_hyper
_INIT_CACHE: Dict[Tuple, Tuple[np.ndarray, float, float, float]] = {}
_PATCHED = []
STATS = dict(calls=0, fallbacks=0)

_LR, _B1, _B2, _EPS = 0.1, 0.9, 0.999, 1e-8
_LOG2PI = math.log(2.0 * math.pi)


def _softplus(x):
    # torch.nn.functional.softplus(beta=1, threshold=20)
    return np.where(x > 20.0, x, np.log1p(np.exp(np.minimum(x, 20.0))))


def _dsoftplus(x):
    z = np.exp(np.minimum(x, 20.0))
    return np.where(x > 20.0, 1.0, z / (z + 1.0))


def _raw_init(lengthscale_init, variance_init, noise, dx: int, dtype) -> Tuple[np.ndarray, float, float, float]:
    """Initial raw parameters exactly as gpytorch creates them (float32 init, then cast)."""
    ls = torch.as_tensor(lengthscale_init, dtype=torch.float64).reshape(-1)
    key = (tuple(float(v) for v in ls), float(variance_init), int(dx), str(dtype))
    hit = _INIT_CACHE.get(key)
    if hit is not None:
        return hit
    import gpytorch
    spec0 = _dg.make_scale_rbf_hyper_spec(lengthscale_init, variance_init, noise, dx=dx, device="cpu", dtype=dtype)
    kernel = _dg.build_scale_rbf_kernel(spec0, dx)
    lik = gpytorch.likelihoods.GaussianLikelihood()
    kernel = kernel.to(dtype=dtype)
    lik = lik.to(dtype=dtype)
    raw_ls = kernel.base_kernel.raw_lengthscale.detach().double().reshape(-1).numpy().copy()
    raw_os = float(kernel.raw_outputscale.detach().double().reshape(()).item())
    raw_noise = float(lik.noise_covar.raw_noise.detach().double().reshape(()).item())
    lb = float(lik.noise_covar.raw_noise_constraint.lower_bound.detach().double().reshape(()).item())
    out = (raw_ls, raw_os, raw_noise, lb)
    _INIT_CACHE[key] = out
    return out


def _fit_numpy(X: np.ndarray, y: np.ndarray, raw_ls: np.ndarray, raw_os: float, raw_noise: float, lb: float, max_iter: int):
    n, dx = X.shape
    p = np.concatenate([raw_ls, [raw_os, raw_noise]]).astype(np.float64)
    m = np.zeros_like(p)
    v = np.zeros_like(p)
    g = np.zeros_like(p)
    eye = np.eye(n)
    di = np.arange(n)
    for step in range(1, max_iter + 1):
        ls = _softplus(p[:dx])
        s = float(_softplus(p[dx]))
        noise = float(_softplus(p[dx + 1])) + lb
        # unitless squared distances as gpytorch computes them (centred quadratic expansion)
        Z = X / ls
        Z = Z - Z.mean(0, keepdims=True)
        zn = (Z * Z).sum(1)
        usd_d = None
        if dx == 1:
            usd = -2.0 * (Z @ Z.T) + zn[:, None] + zn[None, :]
        else:
            usd_d = Z[:, None, :] - Z[None, :, :]
            usd_d = usd_d * usd_d
            usd = -2.0 * (Z @ Z.T) + zn[:, None] + zn[None, :]
        usd[di, di] = 0.0
        np.maximum(usd, 0.0, out=usd)
        R = np.exp(-0.5 * usd)
        A = s * R
        A[di, di] += noise
        L, info = dpotrf(A, lower=1, clean=1)
        if info != 0:
            return None
        alpha, info = dpotrs(L, y, lower=1)
        if info != 0:
            return None
        Ainv, info = dpotri(L, lower=1)
        if info != 0:
            return None
        Ainv = np.tril(Ainv) + np.tril(Ainv, -1).T
        G = (Ainv - np.outer(alpha, alpha)) / (2.0 * n)        # d loss / d A
        GR = G * R
        if dx == 1:
            g[0] = s * float((GR * usd).sum()) / ls[0]
        else:
            g[:dx] = s * np.einsum("ij,ijd->d", GR, usd_d) / ls
        g[:dx] *= _dsoftplus(p[:dx])
        g[dx] = float(GR.sum()) * float(_dsoftplus(p[dx]))
        g[dx + 1] = float(np.trace(G)) * float(_dsoftplus(p[dx + 1]))
        if not np.all(np.isfinite(g)):
            return None
        # torch.optim.Adam (single-tensor form)
        m += (g - m) * (1.0 - _B1)
        v *= _B2
        v += (1.0 - _B2) * g * g
        bc1 = 1.0 - _B1 ** step
        bc2 = 1.0 - _B2 ** step
        denom = np.sqrt(v) / math.sqrt(bc2) + _EPS
        p -= (_LR / bc1) * m / denom
    if not np.all(np.isfinite(p)):
        return None
    return _softplus(p[:dx]), float(_softplus(p[dx])), float(_softplus(p[dx + 1])) + lb


def fit_scale_rbf_hyper_fast(X: torch.Tensor, y: torch.Tensor, *, noise: float, lengthscale_init=1.0,
                             variance_init: float = 0.1, max_iter: int = 80):
    """Drop-in replacement for ``delta_gp.fit_scale_rbf_gpytorch_hyper`` (same signature and return type)."""
    STATS["calls"] += 1
    try:
        if X.dtype != torch.float64 or X.dim() != 2 or X.shape[0] < 1:
            raise ValueError("unsupported input")
        dx = int(X.shape[1])
        raw_ls, raw_os, raw_noise, lb = _raw_init(lengthscale_init, variance_init, noise, dx, X.dtype)
        Xn = X.detach().cpu().numpy().astype(np.float64, copy=True)
        yn = y.detach().reshape(-1).cpu().numpy().astype(np.float64, copy=True)
        res = _fit_numpy(Xn, yn, raw_ls.copy(), raw_os, raw_noise, lb, int(max_iter))
    except Exception:
        res = None
    if res is None:
        STATS["fallbacks"] += 1
        return _ORIG(X, y, noise=noise, lengthscale_init=lengthscale_init, variance_init=variance_init, max_iter=max_iter)
    ls, var, nz = res
    return _dg.GPyTorchScaleRBFHyperSpec(
        lengthscale=torch.as_tensor(ls, dtype=X.dtype, device=X.device).reshape(-1).clone(),
        variance=float(var),
        noise=max(float(nz), 1e-8),
    )


def _targets():
    import importlib
    mods = []
    for name in ("calib.restart_bocpd_rolled_cusum_260324_gpytorch", "calib.restart_bocpd_debug_260115_gpytorch"):
        try:
            mods.append(importlib.import_module(name))
        except Exception:
            pass
    return mods


def install() -> int:
    """Rebind the fit in the repository modules that call it.  Returns the number of rebinds."""
    if _PATCHED:
        return len(_PATCHED)
    for mod in _targets():
        if getattr(mod, "fit_scale_rbf_gpytorch_hyper", None) is _ORIG:
            setattr(mod, "fit_scale_rbf_gpytorch_hyper", fit_scale_rbf_hyper_fast)
            _PATCHED.append(mod)
    return len(_PATCHED)


def uninstall() -> None:
    while _PATCHED:
        setattr(_PATCHED.pop(), "fit_scale_rbf_gpytorch_hyper", _ORIG)


def compare(X: torch.Tensor, y: torch.Tensor, **kw) -> Dict[str, float]:
    """Relative differences between the gpytorch fit and the fast fit on one data set."""
    a = _ORIG(X, y, **kw)
    b = fit_scale_rbf_hyper_fast(X, y, **kw)
    rel = lambda u, w: float(abs(u - w) / max(abs(u), 1e-300))
    return dict(ls=max(rel(float(u), float(w)) for u, w in zip(a.lengthscale.reshape(-1), b.lengthscale.reshape(-1))),
                var=rel(a.variance, b.variance), noise=rel(a.noise, b.noise))
