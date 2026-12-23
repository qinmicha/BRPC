"""report.md of v5.21 and of v5.12's companion: the verdict first, in the words of the specification, then every condition with its value, limit and yes or no and every
miss with its excess, then what has no role.  Text from the numbers of scores.results; nothing with a role is computed here."""
from __future__ import annotations

import math
from typing import Dict, List, Optional

from tools.recall_explore.common import f4, sg, table, yn
from tools.recall_refit import scores as SC
from tools.recall_refit import streams as S
from tools.recall_refit.report import misses, some

from . import scores as X

WHO = {"A": "the file in use", "B": "A with v5.7's correction, cross-fitted by level", "E": "ensembles of five networks on nine features, each ensemble an emulator of its own",
       "F": "ensembles of five networks on the six inputs, matched to E's by training seeds, validation rows and batches"}
TEXT = {
    "v521": dict(
        title="v5.21 nine-feature ensembles with fresh training seeds", asked="E, the {n} nine-feature ensembles of five, against A, the file in use",
        passed="With fresh training seeds and redrawn streams the recipe lowers the filter's theta error on these rows, with honest intervals and the memory's value kept.",
        failed="The joint claim is not established, also if only one or two conditions are missed narrowly; the misses are given with their excess and are not put down to chance.",
        one=" Reading 1 holds: the gain in point estimation is a property of the recipe on these rows and not of one draw.",
        always="Neither outcome is physical replication: the rows are the same, and twenty training draws are no twenty plants (16 of 20 gives a one-sided 95 % lower bound of 0.60 "
               "for the share of draws). Neither changes v5.12. No rescue arm, no retuning."),
    "v521_companion": dict(
        title="Companion of v5.12: the nine-feature ensembles on the grid filter, delivered panels",
        asked="E, the {n} frozen nine-feature ensembles of five on the grid filter, against A, the file in use, on the three panels",
        passed="{panels} A pass is confirmation on new rows of the same simulator in that sense, no more.",
        failed="The joint claim is not confirmed on these panels, also if only one or two conditions are missed narrowly; the misses are given with their excess and are not put "
               "down to chance. {panels}",
        one=" Reading 1 holds: averaged over the three panels the gain in point estimation is there on the new rows, in that sense, no more.",
        always="v5.12's own evaluation of the same panels is the primary one; both verdicts are published whatever they are, and neither is selected or changed because of the other.")}
words = lambda c: "ensembles" in c["what"]
num = lambda c, v: f"{v:.0f}" if words(c) else sg(v) if "-" in c["what"].split(",")[-1] else f4(v)
cell = lambda p, law: "mode 0" if p == S.MODE0 else f"{p} {law}"
three = lambda v: f"{v:.3f}".replace("nan", "-")


def cells(r: dict) -> list:
    return [*X.CELLS, *[(S.MODE0, "flat")] * (S.MODE0 in r["parts"])]


def defined(r: dict, arm: str, part: str) -> bool:
    return math.isfinite(r["values"]["all"][arm][part]["flat"]["rmse"])


def in_panels(r: dict) -> str:
    """In how many panels the improvement holds, and what the companion's specification says three of them can show at best."""
    if "panels" not in r:
        return ""
    k, n = sum(p["lower"] for p in r["panels"].values()), len(r["panels"])
    return (f"E's RMSE, averaged over the eight stream-rule combinations and the ensembles, is lower than A's in {k or 'none'} of the {n} panels{', so the improvement is not unanimous' * (0 < k < n)}. "
            "Three panels are three independent replicates; unanimous improvement gives at best an exact two-sided sign-flip p of 0.25.")


