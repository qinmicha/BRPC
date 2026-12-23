"""report.md of v5.20: the verdict first, then every reading with its value, limit and yes or no, then what has no role.  Text from the numbers of
scores.py; nothing with a role is computed here."""
from __future__ import annotations

import math
from typing import Dict, List, Sequence

from tools.recall_explore.common import f4, sg, table, yn

from . import networks as N
from . import scores as SC
from . import streams as S

ARMS = ("A", "B", "C", "D", "E")
WHO = {"A": "the file in use", "B": "A with v5.7's correction, cross-fitted by level", "C": "the ordinary refits, each an emulator of its own",
       "D": "the mean prediction of C's networks", "E": "the networks on nine features, mean"}
CELLS = [(p, law) for p in S.STREAMS for law in SC.LAWS] + [(S.MODE0, "flat")]
cell = lambda p, law: "mode 0" if p == S.MODE0 else f"{p} {law}"
some = lambda v: ", ".join(map(str, v)) or "none"
num = lambda c, v: f"{v:.0f}" if "networks" in c["what"] else sg(v) if "-" in c["what"].split(",")[-1] else f4(v)


def verdict(main: dict, networks: int, development: bool) -> str:
    """The first sentence of the report, and what the specification says it means."""
    if main["passed"]:
        word = (f"PASS: all four readings hold for C, the {networks} ordinary refits, against A, the file in use ({main['asked']} conditions)",
                "The theta error on these rows came largely from one badly fitted file, and the same filter works better with an ordinary fit. "
                "Exploratory: the rows have been used many times, and the variation between training seeds is no independent physical replication. It "
                "proves no agreement between simulator and plant.")
    else:
        k = [f"{r} ({SC.READINGS[r]})" for r in main["failed"]]
        word = (f"FAIL: reading{'s' * (len(k) > 1)} {' and '.join(k) if len(k) < 3 else ', '.join(k)} of four {'do' if len(k) > 1 else 'does'} not hold for "
                f"C, the {networks} ordinary refits, against A, the file in use ({main['missed']} of {main['asked']} conditions missed)",
                "The joint claim is not established, also if only one or two conditions are missed narrowly: a miss is not put down to chance, and it does not "
                "show that the emulator is irrelevant. " + ("Reading 1 holds: exploratory evidence that replacing the file improves the point estimates on these "
                "rows. " if main["met"]["1"] else "") + "No rescue arm, no retuning.")
    if development:
        return f"**DEVELOPMENT RUN ON ARTIFICIAL RESPONSES, nothing about the plant or the refits.** On these numbers: {word[0]}."
    return f"**{word[0]}.** {word[1]} v5.12 is not changed by either outcome."


def misses(main: dict) -> str:
    """Every missed condition with its excess over the limit (consultation 43)."""
    rows = [f"{c['setting']}, {c['what']}: {c['value']:.8g}, limit {c['op']} {c['limit']:.5g}, excess {abs(c['value'] - c['limit']):.4g}" for c in main["conditions"] if not c["met"]]
    return "Missed: " + ("; ".join(rows).replace("nan", "-") or "none") + "."


def readings(r: dict) -> List[str]:
    main, sp = r["main"], r["spread"]
    rows = [[k, SC.READINGS[k], str(sum(c["reading"] == k for c in main["conditions"])), str(sum(c["reading"] == k and not c["met"] for c in main["conditions"])),
             yn(main["met"][k]), f"{sum(x['met'][k] for x in sp['alone'].values())} of {len(sp['alone'])}",
             f"{sum(x['met'][k] for x in sp['left_out'].values())} of {len(sp['left_out'])}", yn(r["no30"]["met"][k])] for k in SC.READINGS]
    return table(["reading", "", "conditions", "missed", "holds", "holds for single networks (no role)", "holds with one training seed left out (no role)",
                  "holds without 30 min (no role)"], rows)


def conditions(r: dict) -> List[str]:
    rows = []
    for c, e, x in zip(r["main"]["conditions"], r["spread"]["each"], r["no30"]["conditions"]):
        rows.append([c["reading"], c["setting"], c["what"], num(c, c["value"]), f"{c['op']} {num(c, c['limit'])}", yn(c["met"]), f4(e["sd"]), num(c, e["low"]),
                     num(c, e["high"]), str(e["met"]), num(c, x["value"])])
    return table(["reading", "setting", "what", "value", "limit", "holds", "sd over C's networks", "smallest", "largest", "networks that meet it alone",
                  "value without 30 min"], rows)


