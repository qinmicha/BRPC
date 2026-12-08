"""Summaries for the recall experiments: per-seed means and paired 95% t-intervals.

Forecast subsets (column ``n_true`` = position of the forecast batch in its true segment;
the forecast of batch n_true=1 is issued before the boundary is known to any learner):
  all        every forecast (t >= 1)
  revisit    forecasts in segments whose true regime was visited before
  first      forecasts in first visits
  firstk     n_true in 2..k+1, k = min(8, segment length - 1): the first k forecasts made after
             the new segment's first batch was assimilated
  confusable forecasts in segments whose true regime has a confusable partner
"""
from __future__ import annotations

import glob
from pathlib import Path
from typing import Iterable, List, Optional

import numpy as np
import pandas as pd
from scipy.stats import t as tdist

METRICS = ["ls_joint", "ls_point", "crps", "rmse_f", "theta_err"]


def load(dirpath: str, sub: str = "raw") -> pd.DataFrame:
    files = sorted(glob.glob(str(Path(dirpath) / sub / "*.csv.gz")))
    if not files:
        return pd.DataFrame()
    df = pd.concat([pd.read_csv(f) for f in files], ignore_index=True)
    if sub == "raw":
        df["theta_err"] = (df["theta_hat"] - df["theta_star"]).abs()
        k = np.minimum(8, df["seg_len"] - 1)
        df["firstk"] = (df["n_true"] >= 2) & (df["n_true"] <= k + 1)
    return df


def subset(df: pd.DataFrame, name: str) -> pd.DataFrame:
    if name == "all":
        return df
    if name == "revisit":
        return df[df.revisit == 1]
    if name == "first":
        return df[df.revisit == 0]
    if name == "firstk":
        return df[df.firstk]
    if name == "firstk_revisit":
        return df[df.firstk & (df.revisit == 1)]
    if name == "confusable":
        return df[df.confusable == 1]
    if name == "structured":
        return df[df.pred_type == "structured"]
    if name == "uniform":
        return df[df.pred_type == "uniform"]
    raise ValueError(name)


def ci95(v) -> tuple:
    v = np.asarray(v, float)
    v = v[np.isfinite(v)]
    if len(v) < 2:
        return (float(v.mean()) if len(v) else np.nan, np.nan, np.nan, len(v))
    m = v.mean()
    h = tdist.ppf(0.975, len(v) - 1) * v.std(ddof=1) / np.sqrt(len(v))
    return float(m), float(m - h), float(m + h), len(v)


def per_seed(df: pd.DataFrame, metric: str, by: List[str]) -> pd.DataFrame:
    return df.groupby(by + ["method", "seed"])[metric].mean().reset_index()


def paired(df: pd.DataFrame, metric: str, a: str, b: str, by: List[str] = ("phase",), sub: str = "all") -> pd.DataFrame:
    """mean over seeds of [metric(a) - metric(b)] with 95% t-CI, per group in ``by``."""
    by = list(by)
    d = subset(df, sub)
    d = d[d.method.isin([a, b])]
    ps = per_seed(d, metric, by)
    w = ps.pivot_table(index=by + ["seed"], columns="method", values=metric).dropna()
    out = []
    if a not in w or b not in w:
        return pd.DataFrame()
    for key, g in w.groupby(level=by):
        diff = g[a] - g[b]
        m, lo, hi, n = ci95(diff)
        key = key if isinstance(key, tuple) else (key,)
        out.append(dict(zip(by, key), metric=metric, subset=sub, A=a, B=b, diff=m, lo=lo, hi=hi, n_seeds=n,
                        A_mean=float(g[a].mean()), B_mean=float(g[b].mean())))
    return pd.DataFrame(out)


def fmt(r) -> str:
    return f"{r['diff']:+.4f} [{r['lo']:+.4f}, {r['hi']:+.4f}] (n={r['n_seeds']})"
