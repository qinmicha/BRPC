"""Follow-up diagnostics after the outside review of the pilot (2026-12-08).  Three parts, all offline:

    python -m calib.recall.summarize_followup --cov figs/recall/s02/step2b \
        --lam 1=figs/recall/s02/lam1 0.5=figs/recall/s02/lam0.5 0=figs/recall/s02/lam0 \
        --out figs/recall/s02/followup

A. x coverage (--cov, and every --lam folder).  The stream is regenerated from the seed (same MRConfig as the
   runner) to get the x range [lo, hi] of every batch.  For a forecast of batch t made by a local learner that
   restarted n_det - 1 batches ago, the learner has seen batches t - n_det + 1 .. t - 1.  [0, 1] is cut into four
   quarters; every batch covers 2 (a half interval) or 4 of them; ``cover`` = number of quarters covered by the
   union of the seen batches: 2 = "half" (one half interval only), 3 = "three quarters", 4 = "full".
   ``inside`` = 1 when the x range of the forecast batch lies inside that union.  With n_det = 2 the learner has
   seen exactly one batch, whose range is full with probability 0.5 and independent of everything else, so
   half against full at n_det = 2 is a randomized comparison.
B. Archive theta (--lam folders, retrieval rows of runs made after commit f077756).  At every search step the
   driver stores the error |E[theta] - theta*_t| of the local learner (th_loc_err), of the pooled checkpoints
   (th_sel_err), of the checkpoints of the true regime (th_reg_*), of the last checkpoint of earlier visits of the
   true regime (th_regend_*) and of all checkpoints (th_all_err, th_best_err).  These use the true labels and
   theta*; they are evaluation only.
C. Discrepancy strength (--lam <value>=<folder> ...): the same tables for every lambda of
   f_lambda = y_sim(x, theta*) + lambda (f - y_sim(x, theta*)).

Cells: mean over seeds [95% t-interval]; differences are paired within seed (same stream).  The tau source x
phase cells are shown separately and, in the compact tables, averaged per seed over the six cells first.
"""
from __future__ import annotations

import argparse
import glob
import json
import re
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from typing import Dict, List

import numpy as np
import pandas as pd

from calib.recall.analysis import ci95
from calib.recall.summarize import to_md
from calib.recall.summarize_s2 import TS, _ordered, agg_file, parse_method

COVER = {2: "half", 3: "three quarters", 4: "full"}
GP = "G/"                    # prefix of the heads of a pass whose local learner has the gated theta step ("-Gate")
NDET = [("n_det=2", 2, 2), ("n_det=3", 3, 3), ("n_det=4", 4, 4), ("n_det=5-8", 5, 8), ("n_det>=9", 9, 10 ** 9)]
COV_METR = ["theta_err", "theta_err_seen", "rmse_f", "ls_joint"]
TH_COLS = ["th_loc_err", "th_sel_err", "th_selmean_err", "th_sel_best", "th_all_err", "th_best_err", "th_better",
           "th_reg_err", "th_reg_best", "th_reg_better", "th_regend_err", "th_regend_best"]


def _mask(lo: float, hi: float) -> int:
    """bit q is set when the batch range [lo, hi] covers the quarter [q/4, (q+1)/4]"""
    return sum(1 << q for q in range(4) if lo <= q / 4 + 1e-9 and hi >= (q + 1) / 4 - 1e-9)


def stream_masks(seed: int, phase: str, lam: float, meta: dict) -> np.ndarray:
    from calib.recall.multiregime import MRConfig, make_stream
    j = meta["job"]
    st = make_stream(seed, MRConfig(K=j["K"], rho_s=j["rho_s"], phase_mode=phase, design=j["design"], n_segments=j["n_segments"],
                                    drift=float(j.get("drift", 0.0)), lam=lam))
    return np.array([_mask(b["lo"], b["hi"]) for b in st.batches], int), np.array([b["th"] for b in st.batches], float),         [b["phi"] for b in st.batches]


def theta_star_on(phi, th: float, lam: float, u: int) -> float:
    """L2 projection of the truth of a batch on the quarters of [0, 1] in the bit mask u (uniform weight)."""
    from calib.recall.multiregime import THG, XG, _YSIM_G, truth
    keep = np.zeros(len(XG), bool)
    for q in range(4):
        if u >> q & 1:
            keep |= (XG >= q / 4 - 1e-12) & (XG <= (q + 1) / 4 + 1e-12)
    f = truth(XG[keep], phi, th, lam)
    return float(THG[((_YSIM_G[:, keep] - f[None, :]) ** 2).mean(1).argmin()])


