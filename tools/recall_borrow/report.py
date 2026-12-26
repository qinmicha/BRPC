"""The report of v5.29 (docs/notes/v529_spec.md, binding): from the records of the jobs to report.json and report.md.  Not in the key of the runs: after a correction delete both and give the same command;
report.md names the files that changed since the launch."""
from __future__ import annotations

from pathlib import Path

import numpy as np

from tools.recall_static.report import num, plain, table

from . import arms as A
from . import choice
from . import readings as X
from . import run_v529 as V

GRIDS = ("memory grid", "static grid")
THETA_OF = {**dict.fromkeys(("recall", "own", "simulator", "shifted", "told"), "memory"), "static own": "static"}         # whose estimate of theta an arm has
UP_TO = {"R4": 12, "R20": 6}                             # batches of the longest regime
ci = lambda g, d=3: f"{num(g['mean'], d)} [{num(g['low'], d)}, {num(g['high'], d)}]"
span = lambda g: f"{ci(g)}, SD {num(g['sd'])}, median {num(g['median'])}, range {num(g['smallest'])} to {num(g['largest'])}, {g['below']} of {g['n']} below 1"
apart = lambda g: f"{ci(g)} min, SD {num(g['sd'])}, median {num(g['median'])}, {g['n'] - g['positive']} of {g['n']} not positive"


def gather(out, m: dict) -> tuple:
    """(tables {(kind, emulator): {run: {arm or "method cell": score}}}, facts).  Every record is checked against its stream's digest.  The choice is made again from the same records and has to be the one in
    selection.json; every winner job has to carry that file's digest and its configurations."""
    plan, tables, same, facts = m["plan"], {}, V.paired(out, m, ("ours", "rivals", "winner")), dict(seconds={}, known={}, purity={}, stores={}, kernels={})
    kernels = {e: V.record(out, f"kernel_{V.tag(e)}", m) for e in plan["emulators"]}
    facts["kernels"], facts["fits"] = {e: [k["l"], k["rho"]] for e, k in kernels.items()}, {e: k["starts"][k["chosen"]] for e, k in kernels.items()}
    if not all(f["converged"] for f in facts["fits"].values()):
        V.fail("a fit of the kernel did not converge")

    def add(u, e, arm, score):
        t = tables.setdefault((u.arm, e), {}).setdefault(u.name, {})
        if arm in t:
            V.fail(f"{u.name}, {e}, {arm}: two records")
        t[arm] = score

    def spent(u, e, what, s):
        facts["seconds"].setdefault((u.arm, "A" if e == "A" else "E", what), []).append(s)

    for name, (u, _, (e,)) in V.jobs("ours", plan).items():
        r = V.record(out, name, m)
        if (r["emulator"], r["kernel"]) != (e, facts["kernels"][e]):
            V.fail(f"{name}: another emulator or kernel")
        for arm in A.FORECASTS:
            add(u, e, arm, V.scored(dict(forecast=r["forecasts"][arm], theta=r["theta"][THETA_OF[arm]]), r, r["rows"]))
        for law in GRIDS:
            add(u, e, law, {**dict.fromkeys(choice.KEYS), "theta": choice.error(r["theta"][law], r["truth"])})
        cell, at = V.cell_of(u, e), np.concatenate([np.arange(1, s["len"] + 1) for s in r["segments"]])
        back = np.concatenate([[bool(s["revisit"])] * s["len"] for s in r["segments"]])
        for k in ("birth", "right", "wrong", "new"):
            facts["known"].setdefault((cell, k), []).append([[float(np.mean(np.array(r["known"][k])[(at == n) & (back == b)])) if ((at == n) & (back == b)).any() else np.nan for n in range(1, UP_TO[u.arm] + 1)] for b in (True, False)])
        facts["purity"].setdefault(cell, []).extend(r["known"]["purity"])
        facts["stores"].setdefault(cell, []).append((len(r["segments"]), len(r["known"]["purity"])))
        for what, s in r["seconds"].items():
            spent(u, e, what, s)
    facts["selection"], facts["redraws"], digest = V.frozen(out, m), V.distinct(out, m), V.sha256(Path(out) / "selection.json")
    for part in ("rivals", "winner"):
        for name, (u, method, es) in V.jobs(part, plan).items():
            r = V.record(out, name, m)
            want = {(method, e, c) for e in es for c in A.cells(method)} if part == "rivals" else {(w.split(" ", 1)[0], es[0], w.split(" ", 1)[1]) for w in V.winners(facts["selection"][V.cell_of(u, es[0])])}
            if {(v["method"], v["emulator"], v["cell"]) for v in r["runs"]} != want or (part == "winner" and r["selection"] != digest):
                V.fail(f"{name}: not the runs of this job")
            for v in r["runs"]:
                add(u, v["emulator"], f"{v['method']} {v['cell']}", V.scored(v, r, same[u.name]["rows"]))
                spent(u, v["emulator"], v["method"], v["seconds"])
    return tables, facts


