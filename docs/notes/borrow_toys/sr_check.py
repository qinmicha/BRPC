"""Checks of the standing-rows filter before the gate cells run (development seeds 43190-43199 only).

(a) histories: on the first 6 batches, with the variance components held fixed, the filter's weights over ALL histories (nothing pruned) equal a brute force that shares no bookkeeping with it:
    every history is scored from its labels alone, and the density of a batch given the earlier batches of its regime is the conditional of ONE joint normal law of that regime's standing
    responses (level with variance 1e8 in place of the flat prior), not the filter's formulas.  Then the same with pruning to 24: the kept histories carry the same relative weights.
(b) theta: the guided sample with a normal prior against a quadrature on a 700 x 700 grid in two parameters: evidence within 5 %, mean within 0.02; the same without a prior.
(c) no look-ahead: the output up to batch 25 is the same to the last bit when everything after it is replaced.
(d) round 1: with tau = 0, omega = 0 and sigma told, the density of a batch in a regime with n earlier batches and mean ybar is prod_p N(y_p; ybar_p, s^2 (1 + 1/n)), over all the regime's visits.
Usage: python sr_check.py"""
import itertools
import math
import sys

import numpy as np
from scipy.special import logsumexp

sys.path.insert(0, "/private/tmp/claude-501/s/202570774666/scratchpad/borrow")
import sr_core as C                                       # noqa: E402
import sr_filter as F                                     # noqa: E402
import sr_streams as S                                    # noqa: E402
from tools.recall_multi.model import Family               # noqa: E402

SIG2, OM2, TAUD2, VNEW = 0.04, 0.01, 0.04, 0.2


class Fixed(F.Filter):
    def components(self, h):
        return SIG2, OM2, TAUD2, None

    def vbar(self, sig2):
        return VNEW - OM2


def brute(f: F.Filter, T: int) -> dict:
    """{labels: log joint} of every history of the first T batches."""
    P, out = f.P, {}

    def score(lab, vis):
        lp, changes = 0.0, 0
        for t in range(T):
            y = f.Ys[t]
            if t == 0:
                continue
            hz = (1.0 + changes) / (19.0 + t)
            stay = vis[t] == vis[t - 1]
            seen = sorted(set(lab[:t]))
            others = [r for r in seen if r != lab[t - 1]]
            if stay:
                lp += math.log1p(-hz)
            elif lab[t] not in seen:
                lp += math.log(hz * (0.5 if others else 1.0))
            else:
                lp += math.log(0.5 * hz / len(others))
            changes += not stay
            if lab[t] not in seen:
                lp += float(logsumexp(-0.5 * ((y[None, :] - f.Fnew) ** 2).sum(1) / VNEW)) - math.log(F.NEW) - 0.5 * P * math.log(2.0 * math.pi * VNEW)
                continue
            idx = [s for s in range(t) if lab[s] == lab[t]] + [t]                                    # the regime's batches, the new one last
            n = len(idx)
            K = np.zeros((n * P, n * P))
            for a, s in enumerate(idx):
                for b, u in enumerate(idx):
                    blk = 1e8 * np.eye(P)                                                             # the level, nearly flat
                    if vis[s] == vis[u]:
                        blk = blk + 0.5 * TAUD2 * np.eye(P)                                           # the visit's shift
                    if s == u:
                        blk = blk + OM2 * np.ones((P, P)) + SIG2 * np.eye(P)                          # the batch's shift and the noise
                    K[a * P:(a + 1) * P, b * P:(b + 1) * P] = blk
            yy = np.concatenate([f.Ys[s] for s in idx])
            A, B, Cc = K[:-P, :-P], K[:-P, -P:], K[-P:, -P:]
            sol = np.linalg.solve(A, np.column_stack([yy[:-P], B]))
            m, V = B.T @ sol[:, 0], Cc - B.T @ sol[:, 1:]
            lp += F.logt(y, m, V, None)
        return lp

    def grow(lab, vis):
        t = len(lab)
        if t == T:
            out[tuple(vis), tuple(lab)] = score(lab, vis)
            return
        seen = sorted(set(lab))
        grow(lab + [lab[-1]], vis + [vis[-1]])
        for r in [x for x in seen if x != lab[-1]] + [len(seen)]:
            grow(lab + [r], vis + [vis[-1] + 1])
    grow([0], [0])
    return out


