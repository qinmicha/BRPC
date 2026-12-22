"""Summary of v5.13, the matched-history retrieval audit (specification docs/notes/v513_spec.md, binding; generator gen_v513.py).  Run
from the repository root:

    python -m tools.recall_explore.summarize_v513 [--dir figs/recall/s13/v5.13] [--out FOLDER, default --dir]
    python -m tools.recall_explore.summarize_v513 --dir <runs> --dev        (a development set; never written to the study folder)

Exploratory: every row was seen before, nothing is adopted, no earlier verdict changes.
Input: the folder's manifest.json and one JSON per (seed, redraw).  Stops, naming the run, if one is missing, carries another
manifest key, or: its rows are not those of its seed and redraw (gen_v513.rows); its comparisons are not the design's; an eps is not
the rule's; a rule fires elsewhere than where its smallest distance is within eps; the numbers of a rule that does not fire are not
flat's; an error is not |estimate - theta*| (2e-6 min); flat differs between two histories of one query; K1of12's distance is not
K1's or not the first of K7of12's.
Cells = the retrieval rules eps 0.20, eps 0.45, schedule (W 0.25), each alone and with the v5.8 veto (summarize_v58.compose on that
rule's own evidence), against flat.  Configurations = batch size x K1 | K1of12 | K7of12 (gen_v513).
Definitions.  A comparison = one query (redraw, level, n) against one history.  Before the veto: missed = exact history, no window
within eps; admitted = adjacent history, some window within eps.  After the veto: missed / admitted = the history is not used / is
used.  Levels 5-25 equally weighted: exact comparisons over the five levels, adjacent ones over the eight ordered pairs (query <-
history) of neighbours in 5-25, each equally (= the four pairs, both directions); the first-visit ratio also with the five QUERY
levels equally weighted (their one or two pairs averaged first), reported beside it without a role.  Everything with 30 min (query
or history) is a diagnostic apart.
Unit of uncertainty = the redraw (paired: every rule, configuration and history sees the same rows and random numbers): 95 % t
intervals over the redraws' values, 95 % percentile intervals of ratios from 2000 resamples of the redraws.  Redraws are of the same
1,199 rows: the intervals say how much the redraw matters, not how other rows would behave.
  where admitted  the harm conditional on admission: per ordered pair, only the early adjacent comparisons where the rule fires: MAE ratio
                  to flat and mean error - flat in minutes, both pooled over those comparisons, with the 95 % percentile interval of that
                  same pooled mean: whole redraws resampled (2000), the pooled mean recomputed, resamples without an admission left
                  out (no interval where fewer than two redraws have one); what of
                  them the veto still borrows.  Averages over every comparison hide this: one that is not admitted has flat's error.
  feasible eps    (before the veto) lo = the smallest eps that misses at most 10 % of the exact comparisons, hi = the largest smallest
                  distance bound below which at most 5 % of the adjacent ones are admitted (every eps < hi); feasible: lo < hi.
  readings        (secondary) per configuration and cell, early (n <= 3), tolerance 1e-9: 1 MAE ratio to flat on adjacent histories <=
                  1.02; 2 gain over flat on exact histories >= (2/3) of the gain of eps 0.45 without the veto where that is positive,
                  else >= 0.  Reading 1 averages over the comparisons without an admission, and reading 2 is met by eps 0.45 without the
                  veto by construction (it is its own reference): caveat() counts both.  No verdict is built on them.
  diagnostic targets (no pass requirement): missed <= 0.10, admitted <= 0.05 per configuration, n and cell.
  harm            minutes: mean error - flat, mean max(error - flat, 0); admitted harmful / beneficial / tie, blocked beneficial
                  (lost) / harmful (avoided) / tie, a tie = |difference| < 1e-9.
  near-repeats    n = 1, nominal levels 10 and 15 min, against the nominal level's history: share that borrows and error against flat,
                  without and with the veto; descriptive.
tables.md leads with misses and admissions by level and pair, then the harm where admitted, the 30-min diagnostic and the
near-repeats; the readings come after them."""
from __future__ import annotations

import argparse
import sys
from pathlib import Path
from types import SimpleNamespace
from typing import Dict

import numpy as np

from calib.recall import summarize_v58 as S8

from . import common as M
from . import core as C
from . import gen_v513 as G
from .common import f4, sg, table, ti, yn

VERSION = "v5.13 summary"
LIMITS = dict(first=1.02, gain=2.0 / 3.0, missed=0.10, admitted=0.05)
IN = tuple(range(5))                             # level indices of 5-25 min
PAIRS = tuple((q, h) for q in IN for h in (q - 1, q + 1) if h in IN)       # (query, history), the eight ordered pairs
EDGE = 5                                         # 30 min
EDGE_PAIRS = ((EDGE - 1, EDGE), (EDGE, EDGE - 1))                          # 25 <- 30, 30 <- 25: diagnostic
CLOSE = ((4, 3), (3, 4))                         # 25 <- 20, 20 <- 25: the closest pair inside 5-25 min
pname = lambda p: f"{C.LEVELS[p[0]]} <- {C.LEVELS[p[1]]}"
CELLS = tuple(r + v for r in G.RULE_EPS for v in ("", " + veto"))
REF_CELL = "0.45"
CONF = tuple((b, c) for b in G.SIZES for c in G.CONFIGS[b])
KEYS = tuple(f"b{b} {c}" for b, c in CONF)
NS = (1, 2, 3)
lev = lambda l: C.LEVELS[l]


