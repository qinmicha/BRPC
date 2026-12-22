"""Checks of v5.15 (disperse.py, gen_v515.py, run_v515.py, summarize_v515.py, the launcher; specification docs/notes/v515_spec.md).  Run
from the repository root:

    python -m tools.recall_explore.test_v515 [t_tau0 ...]

The dispersed arms run here on development seeds only (9000 ..).  t_saved rebuilds one saved run of v5.14, v5.13 and v5.8 each, and
t_v514 reads v5.14's saved runs, with flat, original, veto and reference alone (skipped where figs/ is not there).  BRPC_V515_SMOKE =
the folder of a development launch adds t_smoke (its numbers against loops over the raw records; none is printed)."""
from __future__ import annotations

import copy
import json
import math
import os
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

import numpy as np
from scipy.special import ndtri
from scipy.stats import truncnorm

from calib.recall import dim_borrow as B
from calib.recall import dim_screen as D
from calib.recall import summarize_v56 as S6
from calib.recall import summarize_v58 as S8

from . import common as M
from . import core as C
from . import disperse as P
from . import gen_v513 as G3
from . import gen_v514 as G4
from . import gen_v515 as G
from . import run_v515 as RUN
from . import summarize_v513 as Z3
from . import summarize_v514 as Z4
from . import summarize_v515 as Z
from .test_recall_explore import minutes, ok, quiet, refused, whole

LAUNCHER = C.ROOT / RUN.LAUNCHER
DEV = 9000
FEW = [(17.5, 2, 4, "up"), (22.5, 5, 4, "down"), (12.5, 1, 10, "up"), (17.5, 1, 20, "down")]
MIDS, NINE = (12.5, 17.5, 22.5), [Z4.skey(m, g, 4) for m in (12.5, 17.5, 22.5) for g in (1, 2, 3)]
nan = float("nan")
mean = lambda v: sum(v) / len(v) if len(v) else nan
same = lambda a, b: json.dumps(D._clean(a)) == json.dumps(D._clean(b))         # nan = nan


def bank_of(seed: int, mid=17.5, gap=2, order="up", b=4) -> tuple:
    """(bank, A's entrances, B's entrances) of a v5.14 stream with both segments closed."""
    xs, e = G4.draw(seed)
    bank = C.Bank(G4.stream(xs, e, *G4.levels(mid, gap, order), b, 0.0), list(G4.SEG.values()), seed, C.sid_of("v514", seed))
    return bank, bank.close(0, 11), bank.close(12, 23)


# ------------------------------------------------------------------------------------------------ the prior
def t_shift():
    """The shift is a normalised truncated normal, not a clipped one."""
    p = C.context().prob
    lo, hi, sd, zero = p.lo[0], p.hi[0], p.err_scale, p.err_zero
    ok("the filter's box is [1, 30] min and theta's unit 8.39 min", np.allclose([zero + sd * lo, zero + sd * hi], [1, 30]) and abs(sd - 8.39) < 0.001)
    ok("arms: mixture 0, 0.5, 1, 2 min; fixed sqrt(1.3125) = 1.146 min, the mixture's variance",
       P.ARMS == {"fixed": (P.TAU_FIXED,), "mixture": (0.0, 0.5, 1.0, 2.0)} and abs(P.TAU_FIXED ** 2 - 1.3125) < 1e-12
       and round(P.TAU_FIXED, 3) == 1.146)
    v, bad, edge = (np.arange(20001) + 0.5) / 20001, [], []
    for m in (1.0, 1.3, 5.0, 15.0, 28.5, 29.9, 30.0):
        for tau in (0.5, 1.0, P.TAU_FIXED, 2.0):
            x, t = (m - zero) / sd, tau / sd
            th = P.trunc_normal(np.full(len(v), x), t, v, lo, hi)
            law = truncnorm((lo - x) / t, (hi - x) / t, loc=x, scale=t)
            clipped = np.clip(x + t * ndtri(v), lo, hi)
            good = (np.abs(law.cdf(th) - v).max() < 1e-9 and lo <= th.min() and th.max() <= hi and (np.diff(th) > 0).all()
                    and abs(th.mean() - law.mean()) < 1e-4 * t)
            bad += [] if good else [(m, tau)]
            edge.append(((clipped == lo) | (clipped == hi)).mean())
    ok("trunc_normal at the quantile v: its cdf there is v (1e-9) for x from 1 to 30 min and every tau, inside the box, strictly increasing: "
       f"no mass at an edge, where clipping would put up to {max(edge):.2f}", not bad and max(edge) > 0.49, str(bad[:3]))
    half = zero + sd * P.trunc_normal(np.full(len(v), hi), 2.0 / sd, v, lo, hi).mean()
    ok("... at x = 30 min, tau 2: the half normal's mean 28.404 min (clipping: 29.202)", abs(half - (30 - 2 * math.sqrt(2 / math.pi))) < 1e-3)
    # through the draw: laws at both edges, W = 0
    pf, r = D.ThetaPF(p, p.sigma_floor, "floor", M=4096, seed=(1,)), np.random.default_rng(3)
    laws = [(r.uniform(a, b, 500)[:, None] - zero) / sd for a, b in ((29.0, 30.0), (1.0, 1.4))]
    pf.smo, worst, g = {j: (x, np.full(500, 1 / 500)) for j, x in enumerate(laws)}, [], np.linspace(lo, hi, 400)
    for tau in (0.5, P.TAU_FIXED, 2.0):
        th, t = P.draw(pf, [0, 1], [0.6, 0.4], 0.0, (tau / sd,), 4096, *(np.random.default_rng(i) for i in (5, 6, 7)))[0][:, 0], tau / sd
        F = sum(q * np.mean([truncnorm.cdf(g, (lo - x) / t, (hi - x) / t, loc=x, scale=t) for x in laws[j][:, 0]], 0) for j, q in ((0, 0.6), (1, 0.4)))
        worst.append(float(np.abs(np.searchsorted(np.sort(th), g, side="right") / 4096 - F).max()) + ((th == lo) | (th == hi)).any())
    ok(f"the draw from laws at both edges of the box: distribution = the exact mixture of truncated normals (largest cdf difference {max(worst):.4f}, "
       "4096 particles), none at an edge", max(worst) < 0.006, str(worst))


