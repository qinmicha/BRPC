"""Tables for the recall heads on the repository's own environments (runner profile ``yx``).

    python -m calib.recall.summarize_yx --dir figs/recall/s02/yx

Per stream and method: mean of each metric over a subset of forecasts (all | chg: forecast of the first batch of a
true segment, n_true = 1 | first3: n_true 2-4 | det3: n_det 2-4, the first three forecasts after a restart of the
local learner | late: n_true >= 5).  Per seed the mean over the three tau sources (oracle, wCUSUM, BOCPD), then head
minus the restart baseline PS, mean and 95% t interval over the seeds.  No regime recurs in these streams.
"""
from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

METR = ["ls_joint", "rmse_f", "theta_err", "cov90", "recall_on", "pi_rec"]
HEADS = ["", ":M1", ":e0.45", ":e0.45:M1", ":nomatch:M1", ":e0.45:thonly:M1", ":e0.45:donly:M1"]


def _head(m: str) -> str:
    if m.startswith("PS-"):
        return "PS"
    if m.startswith("SR-"):
        return m.split("BRPC-F", 1)[1]
    return m


def load(d: Path) -> pd.DataFrame:
    out = []
    for f in sorted((d / "raw").glob("*.csv.gz")):
        if ".tmp." in f.name:
            continue
        df = pd.read_csv(f)
        df["theta_err"] = (df.theta_hat - df.theta_star).abs()
        df["head"] = [_head(m) for m in df.method]
        nt, nd = df.n_true, df.n_det
        masks = {"all": nt >= 0, "chg": (nt == 1) & (df.seg > 0), "first3": (nt >= 2) & (nt <= 4) & (df.seg > 0),
                 "det3": (nd >= 2) & (nd <= 4) & (df.t >= 4), "late": nt >= 5}
        env = str(df.env.iloc[0])
        cfg = f"L={int(df.L.iloc[0])}, mag={df.mag.iloc[0]:g}" if env == "sudden" else f"jump={df.jump.iloc[0]:g}"
        for name, mk in masks.items():
            x = df[mk]
            if x.empty:
                continue
            g = x.groupby("head")[[c for c in METR if c in x.columns]].mean().reset_index()
            g["subset"], g["env"], g["cfg"], g["seed"], g["ts"] = name, env, cfg, int(df.seed.iloc[0]), str(df.tau_source.iloc[0])
            if env == "sudden":
                g["L"], g["mag"] = int(df.L.iloc[0]), float(df.mag.iloc[0])
            out.append(g)
    return pd.concat(out, ignore_index=True)


def _md(df: pd.DataFrame) -> str:
    df = df.reset_index()
    rows = ["| " + " | ".join(str(c) for c in df.columns) + " |", "|" + "---|" * len(df.columns)]
    rows += ["| " + " | ".join(str(v) for v in r) + " |" for r in df.itertuples(index=False)]
    return chr(10).join(rows)


def ci(v) -> str:
    v = np.asarray(v, float)
    v = v[np.isfinite(v)]
    if len(v) < 2:
        return "n/a"
    h = stats.t.ppf(0.975, len(v) - 1) * v.std(ddof=1) / np.sqrt(len(v))
    return f"{v.mean():+.3f} [{v.mean() - h:+.3f}, {v.mean() + h:+.3f}]"


def table(a: pd.DataFrame, by, rows, metric: str, subset: str, heads=HEADS[1:], level=False) -> str:
    """Per seed: mean over tau sources (and over everything not in ``by``); head minus PS; t interval over seeds."""
    x = a[a.subset == subset]
    lines = ["| " + " | ".join(list(by) + (["PS (level)"] if level else []) + [h or "tuned" for h in heads]) + " |",
             "|" + "---|" * (len(by) + len(heads) + (1 if level else 0))]
    for key in rows:
        key = key if isinstance(key, tuple) else (key,)
        y = x
        for c, v in zip(by, key):
            y = y[y[c] == v]
        p = y.pivot_table(index="seed", columns="head", values=metric, aggfunc="mean")
        if "PS" not in p:
            continue
        cells = [f"{p['PS'].mean():.3f}"] if level else []
        cells += [ci(p[h] - p["PS"]) if h in p else "n/a" for h in heads]
        lines.append("| " + " | ".join([f"{v:g}" if isinstance(v, float) else str(v) for v in key] + cells) + " |")
    return "\n".join(lines)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--dir", required=True)
    a = ap.parse_args(argv)
    d = Path(a.dir)
    A = load(d)
    (d / "summary").mkdir(exist_ok=True)
    A.to_csv(d / "summary" / "agg_yx.csv", index=False)
    S, M = A[A.env == "sudden"], A[A.env == "mixed"]
    out = ["# Recall heads on the repository's own environments (profile yx, no gate)", "",
           "Head minus the restart baseline PS; mean and 95% t interval over 5 seeds of the per-seed mean over the three "
           "tau sources.  ls_joint: higher is better; rmse_f, theta_err: lower is better.  Heads: tuned = eps 1.5 hard "
           "decision, :M1 = its mixture, :e0.45 = strict threshold, :nomatch:M1 = history pool without matching, "
           ":thonly / :donly = borrow only theta / only delta.  Subsets: see the module docstring.", ""]
    n = 0
    def sec(title, body):
        nonlocal n
        n += 1
        out.extend([f"## {n}. {title}", "", body, ""])
    for env, X, by, rows in (("sudden", S, ["env"], ["sudden"]), ("mixed", M, ["env"], ["mixed"])):
        for sub in ("all", "chg", "first3", "det3", "late"):
            body = []
            for met in ("ls_joint", "rmse_f", "theta_err", "cov90"):
                body.append(f"**{met}**\n\n" + table(X, by, rows, met, sub, level=True))
            sec(f"{env}, all settings pooled, subset {sub}", "\n\n".join(body))
    mags, Ls = sorted(S.mag.dropna().unique()), sorted(S.L.dropna().unique())
    for met, sub in (("ls_joint", "all"), ("rmse_f", "all"), ("rmse_f", "first3"), ("theta_err", "all")):
        sec(f"sudden by jump size, {met}, subset {sub}", table(S, ["mag"], mags, met, sub, level=True))
        sec(f"sudden by segment length, {met}, subset {sub}", table(S, ["L"], Ls, met, sub, level=True))
    for met, sub in (("ls_joint", "all"), ("rmse_f", "all"), ("rmse_f", "first3")):
        sec(f"sudden by tau source, {met}, subset {sub}", table(S, ["ts"], ["oracle", "wcusum", "bocpd"], met, sub, level=True))
        sec(f"mixed by tau source, {met}, subset {sub}", table(M, ["ts"], ["oracle", "wcusum", "bocpd"], met, sub, level=True))
        sec(f"mixed by jump scale, {met}, subset {sub}", table(M, ["cfg"], sorted(M.cfg.unique()), met, sub, level=True))
    # how often the heads borrow at all (share of forecasts with recall on; mixture weight of the recalled expert)
    r = A[(A.subset == "first3")].groupby(["env", "head"])[["recall_on", "pi_rec"]].mean().round(3)
    sec("Share of forecasts with recall on (subset first3) and mean mixture weight", _md(r))
    rm = S[S.subset == "first3"].groupby(["mag", "head"]).recall_on.mean().unstack().round(2)
    sec("sudden: share of forecasts with recall on by jump size (subset first3)", _md(rm))
    p = d / "summary" / "yx_tables.md"
    p.write_text("\n".join(out), encoding="utf-8")
    print("->", p)


if __name__ == "__main__":
    main()
