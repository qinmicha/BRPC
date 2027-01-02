"""The report of v5.53: report.json, and report.md for a reader (docs/notes/v553_spec.md, Readings).  Nothing is chosen here.  The criterion is v5.52's for a static class, read by its own function."""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np

from tools.recall_matched import readings as R52

from . import arms as A
from . import fail
from . import scores as C
from . import streams as S

CONSTANT = "a constant"                                   # no method: theta is always the mean truth of the train stream
VERDICT, BESIDE = ("jumps", "square"), ("walk",)          # the static class; the scene without a reading
PAIRS = ((A.MAIN, A.POP), (A.MAIN, A.BRPC), (A.POP, A.BRPC), (A.MAIN, A.PLAIN), *((A.MAIN, a) for a in ("Flat", "Flat, delta", "Pooled", "Oracle")), ("Flat", A.FORGETS), (A.FORGETS, A.POP), ("Flat", A.POP), (A.MAIN, CONSTANT), (A.POP, CONSTANT))
GROUPS = dict(static=VERDICT, jumps=("jumps",), square=("square",), walk=BESIDE)


def constant(cell: str) -> float:
    """The mean truth of a train stream's segments."""
    st = S.built(cell, [S.data.train(n) for n in S.SCENES[S.CELLS[cell][0]].train], S.TRIAL[0])
    return float(np.mean([st.theta[a:a + n].mean() for a, n, _ in st.info["segments"]]))


def checked(files: dict, choices: dict) -> tuple:
    """(the records, {walk cell without a report: why}), files {(cell, seed): path}, or a refusal: each is there and is its own, has the frozen configuration of BRPC, every reading, arm and batch, finite numbers, and the same segments as the other draws and
    the other cell of its scene.  The walks decide nothing, so a walk cell with such a record is left out whole and named; any other cell stops the report."""
    out, form, gone = [], {}, {}
    for (c, seed), f in files.items():
        beside = S.CELLS[c][0] in BESIDE
        if not Path(f).is_file():
            gone.setdefault(c, f"{Path(f).name} is missing") if beside else fail(f"no report: {Path(f).name} is missing")
            continue
        r = json.loads(Path(f).read_text())
        T, seg = len(r["truth"]), [tuple(s) for s in r["segments"]]
        whole = lambda v, n: len(v) == n and np.isfinite(np.asarray(v, float)).all()
        good = (r["cell"], r["seed"]) == (c, seed) and r["pick"] == choices[c] and {*r["runs"]} == {*r["family"]} == {*A.READINGS} and whole(r["truth"], T) and len(r["kinds"]) == len(seg) and min(n for _, n, _ in seg) > C.HEAD
        good = good and [a for a, *_ in seg] + [T] == [0] + [a + n for a, n, _ in seg]
        good = good and all({*q} == {*A.ARMS} and all(whole(v["theta"], T) and ("se" in v) == (a != A.BRPC) and whole(v.get("se", [0.0] * (T - 1)), T - 1) for a, v in q.items()) for q in r["runs"].values())
        if not good or form.setdefault(S.CELLS[c][0], (seg, r["kinds"])) != (seg, r["kinds"]) or form.setdefault(c, r["truth"]) != r["truth"]:
            why = f"{Path(f).name} is not complete, not finite, or not in line with the others"
            gone.setdefault(c, why) if beside else fail(f"no report: {why}")
            continue
        out.append(r)
    return [r for r in out if r["cell"] not in gone], gone


