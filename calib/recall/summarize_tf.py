"""Official fused-theta tables (runner profiles ``p2tfS``, ``p2tfH``, ``yxc``).

    python -m calib.recall.summarize_tf --S figs/recall/s02/tf_S --H figs/recall/s02/tf_H --Hplain figs/recall/s02/step2b --yxc figs/recall/s02/yxc --out figs/recall/s02/tf_summary

Cells: full = design S (every batch of size 20 on [0, 1]); mixed+gate = design H with the gated local learner (the
ungated baseline of the same streams is read from ``--Hplain``); cyclic sudden = the repository's sudden environment
with its four regimes recurring (``--yxc``).  Heads at the strict threshold: PS restart baseline of the cell;
both = theta and delta pooled + particle-filter step (the method before); tfflat = fused-theta estimator with a flat
prior (no theta from history); tf = fused theta (the method).  ``:M1`` = mixture with the local learner.
Subsets: all | rev (true revisits) | rev3 (revisits, n_true 2-4) | revdet3 (revisits, n_det 2-4).  Per seed the mean
over its streams (phase mode x tau source, or settings x tau source), mean and 95% t interval over the seeds.
"""
from __future__ import annotations

import argparse
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

HEADS = {"PS": "PS", ":e0.45": "both", ":e0.45:tf": "tf", ":e0.45:tfflat": "tfflat",
         ":e0.45:M1": "both:M1", ":e0.45:tf:M1": "tf:M1", ":e0.45:tfflat:M1": "tfflat:M1",
         ":e0.45:tfp": "tfp", ":e0.45:tfflatp": "tfflatp", ":e0.45:tfp:M1": "tfp:M1", ":e0.45:tfflatp:M1": "tfflatp:M1"}
METR = ["theta_err", "rmse_f", "ls_joint", "cov90"]
SUBS = ["all", "rev", "rev3", "revdet3"]
PAIRS = [("tf - PS", "tf", "PS"), ("tf - tfflat (history, same estimator)", "tf", "tfflat"), ("tf - both (method before)", "tf", "both"),
         ("tfflat - PS (estimator alone)", "tfflat", "PS"), ("both - PS", "both", "PS"),
         ("tf:M1 - PS", "tf:M1", "PS"), ("tf:M1 - tfflat:M1", "tf:M1", "tfflat:M1"), ("tf:M1 - both:M1", "tf:M1", "both:M1"), ("both:M1 - PS", "both:M1", "PS")]


def one(arg) -> pd.DataFrame:
    f, tag = arg
    df = pd.read_csv(f, usecols=lambda c: c in {"method", "local", "seed", "tau_source", "revisit", "n_true", "n_det", "theta_hat", "theta_star",
                                                 "rmse_f", "ls_joint", "cov90", "recall_on", "L", "mag", "phase"})
    df["theta_err"] = (df.theta_hat - df.theta_star).abs()
    df["head"] = [("PS" if m.startswith("PS-") else m.split("BRPC-F", 1)[1]).replace("-Gate", "") for m in df.method]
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


def load(d: str, tag: str, workers: int, pattern: str = "*.csv.gz") -> pd.DataFrame:
    fs = [(str(f), tag) for f in sorted((Path(d) / "raw").glob(pattern)) if ".tmp." not in f.name]
    with ProcessPoolExecutor(workers) as ex:
        return pd.concat(list(ex.map(one, fs)), ignore_index=True)


def ci(v, signed=True) -> str:
    v = np.asarray(v, float)
    v = v[np.isfinite(v)]
    if len(v) < 2:
        return "n/a"
    h = stats.t.ppf(0.975, len(v) - 1) * v.std(ddof=1) / np.sqrt(len(v))
    f = "+.3f" if signed else ".3f"
    return f"{v.mean():{f}} [{v.mean() - h:{f}}, {v.mean() + h:{f}}]"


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
    a = ap.parse_args(argv)
    od = Path(a.out)
    od.mkdir(parents=True, exist_ok=True)
    out = ["Fused theta, official runs.  " + __doc__.split("Cells:", 1)[1].strip().replace("\n", " "), ""]
    frames = []
    if a.S:
        S = load(a.S, "S", a.workers); frames.append(S)
        block(out, "Full coverage, batch size 20 (design S)", S)
    if a.H:
        H = load(a.H, "H+gate", a.workers); frames.append(H)
        P = None
        if a.Hplain:
            P = load(a.Hplain, "H", a.workers, "*_H_sig0.2_*BRPC-F.csv.gz")
            P = P[P.seed.isin(H.seed.unique())]; frames.append(P)
        block(out, "Mixed coverage with the gate (design H, gated learners)", H, Xplain=P)
    if a.yxc:
        Y = load(a.yxc, "yxc", a.workers); frames.append(Y)
        block(out, "Cyclic sudden environment, all settings pooled", Y)
        for mag in sorted(Y.mag.dropna().unique()):
            X = Y[Y.mag == mag]
            out.extend([f"## cyclic sudden, a2 jump {mag:g}: theta_err", "", "| | " + " | ".join(SUBS) + " |", "|---|" + "---|" * len(SUBS)])
            out.append("| PS (level) | " + " | ".join(ci(ser(X, "PS", "theta_err", s), False) for s in SUBS) + " |")
            for label, p, q in PAIRS[:5]:
                out.append(f"| {label} | " + " | ".join(ci(ser(X, p, "theta_err", s) - ser(X, q, "theta_err", s)) for s in SUBS) + " |")
            out.append("")
    pd.concat(frames, ignore_index=True).to_csv(od / "agg_tf.csv", index=False)
    (od / "tf_tables.md").write_text("\n".join(out), encoding="utf-8")
    print("->", od / "tf_tables.md")


if __name__ == "__main__":
    main()
