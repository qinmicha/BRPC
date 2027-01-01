"""The report of v5.49 (docs/notes/v549_spec.md, binding): from the records of the jobs to report.json and report.md.  Not in the key of the runs: after a correction delete them and give the same command; report.md names the
files that changed since the launch."""
from __future__ import annotations

import math
from pathlib import Path

import numpy as np

from tools.recall_direct.report import num, plain, table
from tools.recall_switch.switch import MOST

from . import arms as A
from . import readings as X
from . import run_v549 as V
from . import streams as S

PARTS = ("ALL", *X.AGE)
TOLD = (("change-point + T", "change-point"), ("told + T", "told"), ("told", A.PLAIN), ("told + T", A.LEARNED))
PAIRS = ((A.LEARNED, A.PLAIN), (A.HALF, A.PLAIN), (A.LEARNED, A.HALF))


def mean(v) -> float:
    v = [x for x in v if math.isfinite(x)]
    return float(np.mean(v)) if v else math.nan


def errors(runs, truth, segments) -> dict:
    """{part: RMSE over the runs, batches and coordinates}; the parts but ALL are the batches of the regimes with so many before them; nan if the stream was cut before."""
    e = np.mean([(np.array(w["theta"]) - np.array(truth)) ** 2 for w in runs], axis=(0, 2))
    which = np.concatenate([np.full(n, i) for i, (_, n, _) in enumerate(segments)])
    of = lambda m: math.sqrt(e[m].mean()) if m.any() else math.nan
    return dict(ALL=of(which >= 0), **{k: of(np.isin(which, list(r))) for k, r in X.AGE.items()})


def spread(theta, segments) -> float:
    """The sd of the products of a stream, mean over the coordinates."""
    return float(np.std([theta[a] for a, *_ in segments], axis=0, ddof=1).mean()) if len(segments) > 1 else math.nan


def gather(out, m: dict) -> tuple:
    """({cell: dict(errors {part: {arm: {stream: RMSE}}}, physical the same on ALL, and lists)}, processor hours)"""
    cells, seen, hours, lists = {}, set(), 0.0, ("evidence", "labels", "kept", "share", "seconds", "most", "full", "missed")
    for name, u in V.jobs("test", m["plan"]).items():
        r = V.record(out, name, m)
        if r["unit"] != list(u) or tuple(r["runs"]) != A.arms(u.cell) or any(len(v) != A.REPETITIONS for v in r["runs"].values()):
            V.fail(f"{name}: not the runs of this job")
        if r["digest"] in seen:
            V.fail(f"{name}: two units are the same stream")
        seen.add(r["digest"])
        hours += r["job_seconds"] / 3600
        q = cells.setdefault(u.cell, dict(errors={p: {} for p in PARTS}, physical={}, spread=[], drawn=[], moved=[], edge=[], told=[], **{k: {} for k in lists}))
        firsts = [a for a, *_ in r["segments"]]
        t, p = np.array(r["truth"])[firsts], np.array(r["physical"])[firsts]
        q["spread"].append(spread(r["truth"], r["segments"]))
        q["drawn"].append(spread(r["physical"], r["segments"]))
        q["moved"].append(float(np.sqrt(((t - p) ** 2).mean())))
        q["edge"].append(float(((t < 0.01) | (t > S.BOX - 0.01)).any(1).mean()))
        q["told"].append(float(np.mean(r["told"])))
        for arm, runs in r["runs"].items():
            e = errors(runs, r["truth"], r["segments"])
            if not math.isfinite(e["ALL"]):
                V.fail(f"{name}: an error of {arm} is not a number")
            for k in PARTS:
                q["errors"][k].setdefault(arm, {})[str(u.seed)] = e[k]
            q["physical"].setdefault(arm, {})[str(u.seed)] = errors(runs, r["physical"], r["segments"])["ALL"]
            for k in ("evidence", "kept", "seconds"):
                q[k].setdefault(arm, []).append(mean(w[k] for w in runs))
            q["missed"].setdefault(arm, []).extend(mean(1.0 - w["change"][a] for a in firsts[1:]) for w in runs)
            for k in ("most", "full", "share"):
                q[k].setdefault(arm, []).extend(w[k] for w in runs)
            q["labels"].setdefault(arm, []).extend(A.merged(w, r["segments"]) for w in runs)
    return cells, hours