# ------------------------------------------------------------------------------------------------------------ records
def expected(rw: dict) -> list:
    """(b, config, K, kind, history min, query min, n) of every comparison of a record, sorted."""
    out = []
    for b in G.SIZES:
        for c in G.CONFIGS[b]:
            K = G.K_OF[c]
            for l in rw:
                out += [(b, c, K, "exact" if k == l else "adjacent", lev(l), lev(k), n) for k in (l - 1, l, l + 1) if k in rw for n in NS]
                out += [(b, c, K, "near", lev(l), lev(l), 1)] if rw[l]["near"] is not None else []
    return sorted(out)


def check(rec: dict, key: tuple) -> list:
    """What is wrong with a record (module text)."""
    seed, redraw = key
    rw = G.rows(seed, redraw)
    want = {str(lev(l)): dict(hist=r["hist"].tolist(), query=r["query"].tolist(), near=None if r["near"] is None else r["near"].tolist())
            for l, r in rw.items()}
    if rec.get("rows") != want or rec.get("sid") != C.sid_of(G.STUDY, seed, f"r{redraw}") or rec.get("W") != C.W25:
        return ["rows, stream number or W are not those of its seed and redraw"]
    q = rec["queries"]
    lab = list(zip(*(q[k] for k in ("b", "config", "K", "kind", "hist", "query", "n"))))
    if sorted(lab) != expected(rw) or len(rec["d2"]) != len(lab):
        return ["comparisons not those of the design"]
    bad, dmin = [], np.array(q["dmin"], float)
    first = {x: d for x, d in zip(lab, rec["d2"])}
    theta = np.array(q["theta"], float)
    if any(abs(t - x[5]) > 1e-6 for t, x in zip(theta, lab) if x[3] != "near"):
        bad.append("theta* is not the level")
    d0 = G.data()
    for x, t in zip(lab, theta):
        if x[3] == "near" and abs(t - d0["min0"][rw[C.LEVELS.index(x[5])]["near"][:x[0]]].mean()) > 2e-6:
            bad.append("theta* of a near-repeat is not its batch mean")
            break
    if any(len(d) != x[2] for x, d in first.items()) or not np.allclose(dmin, [np.sqrt(min(d)) for d in rec["d2"]], atol=1e-12):
        bad.append("distances not one per candidate window, or dmin not their smallest")
    for x, d in first.items():
        if x[1] != "K1" and first[(x[0], "K1", 1) + x[3:]][0] != d[0]:
            bad.append("the first entrance's distance differs between the histories")
            break
    fl = {}
    for x, e in zip(lab, zip(q["flat_est"], q["flat_err"])):
        if fl.setdefault((x[0], x[3] == "near", x[5], x[6]), e) != e:
            bad.append("flat differs between the histories of a query")
            break
    for r in G.RULE_EPS:
        v = rec["rules"][r]
        eps = np.array([G.eps_of(r, x[0], x[2], x[6]) for x in lab])
        if any(len(v[c]) != len(lab) for c in G.RCOLS) or v["eps"] != eps.tolist():
            bad.append(f"{r}: eps not the rule's, or columns of another length")
            continue
        win = np.array([sum(z <= e ** 2 for z in d) for d, e in zip(rec["d2"], eps)])
        if (np.array(v["win"]) != win).any() or (np.array(v["fired"], bool) != (win > 0)).any():
            bad.append(f"{r}: does not fire exactly where a window is within eps")
        bad += M.rule_checks(r, q["flat_est"], q["flat_err"], theta, v["est"], v["err"], v["fired"], v["lam"])
    return bad


def flatten(X: Dict[tuple, dict]) -> SimpleNamespace:
    """All comparisons of all records: unit (index of the redraw), seed, b, conf, kind, hist, query (level indices), n, theta, dmin,
    err / use per cell (flat: err only), veto (the composed runs per retrieval rule)."""
    keys = sorted(X)
    ix = {v: i for i, v in enumerate(C.LEVELS)}
    col = lambda f: np.concatenate([np.asarray(f(X[k])) for k in keys])
    q = lambda c: col(lambda r: r["queries"][c])
    R = SimpleNamespace(keys=keys, unit=np.concatenate([np.full(len(X[k]["queries"]["n"]), i) for i, k in enumerate(keys)]),
                        seeds=np.array([k[0] for k in keys]), b=q("b"), conf=q("config"), kind=q("kind"), n=q("n"), theta=q("theta"),
                        dmin=q("dmin"), hist=np.array([ix[v] for v in q("hist")]), query=np.array([ix[v] for v in q("query")]),
                        err={"flat": q("flat_err")}, use={}, veto={})
    for r in G.RULE_EPS:
        c = lambda n, r=r: col(lambda rec: rec["rules"][r][n])
        z = M.compose(R.n, R.err["flat"], c("err"), c("fired"), c("lam"))
        R.err[r], R.err[r + " + veto"] = z.err[M.REF], z.err[M.VETO]
        R.use[r], R.use[r + " + veto"] = z.H, z.borrow
        R.veto[r] = z
    return R


