"""Why does the theta error rise under recall?  Diagnosis from stored per-forecast rows.

    python -m calib.recall.diag_theta --dir figs/recall/p1 [--pool_seeds 0 1 2]

Reads <dir>/raw and <dir>/retr, regenerates the streams (batch designs are a function of the seed), and
writes <dir>/summary/theta_diag.md.  Without --pool_seeds nothing is rerun.

--pool_seeds reruns the named seeds (both phase modes, oracle tau, default SR head only) with read-only
wrappers that log the particle sets: what the pooled recalled learner contains at each rebuild, where it
sits after it assimilates the batch, ESS and spread of the local and the recalled learner, and the support
of the local learner's discrepancy.  The wrappers read tensors and consume no random numbers; the rerun
is checked to reproduce the stored theta_hat.  The log is saved to <dir>/summary/theta_diag_pool.csv.gz
and reused by later calls without --pool_seeds.

Definitions.  theta* of a batch is the L2(U[0,1]) projection of the true curve onto the simulator family,
searched over the prior range [0, 3] (multiregime.theta_star).  theta_hat is the weighted posterior mean of
the forecasting state, by the same formula for every method.  A forecast is "low" when theta_hat < LOW;
theta* is never below 1.2 in this environment, so "low" means the learner sits in another mode of the
simulator-only likelihood (near 0 or at negative theta, outside the prior range).
"""
from __future__ import annotations

import argparse
import glob
import json
import os
import sys
from pathlib import Path
from typing import List

import numpy as np
import pandas as pd

from calib.recall.analysis import ci95
from calib.recall.multiregime import MRConfig, XG, eta, make_stream
from calib.recall.summarize import CLIP, SRC, to_md

LOW = 0.9
HALF0 = "half [0.00, 0.50]"
COLS = ["seed", "t", "seg", "n_true", "n_det", "revisit", "theta_star", "tau_source", "method", "ls_joint", "rmse_f", "theta_hat",
        "phase", "design", "rho_s", "K", "sigma_eps"]


def kind_of(b) -> str:
    return "full" if b["hi"] - b["lo"] > 0.9 else f"half [{b['lo']:.2f}, {b['hi']:.2f}]"


def batch_kinds(seeds, phases, design: str, K: int, rho_s: float) -> pd.DataFrame:
    rows = []
    th2 = np.linspace(0.0, 3.0, 1501)
    for seed in seeds:
        for ph in phases:
            st = make_stream(int(seed), MRConfig(K=int(K), rho_s=float(rho_s), phase_mode=ph, design=design))
            for t, b in enumerate(st.batches):
                sse = ((np.sin(5.0 * np.outer(th2, b["x"])) + 5.0 * b["x"][None, :] - b["y"][None, :]) ** 2).sum(1)
                rows.append(dict(seed=seed, phase=ph, t=t, kind=kind_of(b), th_chk=b["th"], ls_theta=float(th2[sse.argmin()])))
    return pd.DataFrame(rows)


def mode_table(seeds, K: int, rho_s: float) -> dict:
    """Minima of the full-interval simulator-only misfit, theta in [-1.5, 3], regimes at phase 0."""
    th = np.linspace(-1.5, 3.0, 4501)
    ys = np.sin(5.0 * np.outer(th, XG)) + 5.0 * XG[None, :]
    n = better = 0
    neg_loc, ratio = [], []
    for seed in seeds:
        st = make_stream(int(seed), MRConfig(K=int(K), rho_s=float(rho_s)))
        for r in st.regimes:
            L = ((ys - eta(XG, r.phi(0))[None, :]) ** 2).mean(1)
            pos, neg = th >= 0, th < -0.3
            n += 1
            better += int(L[neg].min() < L[pos].min())
            neg_loc.append(float(th[neg][L[neg].argmin()]))
            ratio.append(float(np.sqrt(L[neg].min() / L[pos].min())))
    return dict(n=n, share_neg_better=better / n, neg_mode_median=float(np.median(neg_loc)), rms_ratio_median=float(np.median(ratio)))


def per_seed_ci(df: pd.DataFrame, col: str, digits: int = 3) -> str:
    m, lo, hi, _ = ci95(df.groupby("seed")[col].mean())
    return f"{m:+.{digits}f} [{lo:+.{digits}f}, {hi:+.{digits}f}]"


