"""The readings of v5.24, evaluated as written (docs/notes/v524_spec.md, "Readings" and the two amendments).  Every condition keeps its number beside its limit.

A reading is dict(holds, conditions, beside, changes): conditions = [dict(what, value, limit, holds)], every one of them has to hold; beside = numbers without a role; changes =
paired changes of its ratios between the two budgets.  At d = 5 every condition of S, M, N, U and P is there twice, first at 16,384/2,048 stay/jump points, the main budget, then
at 4,096/512; at d = 3 there is one budget, 4,096/512."""
from __future__ import annotations

from typing import Dict, List, Optional

import numpy as np

from . import arms as A
from . import integrals
from .scores import EARLY, FAMILY_MEAN, PRIOR_MEAN, Cell, change, compare, difference, rmse, without_noise

LIMITS = dict(distance=0.25, halved=0.5, evidence_mean=3.0, evidence_sd=3.0, reference=0.005, integral_errors=3.0, integral_share=0.05, first=1.10, cost=1.00, returns=0.80,
              share=0.75, near_early=1.10, near_late=1.05, unseen=1.03, headline=0.85)
FAMILIES = "SDNU"
POINTS = {"": "4,096/512", A.LARGER: "16,384/2,048"}      # stay / jump points
WINDOWS = ("W1", "W2", "W5")


def budgets(cell: str) -> tuple:
    """The main one first."""
    return (A.LARGER, "") if cell[1] == "5" else ("",)


def title(cell: str, budget: str) -> str:
    return f"{cell} at {POINTS[budget]}" if cell[1] == "5" else cell


def of(arm: str, budget: str) -> str:
    """The arm's record at a budget; exact filters, constants, the paper's and the review's code have one."""
    return arm + budget if arm in A.TWO else arm


def versus(c: Cell, a: str, b: str, window: str, budget: str = "", seeds=None, fields: tuple = ("mean", "mean")) -> dict:
    """RMSE(a) / RMSE(b) at one budget."""
    return dict(compare(c, of(a, budget), of(b, budget), window, seeds, fields), a=a, b=b, points=POINTS[budget])


def changed(c: Cell, a: str, b: str, window: str, seeds=None, fields: tuple = ("mean", "mean")) -> list:
    """The ratio at the larger budget minus that at the smaller one; nothing at d = 3."""
    if len(budgets(c.name)) == 1:
        return []
    seeds = list(seeds or c.seeds)
    new, old = ((c.mse(of(a, k), window, seeds, fields[0]), c.mse(of(b, k), window, seeds, fields[1])) for k in budgets(c.name))
    return [dict(change(new, old), cell=c.name, a=a, b=b, window=window)]


def at_most(what: str, value: float, limit: float) -> dict:
    return dict(what=what, value=float(value), limit=f"<= {limit:g}", holds=bool(value <= limit))


def below(what: str, value: float, limit: float) -> dict:
    return dict(what=what, value=float(value), limit=f"< {limit:g}", holds=bool(value < limit))


def share_of(what: str, k: int, n: int) -> dict:
    return dict(what=what, value=float(k), limit=f">= {LIMITS['share']:g} x {n}", holds=bool(k >= LIMITS["share"] * n))


def reading(conditions: List[dict], beside: Optional[list] = None, changes: Optional[list] = None) -> dict:
    if not conditions:
        raise ValueError("a reading without a condition")
    return dict(holds=all(c["holds"] for c in conditions), conditions=conditions, beside=beside or [], changes=changes or [])