def histories(P=2, T=6) -> bool:
    w = S.World(43190)
    d = w.data("N1", 20, P)
    d["Ys"][3] = d["Ys"][0] + 0.05                        # so that a return is a live option on a short stream
    f = Fixed(d["fam"], d["Xs"], d["Xr"], d["Yr"], d["Ys"], "sr2", 0)
    keep, least = F.KEEP, F.LEAST_W
    F.KEEP, F.LEAST_W = 10 ** 6, 1e-300
    hs = []
    for t in range(T):
        hs = f.step(hs, t)
    F.KEEP, F.LEAST_W = keep, least
    b = brute(f, T)
    zb = float(logsumexp(list(b.values())))
    mine = {}
    for h in hs:
        vis = np.zeros(T, int)
        for v, a in enumerate(h.start):
            vis[a:] = v
        mine[tuple(vis.tolist()), tuple(h.labels(T).tolist())] = h.lw
    zm = float(logsumexp(list(mine.values())))
    worst = max(abs(math.exp(mine[k] - zm) - math.exp(b[k] - zb)) for k in b) if set(b) == set(mine) else float("inf")
    hs2 = []
    for t in range(T):
        hs2 = f.step(hs2, t)
    top = sorted(b, key=lambda k: -b[k])[:len(hs2)]
    kept = {}
    for h in hs2:
        vis = np.zeros(T, int)
        for v, a in enumerate(h.start):
            vis[a:] = v
        kept[tuple(vis.tolist()), tuple(h.labels(T).tolist())] = h.lw
    zk = float(logsumexp(list(kept.values())))
    zt = float(logsumexp([b[k] for k in kept])) if set(kept) <= set(b) else float("nan")
    worst2 = max(abs(math.exp(kept[k] - zk) - math.exp(b[k] - zt)) for k in kept) if set(kept) <= set(b) else float("inf")
    ok = worst < 1e-6 and worst2 < 1e-3
    print(f"(a) P = {P}: {len(b)} histories of {T} batches; all kept: largest difference of a posterior probability {worst:.1e} (limit 1e-6; the level's prior variance is 1e8, not infinite); "
          f"pruned to {len(hs2)}: the kept ones against brute force among themselves {worst2:.1e}; the heaviest history has probability {math.exp(max(b.values()) - zb):.3f} -> {'PASS' if ok else 'FAIL'}")
    return ok


def theta() -> bool:
    fam, r = Family(8, 2), np.random.default_rng([4319, 1])
    X = r.random((12, 8))
    th0 = np.array([1.3, 2.1])
    Y = fam.ysim(X, th0[None])[0] + 0.3 * r.standard_normal(12)
    g = (np.arange(700) + 0.5) * 3.0 / 700
    G = np.stack(np.meshgrid(g, g, indexing="ij"), -1).reshape(-1, 2)
    ll = -0.5 * ((Y[None, :] - fam.ysim(X, G)) ** 2).sum(1) / 0.09
    ok = True
    for name, prior in (("no prior", None), ("prior N((1.2, 2.2), 0.15^2 and 0.3^2, correlation 0.5)", (np.array([1.2, 2.2]), np.array([[0.0225, 0.0225], [0.0225, 0.09]])))):
        if prior is None:
            lp = np.full(len(G), -math.log(9.0))
        else:
            e, A = G - prior[0], np.linalg.inv(prior[1])
            lp = -0.5 * np.einsum("ni,ij,nj->n", e, A, e) - 0.5 * (2 * math.log(2 * math.pi) + np.linalg.slogdet(prior[1])[1])
        dens = np.exp(ll + lp)
        Z, mean = dens.sum() * (3.0 / 700) ** 2, (dens[:, None] * G).sum(0) / dens.sum()
        zs, ms = [], []
        for j in range(20):
            th, w, z = C.sample(fam, X, Y, 0.09, np.random.default_rng([4319, 2, j]), prior=prior)
            zs.append(math.exp(z)), ms.append(w @ th)
        zs, ms = np.array(zs), np.array(ms)
        good = abs(zs.mean() / Z - 1.0) < 0.05 and np.abs(ms.mean(0) - mean).max() < 0.02
        ok = ok and good
        print(f"(b) {name}: evidence, sample / quadrature {zs.mean() / Z:.4f} (sd of one sample {zs.std() / Z:.3f}); mean, sample {np.round(ms.mean(0), 4).tolist()} quadrature {np.round(mean, 4).tolist()} "
              f"(sd of one sample {np.round(ms.std(0), 4).tolist()}) -> {'PASS' if good else 'FAIL'}")
    return ok