# ----------------------------------------------------------------------------- optional rerun with logging
def pool_log(root: Path, seeds, tuned: dict, K: int, rho_s: float, design: str, sigma_eps: float) -> pd.DataFrame:
    import torch
    torch.set_num_threads(1)
    from calib.pf import ParticleFilter
    from calib.recall import driver, fastfit, learner
    from calib.recall.driver import HeadSpec, PassConfig, run_pass

    fastfit.install()
    sr, ps, _ = SRC["oracle"]
    cur, reb, step, loc = {}, [], [], []

    def wstats(th, w):
        m = float((w * th).sum())
        return m, float(((w * (th - m) ** 2).sum()).sqrt()), float(w[th < LOW].sum()), float(w[th < 0].sum())

    o_pf, o_hs = ParticleFilter.step_batch, driver.head_step
    o_fc, o_st, o_snap = learner.RecalledLearner.from_checkpoints.__func__, learner.RecalledLearner.step, driver.snapshot

    def pf_step(self, *a, **k):
        d = o_pf(self, *a, **k)
        self._last_ess = d["ess"]
        return d

    def hs(h, tr, t, n, *a, **k):
        cur.update(t=t, n=n)
        return o_hs(h, tr, t, n, *a, **k)

    def fc(cls, cks, entrances, q, M, pf_cfg, emulator, kw, **kwargs):
        L = o_fc(cls, cks, entrances, q, M, pf_cfg, emulator, kw, **kwargs)
        th = L.pf.particles.theta[:, 0]
        ckm = np.array([float((ck.logw.double().exp() * ck.theta.double()).sum()) for ck in cks])
        qa = np.array(q)
        reb.append(dict(cur, n_ent=len(cks), n_low_ent=int((ckm < LOW).sum()), q_low=float(qa[ckm < LOW].sum()),
                        pool_low=float((th < LOW).double().mean()), pool_neg=float((th < 0).double().mean())))
        return L

    def st_(self, X, Y, emulator, rho, sig):
        d = o_st(self, X, Y, emulator, rho, sig)
        m, sd, low, neg = wstats(self.pf.particles.theta[:, 0], self.pf.particles.weights())
        step.append(dict(cur, ess=d["ess"], th_mean=m, th_sd=sd, low=low, neg=neg))
        return d

    def snap(expert):
        ck = o_snap(expert)
        m, sd, low, neg = wstats(expert.pf.particles.theta[:, 0], expert.pf.particles.weights())
        loc.append(dict(t=len(loc), th_mean=m, th_sd=sd, low=low, neg=neg, ess=getattr(expert.pf, "_last_ess", np.nan),
                        z_min=(np.nan if ck.Z is None else float(ck.Z.min())), z_max=(np.nan if ck.Z is None else float(ck.Z.max()))))
        return ck

    ParticleFilter.step_batch, driver.head_step, driver.snapshot = pf_step, hs, snap
    learner.RecalledLearner.from_checkpoints, learner.RecalledLearner.step = classmethod(fc), st_
    res = []
    try:
        for seed in seeds:
            for ph in ("reset", "random"):
                ref_f = root / "raw" / f"s{seed}_{ph}_{design}_sig{sigma_eps}_K{K}_rho{rho_s}_oracle_d0_{ps}.csv.gz"
                if not ref_f.exists():
                    continue
                cur.clear(); reb.clear(); step.clear(); loc.clear()
                st = make_stream(int(seed), MRConfig(K=K, rho_s=rho_s, phase_mode=ph, design=design))
                heads = [HeadSpec(f"{sr}:off", disabled=True), HeadSpec(sr, eps=tuned["eps"], beta=tuned["beta"], m=tuned["m"])]
                pc = PassConfig(local_method=ps, sigma_eps=sigma_eps, tau_source="oracle", delay=0)
                old = sys.stdout
                sys.stdout = open(os.devnull, "w")          # repository code prints a lot
                try:
                    rows, _, _, _ = run_pass(st, pc, heads, seed=int(seed))
                finally:
                    sys.stdout.close()
                    sys.stdout = old
                rows = pd.DataFrame(rows)
                ref = pd.read_csv(ref_f, usecols=["t", "method", "theta_hat"])
                gap = float((rows[rows.method == sr].set_index("t").theta_hat - ref[ref.method == sr].set_index("t").theta_hat).abs().max())
                print(f"pool log: seed {seed} {ph}: max |theta_hat - stored| = {gap:.2e}", flush=True)
                kinds = pd.DataFrame([dict(t=t, kind=kind_of(b), n_true=b["n_in_seg"]) for t, b in enumerate(st.batches)])
                for name, lst in (("rebuild", reb), ("step", step), ("local", loc)):
                    x = pd.DataFrame(lst).merge(kinds, on="t", how="left")
                    x["seed"], x["phase"], x["tab"], x["repro_gap"] = seed, ph, name, gap
                    res.append(x)
    finally:
        ParticleFilter.step_batch, driver.head_step, driver.snapshot = o_pf, o_hs, o_snap
        learner.RecalledLearner.from_checkpoints, learner.RecalledLearner.step = classmethod(o_fc), o_st
    return pd.concat(res, ignore_index=True)


