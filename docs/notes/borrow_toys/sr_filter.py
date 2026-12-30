"""Standing rows, round 2 (the version is fixed in method3_gate.md).  One function, three versions:

    sr2   histories weighted by the standing rows alone, with a shift of the visit (tau), a shift of the batch (omega) and a noise sd (sigma) that are all learned from the repeats;
          theta of a return visit from a mixture of three priors (fresh / exact / near), weighted by the evidence of the visit's random rows
    sr0   sr2 with memory off: a change always begins a new regime, theta is always fresh
    sr1   my replica of round 1 (docs/notes/idea3_repeated_inputs.md, section 4): sigma = 0.2 told, tau = omega = 0, hazard 0.02, all rows of a recognised regime pooled (its last 15 batches)

The model of the standing responses of visit v of regime r, P rows:    y_t = m_r + d_v + b_t 1 + e_t,    d_v ~ N(0, tau^2 I),  b_t ~ N(0, omega^2),  e_t ~ N(0, sigma^2 I),  m_r flat.
    stay            N(mean of mu_v given the regime's earlier visits and the visit so far,  S_e + its variance),   S_e = sigma^2 I + omega^2 11'
    return to r     N(m0_r, S_e + tau^2 I + V_r),   m0_r and V_r the generalised least-squares mean of r's visit means and its variance
    new             mean over 256 uniform theta of prod_p N(y_p; f(x_p, theta), working variance + omega^2)          (a plug-in, as in round 1)
The first two are Student's with the degrees of freedom of sigma^2 (sr1: normal).  Variance components, by history, from batches before t only:
    sigma^2    P >= 2: contrasts between standing rows inside visits, with the prior (sd 0.3 worth two repeats);   P = 1: all of the repeat variance (omega cannot be told from sigma)
    omega^2    batch means of the same residuals, less sigma^2 / P, shrunk to 0 by two pseudo-batches
    tau_d^2    variance of the DIFFERENCE of two visits' levels: over completed returns, (difference of visit means)^2 less its noise, with the prior sigma^2 worth one return;  tau^2 = tau_d^2 / 2
Nothing here sees a target, a name or a variance of the generator (sr1 is told sigma, as round 1 was)."""
from __future__ import annotations

import math
import time

import numpy as np
from scipy.special import gammaln, logsumexp

from calib.recall.dim_screen import min_sse
from tools.recall_multi import streams as MS

from sr_core import moments, sample

KEEP, LEAST_W = 24, 1e-6                                 # histories kept; the smallest weight kept
NU0, SD0, NU_OMEGA = 2.0, 0.3, 2.0                       # prior of sigma: worth NU0 repeats at sd SD0; omega^2 shrunk by NU_OMEGA batches
FRESH = 0.05                                             # prior weight of the fresh prior at a return visit
NEW = 256                                                # theta of the new regime's predictive
TOP, LEAST = 2, 0.10                                     # histories that enter the output: at most TOP, each at least LEAST
CAP, RIDGE = 0.25, 0.005 ** 2                            # largest t^2; added to a stored covariance
PSEUDO = 10.0                                            # rows worth of the working variance carried from earlier visits
ROUND1 = dict(sigma=0.2, hazard=0.02, window=15)


def logt(y: np.ndarray, m: np.ndarray, S: np.ndarray, nu) -> float:
    """Multivariate Student density with scale matrix S (nu None: normal)."""
    P, L = len(y), np.linalg.cholesky(S)
    z = np.linalg.solve(L, y - m)
    q, logdet = float(z @ z), 2.0 * float(np.log(np.diag(L)).sum())
    if nu is None:
        return -0.5 * (P * math.log(2.0 * math.pi) + logdet + q)
    return float(gammaln(0.5 * (nu + P)) - gammaln(0.5 * nu)) - 0.5 * P * math.log(nu * math.pi) - 0.5 * logdet - 0.5 * (nu + P) * math.log1p(q / nu)


