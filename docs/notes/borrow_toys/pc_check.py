"""Checks before the cells of toy 2 run (development seeds 43090-43099 only).

(a) With pc=None the copy pc_filter.run gives the numbers of the repository's tools.recall_noise.filters.run to the last bit (posterior means, log evidence), on the first BATCHES batches of a stream.
(b) The partial births are properly weighted: with a plain likelihood L_t = exp(-SSE / (2 s^2)), the mean over the points of (prior density / proposal density) x L_t(point) must equal
        singles   mean over the centres of  sum_k rho_k  int G_k(u) L_t(centre with coordinate k at u) du
        pairs     mean over the centres of  sum_{k<l} rho_k rho_l / sum  int int G_k(u) G_l(v) L_t(centre with k at u, l at v) du dv
    computed by brute force on fine grids, for a law G that is NOT uniform and weights rho that are not equal.
Usage: python pc_check.py"""
import math
import sys

import numpy as np

from tools.recall_noise import filters as N
from tools.recall_several import streams as S5
from tools.recall_several.filters import Settings

sys.path.insert(0, "/private/tmp/claude-501/s/202570774666/scratchpad/borrow")
import pc_filter as PF                                    # noqa: E402
import pc_run as PR                                       # noqa: E402

BATCHES, CELLS, BOX = 30, PF.CELLS, 3.0


def regression():
    st = PR.build("R", 43090, BATCHES)
    old = N.run(N.Several(st, Settings(), 0), "mix", "learned", S5.NOISE ** 2)
    new = PF.run(PF.Several(st, Settings(), 0), "mix", "learned", S5.NOISE ** 2, None)
    same = np.array_equal(old.mean, new.mean) and np.array_equal(old.lz, new.lz) and old.changes == new.changes
    print(f"(a) pc=None against the repository's filter, {BATCHES} batches: means equal {np.array_equal(old.mean, new.mean)}, evidence equal {np.array_equal(old.lz, new.lz)}, "
          f"changes {old.changes} {new.changes}; seconds {old.seconds:.0f} {new.seconds:.0f} -> {'PASS' if same else 'FAIL'}")
    return st, same


def sampler(st):
    world = PF.Several(st, Settings(), 0)                 # rule's s2 from the stream: a plain likelihood
    like, t, g, d = world.like, 17, np.random.default_rng([4303, 1]), 5
    like_of = lambda x: np.exp(world.log(t, x))
    # centres: near the batch's own good fits and elsewhere, so that the integrals are not negligible
    s = world.sample(t, 0)
    cen = np.concatenate([s.theta[np.argsort(-s.logv)[:6]], g.uniform(0.0, BOX, (6, d))])
    rho = np.array([0.35, 0.1, 0.25, 0.1, 0.2])
    G = np.full((d, CELLS), 1.0 / CELLS)
    bump = np.exp(-0.5 * ((np.arange(CELLS)[None] - np.array([20, 50, 64, 90, 110])[:, None]) / 6.0) ** 2)
    G = 0.5 * G + 0.5 * bump / bump.sum(1, keepdims=True)
    width = BOX / CELLS
    # brute force
    fine = 2048
    u = (np.arange(fine) + 0.5) * BOX / fine
    cu = np.minimum((u / width).astype(int), CELLS - 1)
    single = np.zeros(len(cen))
    for c, x0 in enumerate(cen):
        for k in range(d):
            x = np.tile(x0, (fine, 1))
            x[:, k] = u
            single[c] += rho[k] * float((G[k, cu] / width * like_of(x)).sum() * BOX / fine)
    f2 = 256                                              # two points in every fine cell, so that the piecewise constant law is integrated exactly
    v = (np.arange(f2) + 0.5) * BOX / f2
    cv = np.minimum((v / width).astype(int), CELLS - 1)
    pr = {(a, b): rho[a] * rho[b] for a in range(d) for b in range(a + 1, d)}
    tot = sum(pr.values())
    pair = np.zeros(len(cen))
    for c, x0 in enumerate(cen):
        for (a, b), w in pr.items():
            x = np.tile(x0, (f2 * f2, 1))
            x[:, a], x[:, b] = np.repeat(v, f2), np.tile(v, f2)
            dens = np.repeat(G[a, cv] / width, f2) * np.tile(G[b, cv] / width, f2)
            pair[c] += w / tot * float((dens * like_of(x)).sum() * (BOX / f2) ** 2)
    # the sampler
    est1, est2 = [], []
    for _ in range(40):
        c = np.tile(np.arange(len(cen)), 100)
        x, lr, mask, lp = PF.partial_points(like, t, cen[c], G, rho, len(c), g)
        est1.append(np.bincount(c, np.exp(lr) * like_of(x), len(cen)) / 100)
        ok = PF.bits(mask, d).sum(1) == 1
        c2 = np.repeat(np.arange(len(cen)), 100)
        x, lr, mask, lp2 = PF.partial_points(like, t, cen[c2], G, rho, 0, g, 100)
        est2.append(np.bincount(c2, np.exp(lr) * like_of(x), len(cen)) / 100)
        ok = ok.all() and (PF.bits(mask, d).sum(1) == 2).all()
        # the log prior density that Metropolis will use
        cell = np.minimum((x / width).astype(int), CELLS - 1)
        want = (np.log(G[np.arange(d)[None], cell] / width) * PF.bits(mask, d)).sum(1)
        ok = ok and np.allclose(want, lp2)
    est1, est2 = np.array(est1), np.array(est2)
    out = True
    for name, est, exact in (("singles", est1, single), ("pairs", est2, pair)):
        m, se = est.mean(0), est.std(0, ddof=1) / math.sqrt(len(est))
        big = exact > 1e-3 * exact.max()                  # centres whose integral matters
        ratio, z = m[big] / exact[big], (m[big] - exact[big]) / se[big]
        whole = m.sum() / exact.sum()
        good = abs(whole - 1.0) < 0.05 and np.abs(z).max() < 4.5
        out = out and good
        print(f"(b) {name}: sum over the centres, sampler / brute force {whole:.4f}; centre by centre {np.round(ratio, 3).tolist()}; largest |z| {np.abs(z).max():.1f}; masks and prior densities right {ok} "
              f"-> {'PASS' if good and ok else 'FAIL'}")
    return out


if __name__ == "__main__":
    st, a = regression()
    b = sampler(st)
    print("ALL CHECKS PASS" if a and b else "A CHECK FAILED")