def readings(tables: dict, plan: dict, selection: dict) -> dict:
    """{"R4 A", ..: the readings, with the merged table}; where the controls fail no word stands."""
    out = {}
    for c, (kind, es) in V.cells(plan).items():
        mine = {e: tables[kind, e] for e in es}
        t = X.mean_of(list(mine.values()))
        v = dict(table=t, c=X.controls(t), h=X.history(t), **X.against(kind, mine, [u.name for u in V.halves(plan, kind)[0]], {r: g["winner"] for r, g in selection[c].items()}))
        v = v if v["c"]["agree"] else X.withheld(v)
        out[c] = dict(v, answer=X.answer(v) if c == X.ANSWER else None)
    return out


SCOPE = ["Nobody but the reference `told` was given a change point, a level or a label. The streams are new orders and groupings of the same 1,200 plant rows of mode 1, seen in many studies, and the form of the method was",
         "chosen on such redraws: an interval is over redraws, not over new plant data, and nothing here is a confirmation on new data. Every level that comes back is exactly the old one, with the same error of the",
         "emulator, which suits a memory. Rival Y is the configuration of the paper's published code with the lowest RMSE of the response from the second batch on, rival T the one with the lowest RMSE of theta, each",
         "chosen on the first streams of a kind and frozen. `recall` / rival Y contains our filter, kernel and noise rule; only `recall` / `own` is what the borrowed discrepancy gives. Batches of four rows (R4) are",
         "outside the design the paper's code was published for. Second batch on: n >= 2, n counted in the true regime. The forecast of `recall` is modular: it averages theta and the returning store separately and is not",
         "the exact Bayesian predictive mean. Length and noise of the discrepancy come from mode 0, whose rows have the same 1,200 input vectors as mode 1 at other theta (no input-theta pair is in both); these two numbers",
         "are all that comes from it, and the paper's code has nothing of the kind."]


def left(whole: float, behind: float, shares: tuple) -> str:
    """What is left on the whole stream of the difference from the second batch on (ratios ours / rival); the reason only where N1 has more than half of the squared error in both methods (shares)."""
    if whole >= 1:
        said = "no lead is left on the whole stream" if behind < 1 else "there is no lead on either"
    elif behind >= 1:
        said = "the lead is on the whole stream alone"
    else:
        said = "less than half of the difference is left" if 1 - whole < 0.5 * (1 - behind) else "the whole stream shows at least half of the difference too"
    because = whole > behind and min(shares) > 0.5 and "at least half" not in said
    return said + ", because one batch per regime outweighs the others. " * because + ". " * (not because)


def outcome(c: str, v: dict) -> list:
    """The ratios side by side: from the second batch on, on the whole stream, as mean of the batch RMSEs; then where the squared error is."""
    y, h, mean, unused, b = v["y"], v["h"], v["means"], not v["c"]["agree"], v["batch"]
    who, n, k, free = y["rival"], y["all"]["n"], y["later"]["n"], "- (no choice in it)"
    L = [f"### {c}: {v['answer']}" if c == X.ANSWER else f"### {c}: beside the study's answer, readings only", ""]
    L += table(["RMSE of the response one batch ahead", f"all {n} streams", f"the later {k} alone", "result"],
               [[f"ours / best BRPC ({who}), second batch on", ci(y["all"]), ci(y["later"]), y["verdict"]],
                ["borrowing / own, second batch on", ci(h["ratios"]["PRED"]), free, h["pred"]],
                [f"ours / BRPC ({who}, chosen on the score from the second batch on), WHOLE STREAM", ci(v["whole"]), ci(v["whole_later"]), "no win is claimed on it"],
                ["borrowing / own, WHOLE STREAM", ci(h["ratios"]["ALL"]), free, "no win is claimed on it"],
                [f"ours / BRPC (the same), MEAN OF THE BATCH RMSEs, every forecast batch", ci(b["rival"]), ci(b["rival later"]), "secondary, no limit"],
                ["borrowing / own, MEAN OF THE BATCH RMSEs, every forecast batch", ci(b["own"]), ci(b["own later"]), "secondary, no limit"]])
    if not unused:
        behind, whole = y["all"]["mean"], v["whole"]["mean"]
        L += [f"Ours / BRPC is {num(whole)} on the whole stream and {num(behind)} from the second batch on: " + left(whole, behind, (mean["recall"]["share"], mean[who]["share"]))
              + f"The first batch after a change carries {100 * mean['recall']['share']:.1f} % of the squared error of `recall` over the whole stream, {100 * mean['own']['share']:.1f} % of that of `own` and "
              f"{100 * mean[who]['share']:.1f} % of the rival's (mean over the streams). Its RMSE is {num(mean['recall']['N1'] / 1000, 1)} thousand for `recall` and {num(mean[who]['N1'] / 1000, 1)} for the rival (ratio {ci(v['one'])}), against "
              f"{num(mean['recall']['PRED'] / 1000, 1)} and {num(mean[who]['PRED'] / 1000, 1)} from the second batch on. Both forecast that batch as if the regime went on: neither method anticipates a change"
              + (", although these streams change every 12 batches." if c.startswith("R4") else "."), ""]
    return L