def logs(cells: dict, part: str, a: str, b: str, what: str = "errors") -> dict:
    """{cell: {stream: log(a / b)}} where every number is there"""
    get = lambda q: q["errors"][part] if what == "errors" else q["physical"]
    return {c: {s: math.log(v / get(q)[b][s]) for s, v in get(q)[a].items()} for c, q in cells.items() if a in get(q) and b in get(q) and all(map(math.isfinite, get(q)[a].values()))}


def compared(cells: dict, part: str, a: str, b: str, what: str = "errors") -> tuple:
    """({cell: ratio}, {rho or "between": pooled})"""
    e = logs(cells, part, a, b, what)
    return {c: X.ratio(np.exp([*v.values()]), np.ones(len(v))) for c, v in e.items()}, X.means(e)


def said(g: dict) -> str:
    return f"{num(g['ratio'])} [{num(g['low'])}, {num(g['high'])}] {X.word(g)}"


def text(m: dict, cells: dict, hours: float, edited: dict) -> str:
    got = {(p, a, b): compared(cells, p, a, b) for p in PARTS for a, b in PAIRS}
    one, two = got["ALL", A.LEARNED, A.PLAIN]
    nan, families, e = X.NAN, X.FAMILIES, logs(cells, "ALL", A.LEARNED, A.PLAIN)
    hump = X.contrasts(e)
    more = {p: logs(cells, "ALL", *p) for p in (*TOLD, (A.LEARNED, A.PLAIN))}
    near = {p: (X.means(v), {c: X.ratio(np.exp([*w.values()]), np.ones(len(w))) for c, w in v.items()}) for p, v in more.items()}
    less = lambda p, r: X.pooled({c: {s: v - more[p][c][s] for s, v in more[A.LEARNED, A.PLAIN][c].items()} for c in X.at(r) if c in more[p]}, X.at(r))
    synthetic = lambda r: X.pooled(e, tuple(c for c in X.at(r) if S.CELLS[c].family != "D"))
    out = [f"**{X.claims(one, two)[1]}**", "", f"**{X.kill(one, two)}**", "", f"**{X.shape(two, hump)[1]}**", "", f"**{X.harm({(c, b): g for b in (A.PLAIN, A.HALF) for c, g in got['ALL', A.LEARNED, b][0].items()})}**", "", f"# {V.VERSION}: where the gain of the population births ends", "",
           f"{'DEVELOPMENT, no result.  ' if m['development'] else ''}Specification: {V.SPEC}.  Commit {m['commit'][:12]}, key {m['key'][:12]}.  {hours:.1f} processor hours of test jobs.  Every product alone is uniform on the box (D: the physical product, not its projection); rho is how alike the products of a stream are.  `CRP`: births from the uniform law; `+ T`: from the "
           "population law too, with a learned share, or `half` the births.  Families 3 and 5: the additive simulator with that many parameters; D: the queue.  Ratios below 1 favour the first arm.", ""]
    if edited:
        out += ["Changed since the launch (none of them makes a record): " + ", ".join(edited) + ".", ""]
    label = lambda q, a, k: num(mean(v[k] for v in q["labels"][a]), 2)
    row = lambda p, a, b: [said(got[p, a, b][1].get(r, nan)) for r in X.RHO]
    head = [f"rho {r:g}" for r in X.RHO]
    out += ["## The map: RMSE of theta on ALL, mean over the three families", "", "The middle values of rho describe; no claim rests on them, nor on `half`.", "",
            *table(["compared", *head, f"rho {X.ALIKE:g} over rho {X.APART:g}"], [[f"`{a}` / `{b}`", *row("ALL", a, b), said(got["ALL", a, b][1]["between"])] for a, b in PAIRS]),
            "### The additive simulator and the queue apart", "", f"`{A.LEARNED}` / `{A.PLAIN}`.  In 3 and 5 theta itself has the uniform law that the plain filter assumes; in D its projection does not.", "",
            *table(["families", *head], [["3 and 5", *(said(synthetic(r)) for r in X.RHO)], ["D", *(said(one.get(S.name("D", r), nan)) for r in X.RHO)]]),
            "### Shape: the gain at one rho over the gain at another", "", f"`{A.LEARNED}` / `{A.PLAIN}`, paired by stream; below 1: the gain at the first is larger.", "",
            *table(["compared", "mean", *families], [[f"rho {a:g} over rho {b:g}", *(X.show(v[k]) for k in ("mean", *families))] for (a, b), v in hump.items()]),
            "### By family", "", *table(["family", "compared", *head], [[f, f"`{a}` / `{b}`", *(said(got["ALL", a, b][0].get(S.name(f, r), nan)) for r in X.RHO)] for f in families for a, b in PAIRS]),
            "### By the number of regimes before", "", "The errors in the batches of regimes with so many before them.  No claim.", "", *table(["regimes before", "compared", *head], [[p, f"`{a}` / `{b}`", *row(p, a, b)] for p in X.AGE for a, b in PAIRS]),
            "### Mean RMSE", "", *table(["cell", "streams", *(f"`{a}`, {p}" for p in PARTS for a in A.ARMS)], [[c, len(q["spread"]), *(num(mean(q["errors"][p][a].values())) for p in PARTS for a in A.ARMS)] for c, q in cells.items()]),
            "## What the streams are", "", "Spread: sd of the products of a stream, mean over the coordinates: of theta, and of what the law drew (the same but for D).  Moved: RMS distance of theta from what was drawn.  Edge: share of products with a coordinate of theta within 0.01 of the box's side.  Told: the residual variance about f at theta.", "",
            *table(["cell", "spread of theta", "spread drawn", "moved", "edge", "told"], [[c, *(num(mean(q[k])) for k in ("spread", "drawn", "moved", "edge", "told"))] for c, q in cells.items()]),
            "## Labels and the share, no claim", "", "`merged`: new products whose most frequent label, in the heaviest history at the end, was that of an earlier one.  There are 15 products.  Share: the chance that the next new label comes from T, at the end.", "",
            *table(["cell", *(f"`{a}`, {k}" for k in ("merged", "labels") for a in A.ARMS), "learned share"], [[c, *(label(q, a, k) for k in ("merged", "labels") for a in A.ARMS), num(mean(v[-1] for v in q["share"][A.LEARNED]), 2)] for c, q in cells.items()]),
            "## Missed changes", "", "The chance that the filter gives to NO change, after the first batch of a new regime has been seen, mean over the 14 true changes and the runs; beside it the merged share.  A change that the CRP makes back to its own label counts as a change here; its odds "
            "against no change are at most those of the hazard.  `told` knows the changes.", "", *table(["cell", *(f"`{a}`, {k}" for k in ("no change", "merged") for a in (*A.ARMS, *list(A.CONTROLS)[:2]))], [[c, *(num(mean(q["missed"][a]), 2) if a in q["missed"] else "-" for a in (*A.ARMS, *list(A.CONTROLS)[:2])), *(label(q, a, "merged") if a in q["labels"] else "-" for a in (*A.ARMS, *list(A.CONTROLS)[:2]))] for c, q in cells.items()]),
            "## Controls at two rho, no claim", "", "`CRP` can learn from an earlier product by merging with it or by missing the change.  `change-point` can only miss changes; `told` is given the true changes and opens a new label at each, so that only the law T carries anything over (and the variance, as in all arms).", "",
            *table(["compared", *(f"rho {r:g}{w}" for r in A.WHERE for w in (", mean", *(f", {f}" for f in families)))], [[f"`{a}` / `{b}`", *(said(g) for r in A.WHERE for g in (near[a, b][0].get(r, nan), *(near[a, b][1].get(S.name(f, r), nan) for f in families)))] for a, b in ((A.LEARNED, A.PLAIN), *TOLD)]),
            "The gain from T with the CRP's transitions over the gain from T in a control, paired by stream; above 1: T gains less with the CRP.", "",
            *table(["control", *(f"rho {r:g}" for r in A.WHERE)], [[f"`{b}`", *(X.show(less((a, b), r)) for r in A.WHERE)] for a, b in TOLD[:2]]),
            f"The gain at rho {A.WHERE[0]:g} over the gain at rho {A.WHERE[1]:g}, paired by stream.", "", *table(["transitions", "mean", *families], [[f"`{b}`", *(X.show(X.contrasts(more[a, b], (A.WHERE,))[A.WHERE][k]) for k in ("mean", *families))] for a, b in ((A.LEARNED, A.PLAIN), *TOLD[:2])]),
            *table(["cell, mean RMSE", *(f"`{a}`" for a in (*A.ARMS, *A.CONTROLS))], [[c, *(num(mean(q["errors"]["ALL"][a].values())) for a in (*A.ARMS, *A.CONTROLS))] for c, q in cells.items() if "told" in q["errors"]["ALL"]]),
            "## The queue against the physical products, no claim", "", *table(["cell", *(f"`{a}`" for a in A.ARMS), f"`{A.LEARNED}` / `{A.PLAIN}`"], [[c, *(num(mean(cells[c]["physical"][a].values())) for a in A.ARMS), said(compared(cells, "ALL", A.LEARNED, A.PLAIN, "physical")[0][c])] for c in cells if S.CELLS[c].family == "D"]),
            "## Evidence, budget", "", f"Log density of the stream above `{A.PLAIN}`, in nats; effective histories; processor seconds of a run; the most labels of any history, of {MOST} at most, and the batches, over all runs, before which histories at that cap weighed 1 % or more.", "",
            *table(["cell", *(f"`{a}`, {k}" for k in ("evidence", "histories", "seconds", "most labels", "batches at the cap") for a in A.ARMS)],
                   [[c, *(num(mean(np.subtract(q["evidence"][a], q["evidence"][A.PLAIN])), 1) for a in A.ARMS), *(num(mean(q[k][a]), 0) for k in ("kept", "seconds") for a in A.ARMS), *(str(max(q["most"][a])) for a in A.ARMS), *(str(sum(v >= 0.01 for r in q["full"][a] for v in r)) for a in A.ARMS)] for c, q in cells.items()]),
            "## What may not be said", "", "That a single product's law matters here: it is the same in every cell.  That rho is known in a plant.  That T is the right law: the products are not Student's t, and near a side of the box they lie closer together than T can learn.  Anything of products that return: none does.  "
            "That dimension alone makes the difference between families 3 and 5: the additive simulator with more parameters is another problem.  Two of the three families are one simulator.  That something is absent because it is not shown.  Where the gain has its optimum, or why: the controls describe.", ""]
    return "\n".join(out)


def make(out, m: dict, edited: dict) -> dict:
    cells, hours = gather(Path(out), m)
    got = {f"{p} | {a} | {b}": compared(cells, p, a, b) for p in PARTS for a, b in (*PAIRS, *TOLD)}
    hump = X.contrasts(logs(cells, "ALL", A.LEARNED, A.PLAIN))
    one, two = got[f"ALL | {A.LEARNED} | {A.PLAIN}"]
    return dict(plain(dict(claims=list(X.claims(one, two)), shape=list(X.shape(two, hump)), contrasts={f"{a:g} over {b:g}": v for (a, b), v in hump.items()}, comparisons={k: v[0] for k, v in got.items()}, means={k: {str(r): g for r, g in v[1].items()} for k, v in got.items()}, cells=cells, hours=hours, edited=edited)), markdown=text(m, cells, hours, edited))