def cov_file(arg) -> pd.DataFrame:
    """One raw file -> per method, n_det group, cover (and inside) the mean of every metric."""
    path, lam = arg
    df = pd.read_csv(path, usecols=lambda c: c in {"method", "seed", "phase", "tau_source", "t", "n_det", "theta_hat", "theta_star",
                                                   "rmse_f", "ls_joint", "revisit", "n_true"})
    ts = str(df.tau_source.iloc[0])
    if ts not in TS:
        return pd.DataFrame()
    seed, phase = int(df.seed.iloc[0]), str(df.phase.iloc[0])
    meta = json.loads((Path(path).parent.parent / "meta" / (Path(path).name[:-len(".csv.gz")] + ".json")).read_text())
    masks, th, phis = stream_masks(seed, phase, lam, meta)
    tt = df.drop_duplicates("t").set_index("t")
    chk = float(np.abs(th[tt.index.to_numpy()] - tt.theta_star.to_numpy()).max())      # the regenerated stream is the stored one
    assert chk < 1e-9, (path, chk)
    cover, inside, th_seen = {}, {}, {}
    for t, nd in zip(tt.index.to_numpy(), tt.n_det.to_numpy()):
        u = 0
        for s in range(t - int(nd) + 1, t):
            u |= int(masks[s])
        cover[t] = bin(u).count("1")
        inside[t] = int((int(masks[t]) & ~u) == 0)
        # projection of the truth of batch t on the part of [0, 1] seen since the restart (= theta* when all is seen)
        th_seen[t] = float(th[t]) if u in (0, 15) else theta_star_on(phis[t], float(th[t]), lam, u)
    df["cover"], df["inside"] = df.t.map(cover), df.t.map(inside)
    df["theta_err"] = (df.theta_hat - df.theta_star).abs()
    df["theta_err_seen"] = (df.theta_hat - df.t.map(th_seen)).abs()
    df["theta_seen_gap"] = (df.theta_star - df.t.map(th_seen)).abs()
    df = df[df.n_det >= 2]
    df["grp"] = ""
    for name, a, b in NDET:
        df.loc[(df.n_det >= a) & (df.n_det <= b), "grp"] = name
    out = []
    for keys, tag in ((["grp", "cover"], "cover"), (["grp", "cover", "inside"], "cover_inside")):
        g = df.groupby(["method"] + keys)[COV_METR + ["theta_seen_gap"]].mean()
        g["n"] = df.groupby(["method"] + keys).size()
        g = g.reset_index()
        g["split"] = tag
        out.append(g)
    a = pd.concat(out, ignore_index=True)
    vh = [parse_method(mm, ts) for mm in a.method]
    a["head"] = [GP + h if v == "gate" else h for v, h in vh]       # heads of a "-Gate" pass get the prefix "G/"
    a = a[[v in ("plain", "gate") for v, _ in vh]].copy()
    a["seed"], a["phase"], a["tau_source"], a["lam"] = seed, phase, ts, lam
    return a


def th_file(arg) -> pd.DataFrame:
    """One retrieval file -> per head, visit group and search step the mean of the archive theta columns."""
    path, lam = arg
    r = pd.read_csv(path)
    if r.empty or "th_loc_err" not in r.columns:
        return pd.DataFrame()
    if "event" in r.columns:
        r = r[r.event.isna()]
    ts = str(r.tau_source.iloc[0])
    if ts not in TS:
        return pd.DataFrame()
    out = []
    for head, x in r.groupby("head"):
        variant, hd = parse_method(head, ts)
        if variant != "plain":
            continue
        rev, anyr = (x.revisit == 1).to_numpy(), (x.any_reg == 1).to_numpy()
        for gname, gm in (("revisit", rev & anyr), ("first visit", ~rev)):
            for step in ["all"] + sorted(int(v) for v in x.n.unique()):
                y = x[gm & ((x.n == step).to_numpy() if step != "all" else True)]
                if y.empty:
                    continue
                row = dict(head=hd, group=gname, step=str(step), n_steps=len(y), borrowed=float((y.Qsize > 0).mean()))
                for c in TH_COLS:
                    if c in y.columns:
                        row[c] = float(y[c].mean())                       # NaN rows (nothing pooled / no earlier visit) are skipped
                b = y[y.Qsize > 0]                                         # the local learner on the steps where something is pooled
                row["th_loc_err_borrowed"] = float(b.th_loc_err.mean()) if len(b) else np.nan
                e = y[y.th_regend_err.notna()] if "th_regend_err" in y.columns else y.iloc[:0]
                row["th_loc_err_regend"] = float(e.th_loc_err.mean()) if len(e) else np.nan
                out.append(row)
    a = pd.DataFrame(out)
    if a.empty:
        return a
    a["seed"], a["phase"], a["tau_source"], a["lam"] = int(r.seed.iloc[0]), str(r.phase.iloc[0]), ts, lam
    return a


THC = ["th_loc_err", "th_sel_err", "th_selmean_err", "th_reg_err", "th_regend_err", "th_head_err", "head_to_local", "th_reg_better",
       "d_sel", "d_selmean", "d_reg", "d_regend", "d_head"]


def thcov_file(arg) -> pd.DataFrame:
    """Archive theta by the x coverage of the current segment so far (batches tau..t), true revisits with an entrance of
    the true regime, per head and search step.  Also what the recall head then forecasts with: the hard-decision head
    builds its learner from the pooled checkpoints and lets it assimilate batch t (one PF step, discrepancy-free
    likelihood); th_head_err = |theta_hat of that head at the forecast of batch t + 1 - theta*_t| (rows where it
    forecasts with the recalled learner), head_to_local = |theta_hat of the head - theta_hat of the baseline|."""
    path, lam = arg
    r = pd.read_csv(path)
    if r.empty or "th_loc_err" not in r.columns:
        return pd.DataFrame()
    if "event" in r.columns:
        r = r[r.event.isna()]
    ts = str(r.tau_source.iloc[0])
    if ts not in TS:
        return pd.DataFrame()
    r = r[(r.revisit == 1) & (r.any_reg == 1)].copy()
    seed, phase = int(r.seed.iloc[0]), str(r.phase.iloc[0])
    meta = json.loads((Path(path).parent.parent / "meta" / (Path(path).name[:-len(".csv.gz")] + ".json")).read_text())
    masks, th, _ = stream_masks(seed, phase, lam, meta)
    cov = []
    for t, tau in zip(r.t.to_numpy(), r.tau.to_numpy()):
        u = 0
        for b in range(int(tau), int(t) + 1):
            u |= int(masks[b])
        cov.append(bin(u).count("1"))
    r["cover"] = cov
    raw = pd.read_csv(str(path).replace("retr", "raw"), usecols=["method", "t", "theta_hat", "recall_on"])
    ps = raw[raw.method.str.startswith("PS-")].set_index("t").theta_hat        # the pass's own baseline
    out = []
    for head, x in r.groupby("head"):
        variant, hd = parse_method(head, ts)
        if variant not in ("plain", "gate"):
            continue
        hd = GP + hd if variant == "gate" else hd
        x = x.copy()
        hh = raw[raw.method == head].set_index("t")
        tf = x.t.to_numpy() + 1                                   # the forecast made after this search step
        on = hh.recall_on.reindex(tf).to_numpy() == 1
        hat = hh.theta_hat.reindex(tf).to_numpy()
        x["th_head_err"] = np.where(on, np.abs(hat - th[x.t.to_numpy()]), np.nan)
        x["head_to_local"] = np.where(on, np.abs(hat - ps.reindex(tf).to_numpy()), np.nan)
        for c, a in (("d_sel", "th_sel_err"), ("d_selmean", "th_selmean_err"), ("d_reg", "th_reg_err"), ("d_regend", "th_regend_err"),
                     ("d_head", "th_head_err")):
            x[c] = x[a] - x.th_loc_err                            # paired with the local learner on the same step
        x["step"] = x.n.astype(int).astype(str)
        for keys in (["step", "cover"], ["cover"]):
            g = x.groupby(keys)[THC].mean()
            g["rows"] = x.groupby(keys).size()
            g = g.reset_index()
            if "step" not in keys:
                g["step"] = "all"
            g["head"] = hd
            out.append(g)
    a = pd.concat(out, ignore_index=True) if out else pd.DataFrame()
    if a.empty:
        return a
    a["seed"], a["phase"], a["tau_source"], a["lam"] = seed, phase, ts, lam
    return a


