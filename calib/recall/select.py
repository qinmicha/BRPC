"""Pick SR hyperparameters from validation runs (never from test seeds).

    python -m calib.recall.select --stage tune  --dir figs/recall/tune  --out figs/recall/tuned.json
    python -m calib.recall.select --stage tune2 --dir figs/recall/tune2 --out figs/recall/tuned.json

Criterion: mean over (seed, phase) units of ls_joint over all forecasts, paired against the head with recall off.
"""
from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

import pandas as pd

from calib.recall.analysis import load, ci95


def head_table(d: pd.DataFrame) -> pd.DataFrame:
    d = d.copy()
    d["unit"] = d.seed.astype(str) + "_" + d.phase + "_" + d.tau_source
    sr = d[d.method.str.startswith("SR-")]
    w = sr.groupby(["unit", "method"]).ls_joint.mean().unstack()
    off = [c for c in w.columns if c.endswith(":off")]
    rows = []
    for c in w.columns:
        if c in off:
            continue
        o = [x for x in off if x.split(":")[0] == c.split(":")[0]][0]
        diff = (w[c] - w[o]).dropna()
        m, lo, hi, n = ci95(diff)
        rows.append(dict(method=c, gain=m, lo=lo, hi=hi, n=n, wins=int((diff > 0).sum())))
    return pd.DataFrame(rows).sort_values("gain", ascending=False)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--stage", choices=["tune", "tune2"], required=True)
    ap.add_argument("--dir", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    t = head_table(load(a.dir))
    t.to_csv(Path(a.dir) / "selection.csv", index=False)
    print(t.head(25).to_string(index=False))
    out = Path(a.out)
    tuned = json.loads(out.read_text()) if out.exists() else {}
    if a.stage == "tune":
        best = t.iloc[0].method
        mm = re.search(r":m(\d+):e([\d.]+):b([\d.]+)", best)
        tuned.update(m=int(mm.group(1)), eps=float(mm.group(2)), beta=float(mm.group(3)), sigma_eps=0.05,
                     gamma=0.5, kappa=1.0)   # W3 prior is fixed, not tuned
        # Stricter side settings, also fixed on validation seeds: for every grid eps below the tuned one, the
        # best (m, beta) at that eps.  The validation grid is flat within its standard error in ls_joint, while
        # theta error and the first-visit cost grow with eps (see <dir>/grid_all_metrics.csv), so P1 reports
        # these next to the argmax setting.
        g = t.assign(m=t.method.str.extract(r":m(\d+):")[0].astype(int),
                     eps=t.method.str.extract(r":e([\d.]+):")[0].astype(float),
                     beta=t.method.str.extract(r":b([\d.]+)$")[0].astype(float))
        se_best = float((t.iloc[0].hi - t.iloc[0].lo) / (2 * 2.093))        # t(0.975, 19) = 2.093 for 20 units
        alt = []
        for eps in sorted(g.eps.unique(), reverse=True):
            if eps >= tuned["eps"]:
                continue
            r = g[g.eps == eps].iloc[0]
            alt.append(dict(name=f"e{eps:g}", m=int(r.m), eps=float(eps), beta=float(r.beta), val_gain=float(r.gain),
                            within_1se_of_best=bool(r.gain >= t.iloc[0].gain - se_best)))
        tuned["alt"] = alt
        tuned["val_gain"] = float(t.iloc[0].gain)
    else:
        # mixing flags: best M1 and best M1T variant, averaged over tau sources
        t["src"] = t.method.str.split(":").str[0]
        agg = t.assign(key=t.method.str.split(":", n=1).str[1]).groupby("key").gain.mean().sort_values(ascending=False)
        m1 = [k for k in agg.index if k.startswith("M1:")][0]          # untempered fixed-share mixture
        tuned.update(alpha=float(m1.split(":")[1][1:]), pi_start=m1.split(":")[2])
        m1t = [k for k in agg.index if k.startswith("M1T:")]
        if m1t:                                                          # tempered mixture gets its own (alpha, start, eta)
            parts = m1t[0].split(":")
            tuned.update(alpha_T=float(parts[1][1:]), pi_start_T=parts[2], eta=float(parts[3][3:]))
        agg.to_csv(Path(a.dir) / "selection_by_variant.csv")
        print(agg.to_string())
    out.write_text(json.dumps(tuned, indent=1))
    print("tuned ->", out, tuned)


if __name__ == "__main__":
    main()
