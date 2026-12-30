"""Toy E: toyA3 at 4 rows with the referee's corrections.  No filter is run; the TIME of every earlier change is known, nothing else.

Corrected: (1) the importance sampler for a new regime draws exactly the shares whose density it evaluates; (2) theta's mean inside a group has the working likelihood's weights alone, the fingerprint
moves only the group's mass; (3) stores, their membership, the working variance, kernel, nugget and scale of the error come from closed regimes' own rows (best local fit from 256 places), no truth;
(4) the kernel is v5.31's list, isotropic or additive squared exponential, chosen by marginal likelihood on the last four closed regimes, `iso`: the isotropic ones alone; it is made orthogonal to the
simulator's tangent under uniform inputs; archived residuals are taken at the archived estimate, its uncertainty as extra covariance; (5) the group's factor is mean(p_D / L), empty history included.

Cells   R     exact returns, v5.31's additive error
        N     every return moved by one local posterior sd in rms per coordinate, error 85 % products of two inputs (outside every additive function), 15 % additive
Arms    theta   the present kind of filter: mass by the working likelihood; a closed regime joins an entry when the working likelihood gives it P > 1/2 (kinder than the filter's radius of 0.15), pooled rows
        own     as theta, and every group forecasts with its own earlier rows (fingerprint without an archive)
        fm      origins new 1/2, theta alone back 1/4, theta and error back 1/4; a closed regime joins an entry when P(error back) > 1/2
        fmiso   fm with the isotropic kernels alone            tilt   fm, but theta's mean weighted by the fingerprint too (the old toy's way)
Usage: toyE.py cell first_seed streams"""
import json, math, os, sys, time
ON = set(os.environ.get("ON", "").split(","))
import numpy as np
from scipy.special import logsumexp
from scipy.linalg import cho_factor, cho_solve, solve_triangular
from tools.recall_multi import streams as MS
from tools.recall_range import streams as R
from tools.recall_several import streams as S5
from tools.recall_several import forecast as F
from tools.recall_apart.evidence import plug_in
from tools.recall_shared.streams import products

TAG, LEVELS, VISITS, LENGTH, ROWS, D, BOX = 4195, 5, 3, 10, 4, 5, 3.0
H, Q, DRAWS, N_IS, LOCAL = 0.1, 0.05, 1024, 24000, 6
NATS = dict(fm=[], fmiso=[])
ARMS = ("theta", "own", "fm", "fmiso", "tilt")
REF = np.random.default_rng([TAG, 1]).random((300, 8))


class Inter(S5.Truth):
    """S5.Truth with other features: 85 % of the mean square in products of cosines of two inputs."""
    def __init__(self, d, seed):
        g = np.random.default_rng([TAG, seed, 9])
        self.pairs = [(*g.choice(8, 2, replace=False), *g.integers(1, 3, 2)) for _ in range(40)]
        super().__init__("C", d, seed)
        a, b = math.sqrt(0.85 * 80 / 40), math.sqrt(0.15 * 80 / 40)          # 80 coefficients of equal size: 40 products, 40 additive
        self.scale = np.r_[np.full(40, a), np.full(40, b)]
        n, r = 80, np.random.default_rng([TAG, seed, 10])
        self.beta = r.standard_normal(n) * math.sqrt(S5.SHARE * S5.TOTAL / n) * self.scale
        self.A = r.standard_normal((n, S5.COSINES)) * math.sqrt((1 - S5.SHARE) * S5.TOTAL / n * 2 / S5.COSINES) * self.scale[:, None]
        self.P = self.features(self.X); self.kept = {}

    def features(self, X):
        P = S5.smooth(X)
        return P if not hasattr(self, "scale") else np.concatenate([products(X, self.pairs), P], 1)