def thcov_table(tc: pd.DataFrame, head: str, cols: List[str], steps: List[str], signed: bool = False) -> str:
    """rows: search step x coverage; mean of the six cells per seed, then over seeds"""
    x = tc[(tc["head"] == head) & tc.step.isin(steps)]
    g = x.groupby(["seed", "step", "cover"]).agg({**{c: "mean" for c in cols}, "rows": "sum"}).reset_index()
    recs = []
    for (stp, cov), y in g.groupby(["step", "cover"]):
        row = {"search step": stp, "seen so far": COVER[int(cov)], "steps per seed": f"{y.rows.mean():.0f}"}
        for c in cols:
            v = y[c].dropna()
            row[c] = _fmt(v, signed=signed) if len(v) >= 2 else ""
        recs.append(row)
    if not recs:
        return "_no data_"
    t = pd.DataFrame(recs)
    t["o"] = [steps.index(v) for v in t["search step"]]
    return to_md(t.sort_values(["o"], kind="stable").drop(columns="o").set_index(["search step", "seen so far"]))


def _pmap(fn, args, workers):
    if workers > 1 and len(args) > 1:
        with ProcessPoolExecutor(max_workers=workers) as ex:
            parts = list(ex.map(fn, args, chunksize=2))
    else:
        parts = [fn(a) for a in args]
    parts = [p for p in parts if len(p)]
    return pd.concat(parts, ignore_index=True) if parts else pd.DataFrame()


def _files(folder: Path, sub: str) -> List[str]:
    return [f for f in sorted(glob.glob(str(folder / sub / "*.csv.gz"))) if "_PS-" in Path(f).name and ".tmp." not in Path(f).name]


def _fmt(v, digits=3, signed=False):
    mean, lo, hi, _ = ci95(np.asarray(v, float))
    s = "+" if signed else ""
    return f"{mean:{s}.{digits}f} [{lo:{s}.{digits}f}, {hi:{s}.{digits}f}]"


def _cells_table(recs: List[dict], index: List[str], col: str, order: List[str]) -> str:
    if not recs:
        return "_no data_"
    piv = pd.DataFrame(recs).pivot_table(index=index, columns=col, values="cell", aggfunc="first", sort=False)
    piv = piv.reindex(columns=[c for c in order if c in piv.columns])
    return to_md(_ordered(piv) if index[0] == "tau_source" else piv)


def cov_levels(cv: pd.DataFrame, head: str, metric: str, pooled: bool) -> str:
    """rows: n_det group (x cell); columns: cover; cell: mean over seeds [95% t-interval] and the mean number of forecasts"""
    x = cv[(cv.split == "cover") & (cv["head"] == head)]
    recs = []
    if pooled:                                       # per seed: mean over the six cells, then over seeds
        x = x.groupby(["seed", "grp", "cover"]).agg(v=(metric, "mean"), n=("n", "sum")).reset_index()
        for (grp, cov), g in x.groupby(["grp", "cover"]):
            if len(g) >= 2:
                recs.append(dict(grp=grp, cover=COVER[cov], cell=f"{_fmt(g.v)} (n={g.n.mean():.0f})"))
        return _cells_table(recs, ["grp"], "cover", list(COVER.values()))
    for (ts, ph, grp, cov), g in x.groupby(["tau_source", "phase", "grp", "cover"]):
        if len(g) >= 2:
            recs.append(dict(tau_source=ts, phase=ph, grp=grp, cover=COVER[cov], cell=f"{_fmt(g[metric])} (n={g.n.mean():.0f})"))
    return _cells_table(recs, ["tau_source", "phase", "grp"], "cover", list(COVER.values()))


def cov_diff(cv: pd.DataFrame, head: str, metric: str, a: int = 2, b: int = 4, base: str = "") -> str:
    """Paired within stream: (metric at cover a) - (metric at cover b), per n_det group; with ``base`` the same for
    the difference head - base (does the gain over the baseline depend on the coverage)."""
    x = cv[(cv.split == "cover") & cv.cover.isin([a, b])]
    key = ["tau_source", "phase", "seed", "grp", "cover"]
    w = x[x["head"] == head].set_index(key)[metric]
    if base:
        w = (w - x[x["head"] == base].set_index(key)[metric]).dropna()
    w = w.unstack("cover")
    d = (w[a] - w[b]).dropna().reset_index(name="d")
    recs = []
    for (ts, ph, grp), g in d.groupby(["tau_source", "phase", "grp"]):
        if len(g) >= 2:
            recs.append(dict(tau_source=ts, phase=ph, grp=grp, cell=_fmt(g.d, signed=True)))
    pooled = d.groupby(["seed", "grp"]).d.mean().reset_index()
    prow = {grp: _fmt(g.d, signed=True) for grp, g in pooled.groupby("grp") if len(g) >= 2}
    if not recs:
        return "_no data_"
    piv = pd.DataFrame(recs).pivot_table(index=["tau_source", "phase"], columns="grp", values="cell", aggfunc="first", sort=False)
    piv = _ordered(piv.reindex(columns=[n for n, _, _ in NDET if n in piv.columns]))
    piv.loc[("mean of the six cells", ""), :] = [prow.get(c, "") for c in piv.columns]
    return to_md(piv)