def text(m: dict, r: dict, facts: dict, edited: dict) -> str:
    order = [c for k in ("R4", "R20") for c in (f"{k} E", f"{k} A") if c in r]
    L = [f"# {V.VERSION}: borrowing the discrepancy when nobody is given a change point" + " (DEVELOPMENT, old redraws: no evidence)" * m["development"], "",
         f"Commit of the launch {m['commit'][:12]}, key {m['key'][:12]}. Ratios are paired per stream; E: RMSE averaged over the ensembles first. Intervals: 95 %, Student's t over the streams.",
         "Changed since the launch, not in the key: " + (", ".join(edited) or "nothing") + "." + (f" v5.28's reading R at the launch: {', '.join(f'{c} ' + ('agrees' if a else 'DIFFERS') for c, a in m['waits']['agree'].items())}." if m["waits"] else ""), "", *SCOPE, "",
         "## Outcome (R4 under E alone is the study's answer)", ""]
    for c in order:
        L += outcome(c, r[c])
    L += ["The limits for \"clearly\" (0.85 and 0.90 against BRPC, 0.80 for the history at returns) are v5.25's and are looser than the effect seen in development: passing them does not say that the development effect was reached.", "", "## Readings", ""]
    rows = []
    for c in order:
        v = r[c]
        y, t, h, n = v["y"], v["t"], v["h"], v["y"]["all"]["n"]
        side = f"; ensembles below 1: {y['side']} of {len(y['each'])}" if len(y["each"]) > 1 else ""
        rows += [[f"Y, {c}", y["verdict"], f"rival {y['rival']}"],
                 [f"Y, {c}, all {n}", y["all_word"], f"descriptive, the {v['first']} of the choice are among them, which favours the rival: {span(y['all'])}{side}"],
                 [f"Y, {c}, later {y['later']['n']} alone", y["later_word"], f"independent of the choice: {span(y['later'])}"],
                 [f"B, {c}, returns", h["revisits"], span(h["ratios"]["REV"])], [f"B, {c}, second batch on", h["pred"], span(h["ratios"]["PRED"])], [f"F, {c}, first visits", h["firsts"], span(h["ratios"]["FIRST"])],
                 [f"T, {c}", t["verdict"], f"rival {t['rival']}: {num(t['theirs'])} min, ours {num(t['ours'])}"],
                 [f"T, {c}, all {n}", t["all_word"], f"descriptive, as Y: loss {apart(t['all'])}"], [f"T, {c}, later {t['later']['n']} alone", t["later_word"], f"loss {apart(t['later'])}"],
                 [f"beside T: {c}", "no word", f"loss of theta against rival Y ({y['rival']}): {apart(t['against_y'])}"],
                 [f"C, {c}", "PASSED" if v["c"]["agree"] else "FAILED", f"`shifted` / `own` at returns {num(v['c']['shifted'], 2)}; particles minus grid, theta: " + ", ".join(f"{a} {d:+.4f}" for a, d in v["c"]["difference"].items()) + " min"]]
    L += table(["reading", "result", "numbers"], rows)
    for c in order:
        y, t = r[c]["y"], r[c]["t"]
        if y["all_word"] in X.LEAD and y["later_word"] != "BETTER":
            L += [f"{c}: the lead over the paper's code holds on all streams, which is descriptive, and not on the later ones: it may not be written without saying so.", ""]
        if t["later_word"] == "LOSS" != t["all_word"]:
            L += [f"{c}: THE LATER {t['later']['n']} STREAMS ALONE SHOW A LOSS IN THETA, {num(t['later']['mean'])} min; on all streams the word is {t['all_word']}.", ""]
        if t["all_word"] == X.NO_LOSS != t["later_word"]:
            L += [f"{c}: \"no loss in theta\" holds on all streams, which is descriptive, and not on the later ones: it may not be written without saying so.", ""]
        if len(y["each"]) > 1:
            L += [f"{c}: ours / rival Y from the second batch on per ensemble: " + "; ".join(f"{e} {num(g['mean'])}" for e, g in y["each"].items()) + ".", ""]
    L += ["A lead under A alone, however clear, is no evidence for E.", "", "## The two rivals, chosen on the first streams of each kind", ""]
    for c in order:
        g = facts["selection"][c]
        L += table([f"{c}: configuration", "RMSE of the response, second batch on, thousands", "RMSE of theta, min"],
                   [[a + "".join(f" ({q})" for q in choice.BY if g[q]["winner"] == a), num(v / 1000, 2), num(g["T"]["means"][a])] for a, v in sorted(g["Y"]["means"].items(), key=lambda q: q[1])])
    for c in order:
        t, on = r[c]["table"], {}
        first = [s for s in t if s in facts["selection"][c]["Y"]["streams"]]
        everywhere = [a for a in t[first[0]] if all(a in x for x in t.values())]
        on[f"{c}: means over all {len(t)} streams"] = (t, everywhere)
        if len(first) < len(t):
            on[f"{c}: means over the first {len(first)}, where every configuration ran"] = (X.part(t, first), list(t[first[0]]))
        for head, (some, arms) in on.items():
            cell = lambda a, k: "-" if some[first[0]][a][k] is None else (lambda v: f"{100 * v:.1f} %" if k == "share" else num(v) if k == "theta" else num(v / 1000, 2))(float(X.column(some, a, k).mean()))
            L += [f"## {head}", "", "Response in thousands of NetRevenue, theta in minutes; share: of the first batch after a change in the squared error of the whole stream. `told` reads the truth and is no arm.", ""]
            L += table(["arm", *choice.KEYS], [[a, *(cell(a, k) for k in choice.KEYS)] for a in arms])
        y = r[c]["y"]["rival"]
        L += table(["stream", "recall / Y, second batch on", "recall / own, returns", "recall / own, first visits", "recall / Y, whole stream"],
                   [[s, num(x["recall"]["PRED"] / x[y]["PRED"]), num(x["recall"]["REV"] / x["own"]["REV"]), num(x["recall"]["FIRST"] / x["own"]["FIRST"]), num(x["recall"]["ALL"] / x[y]["ALL"])] for s, x in t.items()])
        L += [f"What the filter knew ({c}), mean over the streams by the number of the batch in its true regime; stores with rows of one level only: {sum(p == 1 for p in facts['purity'][c])} of {len(facts['purity'][c])}, "
              f"mean purity {num(float(np.mean(facts['purity'][c])))}; stored per stream {num(float(np.mean([s for _, s in facts['stores'][c]])), 1)} for {num(float(np.mean([s for s, _ in facts['stores'][c]])), 1)} regimes." if facts["purity"][c] else f"{c}: nothing was stored.", ""]
        with np.errstate(all="ignore"):
            means = {k: np.array(facts["known"][c, k]).mean(0) for k in ("birth", "right", "wrong", "new")}
        L += table(["batch of the regime", *range(1, UP_TO[c.split()[0]] + 1)],
                   [[f"{where}, {what}", *(num(v, 2) for v in means[k][i])] for i, where in enumerate(("returns", "first visits"))
                    for k, what in (("birth", "mass born at the true boundary"), ("right", "mass on a store of the true level"), ("wrong", "on another store"), ("new", "on \"new\""))])
        h = r[c]["h"]
        L += [f"Beside the readings ({c}): `recall` / `static own`, second batch on, {ci(h['static'])}; `told` / `own` at returns {ci(h['told'])}.", ""]
    L += ["## Checks and cost", "", f"Redraws that differ from each other" + " and from those of v5.22 and v5.28" * (not m["development"]) + f": {facts['redraws']}. The choice of the rivals, made again from its records, is the one the runs were made with.", ""]
    L += table(["emulator", "l", "rho", "optimizer", "largest gradient"], [[e, num(l, 4), num(rho, 5), facts["fits"][e]["words"], f"{facts['fits'][e]['gradient']:.1e}"] for e, (l, rho) in facts["kernels"].items()])
    L += table(["kind", "emulator", "what", "seconds per run"], [[*k, num(float(np.mean(v)), 1)] for k, v in sorted(facts["seconds"].items())])
    return "\n".join(L)


def make(out, m: dict, edited: dict) -> dict:
    tables, facts = gather(Path(out), m)
    r = readings(tables, m["plan"], facts["selection"])
    return dict(plain(dict(readings=r, tables={f"{k} {e}": v for (k, e), v in tables.items()}, edited=edited, waits=m["waits"], kernels=facts["kernels"], fits=facts["fits"], redraws=facts["redraws"],
                           selection={c: {q: v["winner"] for q, v in g.items()} for c, g in facts["selection"].items()})), markdown=text(m, r, facts, edited))
