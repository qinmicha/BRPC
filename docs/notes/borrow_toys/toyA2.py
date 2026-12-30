"""Toy A2: the ceiling of recognising a returning regime in its first two batches, by store, by evidence and by prior weights.  No filter is run.

Streams: v5.31's simulator and error function (5 parameters, noise sd 0.2), 5 levels x 3 visits x 10 batches, own seeds 41900-41949, own draws (toyA.build).
At every true change the exact posterior over  stay | return to stored level k | new (uniform on the box)  is computed after batch 1 and after batch 2 (change at batch 1 or 2).
    store     point   every visited level known exactly
              pooled  N(theta_hat, V + q^2 I), least squares on ALL rows of the level's earlier visits (true change points)
              last    the same from the level's last visit alone
    evidence  theta   the simulator's error is noise with the level's residual variance (noise + mean delta^2): the present filter
              exact   the stored level's error function is known and subtracted (variance 0.04): ceiling of the fingerprint
              fp      fingerprint learned from the stored rows: Bayesian regression of the residuals at theta_hat on the generator's 40 additive features (right kernel, an optimistic GP),
                      predictive mean and covariance for the new rows; a return to k is "theta and error back" with probability rho, else "theta back, new error" (theta evidence)
              fpcut   as fp, but stay against change is decided by theta evidence alone (v5.33's cut): the fingerprint only says WHICH origin
    weights   hand    change h = 0.1; given a change 1/2 new, 1/(2C) each stored level (C levels seen)
              hand15  the same with 15 in place of C: an inflated archive
              count   P(new | change) = (1 + new so far) / (2 + changes so far), the rest shared by the stored levels: learned return frequency (true past changes)
Usage: python toyA2.py first_seed streams rows
"""
from __future__ import annotations

import json
import math
import sys
import time

import numpy as np
from scipy.special import logsumexp
from scipy.stats import qmc

from tools.recall_shared.streams import smooth
from tools.recall_several import streams as S5

sys.path.insert(0, "/private/tmp/claude-501/s/202570774666/scratchpad/borrow")
from toyA import BOX, DRAWS, H, LENGTH, POINTS, Q, TAG, build, fit                       # noqa: E402

PRIOR = S5.TOTAL / 40.0                                   # variance of a feature's coefficient
ARMS = [("point", "theta", "hand"), ("pooled", "theta", "hand"), ("last", "theta", "hand"), ("last", "theta", "hand15"), ("pooled", "theta", "count"),
        ("point", "exact", "hand"), ("pooled", "exact", "hand"), ("pooled", "exact", "count"),
        ("pooled", "fp0.5", "hand"), ("pooled", "fp0.5", "count"), ("pooled", "fp0.9", "count"), ("pooled", "fpcut0.5", "hand"), ("pooled", "fpcut0.5", "count"), ("pooled", "fpcut0.9", "count"),
        ("pooled", "fpiso0.5", "hand"), ("pooled", "fpiso0.9", "count")]
LENGTHS = (0.5, 1.0, 2.0, 4.0)                            # of the isotropic kernel, chosen per stored level by marginal likelihood (the wrong family for an additive error)


def iso(A, B, l):
    return np.exp(-0.5 * ((A * A).sum(1)[:, None] + (B * B).sum(1)[None] - 2.0 * A @ B.T) / l ** 2)


def gauss(r, C):
    """log N(r; 0, C) for residuals r [M, n]."""
    L = np.linalg.cholesky(C)
    u = np.linalg.solve(L, r.T)
    return -0.5 * (u * u).sum(0) - np.log(np.diag(L)).sum() - 0.5 * r.shape[1] * math.log(2.0 * math.pi)


