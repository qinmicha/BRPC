"""Toy D: what a prior does at a MASKED regime (theta new, response close to a stored one) and at a true return, when the time of the change is GIVEN.  No filter is run.

Streams: v5.31's simulator and error function, 5 parameters, own seeds 41900-41949.  Five base levels are visited once (10 batches); their rows make the stores.  Then, by turns, a true
return of a base level and a masked copy of another one, built as in v5.33: u = another local minimum of the base level's own least-squares fit, at least 0.3 away,
response = (1 - c) f(., u) + c eta_base, c the largest of 0.9, 0.7, 0.5 for which u stays the best fit by 20 % (on 400 reference rows; cruder than v5.33's screens).
After m = 1, 2, 3, 5, 10 batches of the segment the exact posterior over {new, stored level k} is computed and the posterior mean of theta is scored against the truth.
    reset        new alone: theta uniform on the box
    tight        1/2 new, 1/10 each stored level, store N(theta_hat, V + q^2 I) from the first visit: the present kind of prior (theta's evidence, error as noise)
                 the residual variance of "new" and of a stored level is the stream's or the level's own while the segment has fewer than 20 rows, afterwards the hypothesis's own
                 best fit (what a learned noise does); the two R arms keep the known noise variance 0.04
    wide A       the same with every store widened until it is at most e^A times as dense as the uniform law (A = 3, 5, 7)
    R exact      1/2 new, 1/10 each level as "theta AND error back": tight store, the stored error function known and taken off (variance 0.04)
    R learned    the same with the error learned from the first visit's residuals (the generator's additive features)
    R + wide 5   1/2 new, 1/10 each level, half as "theta and error back" (learned), half as "theta back" with the store widened to A = 5
Usage: python toyD.py first_seed streams rows
"""
from __future__ import annotations

import json
import math
import sys
import time

import numpy as np
from scipy.special import logsumexp

from tools.recall_multi import streams as MS
from tools.recall_range.streams import identified, minima, variance
from tools.recall_several import streams as S5
from tools.recall_shared.streams import smooth

TAG, LEVELS, LENGTH, MOST = 4190, 5, 10, 20
Q, BOX, DRAWS, N_IS, LOCAL = 0.05, 3.0, 4096, 30000, 6
PRIOR, REF = S5.TOTAL / 40.0, 400
AFTER = (1, 2, 3, 5, 10)
ARMS = ("reset", "tight", "wide 3", "wide 5", "wide 7", "R exact", "R learned", "R + wide 5")


def copy(truth, th):
    """(u, c, mean square of the response's move) of the masked copy of level th, or None."""
    X, fam = truth.X[:REF], truth.fam
    z = truth(X, th)
    for _, u in minima(fam, X, z)[:8]:
        if np.abs(u - th).max() < 0.3 or (u < 0.2).any() or (u > 2.8).any():
            continue
        fu = fam.ysim(X, u[None])[0]
        for c in (0.9, 0.7, 0.5):
            zm = (1.0 - c) * fu + c * z
            own, ok = float(((zm - fu) ** 2).mean()), True
            for ms, v in minima(fam, X, zm):
                if ms >= 1.2 * own:
                    break
                if np.abs(v - u).max() > 0.15:
                    ok = False
                    break
            if ok:
                return u, c, float(((zm - z) ** 2).mean())
    return None


def fresh(fam, x, y, v, g, extra=()):
    """Draws T and log weights lw: mean(exp(lw) h(T)) estimates the integral of U(theta) L(theta) h(theta).  Proposal: 0.3 uniform + 0.7 normals at local fits and at `extra` places."""
    d, comps, fits = fam.dth, [], minima(fam, x, y)
    if len(y) >= 20:
        v = max(S5.NOISE ** 2, fits[0][0] * len(y) / (len(y) - d))
    places = [th for _, th in fits[:LOCAL]] + list(extra)
    for th in places:
        J = fam.jacobian(x, th[None])[0]
        comps.append((th, np.linalg.cholesky(4.0 * np.linalg.inv(J.T @ J / v + np.eye(d) / (BOX ** 2 / 12.0)))))
    m = N_IS // (len(comps) + 1)
    T = np.concatenate([g.random((N_IS - m * len(comps), d)) * BOX] + [th + g.standard_normal((m, d)) @ L.T for th, L in comps])
    inside = ((T >= 0.0) & (T <= BOX)).all(1)
    lq = [np.where(inside, math.log(0.3) - d * math.log(BOX), -np.inf)]
    for th, L in comps:
        u = np.linalg.solve(L, (T - th).T)
        lq.append(math.log(0.7 / len(comps)) - 0.5 * (u * u).sum(0) - np.log(np.diag(L)).sum() - 0.5 * d * math.log(2.0 * math.pi))
    lq = logsumexp(np.array(lq), 0)
    res = y[None] - fam.ysim(x, np.clip(T, 0.0, BOX))
    lw = np.where(inside, -0.5 * (res * res).sum(1) / v - 0.5 * len(y) * math.log(2.0 * math.pi * v) - d * math.log(BOX) - lq, -np.inf)
    return T, lw - math.log(len(T))