INSIDE = {(2, 0): "half, forecast batch reaches outside", (2, 1): "half, forecast batch inside", (3, 0): "three quarters, outside",
          (3, 1): "three quarters, inside", (4, 1): "full"}


def cov_by_head(cv: pd.DataFrame, heads: List[str], metric: str, grp: str, base: str = "PS", inside: bool = False) -> str:
    """Compact: rows = head, columns = cover; cell = head - base at that coverage (per seed mean over the six cells).
    With ``inside`` the coverage classes are split by whether the x range of the forecast batch lies inside the union
    of the ranges seen since the restart."""
    x = cv[(cv.split == ("cover_inside" if inside else "cover")) & (cv.grp == grp)]
    if inside:
        x = x.assign(cover=[INSIDE.get((int(c), int(i)), "") for c, i in zip(x.cover, x.inside)])
        names = {v: v for v in INSIDE.values()}
    else:
        names = COVER
    key = ["tau_source", "phase", "seed", "cover"]
    b = x[x["head"] == base].set_index(key)[metric]
    recs = []
    for hd in heads:
        if hd == base:
            v = b.reset_index(name="d")
        else:
            v = (x[x["head"] == hd].set_index(key)[metric] - b).dropna().reset_index(name="d")
        if v.empty:
            continue
        v = v.groupby(["seed", "cover"]).d.mean().reset_index()
        for cov, g in v.groupby("cover"):
            if len(g) >= 2:
                recs.append(dict(head=hd + (" (level)" if hd == base else f" - {base}"), cover=names[cov], cell=_fmt(g.d, signed=hd != base)))
    return _cells_table(recs, ["head"], "cover", list(names.values()))


def th_table(th: pd.DataFrame, head: str, group: str, cols: List[str], pooled: bool, steps=("all",)) -> str:
    x = th[(th["head"] == head) & (th.group == group) & th.step.isin(steps)]
    recs = []
    if pooled:
        x = x.groupby(["seed", "step"])[cols].mean().reset_index()
        for stp, g in x.groupby("step"):
            for c in cols:
                v = g[c].dropna()
                if len(v) >= 2:
                    recs.append(dict(step=stp, col=c, cell=_fmt(v)))
        return _cells_table(recs, ["step"], "col", cols)
    for (ts, ph, stp), g in x.groupby(["tau_source", "phase", "step"]):
        for c in cols:
            v = g[c].dropna()
            if len(v) >= 2:
                recs.append(dict(tau_source=ts, phase=ph, step=stp, col=c, cell=_fmt(v)))
    return _cells_table(recs, ["tau_source", "phase", "step"], "col", cols)


def th_diff(th: pd.DataFrame, head: str, group: str, pairs: List[tuple], steps=("all",)) -> str:
    """pairs: (label, column A, column B); cell: A - B paired within stream, six cells and their mean."""
    x = th[(th["head"] == head) & (th.group == group) & th.step.isin(steps)]
    recs, pooled = [], {}
    for lab, a, b in pairs:
        if a not in x.columns or b not in x.columns:
            continue
        d = x.assign(d=x[a] - x[b]).dropna(subset=["d"])
        for (ts, ph, stp), g in d.groupby(["tau_source", "phase", "step"]):
            if len(g) >= 2:
                recs.append(dict(tau_source=ts, phase=ph, step=stp, col=lab, cell=_fmt(g.d, signed=True)))
        for stp, g in d.groupby(["seed", "step"]).d.mean().reset_index().groupby("step"):
            if len(g) >= 2:
                pooled[(stp, lab)] = _fmt(g.d, signed=True)
    if not recs:
        return "_no data_"
    piv = pd.DataFrame(recs).pivot_table(index=["tau_source", "phase", "step"], columns="col", values="cell", aggfunc="first", sort=False)
    piv = _ordered(piv.reindex(columns=[p[0] for p in pairs if p[0] in piv.columns]))
    for stp in steps:
        piv.loc[("mean of the six cells", "", stp), :] = [pooled.get((stp, c), "") for c in piv.columns]
    return to_md(piv)


def lam_table(aggs: Dict[str, pd.DataFrame], pairs: List[tuple], metric: str, subset: str, pooled: bool, digits: int = 3) -> str:
    """rows: lambda (x cell); columns: pairs (label, head A, head B or "" for the level of A)"""
    recs = []
    for lam, agg in aggs.items():
        x = agg[(agg.subset == subset) & (agg.variant == "plain")]
        w = x.pivot_table(index=["tau_source", "phase", "seed"], columns="head", values=metric)
        for lab, a, b in pairs:
            if a not in w.columns or (b and b not in w.columns):
                continue
            d = (w[a] - w[b] if b else w[a]).dropna()
            if pooled:
                v = d.groupby(level="seed").mean()
                recs.append(dict(lam=f"lambda={lam}", col=lab, cell=_fmt(v, digits, signed=bool(b))))
            else:
                for (ts, ph), g in d.groupby(level=["tau_source", "phase"]):
                    recs.append(dict(tau_source=ts, phase=ph, lam=f"lambda={lam}", col=lab, cell=_fmt(g, digits, signed=bool(b))))
    idx = ["lam"] if pooled else ["tau_source", "phase", "lam"]
    return _cells_table(recs, idx, "col", [p[0] for p in pairs])


