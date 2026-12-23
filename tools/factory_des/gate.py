"""The numerical gate of v5.18 (specification docs/notes/v518_spec.md, section Numerical gate): functions of arrays, no files, no simulator.

For design i with replications r = 1 .. n: C_ir and F_ir = the coarse and the fine response in transformed standardised units (emulator.py), C_i,
F_i their means, f_i the emulator's prediction, s^2 sample variances (divisor n - 1, so that every part below is unbiased), d_i = F_i - C_i:

    structural_i = d_i^2 - s_{F-C,i}^2 / n        error_i = (C_i - f_i)^2 - s_{C,i}^2 / n        noise_i = s_{F,i}^2
    D^2, E^2, V  = their means over the designs of a set (all six levels; 15-30 min; one level)

Item 1 is in dollars: at a level all single responses, designs and replications together, have a mean and a variance (divisor: number - 1).
"Pooled within-level SD" = of the TWO LEVELS COMPARED, each weighted with its degrees of freedom (POOLED; decision 1 at the end of the
specification).  Every inequality is taken as it stands, without a tolerance; a nan fails (larger() keeps it: max(0.0, nan) is 0.0).

decide() decides.  margins() then shows the estimates' own noise beside every limit (decision 4 there) and has no role."""
from __future__ import annotations

import math
from typing import Dict

import numpy as np

LEVELS = (5, 10, 15, 20, 25, 30)
UPPER = (15, 20, 25, 30)
STEPS = ((15, 20), (20, 25))                             # item 1: revenue falls by at least FALL pooled SD at each step
MIDDLE = (15, 20, 25)                                    # item 4: at NEED or more of these
FALL, RATIO, SHARE, BATCH, NEED = 1.0, 4.0, 4.0, 20.0, 2  # D^2 >= RATIO max(0, E^2); D^2 >= V / SHARE; dbar^2 - s^2 / n_L >= V_L / BATCH
POOLED = "the two levels compared"
JACKKNIFE = ("standard error of value - limit by a jackknife within levels, because theta is fixed by design: every design of the row's own set "
             "(item 1: the two levels compared; items 2 and 3: the levels averaged over; item 4: the level) is left out once, and the results are "
             "compared with the mean of their own level")
SIMS = ("coarse", "fine")


def parts(C, F, f) -> Dict[str, np.ndarray]:
    """Per design: d, structural, error, noise (of the fine runs), noise_C (of the coarse runs)."""
    C, F, f = (np.asarray(v, float) for v in (C, F, f))
    n = C.shape[1]
    d, v = F.mean(1) - C.mean(1), lambda a: a.var(1, ddof=1)
    return dict(d=d, structural=d ** 2 - v(F - C) / n, error=(C.mean(1) - f) ** 2 - v(C) / n, noise=v(F), noise_C=v(C))


def larger(a: float, b: float) -> float:
    return float(np.maximum(a, b))


def pooled_sd(a, b) -> float:
    """The SD of two groups of single responses around their own means."""
    a, b = np.ravel(a), np.ravel(b)
    return math.sqrt((((a - a.mean()) ** 2).sum() + ((b - b.mean()) ** 2).sum()) / (len(a) + len(b) - 2))


def decide(theta, dollars: Dict[str, np.ndarray], C, F, f) -> dict:
    """The gate: theta [designs], dollars {coarse, fine: [designs, replications]}, C, F, f as in the module text.  conditions: one row per
    inequality (item, where, value, limit, ok); items {1 .. 4: bool}; passed: all four."""
    theta, p, rows = np.asarray(theta), parts(C, F, f), []
    mean = lambda k, on: float(p[k][on].mean())
    sets = {"5-30 min": np.isin(theta, LEVELS), "15-30 min": np.isin(theta, UPPER)}
    for sim in SIMS:
        for a, b in STEPS:
            ya, yb = dollars[sim][theta == a], dollars[sim][theta == b]
            fall, sd = float(ya.mean() - yb.mean()), pooled_sd(ya, yb)
            rows.append(dict(item=1, where=f"{sim}, {a} to {b} min", value=fall, limit=FALL * sd, ok=fall >= FALL * sd))
    for name, on in sets.items():
        D2, limit = mean("structural", on), RATIO * larger(0.0, mean("error", on))
        rows.append(dict(item=2, where=name, value=D2, limit=limit, ok=D2 > 0 and D2 >= limit))
    for name, on in sets.items():
        D2, V = mean("structural", on), mean("noise", on)
        rows.append(dict(item=3, where=name, value=D2, limit=V / SHARE, ok=D2 >= V / SHARE))
    for a in MIDDLE:
        on = theta == a
        d = p["d"][on]
        value, limit = float(d.mean() ** 2 - d.var(ddof=1) / len(d)), larger(mean("noise", on) / BATCH, RATIO * larger(0.0, mean("error", on)))
        rows.append(dict(item=4, where=f"{a} min", value=value, limit=limit, ok=value >= limit))
    items = {k: all(r["ok"] for r in rows if r["item"] == k) for k in (1, 2, 3)}
    items[4] = sum(r["ok"] for r in rows if r["item"] == 4) >= NEED
    return dict(conditions=rows, items=items, passed=all(items.values()))


