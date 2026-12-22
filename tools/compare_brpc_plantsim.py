"""PlantSim theta error: the paper's BRPC methods and the recall methods (flat, original, v5.8 veto) on the same streams.
Run from the repository root (no file under calib/ is changed; everything here wraps or patches it at run time):

    python tools/compare_brpc_plantsim.py repro   --method B-E --seed 0 --json OUT      (the paper's own runner, mode 1, batch 20)
    python tools/compare_brpc_plantsim.py brpc    --arm P20 --seed 1080 --split_id 400 --method C-E --json OUT
    python tools/compare_brpc_plantsim.py ours    --arm P20 --seed 1080 --split_id 400 --json OUT
    python tools/compare_brpc_plantsim.py jobs    [--parts repro PAPER P20 R20 P4 R4 | sigma] [--splits 10] [--dir D]   (job lines)
    python tools/compare_brpc_plantsim.py one     "<job line>"                                  (one job; skipped if its JSON exists)
    python tools/compare_brpc_plantsim.py summary [--dir figs/recall/s13/brpc_compare]          (tables.md, summary.json)

Streams (arms)
  repro   calib/run_plantSim_v3_std.run_plantSim, mode 1 of physical_data.csv, batch 20, 1024 particles, seeds 0-9, untouched
          except that the emulator bundle (saved with CUDA tensors) is loaded with map_location = cpu.
  PAPER   the same 1200 rows in the same order as a recall stream (dim_real.make_real_stream plant1, 20 rows, --row_split orig);
          every method, seeds 0-9 (particle noise only).  The published configurations on it must equal repro number for number.
  P20 R20 P4 R4   the streams of the v5.8 study (figs/recall/logs/s08_v58_run.sh: plant1 / plant1-replay, 20 / 4 rows, real
          responses, --row_split both, stream seeds 1080-1082, split ids 400 + 10 (seed - 1080) + j).
  The paper's runner reads a stream through its StreamClass; FedStream replaces it and hands out the RAW rows (W, R, M1, M2, Q;
  NetRevenue; minutes) of our batches, so the runner standardises them itself (GlobalTransformSep) and keeps its sigma_eps.
  At every batch the runner's standardised inputs and responses must equal ours element by element, and the batch-mean theta
  ours within 1e-9 min; otherwise the run stops.  Both sides store the sha256 of (x, y, theta, batch order): summary compares.

The paper's methods (METHODS): B-E and C-E = B-BRPC-E, C-BRPC-E of profile cpd_ablation_plus; RRA = B-BRPC-RRA of cpd_ablation;
B-E-k*, C-E-k* = profile markov_q_sweep.  A configuration = method, prior, restart:
  prior    paper = U[3, 21] min (the runner's); ours = U[1, 30] min (the box of the recall streams).  Set through the runner's
           module globals a_s, b_s, which its prior_sampler reads.
  restart  detect = the paper's detector;  oracle = the true segment starts are given and the detector is off.  C-E: the
           controller is "none" and the expert is replaced by a fresh one before the first batch of a segment (what its own alarm
           does); one expert, so nothing but the PF is left.  B-E, RRA: use_restart = False (no hard restart) and the experts are
           emptied before the first batch of a segment (the state of a new stream); the BOCPD run-length mixture inside a
           segment stays.
  The PF's weights never use the discrepancy (use_discrepancy False in the runner), so with one expert and no detector the theta
  posterior is the same for every discrepancy variant (tested).
  Matched noise (not the paper's setting): prior ours, oracle, with the runner's own option sigma_eps_s = 0.10, the floor of our
  noise scale; for every method on every run (C-E with its other configurations, B-E and RRA as jobs of part "sigma").
  fast: predict_batch / predict_complete (response metrics only, no random numbers) return constants; theta unchanged (tested).

Recall methods (module dim_screen with the v5.8 options, tuned file W = 0.25): flat (the local filter), original (eps 0.45, W 0.25)
and the v5.8 veto.  They know the segment starts (oracle change points) and use the prior U[1, 30].  The screen stops at n = 6
(m = 6); BorrowAll adds the batches n > 6 of every segment: the retained entrances and weights of n = 6 stay (--borrow_full of
the 1-D screen), the filter is Borrow.run itself (its per-query generator); a segment without candidates: flat.  The veto's
choice after n = 6 is that of n = 6 (summarize_v58.veto_choice).  Every n <= 6 value (estimates, lam, errors, the first segment
included) must equal the saved record of figs/recall/s08/v5.8 exactly, else the run stops.

Metrics (minutes; posterior mean after the batch's update against the batch's true theta; MODULE METRICS below)
  rmse       the paper's theta-RMSE: sqrt of the mean over ALL batches of a run of the squared error (summarize_metrics)
  mae        mean absolute error over all batches
  first, rev mean absolute error of n <= 3 (n = batch number in the true segment) at first visits (the stream's first segment
             left out, as in the v5.8 tables; first0 keeps it) and at revisits; mae_first, rmse_first, mae_rev, rmse_rev: over all
             batches of those segments
  level_*    the same by true level
Runs are averaged within a stream seed (splits), then over the seeds; paired differences are per seed.
Headline tables, kept apart: A = the paper's setting (20 rows per batch, monotone: the paper's own stream and P20), B = our setting
(4 rows per batch, replay with repeated levels: R4; first visits and revisits apart: recall can only help at revisits).  R20 and
P4 are secondary.
"""
from __future__ import annotations

import argparse
import contextlib
import hashlib
import io
import json
import math
import os
import sys
import time
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

VERSION = "brpc_compare 1"
OUT = "figs/recall/s13/brpc_compare"
SAVED = "figs/recall/s08/v5.8"
TUNED25 = "figs/recall/s06/tuned_v56_wflat0.25.json"
ARMS = {"P20": ("plant1", 20), "R20": ("plant1-replay", 20), "P4": ("plant1", 4), "R4": ("plant1-replay", 4)}
SEEDS, K0, SPLITS = (1080, 1081, 1082), 400, 10
REPRO_SEEDS = tuple(range(10))
FORBIDDEN_SEEDS, FORBIDDEN_IDS = range(1090, 1093), range(500, 530)
HORIZON, EARLY = 6, 3
PRIORS = {"paper": (3.0, 21.0), "ours": (1.0, 30.0)}
RESTARTS = ("detect", "oracle")
SIG = 0.10                                       # sigma_eps of the matched-noise rows = the floor of our s_t (SIGMA_PLANT)
METHODS = {"B-E": ("cpd_ablation_plus", "B-BRPC-E"), "C-E": ("cpd_ablation_plus", "C-BRPC-E"),
           "RRA": ("cpd_ablation", "B-BRPC-RRA")}
for _k in ("3e-03", "1e-02", "3e-02"):
    METHODS[f"B-E-k{_k}"] = ("markov_q_sweep", f"B-BRPC-E-new-k{_k}")
    METHODS[f"C-E-k{_k}"] = ("markov_q_sweep", f"C-BRPC-E-new-k{_k}")
MAIN = ("B-E", "C-E", "RRA")
OURS = ("flat", "original", "veto")
RULES = ("flat", "original", "mix:log:0")
PAPER_TABLE1 = {"Drifting": dict(zip(MAIN, (0.800, 0.809, 0.788))), "Sudden(5)": dict(zip(MAIN, (0.957, 1.056, 1.048))),
                "Mixed": dict(zip(MAIN, (1.580, 1.582, 1.537)))}
# mean and sd over the paper's 10 plant-simulation runs, both read off its Table 1 (theta-RMSE, Sudden(5): "mean +- standard deviation")
PAPER_SD = {"Sudden(5)": dict(zip(MAIN, (0.086, 0.238, 0.411)))}


def split_ids(seed: int, n: int = SPLITS) -> list:
    return [K0 + SPLITS * (int(seed) - SEEDS[0]) + j for j in range(n)]