# ------------------------------------------------------------------------------------------------------------ measures
class Cube:
    """Lookup of the comparisons of one configuration: at(kind, pair or level, n) = the row index per redraw."""

    def __init__(self, R, b, conf):
        self.U = len(R.keys)
        self.i = {}
        for j in np.flatnonzero((R.b == b) & (R.conf == conf)):
            self.i.setdefault((R.kind[j], int(R.query[j]), int(R.hist[j]), int(R.n[j])), np.full(self.U, -1))[R.unit[j]] = j
        if any((v < 0).any() for v in self.i.values()):
            C.fail("a comparison is missing in a redraw")

    def rows(self, kind: str, pairs, ns) -> np.ndarray:
        """[pairs, n, redraws] row indices."""
        return np.array([[self.i[kind, q, h, n] for n in ns] for q, h in pairs])


EXACT = tuple((l, l) for l in IN)


def rates(R, K: Cube, cell: str, n: int) -> dict:
    """Missed (exact) and admitted (adjacent) of a cell at n: over the levels 5-25 / the eight pairs, per level and pair, and the
    diagnostics with 30 min; value and t interval over the redraws."""
    u = R.use[cell]
    m = ~u[K.rows("exact", EXACT, (n,))][:, 0]                       # [levels, redraws]
    a = u[K.rows("adjacent", PAIRS, (n,))][:, 0]
    e = u[K.rows("adjacent", EDGE_PAIRS, (n,))][:, 0]
    return dict(missed=M.tint(m.mean(0)), admitted=M.tint(a.mean(0)), level={str(lev(l)): float(x.mean()) for l, x in zip(IN, m)},
                pair={pname(p): float(x.mean()) for p, x in zip(PAIRS, a)},
                counts=dict(missed=int(m.sum()), exact=int(m.size), admitted=int(a.sum()), adjacent=int(a.size)),
                seeds={str(s): dict(missed=float(m[:, R.seeds == s].mean()), admitted=float(a[:, R.seeds == s].mean()))
                       for s in sorted(set(R.seeds.tolist()))},
                edge=dict(missed=float((~u[K.rows("exact", ((EDGE, EDGE),), (n,))]).mean()),
                          **{"25 <- 30": float(e[0].mean()), "30 <- 25": float(e[1].mean())}))


def eps_lo(d) -> float:
    """The smallest eps that misses at most 10 % (missed: d > eps): an order statistic of the exact distances d."""
    d = np.sort(np.asarray(d, float).ravel())
    return float(d[max(int(np.ceil((1.0 - LIMITS["missed"]) * len(d) - 1e-9)), 1) - 1])


def eps_hi(d) -> float:
    """The bound below which every eps admits at most 5 % (admitted: d <= eps): an order statistic of the adjacent distances."""
    d = np.sort(np.asarray(d, float).ravel())
    return float(d[min(int(np.floor(LIMITS["admitted"] * len(d) + 1e-9)), len(d) - 1)])


def feasible(R, K: Cube, n: int, W: np.ndarray) -> dict:
    """The feasible eps interval [lo, hi) at n, per level and pair, and the share of the resampled redraw sets with lo < hi."""
    s = R.dmin[K.rows("exact", EXACT, (n,))][:, 0]
    a = R.dmin[K.rows("adjacent", PAIRS, (n,))][:, 0]
    share = []
    for w in W[:400].astype(int):
        i = np.repeat(np.arange(K.U), w)
        share.append(eps_lo(s[:, i]) < eps_hi(a[:, i]))
    lo, hi = eps_lo(s), eps_hi(a)
    return dict(lo=lo, hi=hi, feasible=bool(lo < hi), share=float(np.mean(share)),
                level={str(lev(l)): eps_lo(x) for l, x in zip(IN, s)},
                pair={pname(p): eps_hi(x) for p, x in zip(PAIRS, a)},
                edge={"30 min lo": eps_lo(R.dmin[K.rows("exact", ((EDGE, EDGE),), (n,))]),
                      "25 - 30 hi": eps_hi(R.dmin[K.rows("adjacent", EDGE_PAIRS, (n,))])})


def mae(R, K: Cube, cell: str, W: np.ndarray, exact=EXACT, pairs=PAIRS) -> dict:
    """Early MAE of a cell on adjacent and exact histories: the ratio to flat, the gain, their intervals, seed values; the paired
    differences to flat; per n; the ratio with the query levels equally weighted."""
    ia, ie = K.rows("adjacent", pairs, NS), K.rows("exact", exact, NS)
    e, f = R.err[cell], R.err["flat"]
    a, fa, x, fx = e[ia], f[ia], e[ie], f[ie]                       # [pairs, n, redraws]
    ua, uf, ug = a.mean((0, 1)), fa.mean((0, 1)), (fx - x).mean((0, 1))
    qs = sorted({q for q, _ in pairs})
    byq = lambda z: np.mean([z[[i for i, (q, _) in enumerate(pairs) if q == k]].mean() for k in qs])
    return dict(first=dict(mae=float(ua.mean()), flat=float(uf.mean()), ratio=M.ratio(ua, uf), ci=M.boot(lambda w: (w @ ua) / (w @ uf), W),
                           ratio_by_query_level=float(byq(a) / byq(fa)), diff=M.tint(ua - uf),
                           ratio_seeds={str(s): M.ratio(ua[R.seeds == s], uf[R.seeds == s]) for s in sorted(set(R.seeds.tolist()))},
                           by_n={str(n): dict(mae=float(a[:, i].mean()), flat=float(fa[:, i].mean())) for i, n in enumerate(NS)}),
                exact=dict(mae=float(x.mean()), flat=float(fx.mean()), gain=M.tint(ug),
                           gain_seeds={str(s): float(ug[R.seeds == s].mean()) for s in sorted(set(R.seeds.tolist()))},
                           by_n={str(n): dict(mae=float(x[:, i].mean()), flat=float(fx[:, i].mean())) for i, n in enumerate(NS)}))


