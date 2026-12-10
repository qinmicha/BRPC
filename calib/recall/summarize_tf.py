"""Official fused-theta tables (runner profiles ``p2tfS``, ``p2tfH``, ``yxc``).

    python -m calib.recall.summarize_tf --S figs/recall/s02/tf_S --H figs/recall/s02/tf_H --Hplain figs/recall/s02/step2b --yxc figs/recall/s02/yxc --out figs/recall/s02/tf_summary

Cells: full = design S (every batch of size 20 on [0, 1]); mixed+gate = design H with the gated local learner (the
ungated baseline of the same streams is read from ``--Hplain``); cyclic sudden = the repository's sudden environment
with its four regimes recurring (``--yxc``).  Heads at the strict threshold: PS restart baseline of the cell;
both = theta and delta pooled + particle-filter step (the method before); tfflat = fused-theta estimator with a flat
prior (no theta from history); tf = fused theta (the method).  ``:M1`` = mixture with the local learner.
Every row of a raw file belongs to one learner state: the row of batch t is written by the state after batch t - 1 and
holds that state's forecast of batch t.  theta_err = |E[theta | batches up to s] - theta*_s|, the filtered estimate
after batch s against the truth of the same batch; it is the value of the state after batch s, so it stands in the row
of batch s + 1.  theta_err_fc = |theta used for the forecast of batch t - theta*_t|.  The estimates after batch 0 and
after the last batch of a stream are not scored (batch 0 has no row, so theta*_0 is not in the file; the state after
the last batch writes no row).
Subsets, by the batch of the row: all | rev (true revisits) | rev3 (revisits, n_true 2-4: the states after 1 to 3
batches of a revisit segment, with their filtered estimate and their forecast of the next batch) | revdet3 (revisits,
n_det 2-4).  Per seed the mean over its streams (phase mode x tau source, or settings x tau source), mean and 95% t
interval over the seeds; "(n=K)" after an interval: only K of the seeds have a value.
"""
from __future__ import annotations

import argparse
import json
import re
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from typing import Optional

import numpy as np
import pandas as pd
from scipy import stats

HEADS = {"PS": "PS", ":e0.45": "both", ":e0.45:tf": "tf", ":e0.45:tfflat": "tfflat",
         ":e0.45:M1": "both:M1", ":e0.45:tf:M1": "tf:M1", ":e0.45:tfflat:M1": "tfflat:M1",
         ":e0.45:tfp": "tfp", ":e0.45:tfflatp": "tfflatp", ":e0.45:tfp:M1": "tfp:M1", ":e0.45:tfflatp:M1": "tfflatp:M1"}
METR = ["theta_err", "theta_err_fc", "rmse_f", "ls_joint", "cov90"]
SUBS = ["all", "rev", "rev3", "revdet3"]
PAIRS = [("tf - PS", "tf", "PS"), ("tf - tfflat (history, same estimator)", "tf", "tfflat"), ("tf - both (method before)", "tf", "both"),
         ("tfflat - PS (estimator alone)", "tfflat", "PS"), ("both - PS", "both", "PS"),
         ("tf:M1 - PS", "tf:M1", "PS"), ("tf:M1 - tfflat:M1", "tf:M1", "tfflat:M1"), ("tf:M1 - both:M1", "tf:M1", "both:M1"), ("both:M1 - PS", "both:M1", "PS")]


ALPHA_M1 = 0.2          # fixed share of the M1 mixture in the fused-theta profiles; used when a raw file has no meta file


def m1_filt_weight(g: pd.DataFrame, alpha: float) -> np.ndarray:
    """Filtered weight of the recalled learner in the rows (sorted by t) of one ":M1" head, from the forecast weight
    pi_rec; nan where recall is off.  The M1 mixture of the driver starts between two restarts of the local learner
    (rows with the same t - n_det + 1) with one pair of weights, both filtered and forecast: pi_rec of the first row
    with recall on.  Every later forecast has pi_rec = (1 - alpha) filtered + alpha / 2 (fixed share)."""
    on = (g.recall_on == 1).to_numpy()
    pr = g.pi_rec.to_numpy(float)
    pf = np.where(on, (pr - alpha / 2.0) / (1.0 - alpha), np.nan)
    first = on & ~pd.Series(np.where(on, (g.t - g.n_det).to_numpy(float), np.nan)).duplicated().to_numpy()
    pf[first] = pr[first]
    return pf