def verdict(r: dict, m: dict) -> str:
    """The first sentence of the report, and what the specification says it means."""
    main, t, n = r["main"], TEXT[m["study"]], len(r["ensembles"])
    who = t["asked"].format(n=n)
    if main["passed"]:
        first, then = f"PASS: all four readings hold for {who} ({main['asked']} conditions)", t["passed"]
    else:
        k = [f"{x} ({SC.READINGS[x]})" for x in main["failed"]]
        first = (f"FAIL: reading{'s' * (len(k) > 1)} {' and '.join(k) if len(k) < 3 else ', '.join(k)} of four {'do' if len(k) > 1 else 'does'} not hold for {who} "
                 f"({main['missed']} of {main['asked']} conditions missed)")
        then = t["failed"] + t["one"] * main["met"]["1"]
    if m["development"]:
        return f"**DEVELOPMENT RUN ON ARTIFICIAL RESPONSES, nothing about the plant or the ensembles.** On these numbers: {first}."
    return f"**{first}.** {then.format(panels=in_panels(r))} {t['always']}"


# ------------------------------------------------------------------------------------------------------------ the readings
def readings(r: dict) -> List[str]:
    main, sp = r["main"], r["spread"]
    rows = [[k, SC.READINGS[k], str(sum(c["reading"] == k for c in main["conditions"])), str(sum(c["reading"] == k and not c["met"] for c in main["conditions"])),
             yn(main["met"][k]), f"{sum(x['met'][k] for x in sp['alone'].values())} of {len(sp['alone'])}",
             f"{sum(x['met'][k] for x in sp['left_out'].values())} of {len(sp['left_out'])}", yn(r["main_no30"]["met"][k])] for k in SC.READINGS]
    return table(["reading", "", "conditions", "missed", "holds", "holds for single ensembles (no role)", "holds with one ensemble left out (no role)",
                  "holds without 30 min (no role)"], rows)


def conditions(r: dict) -> List[str]:
    rows = [[c["reading"], c["setting"], c["what"], num(c, c["value"]), f"{c['op']} {num(c, c['limit'])}", yn(c["met"]), f4(e["sd"]), num(c, e["low"]), num(c, e["high"]),
             str(e["met"]), num(c, x["value"])] for c, e, x in zip(r["main"]["conditions"], r["spread"]["each"], r["main_no30"]["conditions"])]
    return table(["reading", "setting", "what", "value", "limit", "holds", "sd over the ensembles", "smallest", "largest", "ensembles that meet it alone",
                  "value without 30 min"], rows)


# ------------------------------------------------------------------------------------------------------------ without a role
def compared(c: dict) -> List[str]:
    """E against F or B: the conclusion, then what it rests on."""
    n, d, o = len(c["cells"]), c["difference"], c["other"]
    top = c["cells"][c["largest"]]["ratio"]
    text = (f"**{c['case'].capitalize()}:** {c['words']}. E's RMSE, averaged over the {n} stream-rule combinations, is {c['ratio']:.3f} times {o}'s (better: at most "
            f"{SC.LIMITS['rmse']}); {c['lower']} of {c['ensembles']} ensembles have the lower one of their pair, {c['higher']} the higher one (asked: {c['asked']}). Difference in the "
            f"pairs {sg(d['mean'])} min, sd {f4(d['sd'])}, {sg(d['low'])} to {sg(d['high'])}. Combination by combination the ratio is at most {SC.LIMITS['rmse']} in "
            f"{c['separately']} of {n}, the largest is {top:.3f} ({c['largest']})" + (f"; in mode 0, which the rule leaves out, it is {c['mode0']:.3f}" if math.isfinite(c["mode0"]) else "") + ".")
    rows = [[k, f4(v["E"]), f4(v["other"]), f"{v['ratio']:.3f}", f"{v['lower']} of {c['ensembles']}", sg(v["coverage"]), sg(v["score"])] for k, v in c["cells"].items()]
    return ["", text, *table(["", "RMSE of E", f"RMSE of {o}", f"E / {o}", "pairs in which E's is lower", f"coverage at 5-25 min, E - {o}", f"interval score, E - {o}"], rows)]


