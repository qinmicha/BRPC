"""Fast theta screen in higher dimensions (version "v4.4 dim screen"; docs fragment "v4.4 dim screen").  Run from the
repository root with the project's interpreter:

    python -m calib.recall.dim_screen --dx 5 --dtheta 2 --seeds 1020 --phase reset --json out.json
    python -m calib.recall.dim_screen --dx 2 --dtheta 2 --batch grow --s2 floor nofloor --cov vol mean
    python -m calib.recall.dim_screen --real plant0 --seeds 1020 --json out.json         (calib/recall/dim_real.py)
    python -m calib.recall.dim_screen --check_theta --dx 5 --dtheta 5 --seeds 1020 1021  (theta* identifiability)
    python -m calib.recall.dim_screen --real plant1-replay --s2 floor --horizon 6 --borrow all   (v4.5 borrow rules)

The screen of calib/recall/quick_theta_screen.py (known segment boundaries, hard decisions, theta only) for inputs
x in [0, 1]^dx and a calibration parameter theta in [0, 3]^dtheta, with a pluggable problem (simulator, truth, theta
box; ``AddSinFamily`` below, the PlantSim adapter in dim_real.py).  Everything is computed here; nothing of
quick_theta_screen / theta_fuse_pf / multiregime is imported (the case (1, 1) reproduces their arithmetic, checked by
calib/recall/test_dim_screen.py).

Problem family AddSinFamily(dx, dtheta) (dtheta <= dx).  Input coordinate j belongs to theta group k(j) = j mod dtheta
(n_k coordinates, w_k = n_k / dx).  With s(theta) = (1 - cos 5 theta) / (5 theta) = E sin(5 theta X) and
nu(a) = (cos a - 1) / a^2 + sin(a) / a = E X cos(a X), X ~ U[0, 1]:
    y_sim(x, theta) = (1/sqrt dx) sum_j [sin(5 theta_k(j) x_j) + 5 x_j] + (1/dx - 1/sqrt dx) sum_j [s(theta_k(j)) + 2.5]
    f(x; phi)       = (1/sqrt dx) sum_j [a1 x_j cos(a2_k(j) x_j) + a3 x_j] + (1/dx - 1/sqrt dx) sum_j [a1 nu(a2_k(j)) + a3/2]
phi = (a1, a2 in R^dtheta, a3 = 5); noise sd 0.2.  The second sums are constants in x (theta-dependent intercepts): they
replace the mean of every coordinate's term, so an additive function h(x) = (1/sqrt dx) sum_j [h_j(x_j) - E h_j] +
(1/dx) sum_j E h_j has under X ~ U[0, 1]^dx
    E h = mean_j E h_j,   Var h = mean_j Var h_j,   ||h||^2 = (mean_j E h_j)^2 + mean_j Var h_j      (normalisation)
i.e. exactly the mean and variance of ONE coordinate's term when all coordinates carry the same function.  Hence:
  * (dx, dtheta) = (1, 1) is the 1-D problem of multiregime (y_sim = sin(5 theta x) + 5x, f = a1 x cos(a2 x) + 5x);
  * signal sd over x, discrepancy norm ||f - y_sim(theta*)|| and the distance between two regimes' curves are the 1-D
    numbers when the groups share a2, and of the same size otherwise (the stream line prints the medians);
  * every (dx, 1) case has the 1-D objective, so theta* and the regime distances are those of the 1-D regime.
Regimes: a1 ~ U[1.5, 3]; per group b0_k ~ U[5, 9.5], b1_k = b0_k + U[-1, 1]; a2_k(s) = b0_k + (b1_k - b0_k) s / 29 at
phase s (multiregime's draws in its order for group 0: b0, a1, b1; groups k >= 1 after it).  K = 10 regimes (8 at
pairwise mean-curve distance >= 0.25, 2 confusable partners: every b shifted by +-0.3), the transition structure,
segment lengths 8..20, phases and the 80 segments of multiregime.make_stream.  Batches ("design H with a fixed batch
size"): N = 20 (--batch fixed) or N = 20 dx (--batch grow); with probability 1/2 the window is [0, 1]^dx, else every
coordinate j gets [c_j, c_j + 0.5], c_j uniform on {0, 0.25, 0.5}; inputs a Latin hypercube in the window (coordinate
j: lo_j + (hi_j - lo_j)(pi_j(i) + U_ij) / N, pi_j a random permutation).  For (1, 1) every draw is multiregime's, so the
stream equals make_stream(seed, MRConfig(design="H", batch_sizes_H=(20,))) bit for bit (test).

theta* (calibration target of a batch): the L2 projection on the full input domain,
    J(theta) = ||f - y_sim(theta)||^2 = (sum_k w_k m_k(theta_k))^2 + sum_k w_k V_k(theta_k),
    g_k(x; theta_k) = a1 x cos(a2_k x) - sin(5 theta_k x),  m_k = E g_k,  V_k = Var g_k  (1-D means over 401 points),
minimised over the grid THG^dtheta (spacing 0.001, multiregime's grid).  dtheta = 1: multiregime.theta_star's
arithmetic.  dtheta > 1: exact coordinate descent on the grid (each coordinate set to its exact grid minimiser given
the others, until nothing changes) from 2^dtheta starts (the 2 best local minima of every group's own 1-D objective)
plus 32 Sobol starts; the best end point is theta*.  Identifiability: gap_rel = (J_2 - J_1) / J_1 with J_2 the best
local minimum farther than 0.05 from theta*_k of the profile J(theta_k | theta*_{-k}), smallest over k (dtheta = 1: of J
itself; inf without such a minimum); n_distinct = distinct end points of the starts (max-abs distance > 0.05).
--check_theta compares with brute force on the full grid (dtheta <= 2) and with 512 more starts (dtheta > 2).

Mean curves (generalised fingerprint.Fingerprinter): tempered weights w(theta) ~ exp(-0.1 SSE(theta) / (2 0.2^2)) on a
theta set (dtheta = 1: 301-point grid; else 4096 scrambled Sobol points) plus a GP discrepancy with an ADDITIVE SE
kernel sum_j (0.5 / dx) exp(-(u_j - u_j')^2 / (2 0.15^2)) on 12 support points per coordinate (the projected-process
fit of the Fingerprinter per coordinate block; dx = 1 is the Fingerprinter).  mu_b is evaluated on a FIXED point set P:
scrambled Sobol (seed 4242, --n_eval points, default 64) in [0, 1]^dx (--eval sobol) or the 50 midpoints of
multiregime (--eval mid, dx = 1 only: then mu_b = fingerprints() to rounding).  e(i, j) = mean_P (mu_i - mu_j)^2.

Search (the method; tuned file alt e0.45): at the query t = tau + n - 1, n = 1..horizon (3), entrances a of closed
segments with a + m - 1 <= segment end (m = 6); D^2(a) = mean_{r < n} e(tau + r, a + r); Q = {D^2 <= eps^2},
eps = 0.45; weights softmax(-beta n D^2) on Q (beta = 1), the top 32 with q >= 1e-4 (driver.select_q).
Sources: distance (the retained set; fires when Q is not empty), all (every candidate, equal weights; fires with the
distance rule, as quick_theta_screen), all-always (the same at every query with candidates; where both fire, all and
all-always have the same prior and generator, so they are computed once), flat (U[0, 3]^dtheta = the local learner),
carry (one filter over the whole stream, the usual transition across the segment boundaries, no reset; default for the
real streams).  A source that does not fire counts with the flat estimate.
Response scale of the mean curves (--mc_scale): c = S_1D / S_problem for real problems (auto), 1 for this family;
S^2 = mean over the evaluation points of Var_theta y_sim(x, theta), theta ~ U(box) (response_S); y and y_sim are
multiplied by c in the mean curves only.

Particle fuser ThetaPF (theta_fuse_pf.ParticleThetaFuser in dtheta dimensions; dtheta = 1 reproduces it draw for draw):
  likelihood  log L_t(theta) = -alpha_t SSE_t(theta) / (2 s_t^2),
  s_t^2 (--s2):  floor      max(0.2^2, min SSE_t / N_t)  (the fuser's rule)
                 nofloor    min SSE_t / N_t
                 nofloor-df min SSE_t / (N_t - dtheta)
     min SSE_t: dtheta = 1 the 1201-point grid on [0, 3] (the fuser's); dtheta > 1 the 1201-point grid per coordinate,
     exact coordinate descent from the 4 best of 512 Sobol points (on the grid);
  alpha_t = c_t ** kappa (--kappa 4; inf = gate), coverage of the batch's window (--cov):
                 vol   c_t = prod_j (hi_j - lo_j)          mean  c_t = mean_j (hi_j - lo_j)
     (dx = 1: both = the window length = quarters / 4 of v4.2 for design H; none: alpha_t = 1);
  transition T = product over coordinates of the 1-D kernel: per coordinate, with prob 1 - h a Gaussian step sd q_k
     truncated to [lo_k, hi_k], with prob h a uniform jump (independently per coordinate), q_k = 0.05 (hi_k - lo_k) / 3,
     h = 0.02;  T(theta, theta') = prod_k [(1 - h) phi((theta'_k - theta_k) / q_k) / (q_k Z_k) + h / (hi_k - lo_k)];
  history: bootstrap filter over the closed segment from M Latin-hypercube draws of the box, FFBSm smoother with the
     product density (O(M^2 dtheta) per batch; the density matrix in float32 for dtheta > 1, in row blocks above M = 4096
     (dtheta = 1: float64, row blocks above M = 2048));
  query: prior (1 - 0.02) sum_a q_a s_a + 0.02 U(box), M_query particles by one systematic draw (--M_query; default
     65536 for dtheta >= 2, M for dtheta = 1), filter over tau..t; estimate = posterior mean after batch t; ESS / M_query
     after batch tau and after t is recorded.  The first likelihood is evaluated once per distinct particle (the
     borrowed part repeats history particles).  dtheta > 1: the particle likelihoods use the simulator in float32
     (ysim32; sums in float64; log-likelihood error below 2e-4).
  Common random numbers: one generator per (seed, stream number, t) for every source and variant of a query, and one
  more (tag 713) for the coordinates k >= 1 of the flat component (its number of draws depends on the source); every
  variant's fuser has the same seed; the carry filter has its own generator (tag 714), the same for every variant.
Variants (--s2 x --cov) share the stream, the mean curves and the selections; variants with identical likelihoods (the
same s_t^2 and alpha_t for every batch: floor = nofloor when the floor never binds, vol = mean at dx = 1) are computed
once (the JSON marks the copy with alias_of).  Errors: per query |est_k - theta*_k|; MAE = mean over coordinates, RMSE = sqrt(mean over coordinates).
Match diagnostics (evaluation only): candidates of the current true regime (n_same) and how many fall in Q
(n_same_in), other regimes in Q (n_diff_in), weight of the retained set on the true regime (wtrue).

Borrow rules (v4.5 "when to borrow", --borrow RULE ...; calib/recall/dim_borrow.py): evaluated at every query beside the
sources, with the same generators (default off: without --borrow nothing changes).  --horizon must stay <= m (= 6);
--real_batch other than 4 gives the stream label the suffix [B<rows>] and so its own random numbers.  --borrow v52: the
v5.2 "negative transfer" rules (borrow_rules.RULES_V52), which also record the segments without any candidate.
v5.3 diagnostic (docs/notes/v53_spec.md; with --real): --row_split, --split_id and --response (other batches of the same
rows, synthetic responses: dim_real.py), --calib (the posterior and entrance laws against the truth: dim_borrow.py).
v5.4 (docs/notes/v54_spec.md; PlantSim only): --emu_intercept, a frozen emulator intercept c (dim_real.emu_intercept, from
simulator rows only): y_sim + c wherever the simulator enters a likelihood (lik_sim: ThetaPF.loglik, so the history filters,
smoothers, queries and the carry filter; min SSE and so s_t^2; the borrow rules' filters, predictive values, projections and
forecasts), never in the mean curves of retrieval (MeanCurves, response_S); c in real_info and the header.  The label, and so
every random number, is that of the run without it.  Off (default): nothing changes.
v5.5 (docs/notes/v55_spec.md; PlantSim only): --row_split v55 (the cross-fitting rows: calibration blocks, screening order and
chunks of dim_real.py) and --emu_corr VERSION (needs v55): d(theta) = a clip((theta - 12) / 3, 0, 1) at each particle's theta in
minutes, a frozen from the calibration rows of the version's levels (dim_real.emu_corr); lik_sim adds d(TH) [M, 1] to y_sim
[M, N] wherever c of v5.4 acts (the same paths), never in retrieval, the true-curve distances, the transition or the floor.
Refused with --emu_intercept (kept off) and --retrieval_only.  The label, and so every random number, is that of the run
without it; V0 (a = 0) is that run number for number.  real_info: v55 (rows) and emu_corr (a, rbar, N, rows).
v5.7 (docs/notes/v57_spec.md; PlantSim only): --emu_corr_form v57 (needs --emu_corr; default v55 = the v5.5 correction, number
for number): d(theta) = a h(theta), h(theta) = (theta / 20) clip((theta - 12) / 3, 0, 1) at each particle's theta in minutes, in
the same paths as v5.5's d (lik_sim through PlantProblem.corr); a = sign(b) max(|b| - tau, 0) from the same calibration rows
(dim_real.v57_estimate: b the least-squares coefficient of h, tau from the per-level residual sd).  real_info emu_corr: form
v57, a, b, tau, S, N, per level n, s, h, rows.
v5.12 (docs/notes/v512_spec.md; PlantSim only): --row_split v512 --panels CSV (the fresh panels: dim_real.make_panel_stream,
calib/recall/panels_v512.py; the stream seed picks the panel, the delivered file only with the study's seeds and split ids);
--emu_corr VERSION with it needs --emu_corr_form v57 (v5.7's estimator on the panel's calibration rows).  Without --row_split
v512 nothing changes (--panels alone is refused).  real_info: v512 (panel, rows) and emu_corr.
Checks: python -m calib.recall.test_dim_screen, test_dim_borrow, test_dim_borrow_v52, test_v53, test_v54, test_v55, test_v57, test_v512.  Summary: python -m
calib.recall.dim_summarize --dir <folder>; borrow rules: python -m calib.recall.dim_borrow_summarize --dir <folder>.
"""
from __future__ import annotations