def ahead() -> bool:
    w = S.World(43190)
    d = w.data("N1", 20, 4)
    cut = {k: (v[:40] if k in ("Xr", "Yr", "Ys") else v) for k, v in d.items()}
    a = F.run(cut, "sr2")
    other = dict(cut, Xr=cut["Xr"].copy(), Yr=cut["Yr"].copy(), Ys=cut["Ys"].copy())
    r = np.random.default_rng(5)
    other["Xr"][26:], other["Yr"][26:], other["Ys"][26:] = r.random(other["Xr"][26:].shape), 3.0 * r.standard_normal(other["Yr"][26:].shape), 3.0 * r.standard_normal(other["Ys"][26:].shape)
    b = F.run(other, "sr2")
    same, differ = np.array_equal(a["mean"][:26], b["mean"][:26]), not np.array_equal(a["mean"][26:], b["mean"][26:])
    print(f"(c) batches 0-25 equal to the last bit when batches 26-39 are replaced: {same}; the later ones differ: {differ}; seconds for 40 batches {a['seconds']:.1f} -> {'PASS' if same and differ else 'FAIL'}")
    return same and differ


def round1() -> bool:
    r, P = np.random.default_rng(7), 3
    f = F.Filter(Family(8, 5), r.random((P, 8)), np.zeros((1, 1, 8)), np.zeros((1, 1)), np.zeros((1, P)), "sr1")
    h, t, ys = F.History(P), 0, []
    for regime, n in ((0, 3), (1, 2), (0, 4)):
        for i in range(n):
            y = r.standard_normal(P)
            h = h.child(0.0, y, t, regime if i == 0 else None)
            ys.append((regime, y))
            t += 1
    y, s2 = r.standard_normal(P), 0.04
    Se = s2 * np.eye(P)
    m, V = f.visit_level(h, 2, Se, 0.0)
    mine = F.logt(y, m, Se + V, None)
    Y0 = np.array([v for g, v in ys if g == 0])
    want = float((-0.5 * (y - Y0.mean(0)) ** 2 / (s2 * (1 + 1 / len(Y0))) - 0.5 * math.log(2 * math.pi * s2 * (1 + 1 / len(Y0)))).sum())
    m0, S0 = f.level(h, [1], Se, 0.0)
    mine2 = F.logt(y, m0, Se + S0, None)
    Y1 = np.array([v for g, v in ys if g == 1])
    want2 = float((-0.5 * (y - Y1.mean(0)) ** 2 / (s2 * (1 + 1 / len(Y1))) - 0.5 * math.log(2 * math.pi * s2 * (1 + 1 / len(Y1)))).sum())
    ok = abs(mine - want) < 1e-9 and abs(mine2 - want2) < 1e-9
    print(f"(d) round 1's density: staying in a regime of two visits {mine:.9f} against {want:.9f}; returning to the other {mine2:.9f} against {want2:.9f} -> {'PASS' if ok else 'FAIL'}")
    return ok


if __name__ == "__main__":
    res = [round1(), theta(), histories(2), histories(1), ahead()]
    print("ALL CHECKS PASS" if all(res) else "A CHECK FAILED")