def build(cell, seed):
    if not 41950 <= seed <= 41999: raise SystemExit("seeds")
    truth = Inter(D, seed) if cell == "N" else S5.Truth("C", D, seed)
    g = lambda k: np.random.default_rng([TAG, seed, k])
    r = g(4); n = LEVELS * VISITS
    X, e = r.random((n * LENGTH, ROWS, 8)), r.standard_normal((n * LENGTH, ROWS))
    r, again = g(3), 0
    while True:
        order, first = [int(o) for o in MS.visit_order(LEVELS, VISITS, r)], []
        while len(first) < LEVELS:
            th = r.uniform(*S5.INSIDE, D)
            if MS.far(th, first, S5.APART) and R.identified(truth, th): first.append(th)
        at, now, ok = [], [[v] for v in first], True
        for i, o in enumerate(order):
            if cell in "NM" and o in order[:i]:
                j = max(k for k in range(i) if order[k] == o)
                dr = dict(directions=0)
                new = R.moved(truth, now[o][-1], X[j * LENGTH:(j + 1) * LENGTH].reshape(-1, 8), math.sqrt(D), [v for q in range(LEVELS) if q != o for v in now[q]], r, dr)
                if new is None: ok = False; break
                now[o].append(new)
            at.append(now[o][-1])
        if ok: break
    at = np.array(at)
    Y = np.array([truth(X[t], at[t // LENGTH]) for t in range(n * LENGTH)]) + S5.NOISE * e
    return truth, at, order, X, Y


class Gen:
    nugget, form, length = 0.04 / 0.09, "gen", 0.0
    def __call__(self, A, B): return S5.smooth(A) @ S5.smooth(B).T / 40


class Own:
    nugget, form, length = 0.04 / 0.09, "own", 0.0
    def __init__(self, t): self.f = lambda A: t.features(A) * t.scale; self.c = float((self.f(REF) ** 2).sum(1).mean())
    def __call__(self, A, B): return self.f(A) @ self.f(B).T / self.c


class Err:
    """The error's Gaussian process: kernel, nugget, tau2; `at(theta)`: orthogonal to the tangent there."""
    def __init__(self, kernel, tau2): self.k, self.t2 = kernel, tau2; self.Z = kernel(REF, REF)
    def at(self, fam, th):
        if "notan" in ON: return self.k
        J = fam.jacobian(REF, th[None])[0] / len(REF)
        Hm = J.T @ self.Z @ J
        G = J @ np.linalg.inv(Hm + 1e-8 * np.trace(Hm) * np.eye(D))
        def K(A, B):
            return self.k(A, B) - (self.k(A, REF) @ G) @ (self.k(B, REF) @ J).T
        return K


def forecast(err, K, x, res, parts):
    """log N of the residuals res [draws, n] given parts [(X, residuals [draws or 1, m], extra covariance or None)]"""
    n = len(x); C = K(x, x) + err.k.nugget * np.eye(n)
    if parts:
        Xd = np.concatenate([p[0] for p in parts]); m = max(len(p[1]) for p in parts)
        rd = np.concatenate([np.broadcast_to(p[1], (m, p[1].shape[1])) for p in parts], 1)
        Kd = K(Xd, Xd) + err.k.nugget * np.eye(len(Xd)); i = 0
        for p in parts:
            j = i + len(p[0])
            if p[2] is not None: Kd[i:j, i:j] += p[2] / err.t2
            i = j
        A = cho_solve(cho_factor(Kd + 1e-9 * np.eye(len(Kd)), lower=True), K(Xd, x)).T
        C = C - A @ K(Xd, x); res = res - rd @ A.T
    L = np.linalg.cholesky(0.5 * (C + C.T) + 1e-9 * np.eye(n))
    u = solve_triangular(L, res.T, lower=True)
    return -0.5 * (u * u).sum(0) / err.t2 - np.log(np.diag(L)).sum() - 0.5 * n * math.log(2 * math.pi * err.t2)


def working(res, v): return -0.5 * (res * res).sum(1) / v - 0.5 * res.shape[1] * math.log(2 * math.pi * v)


def fit(truth, X, y, start=None):
    th = R.minima(truth.fam, X, y)[0][1] if start is None else start
    th, sse = truth.search.locally(X, y, th)
    s2 = max(sse / (len(y) - D), 0.04)
    J = truth.fam.jacobian(X, th[None])[0]
    return th, s2 * np.linalg.inv(J.T @ J + 1e-6 * np.eye(D)), s2


def fresh(fam, x, y, v, g):
    """draws and log a (prior over proposal) of a new regime; the shares drawn ARE the density's."""
    comps = []
    for _, th in R.minima(fam, x, y)[:LOCAL]:
        J = fam.jacobian(x, th[None])[0]
        comps.append((th, np.linalg.cholesky(4 * np.linalg.inv(J.T @ J / v + np.eye(D) / (BOX ** 2 / 12)))))
    m = int(round(0.7 * N_IS / len(comps))); u0 = N_IS - m * len(comps)
    T = np.concatenate([g.random((u0, D)) * BOX] + [th + g.standard_normal((m, D)) @ L.T for th, L in comps])
    inside = ((T >= 0) & (T <= BOX)).all(1); lq = [np.full(len(T), math.log(u0 / N_IS) - D * math.log(BOX))]
    for th, L in comps:
        u = np.linalg.solve(L, (T - th).T)
        lq.append(math.log(m / N_IS) - 0.5 * (u * u).sum(0) - np.log(np.diag(L)).sum() - 0.5 * D * math.log(2 * math.pi))
    T, lq = T[inside], logsumexp(np.array(lq), 0)[inside]
    return T, -D * math.log(BOX) - lq - math.log(N_IS)


def thin(T, la, logL, g, n=2048):
    """equal draws of the working posterior, and the log of its mass"""
    lw = la + logL; s = logsumexp(lw)
    return np.searchsorted(np.cumsum(np.exp(lw - s)), (g.random() + np.arange(n)) / n).clip(0, len(T) - 1), s


lme = lambda v: logsumexp(v) - math.log(len(v))


def main(cell, first, streams):
    out, began = {a: [] for a in ARMS}, time.process_time()
    kern, rec = [], {a: [] for a in ARMS}
    for seed in range(first, first + streams):
        truth, at, order, X, Y = build(cell, seed)
        fam, g = truth.fam, np.random.default_rng([TAG, seed, 7])
        rows = lambda i: (X[i * LENGTH:(i + 1) * LENGTH].reshape(-1, 8), Y[i * LENGTH:(i + 1) * LENGTH].ravel())
        fits, z = [fit(truth, *rows(i)) for i in range(len(order))], g.standard_normal((DRAWS, D))
        store = dict(theta=[], fm=[], fmiso=[])          # entries: dict(vis, th, V)
        se = {a: [] for a in ARMS}
        told = {o: R.variance(truth, at[order.index(o)]) for o in set(order)}
        errs = {}

        def entry(vis):
            XX, yy = np.concatenate([rows(i)[0] for i in vis]), np.concatenate([rows(i)[1] for i in vis])
            th, V, s2 = fits[vis[0]] if len(vis) == 1 else fit(truth, XX, yy, np.mean([fits[i][0] for i in vis], 0))
            J = fam.jacobian(XX, th[None])[0]
            return dict(vis=vis, th=th, V=V, X=XX, r=yy - fam.ysim(XX, th[None])[0], C=J @ V @ J.T)

        def close(i, which, v):
            if "member" in ON:
                S = store[which]; k = [j for j, e in enumerate(S) if order[e["vis"][0]] == order[i]]
                if k: S[k[0]] = entry(S[k[0]]["vis"] + [i]); return k[0]
                S.append(entry([i])); return len(S) - 1
            S, (th, V, _), (Xi, yi) = store[which], fits[i], rows(i)
            if S and (which in errs or which == "theta"):
                fpc = which != "theta"; err, lw = errs[which] if fpc else None, []
                def group(m0, V0, parts, la):            # working evidence of all rows x the forecasts' factor, theta near m0
                    if V0 is None: T, l0 = th + z[:256] @ np.linalg.cholesky(V).T, None; ev = -0.5 * 0 + 0.5 * D * math.log(2 * math.pi) + 0.5 * np.linalg.slogdet(V)[1] - D * math.log(BOX)
                    else:
                        W = V0 + Q ** 2 * np.eye(D); C = V + W; dm = th - m0
                        ev = 0.5 * np.linalg.slogdet(V)[1] - 0.5 * np.linalg.slogdet(C)[1] - 0.5 * dm @ np.linalg.solve(C, dm)
                        P = np.linalg.inv(np.linalg.inv(V) + np.linalg.inv(W)); m1 = P @ (np.linalg.solve(V, th) + np.linalg.solve(W, m0)); T = m1 + z[:256] @ np.linalg.cholesky(0.5 * (P + P.T)).T
                    T = np.clip(T, 0, BOX); res = yi[None] - fam.ysim(Xi, T); L = working(res, v)
                    ev += float(working((yi - fam.ysim(Xi, th[None])[0])[None], v)[0])
                    if not fpc: return [la + ev, -np.inf][:len(parts)] if len(parts) == 1 else [-np.inf, la + math.log(2.0) + ev]
                    K = err.at(fam, T.mean(0))
                    return [la + ev + lme(forecast(err, K, Xi, res, p) - L) for p in parts]
                lw += group(None, None, [[]], math.log(0.5))
                for e in S: lw += group(e["th"], e["V"], [[], [(e["X"], e["r"][None], e["C"])]], math.log(0.25 / len(S)))
                k = int(np.argmax(lw))
                P = np.exp(np.array(lw) - logsumexp(lw))
                if k and k % 2 == 0 and P[k] >= 0.5:
                    j = k // 2 - 1; S[j] = entry(S[j]["vis"] + [i]); return j
            S.append(entry([i])); return len(S) - 1

        cur = {}
        for s in range(1, len(order)):
            v = float(np.mean([f[2] for f in fits[:s]]))
            last = range(max(0, s - 4), s)
            sets = [(rows(i)[0], rows(i)[1] - fam.ysim(rows(i)[0], fits[i][0][None])[0]) for i in last]
            best, iso = F.choose(sets)
            errs["fm"], errs["fmiso"] = Err(best, plug_in(best, sets)), Err(iso, plug_in(iso, sets)); kern.append((best.form, best.length, best.nugget))
            if "gen" in ON: errs["fm"] = Err(Gen() if cell != "N" else Own(truth), 0.09)
            if "told" in ON: v = float(np.mean([told[order[i]] for i in range(s)]))
            for w in store: cur[w] = close(s - 1, w, v)
            t0 = s * LENGTH; x1, y1, x2, y2 = X[t0], Y[t0], X[t0 + 1], Y[t0 + 1]
            fr = {}
            for key, (xx, yy) in dict(b1=(x1, y1), b2=(x2, y2), both=(np.r_[x1, x2], np.r_[y1, y2])).items():
                T, la = fresh(fam, xx, yy, v, g); L = working(yy[None] - fam.ysim(xx, T), v); i, m = thin(T, la, L, g); fr[key] = (T[i], m, T[i].mean(0))
            back = order[s] in order[:s]
            for arm in ARMS:
                w = {"own": "theta", "tilt": "fm"}.get(arm, arm); S, e0 = store[w], cur[w]
                err = errs["fmiso" if arm == "fmiso" else "fm"]; fp = arm != "theta"
                hyp1, hyp2 = [], []                      # (log mass, mean, name)
                def add(T, la1, m12, name, parts1, parts2, lp, births, tilt=arm == "tilt"):
                    """a group: T equal draws of its prior (la1 None) with b1, b2; parts: lists of earlier rows for either kind of origin, lp their log priors"""
                    r1, r2 = y1[None] - fam.ysim(x1, T), y2[None] - fam.ysim(x2, T); L1, L2 = working(r1, v), working(r2, v)
                    K = err.at(fam, T.mean(0)) if fp else None
                    def two(p):
                        """(log F1, log F2) and densities"""
                        P1 = forecast(err, K, x1, r1, p); own = p + [(x1, r1, None)]
                        P2 = forecast(err, K, x2, r2, own); return P1, P2
                    M1, M2, MB = lme(L1), lme(L1 + L2), lme(L2)
                    w1, w2, wb = L1, L1 + L2, L2
                    if fp:
                        a1, a2, ab = [], [], []
                        for p, l in zip(parts1, lp):
                            P1, P2 = two(p)
                            if arm in ("fm", "fmiso") and name == order[s] and p: NATS[arm].append(logsumexp(P1) - logsumexp(L1))
                            f1 = logsumexp(P1) - logsumexp(L1); f2 = logsumexp(w2 + P2 - L2) - logsumexp(w2)
                            a1.append(l + f1), a2.append(l + f1 + f2); ab.append(l + logsumexp(forecast(err, K, x2, r2, p)) - logsumexp(L2))
                            if tilt and p is parts1[-1]: w1, w2, wb = P1, P1 + P2, forecast(err, K, x2, r2, p)
                        F1, F2, FB = logsumexp(a1), logsumexp(a2), logsumexp(ab)
                    else: F1 = F2 = FB = 0.0
                    mean = lambda w: np.exp(w - logsumexp(w)) @ T
                    return (M1 + F1, mean(w1)), (M2 + F2, mean(w2)), (MB + FB, mean(wb))
                e = S[e0]; Xo, yo = rows(s - 1)
                Ts = np.clip(e["th"] + z @ np.linalg.cholesky(e["V"] + 1e-8 * np.eye(D)).T, 0, BOX)
                parts = [[(Xo, yo[None] - fam.ysim(Xo, Ts), None)]]
                if arm in ("fm", "fmiso", "tilt") and len(e["vis"]) > 1:
                    old = entry([i for i in e["vis"] if i != s - 1]); parts = [parts[0] + [(old["X"], old["r"][None], old["C"])]]
                st1, st2, _ = add(Ts, None, None, "stay", parts, None, [0.0], 0)
                hyp1.append((math.log(1 - H) + st1[0], st1[1], "stay")); hyp2.append((2 * math.log(1 - H) + st2[0], st2[1], "stay"))
                C = len(S)
                for k, e in enumerate(S):
                    if k == e0: continue
                    Tk = np.clip(e["th"] + z @ np.linalg.cholesky(e["V"] + Q ** 2 * np.eye(D)).T, 0, BOX)
                    if arm in ("theta", "own"): P, lp = [[]], [0.0]
                    else: P, lp = [[], [(e["X"], e["r"][None], e["C"])]], [math.log(0.5)] * 2
                    a, b, c = add(Tk, None, None, order[e["vis"][0]], P, None, lp, 1); each = math.log(H * 0.5 / C); vis = {order[i] for i in e["vis"]}
                    name = "right" if order[s] in vis else "wrong"
                    hyp1.append((each + a[0], a[1], name)); hyp2.append((math.log(1 - H) + each + b[0], b[1], name)); hyp2.append((math.log(1 - H) + each + st1[0] + c[0], c[1], name))
                def new(key, xs):
                    T, m, mean = fr[key]
                    if not fp: return m, mean
                    K = err.at(fam, T[len(T) // 2]); f, own, lw = 0.0, [], 0
                    for xx, yy in xs:
                        r = yy[None] - fam.ysim(xx, T); p = forecast(err, K, xx, r, own) - working(r, v); f += lme(p); own = own + [(xx, r, None)]
                    return m + f, mean
                n1, nb, n2 = new("b1", [(x1, y1)]), new("both", [(x1, y1), (x2, y2)]), new("b2", [(x2, y2)]); c = math.log(H * 0.5)
                hyp1.append((c + n1[0], n1[1], "new")); hyp2.append((math.log(1 - H) + c + nb[0], nb[1], "new")); hyp2.append((math.log(1 - H) + c + st1[0] + n2[0], n2[1], "new"))
                row = []
                for hy in (hyp1, hyp2):
                    l = np.array([q[0] for q in hy]); w_ = np.exp(l - logsumexp(l)); mean = sum(a * q[1] for a, q in zip(w_, hy))
                    row.append((float(((mean - at[s]) ** 2).mean()), *(float(sum(a for a, q in zip(w_, hy) if q[2] == nm)) for nm in ("right", "stay", "new", "wrong"))))
                se[arm].append((back, row))
        for a in ARMS: out[a].append(se[a])
        print(seed, {w: len(S) for w, S in store.items()}, f"{time.process_time() - began:.0f} s", *(f"{a} {math.sqrt(np.mean([r[0] for b, q in se[a] if b for r in q])):.3f}" for a in ARMS), flush=True)
        json.dump(dict(out=out, kern=kern), open(f"/private/tmp/claude-501/s/202570774666/scratchpad/v541/toyE_{cell}_{first}_{'-'.join(sorted(ON))}.json", "w"))
    show(out)


def show(out):
    print({k: np.round([np.mean(v), np.median(v), np.std(v)], 2).tolist() for k, v in NATS.items()})
    rng = np.random.default_rng(0)
    per = {a: {b: np.array([[np.mean([r[0] for bb, q in st if bb == b for r in q])] for st in out[a]])[:, 0] for b in (True, False)} for a in out}
    for a in out:
        f = lambda b, j, i: np.mean([q[j][i] for st in out[a] for bb, q in st if bb == b])
        print(f"{a:6s} RET {math.sqrt(per[a][True].mean()):.3f} | right {f(True,0,1):.2f} {f(True,1,1):.2f} stay {f(True,0,2):.2f} {f(True,1,2):.2f} new {f(True,0,3):.2f} {f(True,1,3):.2f} wrong {f(True,0,4):.2f} {f(True,1,4):.2f} || FIRST {math.sqrt(per[a][False].mean()):.3f} P(new) {f(False,0,3):.2f} {f(False,1,3):.2f}")
    for a, b in (("fm", "theta"), ("fmiso", "theta"), ("own", "theta"), ("fm", "own"), ("tilt", "theta")):
        for w, nm in ((True, "RET"), (False, "FIRST")):
            d = 0.5 * np.log(per[a][w] / per[b][w]); se_ = d.std(ddof=1) / math.sqrt(len(d))
            print(f"{nm} {a}/{b}: pooled {math.sqrt(per[a][w].mean() / per[b][w].mean()):.3f}, geometric mean {math.exp(d.mean()):.3f} [{math.exp(d.mean() - 2.1 * se_):.3f}, {math.exp(d.mean() + 2.1 * se_):.3f}]")


if __name__ == "__main__":
    main(sys.argv[1], int(sys.argv[2]), int(sys.argv[3]))
