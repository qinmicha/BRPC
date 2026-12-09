"""Coverage x gate comparison (runner profile ``p2x``).

    python -m calib.recall.summarize_covgate --dir figs/recall/s02/covgate

Four cells: design S (every batch on [0, 1]) / H (half of the batches on a half interval) x local learner plain /
gated (``-Gate``, PFConfig.theta_gate_x).  Per stream and method the mean of a metric over a subset of forecasts
(all | rev3: true revisit, n_true 2-4 | det3: n_det 2-4); per seed the mean over the six streams (phase mode x tau
source); mean and 95% t interval over the seeds.  Recall = strict threshold, M1 mixture, theta and delta borrowed.
"""
from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

ROWS = [("theta_err", "all"), ("theta_err", "rev3"), ("rmse_f", "all"), ("rmse_f", "rev3"), ("rmse_f", "det3"),
        ("ls_joint", "all"), ("ls_joint", "det3"), ("cov90", "all")]
CELLS = [("S", 0), ("S", 1), ("H", 0), ("H", 1)]
NAME = {("S", 0): "full, no gate", ("S", 1): "full, gate", ("H", 0): "mixed, no gate", ("H", 1): "mixed, gate"}
HEADS = {"PS": "PS", ":e0.45:M1": "recall", ":e0.45": "recall_hard", ":e0.45:thonly:M1": "theta_only", ":e0.45:donly:M1": "delta_only"}


def load(d: Path) -> pd.DataFrame:
    out = []
    for f in sorted((d / "raw").glob("*.csv.gz")):
        if ".tmp." in f.name:
            continue
        df = pd.read_csv(f)
        df["theta_err"] = (df.theta_hat - df.theta_star).abs()
        gate = int(str(df.local.iloc[0]).endswith("-Gate"))
        df["head"] = [("PS" if m.startswith("PS-") else m.split("BRPC-F", 1)[1]).replace("-Gate", "") for m in df.method]
        nt, nd, rev = df.n_true, df.n_det, df.revisit == 1
        for name, mk in {"all": nt >= 0, "rev3": rev & (nt >= 2) & (nt <= 4), "det3": (nd >= 2) & (nd <= 4)}.items():
            g = df[mk].groupby("head")[["theta_err", "rmse_f", "ls_joint", "cov90"]].mean().reset_index()
            g["subset"], g["design"], g["gate"], g["seed"] = name, str(df.design.iloc[0]), gate, int(df.seed.iloc[0])
            g["stream"] = f"{df.phase.iloc[0]}_{df.tau_source.iloc[0]}"
            out.append(g)
    return pd.concat(out, ignore_index=True)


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
    A = A[A["head"].isin(HEADS)]
    (d / "summary").mkdir(exist_ok=True)
    A.to_csv(d / "summary" / "agg_covgate.csv", index=False)
    S = A.groupby(["design", "gate", "head", "subset", "seed"])[["theta_err", "rmse_f", "ls_joint", "cov90"]].mean()

    def ser(design, gate, head, met, sub):
        return S.xs((design, gate, head, sub), level=("design", "gate", "head", "subset"))[met].sort_index()

    out = ["# Coverage x gate comparison (profile p2x, 5 seeds)", "",
           "full = design S (every batch covers [0, 1], size 20); mixed = design H (sizes 6-40, half of the batches on a "
           "half interval).  gate = every learner of the pass skips the theta particle-filter step on batches that do "
           "not cover [0, 1].  PS = restart baseline of the cell; recall = strict threshold (eps 0.45), M1 mixture, theta "
           "and delta borrowed.  Mean of the six streams per seed (phase mode x tau source), 95% t interval over seeds.", ""]

    def tab(title, cols, fn):
        out.extend([f"## {title}", "", "| metric, subset | " + " | ".join(cols) + " |", "|---|" + "---|" * len(cols)])
        for met, sub in ROWS:
            out.append(f"| {met}, {sub} | " + " | ".join(fn(c, met, sub) for c in range(len(cols))) + " |")
        out.append("")

    names = [NAME[c] for c in CELLS]
    tab("1. Baseline PS, levels", names, lambda c, m, s: ci(ser(*CELLS[c], "PS", m, s), False))
    tab("2. Recall (theta + delta, M1), levels", names, lambda c, m, s: ci(ser(*CELLS[c], ":e0.45:M1", m, s), False))
    tab("3. Recall minus the baseline of the same cell", names,
        lambda c, m, s: ci(ser(*CELLS[c], ":e0.45:M1", m, s) - ser(*CELLS[c], "PS", m, s)))
    tab("4. Effect of the gate (gated minus ungated), by coverage", ["full: PS", "full: recall", "mixed: PS", "mixed: recall"],
        lambda c, m, s: ci(ser("SSHH"[c], 1, ["PS", ":e0.45:M1"][c % 2], m, s) - ser("SSHH"[c], 0, ["PS", ":e0.45:M1"][c % 2], m, s)))
    tab("5. Mixed minus full coverage (same seeds, different streams)", ["PS, no gate", "PS, gate", "recall, no gate", "recall, gate"],
        lambda c, m, s: ci(ser("H", c % 2, ["PS", ":e0.45:M1"][c // 2], m, s) - ser("S", c % 2, ["PS", ":e0.45:M1"][c // 2], m, s)))
    tab("6. theta only minus baseline (M1)", names,
        lambda c, m, s: ci(ser(*CELLS[c], ":e0.45:thonly:M1", m, s) - ser(*CELLS[c], "PS", m, s)))
    tab("7. delta only minus baseline (M1)", names,
        lambda c, m, s: ci(ser(*CELLS[c], ":e0.45:donly:M1", m, s) - ser(*CELLS[c], "PS", m, s)))
    tab("8. delta only minus theta + delta (M1)", names,
        lambda c, m, s: ci(ser(*CELLS[c], ":e0.45:donly:M1", m, s) - ser(*CELLS[c], ":e0.45:M1", m, s)))
    # sanity check: under full coverage the gate never fires, so the gated pass must equal the plain pass
    mx = 0.0
    for f in sorted((d / "raw").glob("*_S_*-Gate.csv.gz")):
        g = pd.read_csv(f).select_dtypes("number")
        p = pd.read_csv(f.with_name(f.name.replace("-Gate.csv.gz", ".csv.gz"))).select_dtypes("number")
        mx = max(mx, float((g - p).abs().max().max()))
    out.extend(["## 9. Check", "", f"Full coverage: largest absolute difference between the gated and the plain pass over all "
                f"numeric columns of all streams = {mx:g}.", ""])
    p = d / "summary" / "covgate_tables.md"
    p.write_text("\n".join(out), encoding="utf-8")
    print("->", p)


if __name__ == "__main__":
    main()