def harm(R, K: Cube, rule: str, kind: str, pairs) -> dict:
    """{"no veto" | "veto": minutes and counts} of a retrieval rule on early comparisons of a kind (module text, harm), also by n."""
    i = K.rows(kind, pairs, NS)
    z, out = R.veto[rule], {}
    d = M.untie(R.err[rule] - R.err["flat"])
    for name, use in (("no veto", z.H), ("veto", z.borrow)):
        v = np.where(use, d, 0.0)[i]
        out[name] = dict(diff=float(v.mean()), excess=float(np.maximum(v, 0.0).mean()), harmful=int((use & (d > 0))[i].sum()),
                         beneficial=int((use & (d < 0))[i].sum()), tie=int((use & (d == 0))[i].sum()), used=int(use[i].sum()),
                         queries=int(i.size), excess_by_n=[float(np.maximum(v[:, k], 0.0).mean()) for k in range(len(NS))],
                         worst=float(v.max()))
    q = SimpleNamespace(n=R.n, H=z.H, borrow=z.borrow, err=z.err, lam=z.lam)
    m = np.zeros(len(R.n), bool)
    m[i.ravel()] = True
    out["blocked"] = S8.counts([q], lambda _: m)                     # v5.8's veto counts: blocked = lost + avoided + tie
    b = (z.H & ~z.borrow)[i]
    out["lost_min"], out["avoided_min"] = float((b * np.maximum(-d[i], 0.0)).mean()), float((b * np.maximum(d[i], 0.0)).mean())
    return out


def where_admitted(R, K: Cube, rule: str, pair: tuple, W: np.ndarray) -> dict:
    """The early comparisons of an ordered pair at which the rule fires (module text, where admitted), and those the veto borrows."""
    i, z = K.rows("adjacent", (pair,), NS)[0], R.veto[rule]          # [n, redraws]
    e, f, d = R.err[rule], R.err["flat"], M.untie(R.err[rule] - R.err["flat"])
    out = dict(queries=int(i.size))
    for name, use in (("no veto", z.H), ("veto", z.borrow)):
        u = use[i]
        j = i[u]
        o = out[name] = dict(used=int(u.sum()), by_n=[int(v.sum()) for v in u])
        if j.size:
            tot = {k: np.where(u, v[i], 0.0).sum(0) for k, v in (("e", e), ("f", f), ("d", d), ("n", np.ones(len(e))))}      # per redraw
            has = int((tot["n"] > 0).sum())

            def ci(a, b, tot=tot):               # sum a / sum b of the resampled redraws; 0 / 0 (no admission) is nan, left out by boot
                with np.errstate(invalid="ignore", divide="ignore"):
                    return M.boot(lambda w: (w @ tot[a]) / (w @ tot[b]), W)
            o.update(flat=float(f[j].mean()), mae=float(e[j].mean()), ratio=M.ratio(e[j], f[j]), diff=float(d[j].mean()), redraws=has,
                     ci=ci("d", "n") if has > 1 else [M.NAN] * 2, ratio_ci=ci("e", "f") if has > 1 else [M.NAN] * 2, worst=float(d[j].max()),
                     harmful=int((d[j] > 0).sum()), beneficial=int((d[j] < 0).sum()), tie=int((d[j] == 0).sum()))
    return out


def k_effect(R, KA: Cube, KB: Cube, cell: str) -> dict:
    """Configuration B minus A, paired per redraw, early: missed, admitted, MAE on exact and on adjacent histories."""
    def f(K):
        ie, ia = K.rows("exact", EXACT, NS), K.rows("adjacent", PAIRS, NS)
        return dict(missed=1.0 - R.use[cell][ie].mean((0, 1)), admitted=R.use[cell][ia].mean((0, 1)),
                    exact=R.err[cell][ie].mean((0, 1)), adjacent=R.err[cell][ia].mean((0, 1)))
    a, b = f(KA), f(KB)
    return {k: M.tint(b[k] - a[k]) for k in a}


def near(R, K: Cube, l: int) -> dict:
    i = K.i["near", l, l, 1]
    f = R.err["flat"][i]
    return dict(theta=float(R.theta[i].mean()), theta_min=float(R.theta[i].min()), theta_max=float(R.theta[i].max()), n=int(len(i)),
                dmin=float(np.median(R.dmin[i])), flat=float(f.mean()),
                cells={c: dict(used=int(R.use[c][i].sum()), mae=float(R.err[c][i].mean()), diff=M.tint(R.err[c][i] - f),
                               where=float((R.err[c][i] - f)[R.use[c][i]].mean()) if R.use[c][i].any() else M.NAN) for c in CELLS})