def main(first: int, streams: int, rows: int) -> None:
    sob = qmc.Sobol(5, seed=TAG).random(POINTS) * BOX
    acc = {k: dict(p1=[], p2=[], n1=[], n2=[], se_ret=[], se_first=[], w1=[], w2=[], s1=[], s2=[], new1=[], new2=[]) for k in ARMS}
    extra = dict(fp_var=[], told=[], iso_var=[])
    began, sig2 = time.process_time(), S5.NOISE ** 2
    for seed in range(first, first + streams):
        truth, at, order, X, Y, told = build(seed)
        fam, g = truth.fam, np.random.default_rng([TAG, seed, 7])
        X, Y = X[:, :rows], Y[:, :rows]
        z = g.standard_normal((DRAWS, 5))
        for s in range(1, len(order)):
            o, p, seen = order[s], order[s - 1], sorted(set(order[:s]))
            t0, back = s * LENGTH, order[s] in order[:s]
            xb = [X[t0], X[t0 + 1], np.concatenate([X[t0], X[t0 + 1]])]                           # batch 1, batch 2, both
            yb = [Y[t0], Y[t0 + 1], np.concatenate([Y[t0], Y[t0 + 1]])]
            vnew = float(np.mean(told[seen]))
            lu = [-0.5 * ((y[None] - fam.ysim(x, sob)) ** 2).sum(1) / vnew - 0.5 * len(y) * math.log(2.0 * math.pi * vnew) for x, y in zip(xb[:2], yb[:2])]
            new = dict(b1=logsumexp(lu[0]) - math.log(POINTS), b2=logsumexp(lu[1]) - math.log(POINTS), both=logsumexp(lu[0] + lu[1]) - math.log(POINTS))
            mnew = dict(b1=np.exp(lu[0] - logsumexp(lu[0])) @ sob, b2=np.exp(lu[1] - logsumexp(lu[1])) @ sob, both=np.exp(lu[0] + lu[1] - logsumexp(lu[0] + lu[1])) @ sob)
            # every stored level: its draws under the three stores, and the log likelihood of batch 1, batch 2 and both for every draw under the three kinds of evidence
            lev = {}
            for k in seen:
                visits = [i for i in range(s) if order[i] == k]
                draws, fpm, gp = dict(point=at[k][None]), None, None
                for name, use in (("pooled", visits), ("last", visits[-1:])):
                    idx = np.concatenate([np.arange(i * LENGTH, (i + 1) * LENGTH) for i in use])
                    Xk, Yk = X[idx].reshape(-1, X.shape[2]), Y[idx].reshape(-1)
                    th, V = fit(truth, Xk, Yk, at[k])
                    draws[name] = np.clip(th + z @ np.linalg.cholesky(V + Q ** 2 * np.eye(5)).T, 0.0, BOX)
                    if name == "pooled":                 # the fingerprint: posterior of the feature coefficients from the residuals at theta_hat
                        F, r = smooth(Xk), Yk - fam.ysim(Xk, th[None])[0]
                        Sg = np.linalg.inv(F.T @ F / sig2 + np.eye(F.shape[1]) / PRIOR)
                        fpm = (Sg @ F.T @ r / sig2, Sg)
                        c, best = max(float(r @ r) / len(r) - sig2, 0.01), None
                        for l in LENGTHS:
                            Kk = c * iso(Xk, Xk, l) + sig2 * np.eye(len(r))
                            L = np.linalg.cholesky(Kk)
                            al = np.linalg.solve(L.T, np.linalg.solve(L, r))
                            ml = -0.5 * float(r @ al) - float(np.log(np.diag(L)).sum())
                            if best is None or ml > best[0]:
                                best = (ml, l, L, al)
                        gp = (Xk, c, best[1], best[2], best[3])
                ll = {}
                for store, th in draws.items():
                    for j, (x, y) in enumerate(zip(xb, yb)):
                        res = y[None] - fam.ysim(x, th)
                        ll[store, "theta", j] = -0.5 * (res * res).sum(1) / told[k] - 0.5 * len(y) * math.log(2.0 * math.pi * told[k])
                        e = res - truth.delta(x, at[k])[None]
                        ll[store, "exact", j] = -0.5 * (e * e).sum(1) / sig2 - 0.5 * len(y) * math.log(2.0 * math.pi * sig2)
                        if store == "pooled":
                            Fx = smooth(x)
                            C = Fx @ fpm[1] @ Fx.T + sig2 * np.eye(len(y))
                            ll[store, "fp", j] = gauss(res - (Fx @ fpm[0])[None], C)
                            ks = gp[1] * iso(x, gp[0], gp[2])
                            u = np.linalg.solve(gp[3], ks.T)
                            Ci = gp[1] * iso(x, x, gp[2]) - u.T @ u + sig2 * np.eye(len(y))
                            ll[store, "fpiso", j] = gauss(res - (ks @ gp[4])[None], Ci)
                            if j == 0 and k == o and back:
                                extra["iso_var"].append(float(np.diag(Ci).mean()))
                            if j == 0 and k == o and back:
                                extra["fp_var"].append(float(np.diag(C).mean())), extra["told"].append(float(told[k]))
                lev[k] = (draws, ll)

            def branch(k, store, ev, j, stay):
                """(log evidence, posterior mean of theta) of batch part j (0: batch 1, 1: batch 2, 2: both) under level k."""
                draws, ll = lev[k]
                th = draws[store]
                if ev.startswith("fp"):
                    kern = "fpiso" if ev.startswith("fpiso") else "fp"
                    rho = float(ev[5:] if ev[2:5] in ("iso", "cut") else ev[2:])
                    a, b = ll[store, kern, j], ll[store, "theta", j]
                    l = a if stay else np.logaddexp(math.log(rho) + a, math.log(1.0 - rho) + b)       # a regime that goes on keeps its error
                else:
                    l = ll[store, ev, j]
                return logsumexp(l) - math.log(len(th)), np.exp(l - logsumexp(l)) @ th

            for arm in ARMS:
                store, ev, wt = arm
                changes, news = s - 1, sum(order[i] not in order[:i] for i in range(1, s))
                pnew = (1.0 + news) / (2.0 + changes) if wt == "count" else 0.5
                others = [k for k in seen if k != p]
                each = (1.0 - pnew) / (15 if wt == "hand15" else max(len(seen) if wt == "hand" else len(others), 1))

                def posterior(ev_):
                    """hypotheses after batch 1 and after batch 2: (log weight, mean, label, birth)"""
                    st1 = branch(p, store, ev_, 0, True)
                    h1 = [(math.log(1 - H) + st1[0], st1[1], "stay", 0)]
                    h1 += [(math.log(H * each) + branch(k, store, ev_, 0, False)[0], branch(k, store, ev_, 0, False)[1], k, 1) for k in others]
                    h1 += [(math.log(H * pnew) + new["b1"], mnew["b1"], "new", 1)]
                    st2 = branch(p, store, ev_, 2, True)
                    h2 = [(2 * math.log(1 - H) + st2[0], st2[1], "stay", 0)]
                    h2 += [(math.log(H * (1 - H) * each) + branch(k, store, ev_, 2, False)[0], branch(k, store, ev_, 2, False)[1], k, 1) for k in others]
                    h2 += [(math.log(H * (1 - H) * pnew) + new["both"], mnew["both"], "new", 1)]
                    h2 += [(math.log((1 - H) * H * each) + st1[0] + branch(k, store, ev_, 1, False)[0], branch(k, store, ev_, 1, False)[1], k, 2) for k in others]
                    h2 += [(math.log((1 - H) * H * pnew) + st1[0] + new["b2"], mnew["b2"], "new", 2)]
                    return h1, h2

                out = []
                if ev.startswith("fpcut"):               # births keep the total mass that theta's evidence gives them, per birth time
                    for hf, ht in zip(posterior(ev.replace("fpcut", "fp")), posterior("theta")):
                        lw, lt = np.array([h[0] for h in hf]), np.array([h[0] for h in ht])
                        births = np.array([h[3] for h in hf])
                        for b in np.unique(births):
                            lw[births == b] += logsumexp(lt[births == b]) - logsumexp(lw[births == b])
                        if (births == 0).any():
                            lw[births == 0] = lt[births == 0]
                        out.append((np.exp(lw - logsumexp(lw)), hf))
                else:
                    for hf in posterior(ev):
                        lw = np.array([h[0] for h in hf])
                        out.append((np.exp(lw - logsumexp(lw)), hf))
                a = acc[arm]
                for j, (w, hyp) in enumerate(out):
                    mean = sum(wi * h[1] for wi, h in zip(w, hyp))
                    right = sum(wi for wi, h in zip(w, hyp) if h[2] == (o if back else "new"))
                    wrong = sum(wi for wi, h in zip(w, hyp) if h[2] not in ("stay", "new", o))
                    stay = sum(wi for wi, h in zip(w, hyp) if h[2] == "stay")
                    asnew = sum(wi for wi, h in zip(w, hyp) if h[2] == "new")
                    se = float(((mean - at[o]) ** 2).mean())
                    if back:
                        a[f"p{j + 1}"].append(right), a[f"w{j + 1}"].append(wrong), a["se_ret"].append(se), a[f"s{j + 1}"].append(stay), a[f"new{j + 1}"].append(asnew)
                    else:
                        a[f"n{j + 1}"].append(right), a["se_first"].append(se)
        print(f"seed {seed} done, {time.process_time() - began:.0f} s", flush=True)
    res = {}
    print(f"\nrows a batch {rows}, {streams} streams from {first}; returns {len(acc[ARMS[0]]['p1'])}, first visits {len(acc[ARMS[0]]['n1'])}")
    print("store  evidence  weights | returns: P(right) b1 b2 | stay b1 b2 | new b1 b2 | wrong b1 b2 | RMSE b1-2 || first visits: P(new) b1 b2 | RMSE b1-2")
    for k in ARMS:
        a = acc[k]
        row = {q: float(np.mean(a[q])) for q in ("p1", "p2", "s1", "s2", "new1", "new2", "w1", "w2", "n1", "n2")}
        row["ret"], row["first"] = math.sqrt(np.mean(a["se_ret"])), math.sqrt(np.mean(a["se_first"]))
        res[" ".join(k)] = row
        print(f"{k[0]:6s} {k[1]:9s} {k[2]:6s} |  {row['p1']:.2f} {row['p2']:.2f} | {row['s1']:.2f} {row['s2']:.2f} | {row['new1']:.2f} {row['new2']:.2f} | {row['w1']:.2f} {row['w2']:.2f} | {row['ret']:.3f} ||"
              f"  {row['n1']:.2f} {row['n2']:.2f} | {row['first']:.3f}")
    print(f"\npredictive variance of a new row under the learned fingerprint of the right level: additive features {np.mean(extra['fp_var']):.3f}, isotropic kernel {np.mean(extra['iso_var']):.3f}; "
          f"as noise: {np.mean(extra['told']):.3f}; noise alone {sig2:.3f}")
    res["fp_var"], res["iso_var"], res["told"] = float(np.mean(extra["fp_var"])), float(np.mean(extra["iso_var"])), float(np.mean(extra["told"]))
    json.dump(res, open(f"/private/tmp/claude-501/s/202570774666/scratchpad/borrow/toyA2_rows{rows}_{first}_{streams}.json", "w"), indent=1)


if __name__ == "__main__":
    main(int(sys.argv[1]), int(sys.argv[2]), int(sys.argv[3]))
