"""Real-data streams for the v4.4 dim screen (calib/recall/dim_screen.py --real NAME; docs fragment "v4.4 dim screen",
part "real data").  Run from the repository root:

    python -m calib.recall.dim_real                     # facts of the usable streams (no filtering)
    python -m calib.recall.dim_screen --real plant0 --seeds 1020 --json out.json

PlantSim (physical_data.csv; simulator = the repository's NN emulator nn_std.bundle.joblib, trained on
factory_aggregated.npz; the transforms of calib/run_plantSim_v3_std.py, init_pipeline):
  x = (W, R, M1, M2, Q) standardised with the StandardScaler of the npz train split (train_test_split, test_size 0.2,
  random_state 0); y = NetRevenue, signed log1p (c = median |y| of the train split) then standardised (y_s);
  theta = CustomerLbd_min standardised (theta_s = (theta - 15.5875) / 8.3900); y_sim(x, theta) = MLP 6-128-64-32-1
  (ReLU) on [x_s, theta_s] -> y_s.  Rows of a mode sorted by t; batches of B consecutive rows (B = 4, the runner's
  default); the true theta of a batch = the mean of its rows' theta (the runner's rule); errors are reported in minutes
  (err_scale = 8.39).  The bundle was saved with CUDA tensors: it is loaded with map_location = cpu (the only change to
  the runner's loading).  Physical x box = the design ranges W 10-15, R 50-100, M1 1-3, M2 1-3, Q 50-100 (hard-coded,
  mapped by the x scaler; physical_data.csv spans exactly this box, the npz design is wider: W to 30, R and Q to 150).  physical_data.csv holds modes 0 and 1 only (1200 rows each; mode 2 of the runner is built
  from mode-0 rows and re-emits the same rows at its backward jumps, so it is not used).  Noise: y is deterministic
  given (x, theta); the effective noise is the emulator error (RMS of y_s - y_sim(x, theta_true) about 0.10-0.12, sd of
  y_s about 0.6-0.7).
  Streams (original order, no reshuffling) and their roles:
    plant0         DRIFT EXAMPLE (not a recall test).  mode 0: theta(t) = 11.5 + 8.5 sin(2 pi t / 400) min, no
                   changepoints: theta is continuous at the constructed boundaries.  Segments = quarter periods
                   (100 rows = 25 batches; boundaries at t = 100, 200, ...): known by construction, not changepoints;
                   regime label = quarter type (t - 1) // 100 mod 4 (rising-high, falling-high, falling-low,
                   rising-low).  Every type recurs 3 times with the same theta path on fresh rows (aligned phases).
                   Prior box [3, 21] min (the runner's).
    plant1         NON-RECURRING CONTROL.  mode 1: staircase 5, 10, ..., 30 min, 200 rows per level (changepoints at
                   rows 200, 400, ...: batches 50, 100, ...).  Monotone, NO level is revisited (every query is a first
                   visit).  Prior box widened to [1, 30] min (levels 25 and 30 lie outside the runner's [3, 21];
                   the npz covers 1-30).
    plant1-replay  RECURRENCE TEST, SEMI-SYNTHETIC (flagged in every output): mode-1 rows cut into 4 disjoint 50-row
                   chunks per level
                   (the first 48 rows of a chunk = 12 batches of 4), the 24 chunks re-played in a seeded order without
                   two consecutive chunks of one level, each level's chunks in their original order; no row is used
                   twice; every level is visited 4 times.  Prior box [1, 30] min.
  --real_batch 20 (the 20-row control of v4.5; the original paper's main PlantSim experiment uses 20 points per batch):
    plant1         10 batches per level (6 segments).
    plant1-replay  2 chunks per level, rows 0-119 and 120-199 of the level (6 + 4 batches of 20), the 12 chunks in a
                   seeded order as above (each level visited twice; no row used twice).  A level's first chunk is the
                   only one long enough to become history (m = 6 batches: 200 rows hold one such window per level),
                   the second (4 batches) is the revisit; first visits are queried up to n = 6, revisits up to n = 4.
    plant0         quarter segments of 5 batches: no window of m = 6 batches, so no candidate ever (not run).
  Labels of streams with other than 4 rows per batch end in [B<rows>] (their own random numbers).
  Row redraws and responses (v5.3, docs/notes/v53_spec.md; plant1 and plant1-replay; default: the rows and y above):
    --row_split    hist (rows 0-119 of every level, the replay's chunk 0 at 20 rows, permuted among themselves), rev (rows
                   120-199, its chunk 1; both for plant1-replay at 20 rows only) or both (all 200 rows, then cut as above);
                   the permutation of a level comes from default_rng([53, split_id, level]).  Redraws of the same 1200
                   rows: overlapping, not independent data.
    --response emu y_s = y_sim(x_s, theta*_s) + 0.10 e, e from default_rng([54, split_id]), one per ROW: SYNTHETIC.
    The label, and so every random number of the filters, stays that of the stream without these options; split, id and
    response are in info (only where one of them is not the default).
  Emulator intercept (v5.4, docs/notes/v54_spec.md; dim_screen --emu_intercept, any PlantSim stream; default off):
    c = mean of y_s - y_sim(x, theta) over the 24 npz TEST rows inside the physical x box (heldout_rms()['in_box']['mean'],
    +0.0224): simulator rows only, no physical row, no true theta of a stream.  --response emu: the same 24 rows with
    synthetic responses y = y_sim(x, theta) + 0.10 e, e from default_rng([55, split_id]), c = the mean of their 24 errors
    (sd about 0.02: the cost of correcting a bias that does not exist).  PlantProblem.intercept = c: dim_screen.lik_sim adds
    it in every likelihood and in min SSE, not in the mean curves; info["emu_intercept"] records c, its rows and source.
  Cross-fitting rows (v5.5, docs/notes/v55_spec.md; --row_split v55 --split_id K, stream seed s; plant1-replay at 20 or 4 rows,
    plant1 at 4 rows).  Row id = t - 1 of mode 1 (level index l = 0..5 for 5..30 min, ids 200 l .. 200 l + 199).  The 5-min rows
    t = 47 and t = 180 are exact duplicates: t = 180 (id 179) is discarded, 199 rows left.  Each level's eligible ids permuted by
    default_rng([56, s, l]); at 15, 20, 25, 30 min block j = K mod 10 (positions 20 j .. 20 j + 19; the study's K = 100 +
    10 (s - 1050) + j) is the calibration block, the other 180 rows are screened; at 5 and 10 min the first 180 of the
    permutation are screened (no calibration rows).  Screening order: the level's screening ids sorted, then permuted by
    default_rng([53, K, l]) (every arm and version of K).  Calibration and screening ids disjoint (asserted, also against the
    rows the batches use).  Chunks (positions in the screening order; V55_CHUNKS): plant1-replay at 20 rows 0-119 and 120-179
    (6 + 3 batches; replay_order(seed) with 2 chunks), at 4 rows the first 44 rows of 0-44, 45-89, 90-134, 135-179 (11 batches
    each; replay_order(seed) with 4 chunks), plant1 at 4 rows all 180 (45 batches per level, levels in order).  Responses as
    v5.3 (emu: indexed by the row id, default_rng([54, K])).  info["v55"]: the block j, the discarded id, per level the
    calibration ids (sorted) and the screening ids (in screening order), the row ids of the batches in stream order.
  Emulator correction (v5.5; dim_screen --emu_corr VERSION, needs --row_split v55; default off): d(theta) = a clip((theta -
    12) / 3, 0, 1), theta in minutes, at each particle's theta (PlantProblem.corr; never the truth): y_sim(x, theta) + d(theta)
    in every place where --emu_intercept added c (dim_screen.lik_sim), not in retrieval, the true-curve distances, motion
    or floor.  a = sign(rbar) max(|rbar| - 0.10 / sqrt(N), 0), rbar = mean of y_s - y_sim(x, theta*) over the calibration rows
    of the levels of the version (EMU_CORR: V0 none = no correction; V15, V20, V25, V30 the other three upper levels; Vall all
    four), N = their number (60 or 80), y_s the run's responses (real, or emu of K).  info["emu_corr"]: version, a, rbar, N,
    the threshold, levels and rows (ids, sorted).
  Emulator correction, v5.7 form (docs/notes/v57_spec.md; dim_screen --emu_corr VERSION --emu_corr_form v57; default v55 =
    the v5.5 correction above, number for number): d(theta) = a h(theta), h(theta) = (theta / 20) clip((theta - 12) / 3, 0, 1),
    theta in minutes, at each particle's theta (PlantProblem.corr with corr_form "v57"; the same places as v5.5's d).  On the
    calibration rows i of the version's levels (the same rows and responses as v5.5): r_i = y_s,i - y_sim(x_i, theta*_i)
    (cal_residuals), h_i = h(theta*_i), S = sum_i h_i^2, b = sum_i h_i r_i / S, tau = sqrt(sum_L n_L h(L)^2 s_L^2) / S with n_L
    the number and s_L the sample sd (ddof 1) of the residuals of level L, a = sign(b) max(|b| - tau, 0) (v57_estimate).
    info["emu_corr"]: version, form "v57", shape, response, levels, the block, a, b, tau, S, N, per level (minutes) n, s and
    h, rows (ids, sorted); V0: no rows, a = 0 (no correction).
  Fresh panels (v5.12, docs/notes/v512_spec.md; --row_split v512 --panels CSV --split_id K, stream seed s; opt-in: without
    v512 nothing here changes): the rows are those of the panel of seed s in a panel file verified against its manifest
    (calib/recall/panels_v512.py: load, guard; the delivered file only with the study's seeds 1090-1092 and split ids 500-529,
    a development file never with them), not physical_data.csv, and no row is discarded (no historical duplicate).  Row id
    = position in the panel sorted by CustomerLbd_min then t (level index l holds 200 l .. 200 l + 199).  v512_rows: each
    level's 200 ids permuted by default_rng([56, s, l]); at 15-30 min block j = K mod 10 (20 rows) is the calibration block and
    the other 180 are screened; at 5 and 10 min the first 180 of the permutation are screened; screening order
    default_rng([53, K, l]) of the sorted screening ids (v5.5's rule on 200 ids).  Chunks (V512_CHUNKS): v5.5's, and plant1
    at 20 rows all 180 (9 batches per level: the cross-fitted monotone P20).  Responses: real, or emu = y_sim(x, theta*) +
    0.10 e with e from default_rng([54, K]) indexed by the panel's row id (emu_response).  Residuals y_s - y_sim(x, theta*)
    cached per panel file (sha256), seed, response and K (panel_residuals).  --emu_corr VERSION needs --emu_corr_form v57:
    v5.7's estimator on the panel's calibration rows of the version's levels (emu_corr_v512).  Label, and so the random
    numbers, as v5.5's streams (plant1-replay[SEMI-SYNTHETIC][B20] ...).  info: row_split v512, split_id, response,
    v512 (panel file, sha256, kind, panel id, seed; block, chunks, per level calibration and screening ids, the batches' row
    ids), emu_corr (as v5.7's with panel, panels_sha256).
  Noise sd sigma = 0.10 in the mean curve AND as the floor of s_t^2 (variant "floor"): the emulator's held-out error,
  RMS of y_s - y_sim(x, theta) over the npz TEST rows (the split above) inside the physical x box = 0.103 (24 rows;
  heldout_rms(); all 400 test rows: 0.189, most of them outside the box).  Not the misfit at the true theta of the
  physical rows (evaluation information).  The mean curves are evaluated at 64 Sobol points of the physical x box
  (standardised); the GP part works on x mapped to [0, 1]^5 by that box.  No input windows: alpha_t = 1 (--cov none).
  Response scale (dim_screen.mc_scale_for, the rule fixed in advance; simulator, prior box and evaluation points only):
  S^2 = mean over the 64 points of Var_theta y_sim(x, theta), theta ~ U(prior box); c = S_1D / S = 0.6135 / S
  (plant0 S = 0.352, c = 1.743; plant1 and replay S = 0.408, c = 1.503); y and y_sim are multiplied by c in the mean
  curves (eps 0.45, beta 1 and k_var 0.5 of the synthetic screen unchanged), not in the fuser.  --mc_scale 1 = unscaled.
  Carry-over baseline (source "carry", default for these streams): one filter over the whole stream with the usual
  transition across the segment boundaries (no reset).
RCAM wind jump (rcam_stream_windjump.csv): NOT used.  y = Va + theta exactly (closed-form simulator, no discrepancy),
  theta is y - x on every row, the true theta jitters N(0, 0.3^2) around 6 segment levels, none of which is revisited
  (closest pair 2.5 m/s apart), and rows 3000-5999 are an artifact of the generator (theta = 0).  make_real_stream
  refuses it with this reason.
"""
from __future__ import annotations

