"""Quick diagnostic (2026-12-23, unreviewed, exploratory; historical plant rows, after v5.21 was read): why do v5.21's ensembles differ so much at 5 min?
Per plant level, for A, each frozen ensemble E and the mean of all 100 networks: mean residual at the true theta, local slope of the curve, the theta that fits the whole level best (SSE minimiser), and how much
worse the truth fits than that minimiser.  Run: PYTHONPATH=. python tools/diag_low_theta.py"""
import json, numpy as np
from calib.recall import dim_real as R
from tools.recall_nine import networks as N

e = R.emulator(); fz = json.load(open("figs/recall/s21/freeze.json"))["networks"]
nets = [N.load(f"figs/recall/s21/{k}.npz", v["sha256"]) for k, v in fz.items() if v["kind"] == "nine"]
em = N.Emulators(nets)
d = R.plant_frame(1) if not isinstance(R.plant_frame(1), tuple) else R.plant_frame(1)[0]
X = d[["W", "R", "M1", "M2", "Q"]].to_numpy(float); y = np.asarray(e.y_s(d["NetRevenue"].to_numpy(float))).reshape(-1); th = np.rint(d["CustomerLbd_min"].to_numpy(float)).astype(int)
G = np.linspace(1, 30, 581); XS = e.x_s(X)
rep = json.load(open("figs/recall/s21/report.json")); names = ["A"] + [k for k in em.names if k.startswith("E")]
out = {}
for v in (5, 10, 15, 20, 25, 30):
    k = th == v; c = em.at(XS[k], e.theta_s(G)); c = {n: np.asarray(c[n]) for n in names}; c["mean of 100"] = np.mean([c[n] for n in names[1:]], axis=0)
    i = int(np.argmin(abs(G - v)))
    print(f"\n{v} min, {k.sum()} rows, sd of y over the inputs {y[k].std():.3f}")
    print("  emulator      mean residual   slope/min   RMSE truth   RMSE best   theta best   half-width where SSE rises by 2*0.1^2 (B=20 rows)")
    for n, a in c.items():
        r = y[k][None] - a; m = (r ** 2).mean(1); j = int(m.argmin()); lo, hi = max(i - 10, 0), min(i + 10, len(G) - 1)
        sl = (a[hi] - a[lo]).mean() / (G[hi] - G[lo]); near = G[m <= m[j] + 2 * .01 * 1.92 / 20]
        out[v, n] = G[j] - v
        print(f"  {n:12s}  {r[i].mean():+.4f}       {sl:+.4f}      {m[i] ** .5:.4f}       {m[j] ** .5:.4f}      {G[j]:5.2f}      {near.min():.2f}-{near.max():.2f}")
E = np.array([[out[v, n] for n in names[1:]] for v in (5, 10, 15, 20, 25, 30)])
print("\nshift of the best theta over the 20 ensembles: mean", E.mean(1).round(3), " sd", E.std(1, ddof=1).round(3), "\n A", [round(out[v, "A"], 2) for v in (5, 10, 15, 20, 25, 30)], " mean of 100", [round(out[v, "mean of 100"], 2) for v in (5, 10, 15, 20, 25, 30)])