def measures(R) -> dict:
    W, out = M.boot_weights(len(R.keys), G.TAG), {}
    cube = {k: Cube(R, *k) for k in CONF}
    for (b, c), K in cube.items():
        o = out[f"b{b} {c}"] = dict(
            rates={cell: {str(n): rates(R, K, cell, n) for n in NS} for cell in CELLS},
            feasible={str(n): feasible(R, K, n, W) for n in NS}, mae={cell: mae(R, K, cell, W) for cell in CELLS},
            edge={cell: mae(R, K, cell, W, ((EDGE, EDGE),), EDGE_PAIRS) for cell in CELLS},
            harm={r: {k: harm(R, K, r, k, p) for k, p in (("adjacent", PAIRS), ("exact", EXACT))} for r in G.RULE_EPS},
            where={r: {pname(p): where_admitted(R, K, r, p, W) for p in PAIRS + EDGE_PAIRS} for r in G.RULE_EPS},
            near={str(v): near(R, K, C.LEVELS.index(v)) for v in G.NEAR})
        o["level_mae"] = {cell: {str(lev(l)): mae(R, K, cell, W, ((l, l),), tuple(p for p in PAIRS if p[0] == l)) for l in IN}
                          for cell in CELLS}
    out["K"] = {f"b{b} {y} - {x}": {cell: k_effect(R, cube[b, x], cube[b, y], cell) for cell in CELLS}
                for b in G.SIZES if "K7of12" in G.CONFIGS[b] for x, y in (("K1of12", "K7of12"), ("K1", "K1of12"))}
    return out


# ------------------------------------------------------------------------------------------------------------ readings
def caveat(X: dict) -> dict:
    """Why readings 1 and 2 say little, in numbers: at eps 0.45 without the veto, the early adjacent comparisons, those admitted and
    those of them in the pair 20-25 min; per configuration the 5-min level's share of its exact-history gain."""
    w = [X[k]["where"][REF_CELL] for k in KEYS]
    n = lambda ps: sum(z[pname(p)]["no veto"]["used"] for z in w for p in ps)
    five = {}
    for k in KEYS:
        g = [X[k]["level_mae"][REF_CELL][str(lev(l))]["exact"]["gain"]["mean"] for l in IN]
        five[k] = g[0] / sum(g) if sum(g) > 0 else M.NAN
    return dict(comparisons=sum(z[pname(p)]["queries"] for z in w for p in PAIRS), admitted=n(PAIRS), close=n(CLOSE), five_min_share=five)


def readings(X: dict) -> dict:
    """Readings 1 and 2 per configuration and cell (secondary: module text), their caveat and the diagnostic targets; no verdict on
    them, no adoption."""
    op, target = {}, {}
    for k in KEYS:
        ref = X[k]["mae"][REF_CELL]["exact"]["gain"]["mean"]
        op[k], target[k] = {}, {}
        for cell in CELLS:
            m = X[k]["mae"][cell]
            op[k][cell] = [
                M.cond("1", f"{k}, {cell}", "early MAE ratio to flat on adjacent histories", m["first"]["ratio"], "<=", LIMITS["first"]),
                dict(M.cond("2", f"{k}, {cell}", "exact-history gain against 2/3 of the positive gain of eps 0.45 without the veto",
                            m["exact"]["gain"]["mean"], ">=", M.gain_limit(ref, LIMITS["gain"])), ref=ref)]
            target[k][cell] = {n: dict(missed=M.cond("target", k, "missed", v["missed"]["mean"], "<=", LIMITS["missed"])["met"],
                                       admitted=M.cond("target", k, "admitted", v["admitted"]["mean"], "<=", LIMITS["admitted"])["met"])
                               for n, v in X[k]["rates"][cell].items()}
    return dict(verdict="exploratory: nothing is adopted and no verdict is drawn", targets=target, operational=op, caveat=caveat(X))


# ------------------------------------------------------------------------------------------------------------ output
def rng(v, pct: bool = False, sign: bool = False) -> str:
    """The range of the finite values: "a-b" (percent), "a to b"."""
    v = [x for x in v if x is not None and np.isfinite(x)]
    if not v:
        return "-"
    t = (lambda x: f"{100.0 * x:.0f}") if pct else (lambda x: f"{x:+.3f}") if sign else (lambda x: f"{x:.3f}")
    a, b = t(min(v)), t(max(v))
    return (a if a == b else f"{a}-{b}" if pct else f"{a} to {b}") + " %" * pct


def close_text(cv: dict) -> str:
    """Of which pair the early admissions at eps 0.45 are (every configuration), in words fixed by the count."""
    s = cv["close"] / cv["admitted"] if cv["admitted"] else M.NAN
    return ("at eps 0.45 the early admissions are " + ("almost exclusively" if s >= 0.9 else "partly") + f" of the pair 20-25 min ({cv['close']} of "
            f"{cv['admitted']}, all configurations)")


