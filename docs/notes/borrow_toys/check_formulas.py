"""Small checks of the formulas in method.md.  No stream, no filter; random numbers from seed 41949.

1. Evidence of a return against a new regime in the local linear model: Monte Carlo against the closed forms
       D_theta = 1/2 sum_i [log(1 + s_i) - s_i / (1 + s_i)],   D_fp = D_theta + (n / 2) log(v / v_k)
2. The price of borrowing (Brown and Low's two-point inequality): rows until an estimator that is good at a return can be good at a masked regime too.
3. The delay bound of a capped prior: two basins, exact posterior masses.
4. Learned origin weights: cumulative log loss of the count rule against the best fixed weights.
"""
import math

import numpy as np

g = np.random.default_rng(41949)

# ---------------------------------------------------------------------------------------------------------------- 1
print("1. E log BF(return : new), local linear model, d = 5 parameters; prior of a new regime N(0, tau^2 I), tau^2 = 0.75; row slopes N(0, 0.17)")
print("   v = 0.123 (noise + error as noise), v_k = 0.069 (learned fingerprint), 0.040 (error known)")
d, tau2, slope2, v = 5, 0.75, 0.17, 0.123
for n in (2, 4, 10, 20, 40):
    mc, cf = {"theta": [], 0.069: [], 0.040: []}, {"theta": [], 0.069: [], 0.040: []}
    for _ in range(300):                                  # designs
        J = g.standard_normal((n, d)) * math.sqrt(slope2)
        C = tau2 * J @ J.T + v * np.eye(n)                # covariance of y under "new"
        s = np.linalg.eigvalsh(tau2 * J @ J.T / v)
        s = s[s > 1e-10]
        base = 0.5 * float(np.sum(np.log1p(s) - s / (1.0 + s)))
        L = np.linalg.cholesky(C)
        for vk in ("theta", 0.069, 0.040):
            var = v if vk == "theta" else vk
            r = g.standard_normal((400, n)) * math.sqrt(var)        # residual at the stored theta after the fingerprint is taken off (theta evidence: nothing is taken off)
            lr = -0.5 * (r * r).sum(1) / var - 0.5 * n * math.log(2 * math.pi * var)
            y = r if vk == "theta" else r + g.standard_normal((400, n)) * math.sqrt(v - var)      # what "new" sees: the whole residual, variance v
            u = np.linalg.solve(L, y.T)
            ln = -0.5 * (u * u).sum(0) - np.log(np.diag(L)).sum() - 0.5 * n * math.log(2 * math.pi)
            mc[vk].append(float(np.mean(lr - ln)))
            cf[vk].append(base + (0.0 if vk == "theta" else 0.5 * n * math.log(v / var)))
    print(f"   n = {n:2d}:  theta {np.mean(mc['theta']):6.2f} (formula {np.mean(cf['theta']):6.2f})   fingerprint {np.mean(mc[0.069]):6.2f} ({np.mean(cf[0.069]):6.2f})"
          f"   error known {np.mean(mc[0.040]):6.2f} ({np.mean(cf[0.040]):6.2f})   bound (min(n, d) / 2) log(1 + s_max) = {0.5 * min(n, d) * math.log1p(float(s.max())):5.2f}")

# ---------------------------------------------------------------------------------------------------------------- 2
print("\n2. Brown and Low: risk at a return <= gamma^2  ==>  risk at a regime whose response differs by eps (root mean square) and whose theta is D away >= (D - gamma exp(N eps^2 / (2 sigma^2)))^2")
print("   rows N until the bound is void, D = 1.6, sigma^2 = 0.04:")
for gamma in (0.05, 0.1, 0.2):
    for eps2 in (0.05, 0.006):
        N = 2 * 0.04 * math.log(1.6 / gamma) / eps2
        print(f"   gamma = {gamma:4.2f}, eps^2 = {eps2:5.3f}:  N = {N:6.1f} rows  = {N / 4:5.1f} batches of 4, {N / 20:4.1f} of 20")

# ---------------------------------------------------------------------------------------------------------------- 3
print("\n3. Capped prior, two basins.  Stored basin A, other basin B.  Without borrowing basin A has posterior odds exp(l_t) against B after t batches.")
print("   Borrowing multiplies the odds of A by at most (1 + B) / a.  Return (truth A, l_t = +0.85 t): wrong mass after batch 1.  Masked (truth B, l_t = -rate t): batches until the wrong mass < 0.1.")
for name, adv in (("no borrowing", 0.0), ("cap e^2", 2.0), ("cap e^4", 4.0), ("cap e^6", 6.0), ("present prior, about e^11", 11.0)):
    ret = 1.0 / (1.0 + math.exp(0.85 + adv))
    out = []
    for rate in (0.9, 2.9, 4.5):
        t = 1
        while 1.0 / (1.0 + math.exp(rate * t - adv)) >= 0.1:
            t += 1
        out.append(t)
    print(f"   {name:26s} return: wrong-basin mass {ret:6.4f}   masked: {out[0]:2d} batches at 0.9 nats a batch, {out[1]:2d} at 2.9, {out[2]:2d} at 4.5   (bound: reset's own + adv / rate)")

# ---------------------------------------------------------------------------------------------------------------- 4
print("\n4. Learned origin weights (four kinds), counts with prior 1/2 each, against the best fixed weights in hindsight; S changes")
for name, p in (("nothing returns", (0.5, 0.5, 0.0, 0.0)), ("returns with their error", (0.15, 0.15, 0.0, 0.7)), ("mixed", (0.25, 0.25, 0.25, 0.25))):
    for S in (14, 100):
        reg = []
        for _ in range(2000):
            o = g.choice(4, S, p=p)
            c, loss = np.full(4, 0.5), 0.0
            for k in o:
                loss -= math.log(c[k] / c.sum())
                c[k] += 1.0
            f = np.bincount(o, minlength=4) / S
            best = -sum(S * q * math.log(q) for q in f if q > 0)
            reg.append(loss - best)
        hand = S * sum(q * math.log(q / w) for q, w in zip(p, (0.25, 0.25, 0.5, 0.0)) if q > 0) if p[3] == 0 else float("inf")
        print(f"   {name:24s} S = {S:3d}: regret of the counts {np.mean(reg):5.2f} nats in all (bound 1.5 log S + 2.4 = {1.5 * math.log(S) + 2.4:5.2f});"
              f" the fixed weights 1/4, 1/4, 1/2, 0 lose {hand:6.2f} against the stream's own frequencies")