# ------------------------------------------------------------------------------------------------------------ G
def against_exact(c: Cell, arms, with_evidence: bool) -> tuple:
    """The gate's limits where an exact filter exists: distance, exactness, log evidence."""
    con, beside = [], []
    few = c.seeds[:A.GATE_STREAMS]
    for a in arms:
        for w in ("W5", EARLY):
            own, exact = rmse(c.mse(a, w, c.seeds, ref=("E", "mean"))), rmse(c.mse("E", w, c.seeds))
            con.append(at_most(f"{c.name} {a}, {w}: RMS distance to the exact mean / the exact filter's RMSE ({own:.4f} / {exact:.4f})", own / exact, LIMITS["distance"]))
        large, small = (rmse(c.mse(x, "W5", few, ref=("E", "mean"))) for x in (f"{a}x16", a))
        con.append(at_most(f"{c.name} {a}, W5, {len(few)} streams: distance with 16 times the stay particles and 8 times the jump points / distance ({large:.4f} / {small:.4f})",
                           large / small, LIMITS["halved"]))
        gap = np.array([e - c.rec[s]["E"]["evidence"][0] for s in c.seeds for e in c.rec[s][a]["evidence"]])
        mean, sd = float(gap.mean()), float(gap.std(ddof=1))
        if with_evidence:
            con += [at_most(f"{c.name} {a}: absolute mean of the stream's log evidence minus the exact one ({mean:+.2f})", abs(mean), LIMITS["evidence_mean"]),
                    at_most(f"{c.name} {a}: sd of the same over {len(gap)} runs", sd, LIMITS["evidence_sd"])]
        else:
            beside.append(dict(what=f"{c.name} {a}: log evidence minus the exact one, mean {mean:+.2f}, sd {sd:.2f} (pseudo-evidence, no limit)"))
    return con, beside


def against_larger(c: Cell, arms) -> list:
    """Printed, not decisive (Amendment 2): at d = 5 the distance contains the noise of both runs, and more particles do not cure it."""
    few, out = c.seeds[:A.GATE_STREAMS], []
    for a in arms:
        for k in budgets(c.name):
            own, err = rmse(c.mse(of(a, k), "W5", few, ref=(f"{a}x16", "mean"))), rmse(c.mse(of(a, k), "W5", few))
            out.append(dict(what=f"{title(c.name, k)} {a}, W5, {len(few)} streams: RMS distance to one run with 65,536 stay particles and 4,096 jump points / its RMSE {own / err:.3f} "
                                 f"({own:.4f} / {err:.4f})"))
    return out


FIXED = f"four fixed development batches (seeds {integrals.BATCHES[0][0]}-{integrals.BATCHES[-1][0]}) with G0's proposal, known to pass before the run"


def jump_integrals(records: List[dict]) -> list:
    """Repeated jump samples against the reference integrals: every one of the fixed batches, both numbers of points, int U L_t and int theta_k U L_t of every coordinate."""
    con = []
    for cell in A.PAPER_CELLS:
        own = {int(r["seed"]): r for r in records if r["cell"] == cell}
        if sorted((s, int(r["batch"])) for s, r in own.items()) != sorted(integrals.BATCHES) or len(own) != sum(r["cell"] == cell for r in records):
            raise ValueError(f"{cell}: the jump integrals are not those of the fixed batches")
        where = f"{cell}, jump integrals on {FIXED}"
        errors = [(max(r["reference"]["relative_se"]), s) for s, r in own.items()]
        con.append(at_most(f"{where}: largest relative standard error of the reference (batch {max(errors)[1]})", max(errors)[0], LIMITS["reference"]))
        for i, n in enumerate(integrals.POINTS):
            z, off = [], []
            for s, r in own.items():
                q = r["samples"][i]
                if q["points"] != n or q["repeats"] != integrals.REPEATS:
                    raise ValueError(f"{cell}_{s}: not {integrals.REPEATS} samples of {n} points")
                for name, ratio, se, se0 in zip(r["integrals"], q["ratio"], q["se"], r["reference"]["relative_se"], strict=True):
                    z.append((abs(ratio - 1.0) / float(np.hypot(se, se0)), f"{s}, {name}"))
                    off.append((abs(ratio - 1.0), f"{s}, {name}"))
            words = f"{where}, mean of {integrals.REPEATS} samples of {n:,} points over the reference: largest distance from 1 of {len(z)}"
            con += [at_most(f"{words}, in combined standard errors ({max(z)[1]})", max(z)[0], LIMITS["integral_errors"]), at_most(f"{words} ({max(off)[1]})", max(off)[0], LIMITS["integral_share"])]
    return con


