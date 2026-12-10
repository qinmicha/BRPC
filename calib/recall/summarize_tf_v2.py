"""Fused theta before and after the transition fix (commit 1587c54), same seeds, same streams.

    python -m calib.recall.summarize_tf_v2 --old figs/recall/s02 --new figs/recall/s02/v2 --out figs/recall/s02/v2/summary

Reads the cell folders tf_S6, tf_S10, tf_S, tf_Hn, tf_H under --old (filter with the swapped transition) and under
--new (corrected filter), restricted to the seeds present in --new.  Heads as in calib.recall.summarize_tf; in the
new folders also tfp / tfflatp = the fused heads with the forecast taken from the propagated posterior
(HeadSpec.tf_fc = "pred").  Per seed the mean over its streams; mean [95% t interval] over the seeds.
"""
from __future__ import annotations

import argparse
from pathlib import Path

import pandas as pd

from calib.recall.summarize_tf import ci, load, ser
from calib.recall.summarize_tf_cells import CELLS

ROWS = [("PS (level)", "PS", None), ("both:M1 (level)", "both:M1", None),
        ("tfflat:M1 (level)", "tfflat:M1", None), ("tf:M1 (level)", "tf:M1", None), ("tf (level)", "tf", None),
        ("tf:M1 - PS", "tf:M1", "PS"), ("tf:M1 - tfflat:M1 (history)", "tf:M1", "tfflat:M1"), ("tf:M1 - both:M1 (method before)", "tf:M1", "both:M1"),
        ("tf - PS", "tf", "PS"), ("tf - tfflat (history)", "tf", "tfflat")]
ROWS_P = [("tfp:M1 (level)", "tfp:M1", None), ("tfp (level)", "tfp", None),
          ("tfp:M1 - PS", "tfp:M1", "PS"), ("tfp:M1 - tfflatp:M1 (history)", "tfp:M1", "tfflatp:M1"),
          ("tfp:M1 - tf:M1 (propagated - posterior forecast)", "tfp:M1", "tf:M1"), ("tfp - tf", "tfp", "tf")]


def cell(x, p, q, met, sub):
    return ci(ser(x, p, met, sub) - ser(x, q, met, sub)) if q else ci(ser(x, p, met, sub), False)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--old", required=True); ap.add_argument("--new", required=True); ap.add_argument("--out", required=True)
    ap.add_argument("--workers", type=int, default=8)
    a = ap.parse_args(argv)
    N = {n: load(str(Path(a.new) / d), n, a.workers) for d, n in CELLS if (Path(a.new) / d / "raw").exists()}
    O = {}
    for d, n in CELLS:
        if n in N:
            names = sorted(f.name for f in (Path(a.new) / d / "raw").glob("*.csv.gz") if ".tmp." not in f.name)
            miss = [f for f in names if not (Path(a.old) / d / "raw" / f).exists()]
            if miss:
                raise SystemExit(f"{d}: {len(miss)} streams of the new folder are missing in the old one, e.g. {miss[0]}")
            seeds = sorted({f.split("_", 1)[0] for f in names})
            extra = [f.name for sd in seeds for f in (Path(a.old) / d / "raw").glob(f"{sd}_*.csv.gz") if f.name not in names]
            if extra:
                raise SystemExit(f"{d}: the old folder has streams of these seeds that the new one lacks, e.g. {extra[0]}")
            O[n] = pd.concat([load(str(Path(a.old) / d), n, a.workers, f"{sd}_*.csv.gz") for sd in seeds], ignore_index=True)   # same streams
    out = [__doc__.strip().split("\n")[0], "", "Seeds: " + ", ".join(f"{n}: {sorted(int(v) for v in x.seed.unique())}" for n, x in N.items()), ""]
    for met in ("theta_err", "theta_err_fc", "rmse_f", "ls_joint", "cov90"):
        for sub in ("all", "rev3"):
            out.extend([f"## {met}, subset {sub}", "", "| | filter | " + " | ".join(N) + " |", "|---|---|" + "---|" * len(N)])
            for label, p, q in ROWS:
                out.append(f"| {label} | old | " + " | ".join(cell(O[n], p, q, met, sub) for n in N) + " |")
                out.append(f"| | new | " + " | ".join(cell(N[n], p, q, met, sub) for n in N) + " |")
            for label, p, q in ROWS_P:
                out.append(f"| {label} | new | " + " | ".join(cell(N[n], p, q, met, sub) for n in N) + " |")
            out.append("")
    od = Path(a.out); od.mkdir(parents=True, exist_ok=True)
    (od / "tf_old_new.md").write_text("\n".join(out), encoding="utf-8")
    print("\n".join(out[:4 + 2 * 32]))


if __name__ == "__main__":
    main()