def guard(seed, split_id=None) -> None:
    if int(seed) in FORBIDDEN_SEEDS or (split_id is not None and int(split_id) in FORBIDDEN_IDS):
        raise SystemExit(f"seed {seed}, split id {split_id}: reserved for v5.12, refused")


# ------------------------------------------------------------------------------------------------ the paper's runner
_R = None


def runner():
    """calib/run_plantSim_v3_std with its pipeline (transforms, emulator) initialised; the bundle's CUDA tensors go to the CPU."""
    global _R
    if _R is None:
        import joblib  # noqa: F401
        import torch
        os.chdir(ROOT)
        orig = torch.storage._load_from_bytes
        if not torch.cuda.is_available():
            torch.storage._load_from_bytes = lambda b: torch.load(io.BytesIO(b), map_location="cpu", weights_only=False)
        try:
            with contextlib.redirect_stdout(io.StringIO()):
                import calib.run_plantSim_v3_std as R
                R.init_pipeline()
        finally:
            torch.storage._load_from_bytes = orig
        R.tqdm = lambda it, **k: it                    # no progress bars
        _R = R
    return _R


def rebuilt(arm: str, seed: int, split_id=None):
    """Our stream of an arm (dim_real.make_real_stream), real responses."""
    from calib.recall import dim_real
    guard(seed, split_id)
    if arm == "PAPER":
        return dim_real.make_real_stream("plant1", int(seed), batch=20)
    name, B = ARMS[arm]
    return dim_real.make_real_stream(name, int(seed), batch=B, row_split="both", split_id=int(split_id), response="real")


def digest(st) -> str:
    h = hashlib.sha256()
    for b in st.batches:
        for v in (b["x"], b["y"], b["th"]):
            h.update(np.ascontiguousarray(np.asarray(v, np.float64)).tobytes())
        h.update(repr((int(b["seg"]), int(b["reg"]))).encode())
    return h.hexdigest()


def truth_minutes(st) -> np.ndarray:
    return st.fam.err_zero + st.fam.err_scale * np.array([float(np.asarray(b["th"]).reshape(-1)[0]) for b in st.batches])


def segments_of(st) -> list:
    return [dict(tau=int(s["tau"]), len=int(s["len"]), reg=int(s["reg"]), revisit=bool(s["revisit"])) for s in st.segments]


class FedStream:
    """Stands in for the runner's StreamClass: our batches as raw rows, each checked against our standardised batch."""

    def __init__(self, st, R):
        from calib.recall import dim_real
        d = dim_real.plant_frame(1)
        self.X = d[list(dim_real.X_COLS)].to_numpy(np.int64)
        self.y = d["NetRevenue"].to_numpy(np.float64)
        self.th = d["CustomerLbd_min"].to_numpy(np.float64)
        self.st, self.R, self.i = st, R, 0
        self.truth = truth_minutes(st)

    def next(self, batch_size: int):
        if self.i >= len(self.st.batches):
            raise StopIteration
        b = self.st.batches[self.i]
        r = np.asarray(b["rows"], int)
        X, y, th = self.X[r], self.y[r], self.th[r]
        self.check(b, X, y, th, int(batch_size), self.i)
        self.i += 1
        return X, y, th

    def check(self, b, X, y, th, B: int, i: int) -> None:
        R = self.R
        xs, ys = R.batch_X_base_to_s(R.gt, X).numpy(), R.batch_y_to_s(R.gt, y).numpy()
        if len(y) != B or not np.array_equal(xs, b["x"]) or not np.array_equal(ys, b["y"]) or \
                abs(float(np.mean(th)) - self.truth[i]) > 1e-9:
            raise AssertionError(f"batch {i}: the runner's standardised batch is not the recall stream's")


@contextlib.contextmanager
def patched(R, st=None, prior: str = "paper", boundaries=None, fast: bool = False, log=None):
    """The runner's names replaced for one run: StreamClass (st), a_s / b_s (prior), OnlineBayesCalibrator (oracle restarts at
    the batch indices `boundaries`, None = the paper's detector; fast; per-batch diagnostics into log)."""
    keep = {k: getattr(R, k) for k in ("StreamClass", "a_s", "b_s", "OnlineBayesCalibrator")}
    base = keep["OnlineBayesCalibrator"]
    lo, hi = PRIORS[prior]

    class Calibrator(base):
        def __init__(self, *a, **k):
            super().__init__(*a, **k)
            self._i = 0
            if boundaries is not None:
                self.bocpd.config.use_restart = False           # BOCPD: no hard restart
                if hasattr(self.bocpd, "controller_name"):      # single-segment controller: no detector
                    self.bocpd.controller_name = "none"

        def step_batch(self, X, Y, verbose=False):
            i, forced = self._i, False
            if boundaries is not None and i in boundaries:
                self.bocpd.experts = []                         # the next update starts from the prior, as at the stream's start
                if hasattr(self.bocpd, "_reset_detector_state"):
                    self.bocpd._reset_detector_state()
                forced = i > 0
            rec = super().step_batch(X, Y, verbose=verbose)
            if boundaries is not None and bool(rec.get("did_restart", False)):
                raise AssertionError("the detector fired with oracle restarts on")
            if forced:
                rec = dict(rec, did_restart=True, restart_mode="oracle")
            self._i += 1
            if log is not None:
                log.append(particle_facts(self.bocpd.experts, R.gt.theta_mu, R.gt.theta_sd, lo, hi))
            return rec

        if fast:
            def predict_batch(self, X):
                import torch
                n = X.shape[0]
                return dict(mu=torch.zeros(n, dtype=torch.float64), var=torch.ones(n, dtype=torch.float64))

            def predict_complete(self, X, y):
                import torch
                return dict(crps_sim=torch.zeros(()), experts_logpred=[], var_sim=None)

    try:
        R.OnlineBayesCalibrator = Calibrator
        if st is not None:
            R.StreamClass = lambda *a, **k: FedStream(st, R)
        R.a_s, R.b_s = (lo - R.gt.theta_mu) / R.gt.theta_sd, (hi - R.gt.theta_mu) / R.gt.theta_sd
        yield
    finally:
        for k, v in keep.items():
            setattr(R, k, v)


def particle_facts(experts, mu: float, sd: float, lo: float, hi: float) -> tuple:
    """(smallest, largest particle in minutes, posterior mass outside the prior range, number of experts) after a batch."""
    out, tot, a, b = 0.0, 0.0, math.inf, -math.inf
    for e in experts:
        th = mu + sd * e.pf.particles.theta[:, 0].detach().numpy()
        w = e.pf.particles.weights().numpy() * math.exp(e.log_mass)
        out += float(w[(th < lo) | (th > hi)].sum())
        tot += float(w.sum())
        a, b = min(a, float(th.min())), max(b, float(th.max()))
    return a, b, out / max(tot, 1e-300), len(experts)


def method_meta(R, method: str) -> dict:
    prof, name = METHODS[method]
    return {name: dict(R.build_methods(prof)[name], num_particles=1024)}