def table(records) -> dict:
    """err {reading: {cell: {arm: {place: [draws][segments]}}}}; forecast {reading: {cell: {arm: [EARLY, ALL]}}}; changes {reading: {cell: {who: [met, true, restarts]}}}; wrong {reading: {cell: {batch: [weight on another regime, searches with a match, searches, batches]}}}; broke {reading: {cell: [runs of BRPC that broke down, runs]}}"""
    err, fc, starts, wrong, always, broke = {}, {}, {}, {}, {}, {}
    for r in records:
        c, kinds, seg = r["cell"], r["kinds"], r["segments"]
        always.setdefault(c, constant(c))
        for reading, runs in r["runs"].items():
            n = broke.setdefault(reading, {}).setdefault(c, [0, 0])
            n[:] = [n[0] + bool(runs[A.BRPC]["broke"]), n[1] + 1]
            for arm, v in {**runs, CONSTANT: dict(theta=[always[c]] * len(r["truth"]))}.items():
                mine = err.setdefault(reading, {}).setdefault(c, {}).setdefault(arm, {p: [] for p in C.PLACES})
                for p, q in C.by_segment(C.errors(v["theta"], r["truth"]), kinds, seg).items():
                    mine[p].append(q)
                if "se" in v:
                    fc.setdefault(reading, {}).setdefault(c, {}).setdefault(arm, []).append((v["se"], kinds, seg))
            for who, at in (("the entrance family", r["family"][reading]["restarts"]), (A.POP, runs[A.POP]["change"]), (A.BRPC, runs[A.BRPC]["restarts"])):
                at = [t for t, p in enumerate(at) if p > 0.5 and t] if who == A.POP else at
                n = starts.setdefault(reading, {}).setdefault(c, {}).setdefault(who, [0, 0, 0])
                n[:] = [x + y for x, y in zip(n, C.met(at, seg))]
            for k, q in r["family"][reading]["early"].items():
                n = wrong.setdefault(reading, {}).setdefault(c, {}).setdefault(k, [0.0, 0, 0, 0])
                n[:] = [n[0] + q["wrong"][1], n[1] + q["wrong"][0], n[2] + q["searches"], n[3] + q["batches"]]
    return dict(err=err, forecast={g: {c: {a: [C.forecast(v, True), C.forecast(v, False)] for a, v in q.items()} for c, q in h.items()} for g, h in fc.items()}, changes=starts, wrong=wrong, broke=broke)


def compared(err: dict, a: str, b: str, place: str, cells) -> dict:
    return C.ratio([(np.mean(err[c][a][place], 0), np.mean(err[c][b][place], 0), S.CELLS[c][0]) for c in cells])


def make(out: Path, units, choices: dict) -> dict:
    """units: every (cell, seed) of the run.  choices {cell: {reading: BRPC's configuration}}, the frozen ones."""
    records, gone = checked({(c, s): out / f"test_{c}_{s}.json" for c, s in units}, choices)
    t = table(records)
    cells = [c for c in S.CELLS if c in t["err"][A.DETECTED]]
    groups = {**{k: [c for c in cells if S.CELLS[c][0] in v] for k, v in GROUPS.items()}, **{c: [c] for c in cells}}
    rep = dict(study="v5.53", absolute={g: {c: {a: {p: C.mean(v) for p, v in q.items()} for a, q in e[c].items()} for c in cells} for g, e in t["err"].items()}, forecast=t["forecast"], changes=t["changes"], wrong=t["wrong"], broke=t["broke"], gone=gone, left_out={k: v for r in records for k, v in r.get("left_out", {}).items()}, draws={c: len({s for d, s in units if d == c}) for c in cells},
               ratios={g: {k: {f"{a} / {b}": {p: compared(e, a, b, p, v) for p in ("EARLY", "ALL")} for a, b in PAIRS} for k, v in groups.items() if v} for g, e in t["err"].items()})
    if "static" in rep["ratios"][A.DETECTED]:
        rep["verdict"] = R52.static(rep["ratios"][A.DETECTED]["static"][f"{A.MAIN} / {A.POP}"]["EARLY"])
    (out / "report.md").write_text(text(rep, cells))
    return rep


