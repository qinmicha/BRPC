"""Toy A: how well can the right stored regime be recognised in the first batches of a return when the store is as good as it can be?

No filter is run.  For every true change of a synthetic stream (v5.31's simulator and error function, 5 parameters, own seeds 41900-41949, own draws) the exact posterior over
    stay | return to stored level k | new (uniform on the box)
is computed after the first and after the second batch, for stores of different quality and for two kinds of evidence:
    store "point"   every visited level known exactly (the ceiling)
    store "pooled"  N(theta_hat, V + q^2 I) from the least-squares fit to ALL rows of the level's earlier visits (clean: true change points)
    store "last"    the same from the rows of the level's LAST visit alone (a frozen store)
    evidence "theta"     the simulator's error is noise of the level's known residual variance (noise + mean delta^2)
    evidence "response"  the stored level's error function is known exactly and subtracted, variance 0.04 (the ceiling of borrowing the discrepancy for recognition)
Prior: change with h = 0.1 a batch; given a change 1/2 new, 1/(2C) each stored level, C = levels visited (C15: the same with 15 in the denominator, an inflated archive).
Printed: P(right level) after batch 1 and 2 at returns, P(new) at first visits, RMSE of the posterior mean of theta (box units) in these batches, and the budget of nats.
Usage: python toyA.py first_seed streams rows
"""
from __future__ import annotations

import json
import math
import sys
import time

import numpy as np
from scipy.special import logsumexp
from scipy.stats import qmc

from tools.recall_multi import streams as MS
from tools.recall_range.streams import identified, variance
from tools.recall_several import streams as S5

TAG, LEVELS, VISITS, LENGTH, MOST = 419, 5, 3, 10, 20
H, Q, BOX, DRAWS, POINTS = 0.1, 0.05, 3.0, 1024, 2 ** 17


def build(seed: int, d: int = 5):
    if not 41900 <= seed <= 41949:
        raise SystemExit("seeds 41900-41949 only")
    truth = S5.Truth("C", d, seed)
    gen = lambda k: np.random.default_rng([TAG, d, seed, k])
    r, at = gen(3), []
    order = [int(o) for o in MS.visit_order(LEVELS, VISITS, r)]
    while len(at) < LEVELS:
        th = r.uniform(*S5.INSIDE, d)
        if MS.far(th, at, S5.APART) and identified(truth, th):
            at.append(th)
    r, n = gen(4), LEVELS * VISITS
    X, e = r.random((n * LENGTH, MOST, S5.INPUTS)), r.standard_normal((n * LENGTH, MOST))
    level = np.repeat(order, LENGTH)
    th = np.array(at)[level]
    clean = np.array([truth(x, v) for x, v in zip(X, th)])
    return truth, np.array(at), order, X, clean + S5.NOISE * e, np.array([variance(truth, v) for v in at])


def loglik(fam, X, y, TH, v):
    """log N(y; f(X, TH), v I) [M]"""
    r = y[None] - fam.ysim(X, TH)
    return -0.5 * (r * r).sum(1) / v - 0.5 * len(y) * math.log(2.0 * math.pi * v)


def fit(truth, X, y, start):
    """(theta_hat, covariance) of the least-squares fit next to start."""
    th, sse = truth.search.locally(X, y, start)
    J = truth.fam.jacobian(X, th[None])[0]
    return th, np.linalg.inv(J.T @ J) * sse / max(len(y) - len(th), 1)