def spec_table(agg: pd.DataFrame, pairs: List[tuple], specs: List[tuple], digits: int = 3) -> str:
    """rows: (metric, subset); columns: pairs (label, head A, head B or "" for the level of A); mean of the six cells
    per seed, then mean over seeds [95% t-interval]"""
    recs = []
    for metric, subset in specs:
        x = agg[(agg.subset == subset) & (agg.variant == "plain")]
        w = x.pivot_table(index=["tau_source", "phase", "seed"], columns="head", values=metric)
        for lab, a, b in pairs:
            if a not in w.columns or (b and b not in w.columns):
                continue
            d = (w[a] - w[b] if b else w[a]).dropna().groupby(level="seed").mean()
            recs.append(dict(row=f"{metric}, {subset}", col=lab, cell=_fmt(d, digits, signed=bool(b))))
    return _cells_table(recs, ["row"], "col", [p[0] for p in pairs])


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--cov", nargs="*", default=[], help="folders (lambda = 1) for the x coverage split, e.g. the 30-seed p2s2b folder")
    ap.add_argument("--lam", nargs="*", default=[], help="<lambda>=<folder> of --profile p2w runs")
    ap.add_argument("--gate", default="", help="folder of a --profile p2g run (gated theta step of the recalled learner)")
    ap.add_argument("--gateps", default="", help="folder of a --profile p2gb run (every learner gated, baseline included); needs --gate")
    ap.add_argument("--out", required=True)
    ap.add_argument("--wide", default="1.5", help="factor c of the widened baseline (validation choice of the pilot)")
    ap.add_argument("--lw", default="3", help="factor c of the local + wide mixture")
    ap.add_argument("--workers", type=int, default=6)
    a = ap.parse_args(argv)
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    lam_dirs = {s.split("=", 1)[0]: Path(s.split("=", 1)[1]) for s in a.lam}
    md = ["# Follow-up to the outside review: x coverage, archive theta, discrepancy strength", "",
          "Cells: mean over seeds [95% t-interval]; differences are paired within seed.  theta error = |E[theta] - theta*_t| with "
          "theta*_t the L2 projection on the whole interval [0, 1].", ""]

    # ---------- A. coverage ----------
    for folder in [Path(f) for f in a.cov]:
        cv = _pmap(cov_file, [(f, 1.0) for f in _files(folder, "raw")], a.workers)
        cv.to_csv(out / f"cover_{folder.name}.csv", index=False)
        seeds = sorted(int(s) for s in cv.seed.unique())
        md += [f"## A. x coverage since the restart of the local learner ({folder.as_posix()}, {len(seeds)} seeds, lambda = 1)", "",
               "cover = part of [0, 1] covered by the batches the local learner has seen since its restart (half: one half interval "
               "only; full: the whole interval).  n = mean number of forecasts per stream (or per seed in the pooled tables).", "",
               "### A.1 Baseline (PS), theta error, mean of the six cells", "", cov_levels(cv, "PS", "theta_err", True), "",
               "### A.2 Baseline, theta error: half minus full, paired within stream", "", cov_diff(cv, "PS", "theta_err"), "",
               "### A.3 Baseline, rmse_f, mean of the six cells", "", cov_levels(cv, "PS", "rmse_f", True), "",
               "### A.4 Baseline, rmse_f: half minus full, paired within stream", "", cov_diff(cv, "PS", "rmse_f"), "",
               "### A.5 Baseline, theta error by cell", "", cov_levels(cv, "PS", "theta_err", False), ""]
        heads = [h for h in ["PS", "M1", "e0.45:M1", "e0.45", "nomatch:M1", "e0.45:rand:M1"] if h in set(cv["head"])]
        for grp in ("n_det=2", "n_det=3", "n_det=4"):
            md += [f"### A.6 Recall heads against the baseline by coverage, {grp} (mean of the six cells)", "",
                   "theta error:", "", cov_by_head(cv, heads, "theta_err", grp), "",
                   "rmse_f:", "", cov_by_head(cv, heads, "rmse_f", grp), "",
                   "ls_joint:", "", cov_by_head(cv, heads, "ls_joint", grp), ""]
        md += ["### A.8 One batch seen (n_det = 2), split by whether the forecast batch lies inside the seen x range (mean of the six cells)", "",
               "rmse_f:", "", cov_by_head(cv, heads, "rmse_f", "n_det=2", inside=True), "",
               "theta error:", "", cov_by_head(cv, heads, "theta_err", "n_det=2", inside=True), "",
               "ls_joint:", "", cov_by_head(cv, heads, "ls_joint", "n_det=2", inside=True), ""]
        md += ["### A.9 Which theta does the local learner estimate when it has seen part of [0, 1]", "",
               "theta_err: distance of the baseline's posterior mean to theta*_t (projection on [0, 1]); theta_err_seen: distance to the "
               "projection of the same truth on the part of [0, 1] seen since the restart (uniform weight; exact for n_det = 2, where one "
               "batch has been seen); theta_seen_gap: distance between the two projections.  Mean of the six cells.", ""]
        for metric in ("theta_err", "theta_err_seen", "theta_seen_gap"):
            md += [f"{metric}:", "", cov_levels(cv[cv.grp.isin(["n_det=2", "n_det=3"])], "PS", metric, True), ""]
        if "e0.45:M1" in heads:
            md += ["### A.7 (e0.45:M1 - PS) at half minus (e0.45:M1 - PS) at full: does the gain depend on the coverage", "",
                   "rmse_f:", "", cov_diff(cv, "e0.45:M1", "rmse_f", base="PS"), "",
                   "theta error:", "", cov_diff(cv, "e0.45:M1", "theta_err", base="PS"), ""]

    # ---------- B / C. lambda folders ----------
    aggs, covs, ths, thcs = {}, {}, {}, {}
    for lam, folder in lam_dirs.items():
        prof = json.loads((folder / "profile.json").read_text()) if (folder / "profile.json").exists() else {}
        m = int(prof.get("tuned", {}).get("m", 6))
        aggs[lam] = _pmap(agg_file, [(f, m) for f in _files(folder, "raw")], a.workers)
        covs[lam] = _pmap(cov_file, [(f, float(lam)) for f in _files(folder, "raw")], a.workers)
        ths[lam] = _pmap(th_file, [(f, float(lam)) for f in _files(folder, "retr")], a.workers)
        thcs[lam] = _pmap(thcov_file, [(f, float(lam)) for f in _files(folder, "retr")], a.workers)
        if len(thcs[lam]):
            thcs[lam].to_csv(out / f"archive_theta_cover_lam{lam}.csv", index=False)
        aggs[lam].to_csv(out / f"agg_lam{lam}.csv", index=False)
        covs[lam].to_csv(out / f"cover_lam{lam}.csv", index=False)
        ths[lam].to_csv(out / f"archive_theta_lam{lam}.csv", index=False)

    if ths:
        lv = ["th_loc_err", "th_sel_err", "th_reg_err", "th_reg_best", "th_regend_err", "th_regend_best", "th_all_err", "th_best_err"]
        sh = ["borrowed", "th_better", "th_reg_better"]
        prs = [("pooled - local", "th_sel_err", "th_loc_err_borrowed"), ("true regime, same position - local", "th_reg_err", "th_loc_err"),
               ("true regime, end of last visit - local", "th_regend_err", "th_loc_err_regend"),
               ("best of true regime - local", "th_reg_best", "th_loc_err"), ("best of all - local", "th_best_err", "th_loc_err")]
        steps_all = ["all", "1", "2", "3", "4", "5", "6"]
        md += ["## B. Does the archive hold a better theta than the local learner", "",
               "Search steps (n = 1..m after a restart) of true revisits for which an entrance of the true regime exists.  Columns: "
               "th_loc_err local learner; th_sel_err the pooled checkpoints (q-weighted), only steps where something is pooled; "
               "th_reg_err / th_reg_best mean / smallest error over the checkpoints of the true regime at the same position "
               "(entrance + n - 1); th_regend_err / th_regend_best mean / smallest error over the last checkpoints of earlier visits "
               "of the true regime; th_all_err / th_best_err mean / smallest over all available checkpoints at the same position.  "
               "The smallest of many candidates is optimistic by construction (it uses theta*).", ""]
        for lam, th in ths.items():
            if th.empty:
                md += [f"### lambda = {lam}: no archive theta columns in this folder", ""]
                continue
            seeds = sorted(int(s) for s in th.seed.unique())
            for head, tag in (("e0.45", "strict threshold eps = 0.45"), ("M0", "tuned threshold eps = 1.5")):
                if head not in set(th["head"]):
                    continue
                md += [f"### B.1 lambda = {lam}, {tag}, revisits: levels by search step, mean of the six cells ({len(seeds)} seeds)", "",
                       th_table(th, head, "revisit", lv, True, steps_all), "",
                       f"### B.2 lambda = {lam}, {tag}, revisits: paired differences (all search steps)", "",
                       th_diff(th, head, "revisit", prs), "",
                       f"### B.3 lambda = {lam}, {tag}, revisits: shares (borrowed: something pooled; th_better: share of all checkpoints "
                       "with a smaller error than the local learner; th_reg_better: the same among the true regime)", "",
                       th_table(th, head, "revisit", sh, True, steps_all), ""]
            tc = thcs.get(lam, pd.DataFrame())
            if len(tc) and "e0.45" in set(tc["head"]):
                st3 = ["1", "2", "3", "all"]
                md += [f"### B.6 lambda = {lam}, revisits, by the part of [0, 1] the current segment has covered so far (strict threshold, "
                       "mean of the six cells)", "",
                       "th_selmean_err: error of the q-weighted mean of the pooled checkpoints; th_head_err: error of the hard-decision head's "
                       "theta at the next forecast, that is, after its learner (built from the pooled checkpoints) has assimilated the current "
                       "batch; head_to_local: distance between that theta and the baseline's.", "",
                       thcov_table(tc, "e0.45", ["th_loc_err", "th_sel_err", "th_selmean_err", "th_reg_err", "th_regend_err", "th_head_err",
                                                 "head_to_local", "th_reg_better"], st3), "",
                       f"### B.7 lambda = {lam}, the same, paired differences against the local learner on the same search step", "",
                       "d_sel = th_sel_err - th_loc_err, d_selmean, d_reg, d_regend, d_head likewise.", "",
                       thcov_table(tc, "e0.45", ["d_sel", "d_selmean", "d_reg", "d_regend", "d_head"], st3, signed=True), ""]
            head = "e0.45" if "e0.45" in set(th["head"]) else th["head"].iloc[0]
            md += [f"### B.4 lambda = {lam}, revisits: levels by cell (all search steps, head {head})", "", th_table(th, head, "revisit", lv, False), "",
                   f"### B.5 lambda = {lam}, first visits (no checkpoint of the true regime): levels, mean of the six cells", "",
                   th_table(th, head, "first visit", ["th_loc_err", "th_sel_err", "th_all_err", "th_best_err", "th_better"], True, steps_all), ""]

    if aggs:
        W, LW = f"wide{a.wide}", f"LW{a.lw}"
        seeds = {lam: sorted(int(s) for s in g.seed.unique()) for lam, g in aggs.items()}
        md += ["## C. Discrepancy strength: f_lambda = y_sim(x, theta*) + lambda (f - y_sim(x, theta*))", "",
               f"Same seeds, inputs, noise draws and regime sequence for every lambda; seeds {seeds}.  Thresholds, m, beta and the "
               f"factors c (wide {a.wide}, local + wide {a.lw}) are those chosen at lambda = 1; nothing is tuned again.", ""]
        lev = [("PS", "PS", ""), ("theta+delta M1", "e0.45:M1", ""), ("theta only M1", "e0.45:thonly:M1", ""), ("delta only M1", "e0.45:donly:M1", "")]
        m1 = [("theta+delta", "e0.45:M1", "PS"), ("theta only", "e0.45:thonly:M1", "PS"), ("delta only", "e0.45:donly:M1", "PS"),
              ("theta only - both", "e0.45:thonly:M1", "e0.45:M1"), ("delta only - both", "e0.45:donly:M1", "e0.45:M1")]
        hd = [("theta+delta", "e0.45", "PS"), ("theta only", "e0.45:thonly", "PS"), ("delta only", "e0.45:donly", "PS"),
              ("theta only - both", "e0.45:thonly", "e0.45"), ("delta only - both", "e0.45:donly", "e0.45")]
        oth = [("wide", W, "PS"), ("local+wide", LW, "PS"), ("pool M1", "nomatch:M1", "PS"), ("M1 eps0.45 - (local+wide)", "e0.45:M1", LW),
               ("M1 eps0.45 - wide", "e0.45:M1", W)]
        md += ["### C.1 Levels, mean of the six cells", ""]
        for metric, subset in (("theta_err", "all"), ("theta_err", "det3"), ("rmse_f", "all"), ("rmse_f", "rev3"), ("ls_joint", "all")):
            md += [f"{metric}, {subset}:", "", lam_table(aggs, lev, metric, subset, True), ""]
        for tag, pairs, n in (("M1 mixture with the local learner", m1, "2"), ("hard decision", hd, "3")):
            md += [f"### C.{n} theta x delta ablation at eps = 0.45, {tag}: mean of the six cells", "",
                   "Columns 1-3 against the baseline; columns 4-5 against borrowing both.", ""]
            for metric, subset in (("theta_err", "all"), ("theta_err", "det3"), ("theta_err", "rev3"), ("rmse_f", "rev3"), ("rmse_f", "all"),
                                   ("ls_joint", "all")):
                md += [f"{metric}, {subset}:", "", lam_table(aggs, pairs, metric, subset, True), ""]
        md += ["### C.4 Widened baseline and mixtures against the baseline, ls_joint over all forecasts, mean of the six cells", "",
               lam_table(aggs, oth, "ls_joint", "all", True), "",
               "### C.5 The M1 ablation by cell", ""]
        for metric, subset in (("theta_err", "all"), ("rmse_f", "rev3"), ("ls_joint", "all")):
            md += [f"{metric}, {subset}:", "", lam_table(aggs, m1, metric, subset, False), ""]
        md += ["### C.6 x coverage by lambda: baseline theta error (mean of the six cells)", ""]
        for lam, cv in covs.items():
            md += [f"lambda = {lam}:", "", cov_levels(cv, "PS", "theta_err", True), ""]
        md += ["### C.7 x coverage by lambda: theta-only M1 minus baseline, theta error", ""]
        for lam, cv in covs.items():
            for grp in ("n_det=2", "n_det=3"):
                md += [f"lambda = {lam}, {grp}:", "",
                       cov_by_head(cv, ["PS", "e0.45:M1", "e0.45:thonly:M1", "e0.45:donly:M1"], "theta_err", grp), ""]
        md += ["### C.8 x coverage by lambda: one batch seen (n_det = 2), rmse_f by whether the forecast batch lies inside the seen range", ""]
        for lam, cv in covs.items():
            md += [f"lambda = {lam}:", "",
                   cov_by_head(cv, ["PS", "e0.45:M1", "e0.45:thonly:M1", "e0.45:donly:M1", "nomatch:M1"], "rmse_f", "n_det=2", inside=True), ""]
    # ---------- D. gated theta step ----------
    if a.gate:
        folder = Path(a.gate)
        prof = json.loads((folder / "profile.json").read_text()) if (folder / "profile.json").exists() else {}
        m = int(prof.get("tuned", {}).get("m", 6))
        ag = _pmap(agg_file, [(f, m) for f in _files(folder, "raw")], a.workers)
        cg = _pmap(cov_file, [(f, 1.0) for f in _files(folder, "raw")], a.workers)
        tg = _pmap(thcov_file, [(f, 1.0) for f in _files(folder, "retr")], a.workers)
        ag.to_csv(out / "agg_gate.csv", index=False)
        cg.to_csv(out / "cover_gate.csv", index=False)
        tg.to_csv(out / "archive_theta_cover_gate.csv", index=False)
        seeds = sorted(int(v) for v in ag.seed.unique())
        specs = [("theta_err", "all"), ("theta_err", "rev3"), ("theta_err", "det3"), ("rmse_f", "rev3"), ("rmse_f", "rev3_after"),
                 ("rmse_f", "all"), ("ls_joint", "all")]
        md += [f"## D. Recalled learner with a gated theta step (HeadSpec.pf_gate; {folder.as_posix()}, seeds {seeds})", "",
               "gc: the recalled learner reweights its theta particles on the newest batch only when the current segment's batches "
               "cover [0, 1]; gb: only when the newest batch itself covers [0, 1]; otherwise the batch only enters the discrepancy.  "
               "Mean of the six cells; differences paired within seed.", ""]
        for title, b in (("theta and discrepancy borrowed", "e0.45"), ("only theta borrowed", "e0.45:thonly")):
            for tag, suf in (("hard decision", ""), ("M1 mixture", ":M1")):
                U, C, B = b + suf, b + ":gc" + suf, b + ":gb" + suf
                pairs = [("ungated - PS", U, "PS"), ("gc - PS", C, "PS"), ("gb - PS", B, "PS"), ("gc - ungated", C, U), ("gb - ungated", B, U)]
                md += [f"### D.1 {title}, {tag}", "", spec_table(ag, pairs, specs), ""]
        hh = ["PS", "e0.45", "e0.45:gc", "e0.45:gb", "e0.45:thonly", "e0.45:thonly:gc", "e0.45:thonly:gb"]
        hm = ["PS"] + [h + ":M1" for h in hh[1:]]
        md += ["### D.2 One batch seen (n_det = 2), by x coverage: hard decision", "",
               "theta error:", "", cov_by_head(cg, hh, "theta_err", "n_det=2", inside=True), "",
               "rmse_f:", "", cov_by_head(cg, hh, "rmse_f", "n_det=2", inside=True), "",
               "### D.3 One batch seen (n_det = 2), by x coverage: M1 mixture", "",
               "theta error:", "", cov_by_head(cg, hm, "theta_err", "n_det=2", inside=True), "",
               "rmse_f:", "", cov_by_head(cg, hm, "rmse_f", "n_det=2", inside=True), "",
               "ls_joint:", "", cov_by_head(cg, hm, "ls_joint", "n_det=2", inside=True), "",
               "### D.4 n_det = 3 and 4, by x coverage (M1 mixture, theta error)", "",
               "n_det = 3:", "", cov_by_head(cg, hm, "theta_err", "n_det=3"), "",
               "n_det = 4:", "", cov_by_head(cg, hm, "theta_err", "n_det=4"), ""]
        cols = ["th_loc_err", "th_selmean_err", "th_head_err", "d_head"]
        for hd in ("e0.45", "e0.45:gc", "e0.45:gb"):
            if len(tg) and hd in set(tg["head"]):
                md += [f"### D.5 The theta the hard-decision head forecasts with after a search step, head {hd} (revisits)", "",
                       thcov_table(tg, hd, cols, ["1", "2", "3", "all"]), ""]
    # ---------- E. the gate in the baseline itself ----------
    if a.gateps and a.gate:
        folder = Path(a.gateps)
        prof = json.loads((folder / "profile.json").read_text()) if (folder / "profile.json").exists() else {}
        m = int(prof.get("tuned", {}).get("m", 6))
        ap_ = _pmap(agg_file, [(f, m) for f in _files(folder, "raw")], a.workers)
        ap_ = ap_[ap_.variant == "gate"].copy()
        ap_["head"], ap_["variant"] = GP + ap_["head"], "plain"
        both = pd.concat([ag, ap_], ignore_index=True)
        cp = _pmap(cov_file, [(f, 1.0) for f in _files(folder, "raw")], a.workers)
        both.to_csv(out / "agg_gate_ps.csv", index=False)
        cp.to_csv(out / "cover_gate_ps.csv", index=False)
        G = lambda h: GP + h
        specs2 = specs + [("ls_joint", "det3"), ("cov90", "all"), ("sd_pred", "all")]
        md += [f"## E. The gate in every learner of the pass, baseline included ({folder.as_posix()}, local method with the suffix -Gate)", "",
               "G/PS: the restart baseline whose particle filter leaves theta untouched on batches that do not cover [0, 1] "
               "(PFConfig.theta_gate_x); G/<head>: recall heads of that pass (their learners are gated in the same way).  PS and "
               "the heads without the prefix are from the pass of Part D on the same streams.  Mean of the six cells, paired within "
               "seed.  With detected tau the gated pass restarts at its own detections.", "",
               "### E.1 Levels", "",
               spec_table(both, [("PS", "PS", ""), ("G/PS", G("PS"), ""), ("e0.45:M1", "e0.45:M1", ""), ("e0.45:gb:M1", "e0.45:gb:M1", ""),
                                 ("G/e0.45:M1", G("e0.45:M1"), "")], specs2), "",
               "### E.2 Against the ungated baseline PS", "",
               spec_table(both, [("G/PS - PS", G("PS"), "PS"), ("e0.45:M1 - PS", "e0.45:M1", "PS"), ("e0.45:gb:M1 - PS", "e0.45:gb:M1", "PS"),
                                 ("G/e0.45:M1 - PS", G("e0.45:M1"), "PS"), ("G/e0.45:donly:M1 - PS", G("e0.45:donly:M1"), "PS")], specs2), "",
               "### E.3 Recall on top of the gated baseline (against G/PS), M1 mixture", "",
               spec_table(both, [("theta+delta", G("e0.45:M1"), G("PS")), ("theta only", G("e0.45:thonly:M1"), G("PS")),
                                 ("delta only", G("e0.45:donly:M1"), G("PS")), ("theta only - both", G("e0.45:thonly:M1"), G("e0.45:M1")),
                                 ("delta only - both", G("e0.45:donly:M1"), G("e0.45:M1")), ("e0.45:gb:M1 - G/PS", "e0.45:gb:M1", G("PS"))], specs2), "",
               "### E.4 Recall on top of the gated baseline (against G/PS), hard decision", "",
               spec_table(both, [("theta+delta", G("e0.45"), G("PS")), ("theta only", G("e0.45:thonly"), G("PS")),
                                 ("delta only", G("e0.45:donly"), G("PS")), ("theta only - both", G("e0.45:thonly"), G("e0.45")),
                                 ("delta only - both", G("e0.45:donly"), G("e0.45"))], specs2), ""]
        gh = [G("PS"), G("e0.45:M1"), G("e0.45:thonly:M1"), G("e0.45:donly:M1")]
        md += ["### E.5 One batch seen (n_det = 2), by x coverage, gated pass (levels of G/PS; heads against G/PS)", "",
               "theta error:", "", cov_by_head(cp, gh, "theta_err", "n_det=2", base=G("PS"), inside=True), "",
               "rmse_f:", "", cov_by_head(cp, gh, "rmse_f", "n_det=2", base=G("PS"), inside=True), "",
               "ls_joint:", "", cov_by_head(cp, gh, "ls_joint", "n_det=2", base=G("PS"), inside=True), "",
               "The ungated pass for comparison (levels of PS; e0.45:M1 against PS):", "",
               "rmse_f:", "", cov_by_head(cg, ["PS", "e0.45:M1", "e0.45:gb:M1"], "rmse_f", "n_det=2", inside=True), "",
               "ls_joint:", "", cov_by_head(cg, ["PS", "e0.45:M1", "e0.45:gb:M1"], "ls_joint", "n_det=2", inside=True), "",
               "### E.6 Baseline theta error by n_det and coverage, gated pass", "", cov_levels(cp, G("PS"), "theta_err", True), "",
               "### E.7 Baseline rmse_f by n_det and coverage, gated pass", "", cov_levels(cp, G("PS"), "rmse_f", True), "",
               "The ungated pass:", "", cov_levels(cg, "PS", "rmse_f", True), ""]
    (out / "followup_tables.md").write_text("\n".join(md), encoding="utf-8")
    print("->", out / "followup_tables.md")


if __name__ == "__main__":
    main()