def t_draw():
    """Allocation: the original's draw, components within a particle or two of their share, unbiased at small masses."""
    raw = (P.spread(1000, 0.37) - 0.37) % 1.0
    ok("spread: van der Corput turned by u: any 16 consecutive points have one in every sixteenth; uniform over u",
       all(sorted((raw[i:i + 16] * 16 + 1e-9).astype(int)) == list(range(16)) for i in range(0, 984, 7))
       and abs(np.mean([P.spread(7, u)[5] for u in (np.arange(1000) + 0.5) / 1000]) - 0.5) < 1e-3 and P.spread(0, 0.5).size == 0)
    p, J, bad, count = C.context().prob, 9, [], np.zeros((400, 37))
    pf, r, sd = D.ThetaPF(p, p.sigma_floor, "floor", M=1024, seed=(1,)), np.random.default_rng(4), p.err_scale
    pf.smo = {j: ((r.normal(10 + j, 0.4, (300, 1)) - p.err_zero) / sd, r.dirichlet(np.ones(300))) for j in range(J)}
    w = np.array([0.3, 0.25, 0.2, 0.15, 0.09, 0.006, 0.003, 0.0008, 0.0002])
    gen = lambda i: [np.random.default_rng([i, k]) for k in range(3)]
    for i in range(400):
        x, key0 = pf.prior_sample(range(J), w, 0.25, False, 1024, gen(i)[0], return_keys=True)
        th, key, comp = P.draw(pf, range(J), w, 0.25, [t / sd for t in P.TAUS], 1024, *gen(i))
        j, j0, stay = np.where(comp < 0, -1, comp // 4), key0 >> 40, (comp < 0) | (comp % 4 == 0)
        new, old = set(key[~stay].tolist()), set(key[stay].tolist())
        good = (((j < 0) == (j0 >= J)).all() and (j[j >= 0] == j0[j >= 0]).all() and (th[stay] == x[stay]).all() and (key[stay] == key0[stay]).all()
                and (th[~stay] != x[~stay]).all() and len(new) == (~stay).sum() and not new & old)
        bad += [] if good else [i]
        count[i] = np.bincount(comp + 1, minlength=37)
    want = 1024 * np.r_[0.25, np.repeat(0.75 * w / 4, 4)]
    on = count.std(0) > 0
    z = np.abs((count.mean(0) - want)[on] / count.std(0, ddof=1)[on]).max() * 20
    ok("draw: the x, entrance and U of every particle are prior_sample's (the original rule's draw); tau 0 and U keep value and key, shifted "
       "particles get new values and keys of their own", not bad, str(bad[:3]))
    ok(f"... particles per component within 2 of 1024 x its prior mass in 400 draws (largest {np.abs(count - want).max():.2f}), their mean = that "
       f"share, for prior masses down to {want.min() / 1024:.1e} too (largest |z| {z:.1f})", np.abs(count - want).max() < 2 and z < 4
       and np.abs(count.mean(0) - want).max() < 0.15)
    try:
        P.draw(pf, [0, 1], [1.0, 0.0], 0.25, (0.1,), 1024, *gen(1))
        ok("... entrances of weight 0 refused", False)
    except ValueError:
        ok("... entrances of weight 0 refused", True)


# ------------------------------------------------------------------------------------------------ identity with the existing rules
def t_tau0():
    """tau = 0 alone = the original rule and, with the veto held fixed, the v5.8 veto arm: same numbers, same random numbers."""
    arms, n, used = {"one": (0.0,), "four": (0.0,) * 4}, 0, 0
    for what, rec in (("syn", G.record_syn(DEV, conditions=FEW, arms=arms)), ("near", G.record_near(DEV, 0, arms=arms)),
                      ("R4", G.record_real("R4", DEV, 950, arms=arms)), ("P4", G.record_real("P4", DEV, 950, arms=arms))):
        R, m, bad = Z.flatten([rec]), rec["mass"], []
        for a in arms:
            bad += [f"{a} {c}" for c in ("est", "err", "lam") if rec["rules"][a][c] != rec["rules"]["original"][c]]
            bad += [f"{a} posterior"] * (rec["calib"][a] != rec["calib"]["original"])
            bad += [f"{a} arm"] * bool((R.err[a] != R.err["veto"]).any() or any((R.cal[a][k] != R.cal["veto"][k]).any() for k in B.CALIB_KEYS))
            bad += [f"{a} recomputed veto"] * bool((R.again[a] != R.borrow).any())
            tot = lambda r: [[sum(x) for x in m[r][k]] for k in ("right", "other")]
            bad += [f"{a} mass"] * (m[a]["U"] != m["original"]["U"] or not np.allclose(tot(a), tot("original"), atol=1e-12))
        n, used = n + len(R.n), used + int(R.borrow.sum())
        ok(f"{what}: tau = 0 alone, as one component and as four, = the original rule (estimate, error, evidence, posterior) at {len(R.n)} queries "
           f"and, held to the v5.8 decision, the veto arm, bit for bit ({int(R.borrow.sum())} borrow, {int((R.H & ~R.borrow).sum())} blocked)",
           not bad, "; ".join(bad[:4]))
    ok("... both cases occur", n > 150 and used > 30)
    bank, A, Bc = bank_of(DEV)
    g = P.select(bank, bank.dist2(A + Bc, 24, 3), 3)
    a, w = np.array(A + Bc)[g["pos"]], g["w"]
    z, o = P.run(bank, a, w, 24, 26, (0.0,)), bank.bo.run({}, bank.pf, a, w, False, 24, 26, wf=0.25)
    ok("... directly: particles, weights, predictive values and ESS of dim_borrow.Borrow.run", (z["law"][0] == o["law"][0]).all()
       and (z["law"][1] == o["law"][1]).all() and z["steps"] == o["steps"] and z["ess_end"] == o["ess_end"] and (z["est"] == o["est"]).all())


def saved_veto(key: tuple, rec: dict) -> tuple:
    """(error, decision) of the veto at the queries of rec by the earlier study's own summary code on its saved run."""
    part, seed, j = key
    old, q = json.loads(Z.saved_file(key).read_text(encoding="utf-8")), rec["queries"]
    if part in Z.REAL:
        V = S8.read_plant(old)
        return V.err[S8.VETO], V.borrow
    o, lab = old["queries"], (*G.SYN_LABELS, "n") if part == "syn" else G.NEAR_LABELS
    name = dict(zip(lab, lab if part == "syn" else ("b", "config", "query")))
    on = [a == "none" for a in o["arm"]] if part == "syn" else [k == "near" for k in o["kind"]]
    at = {tuple(o[name[c]][k] for c in lab): k for k in range(len(on)) if on[k]}
    i = np.array([at[x] for x in zip(*(q[c] for c in lab))])
    V = Z4.flatten({(seed,): old}) if part == "syn" else Z3.flatten({(seed, j): old})
    return (V.err["veto"][i], V.borrow[i]) if part == "syn" else (V.err["0.45 + veto"][i], V.use["0.45 + veto"][i])


def t_saved():
    """flat, original, veto, reference reproduce one saved v5.14 seed, one v5.13 redraw, one v5.8 redraw of R4 and P4 (no dispersed arm runs)."""
    for key, what in ((("syn", 2400, None), "v5.14 seed 2400 (72 conditions of the arm without discrepancy, n <= 3)"),
                      (("near", 2300, 0), "v5.13 seed 2300 redraw 0 (near-repeats at eps 0.45)"),
                      (("R4", 1080, 400), "v5.8 R4 seed 1080 split 400"), (("P4", 1080, 400), "v5.8 P4 seed 1080 split 400")):
        if not Z.saved_file(key).is_file():
            print(f"SKIP  {what}: not here (figs/ is not in the repository)")
            continue
        rec = json.loads(json.dumps(D._clean(G.record(*key, arms={}))))
        d, R = Z.saved(key, rec), Z.flatten([rec])
        ok(f"{what}: theta*, firing, windows, estimates, errors, evidence" + " and posteriors" * (key[0] != "near") + f" of {len(R.n)} queries = the "
           "saved run, bit for bit", d == [] and set(rec["rules"]) == {"flat", "original", "reference"}, str(d))
        x = copy.deepcopy(rec)
        x["rules"]["original"]["est"][-1] *= 1 + 2e-16
        ok("... (a last-digit change of one estimate is seen)", Z.saved(key, x) == ["original est"])
        err, use = saved_veto(key, rec)
        ok(f"... the veto (decision and error) = that study's own summary code on the saved run ({int(R.borrow.sum())} of {int(R.H.sum())} fired "
           "borrow)", (R.err["veto"] == err).all() and (R.borrow == use).all())


def t_streams():
    """The new randomness is its own: no number of an existing arm depends on it."""
    cond, exist = FEW[:2], ("flat", "original", "reference")
    a, b = G.record_syn(DEV + 1, conditions=cond), G.record_syn(DEV + 1, conditions=cond, arms={})
    old = lambda r: [r["queries"], *(r["rules"][x] for x in exist), r["calib"]["flat"], r["calib"]["original"], r["mass"]["original"]]
    ok("flat, original, reference, posteriors and retrieval are the same with the new arms and without them", same(old(a), old(b)))
    c, n = G.record_syn(DEV + 1, conditions=cond[::-1], arms=dict(reversed(P.ARMS.items()))), len(a["queries"]["n"]) // 2
    turn = lambda v: v[n:] + v[:n]
    ok("... the arms' order and the other conditions run change no arm",
       all(turn(c["rules"][x][k]) == a["rules"][x][k] for x in a["rules"] for k in ("est", "err", "lam")))
    keep, P.T_DISP = P.T_DISP, 799
    try:
        d = G.record_syn(DEV + 1, conditions=cond)
    finally:
        P.T_DISP = keep
    diff = lambda x: (np.array(a["rules"][x]["est"]) != np.array(d["rules"][x]["est"]))[np.array(a["queries"]["fired"])]
    ok("another tag for the new generator: every existing number the same, every dispersed estimate another", same(old(a), old(d))
       and diff("fixed").all() and diff("mixture").all())
    bank, A, _ = bank_of(DEV + 1)
    state = lambda: json.dumps(bank.pf.rng.bit_generator.state, default=str) + str(np.random.get_state()[1].tolist())
    s = state()
    P.run(bank, A[:3], [0.5, 0.3, 0.2], 24, 26, P.TAUS)
    ok("... a dispersed run draws nothing from the smoother's generator or numpy's global one", state() == s)
    ok("... its tag is no tag of the screens", P.T_DISP not in {D.T_FILTER, D.T_FLAT, D.T_CARRY, B.T_UGATE, 711, 716, 717, 720})


# ------------------------------------------------------------------------------------------------ exact integration
class Grid:
    """Exact filtering on a grid of the box: the smoothed laws' particles as they are, shifts by scipy's truncnorm density, the filter's
    own likelihood (pf.loglik) and transition density (pf.trans_pdf), midpoint sums."""

    def __init__(self, bank, cells: int = 2400):
        self.pf, self.sd = bank.pf, bank.prob.err_scale
        self.lo, self.hi = self.pf.lo[0], self.pf.hi[0]
        self.h = (self.hi - self.lo) / cells
        self.x = self.lo + (np.arange(cells) + 0.5) * self.h
        self.T = self.pf.trans_pdf(self.x[:, None], self.x[:, None]) * self.h

    def prior(self, ent, tau: float) -> tuple:
        th, w = self.pf.smo[int(ent)]
        if tau == 0.0:
            return th[:, 0], w
        t = tau / self.sd
        d = sum(q * truncnorm.pdf(self.x, (self.lo - v) / t, (self.hi - v) / t, loc=v, scale=t) for v, q in zip(th[:, 0], w))
        return self.x, self.h * d

    def forward(self, pts, m, tau: int, t: int) -> tuple:
        """(points, masses): the posterior after batch t times Z_n."""
        a = m * np.exp(self.pf.loglik(tau, pts[:, None]))
        for s in range(tau + 1, t + 1):
            K = self.T if pts is self.x else self.pf.trans_pdf(pts[:, None], self.x[:, None]) * self.h
            pts, a = self.x, (a @ K) * np.exp(self.pf.loglik(s, self.x[:, None]))
        return pts, a


def t_grid():
    """Mixture posterior, component weights and Z_n(H_jk) of the particle filter against the grid: two entrances on neighbouring levels."""
    bank, A, Bc = bank_of(DEV)
    g, ents, w, tau, zero, sd = Grid(bank), [A[1], Bc[2]], np.array([0.6, 0.4]), 24, bank.prob.err_zero, bank.prob.err_scale
    ok("grid: 2,400 cells of 0.012 min, the transition integrates to 1 (1e-5)", np.abs(g.T.sum(1) - 1).max() < 1e-5)
    keep, off = bank.bo.sid, {k: [] for k in ("Z", "weights", "ratio", "mean", "interval", "z", "small")}
    weights = lambda z: np.r_[z["mass_U"], z["mass"].ravel()]
    for n in (1, 2, 3):
        t = tau + n - 1
        comp = {(j, k): g.forward(*g.prior(a, v), tau, t) for j, a in enumerate(ents) for k, v in enumerate(P.TAUS)}
        U = g.forward(g.x, np.full(len(g.x), 1.0 / len(g.x)), tau, t)
        zc, zu, prior = {c: float(v[1].sum()) for c, v in comp.items()}, float(U[1].sum()), {c: 0.75 * w[c[0]] * 0.25 for c in comp}
        tot = sum(prior[c] * zc[c] for c in zc) + 0.25 * zu
        exact = np.r_[0.25 * zu, [prior[c] * zc[c] for c in sorted(zc)]] / tot
        pts = np.concatenate([v[0] for v in comp.values()] + [U[0]])
        dens = np.concatenate([prior[c] * v[1] for c, v in comp.items()] + [0.25 * U[1]]) / tot
        bank.bo.Mq = 65536
        off["Z"] += [abs(P.log_z(P.run(bank, [ents[j]], [1.0], tau, t, (P.TAUS[k],), W=0.0)) - math.log(v)) for (j, k), v in zc.items()]
        z, loc = P.run(bank, ents, w, tau, t, P.TAUS), bank.bo.run({}, bank.pf, [], [], True, tau, t)
        lam, q = P.lam(z, loc), lambda *law: B.wquantile(*law, (0.025, 0.975))
        off["weights"].append(np.abs(weights(z) - exact).max())
        off["ratio"].append(abs(math.log(lam / (1 - lam)) - math.log(tot / zu)))
        off["mean"].append(sd * abs(float(z["est"][0]) - float(pts @ dens)))
        off["interval"].append(sd * np.abs(q(*z["law"]) - q(pts, dens)).max())
        bank.bo.Mq, r = C.M_PART, []
        for i in range(300):
            bank.bo.sid = 10 ** 6 + i
            z = P.run(bank, ents, w, tau, t, P.TAUS)
            r.append(np.r_[weights(z), sd * float(z["est"][0])])
        bank.bo.sid, r, want = keep, np.array(r), np.r_[exact, sd * float(pts @ dens)]
        off["z"].append(np.abs((r.mean(0) - want) / (r.std(0, ddof=1) / math.sqrt(300))).max())
        off["small"].append(np.abs(r.mean(0) - want)[:-1].max())
    x = {k: max(v) for k, v in off.items()}
    ok(f"log Z_n(H_jk), one component alone, 65,536 particles: 2 entrances x 4 tau x n = 1, 2, 3 within 0.03 of the grid (largest {x['Z']:.3f})",
       x["Z"] < 0.03 and len(off["Z"]) == 24)
    ok(f"the pooled filter: posterior weights of the 8 components and U = prior weight x Z_n / sum (largest difference {x['weights']:.4f}), evidence "
       f"ratio Z_n(P) / Z_n(U) ({x['ratio']:.4f} in log), mean ({x['mean']:.4f} min), 95 % interval ({x['interval']:.3f} min)",
       x["weights"] < 0.005 and x["ratio"] < 0.01 and x["mean"] < 0.01 and x["interval"] < 0.06)
    ok(f"... at the study's 1,024 particles, mean of 300 repeats: weights and mean within Monte Carlo error (largest |z| {x['z']:.1f} of 30; weights "
       f"within {x['small']:.4f})", x["z"] < 4.0 and x["small"] < 0.003)
    gen = lambda tag: np.random.default_rng([bank.bo.seed, bank.bo.sid, tau, tag])
    th, _, comp = P.draw(bank.pf, ents, w, 0.25, [v / sd for v in P.TAUS], C.M_PART, gen(D.T_FILTER), gen(D.T_FLAT), gen(P.T_DISP))
    L = np.exp(bank.pf.loglik(tau, th))
    hand = [L[comp == c].sum() / L.sum() for c in range(-1, 8)]
    ok("... at n = 1 the weights are the components' shares of the likelihood, by hand",
       np.allclose(weights(P.run(bank, ents, w, tau, tau, P.TAUS)), hand, atol=1e-6) and abs(sum(hand) - 1) < 1e-12)


# ------------------------------------------------------------------------------------------------ the definitions on v5.14's saved runs
def as_v515(old: dict) -> dict:
    """A saved v5.14 record (arm none, n <= 3) in v5.15's layout.  In place of the new arms the two simple alternatives of consultation 29:
    fixed = flat at n = 1, then original; mixture = the mean of flat's and original's estimates."""
    q, L = old["queries"], (*G.SYN_LABELS, "n")
    at = {tuple(q[c][k] for c in L): k for k in range(len(q["n"])) if q["arm"][k] == "none"}
    i = [at[x] for x in Z.expected("syn", 0)]
    take = lambda v: [v[k] for k in i]
    n, fl, og, th = (np.array(take(q[c])) for c in ("n", "flat_est", "original_est", "theta"))
    rules = {r: dict(est=take(q[f"{r}_est"]), err=take(q[f"{r}_err"]), lam=take(q["lam"])) for r in ("flat", "original", "reference")}
    for a, v in (("fixed", np.where(n == 1, fl, og)), ("mixture", 0.5 * (fl + og))):
        rules[a] = dict(est=v.tolist(), err=np.abs(minutes(v) - th).tolist(), lam=take(q["lam"]))
    cal = {r: {k: take(old["calib"][r if r == "flat" else "original"][k]) for k in B.CALIB_KEYS} for r in ("flat", "original", *P.ARMS)}
    none = lambda K: dict(U=[1.0] * len(i), right=[[0.0] * K] * len(i), other=[[0.0] * K] * len(i))
    cols = {c: take(q[c]) for c in (*L, "theta", "n_cand", "d2_same_min", "d2_diff_min", "win", "same", "k", "wtrue", "fired")}
    return dict(queries=cols, rules=rules, calib=cal, mass={"original": none(1), "fixed": none(1), "mixture": none(4)}, taus=dict(P.ARMS))


def t_v514():
    """v5.14's readings and consultation 29's aggregates, recomputed by this summary from v5.14's saved runs."""
    d = C.ROOT / G4.DIR
    if not (d / "summary.json").is_file():
        print("SKIP  t_v514: v5.14's runs are not here (figs/ is not in the repository)")
        return
    old = json.loads((d / "summary.json").read_text(encoding="utf-8"))["measures"]["none"]
    recs = [as_v515(json.loads((d / f"s{s}.json").read_text(encoding="utf-8"))) for s in G4.SEEDS]
    R = Z.flatten(recs)
    I, W, bad, t3 = Z.index(R), M.boot_weights(R.units, G4.TAG), [], lambda x: [x[k] for k in ("mean", "lo", "hi")]
    for s in Z.SETTINGS:
        z, o = Z.setting(R, I, s, W), old[Z.skey(*s)]
        c, f, r = z["cells"]["veto"], o["first"], o["rev"]
        pairs = dict(ratio=(c["ratio"], f["ratio"]["veto"]), ratio_ci=(c["ratio_ci"], f["ci"]["veto"]), limit=(z["limit"], r["limit"]),
                     margin_ci=(c["margin_ci"], r["margin_ci"]), gain=(t3(c["gain"]), t3(r["gain"]["veto"])), loss=(t3(c["loss"]), t3(o["cov"]["loss"])),
                     control=(t3(c["control"]), t3(o["control"]["gain"]["veto"])), excess=(t3(c["excess"]), t3(f["veto_flat"])),
                     coverage=(z["coverage"]["veto"]["both"], o["cov"]["veto"]["both"]), original=(z["cells"]["original"]["ratio"], f["ratio"]["original"]),
                     selection=(z["mass"]["rev"]["selection"], o["wrong_weight"]["rev"]),
                     blocked=(z["reopened"]["first"]["blocked"], o["counts"]["first"]["blocked"]),
                     borrowed=(z["reopened"]["rev"]["borrowed"], o["counts"]["rev"]["borrow"]),
                     **{f"{p} {x} by n": (z["by_n"][p][x], o["by_n"][p][x][:3]) for p in Z.PARTS for x in Z4.CELLS})
        bad += [f"{Z.skey(*s)} {k}" for k, (a, b) in pairs.items() if not np.allclose(a, b, rtol=0, atol=1e-12)]
        bad += [f"{Z.skey(*s)} readings"] * (c["holds"] != o["holds"] or c["all"] != o["all"])
    ok("v5.14's 36 settings from its saved runs: the veto's three readings with their intervals, gains, errors by n, coverage, wrong weight and "
       "counts = v5.14's summary.json", not bad, "; ".join(bad[:4]))
    Y = Z.syn(recs)
    ex, g = Y["excess"]["n <= 3"], Y["gain"]["rev"]
    got = {c: (round(ex[c]["value"], 3), round(g[c]["mean"], 3)) for c in ("veto", "fixed", "mixture")}
    text = " ".join((C.ROOT / G.SPEC).read_text(encoding="utf-8").split())
    ok("the aggregates of readings 1 and 2 = the specification's numbers on v5.14 (mean positive first excess / revisit gain): veto "
       f"{got['veto']}, flat at n = 1 then veto {got['fixed']}, equal average {got['mixture']}",
       got == dict(veto=(0.141, 0.111), fixed=(0.049, 0.037), mixture=(0.052, 0.063)) and "veto 0.141 / 0.111; flat at n = 1 then veto 0.049 / "
       "0.037; equal average of flat and veto estimates 0.052 / 0.063" in text)
    k = Y["settings"][Z.skey(22.5, 2, 4)]["cells"]["veto"]
    ok("... both simple alternatives miss v5.14's gain reading in all 36 settings; at 22.5 min, gap 2, b 4 the veto breaks even at a revisit "
       "frequency of 74.3 %", all(not z["cells"][a]["holds"]["2"] for z in Y["settings"].values() for a in P.ARMS)
       and round(k["excess"]["mean"] / (k["excess"]["mean"] + k["gain"]["mean"]), 3) == 0.743)
    v = ex["veto"]
    ok("... the positive part is taken per setting after averaging over the seeds; taken per seed it would be larger", v["per_unit"] > v["value"] + 0.005
       and abs(np.maximum(v["settings"], 0).mean() - v["value"]) < 1e-15 and min(v["settings"]) < 0)


# ------------------------------------------------------------------------------------------------ readings
def fake(**kw) -> dict:
    """The measures the readings read.  veto: excess 0.4 (n = 1), 0.2 (n <= 3), 0.1 (near), gains 0.12 (rev), 0.18 (control); reference gain
    on R4 0.09; original coverage 0.95.  Both arms well inside every limit; kw {arm or "veto": {name: value}} changes them."""
    base = dict(ex1=0.1, ex3=0.05, rev=0.11, control=0.17, near=0.02, near10=9.0, R4=1.0, P4=1.0, gain=0.08, cov_R4=0.95, cov_P4=0.95, lose=())
    v = {a: dict(base, **kw.get(a, {})) for a in Z.NEW}
    top = dict(dict(ex1=0.4, ex3=0.2, near=0.1, rev=0.12, control=0.18, ref_gain=0.09, fails=()), **kw.get("veto", {}))
    e = lambda x, t: dict(value=x, mean=x, ci=[x, x], lo=x, hi=x, of_veto=x / t if t else nan, of_veto_ci=[nan, nan])
    ex = lambda k, t: dict({a: e(v[a][k], t) for a in v}, veto=e(t, t))
    two = lambda x: {1: x, 2: x}
    cell = lambda r, g: dict(first=dict(ratio=r, ratio_seeds=two(r)), gain=g, rev=dict(flat_seeds=two(1.0), seeds=two(1.0 - g)))
    cov = lambda x: {"theta* < 30": dict(all=x)}
    held = lambda k: dict(cells=dict({a: dict(all=k not in v[a]["lose"]) for a in v}, veto=dict(all=k not in top["fails"])))
    S = dict(excess={"n = 1": ex("ex1", top["ex1"]), "n <= 3": ex("ex3", top["ex3"])}, gain={p: ex(p, top[p]) for p in ("rev", "control")},
             settings={Z.skey(*s): held(Z.skey(*s)) for s in Z.SETTINGS})
    return dict(syn=S, near={"15": dict(excess=ex("near", top["near"])), "10": dict(excess=ex("near10", 0.1))},
                **{r: dict(cells=dict({a: cell(v[a][r], v[a]["gain"]) for a in v}, reference=cell(1.1, top["ref_gain"])),
                           coverage=dict({a: cov(v[a][f"cov_{r}"]) for a in v}, original=cov(0.95))) for r in Z.REAL})


def t_readings():
    """Every reading at its limit, within and beyond the tolerance, nan; each arm by itself; the decision."""
    e, far, one = 5e-10, 1e-6, lambda **k: Z.readings(fake(**k))
    V = one()
    ok("both arms inside every limit: all four readings met; fixed preferred; a mitigation claim only", all(V["arms"][a]["passes"] for a in Z.NEW)
       and V["choice"] == "fixed" and "prefers it" in V["decision"] and "mitigation claim only" in V["decision"]
       and [len(z["conditions"]) for z in V["arms"].values()] == [11, 11])
    edge = dict(ex1=("1", 0.2, 1), ex3=("1", 0.1, 1), rev=("2", 0.08, -1), control=("2", 0.12, -1), near=("3", 0.05, 1), R4=("4", 1.02, 1),
                P4=("4", 1.02, 1), gain=("4", 0.06, -1), cov_R4=("4", 0.93, -1), cov_P4=("4", 0.93, -1))
    for k, (r, lim, s) in edge.items():          # s: the side of the limit that fails
        bad = []
        for a, other in (Z.NEW, Z.NEW[::-1]):
            for v, met in ((lim, True), (lim + s * e, True), (lim + s * far, False), (nan, False)):
                V = one(**{a: {k: v}})
                x = V["arms"][a]
                good = (x["met"] == {y: y != r or met for y in "1234"} and x["passes"] is met and x["failed"] == [r] * (not met)
                        and V["arms"][other]["passes"] and V["choice"] == ("fixed" if met or a == "mixture" else "mixture"))
                bad += [] if good else [f"{a} {v}: {x['met']}"]
        ok(f"reading {r}, {k}: met at {lim}, within the tolerance and not beyond it or at nan; for each arm alone, no other reading or arm touched",
           not bad, "; ".join(bad))
    for g, lim in ((0.12, 0.08), (0.0, 0.0), (-0.05, 0.0)):
        for v, met in ((lim, True), (lim - far, False)):
            V = one(veto=dict(rev=g), fixed=dict(rev=v), mixture=dict(rev=1.0))
            ok(f"reading 2, the veto's gain {g}: limit {lim:.2f} (2/3 of the positive part), arm {v:+.6f} {'met' if met else 'not met'}",
               V["arms"]["fixed"]["met"]["2"] is met)
            V = one(veto=dict(ref_gain=g * 0.75), fixed=dict(gain=v * 0.75), mixture=dict(gain=1.0))
            ok(f"reading 4, R4: the reference's gain {g * 0.75:+.4f}, arm {v * 0.75:+.6f} {'met' if met else 'not met'}",
               V["arms"]["fixed"]["met"]["4"] is met)
    ok("reading 1: no positive excess of the veto leaves the arm no room", [
        one(veto=dict(ex3=0.0), fixed=dict(ex3=v), mixture=dict(ex3=0.0))["arms"]["fixed"]["met"]["1"] for v in (0.0, far)] == [True, False])
    lost = Z.skey(17.5, 5, 10)
    V = one(fixed=dict(lose=(lost,)))
    c = next(x for x in V["arms"]["fixed"]["conditions"] if "kept" in x)
    ok("reading 4: a gap-5 setting that holds with the veto and not with the arm fails it, and is named", V["arms"]["fixed"]["failed"] == ["4"]
       and (c["lost"], c["limit"], c["value"]) == ([lost], 9, 8) and V["choice"] == "mixture" and lost in Z.cond_text(c))
    ok("... one that already fails with the veto asks nothing of the arm; settings at other gaps have no role",
       one(veto=dict(fails=(lost,)), fixed=dict(lose=(lost,)))["arms"]["fixed"]["passes"]
       and one(fixed=dict(lose=(Z.skey(17.5, 3, 4), Z.skey(12.5, 1, 20))))["arms"]["fixed"]["passes"])
    ok("10 min has no role in reading 3", all(z["passes"] for z in one(fixed=dict(near10=99.0))["arms"].values()))
    bad = dict(ex1=1.0)
    V = [one(fixed=bad), one(mixture=bad), one(fixed=bad, mixture=dict(near=1.0))]
    ok("decision: only the mixture passes: the mixture; only fixed: fixed; none: stop, no retuning, the failing readings named",
       [v["choice"] for v in V] == ["mixture", "fixed", None] and "stop: no retuning of tau, pi or W" in V[2]["decision"]
       and "veto + fixed fails reading 1; veto + mixture fails reading 3" in V[2]["verdict"])
    for r, g, lim, loss, want in ((1.02, 0.06, 0.06, 0.02, "123"), (1.02 + e, 0.06 - e, 0.06, 0.02 + e, "123"), (1.02 + far, 0.06, 0.06, 0.02, "23"),
                                  (1.0, 0.06 - far, 0.06, 0.02, "13"), (1.0, 0.06, 0.06, 0.02 + far, "12"), (nan, nan, 0.0, nan, "")):
        c = Z.readings514("x", r, g, lim, loss)
        ok(f"v5.14's readings of a cell, ratio {r}, gain {g} (limit {lim}), loss {loss}: met {want or 'none'}, as summarize_v514's",
           "".join(x["reading"] for x in c if x["met"]) == want and [x["met"] for x in c] == [x["met"] for x in Z4.conditions("x", r, g, lim, loss)])


# ------------------------------------------------------------------------------------------------ the summary on made-up records
def made(key: tuple, mkey: str, dev: bool = True) -> dict:
    """A record with the design's labels and rows and made-up numbers that satisfy the records' identities."""
    part, seed, j = key
    p, rng = C.context().prob, np.random.default_rng([seed, 0 if j is None else j, 15, G.PARTS.index(part)])
    lab, more = Z.expected(part, seed), {}
    N, lit = len(lab), lambda a: [x.item() if hasattr(x, "item") else x for x in a]
    none = lambda a: [None if math.isnan(x) else float(x) for x in a]
    if part == "syn":
        first, main = np.array([x[5] == "first" for x in lab]), np.array([x[4] == "main" for x in lab])
        th, right, other = np.array([G4.levels(x[0], x[1], x[3])[int(x[5] == "first")] for x in lab]), ~first, main
        n_cand, sid, rev = np.where(~first & main, 14, 7), C.sid_of("v514", seed), np.flatnonzero(~first)
    elif part == "near":
        rw, d = G3.rows(seed, j), G3.data()
        th = np.array([d["min0"][rw[C.LEVELS.index(x[2])]["near"][:x[0]]].mean() for x in lab])
        right, other, n_cand, sid = np.ones(N, bool), np.zeros(N, bool), [G3.K_OF[x[1]] for x in lab], C.sid_of("v513", seed, f"r{j}")
        more["rows"] = {str(C.LEVELS[l]): dict(hist=rw[l]["hist"].tolist(), near=rw[l]["near"].tolist()) for l in (1, 2)}
    else:
        w, name = S6.design(part, seed), G.REAL[part][0]
        th, right, other = np.array([float(C.LEVELS[w.labels[x[0]]]) for x in lab]), np.array([x[1] == "rev" for x in lab]), np.ones(N, bool)
        n_cand = [sum(g < x[0] for g, _, _ in w.laws) for x in lab]
        sid = D.stream_number(name + "[SEMI-SYNTHETIC]" * (name != "plant1"), seed, "real", "")
        more.update(labels=w.labels, info=dict(name=name, batch=4, row_split="both", split_id=j, response="real"))
    ds, dd = np.where(right, rng.random(N) * 0.3, nan), np.where(other, rng.random(N) * 0.4, nan)
    ns, nd = (np.nan_to_num(d, nan=9.0) <= C.EPS ** 2 for d in (ds, dd))
    fired, err = ns | nd, lambda x: np.abs(minutes(x) - th)
    fe, w0 = (th + rng.normal(size=N) - p.err_zero) / p.err_scale, rng.random(N) + 0.3
    if part == "syn":                            # the control's flat = the main stream's
        fe[rev[1::2]], w0[rev[1::2]] = fe[rev[::2]], w0[rev[::2]]
    rules, cal, mass = {"flat": dict(est=lit(fe), err=lit(err(fe)), lam=[0.0] * N)}, {}, {}
    for r in ("original", "reference", *P.ARMS):
        est = np.where(fired, (th + 1.2 * rng.normal(size=N) - p.err_zero) / p.err_scale, fe)
        lam = np.where(fired, np.where(rng.random(N) < 0.1, S8.LAM_CUT, rng.random(N)), 0.0)
        rules[r] = dict(est=lit(est), err=lit(np.where(fired, err(est), err(fe))), lam=lit(lam))
    for r in ("flat", "original", *P.ARMS):
        m, h = np.round(minutes(rules[r]["est"]), 6), w0 if r == "flat" else np.where(fired, rng.random(N) + 0.3, w0)
        lo, hi = np.round(m - 2 * h, 6), np.round(m + 2 * h, 6)
        cal[r] = dict(mean=lit(m), sd=lit(np.round(h, 6)), q025=lit(lo), q975=lit(hi), pit=[0.5] * N, cov=lit(((lo <= th) & (th <= hi)).astype(int)))
    for r, K in (("original", 1), *((a, len(t)) for a, t in P.ARMS.items())):
        x = rng.random((N, 1 + 2 * K))
        x[:, 1:1 + K] *= ns[:, None]
        x[:, 1 + K:] *= nd[:, None]
        x /= x.sum(1, keepdims=True)
        mass[r] = dict(U=[v if f else 1.0 for f, v in zip(fired, x[:, 0].tolist())], right=x[:, 1:1 + K].tolist(), other=x[:, 1 + K:].tolist())
    q, share = {c: [x[k] for x in lab] for k, c in enumerate((*Z.LABELS[part], "n"))}, np.where(ns, np.where(nd, rng.random(N), 1.0), 0.0)
    q.update(theta=lit(np.round(th, 6)), n_cand=lit(n_cand), d2_same_min=none(ds), d2_diff_min=none(dd), win=lit(ns.astype(int) + nd),
             same=lit(ns.astype(int)), k=lit(fired.astype(int)), wtrue=[float(v) if f else None for f, v in zip(fired, share)], fired=lit(fired))
    return dict(version=G.VERSION, study="v515", part=part, seed=seed, draw=j, sid=int(sid), M=C.M_PART, synthetic_response=part == "syn",
                taus={a: list(t) for a, t in P.ARMS.items()}, queries=q, rules=rules, calib=cal, mass=mass, seconds=1.0, manifest=mkey,
                development=dev, commit="", **more)


def queries(rec: dict, unit) -> list:
    """The queries of a raw record as dicts, with the cells composed by hand (veto: fired and lam > 1/3)."""
    out, q, r, c = [], rec["queries"], rec["rules"], rec["calib"]
    for i in range(len(q["n"])):
        fires = bool(q["fired"][i])
        use = fires and r["original"]["lam"][i] > 1.0 / 3.0
        src = dict(flat="flat", original="original", veto="original" if use else "flat", reference="reference", **{a: a if use else "flat" for a in P.ARMS})
        x = dict({k: v[i] for k, v in q.items()}, unit=unit, H=fires, use=use, err={k: r[s]["err"][i] for k, s in src.items()})
        for f, name in (("cov", "cov"), ("lo", "q025"), ("hi", "q975")):
            x[f] = {k: c[s][name][i] for k, s in src.items() if s in c}
        x["raw"] = {a: r[a]["err"][i] for a in P.ARMS}
        x["again"] = {a: fires and r[a]["lam"][i] > 1.0 / 3.0 for a in P.ARMS}
        x["mass"] = {a: (z["U"][i], z["right"][i], z["other"][i]) for a, z in rec["mass"].items()}
        out.append(x)
    return out


class Loops:
    """The measures and readings (Y, V) against plain loops over the raw records X; bad = the differences."""

    def __init__(self, X: dict, Y: dict, V: dict):
        self.X, self.Y, self.bad = X, Y, []
        self.syn()
        self.near()
        self.real()
        self.readings(V)

    def eq(self, what, a, b):
        if not (abs(a - b) <= 1e-9 or (math.isnan(a) and math.isnan(b))):
            self.bad.append(f"{what}: {a} {b}")

    def tq(self, what, t, v):
        """A t interval over the units."""
        self.eq(what, t["mean"], mean(v))
        if len(v) > 1:
            s = math.sqrt(sum((x - mean(v)) ** 2 for x in v) / (len(v) - 1))
            self.eq(what + " hi", t["hi"], mean(v) + M._tq(len(v) - 1) * s / math.sqrt(len(v)))

    def reopened(self, what, z, v):
        self.eq(what + " fired", z["fired"], sum(x["H"] for x in v))
        self.eq(what + " blocked", z["blocked"], sum(x["H"] and not x["use"] for x in v))
        for a in P.ARMS:
            o = [x["raw"][a] - x["err"]["flat"] for x in v if x["H"] and not x["use"] and x["again"][a]]
            for k, n in (("reopened", len(o)), ("harmful", sum(y > 1e-9 for y in o)), ("beneficial", sum(y < -1e-9 for y in o)),
                         ("tie", sum(abs(y) <= 1e-9 for y in o)), ("closed", sum(x["use"] and not x["again"][a] for x in v))):
                self.eq(f"{what} {a} {k}", z[a][k], n)

    def masses(self, what, z, v):
        v = [x for x in v if x["H"]]
        self.eq(what + " queries", z["queries"], len(v))
        if v:
            self.eq(what + " selection", z["selection"], mean([1 - x["wtrue"] for x in v]))
            for r in ("original", *P.ARMS):
                m = [x["mass"][r] for x in v]
                for k, y in (("U", [x[0] for x in m]), ("right", [sum(x[1]) for x in m]), ("other", [sum(x[2]) for x in m])):
                    self.eq(f"{what} {r} {k}", z[r][k], mean(y))
                self.eq(f"{what} {r} tau", z[r]["tau_other"][-1], mean([x[2][-1] for x in m]))
                self.eq(f"{what} {r} tau right", z[r]["tau_right"][0], mean([x[1][0] for x in m]))

    def syn(self):
        T, units, S = {}, sorted(k[1] for k in self.X if k[0] == "syn"), self.Y["syn"]
        for u in units:
            for x in queries(self.X["syn", u, None], u):
                part = "control" if x["stream"] == "control" else x["visit"]
                T.setdefault((Z.skey(x["mid"], x["gap"], x["b"]), part), []).append(x)
        per = lambda v, f: [mean([f(x) for x in v if x["unit"] == u]) for u in units]
        exc, gains, self.holds, eq, tq = {}, {}, {}, self.eq, self.tq
        for s in Z.SETTINGS:
            k = Z.skey(*s)
            z, f, r, c = S["settings"][k], T[k, "first"], T[k, "rev"], T[k, "control"]
            lim = max(0.0, mean([x["err"]["flat"] - x["err"]["reference"] for x in r])) * 2 / 3
            eq(f"{k} limit", z["limit"], lim)
            for w in Z.TESTED:
                y, up, lost = z["cells"][w], lambda x, w=w: x["err"]["flat"] - x["err"][w], lambda x, w=w: x["cov"]["original"] - x["cov"][w]
                ratio, gain, loss = mean([x["err"][w] for x in f]) / mean([x["err"]["flat"] for x in f]), mean([up(x) for x in r]), mean([lost(x) for x in f + r])
                eq(f"{k} {w} ratio", y["ratio"], ratio)
                tq(f"{k} {w} gain", y["gain"], per(r, up))
                tq(f"{k} {w} control", y["control"], per(c, up))
                tq(f"{k} {w} loss", y["loss"], [0.5 * (a + b) for a, b in zip(per(f, lost), per(r, lost))])
                tq(f"{k} {w} excess", y["excess"], [-v for v in per(f, up)])
                tq(f"{k} {w} excess n = 1", y["excess_1"], [-v for v in per([x for x in f if x["n"] == 1], up)])
                h = [ratio <= 1.02 + 1e-9, gain >= lim - 1e-9, loss <= 0.02 + 1e-9]
                self.holds[k, w] = all(h)
                self.bad += [f"{k} {w} readings"] * ([y["holds"][i] for i in "123"] != h or y["all"] != all(h))
                for n in (1, 3):
                    exc[k, w, n] = -mean([up(x) for x in f if x["n"] <= n])
                gains[k, w, "rev"], gains[k, w, "control"] = gain, mean([up(x) for x in c])
            for p, v in (("first", f), ("rev", r), ("control", c)):
                for w in Z.CELLS:
                    for n in (1, 2, 3):
                        eq(f"{k} {p} {w} by n", z["by_n"][p][w][n - 1], mean([x["err"][w] for x in v if x["n"] == n]))
                for w in Z.CAL:
                    eq(f"{k} {p} {w} coverage", z["coverage"][w][p], mean([x["cov"][w] for x in v]))
                    eq(f"{k} {p} {w} width", z["width"][w][p], mean([x["hi"][w] - x["lo"][w] for x in v]))
                for a in P.ARMS:
                    tq(f"{k} {p} {a} - veto", z["pairs"][a][p], per(v, lambda x, a=a: x["err"][a] - x["err"]["veto"]))
                self.masses(f"{k} {p} mass", z["mass"][p], v)
                self.masses(f"{k} {p} mass n = 2", z["mass"][p]["by_n"][1], [x for x in v if x["n"] == 2])
                self.reopened(f"{k} {p} reopened", z["reopened"][p], v)
        for p in Z.PARTS:
            self.reopened(f"all {p}", S["reopened"][p], [x for s in Z.SETTINGS for x in T[Z.skey(*s), p]])
        self.pos = {(w, n): mean([max(0.0, exc[k, w, n]) for k in NINE]) for w in Z.TESTED for n in (1, 3)}
        self.gain = {(w, p): mean([gains[k, w, p] for k in NINE]) for w in Z.TESTED for p in ("rev", "control")}
        for w in Z.TESTED:
            eq(f"{w} excess n = 1", S["excess"]["n = 1"][w]["value"], self.pos[w, 1])
            eq(f"{w} excess n <= 3", S["excess"]["n <= 3"][w]["value"], self.pos[w, 3])
            for p in ("rev", "control"):
                eq(f"{w} gain {p}", S["gain"][p][w]["mean"], self.gain[w, p])
        if len(units) > 1:                       # an interval and a share's interval, the seeds resampled by hand
            d = {(k, w): per([x for x in T[k, "first"] if x["n"] == 1], lambda x, w=w: x["err"][w] - x["err"]["flat"]) for k in NINE for w in ("fixed", "veto")}
            at = lambda w, c: mean([max(0.0, sum(a * b for a, b in zip(c, d[k, w])) / len(units)) for k in NINE])
            b = [(at("fixed", c), at("veto", c)) for c in M.boot_weights(len(units), 515)]
            for name, v in (("ci", [x for x, _ in b]), ("of_veto_ci", [x / y for x, y in b if y > 0])):
                for a, q in zip(S["excess"]["n = 1"]["fixed"][name], np.quantile(v, (0.025, 0.975))):
                    eq(f"fixed's excess, {name}", a, float(q))

    def near(self):
        near, self.n15 = [x for k in sorted(k for k in self.X if k[0] == "near") for x in queries(self.X[k], k)], {}
        conf = lambda x: f"b{x['b']} {x['config']}"
        names = sorted({conf(x) for x in near})
        self.bad += ["near: not seven configurations"] * (len(names) != 7)
        for lv in (10, 15):
            Y, d = self.Y["near"][str(lv)], {}
            for k in names:
                v, z = [x for x in near if x["level"] == lv and conf(x) == k], Y["configs"][k]
                for w in Z.CELLS[1:]:
                    d[k, w] = [x["err"][w] - x["err"]["flat"] for x in v]
                    self.tq(f"near {lv} {k} {w}", z["excess"][w], d[k, w])
                self.eq(f"near {lv} {k} borrowed", z["borrowed"], sum(x["use"] for x in v))
                self.masses(f"near {lv} {k} mass", z["mass"], v)
                self.reopened(f"near {lv} {k} reopened", z["reopened"], v)
            for w in Z.TESTED:
                pos = mean([max(0.0, mean(d[k, w])) for k in names])
                self.eq(f"near {lv} {w} excess", Y["excess"][w]["value"], pos)
                self.eq(f"near {lv} {w} per redraw", Y["excess"][w]["per_unit"], mean([max(0.0, y) for k in names for y in d[k, w]]))
                if lv == 15:
                    self.n15[w] = pos

    def real(self):
        self.q = {}
        for a in Z.REAL:
            Y, runs = self.Y[a], {k[1:]: queries(self.X[k], k) for k in self.X if k[0] == a}
            seeds = sorted({s for s, _ in runs})

            def over(f, on, runs=runs, seeds=seeds):       # per run, the seed's runs, the seeds
                return mean([mean([mean([f(x) for x in v if on(x)]) for (s, _), v in runs.items() if s == u]) for u in seeds])
            mae = lambda w, vis: over(lambda x: x["err"][w], lambda x: x["n"] <= 3 and x["visit"] == vis)
            for w in Z.CELLS:
                self.q[a, w, "ratio"] = mae(w, "first") / mae("flat", "first")
                self.eq(f"{a} {w} first ratio", Y["cells"][w]["first"]["ratio"], self.q[a, w, "ratio"])
                self.q[a, w, "gain"] = mae("flat", "rev") - mae(w, "rev")
                self.eq(f"{a} {w} gain", Y["cells"][w]["gain"], self.q[a, w, "gain"])
            for w in Z.CAL:
                self.q[a, w, "cov"] = over(lambda x, w=w: x["cov"][w], lambda x: x["theta"] != 30.0)
                self.eq(f"{a} {w} coverage", Y["coverage"][w]["theta* < 30"]["all"], self.q[a, w, "cov"])
            al = [x for v in runs.values() for x in v]
            for vis in ("first", "rev"):
                mine = [x for x in al if x["visit"] == vis]
                for w in Z.CELLS:
                    self.eq(f"{a} {vis} {w} by n", Y["by_n"][vis][w][4], mean([x["err"][w] for x in mine if x["n"] == 5]))
                self.reopened(f"{a} {vis} reopened", Y["reopened"][f"{vis}, n <= 6"], mine)
                self.masses(f"{a} {vis} mass", Y["mass"][vis], [x for x in mine if x["n"] <= 3])

    def readings(self, V):
        g, q, third = self.gain, self.q, lambda x: 2 / 3 * max(0.0, x)
        for a in P.ARMS:
            kept = [k for k in (Z.skey(m, 5, b) for m in MIDS for b in (4, 10, 20)) if self.holds[k, "veto"]]
            loss = {r: q[r, "original", "cov"] - q[r, a, "cov"] for r in Z.REAL}
            want = [("1", self.pos[a, 1], 0.5 * self.pos["veto", 1], -1), ("1", self.pos[a, 3], 0.5 * self.pos["veto", 3], -1),
                    ("2", g[a, "rev"], third(g["veto", "rev"]), 1), ("2", g[a, "control"], third(g["veto", "control"]), 1),
                    ("3", self.n15[a], 0.5 * self.n15["veto"], -1), ("4", sum(self.holds[k, a] for k in kept), len(kept), 1),
                    ("4", q["R4", a, "ratio"], 1.02, -1), ("4", q["P4", a, "ratio"], 1.02, -1),
                    ("4", q["R4", a, "gain"], third(q["R4", "reference", "gain"]), 1), ("4", loss["R4"], 0.02, -1), ("4", loss["P4"], 0.02, -1)]
            got, met = V["arms"][a], {r: True for r in "1234"}
            for x, (r, v, lim, s) in zip(got["conditions"], want):
                m = v >= lim - 1e-9 if s > 0 else v <= lim + 1e-9
                met[r] = met[r] and m
                self.eq(f"{a} reading {r} value", x["value"], float(v))
                self.eq(f"{a} reading {r} limit", x["limit"], float(lim))
                self.bad += [f"{a} reading {r}: {x['what']}"] * (x["reading"] != r or x["met"] != m)
            if len(got["conditions"]) != len(want) or got["met"] != met or got["passes"] != all(met.values()):
                self.bad.append(f"{a}: readings")
        ps = [a for a in P.ARMS if V["arms"][a]["passes"]]
        self.bad += ["decision"] * (V["choice"] != (None if not ps else ps[0] if len(ps) == 1 else "fixed"))


def folder(td, seeds=None, real: int = 1) -> Path:
    """A folder with its manifest and made-up records: a development set, or the study's own 150 runs (seeds None)."""
    p, m = Path(td), RUN.manifest(seeds, real, seeds is None)
    C.write_manifest(p, m)
    for k, n in G.runs(seeds, real).items():
        D.write_json_atomic(str(p / f"{n}.json"), made(k, m["key"], seeds is not None))
    return p


def t_summary():
    with tempfile.TemporaryDirectory() as td:
        p = folder(td, (9101, 9102, 9103), 2)
        out, go = quiet(Z.main, ["--dir", str(p), "--dev"]), lambda: Z.main(["--dir", str(p), "--dev"])
        m, X = Z.load(p, False)
        Y = Z.measures(X)
        V = Z.readings(Y)
        bad = Loops(X, Y, V).bad
        ok(f"the summary on made-up records ({len(X)} runs, {sum(len(r['queries']['n']) for r in X.values())} queries, lam at 1/3 included): every "
           "setting's readings, intervals, errors by n, coverage, component weights, reopened and closed decisions, the near-repeats, R4 and P4, the "
           "four readings and the decision = loops over the raw records", not bad, f"{len(bad)}: " + "; ".join(bad[:5]))
        md, J = (p / "tables.md").read_text(encoding="utf-8"), json.loads((p / "summary.json").read_text(encoding="utf-8"))
        at = [md.index(x) for x in (
            "**DEVELOPMENT SET (seeds 9101 9102 9103)", V["verdict"], "## Readings (all four required)", "- veto + fixed: **", "- veto + mixture: **",
            "### The same aggregates for every cell", "## v5.14's readings in the 36 settings", "### Map", "### Reading 1: first visits",
            "### Reading 2: revisits", "### Reading 3: coverage lost", "## Error by n", "## Coverage of the 95 % interval", "## Neighbour mass",
            "## Decisions a veto recomputed", "## Near-repeats", "### Nominal 15 min", "### Nominal 10 min", "## R4 and P4")]
        ok("tables.md: development mark, verdict and the four readings per arm first, then the 36 readings with intervals, error by n, coverage, "
           "neighbour mass, reopened decisions, the real parts; every table whole; printed", at == sorted(at) and whole(md) and md in out
           and "SYNTHETIC RESPONSES" in md)
        ok("summary.json: the same verdict, the measures, manifest key, limits, arms", J["readings"]["verdict"] == V["verdict"]
           and len(J["measures"]["syn"]["settings"]) == 36 and J["manifest"] == m["key"] and J["taus"]["mixture"] == [0.0, 0.5, 1.0, 2.0]
           and J["limits"]["harm"] == 0.5 and "not compared with saved runs" in J["saved"])

        def stops(name: str, change, words: str) -> bool:
            f = p / name
            old = f.read_bytes()
            rec = json.loads(old)
            change(rec)
            f.write_text(json.dumps(rec), encoding="utf-8")
            r = refused(go, words) and refused(go, name)
            f.write_bytes(old)
            return r
        hit = lambda r: r["queries"]["fired"].index(True)
        idle = lambda r: r["queries"]["fired"].index(False)

        def key_(r): r["manifest"] = "0" * 64
        def seed_(r): r["seed"] = 9102
        def taus_(r): r["taus"]["fixed"] = [1.0]
        def label_(r): r["queries"]["n"][0] = 2
        def theta_(r): r["queries"]["theta"][0] += 1
        def cand_(r): r["queries"]["n_cand"][0] += 1
        def fire_(r): r["queries"]["win"][hit(r)] = 0
        def err_(r): r["rules"]["mixture"]["err"][hit(r)] += 0.3
        def flat_(r): r["rules"]["fixed"]["est"][idle(r)] += 0.01
        def lam_(r): r["rules"]["fixed"]["lam"][hit(r)] = 1.5
        def cover_(r): r["calib"]["mixture"]["cov"][hit(r)] ^= 1
        def mean_(r): r["calib"]["fixed"]["mean"][hit(r)] += 0.1
        def mass_(r): r["mass"]["mixture"]["U"][hit(r)] += 1e-6
        def shape_(r): r["mass"]["mixture"]["other"] = [x[:3] for x in r["mass"]["mixture"]["other"]]
        def idle_(r): r["mass"]["fixed"]["U"][idle(r)] = 0.9
        def sid_(r): r["sid"] += 1
        def real_(r): r["synthetic_response"] = False
        def control_(r):
            i = r["queries"]["stream"].index("control")
            for a in r["rules"]:
                r["rules"][a]["err"][i] += 1e-7 if a == "flat" or not r["queries"]["fired"][i] else 0.0
        for f, w in ((key_, "manifest not of this run"), (seed_, "seed not of this run"), (taus_, "taus not of this run"),
                     (label_, "queries not those"), (theta_, "theta* is not the design's"), (cand_, "candidates not those"),
                     (fire_, "does not fire exactly"), (err_, "mixture: errors are not |estimate"), (flat_, "fixed: does not fire and is not flat"),
                     (lam_, "fixed: lam outside"), (cover_, "coverage flags of mixture"), (mean_, "posterior means of fixed"),
                     (mass_, "component weights of mixture"), (shape_, "component weights of mixture"), (idle_, "component weights of fixed"),
                     (sid_, "stream number"), (real_, "synthetic mark"), (control_, "the control's flat")):
            ok(f"... a record with a changed {f.__name__.strip('_')} stops the summary, named", stops("syn_s9101.json", f, w), w)

        def rows_(r): r["rows"]["10"]["hist"][0][0] += 1
        def split_(r): r["info"]["split_id"] = 951
        ok("... other rows of a near-repeat, another stream of R4", stops("near_s9101_r01.json", rows_, "rows not those")
           and stops("R4_s9102_k950.json", split_, "not the stream of its name"))
        keep, Z.saved = Z.saved, lambda key, rec: ["original est"]
        try:
            ok("... a real redraw that is not the saved one", refused(go, "not the saved numbers of"))
        finally:
            Z.saved = keep
        f = p / "P4_s9103_k951.json"
        f.rename(p / "away")
        ok("... a missing run", refused(go, "1 of 21 runs missing"))
        (p / "away").rename(f)
        ok("a development folder is not the study's", refused(lambda: Z.main(["--dir", str(p)]), "asked: the study set"))
        for o in (G.DIR, "figs/recall/s15/V5.15/dev", str(C.ROOT / G.DIR)):
            ok(f"... a development summary into {o.replace(str(C.ROOT), 'ROOT')}: refused",
               refused(lambda: Z.main(["--dir", str(p), "--dev", "--out", o]), "study folder"))
        old = json.loads((p / "manifest.json").read_text())
        old["design"]["tau"]["mixture"][3] = 3.0
        (p / "manifest.json").write_text(json.dumps(old))
        ok("... a manifest of another design", refused(go, "the design is not this code's"))
    with tempfile.TemporaryDirectory() as td:
        p = folder(td)
        there = all(Z.saved_file(k).is_file() for k in G.runs() if k[0] != "syn")
        ok("the study's own runs with made-up numbers: refused as a development set" + ", and because the real redraws are not the saved ones" * there,
           refused(lambda: Z.main(["--dir", str(p), "--dev"]), "asked: the development set")
           and (not there or refused(lambda: Z.main(["--dir", str(p)]), "not the saved numbers of")))
        keep, Z.saved = Z.saved, lambda key, rec: []
        try:
            quiet(Z.main, ["--dir", str(p)])
        finally:
            Z.saved = keep
        md, J = (p / "tables.md").read_text(encoding="utf-8"), json.loads((p / "summary.json").read_text(encoding="utf-8"))
        X = {k: json.loads((p / f"{n}.json").read_text(encoding="utf-8")) for k, n in G.runs().items()}
        Y = Z.measures(X)
        ok("... with that comparison off, study mode writes the summary of all 150 (= loops over the records; not marked development; 30 of 30 redraws "
           "of each real part named)", J["runs"] == 150 and J["development"] is None and "DEVELOPMENT" not in md and whole(md) and len(J["seeds"]) == 60
           and not Loops(X, Y, Z.readings(Y)).bad and J["readings"]["verdict"] == Z.readings(Y)["verdict"]
           and (not there or J["saved"].count("30 of 30") == 3))


# ------------------------------------------------------------------------------------------------ manifest, seeds, committed code, launcher
def t_manifest():
    st, a, part = RUN.manifest(is_study=True), RUN.manifest((DEV, 9001), 2), lambda r: RUN.parse(r)[0]
    ok("the study: 150 runs, 60 synthetic seeds 2500-2559 and the 30 redraws each of v5.13 and v5.8 (R4, P4); the key does not depend on the seeds",
       {p: sum(part(r) == p for r in st["runs"]) for p in G.PARTS} == dict(syn=60, near=30, R4=30, P4=30) and st["key"] == a["key"]
       and {"syn_s2500", "syn_s2559", "near_s2300_r00", "near_s2302_r09", "R4_s1080_k400", "P4_s1082_k429"} <= set(st["runs"])
       and all({k[1:] for k in G.runs() if k[0] == p} == {k[1:] for k in S8.runs() if k[0] == p} for p in Z.REAL)
       and {k[1:] for k in G.runs() if k[0] == "near"} == set(G3.runs()) and not st["development"] and a["development"])
    ok("... every digest of code and data a record depends on: the new modules, v5.13's and v5.14's generators, the core, calib's five",
       set(st["code"]) == {f"tools/recall_explore/{f}.py" for f in ("core", "disperse", "gen_v513", "gen_v514", "gen_v515", "run_v515")} | {
           f"calib/recall/{f}.py" for f in ("dim_screen", "dim_real", "dim_borrow", "borrow_rules", "summarize_v58")}
       and set(st["data"]) == set(C.DATA) and st["spec"]["file"] == G.SPEC)
    ok("... launch order: the long runs first", [part(x) for x in RUN.ordered(a["runs"])] == ["syn"] * 2 + ["R4"] * 4 + ["P4"] * 4 + ["near"] * 4)
    ok("the constants are the specification's (precheck)", RUN.precheck() is None and RUN.spec_numbers() == dict(
        taus=(0.0, 0.5, 1.0, 2.0), var=1.3125, fixed=1.146, seeds=(2500, 2559), eps=0.45, W=0.25))
    keep, P.TAUS = P.TAUS, (0.0, 0.5, 1.0, 2.5)
    try:
        ok("... another tau: refused", refused(RUN.precheck, "tau, W, eps or the seeds"))
    finally:
        P.TAUS = keep
    with tempfile.TemporaryDirectory() as td:
        d, x = str(Path(td) / "dev"), str(Path(td) / "devx")
        go, rec, com = lambda *v: RUN.main(list(v)), G.record, RUN.uncommitted

        def never(*a, **k):
            raise AssertionError("a filter run was started")
        G.record = never
        try:
            quiet(go, "manifest", "--out", d, "--seeds", "9000")
            quiet(go, "manifest", "--out", d, "--seeds", "9000")
            ok("a resumed launch with the same code, design and runs passes; other runs are refused",
               quiet(go, "jobs", "--out", d).split() == ["syn_s9000", "R4_s9000_k950", "P4_s9000_k950", "near_s9000_r00"]
               and refused(lambda: go("manifest", "--out", d, "--seeds", "9000", "9001"), "different: runs"))
            new = lambda *v: ("manifest", "--out", x, *v)
            run = lambda n, o=d: ("run", n, "--out", o)
            for v, w in ((new("--seeds", "9000", "2559"), "study seed of v5.15"), (new("--seeds", "2400"), "study seed of v5.14"),
                         (new("--seeds", "2301"), "study seed of v5.13"), (new("--seeds", "1081"), "study seed of v5.8"),
                         (new("--seeds", "1091"), "frozen v5.12"), (new(), "needs --seeds"), (new("--seeds", "9", "--real", "0"), "at least 1"),
                         (("manifest", "--out", G.DIR, "--seeds", "9000"), "may not write to the study folder"),
                         (("manifest", "--out", G.DIR + "/dev", "--seeds", "9000"), "may not write to the study folder"),
                         (run("syn_s2500"), "study seed of v5.15"), (run("syn_s2400"), "study seed of v5.14"),
                         (run("near_s2300_r00"), "study seed of v5.13"), (run("R4_s1080_k400"), "study seed of v5.8"),
                         (run("R4_s9000_k400"), "split id 400 is the study's"), (run("P4_s9000_k529"), "frozen v5.12"),
                         (run("syn_s1090"), "frozen v5.12"), (run("syn_s9001"), "is not a run of"), (run("syn_s09000"), "not the name of"),
                         (run("E4_s9000_k950"), "not the name of"), (run("syn_s9000", x), "manifest.json is missing")):
                ok(f"{' '.join(v).replace(td, 'DIR')}: refused ({w})", refused(lambda: go(*v), w) and not Path(x).exists())
            RUN.uncommitted = lambda root=None: []
            ok("--study: only the study's runs, no --seeds, no --real", all(refused(lambda: go(*v, "--study"), w) for v, w in (
                (run("syn_s9000"), "not a run of the study"), (run("near_s2300_r10"), "not a run of the study"), (run("syn_s2500"), "is not a run of"),
                (new("--seeds", "2500"), "takes no --seeds"), (new("--real", "3"), "takes no --real"))))
            G.record = lambda part, seed, j=None: dict(version=G.VERSION, queries=dict(n=[1]), seconds=0.0, ran=[part, seed, j])
            quiet(go, "manifest", "--out", x, "--study")
            quiet(go, *run("syn_s2500", x), "--study")
            quiet(go, *run("R4_s1082_k429", x), "--study")
            z = [json.loads((Path(x) / f"{n}.json").read_text()) for n in ("syn_s2500", "R4_s1082_k429")]
            ok("... from committed code (a stand-in for the filter): the study's manifest and runs go ahead; the JSON has the manifest's key, development "
               "false; a development run into that folder is refused", len(quiet(go, "jobs", "--out", x).split()) == 150
               and [r["ran"] for r in z] == [["syn", 2500, None], ["R4", 1082, 429]] and all(r["manifest"] == st["key"] and r["development"] is False for r in z)
               and refused(lambda: go(*run("syn_s9000", x)), "is not a run of"))
            G.record = never
            shutil.rmtree(x)
            RUN.uncommitted = lambda root=None: [" M tools/recall_explore/disperse.py"]
            ok("--study with uncommitted code: refused at the launch and at a run, naming the file",
               all(refused(lambda: go(*v, "--study"), "disperse.py") for v in (new(), run("syn_s2500", x))) and not Path(x).exists())
            RUN.uncommitted = com
            f = Path(d) / "manifest.json"
            m = json.loads(f.read_text())
            f.write_text(json.dumps(dict(m, key="0" * 64)))
            ok("an edit of the code during a launch stops the runs that have not started", refused(lambda: go(*run("syn_s9000")), "changed since the launch"))
            m["code"]["tools/recall_explore/disperse.py"] = "0" * 64
            f.write_text(json.dumps(m))
            ok("... and a later launch into the folder", refused(lambda: go("manifest", "--out", d, "--seeds", "9000"), "code tools/recall_explore/disperse.py"))
        finally:
            G.record, RUN.uncommitted = rec, com


def sandbox(root: Path, add: bool = True):
    """A repository with a calib, a tools/recall_explore and the launcher in a gitignored figs/; returns git."""
    git = lambda *a: subprocess.run(["git", "-C", str(root), "-c", "user.name=t", "-c", "user.email=t@example.invalid", "-c", "commit.gpgsign=false",
                                     *a], capture_output=True, text=True)
    for name, text in ((".gitignore", "figs/\n__pycache__/\n.venv/\ndev*/\ncalls\njobs\n"), ("calib/a.py", "a"), ("tools/recall_explore/core.py", "c")):
        (root / name).parent.mkdir(parents=True, exist_ok=True)
        (root / name).write_text(text)
    (root / RUN.LAUNCHER).parent.mkdir(parents=True, exist_ok=True)
    shutil.copy(LAUNCHER, root / RUN.LAUNCHER) if LAUNCHER.is_file() else (root / RUN.LAUNCHER).write_text("x")
    git("init", "-q")
    git("add", "-A")
    if add:
        git("add", "-f", RUN.LAUNCHER)
    git("commit", "-q", "-m", "sandbox")
    return git


def t_committed():
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        ok("no repository: refused", RUN.uncommitted(root)[0].startswith("git status failed"))
        git = sandbox(root, add=False)
        ok("the launcher not added (figs/ is ignored, git status alone is empty): named as not in HEAD",
           git("status", "--porcelain").stdout == "" and RUN.uncommitted(root) == [f"not in HEAD: {RUN.LAUNCHER}"])
        git("add", "-f", RUN.LAUNCHER)
        git("commit", "-q", "-m", "launcher")
        (root / "docs").mkdir()
        (root / "docs/note.md").write_text("x")
        ok("calib, tools/recall_explore and the launcher committed: nothing, whatever else is new", RUN.uncommitted(root) == [])
        for name in ("calib/a.py", "tools/recall_explore/core.py", RUN.LAUNCHER):
            f = root / name
            old, seen = f.read_text(), []
            f.write_text(old + "# x")
            seen.append(RUN.uncommitted(root))
            f.unlink()
            seen.append(RUN.uncommitted(root))
            f.write_text(old)
            ok(f"... {name} changed or deleted: named; restored: nothing", all(len(x) == 1 and name in x[0] for x in seen) and RUN.uncommitted(root) == [])
        (root / "tools/recall_explore/new.py").write_text("x")
        ok("... a new file in tools/recall_explore: named", RUN.uncommitted(root) == ["?? tools/recall_explore/new.py"])


STUB = '''#!/bin/bash
echo "$*" >> "$STUB_LOG"
out=""; a=("$@"); for ((i = 0; i < $#; i++)); do [ "${a[$i]}" = --out ] && out=${a[$((i + 1))]}; done
case "$3" in
  manifest) [ -n "$STUB_NO" ] && { echo "manifest said no" >&2; exit 1; }; mkdir -p "$out"; exit 0 ;;
  jobs) cat "$STUB_JOBS"; exit 0 ;;
esac
[ "$4" = "$STUB_FAIL" ] && exit 3
echo x > "$out/$4.json"
'''


def t_launcher():
    if not LAUNCHER.is_file():
        print("SKIP  the launcher is not here (figs/ is not in the repository)")
        return
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        git = sandbox(root)
        (root / ".venv/Scripts").mkdir(parents=True)
        py = root / ".venv/Scripts/python"
        py.write_text(STUB, encoding="utf-8")
        py.chmod(0o755)
        names, slog, jobs = RUN.ordered(G.runs().values()), root / "calls", root / "jobs"
        jobs.write_text("\n".join(names) + "\n")

        def go(fail="", no="", **env):
            base = dict({k: v for k, v in os.environ.items() if not k.startswith("BRPC_")}, STUB_FAIL=fail, STUB_NO=no, STUB_LOG=str(slog), STUB_JOBS=str(jobs))
            return subprocess.run(["/bin/bash", str(root / RUN.LAUNCHER)], capture_output=True, text=True, env=dict(base, **env))
        head, out, log = git("rev-parse", "HEAD").stdout.strip(), root / G.DIR, root / "figs/recall/logs/s15_v515_run.log"
        r = go(fail=names[7], BRPC_V515_WORKERS="3")
        ok("a failed run is logged and MISSING, exit code 1; the others are there", r.returncode == 1
           and set(names) - {p.stem for p in out.glob("*.json")} == {names[7]} and f"DONE {names[7]} rc=3" in log.read_text()
           and log.read_text().count("MISSING") == 1, r.stderr)
        t = (out / f"{names[0]}.json").stat().st_mtime_ns
        r = go()
        T, calls, mod = log.read_text(), slog.read_text().splitlines(), "-m tools.recall_explore.run_v515"
        run = lambda n, k=" --study", o=G.DIR: f"{mod} run {n} --out {o}{k}"
        ok("... again: only the missing one runs, exit code 0; START with commit, 0 uncommitted files, 150 runs, 6 workers by default",
           r.returncode == 0 and (out / f"{names[0]}.json").stat().st_mtime_ns == t and T.count("ALLDONE") == 2 and "DEVELOPMENT" not in T
           and all(f"commit {head} dirty 0 runs 150 workers {w}" in T for w in (3, 6)))
        ok("... the manifest of the study first, then its jobs, each with --study", [c for c in calls if " run " not in c]
           == [f"{mod} manifest --out {G.DIR} --study", f"{mod} jobs --out {G.DIR}"] * 2
           and sorted(c for c in calls if " run " in c) == sorted([run(n) for n in names] + [run(names[7])]) and calls[2] in [run(n) for n in names[:3]])
        dev, few = root / "dev", ["syn_s9000", "R4_s9000_k950"]
        jobs.write_text("\n".join(few) + "\n")
        (root / "tools/recall_explore/new.py").write_text("x")
        r = go(BRPC_V515_SEEDS="9000 9001", BRPC_V515_OUT=str(dev), BRPC_V515_REAL="2")
        dl, new = (dev / "s15_v515_run.log").read_text(), slog.read_text().splitlines()[len(calls):]
        ok("a development set: its seeds, folder and log, no --study, marked DEVELOPMENT, uncommitted files counted", r.returncode == 0
           and {p.stem for p in dev.glob("*.json")} == set(few) and "DEVELOPMENT seeds 9000 9001 real 2" in dl and " dirty 1 runs 2" in dl
           and log.read_text() == T and new[0] == f"{mod} manifest --out {dev} --seeds 9000 9001 --real 2"
           and sorted(new[2:]) == sorted(run(n, "", dev) for n in few))
        state = lambda: (log.read_text(), sorted(p.name for p in root.iterdir()), len([c for c in slog.read_text().splitlines() if " run " in c]))
        s = state()
        for env, w in ((dict(BRPC_V515_SEEDS="9000"), "together"), (dict(BRPC_V515_OUT=str(root / "dev2")), "together"),
                       (dict(BRPC_V515_REAL="2"), "development runs only"), (dict(BRPC_V515_WORKERS="0"), "WORKERS 0"),
                       (dict(BRPC_V515_WORKERS="two"), "WORKERS two")):
            r = go(**env)
            ok(f"... {' '.join(f'{k}={v}' for k, v in env.items()).replace(td, '.')}: refused, nothing started", r.returncode == 1 and w in r.stderr
               and "Nothing started" in r.stderr and state() == s)
        r = go(no="1")
        ok("... a refusal of the manifest step (seeds, folder, committed code, precheck, other code): its words shown, nothing started",
           r.returncode == 1 and "manifest said no" in r.stderr and "Nothing started" in r.stderr and state() == s)
        jobs.write_text("")
        r = go()
        ok("... no list of runs: nothing started", r.returncode == 1 and "lists no runs" in r.stderr and state() == s)


# ------------------------------------------------------------------------------------------------ the earlier studies, the smoke
def t_old():
    """The summaries of v5.13 and v5.14 still write the bytes that are there."""
    for S, d in ((Z3, G3.DIR), (Z4, G4.DIR)):
        if not (C.ROOT / d / "summary.json").is_file():
            print(f"SKIP  {d} is not here (figs/ is not in the repository)")
            continue
        with tempfile.TemporaryDirectory() as td:
            quiet(S.main, ["--dir", str(C.ROOT / d), "--out", td])
            ok(f"{S.VERSION}: tables.md and summary.json of {d} byte for byte",
               all((Path(td) / f).read_bytes() == (C.ROOT / d / f).read_bytes() for f in ("tables.md", "summary.json")))


def t_smoke():
    d = os.environ.get("BRPC_V515_SMOKE")
    if not d:
        print("SKIP  t_smoke: set BRPC_V515_SMOKE to the folder of a development launch")
        return
    m, X = Z.load(d, False)
    Y = Z.measures(X)
    bad = Loops(X, Y, Z.readings(Y)).bad
    ok(f"the smoke of the launcher ({len(X)} runs, {sum(len(r['queries']['n']) for r in X.values())} queries): every check of a record passed; the "
       "measures and readings = loops over the raw records", not bad, f"{len(bad)} differences")


def main(argv=None) -> int:
    t0, names = time.perf_counter(), list(sys.argv[1:] if argv is None else argv)
    for fn in (t_shift, t_draw, t_tau0, t_grid, t_streams, t_saved, t_readings, t_v514, t_summary, t_manifest, t_committed, t_launcher, t_old,
               t_smoke):
        if not names or fn.__name__ in names:
            t1 = time.perf_counter()
            fn()
            print(f"      {fn.__name__} {time.perf_counter() - t1:.0f} s", flush=True)
    print(f"{'all' if not names else 'the named'} checks passed ({time.perf_counter() - t0:.0f} s)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