def run_brpc(method: str, seed: int, st=None, prior: str = "paper", restart: str = "detect", fast: bool = True, batch: int = 20,
             sigma_eps_s=None) -> dict:
    """One configuration of one of the paper's methods through run_plantSim; st None: the paper's own mode 1 stream."""
    R = runner()
    meta = method_meta(R, method)
    if sigma_eps_s is not None:
        for m in meta.values():
            m["sigma_eps_s"] = float(sigma_eps_s)
    if restart == "oracle" and st is None:
        raise ValueError("oracle restarts need a stream with segments")
    bounds = {int(s["tau"]) for s in st.segments} if restart == "oracle" else None
    log: list = []
    t0 = time.perf_counter()
    with patched(R, st, prior, bounds, fast, log), contextlib.redirect_stdout(io.StringIO()):
        res = R.run_plantSim(1, meta, batch, csv_path=str(ROOT / "physical_data.csv"), seed=int(seed))
    (r,) = res.values()
    a = np.array(log, float)
    ev = R._plantsim_event_stats(r, mode=1)
    return dict(method=method, prior=prior, restart=restart, sigma_eps_s=sigma_eps_s, seed=int(seed), fast=bool(fast),
                theta=[float(v) for v in r["theta_hist"]], truth=[float(v) for v in r["gt_theta_hist"]],
                sd=[float(math.sqrt(max(v, 0.0))) for v in r["theta_var_hist"]],
                restarts=[[i, m] for i, m in enumerate(r["restart_mode_hist"]) if m != "none"],
                rmse_runner=float(R.summarize_metrics(r)["theta_rmse"]),
                precision_at2=ev["precision_at2"], recall_at2=ev["recall_at2"],
                pmin=np.round(a[:, 0], 4).tolist(), pmax=np.round(a[:, 1], 4).tolist(), out_mass=np.round(a[:, 2], 6).tolist(),
                n_experts=a[:, 3].astype(int).tolist(), seconds=time.perf_counter() - t0)


# ------------------------------------------------------------------------------------------------ the recall methods
def borrow_all():
    """dim_borrow.Borrow that goes on after n = 6 to the end of every segment (module text)."""
    from calib.recall import dim_borrow as B

    class BorrowAll(B.Borrow):
        def setup(self, **k):
            super().setup(**k)
            self.later = []                # (t, n, tau, fired, est flat, est original), n > HORIZON

        def _later(self, fusers, tau, ents, g):
            (_, (pf, _al)), = fusers.items()
            for t in range(tau + HORIZON, self._end[int(tau)] + 1):
                cache: dict = {}
                loc = self.run(cache, pf, [], [], True, tau, t)["est"]
                rec = self.run(cache, pf, ents[g["pos"]], g["w"], False, tau, t)["est"] if g else loc
                self.later.append((int(t), int(t - tau + 1), int(tau), bool(g), float(loc[0]), float(rec[0])))

        def query(self, fusers, ents, n, tau, t, D2, g, same, th_star_t):
            super().query(fusers, ents, n, tau, t, D2, g, same, th_star_t)
            if n == HORIZON:
                self._later(fusers, tau, ents, g)

        def no_history(self, fusers, tau, n_max, visit):
            super().no_history(fusers, tau, n_max, visit)
            if n_max == HORIZON:
                self._later(fusers, tau, None, None)

    return BorrowAll(RULES)


def same_as_saved(rec: dict, saved: dict) -> int:
    """Asserts that every n <= 6 number of a rebuilt run equals the saved v5.8 record (exact); the number of values compared."""
    v = "floor|none"
    if rec["queries"]["t"] != saved["queries"]["t"] or rec["queries"]["visit"] != saved["queries"]["visit"] or \
            rec["queries"]["tau"] != saved["queries"]["tau"] or rec["queries"]["k"] != saved["queries"]["k"]:
        raise AssertionError("the queries are not those of the saved record")
    a, b, n = rec["borrow"]["res"][v], saved["borrow"]["res"][v], 0
    pairs = [(a[r][k], b[r][k]) for r in RULES for k in ("est", "mae", "fired")] + [(a["mix:log:0"]["lam"], b["mix:log:0"]["lam"])]
    a, b = rec["borrow"]["no_hist"]["res"][v], saved["borrow"]["no_hist"]["res"][v]
    pairs += [(a[k], b[k]) for k in ("est", "mae")]
    for x, y in pairs:
        x, y = np.asarray(x, float), np.asarray(y, float)
        if x.shape != y.shape or not np.array_equal(x, y):
            raise AssertionError("an n <= 6 value differs from the saved record")
        n += x.size
    return n


def run_ours(arm: str, seed: int, split_id=None) -> dict:
    """flat, original and the veto on every batch of our stream (module text)."""
    from calib.recall import dim_screen as D
    from calib.recall import summarize_v58 as V
    t0 = time.perf_counter()
    st = rebuilt(arm, seed, split_id)
    bo = borrow_all()
    rec = D.screen_stream(st, D.load_settings(TUNED25), M=1024, horizon=HORIZON, s2_modes=["floor"], cov_modes=["none"], kappa=4.0,
                          eval_kind="sobol", n_eval=64, seed=int(seed), phase="real", sources=["flat"], M_query=1024,
                          mc_scale="auto", borrow=bo)
    checked = 0
    if arm != "PAPER":
        saved = json.loads((ROOT / SAVED / f"{arm}_s{int(seed)}_k{int(split_id):03d}.json").read_text(encoding="utf-8"))
        checked = same_as_saved(json.loads(json.dumps(D._clean(rec))), saved)
    T, Q, r = len(st.batches), rec["queries"], rec["borrow"]["res"]["floor|none"]
    nh = rec["borrow"]["no_hist"]
    est = {k: np.full(T, np.nan) for k in ("flat", "original")}
    n, tau, fired, lam = np.zeros(T, int), np.zeros(T, int), np.zeros(T, bool), np.full(T, np.nan)
    for t, nn, ta, e in zip(nh["queries"]["t"], nh["queries"]["n"], nh["queries"]["tau"], nh["res"]["floor|none"]["est"]):
        n[t], tau[t], est["flat"][t], est["original"][t] = nn, ta, e[0], e[0]
    for i, t in enumerate(Q["t"]):
        n[t], tau[t], fired[t], lam[t] = Q["n"][i], Q["tau"][i], r["original"]["fired"][i], r["mix:log:0"]["lam"][i]
        for k in est:
            est[k][t] = r[k]["est"][i][0]
    for t, nn, ta, f, a, b in bo.later:
        n[t], tau[t], fired[t], est["flat"][t], est["original"][t] = nn, ta, f, a, b
    if not all(np.isfinite(v).all() for v in est.values()):
        raise AssertionError("a batch without an estimate")
    take = V.veto_choice(n, fired, lam, tau)
    est["veto"] = np.where(take, est["original"], est["flat"])
    zero, scale = st.fam.err_zero, st.fam.err_scale
    return dict(version=VERSION, part="ours", arm=arm, seed=int(seed), split_id=split_id, digest=digest(st), segments=segments_of(st),
                truth=truth_minutes(st).tolist(), n=n.tolist(), fired=fired.tolist(), veto_takes=take.tolist(),
                theta={k: (zero + scale * v).tolist() for k, v in est.items()}, checked_values=int(checked),
                seconds=time.perf_counter() - t0)


# ------------------------------------------------------------------------------------------------ METRICS
def metrics(theta, truth, segments, early: int = EARLY) -> dict:
    """The metrics of one run (module text), from the estimates and true thetas of all batches and the true segments."""
    e = np.asarray(theta, float) - np.asarray(truth, float)
    T = len(e)
    n, rev, seg = np.zeros(T, int), np.zeros(T, bool), np.zeros(T, int)
    for k, s in enumerate(segments):
        a, b = s["tau"], s["tau"] + s["len"]
        n[a:b], rev[a:b], seg[a:b] = np.arange(1, b - a + 1), s["revisit"], k
    if T != sum(s["len"] for s in segments) or (n == 0).any():
        raise ValueError("the segments do not cover the batches")
    ab, E = np.abs(e), n <= early

    def m(sel):
        return float(ab[sel].mean()) if sel.any() else float("nan")
    lv = np.round(np.asarray(truth, float), 6)

    def r(sel):
        return float(np.sqrt((e[sel] ** 2).mean())) if sel.any() else float("nan")
    F = ~rev & (seg > 0)
    out = dict(rmse=float(np.sqrt((e ** 2).mean())), mae=float(ab.mean()), first=m(E & F), first0=m(E & ~rev), rev=m(E & rev), late=m(~E),
               mae_first=m(F), mae_rev=m(rev), rmse_first=r(F), rmse_rev=r(rev))
    out["level"] = {f"{v:g}": dict(mae=m(lv == v), rmse=float(np.sqrt((e[lv == v] ** 2).mean())), bias=float(e[lv == v].mean()),
                                   early=m(E & (lv == v)), n1=m((n == 1) & (lv == v)), late=m(~E & (lv == v)))
                    for v in np.unique(lv)}
    out["level"]["<= 20"] = dict(rmse=float(np.sqrt((e[lv <= 20.0] ** 2).mean())), mae=m(lv <= 20.0))
    return out


