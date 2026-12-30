"""How much a batch says about a change of m coordinates (first family, no stream, no filter; random numbers from seed 43099).

For random theta in [0.2, 2.8]^5 and a move of m coordinates (each redrawn at least 0.3 away): d2 = the mean squared change of the simulator's response per row,
    on random rows (inputs uniform), and on a PROBE row of a moved coordinate (the inputs of its group at 1, all others at 0).
Nats a row for noticing the change: random row d2 / (2 v), v = 0.123 (noise and error as noise); a row at a repeated input d2 / (2 sigma^2 (1 + 1/N)), sigma^2 = 0.04, N the batches the regime has
at that input (data against data).
Rows until the right hypothesis is ahead of "no change" by the prior odds log((1 - h) / (h pi)): h = 0.1, pi = 1/15 for one named coordinate of five among three kinds."""
import math

import numpy as np

from tools.recall_multi.model import Family

g, fam, v, s2 = np.random.default_rng(43099), Family(8, 5), 0.123, 0.04
X = g.random((4000, 8))
print("groups of the inputs (which parameter an input belongs to):", fam.groups.tolist())
for m in (1, 2, 5):
    d2, dp, du, dc, dm = [], [], [], [], []
    for _ in range(400):
        th = g.uniform(0.2, 2.8, 5)
        new = th.copy()
        ks = g.choice(5, m, replace=False)
        for k in ks:
            while abs(new[k] - th[k]) < 0.3:
                new[k] = g.uniform(0.2, 2.8)
        d2.append(float(((fam.ysim(X, new[None])[0] - fam.ysim(X, th[None])[0]) ** 2).mean()))
        probe = (fam.groups == ks[0]).astype(float)[None]
        dp.append(float((fam.ysim(probe, new[None])[0, 0] - fam.ysim(probe, th[None])[0, 0]) ** 2))
        if m < 5:                                         # a probe of a coordinate that did NOT move, plain and as a contrast against the base row (all inputs 0)
            other = [k for k in range(5) if k not in ks][0]
            rows = np.concatenate([(fam.groups == other).astype(float)[None], np.zeros((1, 8))])
            ch = fam.ysim(rows, new[None])[0] - fam.ysim(rows, th[None])[0]
            du.append(float(ch[0] ** 2)), dc.append(float((ch[0] - ch[1]) ** 2))
            rows = np.concatenate([probe, np.zeros((1, 8))])
            ch = fam.ysim(rows, new[None])[0] - fam.ysim(rows, th[None])[0]
            dm.append(float((ch[0] - ch[1]) ** 2))
    d2, dp = np.array(d2), np.array(dp)
    odds = math.log(0.9 / (0.1 / 15)) if m == 1 else math.log(0.9 / (0.1 / 30)) if m == 2 else math.log(0.9 / (0.1 / 3))
    fixed = d2.mean()                                     # a fixed random row sees on average what a random row sees
    print(f"{m} coordinate(s) move: mean squared change of the response on a random row {d2.mean():.3f} (median {np.median(d2):.3f}); nats a random row {d2.mean() / (2 * v):.2f}, a batch of 4 {4 * d2.mean() / (2 * v):.1f}, of 20 {20 * d2.mean() / (2 * v):.1f}; "
          f"rows to outweigh prior odds of {odds:.1f} nats: {odds / (d2.mean() / (2 * v)):.0f} (before the Occam cost of the redrawn values)")
    print(f"     a row at a REPEATED input, data against data: variance sigma^2 (1 + 1/N); nats at N = 1: {fixed / (4 * s2):.2f}, at N = 10: {fixed / (2 * s2 * 1.1):.2f} (x {v / (s2 * 1.1):.1f} a random row); "
          f"a probe row of a moved coordinate (N = 10): mean squared change {dp.mean():.3f} (median {np.median(dp):.3f}), nats {dp.mean() / (2 * s2 * 1.1):.1f} (median {np.median(dp) / (2 * s2 * 1.1):.1f})")
    if du:
        print(f"     a probe row of a coordinate that did NOT move: mean squared change {np.mean(du):.4f} (the simulator's constant term depends on every parameter); as a CONTRAST against the base row "
              f"(all inputs 0): {np.mean(dc):.2e} (exactly 0 for an additive simulator); the moved coordinate's contrast: {np.mean(dm):.3f} (median {np.median(dm):.3f}), "
              f"nats at twice the variance {np.mean(dm) / (4 * s2 * 1.1):.1f} (median {np.median(dm) / (4 * s2 * 1.1):.1f})")