import io
import math
import sys
from pathlib import Path
from types import SimpleNamespace

import numpy as np

from .dim_screen import SOBOL_EVAL_SEED, lik_sim, sobol

ROOT = Path(__file__).resolve().parents[2]
REAL = ("plant0", "plant1", "plant1-replay")
ROLE = {"plant0": "drift example (not a recall test)", "plant1": "non-recurring control",
        "plant1-replay": "recurrence test [SEMI-SYNTHETIC]"}
X_COLS = ("W", "R", "M1", "M2", "Q")
DESIGN_LO = np.array([10.0, 50.0, 1.0, 1.0, 50.0])      # physical x box (design ranges of W, R, M1, M2, Q)
DESIGN_HI = np.array([15.0, 100.0, 3.0, 3.0, 100.0])
SIGMA_PLANT = 0.10                                       # held-out emulator error inside the box (heldout_rms: 0.103)
EMU_CAL_TAG = 55                                         # v5.4: default_rng([55, K]) of the synthetic calibration errors
ROW_SPLITS = {"orig": (0, 0), "hist": (0, 120), "rev": (120, 200), "both": (0, 200)}       # positions of a level permuted
RESPONSES = ("real", "emu")
V55 = "v55"                                              # --row_split v55: the v5.5 cross-fitting rows (module text)
V55_CHUNKS = {("plant1-replay", 20): [(0, 120), (120, 60)],            # (first position, rows) of each chunk of a level
              ("plant1-replay", 4): [(45 * c, 44) for c in range(4)],
              ("plant1", 4): [(0, 180)]}
