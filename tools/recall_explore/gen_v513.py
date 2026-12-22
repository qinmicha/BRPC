"""v5.13 generator: matched-history retrieval audit on the real mode-1 rows (specification docs/notes/v513_spec.md, binding).

Rows.  physical_data.csv mode 1, row id = t - 1 (200 per level), the duplicate id 179 removed (dim_real.V55_DROP).  Per seed, redraw
and level l one generator default_rng([513, seed, redraw, l]):
  10 and 15 min   the near-repeat query first: 20 of the eligible ids (mode-0 theta of the same t between 0.5 and 2 min below the
                  level: 24 and 22 ids); the history: 120 of the ids that are NOT eligible (so no eligible id is ever in a history);
                  the queries: the 60 ids left;
  other levels    history 120 ids, queries 60 ids of one permutation.
History = 6 blocks and queries = 3 blocks of 20 rows (n = 1, 2, 3 = the blocks in order), all disjoint.  A batch of b rows = the
first b rows of its block (4 in 10 in 20).
Histories, one closed segment at a time, at b = 4, 10, 20 (configurations):
  K1       the six batches of the blocks: one entrance;
  K1of12   (b = 4, 10) twelve batches: those six, then six from the unused ten rows (positions 10-19) of the same blocks (b = 4: the
           first four of them, 10-13); the first entrance alone;
  K7of12   the same twelve batches and the very same smoothed laws, all seven entrances.
The first entrance's window is K1's, so its distances are K1's; only its smoothing has seen six more batches.
Comparisons: every query (level, n) against the exact level's history and against each adjacent level's, separately.  The near-repeat
query (n = 1): the same inputs (mode 0 and mode 1 share x at every t), mode-0 responses and theta, against the history of its
nominal level, scored against its batch-mean theta.
Rules (W = 0.25): eps 0.20, eps 0.45, schedule (core.SCHEDULE by b, n and K = the number of candidate windows: 1 for K1 and K1of12,
7 for K7of12), and flat.  Every rule's evidence is that of its own prior.  The veto is composed by the summary.
Pairing.  One stream number per (seed, redraw): every history is its own closed segment at positions 0-11 (K1: 0-5), smoothed by a
fresh fuser of the same seed, and the query (level l, n) sits at position 12 + 3 l + n - 1 in every bank.  So a query's filter uses
the same random numbers against every history, configuration, rule and batch size, and the flat filter is one per (b, query)."""
from __future__ import annotations

import time
from typing import Dict, Sequence

import numpy as np

from calib.recall import dim_real as R

from . import core as C

STUDY = "v513"
VERSION = "v5.13 matched-history retrieval audit"
SPEC = "docs/notes/v513_spec.md"
DIR = "figs/recall/s13/v5.13"
GEN = "tools/recall_explore/gen_v513.py"
SEEDS, REDRAWS = C.STUDY_SEEDS[STUDY], 10            # 2300-2302
TAG = 513
BLOCK, N_HIST, N_QUERY = 20, 6, 3
SIZES = (4, 10, 20)
CONFIGS = {4: ("K1", "K1of12", "K7of12"), 10: ("K1", "K1of12", "K7of12"), 20: ("K1",)}
K_OF = {"K1": 1, "K1of12": 1, "K7of12": 7}
NEAR = {10: 24, 15: 22}                          # nominal level (min): its number of eligible rows (checked)
NEAR_LO, NEAR_HI = 0.5, 2.0                      # mode-0 theta that much below the level (min)
T_QUERY, T_NEAR = 12, 30                         # positions of the queries and of the near-repeat batches
RULE_EPS = {"0.20": 0.20, "0.45": 0.45, "schedule": None}


def runs(seeds: Sequence[int] = SEEDS, redraws: int = REDRAWS) -> Dict[tuple, str]:
    """{(seed, redraw): file name without .json}."""
    return {(s, j): f"s{s}_r{j:02d}" for s in seeds for j in range(redraws)}


def design() -> dict:
    return dict(levels=list(C.LEVELS), block=BLOCK, n_hist=N_HIST, n_query=N_QUERY, sizes=list(SIZES),
                configs={str(b): list(c) for b, c in CONFIGS.items()}, near=[NEAR_LO, NEAR_HI], rules=list(RULE_EPS), W=C.W25,
                schedule={f"b{b}K{k}": list(e) for (b, k), e in C.SCHEDULE.items()}, particles=C.M_PART, tag=TAG)