def headlines(X: dict) -> list:
    """The lines tables.md starts with, every number from the measures."""
    one, seven = [k for k, (b, c) in zip(KEYS, CONF) if G.K_OF[c] == 1], [k for k, (b, c) in zip(KEYS, CONF) if G.K_OF[c] == 7]
    al = lambda ks, cell, w: [X[k]["rates"][cell][str(n)][w]["mean"] for k in ks for n in NS]
    out, cv = [], caveat(X)
    miss, adm = [], []
    for r in G.RULE_EPS:
        lv = {x: [X[k]["rates"][r][str(n)]["level"][x] for k in one for n in NS] for x in (str(lev(l)) for l in IN)}
        top = max(lv, key=lambda x: np.mean(lv[x]))
        miss.append(f"{r}: {rng(al(one, r, 'missed'), True)} with one window (most at {top} min: {rng(lv[top], True)}), "
                    f"{rng(al(seven, r, 'missed'), True)} with seven")
        adm.append(f"{r}: {rng(al(KEYS, r, 'admitted'), True)}, after the veto {rng(al(KEYS, r + ' + veto', 'admitted'), True)}")
    out.append("**Missed exact matches** (over b and n, before the veto): " + "; ".join(miss) + ".")
    out.append("**Admitted adjacent levels** (over b, n and configurations): " + "; ".join(adm) + ". " + close_text(cv).capitalize() + ".")

    def cond_txt(ps, conf="K1"):
        t = []
        for b in G.SIZES:
            z = [(pname(p), X[f"b{b} {conf}"]["where"][REF_CELL][pname(p)]["no veto"]) for p in ps]
            t.append(f"b {b}: " + ", ".join(f"{p} {o['ratio']:.3f} ({o['diff']:+.4f} min)" if o["used"] else f"{p} not admitted" for p, o in z))
        return "; ".join(t)

    def left(ps):
        """What the veto still borrows of the admissions shown (eps 0.45, K1, the pairs ps), then of every rule's in every configuration."""
        def n(ks, rs, qs):
            z = [X[k]["where"][r][pname(p)] for k in ks for r in rs for p in qs]
            return f"{sum(o['veto']['used'] for o in z)} of the {sum(o['no veto']['used'] for o in z)}"
        every = PAIRS if ps is CLOSE else ps
        return (f"The veto still borrows in {n([f'b{b} K1' for b in G.SIZES], [REF_CELL], ps)} admissions these ratios are taken over (over all rules, "
                f"configurations and {'pairs of 5-25 min' if ps is CLOSE else 'both pairs with 30 min'}: {n(KEYS, G.RULE_EPS, every)}).")
    out.append(f"**Harm where a wrong level is admitted** (pair 20-25 min, eps 0.45, K1, n <= 3; ratio to flat): {cond_txt(CLOSE)}. {left(CLOSE)}")
    out.append(f"**With 30 min** (diagnostic, the edge of the prior box; eps 0.45, K1, n <= 3): {cond_txt(EDGE_PAIRS)}. {left(EDGE_PAIRS)}")
    for v in sorted(G.NEAR, reverse=True):
        t = []
        for b in G.SIZES:
            z = [X[f"b{b} {c}"]["near"][str(v)] for c in G.CONFIGS[b]]
            u = lambda suf: [o["cells"][r + suf]["used"] / o["n"] for o in z for r in G.RULE_EPS]
            d = lambda suf: [o["cells"][r + suf]["diff"]["mean"] for o in z for r in G.RULE_EPS]
            t.append(f"b {b}: the rules borrow {rng(u(''), True)}, the veto lets {rng(u(' + veto'), True)} through, error - flat with the veto "
                     f"{rng(d(' + veto'), sign=True)} min")
        off = v - np.mean([X[k]["near"][str(v)]["theta"] for k in KEYS])
        out.append(f"**Near-repeats, nominal {v} min** (descriptive, n = 1, theta* on average {off:.1f} min below; over rules and configurations): "
                   + "; ".join(t) + ".")
    return out


def where_rows(X: dict, pairs) -> list:
    rows = []
    for k in KEYS:
        for r in G.RULE_EPS:
            for p in pairs:
                w = X[k]["where"][r][pname(p)]
                a, v = w["no veto"], w["veto"]
                if a["used"]:
                    rows.append([k, r, pname(p), f"{a['used']} of {w['queries']} ({' '.join(map(str, a['by_n']))})", f4(a["flat"]), f4(a["ratio"]),
                                 f"{sg(a['diff'])} [{sg(a['ci'][0])}, {sg(a['ci'][1])}] ({a['redraws']})", sg(a["worst"]),
                                 f"{a['harmful']} / {a['beneficial']} / {a['tie']}",
                                 f"{v['used']}" + (f": {f4(v['ratio'])}, {sg(v['diff'])}" if v["used"] else "")])
    return rows


WHERE_HEAD = ["configuration", "rule", "query <- history", "admitted (n = 1 2 3)", "flat MAE", "ratio to flat", "error - flat (min) [95 %] (redraws)", "worst",
              "harmful / beneficial / tie", "still borrowed with the veto: ratio, error - flat"]