V55_DROP, V55_TWIN = 179, 46                             # row ids (t - 1) of t = 180 (discarded) and its duplicate t = 47
V55_UPPER = (2, 3, 4, 5)                                 # level indices with calibration rows (15, 20, 25, 30 min)
V55_BLOCK, V55_SCREEN = 20, 180                          # calibration rows of an upper level and split; screened rows a level
V55_CAL_TAG, V55_ORDER_TAG = 56, 53                      # default_rng([56, s, l]) rows, default_rng([53, K, l]) order
EMU_CORR = {"V0": (), "V15": (20, 25, 30), "V20": (15, 25, 30), "V25": (15, 20, 30), "V30": (15, 20, 25),
            "Vall": (15, 20, 25, 30)}                    # the levels (minutes) whose calibration rows fit d
CORR_KNOT, CORR_WIDTH = 12.0, 3.0                        # d(theta) = a clip((theta - 12) / 3, 0, 1), minutes
CORR_SHAPE = "d(theta) = a clip((theta - 12) / 3, 0, 1), theta in minutes, at each particle's theta"
CORR_FORMS = ("v55", "v57")                              # --emu_corr_form: v5.5's d (the default) or v5.7's (module text)
V57_SCALE = 20.0                                         # v5.7: h(theta) = (theta / 20) clip((theta - 12) / 3, 0, 1), minutes
CORR_SHAPE_V57 = ("d(theta) = a h(theta), h(theta) = (theta / 20) clip((theta - 12) / 3, 0, 1), theta in minutes, at each "
                  "particle's theta")
V512 = "v512"                                            # --row_split v512: the fresh panels of v5.12 (module text)
V512_CHUNKS = {**V55_CHUNKS, ("plant1", 20): [(0, 180)]}              # v5.5's chunks and the cross-fitted monotone P20
RCAM_REASON = ("RCAM wind jump is not suitable for the recall screen: y = Va + theta exactly (closed form, no "
               "discrepancy), so theta = y - x on every row; no theta level is revisited (closest pair 2.5 m/s apart); "
               "rows 3000-5999 hold theta = 0 (an artifact of the generator).")


class PlantSimEmulator:
    """The runner's transforms and NN emulator (run_plantSim_v3_std.init_pipeline, CPU loading)."""

    def __init__(self, npz: str = "factory_aggregated.npz", bundle: str = "nn_std.bundle.joblib"):
        import joblib
        import torch
        import torch.nn as nn
        from sklearn.model_selection import train_test_split
        from sklearn.preprocessing import StandardScaler
        self.torch = torch
        d = np.load(ROOT / npz, allow_pickle=True)
        X, y, th = d["X"], d["y"], d["theta"]
        X_tr, X_te, y_tr, y_te, th_tr, th_te = train_test_split(X, y, th, test_size=0.2, random_state=0, shuffle=True)
        self.test = (np.asarray(X_te, float), np.asarray(y_te, float), np.asarray(th_te, float).reshape(-1))
        self.xs = StandardScaler().fit(X_tr)
        self.ths = StandardScaler().fit(np.asarray(th_tr).reshape(-1, 1))
        a = np.abs(np.asarray(y_tr, float))
        self.c = float(np.median(a[a > 0]))
        self.ys = StandardScaler().fit(self._ylog(y_tr).reshape(-1, 1))
        self.theta_mu, self.theta_sd = float(self.ths.mean_[0]), float(self.ths.scale_[0])
        layers, prev = [], 6
        for h in (128, 64, 32):
            layers += [nn.Linear(prev, h), nn.ReLU()]
            prev = h
        layers.append(nn.Linear(prev, 1))
        self.net = nn.Sequential(*layers).eval()
        orig = torch.storage._load_from_bytes
        torch.storage._load_from_bytes = lambda b: torch.load(io.BytesIO(b), map_location="cpu", weights_only=False)
        try:
            sd = joblib.load(ROOT / bundle)["state_dict"]
        finally:
            torch.storage._load_from_bytes = orig
        sd = {k[len("net."):] if k.startswith("net.") else k: v for k, v in sd.items()}
        self.net.load_state_dict(sd)
        for p in self.net.parameters():
            p.requires_grad_(False)

    def _ylog(self, y):
        y = np.asarray(y, float).reshape(-1)
        return np.sign(y) * np.log1p(np.abs(y) / self.c)

    def x_s(self, X):
        return self.xs.transform(np.asarray(X, float)).astype(np.float32).astype(np.float64)

    def theta_s(self, th_min):
        return (np.asarray(th_min, float) - self.theta_mu) / self.theta_sd

    def y_s(self, y):
        return self.ys.transform(self._ylog(y).reshape(-1, 1)).ravel().astype(np.float32).astype(np.float64)

    def y_sim(self, x_s, theta_s):
        x_s = np.asarray(x_s, np.float32).reshape(-1, 5)
        th = np.asarray(theta_s, np.float32).reshape(-1)
        M, N = th.shape[0], x_s.shape[0]
        Xf = np.concatenate([np.broadcast_to(x_s[None], (M, N, 5)), np.broadcast_to(th[:, None, None], (M, N, 1))], -1)
        with self.torch.no_grad():
            out = self.net(self.torch.from_numpy(np.ascontiguousarray(Xf.reshape(M * N, 6))))
        return out.numpy().reshape(M, N).astype(np.float64)


_EMU = None
_HELD = None


def emulator() -> PlantSimEmulator:
    global _EMU
    if _EMU is None:
        _EMU = PlantSimEmulator()
    return _EMU


class PlantProblem:
    """dim_screen problem: x = standardised (W, R, M1, M2, Q), theta = standardised arrival time (1-D)."""
    kind = "plant"
    unit = "min"
    intercept = 0.0                                  # v5.4 emulator intercept c (make_real_stream(..., intercept=True))
    corr_a = 0.0                                     # v5.5 amplitude a of d(theta) (make_real_stream(..., corr=VERSION))
    corr_form = "v55"                                # v5.7: "v57" = d(theta) = a h(theta) (make_real_stream(..., corr_form=))

    def __init__(self, prior_min=(3.0, 21.0), box=None):
        self.emu = emulator()
        self.dx, self.dth = 5, 1
        self.lo = np.array([self.emu.theta_s(prior_min[0])], float)
        self.hi = np.array([self.emu.theta_s(prior_min[1])], float)
        self.prior_min = tuple(float(v) for v in prior_min)
        self.sigma = SIGMA_PLANT
        self.sigma_floor = SIGMA_PLANT
        self.err_scale = self.emu.theta_sd
        self.err_zero = self.emu.theta_mu            # theta in minutes = err_zero + err_scale * theta
        self.box_lo, self.box_hi = box
        self.name = f"plant[{prior_min[0]:g},{prior_min[1]:g}]"

    def ysim(self, X, TH):
        return self.emu.y_sim(X, np.asarray(TH, float).reshape(-1, 1)[:, 0])

    def corr(self, TH) -> np.ndarray:
        """v5.5: d(theta) [M] at the standardised thetas TH (one per particle): a clip((theta - 12) / 3, 0, 1), theta in
        minutes; dim_screen.lik_sim adds it to y_sim of every observation of the particle.  corr_form "v57" (v5.7): a h(theta),
        h = h57."""
        th = self.err_zero + self.err_scale * np.asarray(TH, float).reshape(-1, 1)[:, 0]
        if self.corr_form == "v57":
            return self.corr_a * h57(th)
        return self.corr_a * np.clip((th - CORR_KNOT) / CORR_WIDTH, 0.0, 1.0)

    def to_unit(self, X):
        return (np.asarray(X, float).reshape(-1, 5) - self.box_lo) / (self.box_hi - self.box_lo)

    def eval_points(self, n: int):
        return self.box_lo + (self.box_hi - self.box_lo) * sobol(5, n, SOBOL_EVAL_SEED)

    def min_sse(self, X, y, G: int = 1201):
        grid = np.linspace(self.lo[0], self.hi[0], G)
        ys = lik_sim(self, X, grid[:, None])
        return float(((np.asarray(y, float)[None, :] - ys) ** 2).sum(1).min())