def eps_of(rule: str, b: int, K: int, n: int) -> float:
    return C.SCHEDULE[(b, K)][n - 1] if rule == "schedule" else RULE_EPS[rule]


_DATA = None


def data() -> dict:
    """Mode-1 rows (x_s, y_s, theta_s, minutes) by row id, mode 0's responses and theta at the same t, the eligible near-repeat ids."""
    global _DATA
    if _DATA is None:
        emu, d1, d0 = R.emulator(), R.plant_frame(1), R.plant_frame(0)
        R.v55_check_frame(d1)
        cols = list(R.X_COLS)
        if not ((d1[cols].to_numpy() == d0[cols].to_numpy()).all() and (d1["t"].to_numpy() == d0["t"].to_numpy()).all()
                and (d1["t"].to_numpy() == np.arange(1, 1201)).all()):
            C.fail("modes 0 and 1 do not share their inputs at every t")
        m1, m0 = d1["CustomerLbd_min"].to_numpy(float), d0["CustomerLbd_min"].to_numpy(float)
        if not np.array_equal(m1, np.repeat(np.array(C.LEVELS, float), 200)):
            C.fail("mode 1 is not 200 rows per level in order")
        el = {lv: np.flatnonzero((m1 == lv) & (lv - m0 >= NEAR_LO) & (lv - m0 <= NEAR_HI)) for lv in NEAR}
        if {lv: len(v) for lv, v in el.items()} != NEAR:
            C.fail(f"eligible near-repeat rows {({lv: len(v) for lv, v in el.items()})}, expected {NEAR}")
        _DATA = dict(x=emu.x_s(d1[cols].to_numpy(float)), y=emu.y_s(d1["NetRevenue"].to_numpy(float)), th=emu.theta_s(m1),
                     y0=emu.y_s(d0["NetRevenue"].to_numpy(float)), th0=emu.theta_s(m0), min0=m0, eligible=el)
    return _DATA


def rows(seed: int, redraw: int) -> Dict[int, dict]:
    """{level index: hist [6, 20], query [3, 20], near [20] or None}: row ids (module text)."""
    el, out = data()["eligible"], {}
    for l, lv in enumerate(C.LEVELS):
        rng = np.random.default_rng([TAG, int(seed), int(redraw), l])
        ids = np.arange(200 * l, 200 * l + 200)
        ids, near = ids[ids != R.V55_DROP], None
        nh, nq = N_HIST * BLOCK, N_QUERY * BLOCK
        if lv in el:
            near = rng.permutation(el[lv])[:BLOCK]
            hist = rng.permutation(np.setdiff1d(ids, el[lv]))[:nh]
            query = rng.permutation(np.setdiff1d(ids, np.concatenate([near, hist])))[:nq]
        else:
            p = rng.permutation(ids)
            hist, query = p[:nh], p[nh:nh + nq]
        used = np.concatenate([hist, query] + ([near] if near is not None else []))
        if len(set(used.tolist())) != nh + nq + (0 if near is None else BLOCK) or R.V55_DROP in used:
            raise AssertionError(f"v5.13 rows of {lv} min: not disjoint, or the duplicate kept")
        out[l] = dict(hist=hist.reshape(N_HIST, BLOCK), query=query.reshape(N_QUERY, BLOCK), near=near)
    return out


def batches(rw: Dict[int, dict], b: int, d: dict = None) -> tuple:
    """(history batches per level [6, or 12 where b leaves ten unused rows], query batches by position, near-repeat batches by
    position) of batch size b; d: the row arrays (default data())."""
    d = data() if d is None else d
    hist, query, near = {}, {}, {}
    for l, r in rw.items():
        h = r["hist"][:, :b]
        if "K7of12" in CONFIGS[b]:
            h = np.concatenate([h, r["hist"][:, 10:10 + b]])
        hist[l] = C.level_batches(h, d["x"], d["y"], d["th"], l)
        for i, x in enumerate(C.level_batches(r["query"][:, :b], d["x"], d["y"], d["th"], l)):
            query[T_QUERY + N_QUERY * l + i] = x
        if r["near"] is not None:
            near[T_NEAR + len(near)] = C.level_batches(r["near"][None, :b], d["x"], d["y0"], d["th0"], l)[0]
    return hist, query, near