def m1_rebuild(df: pd.DataFrame, filt: pd.Series, alphas: dict) -> pd.Series:
    """``filt`` (the filtered estimate of every row of ``df``, sorted by method and t) with the rows of the ":M1" heads
    rebuilt, for a file without the column pi_rec_filt (written before commit d3d7253).  Such a file holds, in an M1
    row with recall on, the mixture of the two parts under the forecast weights.  Rebuilt value: pf f(hard head) +
    (1 - pf) f(local) with pf = m1_filt_weight (alpha of the head from ``alphas``, else ALPHA_M1) and f = ``filt`` in
    the row of the same batch; hard head = the method without ":M1" (it owns the recalled learner), local = the
    baseline.  A row with recall off holds the local value and is kept.  A head for which the file lacks a part of
    this (the columns pi_rec, recall_on, n_det, local; a row of the hard head or of the baseline) gets no value."""
    filt = filt.astype(float).copy()
    G = dict(tuple(df.groupby("method", sort=False)))
    by = {m: pd.Series(filt[g.index].to_numpy(), index=g.t.to_numpy()) for m, g in G.items()}
    for m, g in G.items():
        if not m.endswith(":M1"):
            continue
        v = np.full(len(g), np.nan)
        hard, loc = by.get(m[:-len(":M1")]), by.get(str(g.local.iloc[0])) if "local" in g.columns else None
        if hard is not None and loc is not None and {"pi_rec", "recall_on", "n_det"} <= set(g.columns) and hard.index.is_unique and loc.index.is_unique:
            pf = m1_filt_weight(g, float(alphas.get(m, ALPHA_M1)))
            v = np.where(np.isnan(pf), filt[g.index].to_numpy(), pf * hard.reindex(g.t).to_numpy() + (1.0 - pf) * loc.reindex(g.t).to_numpy())
            if np.isnan(v).any():
                v[:] = np.nan
        filt[g.index] = v
    return filt


def _alphas(f) -> dict:
    """Head name -> alpha, from the meta file of the job that wrote raw file ``f`` (meta/<job key>.json next to raw/);
    empty when it cannot be read."""
    try:
        p = Path(f)
        return {h["name"]: h["alpha"] for h in json.loads((p.parent.parent / "meta" / (p.name[:-len(".csv.gz")] + ".json")).read_text())["heads"]}
    except Exception:
        return {}


def rows(f) -> pd.DataFrame:
    """The rows of raw file ``f``, sorted by method and t, with theta_err, theta_err_fc and ``head`` (the method name
    without the local learner: a key of HEADS for the heads of the tables)."""
    df = pd.read_csv(f, usecols=lambda c: c in {"method", "local", "seed", "tau_source", "revisit", "n_true", "n_det", "theta_hat", "theta_star",
                                                 "rmse_f", "ls_joint", "cov90", "recall_on", "L", "mag", "phase", "t", "theta_filt",
                                                 "pi_rec", "pi_rec_filt"})
    # theta_err: filtered estimate against the same batch, |E[theta | batches up to s] - theta*_s|, stored with the
    # state that holds it.  The row of batch t is written by the state after batch t - 1 (it makes the forecast of
    # batch t), so theta_err of the row = |theta_filt of the row - theta_star of the previous row| (s = t - 1).
    # theta_filt differs from theta_hat in two kinds of rows with recall on: a head that forecasts with the
    # propagated posterior (HeadSpec.tf_fc = "pred"), and an M1 head, whose theta_hat mixes the two parts with the
    # forecast weights (after the fixed share) and whose theta_filt mixes their filtered estimates with the filtered
    # weights (before it).  Every metric of a row then refers to the same state, and a subset of rows is a set of
    # states: rev3 = the states after 1 to 3 batches of a revisit segment (their filtered estimate and their forecast
    # of the next batch).
    # No value: the first row of a stream (the estimate after batch 0: batch 0 has no row, so theta*_0 is not in the
    # file) and a row whose previous row is not batch t - 1; the estimate after the last batch has no row.  On
    # subset "all" these are the same (estimate, truth) pairs as with the value kept in the row of batch s.
    # theta_err_fc: the forecast-time value |theta_hat - theta*| of the same row (the definition of theta_err in the
    # tables before 2026-12-09).
    df = df.sort_values(["method", "t"], kind="stable").reset_index(drop=True)
    filt = df["theta_filt"] if "theta_filt" in df.columns else df["theta_hat"]
    if "pi_rec_filt" not in df.columns:
        # files written before the M1 rows held the mixture under the filtered weights (with or without the column
        # theta_filt): rebuilt from the forecast weights and the rows of the two parts
        filt = m1_rebuild(df, filt, _alphas(f))
    prev = df["theta_star"].groupby(df["method"]).shift(1)
    ok = df["t"].groupby(df["method"]).shift(1) == df["t"] - 1
    df["theta_err"] = (filt - prev.where(ok)).abs()
    if "theta_filt" not in df.columns:
        # files written before the column existed: theta_hat is the filtered estimate of the baseline and of a
        # hard-decision head that forecasts with its posterior; the M1 heads are rebuilt above.  The heads that
        # forecast with the propagated posterior (the ":tfp" / ":tfflatp" heads of figs/recall/s02/v2 and their M1
        # heads; every later run with tf_fc = "pred" writes theta_filt) have no filtered estimate in the file: no value.
        df.loc[df.method.str.contains(":tfp|:tfflatp", regex=True), "theta_err"] = np.nan
    df["theta_err_fc"] = (df.theta_hat - df.theta_star).abs()
    df["head"] = [("PS" if m.startswith("PS-") else m.split("BRPC-F", 1)[1]).replace("-Gate", "") for m in df.method]
    return df