class History:
    """Visits of a history: n batches, s1 sum of the standing responses [P], s2 sum of their squares, m1 / m2 sum of the batch means and of their squares, reg the regime, start the first batch."""
    __slots__ = ("lw", "n", "s1", "s2", "m1", "m2", "reg", "start", "regimes", "changes")

    def __init__(self, P: int):
        self.lw, self.n, self.s1, self.s2, self.m1, self.m2 = 0.0, np.zeros(0), np.zeros((0, P)), np.zeros(0), np.zeros(0), np.zeros(0)
        self.reg, self.start, self.regimes, self.changes = np.zeros(0, int), np.zeros(0, int), 0, 0

    def child(self, lw: float, y: np.ndarray, t: int, regime) -> "History":
        """regime None: the batch joins the last visit; else it begins a visit of that regime (regime == self.regimes: a new one)."""
        h, ym = History.__new__(History), float(y.mean()) if len(y) else 0.0
        h.lw, h.regimes, h.changes = lw, self.regimes, self.changes
        if regime is None:
            h.n, h.s1, h.s2, h.m1, h.m2, h.reg, h.start = self.n.copy(), self.s1.copy(), self.s2.copy(), self.m1.copy(), self.m2.copy(), self.reg, self.start
            h.n[-1] += 1
            h.s1[-1] += y
            h.s2[-1] += float(y @ y)
            h.m1[-1] += ym
            h.m2[-1] += ym * ym
        else:
            h.n, h.s1, h.s2 = np.append(self.n, 1.0), np.vstack([self.s1, y[None]]), np.append(self.s2, float(y @ y))
            h.m1, h.m2, h.reg, h.start = np.append(self.m1, ym), np.append(self.m2, ym * ym), np.append(self.reg, regime), np.append(self.start, t)
            h.regimes, h.changes = max(self.regimes, regime + 1), self.changes + (len(self.n) > 0)
        return h

    def labels(self, T: int) -> np.ndarray:
        out = np.empty(T, int)
        for v, a in enumerate(self.start):
            out[a:] = self.reg[v]
        return out