def by_network(r: dict) -> List[str]:
    rows = []
    for s, x in r["spread"]["alone"].items():
        ratio = {(c["setting"], c["what"]): c["value"] for c in x["conditions"]}
        rows.append([str(s), *(f"{ratio[cell(*k), 'RMSE, C / A']:.3f}" for k in CELLS), yn(r["better"][s]["average"]), f"{r['better'][s]['separately']} of 8",
                     *(f"{yn(x['met'][k])} ({sum(c['reading'] == k and not c['met'] for c in x['conditions'])})" for k in SC.READINGS), yn(x["passed"])])
    return table(["training seed", *(f"RMSE / A's, {cell(*k)}" for k in CELLS), "lower than A averaged over the eight", "lower separately in",
                  *(f"reading {k} (missed)" for k in SC.READINGS), "all four"], rows)


def left_out(r: dict) -> List[str]:
    key = lambda c: (c["setting"], "networks" if "networks" in c["what"] else c["what"])
    full = {key(c): c["met"] for c in r["main"]["conditions"]}
    rows = []
    for s, x in r["spread"]["left_out"].items():
        turned = [f"{c['setting']}: {c['what']} ({num(c, c['value'])})" for c in x["conditions"] if full[key(c)] != c["met"]]
        rows.append([str(s), "PASS" if x["passed"] else "FAIL", some(x["failed"]), str(x["missed"]), "; ".join(turned) or "-"])
    return table(["left out", "verdict", "readings that fail", "conditions missed", "conditions that turn"], rows)


def grid(r: dict, what: str, fmt, scope: str = "all", arms: Sequence[str] = ARMS, over: bool = False) -> List[str]:
    v = r["values"][scope]
    rows = [[cell(*k), *(fmt(v[a][k[0]][k[1]][what]) for a in arms), *([f"{v[a][k[0]][k[1]][what] / v['A'][k[0]][k[1]][what]:.3f}".replace("nan", "-")
                                                                      for a in arms[1:]] if over else [])] for k in CELLS]
    return table(["", *arms, *([f"{a} / A" for a in arms[1:]] if over else [])], rows)


def levels(r: dict, what: str, fmt) -> List[str]:
    v = r["values"]["all"]
    rows = [[f"{p} {law}", a, *(fmt(v[a][p][law][f"{what} {L}"]) for L in S.LEVELS)] for p in S.STREAMS for law in SC.LAWS for a in ARMS
            if a != "B" or p in S.CORRECTED]
    return table(["", "emulator", *(f"{L} min" for L in S.LEVELS)], rows)


def intervals(r: dict) -> List[str]:
    v, keys = r["values"]["all"], ("coverage", "coverage early", "coverage late", "width", "score", "score all", "pit", "pit low", "pit high")
    rows = [[cell(p, law), a, *(f4(v[a][p][law][k]) for k in keys)] for p, law in CELLS for a in ARMS if a != "B" or p in S.CORRECTED]
    return table(["", "emulator", "coverage", "early (n <= 3)", "late", "width, min", "interval score", "interval score, all levels", "mean PIT", "PIT < 0.1",
                  "PIT > 0.9"], rows)


def memory(r: dict, scope: str) -> List[str]:
    v, rows = r["values"][scope], []
    for p in S.STREAMS:
        for a in ARMS:
            if a == "B" and p not in S.CORRECTED:
                continue
            f, b = v[a][p]["flat"], v[a][p]["veto"]
            rows.append([p, a, f4(f["first"]), f4(b["first"]), f"{b['first'] / f['first']:.3f}", sg(b["first"] - f["first"]), f4(f["rev"]), f4(b["rev"]),
                         sg(f["rev"] - b["rev"])])
    return table(["", "emulator", "first visits, flat", "veto", "veto / flat", "excess (veto - flat)", "revisits, flat", "veto", "gain (flat - veto)"], rows)


def simulator(r: dict) -> List[str]:
    keys, rows = ("8-14", "15-30", "17-30"), []
    for who, d, t in r["simulator"]:
        rows.append([who, *(sg(d["residual"][k]) for k in keys), *(f4(d["rmse"][k]) for k in keys), f4(d["rmse_box"]), *(f"{x:.2f}" for x in d["moved"].values()),
                     *((str(t["epochs"]), str(t["best_epoch"]), f4(math.sqrt(t["validation_mse"]))) if t else ("-",) * 3)])
    return table(["network", *(f"mean residual, theta {k}" for k in keys), *(f"RMSE, theta {k}" for k in keys), "RMSE, physical box",
                  *(f"RMS displacement {a}-{b}, min" for a, b in N.MOVED), "epochs", "best epoch", "RMSE of the 160 validation rows"], rows)


