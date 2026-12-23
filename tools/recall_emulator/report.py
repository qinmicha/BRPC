"""select.md of v5.19, stage 1: the verdict first, then every number with a role, then what has none.  Text from records, no arithmetic with a role."""
from __future__ import annotations

from typing import Dict, List, Optional

from .variance import FLOOR_NOTE, LEVELS_OF_INTERVALS

yn, g3 = (lambda b: "yes" if b else "NO"), (lambda v: "-" if v is None else f"{v:.3g}")
pc = lambda v: "-" if v is None else f"{100 * v:.1f} %"


def table(head, rows) -> str:
    return "\n".join("| " + " | ".join(str(c) for c in r) + " |" for r in (head, ["---"] * len(head), *rows))


def ratio(r: dict) -> str:
    return f"{r['value'] / r['reference']:.3f}" if r["reference"] else "-"


def process_summary(records: List[dict]) -> dict:
    """What the Gaussian processes of the cross-validation report about their numerics: how often a parameter ended at a bound, the worst condition
    number and residual, runs the optimiser did not call converged."""
    ends: Dict[str, int] = {}
    for r in records:
        for k, v in r["at_bound"].items():
            ends[f"{k} at its {v} bound"] = ends.get(f"{k} at its {v} bound", 0) + 1
    return dict(fits=len(records), at_bound=dict(sorted(ends.items())), worst_reciprocal_condition=min(r["reciprocal_condition"] for r in records),
                worst_residual=max(r["residual"] for r in records), not_converged=sum(not r["converged"] for r in records))


def conditions(rows: List[dict], what: str) -> str:
    return table(["requirement", what, "refitted network", "ratio", "limit", "holds"],
                 [[r["what"], g3(r["value"]), g3(r["reference"]), ratio(r), f"{r['limit']:g}", yn(r["ok"])] for r in rows])


def candidates(rows: List[dict], names: dict, kept: List[int], chosen: Optional[int]) -> str:
    return table(["candidate", "RMS of d over 15-29 min", *(s["what"] + ", ratio" for s in rows[0]["safeguards"]), "keeps the safeguards", ""],
                 [[f"{r['candidate']} {names[r['candidate']]}", g3(r["upper"]), *(ratio(s) for s in r["safeguards"]), yn(r["candidate"] in kept),
                   "chosen" if r["candidate"] == chosen else ""] for r in rows])


def audit(rows: List[dict]) -> str:
    return table(["rows", "number", "RMS residual", "RMS of the predicted sd", "mean of r^2 / v", "mean of r / sd",
                  *(f"inside {100 * p:.0f} %" for p in LEVELS_OF_INTERVALS)],
                 [[r["group"], r["rows"], g3(r["rms"]), g3(r["sd"]), g3(r["ratio"]), g3(r["signed"]), *map(pc, r["coverage"])] for r in rows])


def verdict(c: dict, f: dict, names: dict, development: bool) -> str:
    """The first line."""
    failed = [r["what"] for r in c["outer"]["conditions"] if not r["ok"]]
    if f["frozen"]:
        word = (f"Outer check passed; candidate {f['candidate']} ({names[f['candidate']]}) is frozen", f"Stage 2 may be implemented with "
                f"{f['artefact']}, sha256 {f['sha256']}.")
    elif failed:
        word = f"Outer check failed: {'; '.join(failed)}", "v5.19 stops here; no emulator is frozen and the 400 held-out rows were not read."
    else:
        word = ("The outer check holds, but the choice on all 1,600 rows is candidate 1, the old recipe",
                "There is no new emulator to study: v5.19 stops here; nothing is frozen and the 400 held-out rows were not read.")
    if development:
        return f"**DEVELOPMENT RUN ON ARTIFICIAL RESPONSES, nothing about the simulator.** On these numbers: {word[0]}."
    return f"**{word[0]}.** {word[1]}"