import argparse
import json
import math
import os
import sys
import time
import zlib
from dataclasses import asdict, dataclass, field
from pathlib import Path
from types import SimpleNamespace
from typing import Dict, List, Optional, Sequence

import numpy as np
from scipy.linalg import cho_factor, cho_solve
from scipy.special import logsumexp, ndtr, ndtri
from scipy.stats import qmc

ROOT = Path(__file__).resolve().parents[2]
VERSION = "v4.4 dim screen"
TUNED = "figs/recall/s02/v4o/tuned_v4o.json"
L_FULL = 30
SIGMA = 0.2
XG = np.linspace(0.0, 1.0, 401)
THG = np.linspace(0.0, 3.0, 3001)
GRID_J = 50
GRID = (np.arange(GRID_J) + 0.5) / GRID_J
GRID_H = np.full(GRID_J, 1.0 / GRID_J)
SQRT2PI = math.sqrt(2.0 * math.pi)
TAG = 0x4449              # seed component of the fuser streams of this module
T_FILTER = 712            # tag of a query's generator (quick_theta_screen's value)
T_FLAT = 713              # tag of the generator of the flat component's coordinates k >= 1 (dtheta > 1)
T_CARRY = 714             # tag of the carry-over filter's generator
M_QUERY_HD = 65536        # default query particle count for dtheta >= 2 (dtheta = 1: the history's M)
SOBOL_EVAL_SEED = 4242
SOBOL_TH_SEED = 4243
SOBOL_START_SEED = 4244
S2_MODES = ("floor", "nofloor", "nofloor-df")
COV_MODES = ("vol", "mean", "none")
SOURCES = ("distance", "all", "all-always", "flat")
ALL_SOURCES = SOURCES + ("carry",)
CASES = ((1, 1), (2, 1), (2, 2), (5, 1), (5, 2), (5, 5))
_U_MAX = np.nextafter(1.0, 0.0)


# ------------------------------------------------------------------------------------------------ settings
def load_settings(path: str = TUNED, alt: str = "e0.45") -> dict:
    """The search and fuser settings of the tuned file (quick_theta_screen.load_settings, copied)."""
    p = Path(path)
    if not p.is_file() and not p.is_absolute():
        p = ROOT / path
    d = json.loads(p.read_text(encoding="utf-8"))
    a = next(x for x in d["alt"] if x["name"] == alt)
    tf = d["tf"]
    return dict(tuned=str(path), alt=alt, sigma_eps=float(d["sigma_eps"]), eps=float(a["eps"]), beta=float(a["beta"]),
                m=int(a["m"]), q=float(tf["q"]), h=float(tf["h"]), wflat=float(tf["wflat"]))


def sobol(d: int, n: int, seed: int) -> np.ndarray:
    """n scrambled Sobol points in [0, 1)^d (fixed seed; n a power of 2 keeps the balance)."""
    import warnings
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        return qmc.Sobol(d, scramble=True, seed=seed).random(n)


# ------------------------------------------------------------------------------------------------ problem family
def mu_sin(th) -> np.ndarray:
    """E sin(5 theta X), X ~ U[0, 1] (0 at theta = 0)."""
    z = 5.0 * np.asarray(th, float)
    zs = np.where(np.abs(z) > 1e-12, z, 1.0)
    return np.where(np.abs(z) > 1e-12, (1.0 - np.cos(zs)) / zs, 0.0)


def nu_xcos(a) -> np.ndarray:
    """E X cos(a X), X ~ U[0, 1] (1/2 at a = 0)."""
    a = np.asarray(a, float)
    s = np.where(np.abs(a) > 1e-8, a, 1.0)
    return np.where(np.abs(a) > 1e-8, (np.cos(s) - 1.0) / s ** 2 + np.sin(s) / s, 0.5)