def seed_means(rows: list) -> dict:
    """{seed: mean over the seed's runs} of the scalar metrics of rows (seed, metrics)."""
    out: dict = {}
    for s in sorted({s for s, _ in rows}):
        ms = [m for q, m in rows if q == s]
        out[s] = {k: float(np.mean([m[k] for m in ms])) for k in SCALARS}
    return out


# ------------------------------------------------------------------------------------------------ jobs
GRID = (("paper", "detect"), ("paper", "oracle"), ("ours", "detect"), ("ours", "oracle"))


def job_lines(parts, splits: int, methods=MAIN, folder=OUT) -> list:
    """name|part|arm|seed|K|method, the long ones first."""
    out = []
    for p in parts:
        if p == "repro":
            out += [f"repro_{m}_s{s:02d}|repro||{s}||{m}" for m in METHODS for s in REPRO_SEEDS]
        elif p == "PAPER":
            out += [f"ours_PAPER_s{s:02d}|ours|PAPER|{s}||" for s in REPRO_SEEDS]
            out += [f"brpc_PAPER_{m}_s{s:02d}|brpc|PAPER|{s}||{m}" for m in methods for s in REPRO_SEEDS]
        elif p == "sigma":                       # B-E and RRA with sigma_eps 0.10 on exactly the runs of the C-E record (folder)
            have = [json.loads(q.read_text(encoding="utf-8")) for q in sorted((Path(folder) / "runs").glob("brpc_*_C-E_*.json"))]
            for a in ("PAPER", "R4", "P20", "R20", "P4"):
                for m in ("RRA", "B-E"):
                    for r in have:
                        if r["arm"] == a:
                            k = r["split_id"]
                            tail = f"s{r['seed']:02d}" if k is None else f"s{r['seed']}_k{k:03d}"
                            out.append(f"sigma_{a}_{m}_{tail}|sigma|{a}|{r['seed']}|{'' if k is None else k}|{m}")
        else:
            for j in range(splits):
                for s in SEEDS:
                    k = split_ids(s)[j]
                    out.append(f"ours_{p}_s{s}_k{k:03d}|ours|{p}|{s}|{k}|")
                    out += [f"brpc_{p}_{m}_s{s}_k{k:03d}|brpc|{p}|{s}|{k}|{m}" for m in methods]
    return out


def write(path, obj) -> None:
    from calib.recall.dim_screen import write_json_atomic
    write_json_atomic(str(path), obj)


def do_brpc(arm, seed, K, method, part: str = "brpc") -> dict:
    """The four configurations (prior x restart) of a method on one of our streams; particle seed = K (PAPER: the seed).  The
    matched-noise configuration (prior ours, oracle, sigma_eps 0.10): with them for C-E, as part "sigma" alone for B-E and RRA."""
    st = rebuilt(arm, seed, K)
    ps = int(seed) if K is None else int(K)
    B = int(st.batches[0]["N"])
    configs = [run_brpc(method, ps, st, p, r, batch=B) for p, r in GRID] if part == "brpc" else []
    if method == "C-E" or part == "sigma":
        configs.append(run_brpc(method, ps, st, "ours", "oracle", batch=B, sigma_eps_s=SIG))
    tr = truth_minutes(st)
    for c in configs:
        if len(c["truth"]) != len(tr) or np.abs(np.array(c["truth"]) - tr).max() > 1e-9:
            raise AssertionError("the runner's true thetas are not the stream's")
    return dict(version=VERSION, part=part, arm=arm, seed=int(seed), split_id=K, method=method, digest=digest(st),
                segments=segments_of(st), truth=tr.tolist(), configs=configs)


def do_repro(method, seed) -> dict:
    """The paper's code path unchanged (mode 1, batch 20, every batch), one method per call (the seed is set before it)."""
    st = rebuilt("PAPER", seed)
    c = run_brpc(method, seed, None, "paper", "detect", fast=False)
    if np.abs(np.array(c["truth"]) - truth_minutes(st)).max() > 1e-9:
        raise AssertionError("mode 1 of the runner is not the plant1 stream")
    return dict(version=VERSION, part="repro", arm="PAPER", seed=int(seed), method=method, digest=digest(st),
                segments=segments_of(st), truth=truth_minutes(st).tolist(), configs=[c])


def do_one(line: str, folder) -> None:
    name, part, arm, seed, K, method = line.split("|")
    path = Path(folder) / "runs" / f"{name}.json"
    if path.is_file() and path.stat().st_size:
        return
    K = int(K) if K else None
    guard(seed, K)
    rec = (do_repro(method, int(seed)) if part == "repro" else run_ours(arm, int(seed), K) if part == "ours"
           else do_brpc(arm, int(seed), K, method, part))
    write(path, rec)
    print(f"DONE {name}", flush=True)


# ------------------------------------------------------------------------------------------------ summary
SCALARS = ("rmse", "mae", "first", "first0", "rev", "late", "mae_first", "mae_rev", "rmse_first", "rmse_rev")
PUB = ("paper", "detect")
COLS = ("rmse", "mae", "first", "rev", "late", "mae_first", "mae_rev", "rmse_first", "rmse_rev")
HEAD = {"rmse": "RMSE, all batches", "mae": "MAE, all batches", "first": "early MAE, first visits", "rev": "early MAE, revisits",
        "late": "MAE, n > 3", "mae_first": "MAE, all batches of first visits", "mae_rev": "MAE, all batches of revisits",
        "rmse_first": "RMSE, all batches of first visits", "rmse_rev": "RMSE, all batches of revisits"}
LV = ("5", "10", "15", "20", "25", "30")


def cname(method, prior, restart, sig=None) -> str:
    """The name of a configuration in the tables."""
    return f"{method}, prior {'[3, 21]' if prior == 'paper' else '[1, 30]'}, {restart}" + (f", sigma_eps {sig:g}" if sig else "")


def f3(v) -> str:
    return "-" if v is None or not math.isfinite(v) else f"{v:.3f}"


def md(head, rows) -> str:
    return "\n".join(["| " + " | ".join(head) + " |", "|" + "---|" * len(head)] + ["| " + " | ".join(map(str, r)) + " |" for r in rows])


def load(folder) -> tuple:
    """(ours {(arm, seed, K): rec}, brpc {(arm, seed, K, method): rec}, repro {(method, seed): rec}); the stream of a recall run
    and of the paper's methods must have the same digest, segments and truth."""
    ours, brpc, repro, extra = {}, {}, {}, []
    for p in sorted((Path(folder) / "runs").glob("*.json")):
        r = json.loads(p.read_text(encoding="utf-8"))
        guard(r["seed"], r.get("split_id"))
        if r["part"] == "ours":
            ours[(r["arm"], r["seed"], r["split_id"])] = r
        elif r["part"] == "brpc":
            brpc[(r["arm"], r["seed"], r["split_id"], r["method"])] = r
        elif r["part"] == "sigma":
            extra.append(r)
        else:
            repro[(r["method"], r["seed"])] = r
    for r in extra:                                 # the matched-noise configuration joins the run's other configurations
        b = brpc[(r["arm"], r["seed"], r["split_id"], r["method"])]
        if any(b[x] != r[x] for x in ("digest", "segments", "truth")) or {c["seed"] for c in b["configs"] + r["configs"]} != {b["configs"][0]["seed"]}:
            raise AssertionError(f"{r['arm']} seed {r['seed']} split {r['split_id']} {r['method']}: the matched-noise run is not of the same run")
        b["configs"] = b["configs"] + r["configs"]
    for (arm, s, k, m), r in brpc.items():
        o = ours.get((arm, s, k))
        if o is not None and (o["digest"], o["segments"]) != (r["digest"], r["segments"]):
            raise AssertionError(f"{arm} seed {s} split {k} {m}: not the stream of the recall run")
        if arm == "PAPER" and (m, s) in repro and repro[(m, s)]["configs"][0]["theta"] != r["configs"][0]["theta"]:
            raise AssertionError(f"PAPER seed {s} {m}: the published configuration on the fed stream is not the unchanged runner's")
    return ours, brpc, repro