def gate(cells: Dict[str, Cell], records: List[dict]) -> dict:
    """Decisive: the exact filter at d = 3, the factorised family at d = 5, the jump integrals in S5 and D5."""
    con, beside = [], []
    for f in FAMILIES:
        c = cells[f"{f}3"]
        k, b = against_exact(c, ("G0", "G0+", "GP"), f != "D")
        con += k
        beside += b
        d = difference(c.mse("GP", "W5", c.seeds, ref=("E", "mean")), c.mse("G0", "W5", c.seeds, ref=("E", "mean")))
        beside.append(dict(what=f"{c.name}, W5: distance of GP minus distance of G0 to the exact mean {d['difference']:+.4f} [{d['lo']:+.4f}, {d['hi']:+.4f}]"))
    con += against_exact(cells["F5"], ("G0",), True)[0]
    c = cells["F5"]
    own, exact = rmse(c.mse(of("G0", A.LARGER), "W5", c.seeds, ref=("E", "mean"))), rmse(c.mse("E", "W5", c.seeds))
    beside.append(dict(what=f"{title('F5', A.LARGER)} G0, W5: RMS distance to the exact mean / the exact filter's RMSE {own / exact:.3f} ({own:.4f} / {exact:.4f})"))
    con += jump_integrals(records)
    for f in FAMILIES:
        for d in "35":
            beside += against_larger(cells[f + d], ("G0", "GP", "GM"))
    return reading(con, beside)


# ------------------------------------------------------------------------------------------------------------ S, M, N, U
def said(ratios: List[dict]) -> str:
    """What the specification allows to be written of a cell's first-visit ratios: the upper end below 1.10, at both budgets where there are two."""
    if all(r["hi"] < LIMITS["first"] for r in ratios):
        return "not worse than the restart"
    return "no statement that it is not worse: the interval's upper end is not below 1.10" + " at both budgets" * (len(ratios) > 1)


def constants(c: Cell, arms, windows, budget: str, seeds=None) -> list:
    """The arms over the two constant guesses of family D."""
    if c.name[0] != "D":
        return []
    out = [versus(c, a, k, w, budget, seeds) for w in windows for k in (PRIOR_MEAN, FAMILY_MEAN) for a in arms]
    return [dict(r, what="the constant wins" if r["ratio"] > 1.0 else "") for r in out]


def stop_rule(cells: Dict[str, Cell]) -> dict:
    con, beside, changes = [], [], []
    for name in ("S3", "S5", "D3", "D5"):
        c = cells[name]
        first = {k: versus(c, "GM", "R2", "W1", k) for k in budgets(name)}
        for k, r in first.items():
            con.append(at_most(f"{title(name, k)}, first visits (W1): RMSE(GM) / RMSE(R2)", r["ratio"], LIMITS["first"]))
            beside.append(dict(r, what=said(list(first.values()))))
            own = versus(c, "GM", "G0", "W1", k)
            beside.append(dict(own, what="a cost of the memory at first visits" if own["lo"] > LIMITS["cost"] else ""))
            beside.append(versus(c, "G0", "R2", "W1", k))
            beside += [versus(c, "GM", "E", "W1", k, fields=("mean", "restarts"))] if name[1] == "3" else []
            beside += constants(c, ("GM", "G0", "R2"), ("W1",), k)
        if name in A.PAPER_CELLS:                        # the review's code has one size: beside the smaller budget
            beside += [versus(c, "GM", "R1", "W1"), versus(c, "V1", "R2", "W1"), versus(c, "V2", "R2", "W1")]
        changes += changed(c, "GM", "R2", "W1") + changed(c, "GM", "G0", "W1")
    return reading(con, beside, changes)


def gain(r: dict, limit: float, words: str) -> list:
    """The three conditions of a gain: the ratio, the upper end of its interval, the share of the streams."""
    return [at_most(f"{words}: {r['a']} / {r['b']}", r["ratio"], limit), below(f"{words}: {r['a']} / {r['b']}, upper end of the interval", r["hi"], 1.0),
            share_of(f"{words}: streams in which {r['a']} is better than {r['b']}", r["better"], r["n"])]