class AddSinFamily:
    """The additive, variance-normalised embedding of the 1-D problem (module text)."""
    kind = "synthetic"
    unit = "theta"

    def __init__(self, dx: int, dth: int, sigma: float = SIGMA):
        if not (1 <= dth <= dx):
            raise ValueError(f"need 1 <= dtheta <= dx (dx={dx}, dtheta={dth})")
        self.dx, self.dth = int(dx), int(dth)
        self.groups = np.arange(self.dx) % self.dth
        self.n_k = np.bincount(self.groups, minlength=self.dth).astype(float)
        self.w_k = self.n_k / self.dx
        self.cs = 1.0 / math.sqrt(self.dx)
        self.ci = 1.0 / self.dx - 1.0 / math.sqrt(self.dx)
        self.lo = np.zeros(self.dth)
        self.hi = np.full(self.dth, 3.0)
        self.sigma = float(sigma)          # noise sd inside the mean curve's likelihood (FPConfig.sigma)
        self.sigma_floor = float(sigma)    # floor of s_t^2 (variant "floor")
        self.err_scale = 1.0
        self.name = f"addsin{self.dx}x{self.dth}"
        self._S = None
        self._ysim_g = None

    # ---- simulator and truth
    def ysim(self, X, TH) -> np.ndarray:
        """y_sim at inputs X [N, dx] for parameters TH [M, dtheta] -> [M, N]."""
        X = np.asarray(X, float).reshape(-1, self.dx)
        TH = np.asarray(TH, float).reshape(-1, self.dth)
        if self.dx == 1:            # the fuser's arithmetic exactly
            th, x = TH[:, 0], X[:, 0]
            return np.sin(5.0 * th[:, None] * x[None, :]) + 5.0 * x[None, :]
        out = np.zeros((TH.shape[0], X.shape[0]))
        for j in range(self.dx):
            out += np.sin(5.0 * TH[:, self.groups[j]][:, None] * X[:, j][None, :])
        out += 5.0 * X.sum(1)[None, :]
        out *= self.cs
        out += self.ci * (mu_sin(TH) @ self.n_k + 2.5 * self.dx)[:, None]
        return out

    def ysim32(self, X, TH) -> np.ndarray:
        """ysim in float32 [M, N] for the particle likelihoods at dtheta > 1 (arguments 5 theta x <= 15: absolute
        error about 1e-6 per term; the fuser sums the squared residuals in float64)."""
        X = np.asarray(X, float).reshape(-1, self.dx)
        TH = np.asarray(TH, float).reshape(-1, self.dth)
        f32 = np.float32
        T32 = TH.astype(f32)
        X5 = (5.0 * X).astype(f32)
        out = np.zeros((TH.shape[0], X.shape[0]), f32)
        tmp = np.empty_like(out)
        for j in range(self.dx):
            np.multiply(T32[:, self.groups[j]][:, None], X5[:, j][None, :], out=tmp)
            np.sin(tmp, out=tmp)
            out += tmp
        out *= f32(self.cs)
        out += (self.cs * 5.0 * X.sum(1)).astype(f32)[None, :]
        out += (self.ci * (mu_sin(TH) @ self.n_k + 2.5 * self.dx)).astype(f32)[:, None]
        return out

    def parts(self, X, grid: np.ndarray):
        """y_sim = trend(X) + sum_k P_k(X, theta_k): P_k on the grid [G, N] per group and trend [N] (dx > 1)."""
        X = np.asarray(X, float).reshape(-1, self.dx)
        P = []
        for k in range(self.dth):
            js = np.flatnonzero(self.groups == k)
            v = np.zeros((len(grid), X.shape[0]))
            for j in js:
                v += np.sin(5.0 * grid[:, None] * X[:, j][None, :])
            P.append(self.cs * v + (self.ci * self.n_k[k] * mu_sin(grid))[:, None])
        trend = self.cs * 5.0 * X.sum(1) + self.ci * 2.5 * self.dx
        return P, trend

    def truth(self, X, phi) -> np.ndarray:
        a1, a2, a3 = phi
        X = np.asarray(X, float).reshape(-1, self.dx)
        a2 = np.asarray(a2, float).reshape(-1)
        if self.dx == 1:            # multiregime.eta exactly
            x = X[:, 0]
            return a1 * x * np.cos(a2[0] * x) + a3 * x
        out = np.zeros(X.shape[0])
        for j in range(self.dx):
            x = X[:, j]
            out += a1 * x * np.cos(a2[self.groups[j]] * x) + a3 * x
        out *= self.cs
        out += self.ci * float(np.sum(a1 * nu_xcos(a2[self.groups]) + 0.5 * a3))
        return out

    def to_unit(self, X) -> np.ndarray:
        return np.asarray(X, float).reshape(-1, self.dx)

    # ---- theta*
    def _tables(self):
        if self._S is None:
            self._S = np.sin(5.0 * np.outer(THG, XG))            # [3001, 401]
            self._S_m = self._S.mean(1)
            self._S_m2 = (self._S ** 2).mean(1)
        return self._S

    def comp_mv(self, a1: float, a2k: float):
        """m_k(theta) and V_k(theta) on THG of g_k = a1 x cos(a2_k x) - sin(5 theta x) (means over XG)."""
        S = self._tables()
        c = a1 * XG * np.cos(a2k * XG)
        m = c.mean() - self._S_m
        eg2 = (c * c).mean() - 2.0 * (S @ c) / len(XG) + self._S_m2
        return m, eg2 - m * m

    def theta_star(self, phi, n_rand: int = 32, n_loc: int = 2, brute: bool = False) -> tuple:
        """(theta* [dtheta], info): grid minimiser of J (module text); info: J1, gap_rel, d12, n_distinct."""
        a1, a2, a3 = phi
        a2 = np.asarray(a2, float).reshape(-1)
        if self.dth == 1:
            if self._ysim_g is None:
                self._ysim_g = np.sin(5.0 * np.outer(THG, XG)) + 5.0 * XG[None, :]
            f = a1 * XG * np.cos(a2[0] * XG) + a3 * XG
            Jg = ((self._ysim_g - f[None, :]) ** 2).mean(1)        # multiregime.theta_star's arithmetic
            i1 = int(Jg.argmin())
            loc = np.flatnonzero(np.r_[True, Jg[1:] < Jg[:-1]] & np.r_[Jg[:-1] < Jg[1:], True])
            far = loc[np.abs(THG[loc] - THG[i1]) > 0.05]
            J1 = float(Jg[i1])
            info = dict(J1=J1, gap_rel=float((Jg[far].min() - J1) / J1) if len(far) else float("inf"),
                        d12=float(np.abs(THG[far[np.argmin(Jg[far])]] - THG[i1])) if len(far) else 0.0,
                        n_distinct=int(1 + len(far)))
            return np.array([float(THG[i1])]), info
        mv = [self.comp_mv(a1, float(a2[k])) for k in range(self.dth)]
        m = np.array([x[0] for x in mv])
        V = np.array([x[1] for x in mv])
        w = self.w_k
        starts = []
        loc_k = []
        for k in range(self.dth):
            e = V[k] + m[k] ** 2
            loc = np.flatnonzero(np.r_[True, e[1:] < e[:-1]] & np.r_[e[:-1] < e[1:], True])
            loc_k.append(loc[np.argsort(e[loc])][:n_loc])
        mesh = np.meshgrid(*loc_k, indexing="ij")
        starts.append(np.stack([g.reshape(-1) for g in mesh], 1))
        if n_rand:
            starts.append(np.minimum((sobol(self.dth, n_rand, SOBOL_START_SEED) * len(THG)).astype(int), len(THG) - 1))
        idx = np.concatenate(starts, 0)
        idx = coord_descent(idx, m, V, w)
        Jv = (np.einsum("k,sk->s", w, m[np.arange(self.dth)[None, :], idx]) ** 2
              + np.einsum("k,sk->s", w, V[np.arange(self.dth)[None, :], idx]))
        o = np.argsort(Jv, kind="stable")
        best = idx[o[0]]
        dist_ = [np.abs(THG[idx[i]] - THG[best]).max() for i in o]
        far = [i for i, dd in zip(o, dist_) if dd > 0.05]
        J1 = float(Jv[o[0]])
        # profile gaps: for every coordinate k, the best local minimum of J(theta_k | theta*_{-k}) farther than 0.05
        # from theta*_k (the 1-D definition along each coordinate); gap_rel = the smallest over k
        gbest, dbest = float("inf"), 0.0
        mb, vb = m[np.arange(self.dth), best], V[np.arange(self.dth), best]
        for k in range(self.dth):
            B = w @ mb - w[k] * mb[k]
            C = w @ vb - w[k] * vb[k]
            Jk = (B + w[k] * m[k]) ** 2 + C + w[k] * V[k]
            loc = np.flatnonzero(np.r_[True, Jk[1:] < Jk[:-1]] & np.r_[Jk[:-1] < Jk[1:], True])
            fk = loc[np.abs(THG[loc] - THG[best[k]]) > 0.05]
            if len(fk):
                i2 = fk[np.argmin(Jk[fk])]
                gk = float((Jk[i2] - J1) / J1)
                if gk < gbest:
                    gbest, dbest = gk, float(abs(THG[i2] - THG[best[k]]))
        info = dict(J1=J1, gap_rel=gbest, d12=dbest,
                    n_distinct=int(1 + len({tuple(np.round(THG[idx[i]], 2)) for i in far})))
        if brute and self.dth == 2:
            Jb = (w[0] * m[0][:, None] + w[1] * m[1][None, :]) ** 2 + w[0] * V[0][:, None] + w[1] * V[1][None, :]
            ib = np.unravel_index(int(Jb.argmin()), Jb.shape)
            info.update(brute=[float(THG[ib[0]]), float(THG[ib[1]])], J_brute=float(Jb[ib]))
        return THG[best].astype(float), info

    def disc_signal(self, phi, th) -> tuple:
        """(||f - y_sim(theta)||, sd over x of y_sim(theta)) under U[0, 1]^dx (1-D means over XG)."""
        a1, a2, a3 = phi
        a2 = np.asarray(a2, float).reshape(-1)
        th = np.asarray(th, float).reshape(-1)
        mm = vv = sv = 0.0
        for k in range(self.dth):
            g = a1 * XG * np.cos(a2[k] * XG) - np.sin(5.0 * th[k] * XG)
            s = np.sin(5.0 * th[k] * XG) + 5.0 * XG
            mm += self.w_k[k] * g.mean()
            vv += self.w_k[k] * g.var()
            sv += self.w_k[k] * s.var()
        return float(math.sqrt(mm * mm + vv)), float(math.sqrt(sv))


def coord_descent(idx: np.ndarray, m: np.ndarray, V: np.ndarray, w: np.ndarray, max_sweeps: int = 200) -> np.ndarray:
    """Exact coordinate descent of J = (sum_k w_k m_k[i_k])^2 + sum_k w_k V_k[i_k] on the grid, vectorised over the
    starts idx [S, d] (grid indices)."""
    idx = np.array(idx, int)
    d = idx.shape[1]
    ar = np.arange(d)[None, :]
    for _ in range(max_sweeps):
        changed = False
        for k in range(d):
            mk = m[ar, idx]
            vk = V[ar, idx]
            B = mk @ w - w[k] * mk[:, k]
            C = vk @ w - w[k] * vk[:, k]
            Jk = (B[:, None] + w[k] * m[k][None, :]) ** 2 + C[:, None] + w[k] * V[k][None, :]
            new = Jk.argmin(1)
            if (new != idx[:, k]).any():
                changed = True
                idx[:, k] = new
        if not changed:
            break
    return idx


# ------------------------------------------------------------------------------------------------ streams
@dataclass
class DimCfg:
    dx: int = 1
    dth: int = 1
    K: int = 10
    rho_s: float = 0.25
    p_struct: float = 0.9
    n_segments: int = 80
    len_min: int = 8
    len_max: int = 20
    phase_mode: str = "reset"
    min_sep: float = 0.25
    n_confusable: int = 2
    confusable_shift: float = 0.3
    batch_sizes: tuple = (20,)
    p_full: float = 0.5
    width: float = 0.5
    starts: tuple = (0.0, 0.25, 0.5)
    b0_lo: float = 5.0
    b0_hi: float = 9.5


@dataclass
class DimRegime:
    a1: float
    b0: np.ndarray
    b1: np.ndarray
    a3: float = 5.0
    confusable_with: int = -1

    def phi(self, s: float):
        return (self.a1, self.b0 + (self.b1 - self.b0) * s / (L_FULL - 1), self.a3)


def regime_curve(r: DimRegime) -> np.ndarray:
    """Per group, the 1-D component averaged over the phases on GRID, a3 x included ([dtheta, 50]; dtheta = 1:
    multiregime._mean_curve)."""
    return np.array([np.mean([r.a1 * GRID * np.cos(r.phi(s)[1][k] * GRID) + r.a3 * GRID for s in range(L_FULL)], axis=0)
                     for k in range(len(r.b0))])


def regime_dist(c1: np.ndarray, c2: np.ndarray, w: np.ndarray) -> float:
    """L2(U[0, 1]^dx) distance of two regimes' mean curves (normalisation of the module text; dtheta = 1: _l2)."""
    d = c1 - c2
    if d.shape[0] == 1:
        return float(np.sqrt((d[0] ** 2) @ GRID_H))
    e = d.mean(1)
    v = (d * d).mean(1) - e * e
    return float(math.sqrt(max(float((w @ e) ** 2 + w @ v), 0.0)))


def sample_regimes(cfg: DimCfg, fam: AddSinFamily, rng: np.random.Generator) -> List[DimRegime]:
    n_base = cfg.K - cfg.n_confusable
    regs: List[DimRegime] = []
    curves = []
    tries = 0
    while len(regs) < n_base:
        tries += 1
        if tries > 200000:
            raise RuntimeError("could not sample separated regimes; lower min_sep")
        b0 = rng.uniform(cfg.b0_lo, cfg.b0_hi)
        a1 = rng.uniform(1.5, 3.0)
        b1 = b0 + rng.uniform(-1.0, 1.0)
        b0v, b1v = [b0], [b1]
        for _ in range(1, cfg.dth):
            c0 = rng.uniform(cfg.b0_lo, cfg.b0_hi)
            b0v.append(c0)
            b1v.append(c0 + rng.uniform(-1.0, 1.0))
        r = DimRegime(a1=a1, b0=np.array(b0v), b1=np.array(b1v))
        c = regime_curve(r)
        if all(regime_dist(c, c2, fam.w_k) >= cfg.min_sep for c2 in curves):
            regs.append(r)
            curves.append(c)
    partners = rng.choice(n_base, size=cfg.n_confusable, replace=False)
    for p in partners:
        base = regs[int(p)]
        sh = cfg.confusable_shift * (1.0 if rng.random() < 0.5 else -1.0)
        new = DimRegime(a1=base.a1, b0=base.b0 + sh, b1=base.b1 + sh, confusable_with=int(p))
        base.confusable_with = len(regs)
        regs.append(new)
    return regs