def plant_frame(mode: int):
    import pandas as pd
    d = pd.read_csv(ROOT / "physical_data.csv")
    d = d[d["mode"] == mode].sort_values("t").reset_index(drop=True)
    return d


def _box():
    """The physical x box (design ranges) in standardised units."""
    emu = emulator()
    return emu.x_s(DESIGN_LO[None, :])[0], emu.x_s(DESIGN_HI[None, :])[0]


def heldout_rms() -> dict:
    """Emulator error on the npz test rows (the runner's split) inside the physical x box: the justification of
    sigma = 0.10 (no physical row and no true theta of a stream is used)."""
    global _HELD
    if _HELD is not None:
        return _HELD
    emu = emulator()
    X, y, th = emu.test
    inb = np.all((X >= DESIGN_LO) & (X <= DESIGN_HI), 1)
    out = {}
    for name, sel in (("in_box", inb), ("all", np.ones(len(X), bool))):
        xs, ys, ts = emu.x_s(X[sel]), emu.y_s(y[sel]), emu.theta_s(th[sel])
        r = ys - np.array([emu.y_sim(xs[i:i + 1], ts[i:i + 1])[0, 0] for i in range(len(xs))])
        out[name] = dict(n=int(sel.sum()), rms=float(np.sqrt((r * r).mean())), mean=float(r.mean()))
    _HELD = out
    return out


_HELD_SIM = None


def heldout_in_box() -> tuple:
    """The npz test rows inside the physical x box (those of heldout_rms): (x_s, y_s, theta_s, y_sim(x_s, theta_s)), the
    simulator row by row as in heldout_rms."""
    global _HELD_SIM
    if _HELD_SIM is None:
        emu = emulator()
        X, y, th = emu.test
        inb = np.all((X >= DESIGN_LO) & (X <= DESIGN_HI), 1)
        xs, ys, ts = emu.x_s(X[inb]), emu.y_s(y[inb]), emu.theta_s(th[inb])
        _HELD_SIM = (xs, ys, ts, np.array([emu.y_sim(xs[i:i + 1], ts[i:i + 1])[0, 0] for i in range(len(xs))]))
    return _HELD_SIM


def emu_intercept(response: str = "real", split_id=None) -> tuple:
    """v5.4: the frozen emulator intercept c of a run and its record (module text).  real: c = heldout_rms()['in_box']['mean'];
    emu: the same rows with y = y_sim(x, theta) + 0.10 e, e from default_rng([55, split_id]), c = the mean of y - y_sim."""
    if response == "real":
        h = heldout_rms()["in_box"]
        return float(h["mean"]), dict(c=float(h["mean"]), rows=int(h["n"]), response="real",
                                      source="mean of y_s - y_sim(x, theta), npz test rows inside the physical x box")
    if response != "emu":
        raise SystemExit(f"--response {response!r}: one of {', '.join(RESPONSES)}")
    if split_id is None:
        raise SystemExit("--emu_intercept with --response emu needs --split_id K (its synthetic calibration errors)")
    f = heldout_in_box()[3]
    y = f + SIGMA_PLANT * np.random.default_rng([EMU_CAL_TAG, int(split_id)]).standard_normal(len(f))
    c = float((y - f).mean())
    return c, dict(c=c, rows=int(len(f)), response="emu", rng=[EMU_CAL_TAG, int(split_id)],
                   source=f"synthetic calibration errors of the npz test rows inside the box, default_rng([{EMU_CAL_TAG}, "
                          f"{int(split_id)}])")


def _batches(rows_idx, X_s, Y_s, TH_s, B, seg, reg, t0):
    out = []
    for i in range(0, len(rows_idx) - B + 1, B):
        r = rows_idx[i:i + B]
        out.append(dict(x=X_s[r], y=Y_s[r], th=np.array([TH_s[r].mean()]), seg=seg, reg=reg, N=B, lo=None, hi=None,
                        rows=[int(v) for v in r], n_in_seg=len(out) + 1))
    return out


def replay_order(seed: int, n_levels: int = 6, n_chunks: int = 4) -> list:
    """Seeded order of (level, chunk): each level n_chunks times, chunks of a level in order, no level twice in a row."""
    rng = np.random.default_rng([int(seed), 991])
    while True:
        left = [n_chunks] * n_levels
        seq, last, ok = [], -1, True
        for _ in range(n_levels * n_chunks):
            cand = [l for l in range(n_levels) if left[l] > 0 and l != last]
            if not cand:
                ok = False
                break
            l = int(rng.choice(cand))
            seq.append((l, n_chunks - left[l]))
            left[l] -= 1
            last = l
        if ok:
            return seq


REPLAY_CHUNKS = {4: [(50 * c, 48) for c in range(4)],      # (first row in the level, rows) per chunk: 12 batches each
                 20: [(0, 120), (120, 80)]}                # 6 + 4 batches of 20 (v4.5 control)


def check_arm(name: str, B: int, row_split: str, split_id, response: str) -> None:
    """Refuses the combinations of --row_split, --split_id and --response that mean nothing (module text)."""
    arm = row_split != "orig" or response != "real"
    bad = (f"--row_split {row_split!r}: one of {', '.join(ROW_SPLITS)}, {V55}" if row_split not in ROW_SPLITS and row_split != V55
           else f"--response {response!r}: one of {', '.join(RESPONSES)}" if response not in RESPONSES else
           f"--row_split and --response are for plant1 and plant1-replay, not {name}" if arm and name == "plant0" else
           f"--row_split {row_split} permutes one chunk of plant1-replay at 20 rows per batch, not {name} at {B}"
           if row_split in ("hist", "rev") and (name, B) != ("plant1-replay", 20) else
           f"--row_split {V55} is for plant1-replay at 20 or 4 rows per batch and plant1 at 4 (the arms of v5.5), not {name} at {B}"
           if row_split == V55 and (name, B) not in V55_CHUNKS else
           f"--row_split {row_split} --response {response} needs --split_id K" if arm and split_id is None else
           "--split_id without --row_split hist | rev | both or --response emu changes nothing" if not arm and split_id is not None
           else f"--split_id {split_id}: must be >= 0" if arm and int(split_id) < 0 else None)
    if bad:
        raise SystemExit(bad)