def memory(cells: Dict[str, Cell]) -> dict:
    con, beside, changes, by_cell = [], [], [], {}
    for name in ("S3", "S5", "D3", "D5"):
        c, own = cells[name], []
        for k in budgets(name):
            for b in ("G0", "G0+", "R2"):
                r = versus(c, "GM", b, "W2", k)
                own += gain(r, LIMITS["returns"], f"{title(name, k)}, returns (W2)")
                beside.append(r)
            beside += [versus(c, "GM", "R3", "W2", k), versus(c, "GP", "G0", "W2", k)] + constants(c, ("GM", "G0"), ("W2",), k)
        by_cell[name] = all(v["holds"] for v in own)
        con += own
        for b in ("G0", "G0+", "R2"):
            changes += changed(c, "GM", b, "W2")
    return dict(reading(con, beside, changes), cells=by_cell)


def shuffled(cells: Dict[str, Cell]) -> dict:
    """The control GS (GM with the archive of another stream of the family) at the returns of S5 and D5, at both budgets.
      like       at a budget GS and GM both meet M's limits against G0: the gain is not recurrence
      alone      GS meets them at a budget where GM does not
      separated  at both budgets GM meets M's limits against G0, GS does not, and the interval of GM / GS lies below 1: more than shrinkage to the family's typical values
                 (GM / GS alone would also be small where a foreign archive only does harm)"""
    out = {}
    for name in A.PAPER_CELLS:
        c, rows = cells[name], []
        for k in budgets(name):
            if not c.has(of("GS", k)):
                raise ValueError(f"{name}: the control {of('GS', k)} is required")
            gs, gm = (versus(c, a, "G0", "W2", k) for a in ("GS", "GM"))
            meets = lambda r: all(v["holds"] for v in gain(r, LIMITS["returns"], name))
            rows.append(dict(ratio=gs, own=versus(c, "GM", "GS", "W2", k), gains=meets(gs), memory_gains=meets(gm)))
        like = any(v["gains"] and v["memory_gains"] for v in rows)
        out[name] = dict(budgets=rows, like=like, alone=any(v["gains"] for v in rows) and not like, separated=not like and all(v["memory_gains"] and v["own"]["hi"] < 1.0 for v in rows),
                         changes=changed(c, "GM", "GS", "W2"))
    return out


def near(cells: Dict[str, Cell]) -> dict:
    con, beside, changes = [], [], []
    for name in ("N3", "N5"):
        c = cells[name]
        for k in budgets(name):
            for w, limit in (("W2", "near_early"), ("W4", "near_late")):
                r = versus(c, "GM", "G0", w, k)
                con.append(at_most(f"{title(name, k)}, near-returns ({w}): GM / G0", r["ratio"], LIMITS[limit]))
                beside.append(r)
            beside.append(versus(c, "GM", "R3", "W2", k))
        changes += changed(c, "GM", "G0", "W2") + changed(c, "GM", "G0", "W4")
    return reading(con, beside, changes)


def unseen(cells: Dict[str, Cell]) -> dict:
    con, beside, changes = [], [], []
    for name in ("U3", "U5"):
        for k in budgets(name):
            r = versus(cells[name], "GM", "G0", "W5", k)
            con.append(at_most(f"{title(name, k)}, no recurrence (W5): GM / G0", r["ratio"], LIMITS["unseen"]))
            beside.append(r)
        changes += changed(cells[name], "GM", "G0", "W5")
    return reading(con, beside, changes)