def make_dim_stream(seed: int, cfg: DimCfg, fam: Optional[AddSinFamily] = None, th_kw: Optional[dict] = None):
    """One stream (module text).  Batches: x [N, dx], y, f, seg, reg, phase, phi, th [dtheta], N, lo [dx], hi [dx]."""
    fam = fam or AddSinFamily(cfg.dx, cfg.dth)
    rng_s = np.random.default_rng([seed, 11])
    regs = sample_regimes(cfg, fam, rng_s)
    K = len(regs)
    structured = np.zeros(K, bool)
    structured[rng_s.choice(K, size=int(round(cfg.rho_s * K)), replace=False)] = True
    successor = np.array([int(rng_s.choice([j for j in range(K) if j != k])) for k in range(K)])
    seq = [int(rng_s.integers(K))]
    for _ in range(cfg.n_segments - 1):
        k = seq[-1]
        others = [j for j in range(K) if j != k]
        if structured[k] and rng_s.random() < cfg.p_struct:
            seq.append(int(successor[k]))
        else:
            seq.append(int(rng_s.choice(others)))
    lens = rng_s.integers(cfg.len_min, cfg.len_max + 1, size=cfg.n_segments)
    rng_p = np.random.default_rng([seed, 23])
    s0s = [int(rng_p.integers(0, L_FULL - int(L) + 1)) for L in lens]
    if cfg.phase_mode == "reset":
        s0s = [0] * cfg.n_segments
    elif cfg.phase_mode != "random":
        raise ValueError(cfg.phase_mode)
    rng_d = np.random.default_rng([seed, 37, 1, 0 if cfg.phase_mode == "reset" else 1])
    segments, batches, seen = [], [], set()
    th_cache: Dict = {}
    t = 0
    for k, (reg, L, s0) in enumerate(zip(seq, lens, s0s)):
        segments.append(dict(reg=reg, s0=s0, len=int(L), tau=t, revisit=reg in seen))
        seen.add(reg)
        for j in range(int(L)):
            s = s0 + j
            phi = regs[reg].phi(s)
            if (reg, s) not in th_cache:
                th_cache[(reg, s)] = fam.theta_star(phi, **(th_kw or {}))
            N = int(rng_d.choice(list(cfg.batch_sizes)))
            if rng_d.random() < cfg.p_full:
                lo, hi = np.zeros(cfg.dx), np.ones(cfg.dx)
            else:
                cs = np.array([float(rng_d.choice(list(cfg.starts))) for _ in range(cfg.dx)])
                lo, hi = cs, cs + cfg.width
            x = np.empty((N, cfg.dx))
            for d in range(cfg.dx):
                xd = lo[d] + (hi[d] - lo[d]) * (np.arange(N) + rng_d.random(N)) / N
                rng_d.shuffle(xd)
                x[:, d] = xd
            f = fam.truth(x, phi)
            y = f + SIGMA * rng_d.standard_normal(N)
            batches.append(dict(x=x, y=y, f=f, seg=k, reg=reg, phase=s, phi=phi, th=th_cache[(reg, s)][0],
                                N=N, lo=lo, hi=hi, n_in_seg=j + 1))
            t += 1
    curves = [regime_curve(r) for r in regs]
    D = np.array([[regime_dist(a, b, fam.w_k) for b in curves] for a in curves])
    return SimpleNamespace(cfg=cfg, seed=seed, fam=fam, regimes=regs, segments=segments, batches=batches,
                           regime_dist=D, th_info=th_cache, label=f"{fam.name}", semi_synthetic=False)


def coverage(b: dict, mode: str) -> float:
    """c_t of a batch: vol = prod_j (hi_j - lo_j), mean = mean_j (hi_j - lo_j), none = 1 (windows on [0, 1])."""
    if mode == "none" or b.get("lo") is None:
        return 1.0
    L = np.asarray(b["hi"], float) - np.asarray(b["lo"], float)
    return float(np.prod(L)) if mode == "vol" else float(np.mean(L))


# ------------------------------------------------------------------------------------------------ mean curves
class MeanCurves:
    """Generalised fingerprint.Fingerprinter (module text)."""

    def __init__(self, prob, P: np.ndarray, eta_theta: float = 0.1, eta_delta: float = 1.0, k_var: float = 0.5,
                 k_ls: float = 0.15, n_support: int = 12, n_theta: int = 301, n_theta_hd: int = 4096, scale: float = 1.0):
        self.prob = prob
        self.c = float(scale)          # response scale c: y, y_sim and the noise sd multiplied by c (1 = off)
        self.eta_theta, self.eta_delta, self.k_var, self.k_ls = eta_theta, eta_delta, k_var, k_ls
        lo, hi = np.asarray(prob.lo, float), np.asarray(prob.hi, float)
        if prob.dth == 1:
            self.TH = np.linspace(lo[0], hi[0], n_theta)[:, None]
        else:
            self.TH = lo + (hi - lo) * sobol(prob.dth, n_theta_hd, SOBOL_TH_SEED)
        self.dx = prob.dx
        self.Z = np.linspace(0.0, 1.0, n_support)
        self.KZZ = self.k1(self.Z, self.Z) + 1e-8 * np.eye(n_support)
        self.KZZc = cho_factor(self.KZZ)
        self.KZZinv = cho_solve(self.KZZc, np.eye(n_support))
        p = n_support
        self.P0inv = np.zeros((p * self.dx, p * self.dx))
        for j in range(self.dx):
            self.P0inv[j * p:(j + 1) * p, j * p:(j + 1) * p] = self.dx * self.KZZinv
        self.P = np.asarray(P, float)
        self.YSP = self.c * prob.ysim(self.P, self.TH)           # [n_theta, J]
        self.GP = self.G(prob.to_unit(self.P))                   # [J, p dx]

    def k1(self, a, b):
        return self.k_var * np.exp(-0.5 * (np.asarray(a)[:, None] - np.asarray(b)[None, :]) ** 2 / self.k_ls ** 2)

    def G(self, U: np.ndarray) -> np.ndarray:
        return np.hstack([cho_solve(self.KZZc, self.k1(self.Z, U[:, j])).T for j in range(self.dx)])

    def mean(self, x, y) -> np.ndarray:
        prob = self.prob
        nv = (self.c * prob.sigma) ** 2
        y = self.c * np.asarray(y, float).reshape(-1)
        Ys = self.c * prob.ysim(x, self.TH)
        lw = -self.eta_theta * ((y[None, :] - Ys) ** 2).sum(1) / (2 * nv)
        w = np.exp(lw - logsumexp(lw))
        U = prob.to_unit(x)
        G = self.G(U)
        s = 1.0 / self.dx
        p = len(self.Z)
        R = nv * np.eye(len(y))
        for j in range(self.dx):
            Gj = G[:, j * p:(j + 1) * p]
            R += s * (self.k1(U[:, j], U[:, j]) - Gj @ self.k1(self.Z, U[:, j]))
        Rc = cho_factor(0.5 * (R + R.T))
        Cinv = self.P0inv + self.eta_delta * G.T @ cho_solve(Rc, G)
        C = np.linalg.inv(0.5 * (Cinv + Cinv.T))
        mbar = C @ (self.eta_delta * G.T @ cho_solve(Rc, y - w @ Ys))
        return w @ self.YSP + self.GP @ mbar


def eval_points(prob, kind: str, n: int) -> np.ndarray:
    if hasattr(prob, "eval_points"):
        return prob.eval_points(n)
    if kind == "mid":
        if prob.dx != 1:
            raise ValueError("--eval mid is the 1-D midpoint grid (dx = 1 only)")
        return GRID[:, None].copy()
    return sobol(prob.dx, n, SOBOL_EVAL_SEED)


def response_S(prob, P: np.ndarray, n_theta: int = 301, n_theta_hd: int = 4096) -> float:
    """Response scale of a problem from its simulator, theta box and evaluation points only:
    S^2 = mean over P of Var_theta[y_sim(x, theta)], theta ~ U(box) (dtheta = 1: the 301-point grid of the box;
    else 4096 scrambled Sobol points, the mean-curve theta set)."""
    lo, hi = np.asarray(prob.lo, float), np.asarray(prob.hi, float)
    if prob.dth == 1:
        TH = np.linspace(lo[0], hi[0], n_theta)[:, None]
    else:
        TH = lo + (hi - lo) * sobol(prob.dth, n_theta_hd, SOBOL_TH_SEED)
    return float(math.sqrt(prob.ysim(np.asarray(P, float), TH).var(0).mean()))


def s_1d(n_eval: int = 64) -> float:
    """S of the 1-D synthetic problem (AddSinFamily(1, 1), its default 64 Sobol evaluation points): 0.6135."""
    fam = AddSinFamily(1, 1)
    return response_S(fam, eval_points(fam, "sobol", n_eval))


def mc_scale_for(prob, P: np.ndarray, mode: str) -> tuple:
    """(c, S_problem, S_1D).  mode auto: c = S_1D / S_problem for a real problem (the rule fixed in advance: the
    synthetic eps, beta and k_var then act on responses of the 1-D problem's size), 1 for the synthetic family;
    mode '1' (or any number): that c."""
    S_p = response_S(prob, P)
    S1 = s_1d()
    if mode == "auto":
        c = S1 / S_p if getattr(prob, "kind", "") != "synthetic" else 1.0
    else:
        c = float(mode)
    return float(c), S_p, S1


# ------------------------------------------------------------------------------------------------ particle fuser
def norm_w(lw: np.ndarray) -> np.ndarray:
    m = lw.max()
    if m == -np.inf:
        return np.full(len(lw), 1.0 / len(lw))
    w = np.exp(lw - m)
    return w / w.sum()


def ess(w: np.ndarray) -> float:
    return float(1.0 / np.dot(w, w))


def systematic(w: np.ndarray, M: int, u0: float) -> np.ndarray:
    c = np.cumsum(w)
    c = c / c[-1]
    u = np.minimum((u0 + np.arange(M)) / M, _U_MAX)
    return np.minimum(np.searchsorted(c, u, side="right"), len(w) - 1)


def systematic_pos(w: np.ndarray, v: np.ndarray) -> np.ndarray:
    c = np.cumsum(w)
    c = c / c[-1]
    return np.minimum(np.searchsorted(c, np.minimum(v, _U_MAX), side="right"), len(w) - 1)


def lik_sim(prob, X, TH, f32: bool = False) -> np.ndarray:
    """The simulator of every likelihood and of min SSE: y_sim(X, TH) + c + d(TH) [M, N], c = prob.intercept (v5.4
    --emu_intercept), d = prob.corr(TH) where prob.corr_a is not 0 (v5.5 --emu_corr: one value per row of TH, i.e. per
    particle, added to all N observations; v5.7 --emu_corr_form v57: its shape a h(theta)); both absent or 0: y_sim itself,
    number for number.  f32: prob.ysim32 (dtheta > 1).  The mean curves of retrieval call prob.ysim, without c and d."""
    ys = prob.ysim32(X, TH) if f32 else prob.ysim(X, TH)
    c = float(getattr(prob, "intercept", 0.0))
    a = float(getattr(prob, "corr_a", 0.0))
    if not c and not a:
        return ys
    if c:
        ys = ys + (np.float32(c) if f32 else c)
    if a:
        d = np.asarray(prob.corr(TH), float).reshape(-1, 1)          # [M, 1]: broadcast over the observations
        ys = ys + (d.astype(np.float32) if f32 else d)
    return ys