def one(arg) -> pd.DataFrame:
    f, tag = arg
    df = rows(f)
    df = df[df["head"].isin(HEADS)]
    nt, nd, rev = df.n_true, df.n_det, df.revisit == 1
    out = []
    for name, mk in {"all": nt >= 0, "rev": rev, "rev3": rev & (nt >= 2) & (nt <= 4), "revdet3": rev & (nd >= 2) & (nd <= 4)}.items():
        g = df[mk].groupby("head")[METR + ["recall_on"]].mean().reset_index()
        g["subset"], g["src"], g["seed"], g["ts"] = name, tag, int(df.seed.iloc[0]), str(df.tau_source.iloc[0])
        g["stream"] = f"{df.phase.iloc[0]}" if "phase" in df.columns else ""
        g["mag"] = float(df.mag.iloc[0]) if "mag" in df.columns else np.nan
        g["L"] = float(df.L.iloc[0]) if "L" in df.columns else np.nan
        out.append(g)
    a = pd.concat(out, ignore_index=True)
    a["head"] = a["head"].map(HEADS)
    return a


def load(d: str, tag: str, workers: int, pattern: str = "*.csv.gz", allow_incomplete: bool = False, notes: Optional[list] = None) -> pd.DataFrame:
    """Per-stream aggregates of the raw files of folder ``d`` that match ``pattern``.  A table must not be made from a
    part of a run unnoticed: no raw file -> exit; default pattern and a manifest with its job list (profile.json,
    ``job_keys``) -> every job must have its raw file; otherwise (a pattern, or no job list) every seed must have the
    same number of streams.  ``allow_incomplete``: the last two print a line starting with WARNING instead of
    exiting.  Nothing is dropped then: every file that is there is used, the seeds with fewer streams than the others
    are named, and the text is appended to the list ``notes``, which the caller writes at the top of its tables
    (incomplete_line)."""
    raw = Path(d) / "raw"
    fs = [(str(f), tag) for f in sorted(raw.glob(pattern)) if ".tmp." not in f.name]
    if not fs:
        raise SystemExit(f"{d}: no raw file matches raw/{pattern}")

    def incomplete(msg: str) -> None:
        if not allow_incomplete:
            raise SystemExit(f"{d}: {msg}.  Stopped; --allow_incomplete makes the tables from the files that are there.")
        print(f"WARNING {d}: {msg}", flush=True)
        if notes is not None:
            notes.append(f"{tag} ({d}): {msg}")
    keys = None
    if pattern == "*.csv.gz" and (Path(d) / "profile.json").exists():
        try:
            keys = json.loads((Path(d) / "profile.json").read_text()).get("job_keys")
        except Exception:
            keys = None
    miss = [k for k in keys if not (raw / f"{k}.csv.gz").exists()] if keys else []       # the runner writes raw/<job key>.csv.gz
    msg = f"{len(miss)} of the {len(keys)} jobs of profile.json have no raw file, e.g. {', '.join(miss[:3])}" if miss else ""
    if miss and not allow_incomplete:
        incomplete(msg)                                  # stops before the files are read
    with ProcessPoolExecutor(workers) as ex:
        parts = list(ex.map(one, fs))
    n = pd.Series([int(p.seed.iloc[0]) for p in parts]).value_counts().sort_index()      # streams per seed
    few = {int(s): int(c) for s, c in n[n < n.max()].items()}
    # the seeds of the missing jobs, also those without any file (the runner's job keys start with s<seed>_)
    few.update({int(x.group(1)): int(n.get(int(x.group(1)), 0)) for x in (re.match(r"s(\d+)_", k) for k in miss) if x})
    fewer = ", ".join(f"seed {s}: {c}" for s, c in sorted(few.items())[:5]) + (", ..." if len(few) > 5 else "")
    if miss:
        incomplete(msg + (f"; seeds with fewer streams than the others (most: {int(n.max())}): {fewer}" if few else ""))
    elif not keys and few:
        incomplete(f"the seeds have different numbers of streams in raw/{pattern} (most: {int(n.max())}; fewer: {fewer})")
    return pd.concat(parts, ignore_index=True)