def by_ensemble(r: dict, tail: str = "") -> List[str]:
    rows = []
    for e, x in r[f"spread{tail}"]["alone"].items():
        ratio = {c["setting"]: c["value"] for c in x["conditions"] if c["what"] == "RMSE, E / A"}
        b = r[f"better{tail}"][e]
        rows.append([e, *(f"{ratio[cell(*k)]:.3f}" for k in cells(r)), yn(b["average"]), f"{b['separately']} of 8",
                     *(f"{yn(x['met'][k])} ({sum(c['reading'] == k and not c['met'] for c in x['conditions'])})" for k in SC.READINGS), yn(x["passed"])])
    return table(["ensemble", *(f"RMSE / A's, {cell(*k)}" for k in cells(r)), "lower than A averaged over the eight", "lower separately in",
                  *(f"reading {k} (missed)" for k in SC.READINGS), "all four"], rows)


def left_out(r: dict) -> List[str]:
    key, rows = (lambda c: (c["setting"], "ensembles" if words(c) else c["what"])), []
    full = {key(c): c["met"] for c in r["main"]["conditions"]}
    for e, x in r["spread"]["left_out"].items():
        turned = [f"{c['setting']}: {c['what']} ({num(c, c['value'])})" for c in x["conditions"] if full[key(c)] != c["met"]]
        rows.append([e, "PASS" if x["passed"] else "FAIL", some(x["failed"]), str(x["missed"]), "; ".join(turned) or "-"])
    return table(["left out", "verdict", "readings that fail", "conditions missed", "conditions that turn"], rows)


def grid(r: dict, what: str, scope: str = "all") -> List[str]:
    v, arms = r["values"][scope], r["arms"]
    rows = [[cell(*k), *(f4(v[a][k[0]][k[1]][what]) for a in arms), *(three(v[a][k[0]][k[1]][what] / v["A"][k[0]][k[1]][what]) for a in arms[1:])] for k in cells(r)]
    return table(["", *arms, *(f"{a} / A" for a in arms[1:])], rows)


def levels(r: dict, what: str, fmt) -> List[str]:
    v = r["values"]["all"]
    rows = [[f"{p} {law}", a, *(fmt(v[a][p][law][f"{what} {L}"]) for L in S.LEVELS)] for p, law in X.CELLS for a in r["arms"] if defined(r, a, p)]
    return table(["", "emulator", *(f"{L} min" for L in S.LEVELS)], rows)


def intervals(r: dict) -> List[str]:
    v, keys = r["values"]["all"], ("coverage", "coverage early", "coverage late", "width", "score", "score all", "pit", "pit low", "pit high")
    rows = [[cell(p, law), a, *(f4(v[a][p][law][k]) for k in keys)] for p, law in cells(r) for a in r["arms"] if defined(r, a, p)]
    return table(["", "emulator", "coverage", "early (n <= 3)", "late", "width, min", "interval score", "interval score, all levels", "mean PIT", "PIT < 0.1",
                  "PIT > 0.9"], rows)


def memory(r: dict, scope: str) -> List[str]:
    v, rows = r["values"][scope], []
    for p in S.STREAMS:
        for a in (a for a in r["arms"] if defined(r, a, p)):
            f, b = v[a][p]["flat"], v[a][p]["veto"]
            rows.append([p, a, f4(f["first"]), f4(b["first"]), three(b["first"] / f["first"]), sg(b["first"] - f["first"]), f4(f["rev"]), f4(b["rev"]), sg(f["rev"] - b["rev"])])
    return table(["", "emulator", "first visits, flat", "veto", "veto / flat", "excess (veto - flat)", "revisits, flat", "veto", "gain (flat - veto)"], rows)


def mode0(r: dict) -> List[str]:
    rows = []
    for region, x in r["mode0"].items():
        for a, v in x["arms"].items():
            ends = [f4(v["low"]), f4(v["high"])] if a != "A" else ["-", "-"]
            rows.append([region, str(x["batches"]), a, f4(v["rmse"]), three(v["rmse"] / x["arms"]["A"]["rmse"]), *ends, sg(v["bias"]), f4(v["coverage"]), f4(v["width"]), f4(v["pit"])])
    return table(["mode 0", "batches", "emulator", "RMSE", "RMSE / A's", "smallest over the ensembles", "largest", "mean signed error", "coverage", "width, min", "mean PIT"], rows)