def complete(r: dict) -> bool:
    """Whether a run of a method holds each of its five configurations once: GRID at sigma_eps 0.05 and the matched-noise one."""
    want = [(p, q, None) for p, q in GRID] + [("ours", "oracle", SIG)]
    return sorted(((c["prior"], c["restart"], c["sigma_eps_s"]) for c in r["configs"]), key=str) == sorted(want, key=str)


def paired(a: dict, b: dict, key: str) -> dict:
    """a - b per seed (seed means) and their mean."""
    d = {s: a[s][key] - b[s][key] for s in a if s in b}
    return dict(mean=float(np.mean(list(d.values()))), seeds={str(s): v for s, v in d.items()})


def factors(v: dict) -> dict:
    """The change from the published configuration to the one with our prior and the true change points, in both orders (they
    interact: a restart to U[3, 21] is harmful at 25 and 30 min).  v: {(prior, restart): value}."""
    pd, po, od, oo = (v[x] for x in GRID)
    return dict(prior_first=od - pd, restart_last=oo - od, restart_first=po - pd, prior_last=oo - po, total=oo - pd)


def do_repro_table(repro) -> tuple:
    """Per method variant over the seeds: theta-RMSE over the 60 batches (and the first 50: levels 5-25), restarts, precision."""
    out = {}
    for m in METHODS:
        rs = [repro[(m, s)] for s in REPRO_SEEDS if (m, s) in repro]
        if not rs:
            continue
        c = [r["configs"][0] for r in rs]
        full = [metrics(x["theta"], x["truth"], r["segments"]) for x, r in zip(c, rs)]
        e = [np.array(x["theta"]) - np.array(x["truth"]) for x in c]
        if max(abs(a["rmse"] - x["rmse_runner"]) for a, x in zip(full, c)) > 1e-9:
            raise AssertionError("theta-RMSE differs from the runner's summarize_metrics")
        # a restart that redraws theta from U[3, 21] while the truth is 30 min (batches 50-59; "delta_only" keeps the particles)
        last = np.array([any(b >= 50 and k != "delta_only" for b, k in x["restarts"]) for x in c])
        q = np.array([a["rmse"] for a in full])

        def g(v):
            return float(np.mean(v)), float(np.std(v, ddof=1)) if len(v) > 1 else float("nan")
        out[m] = dict(n=len(c), rmse=g([a["rmse"] for a in full]), rmse50=g([float(np.sqrt((x[:50] ** 2).mean())) for x in e]),
                      mae=g([a["mae"] for a in full]), restarts=g([len(x["restarts"]) for x in c]),
                      precision=g([x["precision_at2"] for x in c]), recall=g([x["recall_at2"] for x in c]),
                      median=float(np.median(q)), redraw30=int(last.sum()),
                      rmse_redraw30=float(q[last].mean()) if last.any() else float("nan"),
                      rmse_other=float(q[~last].mean()) if (~last).any() else float("nan"),
                      seeds={str(r["seed"]): a["rmse"] for a, r in zip(full, rs)},
                      paper=PAPER_TABLE1["Sudden(5)"].get(m[:3]))
    rows = [[m, v["n"], f"{v['rmse'][0]:.3f} +- {v['rmse'][1]:.3f}",
             f"{f3(v['paper'])} +- {f3(PAPER_SD['Sudden(5)'].get(m[:3]))}", f3(v["median"]),
             f"{v['redraw30']}: {f3(v['rmse_redraw30'])} / {f3(v['rmse_other'])}", f"{v['rmse50'][0]:.3f} +- {v['rmse50'][1]:.3f}",
             f"{v['restarts'][0]:.1f} +- {v['restarts'][1]:.1f}", f3(v["precision"][0]), f3(v["recall"][0])] for m, v in out.items()]
    return out, md(["method", "seeds", "theta-RMSE, 60 batches", "paper (its B- / C-BRPC / RRA)", "median",
                    "runs that redraw theta from [3, 21] at 30 min: their mean / the other runs' mean", "first 50 batches (5-25 min)",
                    "restarts", "precision@2", "recall@2"], rows)


def arm_summary(arm: str, ours: dict, brpc: dict) -> dict:
    """Every cell of an arm on the runs every method has (common runs); recall methods also on all their runs."""
    mine = {(s, k): r for (a, s, k), r in ours.items() if a == arm}
    theirs = {m: {(s, k): r for (a, s, k, q), r in brpc.items() if a == arm and q == m and complete(r)} for m in METHODS}
    theirs = {m: v for m, v in theirs.items() if v}
    if not mine or not set(MAIN) <= set(theirs):
        return {}
    common = sorted(set(mine).intersection(*[set(v) for v in theirs.values()]))
    if not common:
        return {}
    cells: dict = {}
    for name in OURS:
        cells[name] = [(s, metrics(mine[(s, k)]["theta"][name], mine[(s, k)]["truth"], mine[(s, k)]["segments"])) for s, k in common]
    facts: dict = {}
    for m, v in theirs.items():
        for s, k in common:
            r = v[(s, k)]
            for c in r["configs"]:
                nm = cname(m, c["prior"], c["restart"], c["sigma_eps_s"])
                cells.setdefault(nm, []).append((s, metrics(c["theta"], c["truth"], r["segments"])))
                facts.setdefault(nm, []).append(range_facts(c, r["segments"]))
    sm = {c: seed_means(v) for c, v in cells.items()}
    out = dict(runs=len(common), runs_ours=len(mine), seeds=sorted({s for s, _ in common}), cells={}, pairs={}, factors={},
               common=[list(x) for x in common])
    for c, v in sm.items():
        out["cells"][c] = {q: float(np.mean([v[s][q] for s in v])) for q in SCALARS}
        out["cells"][c]["seeds"] = {str(s): v[s] for s in v}
        lv: dict = {}
        for L in list(LV) + ["<= 20"]:
            keys = cells[c][0][1]["level"].get(L, {})
            lv[L] = {q: float(np.mean([np.mean([m["level"][L][q] for t, m in cells[c] if t == s]) for s in v])) for q in keys}
        out["cells"][c]["level"] = lv
        if c in facts:
            fc = facts[c]
            out["cells"][c]["facts"] = {q: float(np.mean([x[q] for x in fc])) for q in fc[0]}
    for a in ("veto", "flat"):
        for c in sm:
            if c not in OURS or (a == "veto" and c != "veto"):
                out["pairs"][f"{a} - ({c})"] = {q: paired(sm[a], sm[c], q) for q in COLS}
    for m in theirs:
        out["factors"][m] = {}
        for q in COLS:
            v = {x: out["cells"][cname(m, *x)][q] for x in GRID}
            sig = cname(m, "ours", "oracle", SIG)
            rest = paired(sm["flat"], sm[sig], q)
            out["factors"][m][q] = dict(factors(v), noise=out["cells"][sig][q] - v[("ours", "oracle")], rest=rest["mean"],
                                        rest_seeds=rest["seeds"], recall=out["cells"]["veto"][q] - out["cells"]["flat"][q])
    allm = {name: seed_means([(s, metrics(r["theta"][name], r["truth"], r["segments"])) for (s, k), r in mine.items()]) for name in OURS}
    out["ours_all_runs"] = {n: {q: float(np.mean([v[s][q] for s in v])) for q in SCALARS} for n, v in allm.items()}
    return out