def incomplete_line(notes: list) -> list:
    """The line (or nothing) that a table made with allow_incomplete carries below its header: the folders that are
    incomplete with their counts, as load recorded them in ``notes``."""
    return ["INCOMPLETE, made with --allow_incomplete from the files that are there (nothing dropped): " + "; ".join(notes)] if notes else []


def _bound(x: float, signed: bool) -> str:
    """An interval bound with 3 decimals; a bound that is not zero but would print as zero gets 4, then 5 decimals,
    so that its side of zero can be read."""
    for nd in (3, 4, 5):
        s = f"{x:{'+' if signed else ''}.{nd}f}"
        if x == 0 or float(s) != 0:
            break
    return s


def ci(v, signed=True) -> str:
    v = np.asarray(v, float)
    n_all = len(v)
    v = v[np.isfinite(v)]
    if len(v) < 2:
        return "n/a"
    h = stats.t.ppf(0.975, len(v) - 1) * v.std(ddof=1) / np.sqrt(len(v))
    f = "+.3f" if signed else ".3f"
    # (n=K): some seeds have no value (for example a head without rows in the subset); K seeds are used
    return f"{v.mean():{f}} [{_bound(v.mean() - h, signed)}, {_bound(v.mean() + h, signed)}]" + (f" (n={len(v)})" if len(v) < n_all else "")


def code_version(d: str) -> str:
    """The code that wrote folder ``d``, from the git state of every launch in its manifest (profile.json): the short
    commit, "+ uncommitted changes" when the tree was not clean, "several: ..." when the launches differ, "unknown"
    when nothing is recorded."""
    try:
        launches = json.loads((Path(d) / "profile.json").read_text()).get("launches") or []
    except Exception:
        launches = []
    seen = []
    for la in launches:
        g = la.get("git") or {}
        s = str(g["commit"])[:7] + (" + uncommitted changes" if g.get("uncommitted_changes") else "") if g.get("commit") else "unknown"
        if s not in seen:
            seen.append(s)
    if not [s for s in seen if s != "unknown"]:
        return "unknown"
    return seen[0] if len(seen) == 1 else "several: " + ", ".join(seen)


def ser(X, head, met, sub):
    x = X[(X["head"] == head) & (X.subset == sub)]
    return x.groupby("seed")[met].mean().sort_index()