def noise(cells: Dict[str, Cell]) -> List[dict]:
    """The Monte Carlo share of the RMSE and GM / G0 without it, in W1, W2 and W5 apart.  The primary scores stay those of single runs."""
    out = []
    for name in (f + d for d in "35" for f in FAMILIES):
        c = cells[name]
        for k in budgets(name):
            for w in WINDOWS:
                if name[0] == "U" and w == "W2":         # no returns
                    continue
                r = {a: c.noise(of(a, k), w) for a in ("G0", "GM", "R2")}
                q = versus(c, "GM", "G0", w, k)["ratio"]
                out.append(dict(cell=name, points=POINTS[k], window=w, share=r, ratio=q, corrected=without_noise(q, r["GM"], r["G0"])))
    return out


# ------------------------------------------------------------------------------------------------------------ P
def headline(cells: Dict[str, Cell]) -> dict:
    """P* = the configuration that is not given the change points (1 to 4 and the constant hazard) and the reading (the runner's number, or clipped to the box) with the lowest W5 RMSE,
    chosen once per cell.  Because it is chosen on the scored runs, GM's interval has to lie below 1 against every eligible configuration and reading; in family D GM has to be better
    than the prior mean too.  The best one with the published particle number stands beside it, and so do the arms that are given the change points and the normalised posterior mean."""
    con, out, changes, windows = [], {}, [], ("W5", "W1", "W2")
    for name in A.PAPER_CELLS:
        c, runs = cells[name], A.paper_runs(name)
        seeds = c.seeds[:A.PAPER_STREAMS]
        err = {f: {k: {w: rmse(c.mse(runs[k], w, seeds, f)) for w in windows} for k in A.PAPER} for f in (*A.READINGS, "normalised")}

        def best(pool, fields=A.READINGS) -> dict:
            """The lowest W5 RMSE; the runner's own number where clipping changes nothing."""
            k, f = min(((k, f) for k in pool if runs[k] == k for f in fields), key=lambda v: err[v[1]][v[0]]["W5"])
            return dict(configuration=k, reading=f, name=label(k, f), rmse=err[f][k]["W5"])

        def against(a: str, p: dict, w: str, budget: str) -> dict:
            return {**versus(c, a, runs[p["configuration"]], w, budget, seeds, ("mean", p["reading"])), "b": label(p["configuration"], p["reading"])}

        star, published, n = best(A.CONTEST), best(A.SMALL), best(A.CONTEST, ("normalised",))
        eligible = [dict(configuration=k, reading=f) for k in A.CONTEST if runs[k] == k for f in A.READINGS]
        by = []
        for k in budgets(name):
            r = against("GM", star, "W5", k)
            con += gain(r, LIMITS["headline"], f"{title(name, k)}, all batches after segment 1 (W5)")
            top = max((against("GM", p, "W5", k) for p in eligible), key=lambda v: v["hi"])
            con.append(below(f"{title(name, k)}, W5: largest upper end of GM's intervals against the {len(eligible)} eligible configurations and readings ({top['b']})", top["hi"], 1.0))
            if name[0] == "D":
                con += [below(f"{title(name, k)}, {w}: GM / {PRIOR_MEAN}", versus(c, "GM", PRIOR_MEAN, w, k, seeds)["ratio"], 1.0) for w in ("W2", "W5")]
            every = [dict(configuration=q, reading=f) for q in A.PAPER for f in A.READINGS]
            by.append(dict(points=POINTS[k], against_star=r, against_published=against("GM", published, "W5", k), tracking=against("G0", star, "W5", k),
                           borrowing=[versus(c, "GM", "G0", w, k, seeds) for w in windows], constants=constants(c, ("GM", "G0"), windows, k, seeds),
                           ratios=[against(a, p, w, k) for p in every for w in windows for a in ("GM", "G0")],
                           normalised=dict(against("GM", n, "W5", k), what="the normalised posterior mean, its own best configuration")))
        changes += [{**v, "b": star["name"]} for v in changed(c, "GM", runs[star["configuration"]], "W5", seeds, ("mean", star["reading"]))] + changed(c, "GM", "G0", "W5", seeds)
        out[name] = dict(star=star, published=published, rmse=err, budgets=by,
                         constants={k: {w: rmse(c.mse(k, w, seeds)) for w in windows} for k in c.constants})
    return dict(reading(con, changes=changes), cells=out)