def pool_section(x: pd.DataFrame) -> List[str]:
    reb, step, loc = (x[x.tab == k].dropna(axis=1, how="all").copy() for k in ("rebuild", "step", "local"))
    n_streams = loc.groupby(["seed", "phase"]).ngroups
    s = step.merge(reb[["seed", "phase", "t", "n_low_ent", "n_ent", "pool_low"]], on=["seed", "phase", "t"], how="left")
    rb = s[s.n_ent.notna()].copy()
    rb["pool"] = np.where(rb.n_low_ent > 0, "holds a low entrance", "no low entrance")
    rb["low_after"] = (rb.low > 0.5).astype(float)
    t1 = rb.groupby(["kind", "pool"]).agg(rebuilds=("t", "size"), share_low_after_the_step=("low_after", "mean"),
                                         pooled_particles_low=("pool_low", "mean"), median_ESS=("ess", "median")).round(3).reset_index()
    t1 = t1.rename(columns={"kind": "design of the assimilated batch"})
    l = loc.rename(columns={"th_sd": "sd_loc", "ess": "ess_loc"})[["seed", "phase", "t", "sd_loc", "ess_loc"]]
    c = s.merge(l, on=["seed", "phase", "t"])
    c["stage"] = np.where(c.n_ent.notna(), "search phase (rebuilt each step)", "after the search phase")
    t2 = c.groupby("stage").agg(steps=("t", "size"), ESS_recalled=("ess", "median"), ESS_local=("ess_loc", "median"),
                                theta_sd_recalled=("th_sd", "median"), theta_sd_local=("sd_loc", "median")).round(3).reset_index()
    loc["state"] = np.where(loc.low > 0.5, "low", "not low")
    t3 = loc.groupby("state").agg(checkpoints=("t", "size"), median_theta_mean=("th_mean", "median"), min_theta_mean=("th_mean", "min"),
                                  support_min=("z_min", "median"), support_max=("z_max", "median")).round(2).reset_index()
    return ["## Particle sets in a rerun with logging", "",
            f"{n_streams} streams (seeds {sorted(int(v) for v in loc.seed.unique())}, both phase modes), oracle tau, default head; "
            f"largest difference between the rerun and the stored theta_hat: {x.repro_gap.max():.1e}. "
            f"{len(reb)} rebuilds, median {int(reb.n_ent.median())} entrances pooled; {float((reb.n_low_ent > 0).mean()):.3f} of the rebuilds hold at least one "
            f"entrance whose checkpoint is low; on average {float(reb.pool_low.mean()):.3f} of the pooled particles are below {LOW} and "
            f"{float(reb.pool_neg.mean()):.3f} are negative. Of the local learner's checkpoints {float((loc.low > 0.5).mean()):.3f} are low.", "",
            "### state of the rebuilt learner after it assimilates the batch", "", to_md(t1, index=False), "",
            "### ESS before resampling and spread of theta after the step", "", to_md(t2, index=False), "",
            "### local learner checkpoints by state, with the range of the discrepancy support", "", to_md(t3, index=False), ""]