def min_sse(prob, X, y, G: int = 1201, n_start: int = 512, n_best: int = 4) -> float:
    """min over theta of SSE_t (module text), with the intercept of lik_sim."""
    if hasattr(prob, "min_sse"):
        return prob.min_sse(X, y)
    y = np.asarray(y, float).reshape(-1)
    lo, hi = float(prob.lo[0]), float(prob.hi[0])
    grid = np.linspace(lo, hi, G)
    if prob.dth == 1:
        ys = lik_sim(prob, X, grid[:, None])
        return float(((y[None, :] - ys) ** 2).sum(1).min())
    if float(getattr(prob, "corr_a", 0.0)):
        raise ValueError("the theta-dependent correction d(theta) (v5.5) is for a 1-D theta with its own min_sse")
    P, trend = prob.parts(X, grid)
    c = float(getattr(prob, "intercept", 0.0))
    if c:
        trend = trend + c
    st = np.minimum((sobol(prob.dth, n_start, SOBOL_START_SEED) * G).astype(int), G - 1)
    pred = trend[None, :] + sum(P[k][st[:, k]] for k in range(prob.dth))
    sse = ((y[None, :] - pred) ** 2).sum(1)
    idx = st[np.argsort(sse)[:n_best]].copy()
    pred = trend[None, :] + sum(P[k][idx[:, k]] for k in range(prob.dth))
    for _ in range(100):
        changed = False
        for k in range(prob.dth):
            base = pred - P[k][idx[:, k]]
            cand = ((y[None, None, :] - base[:, None, :] - P[k][None, :, :]) ** 2).sum(2)     # [n_best, G]
            new = cand.argmin(1)
            if (new != idx[:, k]).any():
                changed = True
                idx[:, k] = new
            pred = base + P[k][idx[:, k]]
        if not changed:
            break
    return float(((y[None, :] - pred) ** 2).sum(1).min())


def s2_value(mode: str, mse: float, N: int, d: int, floor2: float) -> float:
    """s_t^2 of a batch under the rule mode (module text); floor2 = the floor's sigma^2."""
    if mode == "floor":
        return max(floor2, float(mse) / N)
    if mode == "nofloor":
        return max(float(mse) / N, 1e-12)
    return max(float(mse) / max(N - d, 1), 1e-12)


class ThetaPF:
    """Particle theta fuser in dtheta dimensions (module text).  dtheta = 1 is ParticleThetaFuser draw for draw."""

    def __init__(self, prob, sigma_floor: float, s2_mode: str = "floor", q: float = 0.05, hazard: float = 0.02,
                 M: int = 1024, seed: Sequence[int] = (0,)):
        if s2_mode not in S2_MODES:
            raise ValueError(s2_mode)
        self.prob = prob
        self.d = int(prob.dth)
        self.lo = np.asarray(prob.lo, float).reshape(-1)
        self.hi = np.asarray(prob.hi, float).reshape(-1)
        self.q = float(q) * ((self.hi - self.lo) / 3.0)      # [0, 3]: exactly q
        self.h = float(hazard)
        self.s2f = float(sigma_floor) ** 2
        self.s2_mode = s2_mode
        self.M = int(M)
        self.rng = np.random.default_rng([int(v) for v in seed])
        self.data: list = []
        self.smo: Dict[int, tuple] = {}
        self.hist_ess: List[float] = []
        self.seconds = 0.0

    def s2_of(self, mse: float, N: int) -> float:
        return s2_value(self.s2_mode, mse, N, self.d, self.s2f)

    def add_batch(self, x, y, mse: float, alpha: float = 1.0) -> None:
        x = np.asarray(x, float)
        y = np.asarray(y, float).reshape(-1)
        if alpha == 0.0:
            self.data.append(None)
        else:
            self.data.append((x, y, self.s2_of(mse, len(y)), float(alpha)))

    def loglik(self, t: int, th: np.ndarray) -> np.ndarray:
        d = self.data[t]
        if d is None:
            return np.zeros(len(th))
        x, y, s2, a = d
        if self.d > 1 and hasattr(self.prob, "ysim32"):    # float32 simulator (2-4x faster sines); sums in float64
            r = y.astype(np.float32)[None, :] - lik_sim(self.prob, x, th, f32=True)
            sse = (r * r).sum(1, dtype=np.float64)
            return (a * (-0.5 * sse / s2)) if a != 1.0 else (-0.5 * sse / s2)
        r = y[None, :] - lik_sim(self.prob, x, th)
        if a != 1.0:
            return a * (-0.5 * (r * r).sum(1) / s2)
        return -0.5 * (r * r).sum(1) / s2

    def move(self, th: np.ndarray, rng: np.random.Generator) -> np.ndarray:
        M, d = th.shape
        u = rng.random((M, d))
        jump = rng.random((M, d)) < self.h
        v = rng.random((M, d))
        lo, hi, q = self.lo[None, :], self.hi[None, :], self.q[None, :]
        a = ndtr((lo - th) / q)
        b = ndtr((hi - th) / q)
        new = np.clip(th + q * ndtri(a + u * (b - a)), lo, hi)
        return np.where(jump, lo + (hi - lo) * v, new)

    def trans_pdf(self, A: np.ndarray, B: np.ndarray) -> np.ndarray:
        """T(A_i, B_j) [len(A), len(B)], product over coordinates.  dtheta > 1: float32, in place (3.6 times faster at
        M = 1024, dtheta = 5; relative error of the smoothing weights about 1e-5); dtheta = 1: the fuser's float64."""
        if self.d > 1:
            return self._trans_pdf32(A, B)
        out = None
        for k in range(self.d):
            q, lo, hi = self.q[k], self.lo[k], self.hi[k]
            a = A[:, k]
            Z = ndtr((hi - a) / q) - ndtr((lo - a) / q)
            dd = (B[None, :, k] - a[:, None]) / q
            g = np.exp(-0.5 * dd * dd)
            g *= ((1.0 - self.h) / (q * SQRT2PI) / Z)[:, None]
            g += self.h / (hi - lo)
            out = g if out is None else out * g
        return out

    def _trans_pdf32(self, A: np.ndarray, B: np.ndarray) -> np.ndarray:
        out = None
        f32 = np.float32
        for k in range(self.d):
            q, lo, hi = self.q[k], self.lo[k], self.hi[k]
            a = A[:, k]
            Z = ndtr((hi - a) / q) - ndtr((lo - a) / q)
            g = B[None, :, k].astype(f32) - a[:, None].astype(f32)
            g *= f32(1.0 / q)
            np.square(g, out=g)
            g *= f32(-0.5)
            np.exp(g, out=g)
            g *= ((1.0 - self.h) / (q * SQRT2PI) / Z).astype(f32)[:, None]
            g += f32(self.h / (hi - lo))
            if out is None:
                out = g
            else:
                out *= g
        return out

    def _start(self, rng, M: int) -> np.ndarray:
        th = np.empty((M, self.d))
        for k in range(self.d):
            base = np.arange(M) if k == 0 else rng.permutation(M)
            th[:, k] = self.lo[k] + (self.hi[k] - self.lo[k]) * (base + rng.random(M)) / M
        return th

    def close_segment(self, s: int, e: int) -> None:
        t0 = time.perf_counter()
        rng, M = self.rng, self.M
        th = self._start(rng, M)
        F = [(th, norm_w(self.loglik(s, th)))]
        for b in range(s + 1, e + 1):
            th_p, w_p = F[-1]
            th = self.move(th_p[systematic(w_p, M, rng.random())], rng)
            F.append((th, norm_w(self.loglik(b, th))))
        self.hist_ess.extend(ess(w) / M for _, w in F)
        ws = F[-1][1]
        self.smo[e] = (F[-1][0], ws)
        blk = M if (M <= 2048 or (self.d > 1 and M <= 4096)) else 512    # float32 matrix of 4096^2: 64 MB
        for b in range(e - 1, s - 1, -1):
            th_b, w_b = F[b - s]
            th_n = F[b + 1 - s][0]
            if blk >= M:
                Tm = self.trans_pdf(th_b, th_n)
                den = w_b @ Tm
                ws = w_b * (Tm @ (ws / den))
            else:
                den = np.zeros(M)
                for i in range(0, M, blk):
                    den += w_b[i:i + blk] @ self.trans_pdf(th_b[i:i + blk], th_n)
                r = ws / den
                acc = np.empty(M)
                for i in range(0, M, blk):
                    acc[i:i + blk] = self.trans_pdf(th_b[i:i + blk], th_n) @ r
                ws = w_b * acc
            ws = ws / ws.sum()
            self.smo[b] = (th_b, ws)
        self.seconds += time.perf_counter() - t0

    def prior_sample(self, ents, qs, w_flat: float, flat_only: bool, M: int, rng: np.random.Generator,
                     rng_flat: Optional[np.random.Generator] = None, return_keys: bool = False):
        """M particles from (1 - w_flat) sum_a q_a s_a + w_flat U(box) by one systematic draw (one uniform from rng).
        Coordinates k >= 1 of the uniform part are random permutations of the stratified positions, drawn from rng_flat
        (dtheta > 1; their number of draws depends on the source, so they must not come from rng, whose later draws
        are the filter's: common random numbers across sources).  dtheta = 1 draws nothing else (the fuser's draws).
        return_keys: also an int64 key per particle, equal keys = the same history particle (filter_from evaluates the
        first likelihood once per distinct particle: M_query >> M copies the history particles)."""
        comps = [] if flat_only else [((1.0 - float(w_flat)) * float(qa), k, self.smo[int(a)])
                                      for k, (a, qa) in enumerate(zip(ents, qs))]
        comps.append((1.0 if flat_only else float(w_flat), len(ents), None))
        comps = [c for c in comps if c[0] > 0.0]
        cw = np.cumsum([c[0] for c in comps])
        cw = cw / cw[-1]
        u = (rng.random() + np.arange(M)) / M
        out = np.empty((M, self.d))
        key = np.empty(M, np.int64)
        lo_c = 0.0
        for j, ((_, k, sm), hi_c) in enumerate(zip(comps, cw)):
            sel = (u >= lo_c) & (u < hi_c) if j < len(comps) - 1 else (u >= lo_c)
            if sel.any():
                v = (u[sel] - lo_c) / (hi_c - lo_c)
                if sm is None:
                    out[sel, 0] = self.lo[0] + (self.hi[0] - self.lo[0]) * v
                    for kk in range(1, self.d):
                        rp = rng if rng_flat is None else rng_flat
                        out[sel, kk] = self.lo[kk] + (self.hi[kk] - self.lo[kk]) * rp.permutation(v)
                    key[sel] = (len(comps) + 1) * (1 << 40) + np.flatnonzero(sel)
                else:
                    idx = systematic_pos(sm[1], v)
                    out[sel] = sm[0][idx]
                    key[sel] = j * (1 << 40) + idx
            lo_c = hi_c
        return (out, key) if return_keys else out

    def filter_from(self, th0: np.ndarray, tau: int, t: int, rng: np.random.Generator, keys=None):
        th = th0
        if keys is None:
            w = norm_w(self.loglik(tau, th))
        else:                                   # equal keys = equal rows: the same numbers, once per distinct row
            _, first, inv = np.unique(keys, return_index=True, return_inverse=True)
            w = norm_w(self.loglik(tau, th[first])[inv.reshape(-1)])
        e0 = ess(w)
        e_min = e0
        for s in range(tau + 1, t + 1):
            th = self.move(th[systematic(w, len(th), rng.random())], rng)
            w = norm_w(self.loglik(s, th))
            e_min = min(e_min, ess(w))
        return th, w, dict(ess0=e0 / len(th), ess_end=ess(w) / len(th), ess_min=e_min / len(th))