def row_order(row_split: str, split_id, n: int = 1200) -> np.ndarray:
    """The row at every position of mode 1: within each level the positions ROW_SPLITS[row_split] permuted (module text)."""
    o = np.arange(n)
    a, b = ROW_SPLITS[row_split]
    for l0 in range(0, n if b > a else 0, 200):
        o[l0 + a:l0 + b] = l0 + a + np.random.default_rng([53, int(split_id), l0 // 200]).permutation(b - a)
    return o


def emu_response(split_id: int, X_s, TH_s) -> np.ndarray:
    """SYNTHETIC responses of all rows of mode 1 (module text); one call for every arm: the same numbers per row."""
    th, lev = np.unique(TH_s, return_inverse=True)
    f = emulator().y_sim(X_s, th)[lev, np.arange(len(X_s))]
    return f + SIGMA_PLANT * np.random.default_rng([54, int(split_id)]).standard_normal(len(X_s))


def v55_block(split_id) -> int:
    """v5.5: the calibration block j of the split id K, K mod 10 (the study's K = 100 + 10 (s - 1050) + j)."""
    return int(split_id) % 10


def v55_rows(seed: int, split_id) -> dict:
    """v5.5 (module text): {level index l: (calibration ids, sorted; screening ids, in screening order)} of mode 1 for stream
    seed s and split id K.  Asserts the disjointness of the two, 180 screened ids per level and the discarded duplicate."""
    j, out = v55_block(split_id), {}
    for l in range(6):
        ids = np.arange(200 * l, 200 * l + 200)
        ids = ids[ids != V55_DROP]
        perm = np.random.default_rng([V55_CAL_TAG, int(seed), l]).permutation(ids)
        if l in V55_UPPER:
            blk = np.arange(V55_BLOCK * j, V55_BLOCK * (j + 1))
            cal, scr = perm[blk], np.delete(perm, blk)
        else:
            cal, scr = perm[:0], perm[:V55_SCREEN]
        order = np.random.default_rng([V55_ORDER_TAG, int(split_id), l]).permutation(np.sort(scr))
        if (len(order) != V55_SCREEN or len(set(order.tolist())) != V55_SCREEN or np.intersect1d(cal, order).size
                or V55_DROP in cal or V55_DROP in order):
            raise AssertionError(f"v5.5 rows of level {l}: calibration and screening ids not disjoint, or the duplicate kept")
        out[l] = (np.sort(cal), order)
    return out


def v55_check_frame(d) -> None:
    """The duplicate of the v5.5 rule is there: mode 1 rows t = 47 and t = 180 equal in every column but t (5 min)."""
    cols = [c for c in d.columns if c != "t"]
    a, b = d.iloc[V55_TWIN], d.iloc[V55_DROP]
    if (int(a["t"]), int(b["t"])) != (V55_TWIN + 1, V55_DROP + 1) or not (a[cols] == b[cols]).all() or b["CustomerLbd_min"] != 5.0:
        raise AssertionError("v5.5: physical_data.csv mode 1 rows t = 47 and t = 180 are not the duplicate pair of the rule")


_RES: dict = {}


def cal_residuals(response: str = "real", split_id=None) -> np.ndarray:
    """v5.5: y_s - y_sim(x, theta*) of every row of mode 1 (index = row id), standardised: the real responses, or (emu) the
    synthetic ones of split K (emu_response); y_sim of all rows at their own theta in one evaluation, as emu_response."""
    if response not in RESPONSES:
        raise SystemExit(f"--response {response!r}: one of {', '.join(RESPONSES)}")
    if response == "emu" and split_id is None:
        raise SystemExit("--response emu needs --split_id K")
    key = (response, None if response == "real" else int(split_id))
    if key not in _RES:
        emu, d = emulator(), plant_frame(1)
        X_s = emu.x_s(d[list(X_COLS)].to_numpy(float))
        TH_s = emu.theta_s(d["CustomerLbd_min"].to_numpy(float))
        th, lev = np.unique(TH_s, return_inverse=True)
        f = emu.y_sim(X_s, th)[lev, np.arange(len(X_s))]
        y = emu.y_s(d["NetRevenue"].to_numpy(float)) if response == "real" else emu_response(split_id, X_s, TH_s)
        _RES[key] = y - f
    return _RES[key].copy()


def emu_corr(version: str, seed: int, split_id, response: str = "real", form: str = "v55") -> tuple:
    """v5.5: (a, record) of the correction d(theta) of a run (module text): the calibration rows of the levels of the version
    (v55_rows of seed and split id), their residuals under the run's responses, a = sign(rbar) max(|rbar| - 0.10 / sqrt(N), 0).
    V0: no rows, a = 0 (no correction).  form "v57": v5.7's estimator (emu_corr_v57)."""
    if form not in CORR_FORMS:
        raise SystemExit(f"--emu_corr_form {form!r}: one of {', '.join(CORR_FORMS)}")
    if form == "v57":
        return emu_corr_v57(version, seed, split_id, response)
    if version not in EMU_CORR:
        raise SystemExit(f"--emu_corr {version!r}: one of {', '.join(EMU_CORR)}")
    if response not in RESPONSES:
        raise SystemExit(f"--response {response!r}: one of {', '.join(RESPONSES)}")
    if split_id is None:
        raise SystemExit("--emu_corr needs --split_id K (the calibration block)")
    levels = EMU_CORR[version]
    rec = dict(version=version, shape=CORR_SHAPE, response=response, levels=list(levels), cal_block=v55_block(split_id))
    if response == "emu":
        rec["rng"] = [54, int(split_id)]
    if not levels:
        return 0.0, dict(rec, a=0.0, rbar=None, N=0, thr=None, rows=[])
    cal = v55_rows(seed, split_id)
    rows = np.sort(np.concatenate([cal[lv // 5 - 1][0] for lv in levels]))
    rbar = float(cal_residuals(response, split_id)[rows].mean())
    thr = SIGMA_PLANT / math.sqrt(len(rows))
    m = max(abs(rbar) - thr, 0.0)
    a = math.copysign(m, rbar) if m > 0.0 else 0.0
    return a, dict(rec, a=a, rbar=rbar, N=int(len(rows)), thr=thr, rows=[int(r) for r in rows])


def h57(th_min) -> np.ndarray:
    """v5.7: h(theta) = (theta / 20) clip((theta - 12) / 3, 0, 1) at thetas in minutes (0 up to 12 min, theta / 20 from 15)."""
    th = np.asarray(th_min, float)
    return (th / V57_SCALE) * np.clip((th - CORR_KNOT) / CORR_WIDTH, 0.0, 1.0)


_MIN: dict = {}


def mode1_minutes() -> np.ndarray:
    """theta* in minutes of every row of mode 1 (index = row id; CustomerLbd_min of physical_data.csv)."""
    if "th" not in _MIN:
        _MIN["th"] = plant_frame(1)["CustomerLbd_min"].to_numpy(float)
    return _MIN["th"].copy()


def v57_estimate(r, th_min) -> dict:
    """v5.7's estimator (module text) from the residuals r of calibration rows and their theta* th_min (minutes): h_i = h(theta*_i),
    S = sum h_i^2, b = sum h_i r_i / S; per level L (the distinct thetas, ascending) n_L, s_L (sample sd, ddof 1) and h(L);
    tau = sqrt(sum_L n_L h(L)^2 s_L^2) / S; a = sign(b) max(|b| - tau, 0).  Refuses S = 0 or a level with fewer than 2 rows."""
    r, th = np.asarray(r, float).reshape(-1), np.asarray(th_min, float).reshape(-1)
    if r.shape != th.shape:
        raise ValueError("v57_estimate: one theta per residual")
    h = h57(th)
    S = float(h @ h)
    if not S > 0.0:
        raise ValueError("v57_estimate: h = 0 at every row (S = 0)")
    b = float(h @ r) / S
    per, v = {}, 0.0
    for L in np.unique(th):
        m = th == L
        n = int(m.sum())
        if n < 2:
            raise ValueError(f"v57_estimate: {n} row at {L:g} min (s_L needs 2)")
        s, hL = float(np.std(r[m], ddof=1)), float(h57(L))
        per[f"{L:g}"] = dict(n=n, s=s, h=hL)
        v += n * hL * hL * s * s
    tau = math.sqrt(v) / S
    m = abs(b) - tau
    a = math.copysign(m, b) if m > 0.0 else 0.0
    return dict(a=a, b=b, tau=tau, S=S, N=int(r.size), per_level=per)


def emu_corr_v57(version: str, seed: int, split_id, response: str = "real") -> tuple:
    """v5.7: (a, record) of the correction d(theta) = a h(theta) of a run (module text): the calibration rows of the levels of the
    version (as v5.5), their residuals under the run's responses and theta*, v57_estimate.  V0: no rows, a = 0 (no correction)."""
    if version not in EMU_CORR:
        raise SystemExit(f"--emu_corr {version!r}: one of {', '.join(EMU_CORR)}")
    if response not in RESPONSES:
        raise SystemExit(f"--response {response!r}: one of {', '.join(RESPONSES)}")
    if split_id is None:
        raise SystemExit("--emu_corr needs --split_id K (the calibration block)")
    levels = EMU_CORR[version]
    rec = dict(version=version, form="v57", shape=CORR_SHAPE_V57, response=response, levels=list(levels),
               cal_block=v55_block(split_id))
    if response == "emu":
        rec["rng"] = [54, int(split_id)]
    if not levels:
        return 0.0, dict(rec, a=0.0, b=None, tau=None, S=0.0, N=0, per_level={}, rows=[])
    cal = v55_rows(seed, split_id)
    rows = np.sort(np.concatenate([cal[lv // 5 - 1][0] for lv in levels]))
    e = v57_estimate(cal_residuals(response, split_id)[rows], mode1_minutes()[rows])
    return e["a"], dict(rec, **e, rows=[int(r) for r in rows])


def v512_rows(seed: int, split_id) -> dict:
    """v5.12 (module text): {level index l: (calibration ids, sorted; screening ids, in screening order)} of the panel of stream
    seed s for split id K, row ids 0..1199 of the panel (200 per level, none discarded).  Asserts the disjointness of the two
    and 180 screened ids per level."""
    j, out = v55_block(split_id), {}
    for l in range(6):
        perm = np.random.default_rng([V55_CAL_TAG, int(seed), l]).permutation(np.arange(200 * l, 200 * l + 200))
        if l in V55_UPPER:
            blk = np.arange(V55_BLOCK * j, V55_BLOCK * (j + 1))
            cal, scr = perm[blk], np.delete(perm, blk)
        else:
            cal, scr = perm[:0], perm[:V55_SCREEN]
        order = np.random.default_rng([V55_ORDER_TAG, int(split_id), l]).permutation(np.sort(scr))
        if len(order) != V55_SCREEN or len(set(order.tolist())) != V55_SCREEN or np.intersect1d(cal, order).size:
            raise AssertionError(f"v5.12 rows of level {l}: calibration and screening ids not disjoint")
        out[l] = (np.sort(cal), order)
    return out


def panels_of(panels, seed: int, split_id):
    """v5.12: the verified panels of a file (panels_v512.load) after panels_v512.guard of the seed and split id."""
    from . import panels_v512 as PV
    if panels is None:
        raise SystemExit(f"--row_split {V512} needs --panels CSV (the panel file, verified against its manifest)")
    P = PV.load(panels)
    PV.guard(P, seed, split_id)
    return P


_PRES: dict = {}


def panel_arrays(P, seed: int) -> tuple:
    """(X_s, TH minutes, TH_s, y_s real) of the rows of the panel of a seed (row ids 0..1199)."""
    emu, d = emulator(), P.frame(seed)
    TH = d["CustomerLbd_min"].to_numpy(float)
    return emu.x_s(d[list(X_COLS)].to_numpy(float)), TH, emu.theta_s(TH), emu.y_s(d["NetRevenue"].to_numpy(float))


def panel_residuals(panels, seed: int, response: str = "real", split_id=None) -> np.ndarray:
    """v5.12: y_s - y_sim(x, theta*) of every row of the panel of a seed (index = row id): the real responses, or (emu) the
    synthetic ones of split K (emu_response); cached per panel file (sha256), seed, response and K."""
    from . import panels_v512 as PV
    if response not in RESPONSES:
        raise SystemExit(f"--response {response!r}: one of {', '.join(RESPONSES)}")
    if response == "emu" and split_id is None:
        raise SystemExit("--response emu needs --split_id K")
    P = panels if isinstance(panels, SimpleNamespace) else PV.load(panels)
    key = (P.key, int(seed), response, None if response == "real" else int(split_id))
    if key not in _PRES:
        X_s, _, TH_s, Y_s = panel_arrays(P, seed)
        th, lev = np.unique(TH_s, return_inverse=True)
        f = emulator().y_sim(X_s, th)[lev, np.arange(len(X_s))]
        _PRES[key] = (Y_s if response == "real" else emu_response(split_id, X_s, TH_s)) - f
    return _PRES[key].copy()


def emu_corr_v512(version: str, panels, seed: int, split_id, response: str = "real") -> tuple:
    """v5.12: (a, record) of v5.7's correction d(theta) = a h(theta) from the calibration rows (v512_rows) of the version's
    levels in the panel of the seed, their residuals under the run's responses (panel_residuals) and theta* (v57_estimate).
    V0: no rows, a = 0 (no correction)."""
    from . import panels_v512 as PV
    if version not in EMU_CORR:
        raise SystemExit(f"--emu_corr {version!r}: one of {', '.join(EMU_CORR)}")
    if response not in RESPONSES:
        raise SystemExit(f"--response {response!r}: one of {', '.join(RESPONSES)}")
    if split_id is None:
        raise SystemExit("--emu_corr needs --split_id K (the calibration block)")
    P = panels if isinstance(panels, SimpleNamespace) else PV.load(panels)
    levels = EMU_CORR[version]
    rec = dict(version=version, form="v57", shape=CORR_SHAPE_V57, response=response, levels=list(levels),
               cal_block=v55_block(split_id), panel=P.panel(seed), panels_sha256=P.key)
    if response == "emu":
        rec["rng"] = [54, int(split_id)]
    if not levels:
        return 0.0, dict(rec, a=0.0, b=None, tau=None, S=0.0, N=0, per_level={}, rows=[])
    cal = v512_rows(seed, split_id)
    rows = np.sort(np.concatenate([cal[lv // 5 - 1][0] for lv in levels]))
    e = v57_estimate(panel_residuals(P, seed, response, split_id)[rows], panel_arrays(P, seed)[1][rows])
    return e["a"], dict(rec, **e, rows=[int(r) for r in rows])


def make_panel_stream(name: str, seed: int, batch: int = 4, split_id=None, response: str = "real", corr=None,
                      corr_form: str = "v55", panels=None):
    """v5.12 (module text): the stream of the panel of a seed, --row_split v512; corr needs corr_form v57."""
    B = int(batch)
    if (name, B) not in V512_CHUNKS:
        raise SystemExit(f"--row_split {V512} is for plant1-replay at 20 or 4 rows per batch and plant1 at 4 or 20, not {name} "
                         f"at {B}")
    if response not in RESPONSES:
        raise SystemExit(f"--response {response!r}: one of {', '.join(RESPONSES)}")
    if split_id is None or int(split_id) < 0:
        raise SystemExit(f"--row_split {V512} needs --split_id K >= 0")
    if corr_form not in CORR_FORMS:
        raise SystemExit(f"--emu_corr_form {corr_form!r}: one of {', '.join(CORR_FORMS)}")
    if corr is None and corr_form != "v55":
        raise SystemExit(f"--emu_corr_form {corr_form} needs --emu_corr VERSION")
    if corr is not None and corr not in EMU_CORR:
        raise SystemExit(f"--emu_corr {corr!r}: one of {', '.join(EMU_CORR)}")
    if corr is not None and corr_form != "v57":
        raise SystemExit(f"--row_split {V512} --emu_corr: v5.12 uses v5.7's estimator (--emu_corr_form v57)")
    P = panels_of(panels, seed, split_id)
    emu, box = emulator(), _box()
    prob = PlantProblem((1.0, 30.0), box)
    X_s, _, TH_s, Y_s = panel_arrays(P, seed)
    if response == "emu":
        Y_s = emu_response(split_id, X_s, TH_s)
    v12, chunks = v512_rows(seed, split_id), V512_CHUNKS[(name, B)]
    plan = []
    for lev, ch in ([(l, 0) for l in range(6)] if name == "plant1" else replay_order(seed, n_chunks=len(chunks))):
        p0, n = chunks[ch]
        plan.append((v12[lev][1][p0:p0 + n], lev))
    batches, segments, seen = [], [], set()
    for k, (rows, lab) in enumerate(plan):
        bs = _batches(rows, X_s, Y_s, TH_s, B, k, lab, len(batches))
        segments.append(dict(reg=lab, s0=0, len=len(bs), tau=len(batches), revisit=lab in seen))
        seen.add(lab)
        batches.extend(bs)
    used = [r for b in batches for r in b["rows"]]
    cal = np.concatenate([c for c, _ in v12.values()])
    if len(used) != len(set(used)) or np.intersect1d(np.asarray(used, int), cal).size:
        raise AssertionError("v5.12: a row used twice, or a calibration row in a batch")
    info = dict(name=name, role=ROLE[name], semi_synthetic=(name == "plant1-replay"), rows=len(used), batch=B,
                n_batches=len(batches), n_segments=len(segments), labels=[s["reg"] for s in segments],
                prior_min=list(prob.prior_min), sd_y_s=float(np.std(Y_s)), sigma=prob.sigma, sigma_floor=prob.sigma_floor,
                x_box=dict(lo=DESIGN_LO.tolist(), hi=DESIGN_HI.tolist()), heldout=heldout_rms(),
                changepoints="level changes at the segment boundaries", row_split=V512, split_id=int(split_id),
                response=response, synthetic_response=response == "emu",
                v512=dict(panels=dict(file=P.rel, sha256=P.key, kind=P.kind, panel_id=P.panel(seed), seed=int(seed)),
                          cal_block=v55_block(split_id), chunks=[list(c) for c in chunks],
                          levels={str(5 * (l + 1)): dict(cal=c.tolist(), screen=s.tolist()) for l, (c, s) in v12.items()},
                          rows=[int(r) for r in used]))
    if corr is not None:
        prob.corr_form = "v57"
        prob.corr_a, info["emu_corr"] = emu_corr_v512(corr, P, seed, split_id, response)
    return SimpleNamespace(seed=int(seed), fam=prob, batches=batches, segments=segments,
                           label=name + ("[SEMI-SYNTHETIC]" if name == "plant1-replay" else "") + (f"[B{B}]" if B != 4 else ""),
                           semi_synthetic=(name == "plant1-replay"), info=info, th_info={})


def make_real_stream(name: str, seed: int, batch: int = 4, row_split: str = "orig", split_id=None, response: str = "real",
                     intercept: bool = False, corr=None, corr_form: str = "v55", panels=None):
    """A dim_screen stream: batches (x, y, th, seg, reg, N), segments (tau, len, reg, revisit), fam = the problem.
    row_split, split_id, response: the v5.3 redraws (row_split v55: the v5.5 cross-fitting rows); intercept: the v5.4
    emulator intercept on fam; corr: the version of the v5.5 correction d(theta) on fam, None = off; corr_form: its shape and
    estimator, v55 (default) or v57 (needs corr; module text); row_split v512 with panels: the v5.12 panel streams
    (make_panel_stream)."""
    if name == "rcam":
        raise SystemExit(RCAM_REASON)
    if name not in REAL:
        raise SystemExit(f"--real {name!r}: one of {', '.join(REAL)} (rcam: refused)")
    if row_split == V512:
        if intercept:
            raise SystemExit(f"--row_split {V512} with --emu_intercept: v5.12 keeps the intercept off")
        return make_panel_stream(name, seed, batch, split_id, response, corr, corr_form, panels)
    if panels is not None:
        raise SystemExit(f"--panels is for --row_split {V512} only")
    if corr_form not in CORR_FORMS:
        raise SystemExit(f"--emu_corr_form {corr_form!r}: one of {', '.join(CORR_FORMS)}")
    if corr_form != "v55" and corr is None:
        raise SystemExit(f"--emu_corr_form {corr_form} needs --emu_corr VERSION")
    B = int(batch)
    check_arm(name, B, row_split, split_id, response)
    if corr is not None and row_split != V55:
        raise SystemExit(f"--emu_corr needs --row_split {V55} (its calibration rows), not {row_split}")
    if corr is not None and intercept:
        raise SystemExit("--emu_corr with --emu_intercept: v5.5 keeps the intercept off")
    if corr is not None and corr not in EMU_CORR:
        raise SystemExit(f"--emu_corr {corr!r}: one of {', '.join(EMU_CORR)}")
    emu = emulator()
    box = _box()
    if name == "plant0":
        d = plant_frame(0)
        prob = PlantProblem((3.0, 21.0), box)
    else:
        d = plant_frame(1)
        prob = PlantProblem((1.0, 30.0), box)
    X_s = emu.x_s(d[["W", "R", "M1", "M2", "Q"]].to_numpy(float))
    Y_s = emu.y_s(d["NetRevenue"].to_numpy(float))
    TH = d["CustomerLbd_min"].to_numpy(float)
    TH_s = emu.theta_s(TH)
    t_col = d["t"].to_numpy(int)
    if response == "emu":
        Y_s = emu_response(split_id, X_s, TH_s)
    plan = []                        # (rows, regime label)
    if row_split == V55:             # the row ids themselves (screening order of v55_rows): no positional permutation
        v55_check_frame(d)
        order, v55 = np.arange(len(d)), v55_rows(seed, split_id)
        chunks = V55_CHUNKS[(name, B)]
        for lev, ch in ([(l, 0) for l in range(6)] if name == "plant1" else replay_order(seed, n_chunks=len(chunks))):
            p0, n = chunks[ch]
            plan.append((v55[lev][1][p0:p0 + n], lev))
    else:
        order = row_order(row_split, split_id, len(d))
    if row_split == V55:
        pass                         # planned above
    elif name == "plant0":
        for q0 in range(0, len(d), 100):
            rows = np.arange(q0, min(q0 + 100, len(d)))
            plan.append((rows, int(((t_col[rows[0]] - 1) // 100) % 4)))
    elif name == "plant1":
        for l0 in range(0, len(d), 200):
            rows = np.arange(l0, min(l0 + 200, len(d)))
            plan.append((rows, int(l0 // 200)))
    else:
        chunks = REPLAY_CHUNKS.get(B, REPLAY_CHUNKS[4])          # other batch sizes: the 4-row design's chunks
        for lev, ch in replay_order(seed, n_chunks=len(chunks)):
            r0 = 200 * lev + chunks[ch][0]
            plan.append((np.arange(r0, r0 + chunks[ch][1]), lev))
    batches, segments, seen = [], [], set()
    for k, (rows, lab) in enumerate(plan):
        bs = _batches(order[rows], X_s, Y_s, TH_s, B, k, lab, len(batches))
        segments.append(dict(reg=lab, s0=0, len=len(bs), tau=len(batches), revisit=lab in seen))
        seen.add(lab)
        batches.extend(bs)
    used = [r for b in batches for r in b["rows"]]
    assert len(used) == len(set(used)), "a row is used twice"
    if row_split == V55:
        cal = np.concatenate([c for c, _ in v55.values()])
        if np.intersect1d(np.asarray(used, int), cal).size or V55_DROP in used:
            raise AssertionError("v5.5: a calibration row or the discarded duplicate is in a batch")
    sd_y = float(np.std(Y_s))
    info = dict(name=name, role=ROLE[name], semi_synthetic=(name == "plant1-replay"), rows=len(used), batch=B,
                n_batches=len(batches), n_segments=len(segments), labels=[s["reg"] for s in segments],
                prior_min=list(prob.prior_min), sd_y_s=sd_y, sigma=prob.sigma, sigma_floor=prob.sigma_floor,
                x_box=dict(lo=DESIGN_LO.tolist(), hi=DESIGN_HI.tolist()), heldout=heldout_rms(),
                changepoints=("none: theta continuous at the constructed boundaries" if name == "plant0" else
                              "level changes at the segment boundaries"))
    if (row_split, response) != ("orig", "real"):
        info.update(row_split=row_split, split_id=int(split_id), response=response, synthetic_response=response == "emu")
    if row_split == V55:
        info["v55"] = dict(cal_block=v55_block(split_id), dropped=[V55_DROP], chunks=[list(c) for c in chunks],
                           levels={str(5 * (l + 1)): dict(cal=c.tolist(), screen=s.tolist()) for l, (c, s) in v55.items()},
                           rows=[int(r) for r in used])
    if intercept:
        prob.intercept, info["emu_intercept"] = emu_intercept(response, split_id)
    if corr is not None and corr_form == "v57":
        prob.corr_form = "v57"
        prob.corr_a, info["emu_corr"] = emu_corr(corr, seed, split_id, response, form="v57")
    elif corr is not None:
        prob.corr_a, info["emu_corr"] = emu_corr(corr, seed, split_id, response)
    return SimpleNamespace(seed=int(seed), fam=prob, batches=batches, segments=segments,
                           label=name + ("[SEMI-SYNTHETIC]" if name == "plant1-replay" else "") + (f"[B{B}]" if B != 4 else ""),
                           semi_synthetic=(name == "plant1-replay"), info=info, th_info={})


def lag1() -> dict:
    """Mode 1 in its original row order, per level: lag-1 autocorrelation of every x coordinate and of the emulator's
    residual y_s - y_sim(x, theta*), with that residual's mean and sd (v5.3 check of exchangeable rows)."""
    emu, d, out = emulator(), plant_frame(1), {}
    X_s, Y_s = emu.x_s(d[list(X_COLS)].to_numpy(float)), emu.y_s(d["NetRevenue"].to_numpy(float))
    for l0 in range(0, len(d), 200):
        x, th = X_s[l0:l0 + 200], float(d["CustomerLbd_min"].iloc[l0])
        r = Y_s[l0:l0 + 200] - emu.y_sim(x, [emu.theta_s(th)])[0]
        ac = {}
        for k, v in list(zip(X_COLS, x.T)) + [("residual", r)]:
            v = v - v.mean()
            ac[k] = float((v[1:] * v[:-1]).sum() / (v * v).sum())
        out[f"{th:g}"] = dict(ac, residual_mean=float(r.mean()), residual_sd=float(r.std()))
    return out


def facts(B: int = 4) -> None:
    """Prints the facts of the PlantSim streams: theta path, segments, revisits, misfit of the emulator at the truth."""
    emu = emulator()
    h = heldout_rms()
    print(f"emulator error on the npz test rows: inside the physical x box {h['in_box']['n']} rows, RMS "
          f"{h['in_box']['rms']:.4f} (mean {h['in_box']['mean']:+.4f}) -> sigma = {SIGMA_PLANT}; all {h['all']['n']} "
          f"test rows RMS {h['all']['rms']:.4f}", flush=True)
    from .dim_screen import mc_scale_for
    for name in REAL:
        st = make_real_stream(name, 1020, B)
        c, S_p, S1 = mc_scale_for(st.fam, st.fam.eval_points(64), "auto")
        print(f"{name} ({ROLE[name]}): response scale S {S_p:.4f}, S_1D {S1:.4f}, c {c:.4f}", flush=True)
        prob = st.fam
        th = np.array([b["th"][0] for b in st.batches]) * emu.theta_sd + emu.theta_mu
        r = np.concatenate([b["y"] - prob.ysim(b["x"], b["th"][None, :])[0] for b in st.batches])
        y = np.concatenate([b["y"] for b in st.batches])
        print(f"{st.label}: {len(st.batches)} batches of {B} rows, {len(st.segments)} segments "
              f"(labels {st.info['labels']}), revisit segments {sum(s['revisit'] for s in st.segments)}; theta per batch "
              f"{th.min():.2f}-{th.max():.2f} min; prior box {prob.prior_min} min; emulator misfit at the truth: mean "
              f"{r.mean():+.4f}, RMS {np.sqrt((r * r).mean()):.4f} (sd of y_s {y.std():.4f})", flush=True)
        if name == "plant0":
            segs = st.segments
            for lab in range(4):
                vis = [s for s in segs if s["reg"] == lab]
                paths = [np.array([st.batches[s["tau"] + i]["th"][0] for i in range(s["len"])]) for s in vis]
                dmax = max(float(np.abs(p - paths[0]).max()) for p in paths) * emu.theta_sd
                print(f"  quarter type {lab}: {len(vis)} visits, theta path {paths[0][0] * emu.theta_sd + emu.theta_mu:.2f} -> "
                      f"{paths[0][-1] * emu.theta_sd + emu.theta_mu:.2f} min, max difference between visits {dmax:.4f} min")


if __name__ == "__main__":
    facts(int(sys.argv[1]) if len(sys.argv) > 1 else 4)