def text(rep: dict, cells) -> str:
    row, num = lambda v: "| " + " | ".join(map(str, v)) + " |", lambda x: f"{x:.4f}" if np.isfinite(x) else "-"
    table_ = lambda head, rows: [row(head), row(["---"] * len(head)), *map(row, rows), ""]
    main, out = f"{A.MAIN} / {A.POP}", ["# v5.53: real wind tunnel data, one parameter", ""]
    if "verdict" in rep:
        g = rep["ratios"][A.DETECTED]["static"]
        parts = {k: rep["ratios"][A.DETECTED][k] for k in ("static", *VERDICT) if k in rep["ratios"][A.DETECTED]}
        n = lambda q: " + ".join(f"{v} {k}" for k, v in q[main]["EARLY"]["segments"].items())
        sides = [g[f"{A.MAIN} / {b}"]["EARLY"] for b in (A.BRPC, A.PLAIN)]
        better = "no interval" if not all(np.isfinite(v["high"]) for v in sides) else "yes" if all(v["high"] < 1 for v in sides) else "not shown"
        out += [f"Changes detected, first two batches of a return.  {main}, static class: **{rep['verdict']}** (limit {R52.LOSS:g}).", "",
                *table_(["", "returns", main, *(head := [f"{A.MAIN} / {A.BRPC}", f"{A.MAIN} / {A.PLAIN}", f"{A.POP} / {A.BRPC}", f"{A.MAIN} / Flat"])],
                        [["**static class, decides**" if k == "static" else f"{k} alone, decides nothing", n(q), *(C.show(q[p]["EARLY"]) for p in (main, *head))] for k, q in parts.items()]),
                f"{A.MAIN} better than BRPC: **{better}**.  This is said only if the whole interval of the static class is below 1 against both, the tuned {A.BRPC} and {A.PLAIN}.", "",
                "The word is about these recordings of one device and about the whole method, detector included.  It is no evidence for another tunnel, and it does not say that borrowing is the reason.  Half of the class's weight is the jumps, one physical run.", "",
                f"Where the ratio comes from: {main} = (what history brings Entrance) {A.MAIN} / Flat {C.show(g[f'{A.MAIN} / Flat']['EARLY'])} x (detector and estimator without a history) Flat / {A.FORGETS} {C.show(g[f'Flat / {A.FORGETS}']['EARLY'])} x (the inverse of what history brings POP) {A.FORGETS} / {A.POP} {C.show(g[f'{A.FORGETS} / {A.POP}']['EARLY'])}.", ""]
    out += ["The walks have no reading, as said before the freeze: their theta moves less than any method can see, and a constant beats them all on train.  The dynamic criterion cannot be tested on this device.", "",
            "Errors are mean absolute errors of r; the hatch moves it by about 0.14.  Ratios below 1 are in favour of the first name.  Intervals are over segments of these recordings; [-]: too few segments for one.", "",
            f"With changes given, {A.POP} knows of a change before it forecasts the batch and {A.MAIN} restarts after it, so their forecasts are not on one footing; and {A.BRPC}, which starts afresh at every true change, may still restart between two.", "",
            "Numerical breakdowns of BRPC, theta held at its last valid value and scored: " + ("; ".join(f"{c}, {g}: {b} of {n} runs" for g, q in rep["broke"].items() for c, (b, n) in q.items() if b) or "none") + ".", ""]
    early = lambda c: {a: v["EARLY"] for a, v in rep["absolute"][A.DETECTED][c].items()}
    worse = {c: [a for a in A.ARMS if early(c)[a] >= early(c)[CONSTANT]] for c in cells if S.CELLS[c][0] in VERDICT}
    out += ["A constant, the mean truth on train, has no more error (changes detected, first two batches of a return) than: " + "; ".join(c + ": " + (", ".join(f"`{k}`" for k in v) or "no arm") for c, v in worse.items()) + ".  Where that is so, a ratio between "
            "two arms says which one errs less and not that it has found theta; where it is so for every arm, the cell shows no estimation at all.  The cell stays in the class either way.", ""]
    out += [f"Left out, {k}: {v}." for k, v in {**rep["gone"], **rep["left_out"]}.items()] + [""] * bool(rep["gone"] or rep["left_out"])
    for g in A.READINGS:
        q = rep["ratios"][g]
        out += [f"## Changes {g}", "", "First two batches of a return:", "", *table_(["ratio", *q], [[k, *(C.show(q[c][k]["EARLY"]) for c in q)] for k in q[cells[0]]]), f"Every batch.  {A.BRPC} was tuned for the first two batches of a return and not for these, so {A.PLAIN}, which is not tuned, stands beside it:", "", *table_(["ratio", *q], [[k, *(C.show(q[c][k]["ALL"]) for c in q)] for k in list(q[cells[0]])[:4]])]
        for c in cells:
            a = rep["absolute"][g][c]
            out += [f"### {c}, {g}", "", *table_(["arm", *C.PLACES, "forecast of a return's first two batches, Pa", "of every batch, Pa"],
                                              [[k, *(num(a[k][p]) for p in C.PLACES), *(f"{x:.2f}" for x in rep["forecast"][g][c].get(k, []))] + ["-"] * (0 if k in rep["forecast"][g][c] else 2) for k in (*A.ARMS, CONSTANT)])]
            if g == A.DETECTED:
                out += ["True changes met within two batches / restarts for every true change: " + "; ".join(f"{k} {m / n:.2f} / {r / n:.2f}" for k, (m, n, r) in rep["changes"][g][c].items()) + ".", ""]
            if S.CELLS[c][0] in VERDICT:
                out += ["Weight of Entrance on the other hatch position: " + "; ".join(f"batch {k} of a return {w / max(m, 1):.2f} (it searched in {s / n:.2f} of them)" for k, (w, m, s, n) in rep["wrong"][g][c].items()) + ".", ""]
    return "\n".join(out)