def range_facts(c: dict, segments) -> dict:
    """How a run behaves at 25 and 30 min (levels 4, 5) against its prior range: per level the largest particle, the share of
    batches with more than half of the posterior mass outside the prior range, |error| at n = 1, 2, 3, and at the last batch; and
    over the whole run the smallest and largest particle, the restarts (all; those that draw theta anew) and the share of the true
    change points with a restart in the first 3 batches of the new segment (hit: theta drawn anew; hit_any: any restart)."""
    pmax, om = np.array(c["pmax"]), np.array(c["out_mass"])
    e = np.abs(np.array(c["theta"]) - np.array(c["truth"]))
    redraw = {b for b, k in c["restarts"] if k != "delta_only"}        # theta drawn anew; "delta_only" resets the discrepancy only
    either = {b for b, _ in c["restarts"]}
    cps = [s["tau"] for s in segments[1:]]
    out = dict(pmin=float(min(c["pmin"])), pmax=float(pmax.max()), restarts=float(len(c["restarts"])), redraws=float(len(redraw)),
               hit=float(np.mean([any(t + i in redraw for i in range(3)) for t in cps])),
               hit_any=float(np.mean([any(t + i in either for i in range(3)) for t in cps])))
    for reg, L in ((4, "25"), (5, "30")):
        segs = [s for s in segments if s["reg"] == reg]
        idx = np.concatenate([np.arange(s["tau"], s["tau"] + s["len"]) for s in segs])
        out[f"pmax{L}"] = float(pmax[idx].max())
        out[f"out{L}"] = float((om[idx] > 0.5).mean())
        for n in (1, 2, 3):
            out[f"e{L}_n{n}"] = float(np.mean([e[s["tau"] + n - 1] for s in segs]))
        out[f"e{L}_last"] = float(np.mean([e[s["tau"] + s["len"] - 1] for s in segs]))
    return out


def check_v58(folder, arms) -> str:
    """flat, original and veto early MAE of all runs of an arm against figs/recall/s08/v5.8/summary.json (same definition)."""
    s = json.loads((ROOT / SAVED / "summary.json").read_text(encoding="utf-8"))["plantsim"]
    names, bad, n = {"flat": "flat", "original": "(0.45, 0.25)", "veto": "veto"}, 0.0, 0
    for a, v in arms.items():
        if a not in s or v["runs_ours"] != len(SEEDS) * SPLITS:
            continue
        for k, nm in names.items():
            for q, m in (("first", "first"), ("rev", "rev")):
                x = (s[a]["cells"][nm].get(m) or {}).get("mae")
                y = v["ours_all_runs"][k][q]
                if x is None or not math.isfinite(y):
                    continue
                bad, n = max(bad, abs(x - y)), n + 1
    return f"{n} early MAE of flat, original and veto (all runs of an arm) against {SAVED}/summary.json: largest difference {bad:.2e} min"


INFO = {"flat": ("given", "[1, 30]", ">= 0.10", "no"), "original": ("given", "[1, 30]", ">= 0.10", "yes"),
        "veto": ("given", "[1, 30]", ">= 0.10", "yes")}


OUTSIDE = {"R4": ("4 rows per batch (the paper: 20), segments of 12 batches, levels in random order: consecutive levels differ by up to "
                  "25 min (5 min on the paper's stream)"),
           "R20": ("segments of only 6 or 4 batches (the paper's stream: 10), levels in random order: consecutive levels differ by up "
                   "to 25 min (5 min on the paper's stream)"),
           "P4": "4 rows per batch (the paper: 20)"}
RUNS = {"PAPER": 10, "P20": 30, "R4": 18, "R20": 9, "P4": 3}          # the runs of the study
MATCHED = ("Reading the rows.  *As published*: their detector, prior and noise.  *Our information*: their filter given the true change "
           "points and our prior [1, 30], their noise sigma_eps 0.05.  *Matched noise*: the same with sigma_eps 0.10 = the floor of our "
           "noise scale (our filter uses s_t^2 = max(0.10^2, smallest SSE of the batch / N)).  0.10 is our constant (the emulator's "
           "error on held-out simulator rows), not theirs.  The matched-noise rows are the like-for-like comparison: same rows, change "
           "points, prior and noise floor (ours exceeds the floor in 11-30 % of batches, theirs is fixed); what is left is the rest of the filter and, for original and veto, recall.")
SEEDNOTE = ("All arms are redraws of the same 1200 rows, so the per-seed differences are not independent replications.")
COLNOTE = ("First-visit columns leave out the stream's first segment (as the v5.8 tables do); RMSE, MAE and MAE n > 3 over all "
           "batches include it.")


def outside(arms) -> str:
    """Why the published rows of these arms are no comparison with the paper."""
    return ("(x) Outside the paper's setting, shown for completeness and not as a comparison; compare with the matched-noise rows.  "
            + "  ".join(f"{a}: {OUTSIDE[a]}." for a in arms) + "  C-BRPC's detector cannot alarm before the 5th batch after its last "
            "restart (3 warm-up batches, then one more), so a change soon after a restart is seen late; B-E and RRA have a shorter minimum "
            "(2 batches, 3 at 4 rows: a cooldown of 10 rows); after a missed change C-E's particles only move by a random walk of sd 0.84 "
            "min per resampled batch (B-E and RRA also get a fresh prior expert every batch); the prior [3, 21] leaves out two of the "
            "six levels (25 and 30 min).")


def splits_note(a: str, v: dict) -> str:
    """How many of the 30 splits an arm uses; stops if they are not the first of every seed."""
    n = v["runs"] // len(SEEDS)
    if [tuple(x) for x in v["common"]] != [(s, k) for s in SEEDS for k in split_ids(s, n)]:
        raise AssertionError(f"{a}: the runs are not the first {n} splits of every seed")
    return f"{a}: {v['runs']} of 30 splits" + ("" if v["runs"] == 30 else ", the first of every seed" if n == 1 else f", the first {n} of every seed") + (
        "" if v["runs"] == RUNS[a] else f" [INCOMPLETE: {RUNS[a]} planned]")


