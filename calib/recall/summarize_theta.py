"""Theta pilot (runner profile ``p2t``): does the recalled theta lower the theta error?

    python -m calib.recall.summarize_theta --dir figs/recall/s02/theta

Cells: full coverage with batch size 20 (S20) and 6 (S6), mixed coverage without (H) and with the gate (H+gate).
Heads (strict threshold): both = theta and delta pooled, particle-filter step (the method so far); donly = delta
borrowed, theta of the local particle filter; tf = fused theta with history (HeadSpec.th_fuse="hist"); tfflat = the
same estimator with a flat prior (no theta from history).  tf, tfflat and donly borrow the discrepancy identically.
Subsets of forecasts: rev = true revisits; rev3 = revisits, n_true 2-4; revdet3 = revisits, n_det 2-4 (first three
forecasts after a restart of the local learner); all.  Per seed the mean of the six streams (phase mode x tau source),
mean and 95% t interval over the seeds.
"""
from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

CELLS = ["S20", "S6", "H", "H+gate"]
HEADS = {"PS": "PS", ":e0.45": "both", ":e0.45:donly": "donly", ":e0.45:tf": "tf", ":e0.45:tfflat": "tfflat",
         ":e0.45:M1": "both:M1", ":e0.45:donly:M1": "donly:M1", ":e0.45:tf:M1": "tf:M1", ":e0.45:tfflat:M1": "tfflat:M1"}
METR = ["theta_err", "rmse_f", "ls_joint", "cov90"]
SUBS = ["rev", "rev3", "revdet3", "all"]


def load(d: Path) -> pd.DataFrame:
    out = []
    for f in sorted((d / "raw").glob("*.csv.gz")):
        if ".tmp." in f.name:
            continue
        df = pd.read_csv(f)
        df["theta_err"] = (df.theta_hat - df.theta_star).abs()
        gate = str(df.local.iloc[0]).endswith("-Gate")
        des = str(df.design.iloc[0])
        cell = ("S%d" % (int(df.sbs.iloc[0]) if "sbs" in df.columns else 20)) if des == "S" else ("H+gate" if gate else "H")
        df["head"] = [("PS" if m.startswith("PS-") else m.split("BRPC-F", 1)[1]).replace("-Gate", "") for m in df.method]
        df = df[df["head"].isin(HEADS)]
        nt, nd, rev = df.n_true, df.n_det, df.revisit == 1
        for name, mk in {"all": nt >= 0, "rev": rev, "rev3": rev & (nt >= 2) & (nt <= 4), "revdet3": rev & (nd >= 2) & (nd <= 4)}.items():
            g = df[mk].groupby("head")[METR + ["recall_on"]].mean().reset_index()
            g["subset"], g["cell"], g["seed"], g["ts"] = name, cell, int(df.seed.iloc[0]), str(df.tau_source.iloc[0])
            out.append(g)
    a = pd.concat(out, ignore_index=True)
    a["head"] = a["head"].map(HEADS)
    return a


def ci(v, signed=True) -> str:
    v = np.asarray(v, float)
    h = stats.t.ppf(0.975, len(v) - 1) * v.std(ddof=1) / np.sqrt(len(v))
    f = "+.3f" if signed else ".3f"
    return f"{v.mean():{f}} [{v.mean() - h:{f}}, {v.mean() + h:{f}}]"


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--dir", required=True)
    a = ap.parse_args(argv)
    d = Path(a.dir)
    A = load(d)
    (d / "summary").mkdir(exist_ok=True)
    A.to_csv(d / "summary" / "agg_theta.csv", index=False)

    def ser(X, cell, head, met, sub):
        x = X[(X.cell == cell) & (X["head"] == head) & (X.subset == sub)]
        return x.groupby("seed")[met].mean().sort_index()

    out = ["# Theta pilot (profile p2t, 5 seeds)", "", __doc__.split("Cells:", 1)[1].strip().replace("\n", " "), ""]

    def tab(title, cols, fn, rows):
        out.extend([f"## {title}", "", "| | " + " | ".join(cols) + " |", "|---|" + "---|" * len(cols)])
        for label, key in rows:
            out.append(f"| {label} | " + " | ".join(fn(c, key) for c in cols) + " |")
        out.append("")

    hard = ["PS", "both", "donly", "tfflat", "tf"]
    soft = ["PS", "both:M1", "donly:M1", "tfflat:M1", "tf:M1"]
    for sub in SUBS:
        tab(f"theta error, levels, subset {sub}, hard decision", CELLS, lambda c, h: ci(ser(A, c, h, "theta_err", sub), False), [(h, h) for h in hard])
        tab(f"theta error, levels, subset {sub}, M1 mixture", CELLS, lambda c, h: ci(ser(A, c, h, "theta_err", sub), False), [(h, h) for h in soft])
    pairs = [("tf - PS", "tf", "PS"), ("tf - tfflat (history, same estimator)", "tf", "tfflat"), ("tf - both (method so far)", "tf", "both"),
             ("tfflat - PS (estimator alone)", "tfflat", "PS"), ("both - PS", "both", "PS"),
             ("tf:M1 - PS", "tf:M1", "PS"), ("tf:M1 - tfflat:M1", "tf:M1", "tfflat:M1"), ("tf:M1 - both:M1", "tf:M1", "both:M1"), ("both:M1 - PS", "both:M1", "PS")]
    for met in METR[:3]:
        for sub in SUBS:
            tab(f"{met}, paired differences, subset {sub}", CELLS,
                lambda c, k: ci(ser(A, c, k[0], met, sub) - ser(A, c, k[1], met, sub)), [(p[0], p[1:]) for p in pairs])
    for ts in ("oracle", "wcusum", "bocpd"):
        X = A[A.ts == ts]
        tab(f"theta error, paired differences, subset rev3, tau source {ts}", CELLS,
            lambda c, k: ci(ser(X, c, k[0], "theta_err", "rev3") - ser(X, c, k[1], "theta_err", "rev3")), [(p[0], p[1:]) for p in pairs])
    tab("share of revisit forecasts with recall on", CELLS, lambda c, h: f"{ser(A, c, h, 'recall_on', 'rev').mean():.2f}", [(h, h) for h in ("both", "tf")])
    p = d / "summary" / "theta_tables.md"
    p.write_text("\n".join(out), encoding="utf-8")
    print("->", p)


if __name__ == "__main__":
    main()