def appendix(r: dict) -> List[str]:
    alone = r["spread"]["alone"]
    rows = [[c["reading"], c["setting"], c["what"], *(num(c, x["conditions"][i]["value"]) + " !" * (not x["conditions"][i]["met"]) for x in alone.values())]
            for i, c in enumerate(r["main"]["conditions"])]
    return table(["reading", "setting", "what", *map(str, alone)], rows)


def report(r: dict, m: dict, freeze: Dict[str, str]) -> str:
    """r: main, spread, no30, better, values, simulator (run_v520.report_job); m: the manifest; freeze: what the freeze record is named by."""
    seeds, sp = m["seeds"], r["spread"]
    n30 = r["no30_spread"]
    lines = ["# v5.20 ordinary refits in place of the one weight file" + " (artificial responses)" * m["development"], "",
             verdict(r["main"], len(seeds["refits"]), m["development"]), "",
             "Emulators: " + "; ".join(f"{a} {WHO[a]}" for a in ARMS) + ". C is primary, the others but A have no role. Errors in minutes, posterior mean minus "
             f"truth. Averages: splits, then stream seeds, then C's {len(seeds['refits'])} training seeds; ratios and differences last.", "",
             "## The four readings, C against A", *readings(r),
             "Every condition (all are required). The last five columns have no role: the condition for each network alone, and with every batch at 30 min left "
             "out.", *conditions(r), misses(r["main"]), "",
             "## Without a role from here on", "", "### Every training seed alone", *by_network(r),
             "Averaged over the eight stream-rule combinations " + f"{sum(x['average'] for x in r['better'].values())} networks have a lower RMSE than A; "
             f"{sum(x['separately'] == 8 for x in r['better'].values())} have a lower one in each of the eight separately. All values are at the end.",
             "", "### The verdict with every training seed left out", "",
             f"{sum(x['passed'] for x in sp['left_out'].values())} of {len(sp['left_out'])} pass. Lower RMSE than A is asked of "
             f"{SC.needed(max(len(seeds['refits']) - 1, 1))} of the {len(seeds['refits']) - 1} networks left.", *left_out(r),
             "### RMSE", *grid(r, "rmse", f4, over=True), "B is not defined for P20, whose stream holds v5.7's calibration rows, nor for mode 0.", "",
             "### Mean signed error by level", *levels(r, "bias", sg), "### RMSE by level", *levels(r, "rmse", f4),
             "### Intervals and PIT at 5-25 min", *intervals(r), "A calibrated law has mean PIT 0.5 and a share of 0.1 on each side.", "",
             "### Coverage by level", *levels(r, "coverage", f4), "At 30 min, the end of the box, the central interval cannot hold the truth.", "",
             "### Early batches (n <= 3): first visits without the stream's first segment, and revisits; MAE", *memory(r, "all"),
             "### Without 30 min", "", f"The readings would be {'met' if r['no30']['passed'] else 'missed: ' + some(r['no30']['failed'])}; "
             f"{sum(x['passed'] for x in n30['alone'].values())} of {len(n30['alone'])} networks alone would meet them, and "
             f"{sum(x['passed'] for x in n30['left_out'].values())} of {len(n30['left_out'])} verdicts with one network left out would be a pass. RMSE:",
             *grid(r, "rmse", f4, "no30", over=True), "Early batches, MAE:", *memory(r, "no30"),
             "### The networks on the 1,600 simulator rows they were trained on", *simulator(r),
             "Residual = standardised response minus prediction at the row's own theta. Displacement: v5.19's whole-level measure, root mean square over the "
             "levels. Known before the filters ran; no network was left out or chosen for it.", "",
             "### Every condition for every training seed alone (! = missed)", *appendix(r), "## What it rests on", ""]
    lines += [f"- {k}: {v}" for k, v in {
        "training seeds": f"C {some(seeds['refits'])}; E {some(seeds['nine'])}", "stream seeds": some(seeds["streams"]), "split ids": some(
            sorted({k for v in seeds["splits"] for k in v})), "commit": m["commit"], "manifest": m["key"][:12], "freeze record": ", ".join(
                f"{k} {v}" for k, v in freeze.items()), "versions": ", ".join(f"{k} {v}" for k, v in m["versions"].items()),
        "specification": f"{m['spec']['file']}, sha256 {m['spec']['sha256'][:12]}", "data": ", ".join(f"{k} {v[:12]}" for k, v in m["data"].items()),
        "responses": "artificial (A's curve + 0.10 e)" if m["development"] else "the plant's"}.items()]
    return "\n".join(lines) + "\n"