def headline(arms: dict, rep: dict) -> list:
    """Table A (the paper's own stream, P20) and table B (R4) with what every method is given; the secondary arms R20 and P4."""
    sig = [cname(m, "ours", "oracle", SIG) for m in MAIN]
    rows_of = list(OURS) + [cname(m, *PUB) for m in MAIN] + [cname(m, "ours", "oracle") for m in MAIN] + sig
    L = []

    def info(c):
        return INFO.get(c) or (("found by its detector", "[3, 21]", "0.05", "no") if c.endswith("detect") else
                               ("given", "[1, 30]", "0.10" if c in sig else "0.05", "no"))

    def label(c, out=False):
        m = c.split(", ")[0]
        return c if c in INFO else f"{m}, as published{' (x)' if out else ''}" if c.endswith("detect") else (
            f"**{m}, matched noise**" if c in sig else f"{m}, our information")

    def seeds(v, c, q):
        pr = v["pairs"].get(f"veto - ({c})")
        return " / ".join(f"{x:+.3f}" for x in pr[q]["seeds"].values()) if pr else ""
    A, Pp, B = arms.get("P20"), arms.get("PAPER"), arms.get("R4")
    given = ["method", "change points", "prior, min", "noise", "recalls history"]
    if A and Pp:
        t1, own, ve = PAPER_TABLE1["Sudden(5)"], {m: Pp["cells"][cname(m, *PUB)]["rmse"] for m in MAIN}, Pp["cells"]["veto"]["rmse"]
        rows = [[label(c), *info(c), f3(t1[c.split(", ")[0]]) if c.endswith("detect") else "", f3(Pp["cells"][c]["rmse"]),
                 f3(A["cells"][c]["rmse"]), f3(A["cells"][c]["mae"]), f3(A["cells"][c]["first"]), f3(A["cells"][c]["late"]),
                 seeds(A, c, "rmse")] for c in rows_of]
        L += ["## Headline table A: the paper's setting (20 rows per batch, monotone stream, no level repeats)", "",
              md(given + ["Table 1", "RMSE, the paper's own stream", "RMSE, P20", "MAE, P20", "early MAE (n <= 3), P20",
                          "MAE n > 3, P20", "veto - method, RMSE per seed, P20"], rows), "",
              MATCHED, "",
              f"Reference on the paper's own stream: the Table 1 column, not our reruns.  The veto's {ve:.3f} is "
              + ", ".join(f"{t1[m] - ve:.3f} ({m})" for m in MAIN) + f" below it; our rerun of RRA ({own['RRA']:.3f}) does not reproduce "
              f"its Table 1 mean ({t1['RRA']:.3f}) and that of B-E ({own['B-E']:.3f}) only in the median ({rep['B-E']['median']:.3f} "
              f"against {t1['B-E']:.3f}): see the reproduction.  The published methods find the change points themselves and have the "
              "narrower prior, so that distance is not a comparison of filters.", "",
              f"{splits_note('P20', A)} per method.  The paper's own stream: {Pp['runs']} particle seeds on one fixed stream" +
              ("" if Pp["runs"] == RUNS["PAPER"] else " [INCOMPLETE]") + ".  No level comes back, so recall cannot help.  On the monotone "
              "P20 the levels come in the same order for every seed: a stream seed only groups ten splits.  " + SEEDNOTE + "  " + COLNOTE, ""]
    if B:
        rows = []
        for c in rows_of:
            x = B["cells"][c]
            rows.append([label(c, True), *info(c), f3(x["rmse"]), f3(x["mae"]), f"{f3(x['rmse_first'])} / {f3(x['rmse_rev'])}",
                         f"{f3(x['mae_first'])} / {f3(x['mae_rev'])}", f3(x["first"]), f3(x["rev"]), seeds(B, c, "rmse"), seeds(B, c, "rev")])
        L += ["## Headline table B: our setting (4 rows per batch, replay stream, every level visited 4 times)", "",
              md(given + ["RMSE", "MAE", "RMSE first visits / revisits", "MAE first visits / revisits", "early MAE (n <= 3), first visits",
                          "early MAE (n <= 3), revisits", "veto - method, RMSE per seed", "veto - method, early MAE at revisits per seed"],
                 rows), "", MATCHED, "", outside(["R4"]), "",
              f"{splits_note('R4', B)}.  Recall can help at revisits only.  A stream seed sets the order of the levels and groups its "
              "splits.  " + SEEDNOTE + "  " + COLNOTE, ""]
    sec = [(a, arms[a]) for a in ("R20", "P4") if a in arms]
    if sec:
        rows, head = [], given[:4]
        for a, _ in sec:
            head = head + [f"{a}: RMSE", f"{a}: MAE", f"{a}: early MAE, " + ("first visits / revisits" if a == "R20" else "first visits")]
        for c in rows_of:
            row = [label(c, True), *info(c)[:3]]
            for a, v in sec:
                x = v["cells"][c]
                row += [f3(x["rmse"]), f3(x["mae"]), f"{f3(x['first'])} / {f3(x['rev'])}" if a == "R20" else f3(x["first"])]
            rows.append(row)
        what = {"R20": "R20 = 20 rows per batch, replay (every level twice)", "P4": "P4 = 4 rows per batch, monotone"}
        L += ["## Secondary: " + "; ".join(what[a] for a, _ in sec), "", md(head, rows), "", outside([a for a, _ in sec]), "",
              ".  ".join(splits_note(a, v) for a, v in sec) + ".  On the monotone P4 a stream seed only groups splits.  " + SEEDNOTE + "  "
              + COLNOTE, ""]
    done = [(a, arms[a]) for a in ("PAPER", "P20", "R4", "R20", "P4") if a in arms]
    rows = []
    for a, v in done:
        for m in MAIN:
            z = v["factors"][m]["rmse"]
            sd = list(z["rest_seeds"].values())
            rows.append([a, m, f3(v["cells"][cname(m, *PUB)]["rmse"]), f"{z['prior_first']:+.3f}", f"{z['restart_last']:+.3f}",
                         f"{z['noise']:+.3f}", f"{z['rest']:+.3f} (" + (" / ".join(f"{x:+.3f}" for x in sd) if len(sd) <= 3 else
                                                                      f"{min(sd):+.3f} to {max(sd):+.3f}") + ")",
                         f"{z['recall']:+.3f}", f3(v["cells"]["veto"]["rmse"])])
    L += ["## What explains the difference (RMSE; one change at a time, the columns add up)", "",
          md(["stream", "method", "published", *STEPS, "veto"], rows), "",
          "Step 4 is flat minus the matched-noise row, in brackets per seed (the paper's stream: range over 10 particle seeds).  The "
          "published value of the paper's stream is our rerun.  Steps 1 and 2 interact: true restarts from the prior [3, 21] are harmful "
          "at 25 and 30 min (the other order is in the tables per arm).", ""]
    return L


STEPS = ("1. prior [3, 21] -> [1, 30]", "2. detected -> true change points", "3. noise 0.05 -> 0.10", "4. rest of the filter (-> flat)",
         "5. recall (flat -> veto)")
MASSNOTE = ("Note: B-E and RRA keep at most 5 experts (_prune_keep_anchor) and the runner's posterior mean (_aggregate_particles) sums the "
            "kept experts' masses without renormalising them, so the estimate shrinks towards the standardisation mean 15.59 min.  In the "
            "runs looked at (seed 0 of the paper's stream, two splits of P20, one of R20, one of R4) the kept mass falls to about 0.98-0.99 "
            "and the shift reaches about 0.1-0.2 min, always towards 15.6 min; it raises B-E's RMSE there by 0.003-0.011 min with the true "
            "change points (RRA's by up to 0.008).  This is their code, left unchanged; C-E has one expert and is not affected, so "
            "C-E is the cleanest matched-noise row.")


def repro_note(rep: dict) -> str:
    """What the reproduction does and does not show, with its numbers."""
    b, r = rep["B-E"], rep["RRA"]
    s, w = max(b["seeds"].items(), key=lambda x: x[1])
    t = PAPER_TABLE1["Sudden(5)"]
    return (f"C-E is reproduced within the noise of 10 runs ({rep['C-E']['rmse'][0]:.3f} against {t['C-E']:.3f}).  B-E matches only in the "
            f"median ({b['median']:.3f} against the paper's mean {t['B-E']:.3f}): seed {s} is {w:.3f} and lifts the mean to {b['rmse'][0]:.3f}.  "
            f"**RRA's Table 1 mean is not reproduced** ({r['rmse'][0]:.3f} against {t['RRA']:.3f}), although its restarts, precision and recall "
            f"are the paper's: {r['redraw30']} of our 10 runs redraw theta from [3, 21] while the truth is 30 min and average "
            f"{r['rmse_redraw30']:.3f}, the others {r['rmse_other']:.3f}; why our runs do so more often than the paper's mean allows is not known.  "
            "The -k rows are the variants of profile markov_q_sweep; Table 1 does not name its variant, so every B- (C-) row is set "
            "against the same Table 1 value.  The paper's +- are the standard deviations over its 10 plant-simulation runs as printed in "
            "Table 1; ours are sample standard deviations over 10 seeds.")