def report(c: dict, f: dict, held: Optional[List[dict]], process: dict, m: dict, names: dict) -> str:
    """c, f: the records of the choice and of the final fit; held: the audit on the 400 rows, None if nothing is frozen."""
    seeds, one, inner, some = m["seeds"], c["seeds_alone"], c["inner"], len(c["repeats_alone"])
    lines = [
        "# v5.19 stage 1: a PlantSim emulator chosen from simulator rows only" + " (artificial responses)" * m["development"],
        verdict(c, f, names, m["development"]),
        f"## Outer check: the choosing procedure against the refitted network, on rows neither has seen, pooled over {len(seeds)} x 5 outer folds",
        conditions(c["outer"]["conditions"], "procedure"),
        "RMS of d in minutes; response RMSE in units of the standardised response (scale of the 1,600 rows). All must hold.",
        table([f"in the {len(inner)} outer folds", *(f"candidate {k}" for k in names)], [
            ["chosen", *(sum(v["chosen"] == k for v in inner) for k in names)],
            ["kept the safeguards", *(sum(k in v["kept"] for v in inner) for k in names)]]),
        f"## The same procedure on all 1,600 rows: the choice ({some} four-fold cross-validations pooled)",
        candidates(c["choice"]["candidates"], names, c["choice"]["kept"], c["choice"]["chosen"]),
        f"Every ratio at most {c['choice']['candidates'][0]['safeguards'][0]['limit']:g}; of those that keep them all the smallest RMS of d over "
        f"15-29 min, ties by candidate order. Without a role: each of the {some} cross-validations alone would have chosen "
        f"{' '.join(map(str, c['repeats_alone']))}."]
    if f["frozen"]:
        v = f["variance"]
        lines += ["## Variance of the frozen emulator (cross-fitted, simulator rows)",
                  f"sd never below {v['floor']:.3g}: {FLOOR_NOTE}; {pc(v['at_floor'])} of the training rows are at it. Coefficients of log v per sd "
                  f"of the column: intercept {v['intercept']:.3g}; " + "; ".join(f"{k} {b:.3g}" for k, b in v["coefficients"].items()) + ".",
                  audit(v["audit"]),
                  "Load = the larger of W / (M1 theta) and W / (M2 theta). Every row counts once per cross-validation; the row's mean and "
                  "variance come from fits without its own response, but the residuals the variance is fitted to come from means that may have used it. An audit, no limit.",
                  "## The 400 held-out simulator rows (looked at before v5.19, read only after the freeze: descriptive)", audit(held)]
    lines += [
        "## Without a role: each seed's five outer folds alone",
        table(["seed", "chosen", *(r["what"] + ", ratio" for r in one[0]["conditions"]), "all hold"],
              [[r["seed"], " ".join(map(str, r["outer"])), *map(ratio, r["conditions"]), yn(r["passed"])] for r in one]),
        "## Without a role: every candidate on the rows outside the outer folds",
        candidates(c["candidates_outside"], names, [r["candidate"] for r in c["candidates_outside"] if all(s["ok"] for s in r["safeguards"])], None),
        "## Signed residuals at 30 min, reported apart (d can only be 0 or negative there; the level has no part in the choice)",
        table(["", "rows", "mean of y - prediction", "sd over the rows", "d, min"],
              [[r["what"], r["rows"], f"{r['mean']:+.4f}", f"{r['sd']:.4f}", f"{r['d']:+.2f}"] for r in c["at30"]]),
        "## Without a role: by theta level, outer folds, means over the seeds",
        table(["theta", "rows", "in the box", "d network, min", "d procedure, min", "mean residual network", "mean residual procedure"],
              [[a["theta"], a["rows"], b, f"{a['d']:+.2f}", f"{p['d']:+.2f}", f"{a['residual']:+.4f}", f"{p['residual']:+.4f}"]
               for a, p, b in zip(c["levels"]["network"], c["levels"]["procedure"], c["box_rows"])]),
        "## The Gaussian processes' numerics",
        f"{process['fits']} fits in the cross-validation; " + ("; ".join(f"{k}: {n}" for k, n in process["at_bound"].items())
                                                               or "no parameter at a bound")
        + f"; reciprocal condition number at least {process['worst_reciprocal_condition']:.1e}, largest residual of K a = y "
        f"{process['worst_residual']:.1e}; {process['not_converged']} not converged. A noise variance at its lower bound is a numerical nugget, no "
        "estimate; the process's own variance is not used."
        + (f" The frozen fit's own process: {f['fit']['gp']}." if f["frozen"] and f["fit"].get("gp") else ""),
        "## What it rests on",
        "\n".join(f"- {k}: {v}" for k, v in {
            "seeds": ", ".join(map(str, seeds)), "budget": m["budget"], "commit": m["commit"], "versions": ", ".join(
                f"{k} {v}" for k, v in m["versions"].items()), "specification": f"{m['spec']['file']}, sha256 {m['spec']['sha256'][:12]}",
            "data": ", ".join(f"{k}, sha256 {v[:12]}" for k, v in m["data"].items()) + (" (inputs only)" if m["development"] else ""),
            "physical rows": "none was read"}.items())]
    return "\n\n".join(lines) + "\n"