def panels(r: dict) -> List[str]:
    """Every panel alone: its readings, then its scores."""
    ps, rows = r["panels"], []
    for i, c in enumerate(r["main"]["conditions"]):
        rows.append([c["reading"], c["setting"], c["what"], num(c, c["value"]), *(num(c, x["conditions"][i]["value"]) + " !" * (not x["conditions"][i]["met"]) for x in ps.values())])
    out = table(["panel (stream seed)", "conditions met", "readings that fail", "E's RMSE, averaged over the eight and the ensembles, lower than A's",
                 "ensembles with a lower RMSE than A, averaged over the eight"],
                [[str(s), f"{x['asked'] - x['missed']} of {x['asked']}", some(x["failed"]), yn(x["lower"]), f"{sum(b['average'] for b in x['better'].values())} of {len(x['better'])}"]
                 for s, x in ps.items()])
    out += ["Scores of every panel:", *table(["panel", "", *(f"RMSE of {a}" for a in r["arms"]), "E / A", *(f"coverage of {a}" for a in r["arms"]), *(f"interval score of {a}" for a in r["arms"])], [
        [str(s), cell(*k), *(f4(x["values"][a][k[0]][k[1]]["rmse"]) for a in r["arms"]), three(x["values"]["E"][k[0]][k[1]]["rmse"] / x["values"]["A"][k[0]][k[1]]["rmse"]),
         *(f4(x["values"][a][k[0]][k[1]][w]) for w in ("coverage", "score") for a in r["arms"])] for s, x in ps.items() for k in cells(r)])]
    return out + ["Every condition for every panel alone, limits as above (! = missed):", *table(["reading", "setting", "what", "all panels", *map(str, ps)], rows)]


def training(fits: Dict[str, List[dict]]) -> List[str]:
    """fits {ensemble: the training records of its five networks}: epochs, and the error on the 160 validation rows."""
    ends = lambda v: f"{min(v)}-{max(v)}"
    rows = []
    for name, five in fits.items():
        error = [math.sqrt(x["validation_mse"]) for x in five]
        rows.append([name, ends([x["epochs"] for x in five]), ends([x["best_epoch"] for x in five]), *(f4(v) for v in (sum(error) / len(error), min(error), max(error)))])
    return table(["ensemble", "epochs", "best epoch", "RMSE of the validation rows, mean of its networks", "smallest", "largest"], rows)


def appendix(r: dict) -> List[str]:
    alone = r["spread"]["alone"]
    rows = [[c["reading"], c["setting"], c["what"], *(num(c, x["conditions"][i]["value"]) + " !" * (not x["conditions"][i]["met"]) for x in alone.values())]
            for i, c in enumerate(r["main"]["conditions"])]
    return table(["reading", "setting", "what", *alone], rows)