def summary(folder) -> dict:
    ours, brpc, repro = load(folder)
    rep, rep_md = do_repro_table(repro)
    arms = {a: v for a in ("P20", "PAPER", "R4", "R20", "P4") for v in [arm_summary(a, ours, brpc)] if v}
    chk = check_v58(folder, arms)
    checked = sum(r["checked_values"] for r in ours.values())
    L = [f"# PlantSim theta error: the paper's BRPC methods and the recall methods on the same streams ({VERSION})", "",
         "Minutes.  Definitions, arms, configurations: the module text of tools/compare_brpc_plantsim.py.  Runs averaged within a "
         "stream seed, then over the seeds.  The recall methods were developed on these 1200 rows (P20 ... R4 are redraws of them): "
         "their numbers are optimistic.  The recall methods and every 'oracle' configuration are given the true change points; "
         "'detect' = the paper's own detector.", "", *headline(arms, rep),
         "## Reproduction of Table 1, Sudden(5) (the paper's runner unchanged, mode 1, batch 20, 1024 particles, seeds 0-9)", "",
         rep_md, "", repro_note(rep), "", MASSNOTE, ""]
    for a, v in arms.items():
        names = list(v["cells"])
        main = list(OURS) + [c for m in MAIN for c in [cname(m, *PUB), cname(m, "ours", "detect"), cname(m, "paper", "oracle"),
                                                       cname(m, "ours", "oracle"), cname(m, "ours", "oracle", SIG)] if c in names]
        main += [c for c in names if c not in main]
        what = {"PAPER": "the paper's own stream (mode 1 in its original order); seeds = particle noise only"}.get(
            a, f"{ARMS[a][0]}, {ARMS[a][1]} rows per batch, v5.8 streams" if a in ARMS else a)
        L += [f"## {'Secondary arm' if a in ('R20', 'P4') else 'Details, arm'} {a}: {what}", "", f"{v['runs']} runs common to every method (recall methods: {v['runs_ours']} runs in all).  "
              + (outside([a]) if a in OUTSIDE else ""), ""]
        rows = []
        for c in main:
            x = v["cells"][c]
            p = v["pairs"].get(f"veto - ({c})")
            sd = " / ".join(f"{q:+.3f}" for q in p["rmse"]["seeds"].values()) if p and len(p["rmse"]["seeds"]) <= 3 else (
                f"{min(p['rmse']['seeds'].values()):+.3f} to {max(p['rmse']['seeds'].values()):+.3f}" if p else "")
            rows.append([c] + [f3(x[q]) for q in COLS[:5]] + ([f"{p['rmse']['mean']:+.3f} ({sd})", f"{p['mae']['mean']:+.3f}"] if p else ["", ""]))
        L += [md(["method"] + [HEAD[q] for q in COLS[:5]] + ["veto - method, RMSE (per seed)", "veto - method, MAE"], rows), ""]
        rows = []
        for m, fq in v["factors"].items():
            for q in ("rmse", "mae"):
                z = fq[q]
                pub = v["cells"][cname(m, *PUB)][q]
                rows.append([m, q, f3(pub), f"{z['prior_first']:+.3f}", f"{z['restart_last']:+.3f}", f"{z['noise']:+.3f}", f"{z['rest']:+.3f}",
                             f"{z['recall']:+.3f}", f3(v["cells"]["veto"][q]), f"{z['restart_first']:+.3f}, then {z['prior_last']:+.3f}"])
        L += ["From the published configuration to the veto, one change at a time (the columns add up):", "",
              md(["method", "metric", "published", *STEPS, "veto", "steps 1 and 2 in the other order (restarts, then prior)"], rows), ""]
        rows = [[c] + [f"{f3(v['cells'][c]['level'][l].get('mae'))} / {f3(v['cells'][c]['level'][l].get('early'))}" for l in LV]
                + [f3(v["cells"][c]["level"]["<= 20"]["rmse"])] for c in main]
        L += ["By true level (minutes): MAE over all batches / over n <= 3; last column: RMSE over the batches at 5-20 min (inside "
              "both priors):", "", md(["method"] + [f"{l} min" for l in LV] + ["RMSE 5-20 min"], rows), ""]
        rows = [[c] + [f"{v['cells'][c]['level'][l]['bias']:+.3f}" for l in LV] for c in main]
        L += ["Mean signed error by level:", "", md(["method"] + [f"{l} min" for l in LV], rows), ""]
        rows = []
        for c in main:
            z = v["cells"][c].get("facts")
            if z:
                rows.append([c, f"{z['pmin']:.1f} to {z['pmax']:.1f}", f"{z['restarts']:.1f} / {z['redraws']:.1f}",
                             f"{z['hit']:.2f} / {z['hit_any']:.2f}"] +
                            [" / ".join(f"{z[f'e{l}_{n}']:.2f}" for n in ("n1", "n2", "n3", "last")) for l in ("25", "30")] +
                            [f"{z['pmax25']:.1f}, {z['pmax30']:.1f}", f"{z['out25']:.2f}, {z['out30']:.2f}"])
        L += ["Particles and the prior range (means over the runs):", "",
              md(["method", "particles from / to, whole run", "restarts: all / that redraw theta",
                  "true changes with a restart in 3 batches: theta redrawn / any", "abs. error at 25 min: n = 1 / 2 / 3 / last batch",
                  "at 30 min", "largest particle at 25, 30 min", "share of batches with most mass outside the prior, 25, 30 min"], rows), ""]
    L += ["## Checks", "", f"- {checked} saved v5.8 values (estimates, errors, lam, firing; n <= 6 and the first segment) reproduced exactly "
          f"in {sum(1 for r in ours.values() if r['checked_values'])} runs.", f"- {chk}.",
          f"- {len(brpc)} runs of the paper's methods on our streams: every batch's standardised inputs, responses, theta and order equal "
          "to the recall stream's (checked at every batch; digests equal).",
          f"- {sum(1 for (a, s, _, m) in brpc if a == 'PAPER' and (m, s) in repro)} runs of the published configurations fed through our "
          "stream wrapper equal the unchanged runner's runs number for number.", ""]
    out = dict(version=VERSION, table1=PAPER_TABLE1, repro=rep, arms=arms, checks=dict(saved_values=checked, v58=chk, brpc_runs=len(brpc)))
    write(Path(folder) / "summary.json", out)
    (Path(folder) / "tables.md").write_text("\n".join(L), encoding="utf-8")
    print("\n".join(L))
    return out


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("cmd", choices=("repro", "brpc", "ours", "jobs", "one", "summary"))
    ap.add_argument("line", nargs="?")
    ap.add_argument("--dir", default=str(ROOT / OUT))
    ap.add_argument("--method", choices=tuple(METHODS))
    ap.add_argument("--methods", nargs="+", default=list(MAIN))
    ap.add_argument("--arm", choices=tuple(ARMS) + ("PAPER",))
    ap.add_argument("--seed", type=int)
    ap.add_argument("--split_id", type=int)
    ap.add_argument("--json")
    ap.add_argument("--parts", nargs="+", default=["repro", "P20", "R4", "PAPER", "R20", "P4"])
    ap.add_argument("--splits", type=int, default=SPLITS)
    a = ap.parse_args()
    if a.cmd == "jobs":
        print("\n".join(job_lines(a.parts, a.splits, a.methods, a.dir)))
    elif a.cmd == "one":
        do_one(a.line, a.dir)
    elif a.cmd == "summary":
        summary(a.dir)
    else:
        guard(a.seed, a.split_id)
        out = (do_repro(a.method, a.seed) if a.cmd == "repro" else run_ours(a.arm, a.seed, a.split_id) if a.cmd == "ours"
               else do_brpc(a.arm, a.seed, a.split_id, a.method))
        if a.json:
            write(a.json, out)