def tables(X: dict, R: dict, dev: str, seeds, units: int) -> str:
    two = lambda a, b: f"{f4(a)} / {f4(b)}"
    rules = list(G.RULE_EPS)
    md = ["# v5.13: matched-history retrieval audit (exploratory)", "", (f"**{dev}** " if dev else "")
          + f"{units} redraws (seeds {', '.join(map(str, seeds))}). Specification docs/notes/v513_spec.md; definitions "
          "tools/recall_explore/summarize_v513.py. Every row was seen before; the redraws are of the same 1,199 rows, not independent "
          "replications: the intervals show the redraw-to-redraw variation only. Nothing here is adopted, changes v5.12 or an earlier "
          "verdict.", "",
          "Configurations: K1 = six-batch history, one window; K1of12 / K7of12 = one twelve-batch history, its first window alone / all "
          "seven, on identical smoothed laws. Rules: W = 0.25; veto = v5.8's, on the evidence of that rule's own selection. Early = n <= "
          "3; ratios and minutes against flat.", ""]
    md += [f"- {x}" for x in headlines(X)] + [""]
    rows, lv, pr, ed = [], [], [], []
    for b, c in CONF:
        k = f"b{b} {c}"
        for n in NS:
            for r in rules:
                a, v = X[k]["rates"][r][str(n)], X[k]["rates"][r + " + veto"][str(n)]
                t, tv = R["targets"][k][r][str(n)], R["targets"][k][r + " + veto"][str(n)]
                eps = f"{G.eps_of(r, b, G.K_OF[c], n):.2f}"
                iv = lambda z: f" [{f4(z['lo'])}, {f4(z['hi'])}]"
                head = [k, str(n), r + (f" ({eps})" if r == "schedule" else "")]
                rows.append(head + [two(a["missed"]["mean"], v["missed"]["mean"]) + iv(a["missed"]), f"{yn(t['missed'])} / {yn(tv['missed'])}",
                                    two(a["admitted"]["mean"], v["admitted"]["mean"]) + iv(a["admitted"]),
                                    f"{yn(t['admitted'])} / {yn(tv['admitted'])}"])
                lv.append(head + [two(a["level"][x], v["level"][x]) for x in a["level"]])
                pr.append(head + [two(a["pair"][x], v["pair"][x]) for x in a["pair"]])
                ed.append(head + [two(a["edge"][x], v["edge"][x]) for x in ("missed", "25 <- 30", "30 <- 25")])
    md += ["## 1. Misses and admissions", "", "Per comparison, before / after the veto.", "", "### Missed exact matches by level"]
    md += table(["configuration", "n", "rule"] + [f"{lev(l)} min" for l in IN], lv)
    md += ["### Admitted adjacent levels by ordered pair, query <- history"]
    md += table(["configuration", "n", "rule"] + [pname(p) for p in PAIRS], pr)
    md += ["### All levels 5-25 and the diagnostic targets (missed <= 0.10, admitted <= 0.05)", "",
           "Levels and pairs equally weighted; [95 % t interval over the redraws] before the veto. No pass requirement."]
    md += table(["configuration", "n", "rule", "missed", "<= 0.10", "admitted", "<= 0.05"], rows)
    md += ["## 2. Harm where a wrong level is admitted (5-25 min, early)", "",
           "Only the comparisons where the rule fires against an adjacent level's history; a pair without a row was never admitted. "
           "Ratio and error - flat are pooled over those comparisons; [95 % percentile interval of the same pooled mean, whole redraws "
           "resampled, resamples without an admission left out]; (redraws with an admission; '-' with one: no interval). " + close_text(R["caveat"]).capitalize()
           + ". Harmful / beneficial by error against flat."]
    md += table(WHERE_HEAD, where_rows(X, PAIRS))
    md += ["## 3. Diagnostic with 30 min (the edge of the prior box; in no number above)", "", "### Harm where admitted"]
    md += table(WHERE_HEAD, where_rows(X, EDGE_PAIRS))
    md += ["### Rates, before / after the veto"]
    md += table(["configuration", "n", "rule", "missed at 30", "admitted 25 <- 30", "admitted 30 <- 25"], ed)
    md += ["## 4. Near-repeats (DESCRIPTIVE, n = 1): the level comes back 0.5-2 min lower", "",
           "Mode-0 responses on mode 1's inputs against the nominal level's history; error against the batch-mean theta*. borrows = share of "
           "the redraws whose query takes the history; error - flat over all redraws [95 % t interval], and where it borrows."]
    rows = []
    for v in sorted(G.NEAR, reverse=True):
        for b, c in CONF:
            z = X[f"b{b} {c}"]["near"][str(v)]
            for r in rules:
                a, w = z["cells"][r], z["cells"][r + " + veto"]
                rows.append([f"{v} min", str(b), c, r, f"{z['theta']:.2f} ({z['theta_min']:.2f}-{z['theta_max']:.2f})", f4(z["dmin"]), f4(z["flat"]),
                             f"{a['used']}/{z['n']}", ti(a["diff"]), sg(a["where"]), f"{w['used']}/{z['n']}", ti(w["diff"]), sg(w["where"])])
    md += table(["nominal", "b", "history", "rule", "theta* mean (range)", "median D", "flat MAE", "rule borrows", "error - flat", "where it borrows",
                 "veto borrows", "error - flat, veto", "where it borrows, veto"], rows)
    md += ["## 5. Feasible eps (before the veto)", "",
           "lo = smallest eps with at most 10 % missed; hi = every smaller eps admits at most 5 %. feasible: lo < hi; share = of 400 "
           "resampled redraw sets. By level: lo; by pair: hi. No threshold is chosen from this table."]
    md += table(["configuration", "n", "lo", "hi", "feasible (share)", "schedule", "lo by level 5 / 10 / 15 / 20 / 25",
                 "hi by pair " + " ; ".join(pname(p) for p in PAIRS), "25 - 30 hi"],
                [[k, str(n), f4(F["lo"]), f4(F["hi"]), f"{yn(F['feasible'])} ({F['share']:.2f})",
                  f"{C.SCHEDULE[b, G.K_OF[c]][n - 1]:.2f}", " / ".join(f4(v) for v in F["level"].values()),
                  " ; ".join(f4(v) for v in F["pair"].values()), f4(F["edge"]["25 - 30 hi"])]
                 for b, c in CONF for k in (f"b{b} {c}",) for n in NS for F in (X[k]["feasible"][str(n)],)])
    md += ["## 6. One window against seven on the identical history, and the longer history's smoothing", "",
           "Paired per redraw, early, levels 5-25: K7of12 - K1of12 (same smoothed laws, more candidates; at eps 0.20 and 0.45 nothing "
           "else differs, the schedule also changes its eps) and K1of12 - K1 (same window, six more batches in the smoothing)."]
    md += table(["difference", "cell", "missed", "admitted", "MAE exact (min)", "MAE adjacent (min)"],
                [[d, cell] + [ti(v[w]) for w in ("missed", "admitted", "exact", "adjacent")] for d, z in X["K"].items() for cell, v in z.items()])
    cv = R["caveat"]
    md += ["## 7. Readings 1 and 2 of the specification (secondary)", "",
           "**Read with care.** Reading 1 averages over every adjacent comparison, and one without an admission has flat's error: at eps 0.45 "
           f"{cv['admitted']} of {cv['comparisons']} early comparisons are admitted, and {close_text(cv)}, so inside 5-25 min "
           "the reading hardly tells the rules apart; section 2 has the harm where a wrong level is admitted. Reading 2 measures eps 0.45 "
           "without the veto against itself, so that cell meets it by construction when its gain is positive; the 5-min level carries "
           f"{rng(cv['five_min_share'].values(), True)} of that gain (above 100 %: other levels lose).", "",
           "Reading 1: MAE ratio to flat on adjacent histories <= 1.02 [95 % resampling interval]; reading 2: gain over flat on exact "
           "histories >= 2/3 of the positive gain of eps 0.45 without the veto, else >= 0. By query level = the five query levels "
           "equally weighted instead of the eight pairs (no role)."]
    rows = []
    for k in KEYS:
        for cell in CELLS:
            m, (r1, r2) = X[k]["mae"][cell], R["operational"][k][cell]
            rows.append([k, cell, f"{f4(r1['value'])} [{f4(m['first']['ci'][0])}, {f4(m['first']['ci'][1])}]", yn(r1["met"]),
                         f4(m["first"]["ratio_by_query_level"]), ti(m["exact"]["gain"]), f4(r2["limit"]),
                         yn(r2["met"]) + (" (own reference)" if cell == REF_CELL else "")])
    md += table(["configuration", "cell", "1: ratio", "met", "by query level", "2: gain (min)", "limit", "met"], rows)
    md += ["### Early MAE (minutes) by n: cell (flat)"]
    md += table(["configuration", "cell"] + [f"adjacent n = {n}" for n in NS] + [f"exact n = {n}" for n in NS] + ["adjacent - flat"],
                [[k, cell] + [f"{f4(v['mae'])} ({f4(v['flat'])})" for w in ("first", "exact") for v in m[w]["by_n"].values()]
                 + [ti(m["first"]["diff"])] for k in KEYS for cell in CELLS for m in (X[k]["mae"][cell],)])
    md += ["### By query level: adjacent ratio / exact gain (minutes)"]
    md += table(["configuration", "cell"] + [f"{lev(l)} min" for l in IN] + ["30 min and its pairs (diagnostic)"],
                [[k, cell] + [f"{f4(m['first']['ratio'])} / {sg(m['exact']['gain']['mean'])}"
                              for m in list(X[k]["level_mae"][cell].values()) + [X[k]["edge"][cell]]]
                 for k in KEYS for cell in CELLS])
    md += ["## 8. Absolute harm over all comparisons, blocked and admitted matches (early)", "",
           "error - flat and mean max(error - flat, 0) in minutes over all early comparisons of the kind; used = harmful / beneficial / "
           "tie; blocked by the veto = beneficial (lost) / harmful (avoided) / tie, and their minutes per comparison."]
    rows = []
    for k in KEYS:
        for r in rules:
            for kind in ("adjacent", "exact"):
                h = X[k]["harm"][r][kind]
                n0, n1, bl = h["no veto"], h["veto"], h["blocked"]
                use = lambda z: f"{z['used']} of {z['queries']}: {z['harmful']} / {z['beneficial']} / {z['tie']}"
                rows.append([k, r, kind, f"{sg(n0['diff'])} / {sg(n1['diff'])}", two(n0["excess"], n1["excess"]),
                             " ".join(f4(v) for v in n0["excess_by_n"]) + " / " + " ".join(f4(v) for v in n1["excess_by_n"]),
                             two(n0["worst"], n1["worst"]), use(n0), use(n1),
                             f"{bl['blocked']}: {bl['lost']} / {bl['avoided']} / {bl['tie']}", two(h["lost_min"], h["avoided_min"])])
    md += table(["configuration", "rule", "history", "error - flat, no veto / veto", "excess, no veto / veto", "excess by n = 1 2 3", "worst",
                 "used, no veto", "used, veto", "blocked", "lost / avoided min"], rows)
    return "\n".join(md).rstrip() + "\n"


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--dir", default=G.DIR, help="folder of the runs and their manifest")
    ap.add_argument("--out", default=None, help="output folder (default --dir)")
    ap.add_argument("--dev", action="store_true", help="a development set (marked as such)")
    a = ap.parse_args(argv)
    if a.dev and M.in_folder(a.out or a.dir, G.DIR):
        C.fail(f"a development summary may not write to the study folder {G.DIR} or inside it. Nothing written.")
    C.precheck()
    m, X = M.load(a.dir, G.STUDY, G, not a.dev, check)
    R = flatten(X)
    seeds = sorted({k[0] for k in X})
    Y = measures(R)
    V = readings(Y)
    V["headlines"] = headlines(Y)
    dev = M.dev_note(m, seeds)
    M.write(Path(a.out or a.dir), tables(Y, V, dev, seeds, len(X)),
            dict(version=VERSION, development=dev or None, manifest=m["key"], commit=m["commit"], seeds=seeds, redraws=len(X), limits=LIMITS,
                 tol=M.TOL, lam_cut=S8.LAM_CUT, readings=V, measures=Y))
    return 0


if __name__ == "__main__":
    sys.exit(main())