# ------------------------------------------------------------------------------------------------ search
def select_q(s: np.ndarray, inQ: np.ndarray, max_ent: int = 32, q_floor: float = 1e-4):
    """driver.select_q with qw = softmax (copied)."""
    sq = s[inQ] - s[inQ].max()
    q = np.exp(sq)
    q /= q.sum()
    order = np.argsort(-q)[:max_ent]
    keep = order[q[order] >= q_floor]
    if keep.size == 0:
        keep = order[:1]
    return q, keep, q[keep] / q[keep].sum()


def response_rank(D2: np.ndarray, inQ: np.ndarray, q) -> np.ndarray:
    """oracle.response_rank (copied): Q in the order of -q, then the rest by D2."""
    pq = np.flatnonzero(inQ)
    if q is not None and len(pq):
        pq = pq[np.argsort(-q)]
    rest = np.flatnonzero(~inQ)
    rest = rest[np.argsort(D2[rest], kind="stable")]
    order = np.concatenate([pq, rest]).astype(int)
    rank = np.empty(len(D2), int)
    rank[order] = np.arange(len(D2))
    return rank


def rule(D2: np.ndarray, n: int, S: dict):
    inQ = D2 <= S["eps"] ** 2
    if not inQ.any():
        return None, response_rank(D2, inQ, None), inQ
    q, keep, qsel = select_q(-S["beta"] * n * D2, inQ)
    return dict(pos=np.flatnonzero(inQ)[keep], w=qsel, k=len(qsel)), response_rank(D2, inQ, q), inQ


def variant_name(s2: str, cov: str) -> str:
    return f"{s2}|{cov}"


def stream_number(label: str, seed: int, phase: str, extra: str = "") -> int:
    return zlib.crc32(repr((VERSION, label, int(seed), phase, extra)).encode())


def screen_stream(st, S: dict, M: int = 1024, horizon: int = 3, s2_modes=("floor",), cov_modes=("mean",),
                  kappa: float = 4.0, eval_kind: str = "sobol", n_eval: int = 64, seed: Optional[int] = None,
                  phase: str = "", sid_extra: str = "", sources: Sequence[str] = SOURCES,
                  M_query: Optional[int] = None, mc_scale: str = "auto", borrow=None) -> dict:
    """Every query of one stream for every variant (module text); returns the record written to the JSON.
    M = history particles (filter + FFBSm of closed segments), M_query = particles of a query's filter and of the
    carry-over filter (default M; the CLI's default is 65536 for dtheta >= 2).  borrow: a dim_borrow.Borrow (the v4.5
    rules, record key "borrow"; None = off)."""
    if horizon > S["m"]:
        raise ValueError(f"--horizon {horizon} > m = {S['m']}: the last aligned batch of an entrance would leave its "
                         "closed window (the current segment's first batch for horizon m + 1)")
    t0 = time.perf_counter()
    prob = st.fam
    seed = int(st.seed if seed is None else seed)
    Mq = int(M if M_query is None else M_query)
    T = len(st.batches)
    secs = {}
    P = eval_points(prob, eval_kind, n_eval)
    c_mc, S_prob, S1 = mc_scale_for(prob, P, str(mc_scale))
    mc = MeanCurves(prob, P, scale=c_mc)
    mu = np.array([mc.mean(b["x"], b["y"]) for b in st.batches])
    secs["mean_curves"] = time.perf_counter() - t0
    t1 = time.perf_counter()
    mse = (np.array([min_sse(prob, b["x"], b["y"]) for b in st.batches]) if s2_modes
           else np.full(T, np.nan))                           # retrieval only: no fuser, no s_t^2
    secs["min_sse"] = time.perf_counter() - t1
    th_star = np.array([np.asarray(b["th"], float).reshape(-1) for b in st.batches])
    reg = np.array([int(b["reg"]) for b in st.batches])
    sid = stream_number(st.label, seed, phase, sid_extra)
    # variants: one fuser per distinct likelihood (s2 rule, alpha path); all fusers share the seed (common numbers)
    variants, fusers, alias = [], {}, {}
    for s2 in s2_modes:
        for cv in cov_modes:
            c = np.array([coverage(b, cv) for b in st.batches])
            if math.isinf(kappa):
                al = np.where(c >= 1.0, 1.0, 0.0)
            else:
                al = np.where(c >= 1.0, 1.0, c ** float(kappa))
            s2v = np.array([s2_value(s2, mse[b], st.batches[b]["N"], prob.dth, prob.sigma_floor ** 2) for b in range(T)])
            key = (s2v.tobytes(), al.tobytes())       # identical likelihoods (e.g. a floor that never binds) share a fuser
            name = variant_name(s2, cv)
            variants.append(dict(name=name, s2=s2, cov=cv, kappa=kappa, alpha_partial_mean=float(al[c < 1].mean()) if (c < 1).any() else 1.0))
            if key in alias:
                alias[name] = alias[key]
                continue
            alias[key] = name
            alias[name] = name
            fusers[name] = (ThetaPF(prob, prob.sigma_floor, s2, q=S["q"], hazard=S["h"], M=M, seed=(seed, TAG, sid, M)), al)
    # queries
    eligible: List[int] = []
    Q = {k: [] for k in ("visit", "n", "t", "tau", "seg", "n_cand", "k", "wtrue", "has", "n_same", "n_same_in",
                         "n_diff_in", "d2_same_min", "d2_diff_min")}
    R = {name: {p: dict(mae=[], rmse=[], ess0=[], ess_end=[]) for p in sources} for name in fusers}
    # carry-over baseline: one filter over the whole stream per variant (flat start at batch 0, then resample, move with
    # the usual transition and reweight at every batch; no reset at segment boundaries), its own generator (the same
    # for every variant); the estimate after batch t answers the query at t
    carry = {name: dict(rng=np.random.default_rng([seed, sid, T_CARRY]), t=-1, th=None, w=None, est={}, ess={})
             for name in fusers} if "carry" in sources else {}

    def carry_to(c, pf, t):
        while c["t"] < t:
            b = c["t"] + 1
            if b == 0:
                th = pf._start(c["rng"], Mq)
            else:
                th = pf.move(c["th"][systematic(c["w"], Mq, c["rng"].random())], c["rng"])
            w = norm_w(pf.loglik(b, th))
            c["th"], c["w"], c["t"] = th, w, b
            c["est"][b] = w @ th
            c["ess"][b] = ess(w) / Mq

    if borrow is not None:
        borrow.setup(st=st, S=S, mc=mc, mse=mse, seed=seed, sid=sid, Mq=Mq, fusers=fusers)
    t2 = time.perf_counter()
    for seg in st.segments:
        tau, end = seg["tau"], seg["tau"] + seg["len"] - 1
        for name, (pf, al) in fusers.items():
            for b in range(tau, end + 1):
                bb = st.batches[b]
                pf.add_batch(bb["x"], bb["y"], mse[b], float(al[b]))
        if eligible:
            ents = np.asarray(eligible, int)
            for n in range(1, min(horizon, seg["len"]) + 1):
                t = tau + n - 1
                r = np.arange(n)
                ia = (ents[:, None] + r[None, :])
                ic = tau + r
                D2 = ((mu[ia] - mu[ic][None, :, :]) ** 2).mean(2).mean(1)
                g, grank, inQ = rule(D2, n, S)
                same = reg[ents] == reg[t]
                Q["visit"].append("rev" if seg["revisit"] else "first")
                Q["n"].append(n); Q["t"].append(int(t)); Q["tau"].append(int(tau)); Q["seg"].append(int(seg_index(st, tau)))
                Q["n_cand"].append(int(len(ents))); Q["k"].append(int(g["k"]) if g else 0)
                Q["n_same"].append(int(same.sum())); Q["n_same_in"].append(int((same & inQ).sum()))
                Q["n_diff_in"].append(int((~same & inQ).sum()))
                Q["d2_same_min"].append(float(D2[same].min()) if same.any() else float("nan"))
                Q["d2_diff_min"].append(float(D2[~same].min()) if (~same).any() else float("nan"))
                if g:
                    sel_same = same[g["pos"]]
                    Q["wtrue"].append(float(g["w"] @ sel_same)); Q["has"].append(float(sel_same.any()))
                else:
                    Q["wtrue"].append(float("nan")); Q["has"].append(float("nan"))
                order_all = np.argsort(grank, kind="stable")
                for name, (pf, al) in fusers.items():
                    same_all = None          # all and all-always: the same prior and generator -> the same numbers
                    for p in sources:
                        if p in ("all", "all-always") and same_all is not None:
                            if p == "all" and not g:
                                _skip(R[name][p]); continue
                            for kk, vv in same_all.items():
                                R[name][p][kk].append(vv)
                            continue
                        if p == "carry":
                            c = carry[name]
                            carry_to(c, pf, t)
                            err = np.abs(c["est"][t] - th_star[t]) * prob.err_scale
                            R[name][p]["mae"].append(float(err.mean()))
                            R[name][p]["rmse"].append(float(math.sqrt((err ** 2).mean())))
                            R[name][p]["ess0"].append(c["ess"][tau]); R[name][p]["ess_end"].append(c["ess"][t])
                            continue
                        if p == "flat":
                            a, w, fo = [], [], True
                        elif p == "distance":
                            if not g:
                                _skip(R[name][p]); continue
                            a, w, fo = ents[g["pos"]], g["w"], False
                        elif p == "all":
                            if not g:
                                _skip(R[name][p]); continue
                            a, w, fo = ents[order_all], np.full(len(ents), 1.0 / len(ents)), False
                        elif p == "all-always":
                            a, w, fo = ents[order_all], np.full(len(ents), 1.0 / len(ents)), False
                        else:
                            raise ValueError(p)
                        rng = np.random.default_rng([seed, sid, int(t), T_FILTER])
                        rng_flat = np.random.default_rng([seed, sid, int(t), T_FLAT])
                        th0, keys = pf.prior_sample(a, w, S["wflat"], fo or len(a) == 0, Mq, rng, rng_flat=rng_flat,
                                                    return_keys=True)
                        th, wt, dg = pf.filter_from(th0, tau, t, rng, keys=keys)
                        est = wt @ th
                        err = np.abs(est - th_star[t]) * prob.err_scale
                        R[name][p]["mae"].append(float(err.mean()))
                        R[name][p]["rmse"].append(float(math.sqrt((err ** 2).mean())))
                        R[name][p]["ess0"].append(dg["ess0"]); R[name][p]["ess_end"].append(dg["ess_end"])
                        if p in ("all", "all-always"):
                            same_all = {kk: R[name][p][kk][-1] for kk in ("mae", "rmse", "ess0", "ess_end")}
                if borrow is not None:
                    borrow.query(fusers, ents, n, tau, t, D2, g, same, th_star[t])
        elif borrow is not None and borrow.v52:         # v5.2 rules: the local estimate, outside this record's queries
            borrow.no_history(fusers, tau, min(horizon, seg["len"]), "rev" if seg["revisit"] else "first")
        if end + 1 < T:
            for name, (pf, al) in fusers.items():
                pf.close_segment(tau, end)
            eligible.extend(range(tau, end - S["m"] + 2))
            if borrow is not None and borrow.calib:
                borrow.entrance_laws(fusers, tau, range(tau, end - S["m"] + 2))
    secs["fusers_and_queries"] = time.perf_counter() - t2
    secs["history"] = {name: pf.seconds for name, (pf, al) in fusers.items()}
    res = {}
    for v in variants:
        src = alias[v["name"]]
        res[v["name"]] = dict(R[src], alias_of=src if src != v["name"] else None,
                              hist_ess=_ess_stats(fusers[src][0].hist_ess))
    th_info = [dict(J1=i["J1"], gap_rel=i["gap_rel"], d12=i["d12"], n_distinct=i["n_distinct"])
               for (_, i) in getattr(st, "th_info", {}).values()]
    facts = stream_facts(st, mse)
    secs["total"] = time.perf_counter() - t0
    out = dict(version=VERSION, label=st.label, semi_synthetic=bool(getattr(st, "semi_synthetic", False)),
                seed=seed, phase=phase, sid=int(sid), T=T, n_segments=len(st.segments), dx=int(prob.dx),
                dth=int(prob.dth), unit=prob.unit, M=int(M), M_query=int(Mq), horizon=int(horizon), kappa=kappa,
                eval=eval_kind, n_eval=int(len(P)), sources=list(sources),
                mc_scale=dict(mode=str(mc_scale), c=c_mc, S_problem=S_prob, S_1D=S1),
                settings=S, variants=variants, queries=Q, res=res, theta_star_info=th_info, facts=facts, seconds=secs)
    if borrow is not None:
        out["borrow"] = borrow.result(variants, alias)
    return out