def label(configuration: str, field: str) -> str:
    return configuration + {"mean": "", "clipped": " clipped", "normalised": " normalised"}[field]


# ------------------------------------------------------------------------------------------------------------ all
def evaluate(cells: Dict[str, Cell], records: List[dict]) -> dict:
    """G first; the others only if it holds."""
    g = gate(cells, records)
    if not g["holds"]:
        return dict(G=g, S=None, M=None, N=None, U=None, P=None, GS=None, noise=None)
    return dict(G=g, S=stop_rule(cells), M=memory(cells), N=near(cells), U=unseen(cells), P=headline(cells), GS=shuffled(cells), noise=noise(cells))


def outcome(r: dict) -> List[str]:
    """The sentences of the specification's "What each outcome means" that apply, with the wording of Amendment 2."""
    if not r["G"]["holds"]:
        return ["G fails: a numerical check of the filter does not hold within the stated precision. Fix that first; no other reading counts."]
    out = ["G holds. Checked were: the arms without memory as prior against the exact filter at three parameters, the factorised family against its exact filter at five, and the jump "
           "sample's integrals at five in S and D against an independent reference. The jump integrals come from "
           f"{FIXED}: they repeat a development result and say nothing new about the study's streams. "
           "That the filter at five parameters equals the posterior was not checked and is not claimed: the readings there are of the filter with the stated numbers of particles."]
    s, m = r["S"]["holds"], r["M"]["holds"]
    if not s:
        out.append("S fails: without change points the candidate loses first visits against a restart. The study stops after stage 1, memory in the jump part is not adopted in "
                   "this form, nothing is retuned.")
    elif m:
        out.append("S and M hold: stored regimes as a jump prior are the several-parameter form of recall; stage 2.")
    else:
        out.append("S holds, M fails: memory adds nothing at returns beyond the flat filter with the same budget, by the limits fixed before the run; stage 2 only for the filter.")
    first = [v for v in r["S"]["beside"] if v["b"] == PRIOR_MEAN]
    worse = [f"{v['a']} in {v['cell']} at {v['points']} ({v['ratio']:.2f})" for v in first if v["ratio"] > 1.0]
    out.append("S in family D is a rule about harm relative to a restart, nothing more. On first visits (W1) the constant prior mean " + (
        f"wins, RMSE over the constant's: {', '.join(worse)}." if worse else "wins against none of GM, G0 and R2."))
    like, alone, separated = ([k for k, v in r["GS"].items() if v[what]] for what in ("like", "alone", "separated"))
    neither = [k for k, v in r["GS"].items() if not v["like"] and not v["separated"]]
    if like:
        out.append(f"GS gains like GM ({', '.join(like)}): the gain is not recurrence; no borrowing claim.")
    if alone:
        out.append(f"GS meets M's limits against G0 where GM does not ({', '.join(alone)}): GM has no gain there that recurrence would have to explain.")
    if separated:
        out.append(f"GM gains at returns, and the interval of GM / GS lies below 1, at both budgets ({', '.join(separated)}): the gain is more than shrinkage to the family's typical "
                   "values.")
    if neither:
        out.append(f"GM's gain at returns and an interval of GM / GS below 1 are not both there at both budgets ({', '.join(neither)}): true recurrence is not separated from shrinkage to "
                   "the family's typical values.")
    bad = [k for k in "NU" if not r[k]["holds"]]
    if bad:
        out.append(f"{' and '.join(bad)} fail{'s' * (len(bad) == 1)}: the memory prior is kept for exact recurrence only.")
    if not r["P"]["holds"]:
        out.append("P: \"clearly better than the paper's method\" is not written: not every condition holds.")
    elif not s:
        out.append("P: every condition holds, but S fails and the candidate is not adopted: \"clearly better than the paper's method\" is not claimed for it.")
    else:
        out.append("P: clearly better than the paper's method.")
    out.append("At five parameters every reading was made at two budgets, and one that holds does so at both. The same decision at both is not a stable effect size: the changes between them "
               "are printed.")
    return out
