"""Toy B (theta returns, the error does not): toyA3 with ONE change of the streams: every VISIT of a level has an error function of its own (v5.33's cell B), so a stored
fingerprint is wrong at every return.  The fingerprint of a level is learned from its LAST visit alone.  Arms: theta evidence; fp with rho fixed; fp with rho counted,
rho = (1 + returns that brought their error) / (2 + returns so far), which here falls with every return.  What follows is toyA3's text.

Toy A3: the ceiling of recognising a returning regime in its first two batches, by store, evidence and prior weights.  No filter is run.

As toyA2, with three changes: the evidence of a NEW regime (uniform prior on the box) is computed by importance sampling around the batch's own least-squares fits (a mixture of the uniform law
and normal laws at up to SIX local minima), because plain quasi-Monte Carlo fails once a batch has many rows; the budget of nats is printed; and one arm has SENTINEL rows.

    store     point | pooled (all earlier visits, least squares, N(theta_hat, V + q^2 I)) | last (last visit alone)
    evidence  theta   the simulator's error is noise with the level's residual variance: the present filter
              exact   the stored level's error function known (variance 0.04): the fingerprint's ceiling
              fp      fingerprint learned from the stored rows with the generator's own 40 additive features (right kernel family); a return is "theta and error" with probability rho,
                      else "theta alone"; a regime that goes on predicts with its own fingerprint
              fpcut   as fp, but stay against change is decided by theta's evidence alone (v5.33's cut)
              fpiso   as fp with an isotropic squared-exponential kernel, its length chosen by marginal likelihood: the wrong family for an additive error
              sent    SENT rows of every batch are at the same inputs in every batch (sentinels); a stored level predicts them from its own earlier responses there (data against data,
                      variance 0.04 (1 + 1 / batches)), the other rows by theta's evidence; the stream is the same with these rows replaced
    weights   hand    change h = 0.1; given a change 1/2 new, 1/(2C) each of the C levels seen; hand15: 15 in place of C; count: P(new | change) = (1 + new) / (2 + changes)
Usage: python toyA3.py first_seed streams rows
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

TAG, LEVELS, VISITS, LENGTH, MOST = 419, 5, 3, 10, 20
RHO = [0.5]                                               # the counted rho of the present change
H, Q, BOX, DRAWS, N_IS, LOCAL, SENT = 0.1, 0.05, 3.0, 1024, 24000, 6, 2
PRIOR = S5.TOTAL / 40.0
LENGTHS = (0.5, 1.0, 2.0, 4.0)
ARMS = [("pooled", "theta", "hand"), ("pooled", "theta", "count"), ("pooled", "fp0.5", "hand"), ("pooled", "fp0.9", "hand"), ("pooled", "fpc", "hand"), ("pooled", "fpc", "count")]


def build(seed: int, d: int = 5):
    """The stream; every visit of a level has its own error function (truths seeded seed, seed + 12, seed + 24: all inside 41900-41949 for seed <= 41911)."""
    if not 41900 <= seed <= 41911:
        raise SystemExit("seeds 41900-41911 only")
    truths = [S5.Truth("C", d, seed + 12 * v) for v in range(VISITS)]
    gen = lambda k: np.random.default_rng([TAG, d, seed, k])
    r, at = gen(3), []
    order = [int(o) for o in MS.visit_order(LEVELS, VISITS, r)]
    while len(at) < LEVELS:
        th = r.uniform(*S5.INSIDE, d)
        if MS.far(th, at, S5.APART) and all(identified(t, th) for t in truths):
            at.append(th)
    r, n = gen(4), LEVELS * VISITS
    X, e = r.random((n * LENGTH, MOST, S5.INPUTS)), r.standard_normal((n * LENGTH, MOST))
    which = [sum(o == q for q in order[:i]) for i, o in enumerate(order)]                     # the visit number of every segment
    Y = np.array([truths[which[t // LENGTH]](X[t], at[order[t // LENGTH]]) for t in range(len(X))]) + S5.NOISE * e
    told = np.array([[variance(t, v) for v in at] for t in truths])                           # [visit, level]
    return truths, np.array(at), order, which, X, Y, told


def fit(truth, X, y, start):
    th, sse = truth.search.locally(X, y, start)
    J = truth.fam.jacobian(X, th[None])[0]
    return th, np.linalg.inv(J.T @ J) * sse / max(len(y) - len(th), 1)


def gauss(r, C):
    L = np.linalg.cholesky(C)
    u = np.linalg.solve(L, r.T)
    return -0.5 * (u * u).sum(0) - np.log(np.diag(L)).sum() - 0.5 * r.shape[1] * math.log(2.0 * math.pi)


def iso(A, B, l):
    return np.exp(-0.5 * ((A * A).sum(1)[:, None] + (B * B).sum(1)[None] - 2.0 * A @ B.T) / l ** 2)


def fresh(fam, x, y, v, g):
    """(log evidence, posterior mean) of a new regime: theta uniform on the box, y ~ N(f(x, theta), v I).  Importance sampling from 0.3 uniform + 0.7 normals at the best local fits."""
    d, comps = fam.dth, []
    for _, th in minima(fam, x, y)[:LOCAL]:
        J = fam.jacobian(x, th[None])[0]
        comps.append((th, np.linalg.cholesky(4.0 * np.linalg.inv(J.T @ J / v + np.eye(d) / (BOX ** 2 / 12.0)))))
    m = N_IS // (len(comps) + 1)
    draws = [g.random((N_IS - m * len(comps), d)) * BOX] + [th + g.standard_normal((m, d)) @ L.T for th, L in comps]
    T = np.concatenate(draws)
    inside = ((T >= 0.0) & (T <= BOX)).all(1)
    lq = [np.where(inside, math.log(0.3) - d * math.log(BOX), -np.inf)]
    for th, L in comps:
        u = np.linalg.solve(L, (T - th).T)
        lq.append(math.log(0.7 / len(comps)) - 0.5 * (u * u).sum(0) - np.log(np.diag(L)).sum() - 0.5 * d * math.log(2.0 * math.pi))
    lq = logsumexp(np.array(lq), 0)
    res = y[None] - fam.ysim(x, np.clip(T, 0.0, BOX))
    lw = np.where(inside, -0.5 * (res * res).sum(1) / v - 0.5 * len(y) * math.log(2.0 * math.pi * v) - d * math.log(BOX) - lq, -np.inf)
    return logsumexp(lw) - math.log(len(T)), np.exp(lw - logsumexp(lw)) @ T


def main(first: int, streams: int, rows: int) -> None:
    acc = {k: dict(p1=[], p2=[], n1=[], n2=[], se_ret=[], se_first=[], w1=[], w2=[], s1=[], s2=[], new1=[], new2=[]) for k in ARMS}
    extra = dict(fp_var=[], told=[], iso_var=[])
    nats = {k: [] for k in ("theta right-stay", "theta right-new", "fp right-stay", "fp right-new")}
    began, sig2 = time.process_time(), S5.NOISE ** 2
    for seed in range(first, first + streams):
        truths, at, order, which, Xr, Yr, told3 = build(seed)
        truth, fam, g = truths[0], truths[0].fam, np.random.default_rng([TAG, seed, 7])
        z = g.standard_normal((DRAWS, 5))
        for s in range(1, len(order)):
            o, p, seen = order[s], order[s - 1], sorted(set(order[:s]))
            t0, back = s * LENGTH, order[s] in order[:s]
            RHO[0] = 1.0 / (2.0 + sum(order[i] in order[:i] for i in range(1, s)))                  # no return so far brought its error
            told = {k: float(told3[max(which[i] for i in range(s) if order[i] == k), k]) for k in seen}          # of the level's last visit
            vnew = float(np.mean([told[k] for k in seen]))
            for kind, X, Y in (("plain", Xr[:, :rows], Yr[:, :rows]),):
                arms = [a for a in ARMS if a[1].startswith("sent") == (kind == "sentinel")]
                xb = [X[t0], X[t0 + 1], np.concatenate([X[t0], X[t0 + 1]])]
                yb = [Y[t0], Y[t0 + 1], np.concatenate([Y[t0], Y[t0 + 1]])]
                fr = [fresh(fam, x, y, vnew, g) for x, y in zip(xb, yb)]
                if kind == "sentinel":                   # a new regime that began with batch 1 predicts the sentinels of batch 2 from those of batch 1: data against data
                    keep = np.r_[np.ones(rows, bool), np.arange(rows) >= SENT]
                    lo, mo = fresh(fam, xb[2][keep], yb[2][keep], vnew, g)
                    dif = yb[1][:SENT] - yb[0][:SENT]
                    fr[2] = (lo - 0.5 * float(dif @ dif) / (2.0 * sig2) - 0.5 * SENT * math.log(2.0 * math.pi * 2.0 * sig2), mo)
                new, mnew = dict(b1=fr[0][0], b2=fr[1][0], both=fr[2][0]), dict(b1=fr[0][1], b2=fr[1][1], both=fr[2][1])
                lev = {}
                for k in seen:
                    visits = [i for i in range(s) if order[i] == k]
                    draws, fpm, gp, sent = dict(point=at[k][None]), None, None, None
                    for name, use in (("pooled", visits), ("last", visits[-1:])):
                        idx = np.concatenate([np.arange(i * LENGTH, (i + 1) * LENGTH) for i in use])
                        Xk, Yk = X[idx].reshape(-1, X.shape[2]), Y[idx].reshape(-1)
                        th, V = fit(truth, Xk, Yk, at[k])
                        draws[name] = np.clip(th + z @ np.linalg.cholesky(V + Q ** 2 * np.eye(5)).T, 0.0, BOX)
                        if name == "pooled":
                            thp = th
                        if name == "last":               # the fingerprint: the last visit's residuals at the pooled theta
                            F, r = smooth(Xk), Yk - fam.ysim(Xk, thp[None])[0]
                            Sg = np.linalg.inv(F.T @ F / sig2 + np.eye(F.shape[1]) / PRIOR)
                            fpm = (Sg @ F.T @ r / sig2, Sg)
                            c, best = max(float(r @ r) / len(r) - sig2, 0.01), None
                            for l in LENGTHS:
                                L = np.linalg.cholesky(c * iso(Xk, Xk, l) + sig2 * np.eye(len(r)))
                                al = np.linalg.solve(L.T, np.linalg.solve(L, r))
                                ml = -0.5 * float(r @ al) - float(np.log(np.diag(L)).sum())
                                if best is None or ml > best[0]:
                                    best = (ml, l, L, al)
                            gp = (Xk, c, best[1], best[2], best[3])
                        if name == "pooled" and kind == "sentinel":
                            sent = (Y[idx][:, :SENT].mean(0), len(idx))                             # the level's mean response at every sentinel, over how many batches
                    ll = {}
                    for store, th in draws.items():
                        for j, (x, y) in enumerate(zip(xb, yb)):
                            res = y[None] - fam.ysim(x, th)
                            ll[store, "theta", j] = -0.5 * (res * res).sum(1) / told[k] - 0.5 * len(y) * math.log(2.0 * math.pi * told[k])
                            if kind == "plain":
                                pass
                            if store == "pooled" and kind == "plain":
                                Fx = smooth(x)
                                C = Fx @ fpm[1] @ Fx.T + sig2 * np.eye(len(y))
                                ll[store, "fp", j] = gauss(res - (Fx @ fpm[0])[None], C)
                                ks = gp[1] * iso(x, gp[0], gp[2])
                                u = np.linalg.solve(gp[3], ks.T)
                                Ci = gp[1] * iso(x, x, gp[2]) - u.T @ u + sig2 * np.eye(len(y))
                                ll[store, "fpiso", j] = gauss(res - (ks @ gp[4])[None], Ci)
                                if j == 0 and k == o and back:
                                    extra["fp_var"].append(float(np.diag(C).mean())), extra["told"].append(float(told[k])), extra["iso_var"].append(float(np.diag(Ci).mean())), extra.setdefault("fp_ms", []).append(float(((res - (Fx @ fpm[0])[None]) ** 2).mean()))
                            if store == "pooled" and kind == "sentinel":
                                free = np.ones(len(y), bool)
                                free[np.arange(len(y)) % rows < SENT] = False                       # in "both" the sentinels are the first SENT rows of each batch
                                f = res[:, free]
                                lf = -0.5 * (f * f).sum(1) / told[k] - 0.5 * free.sum() * math.log(2.0 * math.pi * told[k])
                                ys = y[~free].reshape(-1, SENT)                                    # [batches, sentinels]
                                C = sig2 * np.eye(len(ys)) + sig2 / sent[1]
                                ls = sum(gauss((ys[:, q] - sent[0][q])[None], C)[0] for q in range(SENT))
                                ll[store, "sent", j], ll[store, "senttheta", j] = lf + ls, ll[store, "theta", j]
                    lev[k] = (draws, ll)

                def branch(k, store, ev, j, stay):
                    draws, ll = lev[k]
                    th = draws[store]
                    if ev.startswith("fp"):
                        kern = "fpiso" if ev.startswith("fpiso") else "fp"
                        rho = RHO[0] if ev == "fpc" else float(ev[5:] if ev[2:5] in ("iso", "cut") else ev[2:])
                        a, b = ll[store, kern, j], ll[store, "theta", j]
                        l = a if stay else np.logaddexp(math.log(rho) + a, math.log(1.0 - rho) + b)
                    else:
                        l = ll[store, ev, j]
                    return logsumexp(l) - math.log(len(th)), np.exp(l - logsumexp(l)) @ th

                if back:
                    for name, ev in (("theta", "theta"), ("fp", "fp1.0")):
                        nats[name + " right-stay"].append(branch(o, "pooled", ev, 0, True)[0] - branch(p, "pooled", ev, 0, True)[0])
                        nats[name + " right-new"].append(branch(o, "pooled", ev, 0, True)[0] - new["b1"])
                for arm in arms:
                    store, ev, wt = arm
                    changes, news = s - 1, sum(order[i] not in order[:i] for i in range(1, s))
                    pnew = (1.0 + news) / (2.0 + changes) if wt == "count" else 0.5
                    others = [k for k in seen if k != p]
                    each = (1.0 - pnew) / (15 if wt == "hand15" else max(len(seen) if wt == "hand" else len(others), 1))

                    def posterior(ev_):
                        st1 = branch(p, store, ev_, 0, True)
                        h1 = [(math.log(1 - H) + st1[0], st1[1], "stay", 0)]
                        h1 += [(math.log(H * each) + v[0], v[1], k, 1) for k in others for v in [branch(k, store, ev_, 0, False)]]
                        h1 += [(math.log(H * pnew) + new["b1"], mnew["b1"], "new", 1)]
                        st2 = branch(p, store, ev_, 2, True)
                        h2 = [(2 * math.log(1 - H) + st2[0], st2[1], "stay", 0)]
                        h2 += [(math.log(H * (1 - H) * each) + v[0], v[1], k, 1) for k in others for v in [branch(k, store, ev_, 2, False)]]
                        h2 += [(math.log(H * (1 - H) * pnew) + new["both"], mnew["both"], "new", 1)]
                        h2 += [(math.log((1 - H) * H * each) + st1[0] + v[0], v[1], k, 2) for k in others for v in [branch(k, store, ev_, 1, False)]]
                        h2 += [(math.log((1 - H) * H * pnew) + st1[0] + new["b2"], mnew["b2"], "new", 2)]
                        return h1, h2

                    out = []
                    if ev.startswith("fpcut"):
                        for hf, ht in zip(posterior(ev.replace("fpcut", "fp")), posterior("theta")):
                            lw, lt = np.array([h[0] for h in hf]), np.array([h[0] for h in ht])
                            births = np.array([h[3] for h in hf])
                            for b in np.unique(births):
                                lw[births == b] += logsumexp(lt[births == b]) - logsumexp(lw[births == b])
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
    print(f"mean square of the new rows about the WRONG stored fingerprint: {np.mean(extra['fp_ms']):.3f}")
    print("nats in the first batch of a return, pooled store (mean, sd, 10 % point, median):")
    for k, v in nats.items():
        v = np.array(v)
        print(f"  {k:18s} {v.mean():7.2f} {v.std():6.2f} {np.quantile(v, 0.1):7.2f} {np.median(v):7.2f}")
        res["nats " + k] = [float(v.mean()), float(v.std()), float(np.quantile(v, 0.1)), float(np.median(v))]
    res["fp_var"], res["iso_var"], res["told"] = float(np.mean(extra["fp_var"])), float(np.mean(extra["iso_var"])), float(np.mean(extra["told"]))
    json.dump(res, open(f"/private/tmp/claude-501/s/202570774666/scratchpad/borrow/toyB_rows{rows}_{first}_{streams}.json", "w"), indent=1)


if __name__ == "__main__":
    main(int(sys.argv[1]), int(sys.argv[2]), int(sys.argv[3]))
