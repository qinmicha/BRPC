"""Quick diagnostic (2026-12-23, unreviewed; simulator rows only): is the PlantSim bias in the recipe of the network or in the one frozen weight file?
On the 1,600 training rows: mean residual, RMSE and whole-level theta displacement d for the frozen network, for refits of its recipe judged on the rows they were trained on (as the frozen one is here),
and for refits judged on folds they have not seen.  Run: PYTHONPATH=. python tools/diag_frozen_nn.py"""
import numpy as np
from calib.recall.dim_real import emulator
from tools.recall_emulator import data as D, learners as L, choice as C

E, A = emulator(), D.training()
s = D.Scale.fit(A.y); y = s.of(A.y); G = np.linspace(1, 30, 1451); T = E.theta_s(G); XS = E.x_s(A.X)
own = np.empty(len(y)); curve = np.empty((len(y), len(G)))
for i in range(0, len(y), 50):
    curve[i:i + 50] = np.asarray(E.y_sim(XS[i:i + 50], T)).T
own = curve[np.arange(len(y)), np.rint((A.theta - 1) * 50).astype(int)]
w = np.where(D.in_box(A.X), 4.0, 1.0)

def ev(f, r):
    o = f.predict(r.X, r.theta); p = f.scale.to(s, o[1]); e = np.zeros((30, len(g))); ry, rw = s.of(r.y), np.where(D.in_box(r.X), 4.0, 1.0)
    for k, v in L.curves(f, r.X, g, s).items():
        np.add.at(e, (r.theta - 1).astype(int), rw[:, None] * (ry[:, None] - v) ** 2)
    return p, e

def show(name, res, d):
    print(f"\n{name}")
    for a, b in ((1, 7), (8, 14), (15, 30), (17, 30)):
        k = (A.theta >= a) & (A.theta <= b); q = [d[v] for v in range(a, b + 1) if v < 30]
        print(f"  theta {a:2d}-{b:2d}: mean residual {res[:, k].mean():+.4f} (per refit {np.round(res[:, k].mean(1), 4)}), RMSE {np.sqrt((res[:, k]**2).mean()):.4f}, RMS d {np.sqrt(np.mean(np.square(q))):.2f} min")
    print("  d at 15/20/25/28/29 (refits: RMS over repetitions):", [round(float(d[v]), 2) for v in (15, 20, 25, 28, 29)])

def frozen_d(c):
    return {v: G[(w[A.theta == v, None] * (y[A.theta == v, None] - c[A.theta == v]) ** 2).sum(0).argmin()] - v for v in range(1, 31)}

show("FROZEN file, all 1,600 rows (its own training rows if it was trained as recorded)", (y - own)[None], frozen_d(curve))
g = C.minutes(); inn, inds, out, outds = [], [], np.empty((3, len(y))), []
for r in range(3):
    f, _ = L.fit(A, (9400 + r, 5, 0, 0), "full", (1,))
    p, e = ev(f, A); inn.append(y - p); inds.append(e.argmin(1))
    fold = D.folds(A.X, A.theta, 5, np.random.default_rng([9400 + r])); tot = 0
    for j in range(5):
        f, _ = L.fit(A.take(fold != j), (9400 + r, j, 1, 0), "full", (1,)); p, e = ev(f, A.take(fold == j))
        out[r, fold == j] = y[fold == j] - p; tot = tot + e
    outds.append(tot.argmin(1))
f = lambda a: {v: np.sqrt(np.mean([(g[q[v - 1]] - v) ** 2 for q in a])) for v in range(1, 31)}  # root mean square over the repetitions (consultation 42), so without a sign
show("REFITS of the recipe, on their own training rows (3)", np.array(inn), f(inds)); show("REFITS, rows not seen (3 x 5 folds)", out, f(outds))