def block(out, title, X, extra_pairs=(), Xplain=None):
    """Levels and paired differences of one cell (columns = subsets)."""
    n = X.seed.nunique()
    out.extend([f"# {title} ({n} seeds)", ""])
    heads = ["PS", "both", "tfflat", "tf", "both:M1", "tfflat:M1", "tf:M1"]
    for met in METR:
        out.extend([f"## {met}, levels", "", "| head | " + " | ".join(SUBS) + " |", "|---|" + "---|" * len(SUBS)])
        if Xplain is not None:
            out.append("| PS, no gate | " + " | ".join(ci(ser(Xplain, "PS", met, s), False) for s in SUBS) + " |")
        for h in heads:
            out.append(f"| {h} | " + " | ".join(ci(ser(X, h, met, s), False) for s in SUBS) + " |")
        out.append("")
        out.extend([f"## {met}, paired differences", "", "| difference | " + " | ".join(SUBS) + " |", "|---|" + "---|" * len(SUBS)])
        for label, a, b in PAIRS:
            out.append(f"| {label} | " + " | ".join(ci(ser(X, a, met, s) - ser(X, b, met, s)) for s in SUBS) + " |")
        if Xplain is not None:
            for label, a in (("PS (gated) - PS, no gate", "PS"), ("tf - PS, no gate", "tf"), ("tf:M1 - PS, no gate", "tf:M1")):
                out.append(f"| {label} | " + " | ".join(ci(ser(X, a, met, s) - ser(Xplain, "PS", met, s)) for s in SUBS) + " |")
        out.append("")
    out.extend(["## theta_err, paired differences by tau source, subset rev3", "", "| difference | oracle | wcusum | bocpd |", "|---|---|---|---|"])
    for label, a, b in PAIRS:
        out.append(f"| {label} | " + " | ".join(ci(ser(X[X.ts == t], a, "theta_err", "rev3") - ser(X[X.ts == t], b, "theta_err", "rev3")) for t in ("oracle", "wcusum", "bocpd")) + " |")
    out.extend(["", "## theta_err, paired differences by tau source, subset all", "", "| difference | oracle | wcusum | bocpd |", "|---|---|---|---|"])
    for label, a, b in PAIRS:
        out.append(f"| {label} | " + " | ".join(ci(ser(X[X.ts == t], a, "theta_err", "all") - ser(X[X.ts == t], b, "theta_err", "all")) for t in ("oracle", "wcusum", "bocpd")) + " |")
    out.extend(["", f"Share of revisit forecasts with recall on: {ser(X, 'tf', 'recall_on', 'rev').mean():.2f}.", ""])


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--S"); ap.add_argument("--H"); ap.add_argument("--Hplain"); ap.add_argument("--yxc")
    ap.add_argument("--out", required=True)
    ap.add_argument("--workers", type=int, default=8)
    ap.add_argument("--allow_incomplete", action="store_true", help="make the tables although raw files are missing (see load)")
    a = ap.parse_args(argv)
    notes, dirs = [], {}                # incomplete folders (load); folder of every cell that is read
    kw = dict(allow_incomplete=a.allow_incomplete, notes=notes)
    od = Path(a.out)
    od.mkdir(parents=True, exist_ok=True)
    out = ["Fused theta, official runs.  " + __doc__.split("Cells:", 1)[1].strip().replace("\n", " "), ""]
    frames = []
    if a.S:
        S = load(a.S, "S", a.workers, **kw); frames.append(S); dirs["S"] = a.S
        block(out, "Full coverage, batch size 20 (design S)", S)
    if a.H:
        H = load(a.H, "H+gate", a.workers, **kw); frames.append(H); dirs["H+gate"] = a.H
        P = None
        if a.Hplain:
            P = load(a.Hplain, "H", a.workers, "*_H_sig0.2_*BRPC-F.csv.gz", **kw)
            P = P[P.seed.isin(H.seed.unique())]; frames.append(P); dirs["H"] = a.Hplain
        block(out, "Mixed coverage with the gate (design H, gated learners)", H, Xplain=P)
    if a.yxc:
        Y = load(a.yxc, "yxc", a.workers, **kw); frames.append(Y); dirs["yxc"] = a.yxc
        block(out, "Cyclic sudden environment, all settings pooled", Y)
        for mag in sorted(Y.mag.dropna().unique()):
            X = Y[Y.mag == mag]
            out.extend([f"## cyclic sudden, a2 jump {mag:g}: theta_err", "", "| | " + " | ".join(SUBS) + " |", "|---|" + "---|" * len(SUBS)])
            out.append("| PS (level) | " + " | ".join(ci(ser(X, "PS", "theta_err", s), False) for s in SUBS) + " |")
            for label, p, q in PAIRS[:5]:
                out.append(f"| {label} | " + " | ".join(ci(ser(X, p, "theta_err", s) - ser(X, q, "theta_err", s)) for s in SUBS) + " |")
            out.append("")
    out[1:1] = ["Code version per cell (profile.json): " + ", ".join(f"{t}: {code_version(p)}" for t, p in dirs.items()), *incomplete_line(notes)]
    pd.concat(frames, ignore_index=True).to_csv(od / "agg_tf.csv", index=False)
    (od / "tf_tables.md").write_text("\n".join(out), encoding="utf-8")
    print("->", od / "tf_tables.md")


if __name__ == "__main__":
    main()