def margins(theta, dollars: Dict[str, np.ndarray], C, F, f) -> list:
    """The estimates' own noise beside every inequality, in the order of decide().  IT HAS NO ROLE: decide() never sees it.  difference = value -
    limit; se = its standard error by a jackknife within levels, because theta is fixed by design and not drawn:

        se^2 = sum over the levels L of the inequality's own set of (n_L - 1) / n_L x sum over the n_L designs i of L of (d_(i) - m_L)^2

    with d_(i) = value - limit as decide() computes them without design i, and m_L = the mean of d_(i) over the designs of L.  Own set: JACKKNIFE;
    with one level this is the ordinary jackknife.  ratio = difference / se.  The emulator is taken as given.  None: not a finite number (fewer than
    three designs at a level), or se is 0."""
    theta, C, F, f = (np.asarray(v) for v in (theta, C, F, f))
    own = [*(s for _ in SIMS for s in STEPS), *((LEVELS, UPPER) * 2), *((a,) for a in MIDDLE)]              # the levels of each inequality's set

    def differences(keep) -> list:
        g = decide(theta[keep], {s: np.asarray(dollars[s])[keep] for s in SIMS}, C[keep], F[keep], f[keep])
        return [r["value"] - r["limit"] for r in g["conditions"]]
    every, rows, finite = np.arange(len(theta)), [], lambda v: float(v) if math.isfinite(v) else None
    left = np.array([differences(every != i) for i in every])                                               # [design left out, inequality]
    for k, (c, levels) in enumerate(zip(decide(theta, dollars, C, F, f)["conditions"], own)):
        by, gap = [left[theta == a, k] for a in levels], c["value"] - c["limit"]
        se = math.sqrt(sum((len(v) - 1) / len(v) * ((v - v.mean()) ** 2).sum() for v in by))
        rows.append(dict(item=c["item"], where=c["where"], designs=sum(len(v) for v in by), difference=finite(gap), se=finite(se),
                         ratio=finite(gap / se) if se > 0 else None))
    return rows


def by_level(theta, x, dollars: Dict[str, np.ndarray], counts: Dict[str, Dict[str, np.ndarray]], C, F, f, end: float) -> list:
    """Per level, without a role: the parts, and per simulator revenue, throughput, utilisation and lost customers.  x [designs, 6]; counts
    {sim: {S, N, lost: [designs, replications], work, blocked: [designs, replications, 3]}}.  Shares of the time: of all machines of the stage."""
    theta, x, p, out = np.asarray(theta), np.asarray(x), parts(C, F, f), []
    machines = np.column_stack([np.ones(len(x)), x[:, 2], x[:, 3]])[:, None, :] * end
    for L in LEVELS:
        on = theta == L
        row = dict(theta=L, designs=int(on.sum()), **{k: float(p[k][on].mean()) for k in ("d", "structural", "error", "noise", "noise_C")})
        for sim in SIMS:
            n, y = counts[sim], dollars[sim][on]
            row[sim] = dict(revenue=float(y.mean()), sd=float(y.std(ddof=1)), shipments=float(n["S"][on].mean()), lost=float(n["lost"][on].mean()),
                            lost_share=float(n["lost"][on].sum() / n["N"][on].sum()),
                            work=[float(v) for v in (n["work"] / machines)[on].mean((0, 1))],
                            blocked=[float(v) for v in (n["blocked"] / machines)[on].mean((0, 1))])
        out.append(row)
    return out