def report(r: dict, m: dict, rests: Dict[str, str], fits: Optional[Dict[str, List[dict]]] = None) -> str:
    """r: scores.results; m: the manifest; rests: what else the numbers rest on, the origin of the responses among it; fits: the training records by ensemble (v5.21)."""
    E, seeds, sp, n30 = r["ensembles"], m["seeds"], r["spread"], r["spread_no30"]
    first = "panels" if "panels" in r else "stream seeds"
    wins = sum(x["average"] for x in r["better"].values())
    away = " and mode 0" * (S.MODE0 in r["parts"] and not defined(r, "B", "P20"))
    lines = ["# " + TEXT[m["study"]]["title"] + " (artificial responses)" * m["development"], "", verdict(r, m), "",
             "Emulators: " + "; ".join(f"{a} {WHO[a]}" for a in r["arms"]) + f". E is primary, A the reference; the others have no role. Errors in minutes, posterior mean minus truth. Averages: "
             f"splits, then {first}, then the {len(E)} ensembles; ratios and differences last.", "",
             "## The four readings, E against A", *readings(r),
             "Every condition (all are required). The last five columns have no role: the condition for each ensemble alone, and with every batch at 30 min left out.",
             *conditions(r), misses(r["main"]), "", "## Without a role from here on", ""]
    if "panels" in r:
        lines += ["### Every panel alone", *panels(r)]
    for o, c in r["against"].items():
        lines += [f"### E against {o}", *compared(c)]
    lines += ["The rule, written down before any of these numbers was seen: E is better if its RMSE, averaged over the combinations in which both are defined and over the ensembles, is at "
              f"most {SC.LIMITS['rmse']} times the other's and at least 80 % of the ensembles have a lower one than their partner (F: the ensemble of the same training seeds; B: one "
              "emulator); worse if both hold with the two exchanged; otherwise not separated. Neither conclusion has a part in the verdict.", "",
              "### Every ensemble alone", *by_ensemble(r),
              f"Averaged over the eight stream-rule combinations {wins} of {len(E)} ensembles have a lower RMSE than A; one-sided 95 % lower bound for the share of training draws "
              f"{X.share(wins, len(E)):.2f}. {sum(x['separately'] == 8 for x in r['better'].values())} have a lower one in each of the eight separately. All values are at the end.", "",
              "### The verdict with every ensemble left out", "", f"{sum(x['passed'] for x in sp['left_out'].values())} of {len(sp['left_out'])} pass. Lower RMSE than A is asked of "
              f"{SC.needed(max(len(E) - 1, 1))} of the {len(E) - 1} ensembles left.", *left_out(r), "### RMSE", *grid(r, "rmse")]
    if away:
        lines += ["B is not defined for P20, whose stream holds v5.7's calibration rows, nor for mode 0.", ""]
    lines += ["### Mean signed error by level", *levels(r, "bias", sg), "### RMSE by level", *levels(r, "rmse", f4), "### Intervals and PIT at 5-25 min", *intervals(r),
              "A calibrated law has mean PIT 0.5 and a share of 0.1 on each side.", "", "### Coverage by level", *levels(r, "coverage", f4),
              "At 30 min, the end of the box, the central interval cannot hold the truth.", "",
              "### Early batches (n <= 3): first visits without the stream's first segment, and revisits; MAE", *memory(r, "all")]
    if "mode0" in r:
        lines += ["### Mode 0, below 5 min apart", *mode0(r), "The physical rows of the streams begin at 5 min; below it only mode 0 has any.", ""]
    lines += ["### Without 30 min", "", f"Coverage, width, interval score and PIT are those at 5-25 min and hold no batch at 30 min anyway. The readings would be {'met' if r['main_no30']['passed'] else 'missed: ' + some(r['main_no30']['failed'])}; "
              f"{sum(x['passed'] for x in n30['alone'].values())} of {len(n30['alone'])} ensembles alone would meet them, and {sum(x['passed'] for x in n30['left_out'].values())} of "
              f"{len(n30['left_out'])} verdicts with one ensemble left out would be a pass. " + " ".join(
                  f"E against {o}: {c['case']}, ratio {c['ratio']:.3f}, {c['lower']} of {c['ensembles']} pairs lower." for o, c in r["against_no30"].items()) + " RMSE:",
              *grid(r, "rmse", "no30"), "Early batches, MAE:", *memory(r, "no30"), "Every ensemble alone:", *by_ensemble(r, "_no30")]
    if fits:
        lines += ["### The training, " + ("artificial responses at the inputs of the simulator's rows" if m["development"] else "simulator rows only"), *training(fits),
                  "Known before the filters ran; no network was left out or chosen for it.", ""]
    lines += ["### Every condition for every ensemble alone (! = missed)", *appendix(r), "## What it rests on", ""]
    rests = {"ensembles": f"{some(E)}, each the five training seeds from its number on", first: some(seeds["streams"]), "split ids": some(sorted({k for v in seeds["splits"] for k in v})),
             "commit": m["commit"], "manifest": m["key"][:12], **rests, "versions": ", ".join(f"{k} {v}" for k, v in m["versions"].items()),
             "specifications": "; ".join(f"{k}, sha256 {v[:12]}" for k, v in m["specs"].items()), "data": ", ".join(f"{k} {v[:12]}" for k, v in m["data"].items())}
    return "\n".join([*lines, *(f"- {k}: {v}" for k, v in rests.items())]) + "\n"