def seg_index(st, tau: int) -> int:
    return int(st.batches[tau]["seg"])


def _skip(d: dict) -> None:
    for k in d:
        d[k].append(float("nan"))


def _ess_stats(v) -> dict:
    v = np.asarray(v, float)
    if not v.size:
        return {}
    return dict(mean=float(v.mean()), q05=float(np.quantile(v, 0.05)), q50=float(np.median(v)), min=float(v.min()))


def stream_facts(st, mse) -> dict:
    """Evaluation-only facts of a stream: noise-free misfit and size numbers (synthetic family), revisit counts."""
    out = dict(n_regimes=int(len(set(s["reg"] for s in st.segments))),
               n_revisit_segments=int(sum(s["revisit"] for s in st.segments)),
               batch_N=sorted(set(int(b["N"]) for b in st.batches)),
               partial_share=float(np.mean([coverage(b, "mean") < 1.0 for b in st.batches])),
               s2_nofloor_median=float(np.median([m / b["N"] for m, b in zip(mse, st.batches)])))
    fam = st.fam
    if isinstance(fam, AddSinFamily):
        ds = [fam.disc_signal(b["phi"], b["th"]) for b in st.batches[::5]]
        out.update(disc_norm_median=float(np.median([d for d, _ in ds])), signal_sd_median=float(np.median([s for _, s in ds])))
        D = st.regime_dist
        off = D[~np.eye(len(D), dtype=bool)]
        out.update(regime_dist_min=float(off.min()), regime_dist_median=float(np.median(off)))
    return out


# ------------------------------------------------------------------------------------------------ checks
def check_theta(cases, seeds, n_seg: int = 20, out=sys.stdout) -> dict:
    """theta* identifiability: default optimiser vs brute force (dtheta <= 2) or 512 extra starts (dtheta > 2), and
    the gap of the second-best distinct minimum, over every (regime, phase) of the streams of the seeds."""
    res = {}
    for dx, dth in cases:
        fam = AddSinFamily(dx, dth)
        diffs, gaps, d12, nd, t_opt = [], [], [], [], []
        for seed in seeds:
            for phase in ("reset", "random"):
                cfg = DimCfg(dx=dx, dth=dth, n_segments=n_seg, phase_mode=phase)
                st = make_dim_stream(seed, cfg, fam)
                for (r, s), (th, info) in st.th_info.items():
                    phi = st.regimes[r].phi(s)
                    gaps.append(info["gap_rel"]); d12.append(info["d12"]); nd.append(info["n_distinct"])
                    if dth == 1:
                        continue
                    t0 = time.perf_counter()
                    th2, i2 = fam.theta_star(phi, n_rand=512, n_loc=3, brute=(dth == 2))
                    t_opt.append(time.perf_counter() - t0)
                    ref = np.array(i2["brute"]) if dth == 2 else th2
                    diffs.append(float(np.abs(ref - th).max()))
        g = np.asarray(gaps)
        gf = g[np.isfinite(g)]
        row = dict(n=len(g), max_abs_diff=float(max(diffs)) if diffs else 0.0,
                   share_diff=float(np.mean(np.asarray(diffs) > 1e-9)) if diffs else 0.0,
                   gap_lt_0p05=float(np.mean(g < 0.05)), gap_lt_0p2=float(np.mean(g < 0.2)),
                   gap_q05=float(np.quantile(gf, 0.05)) if gf.size else float("inf"),
                   gap_min=float(gf.min()) if gf.size else float("inf"),
                   gap_median=float(np.median(gf)) if gf.size else float("inf"),
                   share_no_second=float(np.mean(~np.isfinite(g))), d12_median=float(np.median(d12)),
                   share_several_endpoints=float(np.mean(np.asarray(nd) > 1)), seconds_big=float(np.mean(t_opt)) if t_opt else 0.0)
        res[f"{dx}x{dth}"] = row
        print(f"theta* ({dx},{dth}): {row['n']} (regime, phase); vs {'brute force' if dth == 2 else 'extra starts' if dth > 2 else '-'}: "
              f"max |diff| {row['max_abs_diff']:.4f} (share differing {row['share_diff']:.3f}); gap_rel min {row['gap_min']:.3f}, "
              f"q05 {row['gap_q05']:.3f}, median {row['gap_median']:.3f}, share < 0.05 / 0.2: {row['gap_lt_0p05']:.3f} / "
              f"{row['gap_lt_0p2']:.3f}; no second minimum {row['share_no_second']:.3f}; median distance of the 2nd minimum "
              f"{row['d12_median']:.3f}; several end points {row['share_several_endpoints']:.3f}", file=out, flush=True)
    return res


# ------------------------------------------------------------------------------------------------ main
def write_json_atomic(path: str, obj) -> None:
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_name(p.name + f".tmp{os.getpid()}")
    tmp.write_text(json.dumps(_clean(obj)), encoding="utf-8")
    os.replace(tmp, p)


def _clean(x):
    if isinstance(x, dict):
        return {str(k): _clean(v) for k, v in x.items()}
    if isinstance(x, (list, tuple)):
        return [_clean(v) for v in x]
    if isinstance(x, (np.floating, float)):
        v = float(x)
        return v if math.isfinite(v) else (None if math.isnan(v) else ("inf" if v > 0 else "-inf"))
    if isinstance(x, (np.integer,)):
        return int(x)
    if isinstance(x, np.ndarray):
        return _clean(x.tolist())
    return x


