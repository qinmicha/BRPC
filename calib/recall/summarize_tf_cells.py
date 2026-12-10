"""Main table of the fused-theta runs over all official cells (M1 = main version, hard decision beside it).

    python -m calib.recall.summarize_tf_cells --root figs/recall/s02 --out figs/recall/s02/tf_summary

Cells (folders under --root): tf_S6, tf_S10, tf_S (design S, batch 6 / 10 / 20), tf_Hn (design H, no gate),
tf_H (design H, gated learners).  Heads and subsets as in calib.recall.summarize_tf; also writes the full block of
every cell.
"""
from __future__ import annotations

import argparse
from pathlib import Path

from calib.recall.summarize_tf import block, ci, code_version, incomplete_line, load, ser

CELLS = [("tf_S6", "full, batch 6"), ("tf_S10", "full, batch 10"), ("tf_S", "full, batch 20"),
         ("tf_Hn", "mixed, no gate"), ("tf_H", "mixed, gate")]
ROWS = [("PS (level)", "PS", None), ("both:M1 (level)", "both:M1", None), ("tfflat:M1 (level)", "tfflat:M1", None), ("tf:M1 (level)", "tf:M1", None),
        ("tf (level)", "tf", None), ("tfflat (level)", "tfflat", None),
        ("tf:M1 - PS", "tf:M1", "PS"), ("tf:M1 - tfflat:M1 (history)", "tf:M1", "tfflat:M1"), ("tf:M1 - both:M1 (method before)", "tf:M1", "both:M1"),
        ("tf - PS", "tf", "PS"), ("tf - tfflat (history)", "tf", "tfflat"), ("tf - both (method before)", "tf", "both")]


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", required=True)
    ap.add_argument("--seeds", type=int, nargs="*", default=None, help="keep these seeds only")
    ap.add_argument("--out", required=True)
    ap.add_argument("--workers", type=int, default=8)
    ap.add_argument("--allow_incomplete", action="store_true", help="make the tables although raw files are missing (see summarize_tf.load)")
    a = ap.parse_args(argv)
    D = {n: str(Path(a.root) / d) for d, n in CELLS if (Path(a.root) / d / "raw").exists()}
    notes = []                          # incomplete folders (summarize_tf.load), named in a line of the header
    X = {n: load(p, n, a.workers, allow_incomplete=a.allow_incomplete, notes=notes) for n, p in D.items()}
    inc = incomplete_line(notes)
    if a.seeds:
        X = {n: x[x.seed.isin(a.seeds)] for n, x in X.items()}
    out = ["Fused theta, all official cells.  Mean [95% t interval] over seeds; levels unsigned, differences signed.",
           "theta_err = |E[theta | batches up to s] - theta*_s|, the filtered estimate of the state after batch s against the truth of the same batch, "
           "theta_err_fc = |theta of that state's forecast of batch s + 1 - theta*_{s+1}|, and subset rev3 = the states after 1 to 3 batches of a true "
           "revisit segment (their filtered estimate and their forecast of the next batch).",
           "Seeds per cell: " + ", ".join(f"{n}: {x.seed.nunique()}" for n, x in X.items()),
           "Code version per cell (profile.json): " + ", ".join(f"{n}: {code_version(p)}" for n, p in D.items()), *inc, ""]
    for met in ("theta_err", "theta_err_fc", "rmse_f", "ls_joint", "cov90"):
        for sub in ("all", "rev3"):
            out.extend([f"## {met}, subset {sub}", "", "| | " + " | ".join(X) + " |", "|---|" + "---|" * len(X)])
            for label, p, q in ROWS:
                out.append(f"| {label} | " + " | ".join(ci(ser(x, p, met, sub) - ser(x, q, met, sub)) if q else ci(ser(x, p, met, sub), False) for x in X.values()) + " |")
            out.append("")
    for n, x in X.items():
        block(out, n, x)
    od = Path(a.out); od.mkdir(parents=True, exist_ok=True)
    (od / "tf_cells.md").write_text("\n".join(out), encoding="utf-8")
    print("\n".join(out[:5 + len(inc) + 8 * (len(ROWS) + 5)]))       # the header and the first eight tables


if __name__ == "__main__":
    main()