class Filter:
    def __init__(self, fam, Xs, Xr, Yr, Ys, version: str = "sr2", seed: int = 0):
        self.fam, self.Xs, self.Xr, self.Yr, self.Ys, self.version, self.seed = fam, Xs, Xr, Yr, Ys, version, seed
        self.T, self.P, self.d = len(Xr), len(Xs), fam.dth
        self.one, self.eye = np.ones((self.P, self.P)), np.eye(self.P)
        self.Fnew = fam.ysim(Xs, np.random.default_rng([4311, seed, 1]).uniform(fam.lo, fam.hi, (NEW, self.d))) if self.P else None
        self.kept, self.vsum, self.vcnt, self.counted, self.rule = {}, 0.0, 0, set(), []
        self.now, self.before = {}, {}                    # theta of this batch's and of the last batch's visits
        self.samples = 0

    # ---- variance components of a history
    def components(self, h: History) -> tuple:
        """(sigma^2, omega^2, tau_d^2, degrees of freedom or None)"""
        if self.version == "sr1":
            return ROUND1["sigma"] ** 2, 0.0, 0.0, None
        P, n = self.P, h.n
        if not len(n):
            return SD0 ** 2, 0.0, SD0 ** 2, NU0
        W, B = h.s2 - (h.s1 ** 2).sum(1) / n, h.m2 - h.m1 ** 2 / n                                    # within the visit: all rows; the batch means
        if P >= 2:
            df = float(((n - 1) * (P - 1)).sum())
            sig2 = (NU0 * SD0 ** 2 + max(float((W - P * B).sum()), 0.0)) / (NU0 + df)
            dfb = float((n - 1).sum())
            om2 = max(float(B.sum()) - dfb * sig2 / P, 0.0) / (dfb + NU_OMEGA)
        else:
            df = float((n - 1).sum())
            sig2, om2 = (NU0 * SD0 ** 2 + max(float(W.sum()), 0.0)) / (NU0 + df), 0.0
        total, terms = P * sig2, float(P)                                                             # tau_d^2: the prior, worth one return
        if self.version == "sr2":
            last = {}
            for v in range(len(n) - 1):                                                               # completed visits only
                r = h.reg[v]
                if r in last:
                    u = last[r]
                    dd = h.s1[v] / n[v] - h.s1[u] / n[u]
                    total += float((dd * dd).sum()) - P * (sig2 + om2) * (1.0 / n[u] + 1.0 / n[v])
                    terms += P
                last[r] = v
        return sig2, om2, max(total, 0.0) / terms + 1e-8, NU0 + df

    def level(self, h: History, visits, Se: np.ndarray, tau2: float) -> tuple:
        """(m0, S0) of a regime's level from the means of the given visits: S0 = tau^2 I + variance of the generalised least-squares mean."""
        L, b = np.zeros((self.P, self.P)), np.zeros(self.P)
        for u in visits:
            Ci = np.linalg.inv(tau2 * self.eye + Se / h.n[u])
            L += Ci
            b += Ci @ (h.s1[u] / h.n[u])
        V = np.linalg.inv(L)
        return V @ b, tau2 * self.eye + V

    def visit_level(self, h: History, v: int, Se: np.ndarray, tau2: float) -> tuple:
        """(posterior mean, posterior variance) of visit v's level given the regime's earlier visits and the visit's own batches."""
        earlier = [u for u in range(v) if h.reg[u] == h.reg[v]] if self.version != "sr0" else []
        Si = np.linalg.inv(Se)
        if earlier:
            m0, S0 = self.level(h, earlier, Se, tau2)
            S0i = np.linalg.inv(S0)
            V = np.linalg.inv(S0i + h.n[v] * Si)
            return V @ (S0i @ m0 + Si @ h.s1[v]), V
        return h.s1[v] / h.n[v], Se / h.n[v]

    # ---- one batch
    def step(self, hs: list, t: int) -> list:
        y, P, out = self.Ys[t], self.P, []
        if not hs:
            return [History(P).child(0.0, y, t, 0)]
        for h in hs:
            sig2, om2, taud2, nu = self.components(h)
            tau2, Se = 0.5 * taud2, sig2 * self.eye + om2 * self.one
            hz = ROUND1["hazard"] if self.version == "sr1" else (1.0 + h.changes) / (19.0 + t)
            m, V = self.visit_level(h, len(h.n) - 1, Se, tau2)
            out.append((h.lw + math.log1p(-hz) + logt(y, m, Se + V, nu), h, None))
            vnew = (max(self.vbar(sig2), sig2) + om2) if self.version != "sr1" else (float(np.mean(self.rule)) if self.rule else ROUND1["sigma"] ** 2)
            lnew = float(logsumexp(-0.5 * ((y[None, :] - self.Fnew) ** 2).sum(1) / vnew)) - math.log(NEW) - 0.5 * P * math.log(2.0 * math.pi * vnew)
            others = [r for r in range(h.regimes) if r != h.reg[-1]] if self.version != "sr0" else []
            out.append((h.lw + math.log(hz * (0.5 if others else 1.0)) + lnew, h, h.regimes))
            for r in others:
                m0, S0 = self.level(h, [u for u in range(len(h.n)) if h.reg[u] == r], Se, tau2)
                out.append((h.lw + math.log(0.5 * hz / len(others)) + logt(y, m0, Se + S0, nu), h, r))
        top = float(logsumexp([o[0] for o in out]))
        out = sorted((o for o in out if o[0] - top > math.log(LEAST_W)), key=lambda o: -o[0])[:KEEP]
        top = float(logsumexp([o[0] for o in out]))
        return [h.child(lw - top, y, t, r) for lw, h, r in out]

    # ---- theta given a history
    def vbar(self, sig2: float) -> float:
        """The working variance carried from completed visits (before the first one: twice the noise)."""
        return (2.0 * sig2 + self.vsum) / (1.0 + self.vcnt)

    def rows(self, h: History, v: int, end: int, comp: tuple) -> tuple:
        """The rows of visit v up to batch `end` for theta: random rows, corrected for the batch shift, and the standing inputs once with the visit's mean response."""
        a, (sig2, om2, taud2, _) = int(h.start[v]), comp
        X, Y, Ysv = self.Xr[a:end + 1].reshape(-1, self.fam.dx), self.Yr[a:end + 1].copy(), self.Ys[a:end + 1]
        if self.P:
            if self.version == "sr2" and self.P >= 2 and om2 > 0.0:
                mu = self.visit_level(h, v, sig2 * self.eye + om2 * self.one, 0.5 * taud2)[0]
                Y -= (self.P * om2 / (self.P * om2 + sig2) * (Ysv - mu[None, :]).mean(1))[:, None]
            X, Y = np.concatenate([X, self.Xs]), np.concatenate([Y.ravel(), Ysv.mean(0)])
        return X, Y.ravel()

    def working(self, X, Y, sig2: float) -> tuple:
        """(the variance of theta's likelihood, the raw mean square of the best fit)"""
        n = len(Y)
        if n <= self.d:
            return max(sig2, self.vbar(sig2)), None
        raw = min_sse(self.fam, X, Y) / (n - self.d)
        return max(sig2, (PSEUDO * self.vbar(sig2) + raw * (n - self.d)) / (PSEUDO + n - self.d)), raw

    def key(self, h: History, v: int, end: int) -> tuple:
        return tuple((int(h.start[u]), int(h.start[u + 1]) - 1 if u < v else end) for u in range(v + 1) if h.reg[u] == h.reg[v])

    def theta(self, h: History, v: int, end: int, comp: tuple) -> tuple:
        """(posterior mean, moments (mean, covariance) of the heaviest component, weights of fresh / exact / near, raw mean square) of visit v with its batches up to `end`."""
        k = self.key(h, v, end)
        for memo in (self.kept, self.now, self.before):
            if k in memo:
                if end < self.t:
                    self.kept[k] = memo[k]
                return memo[k]
        sig2, om2, taud2, _ = comp
        X, Y = self.rows(h, v, end, comp)
        s2, raw = self.working(X, Y, sig2)
        gen = lambda j: np.random.default_rng([4311, self.seed, 2, end, int(h.start[v]), j])
        earlier = [u for u in range(v) if h.reg[u] == h.reg[v]] if self.version == "sr2" else []
        th, w, z = sample(self.fam, X, Y, s2, gen(0))
        self.samples += 1
        parts = [(math.log(FRESH if earlier else 1.0) + z, th, w)]
        share = [1.0, 0.0, 0.0]
        if earlier:
            u, P = earlier[-1], self.P
            mu, Su = self.theta(h, u, int(h.start[u + 1]) - 1, comp)[1]
            nv = float(min(h.n[v], end - int(h.start[v]) + 1))
            yv = self.Ys[int(h.start[v]):end + 1].mean(0)
            dd, sn2 = yv - h.s1[u] / h.n[u], (sig2 + om2) * (1.0 / h.n[u] + 1.0 / nv)
            rho = taud2 / (taud2 + sn2)
            J = self.fam.jacobian(self.Xs, mu[None])[0]
            t2 = min(float(((rho * dd) ** 2 + rho * sn2).sum()) / max(float((J * J).sum()), 1e-12), CAP)
            l0, l1 = -0.5 * float((dd * dd).sum()) / sn2 - 0.5 * P * math.log(sn2), -0.5 * float((dd * dd).sum()) / (sn2 + taud2) - 0.5 * P * math.log(sn2 + taud2)
            pe = 1.0 / (1.0 + math.exp(min(l1 - l0, 700.0)))
            if pe > 0.01:
                th, w, z = sample(self.fam, X, Y, s2, gen(1), prior=(mu, Su))
                parts.append((math.log((1.0 - FRESH) * pe) + z, th, w))
                self.samples += 1
            if pe < 0.99:
                th, w, z = sample(self.fam, X, Y, s2, gen(2), prior=(mu, Su + t2 * np.eye(self.d)))
                parts.append((math.log((1.0 - FRESH) * (1.0 - pe)) + z, th, w))
                self.samples += 1
            share = [0.0, pe, t2]
        lw = np.array([p[0] for p in parts])
        q = np.exp(lw - logsumexp(lw))
        mean = sum(qi * (p[2] @ p[1]) for qi, p in zip(q, parts))
        best = parts[int(np.argmax(q))]
        m, C = moments(best[1], best[2])
        out = (mean, (m, C + RIDGE * np.eye(self.d)), (float(q[0]), share[1], share[2]), raw)
        (self.kept if end < self.t else self.now)[k] = out                                            # a completed visit is kept for good
        return out

    def pooled(self, h: History, t: int) -> np.ndarray:
        """Round 1's theta: all rows of the regime's last 15 batches, the standing inputs once with their mean response, variance by the project's rule."""
        lab = h.labels(t + 1)
        of = np.flatnonzero(lab == lab[t])[-ROUND1["window"]:]
        k = ("pool", tuple(of.tolist()))
        if k not in self.kept:
            X, Y = np.concatenate([self.Xr[of].reshape(-1, self.fam.dx), self.Xs]), np.concatenate([self.Yr[of].ravel(), self.Ys[:t + 1][lab == lab[t]].mean(0)])
            th, w, _ = sample(self.fam, X, Y, MS.noise_rule(self.fam, X, Y, ROUND1["sigma"]), np.random.default_rng([4311, self.seed, 3, t]))
            self.samples += 1
            self.kept = {k: w @ th}                      # only the newest is needed again
        return self.kept[k]

    def run(self) -> dict:
        began, hs = time.process_time(), []
        mean, online, change, diag = np.zeros((self.T, self.d)), np.zeros(self.T, int), np.zeros(self.T, bool), []
        for t in range(self.T):
            self.t, self.before, self.now = t, self.now, {}
            if self.version == "sr1":
                self.rule.append(MS.noise_rule(self.fam, self.Xr[t], self.Yr[t], ROUND1["sigma"]))
            hs = self.step(hs, t)
            w = np.exp(np.array([h.lw for h in hs]))
            use = [i for i in np.argsort(-w)[:TOP] if w[i] >= LEAST] or [int(np.argmax(w))]
            best = hs[use[0]]
            online[t], change[t] = best.reg[-1], best.start[-1] == t
            if self.version == "sr1":
                mean[t] = sum(w[i] * self.pooled(hs[i], t) for i in use) / w[use].sum()
            else:
                comp = self.components(best)
                v = len(best.n) - 1
                if v and best.start[-1] == t and (int(best.start[v - 1]), t - 1) not in self.counted:   # a visit of the best history has just ended: its mean square joins the working variance
                    raw = self.theta(best, v - 1, t - 1, comp)[3]
                    self.counted.add((int(best.start[v - 1]), t - 1))
                    if raw is not None:
                        self.vsum, self.vcnt = self.vsum + max(raw, comp[0]), self.vcnt + 1
                outs = [self.theta(hs[i], len(hs[i].n) - 1, t, self.components(hs[i])) for i in use]
                mean[t] = sum(w[i] * o[0] for i, o in zip(use, outs)) / w[use].sum()
                diag.append((math.sqrt(comp[0]), math.sqrt(comp[1]), math.sqrt(comp[2]), *outs[0][2]))
        best = hs[int(np.argmax([h.lw for h in hs]))]
        return dict(mean=mean, online=online, change=change, labels=best.labels(self.T), diag=np.array(diag), seconds=time.process_time() - began, samples=self.samples, changes=int(best.changes))


def run(data: dict, version: str, seed: int = 0) -> dict:
    return Filter(data["fam"], data["Xs"], data["Xr"], data["Yr"], data["Ys"], version, seed).run()
