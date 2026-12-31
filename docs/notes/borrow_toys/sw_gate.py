"""Tables and gates of method4's toys from the records of sw_toy.py (gates: method4_gate.md)."""
import glob
import json
import math

import numpy as np
from scipy.stats import t as student

OUT = "/private/tmp/claude-501/s/202570774666/scratchpad/borrow/sw_out"


def ratio(a, b):
    d = np.log(np.array(a) / np.array(b))
    half = student.ppf(0.975, len(d) - 1) * d.std(ddof=1) / math.sqrt(len(d)) if len(d) > 1 else float("nan")
    return f"{math.exp(d.mean()):.3f} [{math.exp(d.mean() - half):.3f}, {math.exp(d.mean() + half):.3f}] {int((d < 0).sum())}/{len(d)}"


print("Toy L: one constant regime, 150 batches of 4 rows, uniform inputs")
res = {}
for fam in "AB":
    for scale in ("1", "4"):
        recs = [json.load(open(f)) for f in sorted(glob.glob(f"{OUT}/L_{fam}_{scale}_4500[0-5].json"))]
        if not recs:
            continue
        lab = {k: np.array([r[k]["labels"] for r in recs]) for k in ("sw", "fixed")}
        print(f"  {fam} x{scale}, {len(recs)} streams: labels after 50 / 100 / 150 batches: SW {lab['sw'].mean(0).round(2).tolist()} (largest at the end {lab['sw'][:, -1].max():.2f});  SW-fixed {lab['fixed'].mean(0).round(2).tolist()};  "
              f"sum of P(change) over 149 batches: SW {np.mean([r['sw']['changes'] for r in recs]):.1f}, SW-fixed {np.mean([r['fixed']['changes'] for r in recs]):.1f};  RMSE SW {np.mean([r['sw']['rmse'] for r in recs]):.3f}, "
              f"SW-fixed {np.mean([r['fixed']['rmse'] for r in recs]):.3f};  SW / SW-fixed {ratio([r['sw']['rmse'] for r in recs], [r['fixed']['rmse'] for r in recs])};  seconds {np.mean([r['sw']['seconds'] for r in recs]):.0f}, {np.mean([r['fixed']['seconds'] for r in recs]):.0f}")
        res[fam, scale] = (lab["sw"][:, -1].mean(), lab["fixed"][:, -1].mean(), np.exp(np.mean(np.log([r["sw"]["rmse"] / r["fixed"]["rmse"] for r in recs]))))
print("  gate L1 (SW at most 1.5 labels at the end in all four cells): " + "; ".join(f"{k[0]} x{k[1]} {v[0]:.2f} {'pass' if v[0] <= 1.5 else 'FAIL'}" for k, v in res.items()))
print("  gate L2 (SW-fixed at least twice SW's labels at x4): " + "; ".join(f"{k[0]} {v[1] / v[0]:.1f} times {'pass' if v[1] >= 2 * v[0] else 'FAIL'}" for k, v in res.items() if k[1] == "4"))
print("  gate L3 (SW / SW-fixed on RMSE at most 1.00 at x4): " + "; ".join(f"{k[0]} {v[2]:.3f} {'pass' if v[2] <= 1.0 else 'FAIL'}" for k, v in res.items() if k[1] == "4"))

print("\nToy S: one constant plant state, 15 visits with input laws of their own, error variance x4; target: the projection under the uniform law")
for fam in "AB":
    recs = [json.load(open(f)) for f in sorted(glob.glob(f"{OUT}/S_{fam}_4_4501[0-5].json"))]
    if not recs:
        continue
    print(f"  {fam}, {len(recs)} streams: RMSE SW {np.mean([r['sw']['rmse'] for r in recs]):.3f}, weights told {np.mean([r['told']['rmse'] for r in recs]):.3f}, weights estimated {np.mean([r['est']['rmse'] for r in recs]):.3f};  "
          f"estimated / SW {ratio([r['est']['rmse'] for r in recs], [r['sw']['rmse'] for r in recs])} (gate S1: at most 0.90);  told / SW {ratio([r['told']['rmse'] for r in recs], [r['sw']['rmse'] for r in recs])};  "
          f"batches 51-150 only: estimated / SW {ratio([r['est']['late'] for r in recs], [r['sw']['late'] for r in recs])};  labels at the end: SW {np.mean([r['sw']['labels'][-1] for r in recs]):.2f}, told {np.mean([r['told']['labels'][-1] for r in recs]):.2f}, "
          f"estimated {np.mean([r['est']['labels'][-1] for r in recs]):.2f}")