def main(first: int, streams: int, rows: int) -> None:
    sob = qmc.Sobol(5, seed=TAG).random(POINTS) * BOX
    names = [(s, e, c) for s in ("point", "pooled", "last") for e in ("theta", "response") for c in ("C", "C15")]
    acc = {k: dict(p1=[], p2=[], n1=[], n2=[], se_ret=[], se_first=[], w1=[], w2=[]) for k in names}
    nats = dict(right_stay=[], right_new=[], wrong_right=[], occam_pooled=[], occam_last=[])
    began = time.process_time()
    for seed in range(first, first + streams):
        truth, at, order, X, Y, told = build(seed)
        fam, g = truth.fam, np.random.default_rng([TAG, seed, 7])
        X, Y = X[:, :rows], Y[:, :rows]
        z = g.standard_normal((DRAWS, 5))
        for s in range(1, len(order)):
            o, p, seen = order[s], order[s - 1], sorted(set(order[:s]))
            t0, back = s * LENGTH, order[s] in order[:s]
            stores = {}
            for k in seen:                               # the stores of every visited level, as draws
                visits = [i for i in range(s) if order[i] == k]
                out = dict(point=at[k][None].repeat(1, 0))
                for name, use in (("pooled", visits), ("last", visits[-1:])):
                    idx = np.concatenate([np.arange(i * LENGTH, (i + 1) * LENGTH) for i in use])
                    th, V = fit(truth, X[idx].reshape(-1, X.shape[2]), Y[idx].reshape(-1), at[k])
                    L = np.linalg.cholesky(V + Q ** 2 * np.eye(5))
                    out[name] = np.clip(th + z @ L.T, 0.0, BOX)
                stores[k] = out
            vnew = float(np.mean(told[seen]))
            b = [(X[t0 + j], Y[t0 + j]) for j in range(2)]
            lu = [loglik(fam, x, y, sob, vnew) for x, y in b]                                    # the new regime, uniform prior
            new1, new12, new2 = logsumexp(lu[0]) - math.log(POINTS), logsumexp(lu[0] + lu[1]) - math.log(POINTS), logsumexp(lu[1]) - math.log(POINTS)
            wu1, wu12, wu2 = (np.exp(v - logsumexp(v)) @ sob for v in (lu[0], lu[0] + lu[1], lu[1]))
            for store, ev, c in names:
                C = len(seen) if c == "C" else 15
                lk, mk = {}, {}
                for k in seen:                           # log evidence of batch 1, of both, of batch 2 alone; posterior means given each
                    th = stores[k][store]
                    d_k = [truth.delta(x, at[k]) if ev == "response" else 0.0 for x, _ in b]
                    v = S5.NOISE ** 2 if ev == "response" else told[k]
                    l = [loglik(fam, x, y - dk, th, v) for (x, y), dk in zip(b, d_k)]
                    lk[k] = (logsumexp(l[0]) - math.log(len(th)), logsumexp(l[0] + l[1]) - math.log(len(th)), logsumexp(l[1]) - math.log(len(th)))
                    mk[k] = tuple(np.exp(u - logsumexp(u)) @ th for u in (l[0], l[0] + l[1], l[1]))
                # after batch 1
                hyp = [(math.log(1 - H) + lk[p][0], mk[p][0], "stay")]
                hyp += [(math.log(H / (2 * C)) + lk[k][0], mk[k][0], k) for k in seen if k != p]
                hyp += [(math.log(H / 2) + new1, wu1, "new")]
                w = np.exp(np.array([h[0] for h in hyp]) - logsumexp([h[0] for h in hyp]))
                mean1 = sum(wi * h[1] for wi, h in zip(w, hyp))
                right1 = sum(wi for wi, h in zip(w, hyp) if h[2] == (o if back else "new"))
                wrong1 = sum(wi for wi, h in zip(w, hyp) if h[2] not in ("stay", "new", o))
                # after batch 2: change at batch 1, at batch 2, or not at all
                hyp = [(2 * math.log(1 - H) + lk[p][1], mk[p][1], "stay")]
                hyp += [(math.log(H * (1 - H) / (2 * C)) + lk[k][1], mk[k][1], k) for k in seen if k != p]
                hyp += [(math.log(H * (1 - H) / 2) + new12, wu12, "new")]
                hyp += [(math.log((1 - H) * H / (2 * C)) + lk[p][0] + lk[k][2], mk[k][2], k) for k in seen if k != p]
                hyp += [(math.log((1 - H) * H / 2) + lk[p][0] + new2, wu2, "new")]
                w = np.exp(np.array([h[0] for h in hyp]) - logsumexp([h[0] for h in hyp]))
                mean2 = sum(wi * h[1] for wi, h in zip(w, hyp))
                right2 = sum(wi for wi, h in zip(w, hyp) if h[2] == (o if back else "new"))
                wrong2 = sum(wi for wi, h in zip(w, hyp) if h[2] not in ("stay", "new", o))
                a = acc[(store, ev, c)]
                se = [float(((m - at[o]) ** 2).mean()) for m in (mean1, mean2)]
                if back:
                    a["p1"].append(right1), a["p2"].append(right2), a["se_ret"].extend(se), a["w1"].append(wrong1), a["w2"].append(wrong2)
                else:
                    a["n1"].append(right1), a["n2"].append(right2), a["se_first"].extend(se)
                if back and (store, ev, c) == ("point", "theta", "C"):
                    nats["right_stay"].append(lk[o][0] - lk[p][0]), nats["right_new"].append(lk[o][0] - new1)
                    nats["wrong_right"].append(max(lk[k][0] for k in seen if k not in (o, p)) - lk[o][0] if len(seen) > 2 else np.nan)
                if back and ev == "theta" and c == "C" and store in ("pooled", "last"):
                    nats["occam_" + store].append(lk[o][0] - loglik(fam, b[0][0], b[0][1], at[o][None], told[o])[0])
        print(f"seed {seed} done, {time.process_time() - began:.0f} s", flush=True)
    out = {}
    print(f"\nrows a batch {rows}, {streams} streams from {first}; returns {len(acc[names[0]]['p1'])}, first visits {len(acc[names[0]]['n1'])}")
    print("store   evidence  archive | returns: P(right) b1  b2 | P(wrong level) b1 b2 | RMSE b1-2 | first visits: P(new) b1  b2 | RMSE b1-2")
    for k in names:
        a = acc[k]
        row = dict(p1=np.mean(a["p1"]), p2=np.mean(a["p2"]), w1=np.mean(a["w1"]), w2=np.mean(a["w2"]), ret=math.sqrt(np.mean(a["se_ret"])), n1=np.mean(a["n1"]), n2=np.mean(a["n2"]),
                   first=math.sqrt(np.mean(a["se_first"])))
        out[" ".join(k)] = row
        print(f"{k[0]:7s} {k[1]:9s} {k[2]:7s} |  {row['p1']:.3f}  {row['p2']:.3f}        |  {row['w1']:.3f} {row['w2']:.3f}      |  {row['ret']:.3f}    |   {row['n1']:.3f}  {row['n2']:.3f}          |  {row['first']:.3f}")
    print("\nnats in the first batch of a return (mean, sd, 10 % and 90 % points):")
    for k, v in nats.items():
        v = np.array(v, float)
        v = v[np.isfinite(v)]
        print(f"  {k:13s} {v.mean():7.2f} {v.std():6.2f} {np.quantile(v, 0.1):7.2f} {np.quantile(v, 0.9):7.2f}")
        out["nats " + k] = [float(v.mean()), float(v.std()), float(np.quantile(v, 0.1)), float(np.quantile(v, 0.9))]
    json.dump(out, open(f"/private/tmp/claude-501/s/202570774666/scratchpad/borrow/toyA_rows{rows}_{first}_{streams}.json", "w"), indent=1)


if __name__ == "__main__":
    main(int(sys.argv[1]), int(sys.argv[2]), int(sys.argv[3]))