# ------------------------------------------------------------------------------------------------------------ the report
def table(head, rows) -> str:
    return "\n".join("| " + " | ".join(str(c) for c in r) + " |" for r in (head, ["---"] * len(head), *rows))


def report(g: dict, own: list, levels: list, facts: dict, artificial: bool = False) -> str:
    """gate.md: the verdict first, then every inequality with the estimates' own noise beside it (own: margins(), no role), then the tables
    without a role.  artificial: of a development run."""
    yn, g4, usd, pc = (lambda b: "yes" if b else "no"), (lambda v: f"{v:.4g}"), (lambda v: f"{v:,.0f}"), (lambda v: f"{100 * v:.1f} %")
    names = {1: "revenue falls by at least one pooled SD of a single response (dollars)", 2: "structural part D^2 > 0 and >= 4 max(0, E^2)",
             3: "structural part D^2 >= operating variance / 4", 4: f"systematic difference at {NEED} or more of {', '.join(map(str, MIDDLE))} min"}
    failed = [str(k) for k, ok in g["items"].items() if not ok]
    word = "passed: all four items hold" if g["passed"] else f"failed: item{'s' * (len(failed) > 1)} {', '.join(failed)}"
    verdict = (f"**DEVELOPMENT RUN ON ARTIFICIAL NUMBERS, nothing about the factory.** On these numbers: {word}." if artificial else
               f"**Gate {word}.** " + ("Stage 2 may be implemented." if g["passed"] else
                                       "FactoryDES-1 ends here; no evaluation response is generated and nothing is adjusted and rerun. This testbed "
                                       "does not contain the intended contrast; no verdict on calibration."))
    each = [(r, s, r[s]) for r in levels for s in SIMS]
    show = lambda r, v: "-" if v is None else (usd if r["item"] == 1 else g4)(v)
    rows = [[r["item"], r["where"], show(r, r["value"]), show(r, r["limit"]), yn(r["ok"]), show(r, m["difference"]), show(r, m["se"]),
             "-" if m["ratio"] is None else f"{m['ratio']:.1f}"] for r, m in zip(g["conditions"], own)]
    lines = ["# v5.18 FactoryDES-1: numerical gate" + " (artificial numbers)" * artificial, verdict,
             table(["item", "requirement", "holds"], [[k, names[k], yn(ok)] for k, ok in g["items"].items()]),
             "## Every inequality (holds if value >= limit; item 2 also needs its value D^2 > 0 strictly)",
             table(["item", "where", "value", "limit", "holds", "value - limit (no role)", "its standard error (no role)", "ratio (no role)"], rows),
             f"Item 1: dollars, SD pooled over {POOLED}. Items 2 to 4: transformed standardised units, squared.",
             f"The last three columns have NO ROLE in the decision; a result near a limit counts as it falls. They show the estimates' own noise: "
             f"{JACKKNIFE}; and value - limit divided by it.",
             "## By level, without a role",
             table(["theta", "designs", "mean F - C", "structural part", "emulator error", "operating variance, fine", "operating variance, coarse"],
                   [[r["theta"], r["designs"], *(g4(r[k]) for k in ("d", "structural", "error", "noise", "noise_C"))] for r in levels]),
             "Structural part and emulator error are unbiased estimates of mean squares and can be negative.",
             table(["theta", "simulator", "revenue", "SD of a single response", "shipments in ten days", "lost customers", "share of all customers"],
                   [[r["theta"], s, usd(v["revenue"]), usd(v["sd"]), f"{v['shipments']:.1f}", f"{v['lost']:.1f}", pc(v["lost_share"])]
                    for r, s, v in each]),
             table(["theta", "simulator", "in service: assembler", "cleaners", "inspectors", "blocked: assembler", "cleaners"],
                   [[r["theta"], s, *map(pc, (*v["work"], *v["blocked"][:2]))] for r, s, v in each]),
             "Shares of the installed machine time; in service includes repairs (coarse: the downtime allowance).",
             "## What it rests on", "\n".join(f"- {k}: {v}" for k, v in facts.items())]
    return "\n\n".join(lines) + "\n"