def brief(rec: dict) -> str:
    """One block of text per stream: MAE by source and variant, match facts, ESS."""
    Q = rec["queries"]
    vis = np.array(Q["visit"])
    k = np.array(Q["k"])
    mcs = rec.get("mc_scale", {})
    arm = rec.get("real_info") or {}
    ei, ec, v5 = arm.get("emu_intercept"), arm.get("emu_corr"), arm.get("v55")
    v12 = arm.get("v512")
    arm = ((f" row split {arm['row_split']}, id {arm['split_id']}, response {arm['response']}"
            + " [SYNTHETIC RESPONSE]" * arm["synthetic_response"]) if "row_split" in arm else "") + (
        f", emulator intercept c {ei['c']:+.6f} ({ei['source']})" if ei else "") + (
        f", calibration block {v5['cal_block']}" if v5 else "") + (
        f", panel {v12['panels']['panel_id']} ({v12['panels']['kind']}, sha256 {v12['panels']['sha256'][:12]}), calibration block "
        f"{v12['cal_block']}" if v12 else "") + (
        (f", emulator correction {ec['version']} (form v57): " + (
            f"a {ec['a']:+.6f} (b {ec['b']:+.6f}, tau {ec['tau']:.6f}, S {ec['S']:.4f}, N {ec['N']}, levels "
            f"{' '.join(map(str, ec['levels']))} min; {ec['shape']})" if ec["N"] else "none (a = 0)"))
         if ec and ec.get("form") == "v57" else
         (f", emulator correction {ec['version']}: " + (
             f"a {ec['a']:+.6f} (rbar {ec['rbar']:+.6f}, N {ec['N']}, levels {' '.join(map(str, ec['levels']))} min; "
             f"{ec['shape']})" if ec["N"] else "none (a = 0)")) if ec else "")
    lines = [f"{rec['label']} seed {rec['seed']} {rec['phase']}{arm}: T={rec['T']} segments={rec['n_segments']} queries={len(vis)} "
             f"(rev {int((vis == 'rev').sum())}); M history {rec['M']}, M query {rec.get('M_query', rec['M'])}; mean-curve "
             f"scale c {mcs.get('c', 1.0):.4f} (S {mcs.get('S_problem', float('nan')):.4f}, S_1D {mcs.get('S_1D', float('nan')):.4f}); "
             f"seconds {rec['seconds']['total']:.1f}"]
    for v in ("rev", "first"):
        s = vis == v
        if not s.any():
            continue
        ns, nsi = np.array(Q["n_same"])[s], np.array(Q["n_same_in"])[s]
        nd = np.array(Q["n_cand"])[s] - ns
        wt = np.array(Q["wtrue"], float)[s][k[s] > 0]
        lines.append(f"  retrieval {v:<5}: match rate {np.mean(k[s] > 0):.3f}, same-regime windows in Q "
                     f"{nsi.sum() / max(ns.sum(), 1):.3f}, other-regime windows in Q {np.array(Q['n_diff_in'])[s].sum() / max(nd.sum(), 1):.3f}, "
                     f"wtrue {wt.mean() if wt.size else float('nan'):.3f}")
    for v in rec["variants"]:
        r = rec["res"][v["name"]]
        flat = np.array(r["flat"]["mae"])
        parts, ep = [], []
        for p in ALL_SOURCES:
            if p not in r:
                continue
            e = np.array(r[p]["mae"], float)
            e = np.where(np.isfinite(e), e, flat)
            parts.append(f"{p} {e.mean():.4f}")
            e0 = np.array(r[p]["ess0"], float)
            e1 = np.array(r[p]["ess_end"], float)
            if np.isfinite(e0).any():
                ep.append(f"{p} {np.nanmedian(e0):.4f}/{np.nanmedian(e1):.4f}")
        al = f" (= {r['alias_of']})" if r.get("alias_of") else ""
        lines.append(f"  {v['name']:<16}{al} MAE " + ", ".join(parts))
        lines.append(f"  {'':<16} ESS/M_query median after batch tau / after t: " + ", ".join(ep) +
                     f"; history ESS/M mean {r['hist_ess'].get('mean', float('nan')):.3f}")
    return "\n".join(lines)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0], formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--dx", type=int, default=1)
    ap.add_argument("--dtheta", type=int, default=1)
    ap.add_argument("--batch", choices=("fixed", "grow"), default="fixed", help="N = batch_size, or batch_size * dx")
    ap.add_argument("--batch_size", type=int, default=20)
    ap.add_argument("--seeds", type=int, nargs="+", default=[1020])
    ap.add_argument("--phase", nargs="+", default=["reset"], help="reset and/or random (synthetic streams)")
    ap.add_argument("--n_segments", type=int, default=80)
    ap.add_argument("--particles", type=int, default=1024, help="history particles M (filter + FFBSm, O(M^2))")
    ap.add_argument("--M_query", default="auto",
                    help=f"particles of a query's filter and of the carry filter: auto = {M_QUERY_HD} for dtheta >= 2, M "
                         "for dtheta = 1; or a number")
    ap.add_argument("--mc_scale", default="auto",
                    help="response scale c of the mean curves: auto = S_1D / S_problem for real streams, 1 for the "
                         "synthetic family; or a number (1 = unscaled)")
    ap.add_argument("--horizon", type=int, default=3, help="queries n = 1..horizon of a segment (at most m = 6)")
    ap.add_argument("--s2", nargs="+", default=list(S2_MODES), choices=S2_MODES)
    ap.add_argument("--cov", nargs="+", default=None, choices=COV_MODES, help="default: vol mean (synthetic), none (real)")
    ap.add_argument("--kappa", type=float, default=4.0, help="alpha_t = c_t ** kappa (inf = gate)")
    ap.add_argument("--eval", dest="eval_kind", choices=("sobol", "mid"), default="sobol")
    ap.add_argument("--n_eval", type=int, default=64)
    ap.add_argument("--sources", nargs="+", default=None, choices=ALL_SOURCES,
                    help="default: distance all all-always flat (synthetic), + carry (real)")
    ap.add_argument("--real", default=None, help="dim_real stream: plant0, plant1, plant1-replay (rcam: refused)")
    ap.add_argument("--real_batch", type=int, default=4, help="PlantSim rows per batch (the runner's default 4)")
    ap.add_argument("--row_split", default="orig", help="v5.3, plant1 and plant1-replay: the batches from permuted rows of "
                    "each level: orig (off), hist, rev (plant1-replay at 20 rows), both; v5.5: v55 = the cross-fitting rows "
                    "(calibration block K mod 10, screening order of K, chunks of the v5.5 arms); v5.12: v512 = the fresh panels "
                    "(needs --panels); needs --split_id")
    ap.add_argument("--split_id", type=int, default=None, metavar="K", help="number of the row permutation / synthetic noise")
    ap.add_argument("--response", default="real", help="v5.3: real, or emu = y_sim at the true theta + 0.10 N(0, 1) "
                    "[SYNTHETIC RESPONSE]; needs --split_id")
    ap.add_argument("--calib", action="store_true", help="v5.3, with --real and --borrow: record the rules' posteriors and "
                    "the entrance laws against the truth (record key borrow / calib); changes no estimate")
    ap.add_argument("--emu_intercept", action="store_true", help="v5.4, PlantSim (--real) only: y_sim + c in every "
                    "likelihood and in min SSE, c frozen from the npz test rows inside the physical x box (--response emu: "
                    "from synthetic calibration errors of those rows, default_rng([55, K])); not in the mean curves")
    ap.add_argument("--emu_corr", default=None, metavar="VERSION",
                    help="v5.5, PlantSim with --row_split v55 only: y_sim + d(theta), d = a clip((theta - 12) / 3, 0, 1) "
                         "at each particle's theta (minutes), a from the calibration rows of the version's levels: V0 (none, "
                         "a = 0), V15, V20, V25, V30 (the other three upper levels), Vall (all four); every likelihood and min "
                         "SSE, not the mean curves; default off")
    ap.add_argument("--emu_corr_form", default="v55", metavar="FORM",
                    help="v5.7, with --emu_corr only: v55 (default, the v5.5 correction) or v57 = d(theta) = a h(theta), "
                         "h = (theta / 20) clip((theta - 12) / 3, 0, 1), a = sign(b) max(|b| - tau, 0) (dim_real.v57_estimate)")
    ap.add_argument("--panels", default=None, metavar="CSV",
                    help="v5.12, with --row_split v512 only: the panel file (verified against its manifest beside it; "
                         "calib/recall/panels_v512.py); the stream seed picks the panel")
    ap.add_argument("--tuned", default=TUNED)
    ap.add_argument("--json", default=None, help="write the record(s) here (atomic; one seed and phase per file)")
    ap.add_argument("--check_theta", action="store_true", help="theta* identifiability check only")
    ap.add_argument("--retrieval_only", action="store_true", help="mean curves and selections only (no fuser)")
    ap.add_argument("--borrow", nargs="+", default=None, metavar="RULE",
                    help="v4.5 borrow rules (calib/recall/dim_borrow.py): original strict:E accum:K accum-pool:K "
                         "mix:{log,logpt,sq}:A pred pred:nodelta pred+mix pred-chi:L pred-chi:L:sig ugate:P, or all "
                         "(16 rules); v5.2: flat pooled last wflat:W pmix:C sgate:K sgate:all oracle-switch oracle-cand, "
                         "or v52 (22 rules); default off")
    a = ap.parse_args(argv)
    if a.check_theta:
        check_theta([(a.dx, a.dtheta)], a.seeds, n_seg=a.n_segments)
        return 0
    if not a.real and (a.row_split, a.split_id, a.response) != ("orig", None, "real"):
        raise SystemExit("--row_split, --split_id and --response need --real")
    if a.calib and not (a.real and a.borrow):
        raise SystemExit("--calib needs --real and --borrow")
    if a.emu_intercept and not a.real:
        raise SystemExit("--emu_intercept is for the PlantSim streams only (--real plant0 | plant1 | plant1-replay)")
    if a.emu_intercept and a.retrieval_only:
        raise SystemExit("--emu_intercept acts on the fuser's likelihoods only: not with --retrieval_only")
    if a.panels is not None and a.row_split != "v512":
        raise SystemExit("--panels is for --row_split v512 only (v5.12)")
    if a.emu_corr is not None:
        if not a.real:
            raise SystemExit("--emu_corr is for the PlantSim streams only (--real plant1 | plant1-replay --row_split v55 | v512)")
        if a.row_split not in ("v55", "v512"):
            raise SystemExit(f"--emu_corr needs --row_split v55 or v512 (their calibration rows), not {a.row_split}")
        if a.emu_intercept:
            raise SystemExit("--emu_corr with --emu_intercept: v5.5 and v5.12 keep the intercept off")
        if a.retrieval_only:
            raise SystemExit("--emu_corr acts on the fuser's likelihoods only: not with --retrieval_only")
    if a.emu_corr_form != "v55":
        from . import dim_real
        if a.emu_corr_form not in dim_real.CORR_FORMS:
            raise SystemExit(f"--emu_corr_form {a.emu_corr_form!r}: one of {', '.join(dim_real.CORR_FORMS)}")
        if a.emu_corr is None:
            raise SystemExit(f"--emu_corr_form {a.emu_corr_form} needs --emu_corr VERSION")
    S = load_settings(a.tuned)
    if a.retrieval_only:
        a.s2 = []
    if a.sources is None:
        a.sources = list(ALL_SOURCES) if a.real else list(SOURCES)
    if "flat" not in a.sources:
        a.sources = list(a.sources) + ["flat"]
    if a.borrow:
        from . import dim_borrow
        dim_borrow.expand(a.borrow)               # unknown rules fail before any work
        if a.retrieval_only:
            raise SystemExit("--borrow needs the fuser (not with --retrieval_only)")

    def borrow():
        return dim_borrow.Borrow(a.borrow, calib=a.calib) if a.borrow else None

    def m_query(dth):
        return (M_QUERY_HD if dth >= 2 else a.particles) if a.M_query == "auto" else int(a.M_query)
    recs = []
    if a.real:
        from . import dim_real
        cov = a.cov or ["none"]
        for seed in a.seeds:
            st = dim_real.make_real_stream(a.real, seed, batch=a.real_batch, row_split=a.row_split, split_id=a.split_id,
                                           response=a.response, intercept=a.emu_intercept, corr=a.emu_corr,
                                           corr_form=a.emu_corr_form, panels=a.panels)
            rec = screen_stream(st, S, M=a.particles, horizon=a.horizon, s2_modes=a.s2, cov_modes=cov, kappa=a.kappa,
                                eval_kind="sobol", n_eval=a.n_eval, seed=seed, phase="real", sources=a.sources,
                                M_query=m_query(st.fam.dth), mc_scale=a.mc_scale, borrow=borrow())
            if a.mc_scale != "auto" and float(a.mc_scale) == 1.0:
                rec["label"] += "[unscaled]"      # after the run: the stream number (random numbers) stays the scaled run's
            rec.update(case=dict(problem=a.real, batch=a.real_batch), argv=sys.argv[1:] if argv is None else list(argv),
                       real_info=st.info)
            print(brief(rec), flush=True)
            if a.borrow:
                print(dim_borrow.brief(rec), flush=True)
            recs.append(rec)
    else:
        cov = a.cov or ["vol", "mean"]
        N = a.batch_size * (a.dx if a.batch == "grow" else 1)
        fam = AddSinFamily(a.dx, a.dtheta)
        for seed in a.seeds:
            for ph in a.phase:
                cfg = DimCfg(dx=a.dx, dth=a.dtheta, n_segments=a.n_segments, phase_mode=ph, batch_sizes=(N,))
                t0 = time.perf_counter()
                st = make_dim_stream(seed, cfg, fam)
                st.label = f"{fam.name}_{a.batch}{N}"
                tb = time.perf_counter() - t0
                rec = screen_stream(st, S, M=a.particles, horizon=a.horizon, s2_modes=a.s2, cov_modes=cov, kappa=a.kappa,
                                    eval_kind=a.eval_kind, n_eval=a.n_eval, seed=seed, phase=ph, sources=a.sources,
                                    M_query=m_query(a.dtheta), mc_scale=a.mc_scale, borrow=borrow())
                rec["seconds"]["stream"] = tb
                rec.update(case=dict(problem="addsin", dx=a.dx, dth=a.dtheta, batch=a.batch, N=N, n_segments=a.n_segments),
                           argv=sys.argv[1:] if argv is None else list(argv))
                print(brief(rec), flush=True)
                if a.borrow:
                    print(dim_borrow.brief(rec), flush=True)
                recs.append(rec)
    if a.json:
        write_json_atomic(a.json, recs[0] if len(recs) == 1 else dict(records=recs))
    return 0


if __name__ == "__main__":
    sys.exit(main())