# ----------------------------------------------------------------------------- main
def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--dir", required=True)
    ap.add_argument("--pool_seeds", type=int, nargs="*", default=None,
                    help="rerun these seeds with logging of the particle sets (well under a minute per stream)")
    a = ap.parse_args(argv)
    root = Path(a.dir)
    prof = json.loads((root / "profile.json").read_text()) if (root / "profile.json").exists() else {}
    tuned = prof.get("tuned", {})
    m_sel = int(tuned.get("m", 6))
    files = sorted(glob.glob(str(root / "raw" / "*.csv.gz")))
    methods = {m for v in SRC.values() for m in (v[0], v[1], v[0] + ":M1", v[0] + ":e0.3", v[0] + ":e0.45")}
    d = pd.concat([pd.read_csv(f, usecols=COLS) for f in files if "_PS-" in Path(f).name], ignore_index=True)
    d = d[d.method.isin(methods)]
    design, K, rho_s, sig = str(d.design.iloc[0]), int(d.K.iloc[0]), float(d.rho_s.iloc[0]), float(d.sigma_eps.iloc[0])
    kinds = batch_kinds(sorted(d.seed.unique()), sorted(d.phase.unique()), design, K, rho_s)
    md: List[str] = [f"# Theta-error diagnosis for `{root.as_posix()}`", "",
                     f"A forecast is *low* when theta_hat < {LOW} (theta* is at least {d.theta_star.min():.2f} here). "
                     "Cells with brackets are means over seeds with a 95% t-interval; other cells are means over forecasts.", ""]

    # ---- the simulator-only likelihood has a second mode
    mt = mode_table(sorted(d.seed.unique()), K, rho_s)
    kinds["far"] = (kinds.ls_theta - kinds.th_chk).abs() > 0.5
    md += ["## The simulator-only fit has a second mode", "",
           f"Over {mt['n']} regimes (phase 0, full interval): in {mt['share_neg_better']:.0%} of them the best negative theta "
           f"(median location {mt['neg_mode_median']:.2f}) has a lower misfit than theta*, which is searched over [0, 3] only; "
           f"the median ratio of the two RMS misfits is {mt['rms_ratio_median']:.2f}.", "",
           "### batches whose own least-squares theta is far from theta*", "",
           "Share of batches whose least-squares theta within [0, 3] (simulator alone, that batch only) is more than 0.5 from theta*.", "",
           to_md(kinds.groupby("kind").agg(batches=("t", "size"), share_far=("far", "mean")).round(3)
                 .reset_index().rename(columns={"kind": "batch design"}), index=False), ""]

    rows_dec, rows_sh, rows_q, rows_kind, rows_pos, rows_oth, rows_lv, rows_det = [], [], [], [], [], [], [], []
    retr_tab = None
    idx = ["phase", "seed", "t"]
    for ts, (sr, ps, _) in SRC.items():
        x = d[d.tau_source == ts]
        if x.empty:
            continue
        w = x.pivot_table(index=idx, columns="method", values="theta_hat").reset_index()
        meta = x[x.method == ps][idx + ["seg", "n_true", "n_det", "revisit", "theta_star"]]
        w = w.merge(meta, on=idx).merge(kinds[idx + ["kind"]], on=idx)
        for col in ("rmse_f", "ls_joint"):
            v = x[x.method.isin([ps, sr])].pivot_table(index=idx, columns="method", values=col).reset_index()
            w = w.merge(v.rename(columns={ps: f"{col}_ps", sr: f"{col}_sr"})[idx + [f"{col}_ps", f"{col}_sr"]], on=idx)
        w["e_ps"] = (w[ps] - w.theta_star).abs()
        w["e_sr"] = (w[sr] - w.theta_star).abs()
        w["low_ps"] = (w[ps] < LOW).astype(float)
        w["low_sr"] = (w[sr] < LOW).astype(float)
        w["d"] = w.e_sr - w.e_ps
        only_sr, only_ps = (w.low_sr == 1) & (w.low_ps == 0), (w.low_sr == 0) & (w.low_ps == 1)
        w["d_sr_only"] = np.where(only_sr, w.d, 0.0)
        w["d_ps_only"] = np.where(only_ps, w.d, 0.0)
        w["d_same"] = np.where(~only_sr & ~only_ps, w.d, 0.0)
        for ph, y in w.groupby("phase"):
            ok = y[(y.low_ps == 0) & (y.low_sr == 0)]
            ok = ok.assign(dd=ok.e_sr - ok.e_ps, dr=ok.rmse_f_sr - ok.rmse_f_ps)
            rows_dec.append({"tau_source": ts, "phase": ph, "theta_err PS": round(y.e_ps.mean(), 3), "theta_err SR": round(y.e_sr.mean(), 3),
                             "SR - PS": per_seed_ci(y, "d"), "part: only SR low": per_seed_ci(y, "d_sr_only"),
                             "part: only PS low": per_seed_ci(y, "d_ps_only"), "part: same state": per_seed_ci(y, "d_same")})
            rows_lv.append({"tau_source": ts, "phase": ph, "median PS": round(y.e_ps.median(), 3), "median SR": round(y.e_sr.median(), 3),
                            "mean PS": round(y.e_ps.mean(), 3), "of which from low forecasts PS": round(float((y.e_ps * y.low_ps).mean()), 3),
                            "mean SR": round(y.e_sr.mean(), 3), "of which from low forecasts SR": round(float((y.e_sr * y.low_sr).mean()), 3)})
            rows_sh.append({"tau_source": ts, "phase": ph, "low PS": round(y.low_ps.mean(), 3), "low SR": round(y.low_sr.mean(), 3),
                            "theta_hat<0 PS": round(float((y[ps] < 0).mean()), 3), "theta_hat<0 SR": round(float((y[sr] < 0).mean()), 3),
                            "neither low: share": round(len(ok) / len(y), 3),
                            "neither low: theta_err PS": round(ok.e_ps.mean(), 3), "neither low: theta_err SR": round(ok.e_sr.mean(), 3),
                            "neither low: SR - PS": per_seed_ci(ok, "dd", 4)})
            oth = {"tau_source": ts, "phase": ph, "low PS": round(y.low_ps.mean(), 3), f"low SR (eps={tuned.get('eps', 0.6):g})": round(y.low_sr.mean(), 3)}
            for name in (":e0.45", ":e0.3", ":M1"):
                if sr + name in y:
                    oth[f"low {name[1:]}"] = round(float((y[sr + name] < LOW).mean()), 3)
            rows_oth.append(oth)
            y2 = y[y.n_true >= 2]
            for lp, ls_ in ((0, 0), (0, 1), (1, 0), (1, 1)):
                g = y2[(y2.low_ps == lp) & (y2.low_sr == ls_)]
                rows_q.append({"tau_source": ts, "phase": ph, "state": {(0, 0): "neither low", (0, 1): "only SR low", (1, 0): "only PS low", (1, 1): "both low"}[(lp, ls_)],
                               "share": round(len(g) / len(y2), 3), "rmse_f PS": round(g.rmse_f_ps.mean(), 3), "rmse_f SR": round(g.rmse_f_sr.mean(), 3),
                               "rmse_f SR - PS": per_seed_ci(g.assign(dr=g.rmse_f_sr - g.rmse_f_ps), "dr", 4),
                               "ls_joint_clip PS": round(g.ls_joint_ps.clip(lower=CLIP).mean(), 2),
                               "ls_joint_clip SR": round(g.ls_joint_sr.clip(lower=CLIP).mean(), 2)})
        if ts != "oracle":
            lag = w.n_true - w.n_det          # as summarize.add_columns: detected segment start minus true segment start
            w["det_state"] = np.where(lag < 0, "before detection", np.where(lag <= 2, "after a true change", "after a false alarm"))
            for (ph, dk), g in w.groupby(["phase", "det_state"]):
                rows_det.append({"tau_source": ts, "phase": ph, "detection state": dk, "share of forecasts": round(len(g) / int((w.phase == ph).sum()), 3),
                                 "low PS": round(g.low_ps.mean(), 3), "low SR": round(g.low_sr.mean(), 3)})
        if ts == "oracle":
            w = w.sort_values(idx)
            w["kind_prev"] = w.groupby(["phase", "seed"]).kind.shift(1)
            key = ["phase", "seed", "seg"]
            k1 = w[w.n_true == 1].set_index(key).kind.rename("kind_first")
            km = w[w.n_true == m_sel].set_index(key).kind.rename("kind_m")
            late = w[w.n_true >= m_sel + 2].join(k1, on=key).join(km, on=key)
            for col, lab in (("kind_first", "first batch of the segment"), ("kind_m", f"batch {m_sel} of the segment (last rebuild)")):
                g = late.groupby(col).agg(forecasts=("t", "size"), low_PS=("low_ps", "mean"), low_SR=("low_sr", "mean")).round(3).reset_index()
                g.insert(0, "conditioning batch", lab)
                rows_kind.append(g.rename(columns={col: "its design"}))
            s = w[w.n_true.between(2, m_sel + 3)]
            s = s.assign(prev=np.where(s.kind_prev == HALF0, HALF0, "another design"))
            g = s.groupby(["n_true", "prev"]).agg(low_PS=("low_ps", "mean"), low_SR=("low_sr", "mean")).round(3).unstack("prev")
            g.columns = [f"{c0} after {c1}" for c0, c1 in g.columns]
            rows_pos.append(g.reset_index().rename(columns={"n_true": "forecast position"}))
            sticky = w[w.n_true.isin([2, m_sel + 2])].pivot_table(index=key, columns="n_true", values="low_ps")
            stay = (float(sticky[m_sel + 2][sticky[2] == 1].mean()), float(sticky[m_sel + 2][sticky[2] == 0].mean()))
            rf = sorted(glob.glob(str(root / "retr" / f"*_{ts}_*_{ps}.csv.gz")))
            if rf:
                r = pd.concat([pd.read_csv(f) for f in rf], ignore_index=True)
                r = r[(r["head"] == sr) & (r.n == m_sel)][["seed", "phase", "tau", "corr_label_w"]]
                segs = w[w.n_true == 1][["seed", "phase", "seg", "t"]].rename(columns={"t": "tau"})
                lr = late[late.revisit == 1].merge(r.merge(segs, on=["seed", "phase", "tau"]), on=key)
                wcol = "weight on the true regime at the last search step"
                lr[wcol] = pd.cut(lr.corr_label_w, [-0.01, 0.1, 0.5, 0.9, 1.0]).astype(str)
                okr = lr[(lr.low_ps == 0) & (lr.low_sr == 0)]
                g = lr.groupby(wcol).agg(forecasts=("t", "size"), low_PS=("low_ps", "mean"), low_SR=("low_sr", "mean")).round(3)
                g2 = okr.groupby(wcol).agg(theta_err_PS_neither_low=("e_ps", "mean"), theta_err_SR_neither_low=("e_sr", "mean")).round(3)
                retr_tab = g.join(g2).reset_index()

    md += ["## Where the difference in theta error comes from", "",
           "SR is the default head (W0, M0); PS is the same learner and detector with recall off.", "",
           "### decomposition of SR - PS", "", "The three parts add up to SR - PS.", "", to_md(pd.DataFrame(rows_dec), index=False), "",
           "### shares of low forecasts", "", to_md(pd.DataFrame(rows_sh), index=False), "",
           "### level of the theta error and the part carried by low forecasts", "", to_md(pd.DataFrame(rows_lv), index=False), "",
           "### share of low forecasts, other heads", "", to_md(pd.DataFrame(rows_oth), index=False), ""]
    if rows_kind:
        md += ["## Oracle tau: which batch decides the state for the rest of the segment", "",
               f"PS restart: a learner that is low at forecast position 2 is still low at position {m_sel + 2} in {stay[0]:.3f} of the segments; "
               f"one that is not low at position 2 is low at position {m_sel + 2} in {stay[1]:.3f}.", "",
               "### late forecasts by the design of one earlier batch", "",
               f"Share of low forecasts at positions {m_sel + 2} and later.", "",
               to_md(pd.concat(rows_kind, ignore_index=True), index=False), "",
               "### by position and the design of the batch just assimilated", "",
               to_md(pd.concat(rows_pos, ignore_index=True), index=False), ""]
        if retr_tab is not None:
            md += ["### revisits by retrieval weight on the true regime", "",
                   f"Forecasts at positions {m_sel + 2} and later of revisited segments.", "", to_md(retr_tab, index=False), ""]
    if rows_det:
        md += ["## Detected tau: share of low forecasts by detection state", "", to_md(pd.DataFrame(rows_det), index=False), ""]
    md += ["## Forecast quality by theta state", "",
           "Forecast positions 2 and later.", "", to_md(pd.DataFrame(rows_q), index=False), ""]

    pool_f = root / "summary" / "theta_diag_pool.csv.gz"
    if a.pool_seeds:
        pool_log(root, a.pool_seeds, tuned, K, rho_s, design, sig).to_csv(pool_f, index=False)
    if pool_f.exists():
        md += pool_section(pd.read_csv(pool_f))
    out = root / "summary" / "theta_diag.md"
    out.write_text("\n".join(md), encoding="utf-8")
    print(f"wrote {out}")


if __name__ == "__main__":
    main()