COLS = ("b", "config", "K", "kind", "hist", "query", "n", "theta", "dmin", "flat_est", "flat_err")
RCOLS = ("eps", "fired", "k", "win", "est", "err", "lam")


def record(seed: int, redraw: int, M: int = C.M_PART, d: dict = None, rw: dict = None, sizes: Sequence[int] = SIZES) -> dict:
    """Every comparison of one redraw (module text) as columns; d, rw: other row arrays or rows (tests)."""
    t0, sid = time.perf_counter(), C.sid_of(STUDY, seed, f"r{int(redraw)}")
    prob, rw = C.context().prob, rows(seed, redraw) if rw is None else rw
    out, res = {c: [] for c in COLS}, {r: {c: [] for c in RCOLS} for r in RULE_EPS}
    d2 = []
    minutes = lambda v: round(float(prob.err_zero + prob.err_scale * v), 6)
    for b in sizes:
        hist, query, near = batches(rw, b, d)
        T = T_NEAR + len(near)
        cur = [query.get(i, near.get(i)) for i in range(T)]
        mu_c, mse_c = C.curves(cur)
        loc: Dict[tuple, dict] = {}              # the flat run of a query: the same numbers in every bank
        for l in hist:
            mu_h, mse_h = C.curves(hist[l])
            for H, confs in ((6, ("K1",)), (12, ("K1of12", "K7of12"))):
                confs = [c for c in confs if c in CONFIGS[b]]
                if not confs:
                    continue
                mu, mse, bs = mu_c.copy(), mse_c.copy(), list(cur)
                bs[:H], mu[:H], mse[:H] = hist[l][:H], mu_h[:H], mse_h[:H]
                segs = [(0, H)] + [(T_QUERY + N_QUERY * k, N_QUERY) for k in rw] + [(i, 1) for i in near]
                bank = C.Bank(bs, segs, seed, sid, M, mu, mse)
                ents = bank.close(0, H - 1)
                if len(ents) != H - C.M_WIN + 1:
                    raise AssertionError("v5.13: not the entrances of the design")
                todo = [("exact" if k == l else "adjacent", k, T_QUERY + N_QUERY * k, n) for k in (l - 1, l, l + 1) if k in rw
                        for n in range(1, N_QUERY + 1)] + [("near", l, i, 1) for i, x in near.items() if x["reg"] == l]
                for kind, k, tau, n in todo:
                    t = tau + n - 1
                    if (tau, n) not in loc:
                        loc[tau, n] = bank.flat(tau, n)
                    L, cache = loc[tau, n], {}
                    for c in confs:
                        e = {r: eps_of(r, b, K_OF[c], n) for r in RULE_EPS}
                        q = bank.query(tau, n, ents[:K_OF[c]], {r: (v, C.W25) for r, v in e.items()}, L, cache)
                        for name, v in zip(COLS, (b, c, len(q["D2"]), kind, C.LEVELS[l], C.LEVELS[k], n, minutes(bank.th[t]),
                                                  float(np.sqrt(q["D2"].min())), float(L["est"][0]), bank.err(L["est"], t))):
                            out[name].append(v)
                        d2.append(q["D2"].tolist())
                        for r, x in q["rules"].items():
                            for name, v in zip(RCOLS, (e[r], x["fired"], x["k"], x["win"], float(x["run"]["est"][0]),
                                                       bank.err(x["run"]["est"], t), x["lam"])):
                                res[r][name].append(v)
    return dict(version=VERSION, study=STUDY, seed=int(seed), redraw=int(redraw), sid=int(sid), M=int(M), W=C.W25,
                rows={str(C.LEVELS[l]): dict(hist=r["hist"].tolist(), query=r["query"].tolist(),
                                             near=None if r["near"] is None else r["near"].tolist()) for l, r in rw.items()},
                queries=out, d2=d2, rules=res, seconds=time.perf_counter() - t0)