def main(first: int, streams: int, rows: int) -> None:
    se = {kind: {a: {m: [] for m in AFTER} for a in ARMS} for kind in ("masked", "return")}
    old = {a: {m: [] for m in AFTER} for a in ARMS}       # at masked regimes: the posterior mass within 0.3 of the base level
    moved, began, sig2 = [], time.process_time(), S5.NOISE ** 2
    for seed in range(first, first + streams):
        if not 41900 <= seed <= 41949:
            raise SystemExit("seeds 41900-41949 only")
        truth = S5.Truth("C", 5, seed)
        fam, g, at = truth.fam, np.random.default_rng([TAG, seed]), []
        while len(at) < LEVELS:
            th = g.uniform(*S5.INSIDE, 5)
            if MS.far(th, at, S5.APART) and identified(truth, th):
                at.append(th)
        at = np.array(at)
        told = np.array([variance(truth, v) for v in at])
        z = g.standard_normal((DRAWS, 5))
        stores = []
        for k in range(LEVELS):                           # first visits: store and fingerprint of every base level
            X = g.random((LENGTH * rows, S5.INPUTS))
            Y = truth(X, at[k]) + S5.NOISE * g.standard_normal(len(X))
            th, sse = truth.search.locally(X, Y, at[k])
            J = fam.jacobian(X, th[None])[0]
            V = np.linalg.inv(J.T @ J) * sse / (len(Y) - 5) + Q ** 2 * np.eye(5)
            F, r = smooth(X), Y - fam.ysim(X, th[None])[0]
            Sg = np.linalg.inv(F.T @ F / sig2 + np.eye(F.shape[1]) / PRIOR)
            stores.append(dict(th=th, V=V, draws=np.clip(th + z @ np.linalg.cholesky(V).T, 0.0, BOX), m=Sg @ F.T @ r / sig2, S=Sg))
        segments = []
        for a, b in zip((2, 0, 3, 1, 4), (4, 2, 0, 3, 1)):
            segments.append(("return", a, at[a], None))
            c = copy(truth, at[b])
            if c is not None:
                segments.append(("masked", b, c[0], c[1]))
                moved.append((c[1], c[2], float(np.abs(c[0] - at[b]).max())))
        for kind, k0, target, c in segments:
            X = g.random((LENGTH, rows, S5.INPUTS))
            clean = np.array([truth(x, at[k0]) if c is None else (1.0 - c) * fam.ysim(x, target[None])[0] + c * truth(x, at[k0]) for x in X])
            Y = clean + S5.NOISE * g.standard_normal(clean.shape)
            vnew = float(told.mean())
            for m in AFTER:
                x, y = X[:m].reshape(-1, S5.INPUTS), Y[:m].reshape(-1)
                T, lw = fresh(fam, x, y, vnew, g, [s["th"] for s in stores])
                ok = np.isfinite(lw)
                T, lw = T[ok], lw[ok]
                e_new, m_new = logsumexp(lw), np.exp(lw - logsumexp(lw)) @ T
                near = (np.abs(T - at[k0]) <= 0.3).all(1)
                parts = {}                                # per level: {name: (log evidence, mean, mass within 0.3 of the base level)}
                for k, s in enumerate(stores):
                    th = s["draws"]
                    res = y[None] - fam.ysim(x, th)
                    nk = (np.abs(th - at[k0]) <= 0.3).all(1)

                    def of(l):
                        w = np.exp(l - logsumexp(l))
                        return logsumexp(l) - math.log(len(th)), w @ th, float(w[nk].sum())
                    vk = told[k] if len(y) < 20 else max(sig2, float((res * res).mean(1).min()))
                    p = dict(tight=of(-0.5 * (res * res).sum(1) / vk - 0.5 * len(y) * math.log(2.0 * math.pi * vk)))
                    e = res - truth.delta(x, at[k])[None]
                    p["exact"] = of(-0.5 * (e * e).sum(1) / sig2 - 0.5 * len(y) * math.log(2.0 * math.pi * sig2))
                    Fx = smooth(x)
                    L = np.linalg.cholesky(Fx @ s["S"] @ Fx.T + sig2 * np.eye(len(y)))
                    u = np.linalg.solve(L, (res - (Fx @ s["m"])[None]).T)
                    p["learned"] = of(-0.5 * (u * u).sum(0) - np.log(np.diag(L)).sum() - 0.5 * len(y) * math.log(2.0 * math.pi))
                    peak = -0.5 * np.linalg.slogdet(2.0 * math.pi * s["V"])[1] + 5 * math.log(BOX)            # log of the store's largest density over the uniform one
                    for A in (3.0, 5.0, 7.0):             # the store widened by the factor f: the fresh draws, weighted by its density over the uniform one
                        f = math.exp(max(peak - A, 0.0) / 5.0)
                        Li = np.linalg.cholesky(s["V"]) * f
                        uu = np.linalg.solve(Li, (T - s["th"]).T)
                        l = lw + (-0.5 * (uu * uu).sum(0) - np.log(np.diag(Li)).sum() - 2.5 * math.log(2.0 * math.pi) + 5 * math.log(BOX))
                        w = np.exp(l - logsumexp(l))
                        p[f"wide {A:g}"] = (logsumexp(l), w @ T, float(w[near].sum()))
                    parts[k] = p
                wnew = np.exp(lw - e_new)
                new = (e_new, m_new, float(wnew[near].sum()))

                def mix(names, weights):
                    """Posterior mean and mass near the base level: 1/2 new, 1/10 every level, a level's branches by `weights`."""
                    hyp = [(math.log(0.5) + new[0], new[1], new[2])]
                    for k in range(LEVELS):
                        hyp += [(math.log(0.1 * wt) + parts[k][nm][0], parts[k][nm][1], parts[k][nm][2]) for nm, wt in zip(names, weights)]
                    lw_ = np.array([h[0] for h in hyp])
                    w = np.exp(lw_ - logsumexp(lw_))
                    return sum(wi * h[1] for wi, h in zip(w, hyp)), float(sum(wi * h[2] for wi, h in zip(w, hyp)))
                out = dict(reset=(new[1], new[2]), tight=mix(["tight"], [1.0]), **{f"wide {A}": mix([f"wide {A}"], [1.0]) for A in (3, 5, 7)})
                out["R exact"], out["R learned"], out["R + wide 5"] = mix(["exact"], [1.0]), mix(["learned"], [1.0]), mix(["learned", "wide 5"], [0.5, 0.5])
                for a in ARMS:
                    se[kind][a][m].append(float(((out[a][0] - target) ** 2).mean()))
                    if kind == "masked":
                        old[a][m].append(out[a][1])
        print(f"seed {seed} done, {time.process_time() - began:.0f} s; masked copies so far {len(moved)}", flush=True)
    res = dict(copies=moved)
    mv = np.array(moved)
    print(f"\nrows a batch {rows}; {len(se['return']['reset'][1])} returns, {len(se['masked']['reset'][1])} masked regimes; copies: c median {np.median(mv[:, 0]):.1f}, "
          f"the response moves by a mean square of {np.median(mv[:, 1]):.3f} (median), theta by {np.median(mv[:, 2]):.2f} in its largest coordinate")
    for kind in ("return", "masked"):
        print(f"\n{kind}: RMSE of theta after m batches (in brackets: over reset's)" + ("; then the mass within 0.3 of the base level" if kind == "masked" else ""))
        print("arm          " + "".join(f"   m = {m:<12d}" for m in AFTER))
        for a in ARMS:
            row = [math.sqrt(np.mean(se[kind][a][m])) for m in AFTER]
            ref = [math.sqrt(np.mean(se[kind]["reset"][m])) for m in AFTER]
            line = f"{a:12s} " + "".join(f"  {v:.3f} ({v / r:4.2f})    " for v, r in zip(row, ref))
            if kind == "masked":
                line += " | " + " ".join(f"{np.mean(old[a][m]):.2f}" for m in AFTER)
            print(line)
            res[f"{kind} {a}"] = row
    json.dump(res, open(f"/private/tmp/claude-501/s/202570774666/scratchpad/borrow/toyD_rows{rows}_{first}_{streams}.json", "w"), indent=1)


if __name__ == "__main__":
    main(int(sys.argv[1]), int(sys.argv[2]), int(sys.argv[3]))
