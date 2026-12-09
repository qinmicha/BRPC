"""Main table of the fused-theta runs over all official cells (M1 = main version, hard decision beside it).

    python -m calib.recall.summarize_tf_cells --root figs/recall/s02 --out figs/recall/s02/tf_summary

Cells (folders under --root): tf_S6, tf_S10, tf_S (design S, batch 6 / 10 / 20), tf_Hn (design H, no gate),
tf_H (design H, gated learners).  Heads and subsets as in calib.recall.summarize_tf; also writes the full block of
every cell.
"""
from __future__ import annotations

import argparse
from pathlib import Path

from calib.recall.summarize_tf import block, ci, load, ser

CELLS = [("tf_S6", "full, batch 6"), ("tf_S10", "full, batch 10"), ("tf_S", "full, batch 20"),
         ("tf_Hn", "mixed, no gate"), ("tf_H", "mixed, gate")]
ROWS = [("PS (level)", "PS", None), ("both:M1 (level)", "both:M1", None), ("tfflat:M1 (level)", "tfflat:M1", None), ("tf:M1 (level)", "tf:M1", None),
        ("tf (level)", "tf", None),
        ("tf:M1 - PS", "tf:M1", "PS"), ("tf:M1 - tfflat:M1 (history)", "tf:M1", "tfflat:M1"), ("tf:M1 - both:M1 (method before)", "tf:M1", "both:M1"),
        ("tf - PS", "tf", "PS"), ("tf - tfflat (history)", "tf", "tfflat"), ("tf - both (method before)", "tf", "both")]


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--workers", type=int, default=8)
    a = ap.parse_args(argv)
    X = {n: load(str(Path(a.root) / d), n, a.workers) for d, n in CELLS if (Path(a.root) / d / "raw").exists()}
    out = ["Fused theta, all official cells.  Mean [95% t interval] over seeds; levels unsigned, differences signed.",
           "Seeds per cell: " + ", ".join(f"{n}: {x.seed.nunique()}" for n, x in X.items()), ""]
    for met in ("theta_err", "rmse_f", "ls_joint", "cov90"):
        for sub in ("all", "rev3"):
            out.extend([f"## {met}, subset {sub}", "", "| | " + " | ".join(X) + " |", "|---|" + "---|" * len(X)])
            for label, p, q in ROWS:
                out.append(f"| {label} | " + " | ".join(ci(ser(x, p, met, sub) - ser(x, q, met, sub)) if q else ci(ser(x, p, met, sub), False) for x in X.values()) + " |")
            out.append("")
    for n, x in X.items():
        block(out, n, x)
    od = Path(a.out); od.mkdir(parents=True, exist_ok=True)
    (od / "tf_cells.md").write_text("\n".join(out), encoding="utf-8")
    print("\n".join(out[:3 + 8 * 16]))


if __name__ == "__main__":
    main()
