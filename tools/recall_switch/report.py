"""The report of v5.42 (docs/notes/v542_spec.md, binding): from the records of the jobs to report.json and report.md.  Not in the key of the runs: after a correction delete them and give the same command;
report.md names the files that changed since the launch."""
from __future__ import annotations

import math
from pathlib import Path

import numpy as np

from . import arms as A
from . import breakeven as B
from . import readings as X
from . import run_v542 as V
from . import streams as S

MIX, RESET, POOL, SW, HDP, RIVAL = *A.ARMS, A.SW, A.HDP, "BRPC"
FIELDS = dict(zip(X.KINDS, V.KEYS))
OLD_ARMS = ("mix learned", "mix rule")
num = lambda v, d=3: "-" if v is None or not math.isfinite(v) else f"{v:.{d}f}"
span = lambda g: f"{num(g['ratio'])} [{num(g['low'])}, {num(g['high'])}]"
said = lambda p: f"{span(p['ordinary'])}; {span(p['large'])} {p['word']}"
table = lambda head, rows: ["| " + " | ".join(map(str, r)) + " |" for r in (head, ["---"] * len(head), *rows)] + [""]
SHARE = {c: f"{v.returns}/{S.CHANGES}" + (", near returns" if v.near else "") for c, v in S.CELLS.items()}


def plain(x):
    if isinstance(x, dict):
        return {str(k) if not isinstance(k, tuple) else " | ".join(k): plain(v) for k, v in x.items()}
    if isinstance(x, (list, tuple)):
        return [plain(v) for v in x]
    x = x.item() if isinstance(x, np.generic) else x
    return None if isinstance(x, float) and not math.isfinite(x) else x


def compare(e: dict, a: str, b: str, s: str) -> dict:
    """a / b; e {kind of run: {arm: {score: {stream: RMSE}}}}"""
    g = {w: X.ratio([e[w][a][s][k] for k in e[w][a][s]], [e[w][b][s][k] for k in e[w][a][s]]) for w in X.KINDS}
    return dict(g, word=X.judged(g["ordinary"], g["large"]))


# ------------------------------------------------------------------------------------------------------------ part A and part C
def gather(out, m: dict) -> tuple:
    """({cell: dict(errors {kind: {arm: {score: {stream: RMSE}}}}, seconds {kind: {arm: [..]}}, acts {arm: [(stream's runs, segments)]}, split [rows of breakeven.py], setting)}, about)"""
    cells, digests, hours = {}, {}, 0.0
    choice = V.fixed(out, m, "setting")
    for name, u in V.jobs("test", m["plan"]).items():
        r = V.record(out, name, m)
        want = [*A.ARMS, SW, *([HDP] if choice["learned"].get(u.cell) else [])]
        if r["unit"] != list(u) or [list(r[k]) for k in V.KEYS] != [want, want] or any(len(v) != n for k, n in zip(V.KEYS, (A.REPETITIONS, A.MORE)) for v in r[k].values()) or (r["setting"], r["learned"]) != (choice["cells"][u.cell]["winner"], choice["learned"].get(u.cell)):
            V.fail(f"{name}: not the runs of this job")
        if r["choice"] != V.sha256(Path(out) / "setting.json"):
            V.fail(f"{name}: made with another choice")
        if digests.setdefault(r["digest"], u) != u:
            V.fail("two units are the same stream")
        hours += r["job_seconds"] / 3600
        q = cells.setdefault(u.cell, dict(errors={k: {} for k in FIELDS}, seconds={k: {} for k in FIELDS}, acts={}, split=[], setting=r["setting"], learned=r["learned"], moves=[]))
        for way, key in FIELDS.items():
            for arm, v in r[key].items():
                if not np.isfinite(np.array([w["theta"] for w in v], float)).all():
                    V.fail(f"{name}: an estimate of {arm} is not a number")
                e = V.errors([w["theta"] for w in v], r["truth"], r["segments"])
                for s in S.scores(u.cell):
                    q["errors"][way].setdefault(arm, {}).setdefault(s, {})[str(u.seed)] = e[s]
                q["seconds"][way].setdefault(arm, []).append(float(np.mean([w["seconds"] for w in v])))
                if way == "ordinary":
                    q["acts"].setdefault(arm, []).append((v, r["segments"]))
        q["split"] += [B.rows(x, z, r["truth"], r["segments"], u.seed) for x, z in zip(r["runs"][MIX], r["runs"][RESET])]
        q["moves"] += r["moves"]
    return cells, choice, dict(streams=len(digests), hours=hours)


def pairs(cells: dict) -> dict:
    want = ((MIX, SW), (MIX, RESET), (MIX, POOL), (SW, RESET), (SW, POOL))
    return {(c, s, a, b): compare(q["errors"], a, b, s) for c, q in cells.items() for a, b in (*want, *(((MIX, HDP), (SW, HDP)) if q["learned"] else ())) for s in S.scores(c)}


def rule(rows: dict) -> tuple:
    """(word, why), or None where a cell of the rule is not here."""
    top, none = ({f: rows.get((v[i], "ALL", MIX, b)) for f, v in X.FAMILIES.items()} for i, b in ((0, SW), (2, RESET)))
    learned = {f: rows[v[0], "ALL", MIX, HDP] for f, v in X.FAMILIES.items() if (v[0], "ALL", MIX, HDP) in rows}
    return X.verdict(top, none, learned) if all((*top.values(), *none.values())) else None


def of_cell(c: str, q: dict, rows: dict) -> list:
    scores, e = S.scores(c), q["errors"]
    mean = lambda w, a, s: num(float(np.mean(list(e[w][a][s].values()))))
    return [f"### {c}: family {S.CELLS[c].family}, {SHARE[c]} returns, {len(e['ordinary'][MIX]['ALL'])} streams, SW `{q['setting']}`" + (f", SW hdp `{q['learned']}`" if q["learned"] else ""), "",
            *table(["arm", *scores], [[f"`{a}`", *(f"{mean('ordinary', a, s)}; {mean('large', a, s)}" for s in scores)] for a in e["ordinary"]]),
            *table(["ratio", *scores], [[f"`{a}` / `{b}`", *(said(rows[c, s, a, b]) for s in scores)] for a, b in dict.fromkeys(k[2:] for k in rows if k[0] == c)])]


def of_acts(cells: dict) -> list:
    out = []
    for c, q in cells.items():
        for a, runs in q["acts"].items():
            ch, labels = [], []
            for v, seg in runs:
                true = np.zeros(sum(n for _, n, _ in seg), bool)
                true[[f for f, *_ in seg[1:]]] = True
                p = np.mean([w["change"] for w in v], 0)
                ch.append((p[true].mean() if true.any() else math.nan, p[1:][~true[1:]].mean()))
                labels.append((np.mean([w["labels"][-1] if a in (SW, HDP) else w["archive"] for w in v]), len({o for *_, o in seg})))
            sec = [float(np.mean(q["seconds"][w][a])) for w in FIELDS]
            out.append([c, f"`{a}`", *(num(float(v)) for v in np.nanmean(ch, 0)), *(num(float(v), 1) for v in np.mean(labels, 0)), f"{sec[0]:.0f}; {sec[1]:.0f}", "; ".join(num(float(np.mean(q["seconds"][w][a]) / np.mean(q["seconds"][w][MIX])), 2) for w in FIELDS)])
    return table(["cell", "arm", "P(change) at a true change", "elsewhere", "labels or stored regimes at the end", "true levels", "processor seconds, ordinary; large", "over those of `mix`"], out)


def of_choice(choice: dict) -> list:
    rows = []
    for c, t in choice["cells"].items():
        v = {k: x for k, x in t["means"].items() if x is not None}
        rows.append([c, f"`{t['winner']}`", *(num(v.get(k)) for k in A.SETTINGS)])
    return table(["cell", "chosen", *A.SETTINGS], rows)


def shares(cells: dict) -> dict:
    """Part C: {cell: quantities}, and for a family with all three cells the predicted and the observed saving at 4/14."""
    got = {c: B.quantities(B.joined(q["split"])) for c, q in cells.items()}
    pred = {}
    for f, (top, mid, none) in X.FAMILIES.items():
        if all(c in got for c in (top, mid, none)):
            p = B.predicted(got[top], got[none], got[mid]["share"])
            pred[f] = dict(predicted=p, observed=got[mid]["gain"], word=X.sign(p, got[mid]["gain"]))
    return dict(cells=got, predicted=pred)


def of_shares(got: dict) -> list:
    n = lambda v: num(v, 4)
    rows = [[c, n(q["C"]), n(q["G"]), n(q["d2_new"]), n(q["d2_back"]), num(q["w_new"], 2), num(q["w_back"], 2), *((n(q["d2"]), n(q["cross"]), num(q["d"] / 2), f"{num(q['low']['cross'])}, {num(q['low']['projection'])}; {num(q['high'])}", q["informative"]) if q["G"] is not None else ["-"] * 5)] for c, q in got["cells"].items()]
    lines = [f"Family {f}, saving in MSE at 4/14 predicted from G at 10/14 and C at 0: {n(p['predicted'])}; observed: {n(p['observed'])}: **{p['word']}**." for f, p in got["predicted"].items()]
    return ["Squared distances summed over the five coordinates, ordinary runs, batches after the first change.  C: extra MSE of `mix` on new regimes; G: MSE it saves on returns; w: posterior mass of particles born from a stored regime.  "
            "Exact: (C - G) / 2 = -d^2 + 2 cross.  The bound |G - C - 2 d^2| <= 4 d e tells the sign only if e < d / 2; e is not observed: two lower bounds (from the cross term, from a recalibration) and, after the semicolon, the only upper one.  "
            "YES and NO in the last column are descriptive: they compare estimates that have sampling errors, and no interval is given.  No break-even share is given.", "",
            *table(["cell", "C", "G", "d^2, new", "d^2, returns", "w, new", "w, returns", "d^2, balanced", "cross", "d / 2", "lower bounds of e; upper", "bound informative?"], rows), *(x for line in lines for x in (line, "")),
            "A sign that agrees at one share is one hit out of two possible ones, and the cells of a seed share their streams' first visits.", ""]


# ------------------------------------------------------------------------------------------------------------ part B
def wider(out, m: dict) -> dict:
    """Part B: {cell: dict(errors, pick, ends ..)}: v5.40's arms from its records, BRPC as chosen by it and as chosen now."""
    pick, old, cells = V.fixed(out, m, "pick"), Path(m["plan"]["old"]), {}
    for name, u in V.jobs("wide", m["plan"]).items():
        r, o = V.record(out, name, m), V.read_json(old / f"test_{u.name}.json")
        if r["digest"] != o["digest"] or r["pick"] != V.sha256(Path(out) / "pick.json") or list(r["rivals"]) != V.wanted(pick, u.cell):
            V.fail(f"{name}: not the runs of this job")
        q = cells.setdefault(u.cell, dict(errors={k: {} for k in FIELDS}, broke=[], reused=r["stored"], seconds=[]))
        put = lambda way, arm, s, v: q["errors"][way].setdefault(arm, {}).setdefault(s, {}).__setitem__(str(u.seed), v)
        for way, key, theirs in zip(X.KINDS, V.KEYS, ("rivals", "rivals_large")):
            for arm in OLD_ARMS:
                e = V.errors([w["theta"] for w in o[key][arm]], o["truth"], o["segments"])
                for s in V.S40.claimed(u.cell):
                    put(way, arm, s, e[s])
            for arm, src, choice in ((RIVAL, r, {s: t["winner"] for s, t in pick["cells"][u.cell].items()}), (f"{RIVAL} of v5.40", o, pick["before"][u.cell])):
                for s, w in choice.items():
                    c, kind = w.rsplit(", ", 1)
                    put(way, arm, s, V.V40.rival_errors(src[theirs][c], o["truth"], o["segments"])[kind][s])
                    if arm == RIVAL and any(v["broke"] for v in src[theirs][c]):
                        q["broke"].append(f"{u.name} {s} {way}")
        q["seconds"] += [w["seconds"] for v in r["rivals"].values() for w in v]
    rows = {(c, s, a, b): compare(q["errors"], a, b, s) for c, q in cells.items() for s in V.S40.claimed(c) for a, b in (*((a, b) for a in OLD_ARMS for b in (RIVAL, f"{RIVAL} of v5.40")), (RIVAL, f"{RIVAL} of v5.40"))}
    return dict(cells=cells, rows=rows, pick=pick)


def of_wider(w: dict) -> list:
    rows, picks, before = [], [], f"{RIVAL} of v5.40"
    for c, q in w["cells"].items():
        for s in V.S40.claimed(c):
            t, end = w["pick"]["cells"][c][s], w["pick"]["ends"][c][s]
            picks.append([c, s, f"{w['pick']['before'][c][s]}", f"{t['winner']} ({num(t['means'][t['winner']])}; v5.40's {num(t['means'].get(w['pick']['before'][c][s]))})", "inside" if not end else "NOT INSIDE: " + "; ".join(end), w["pick"]["tried"][c]])
            rows.append([c, s, *(x for a in OLD_ARMS for x in (span(w["rows"][c, s, a, before]["ordinary"]), said(w["rows"][c, s, a, RIVAL]), X.robust(w["rows"][c, s, a, RIVAL], w["rows"][c, s, a, before]) + "; the choice is not inside the list" * bool(end))), said(w["rows"][c, s, RIVAL, before])])
    broke = [b for q in w["cells"].values() for b in q["broke"]]
    return [*table(["cell of v5.40", "score", "`mix learned` / BRPC then", "with the wider list", "v5.40's word", "`mix rule` / BRPC then", "with the wider list", "v5.40's word", "BRPC now / then"], rows),
            *table(["cell", "score", "v5.40's choice", "choice now (geometric mean RMSE on the 12 choice streams, two repetitions)", "inside the list?", "configurations tried"], picks), f"Numerical breakdowns of the chosen ones on test streams, theta held at its last valid value: {'; '.join(broke) or 'none'}.", ""]


# ------------------------------------------------------------------------------------------------------------ text
def text(m: dict, cells: dict, choice: dict, about: dict, rows: dict, got: dict, wide: dict, word, edited: dict) -> str:
    places = {f"{c} {s}": v for (c, s, a, b), v in rows.items() if (a, b) == (MIX, SW)}
    grid = {k[2:] for k in rows}
    order = [v for v in ((MIX, SW), (MIX, HDP), (MIX, RESET), (MIX, POOL), (SW, RESET), (SW, POOL), (SW, HDP)) if v in grid]
    harm = X.harm(places)
    out = [f"**{word[0] if word else 'NO VERDICT: not every cell of the rule is here'}**" + (f"  {word[1]}" if word else ""), "", f"# {V.VERSION}: our filter against an ordinary recurrent switching model", "",
           f"{'DEVELOPMENT, no result.  ' if m['development'] else ''}Specification: {V.SPEC}.  Commit {m['commit'][:12]}, key {m['key'][:12]}.  {about['streams']} test streams, {about['hours']:.1f} processor hours for them.  Synthetic streams, theta alone.", ""]
    if edited:
        out += ["Changed since the launch (none of them makes a record): " + ", ".join(edited) + ".", ""]
    out += ["## Part A: `mix learned` against the switching filter SW", "", *table(["ALL, ordinary; large runs", *cells], [[f"`{a}` / `{b}`", *(said(rows[c, "ALL", a, b]) if (c, "ALL", a, b) in rows else "-" for c in cells)] for a, b in order]),
            f"All scores and cells, single unadjusted intervals: {harm[0]}.  {harm[1]}", "",
            "The rule is about ALL at 10/14 with exact returns in both families, by ordinary and large runs, and about the cost where nothing returns; everything else is nominal.  Exact returns favour SW, which measures a level with all rows of all its visits, and so does a "
            "theta that never moves inside a regime: our filter also allows it to drift.  A10n has near returns, where SW's assumption is wrong; it does not enter the rule.  SW's setting was chosen per cell on other streams, our filter's is one for all cells.  "
            "`SW hdp`, where it is there: the better infinite-HMM setting, because the chosen one is not of that kind; our claim needs both, SW's own win is judged on the chosen one.  Processor times are approximately matched, see the ratios below.", ""]
    for c, q in cells.items():
        out += of_cell(c, q, rows)
    out += ["RMSE of theta in box units (0 to 3), ratios with 95 % intervals: ordinary runs; large runs.  RET: first two batches of returns; LATE: their other eight; FIRST: first two of new regimes, without the opening one; ALL: all batches.", "",
            "In family A SW's cloud of a label can lose a basin of theta, also the right one; on whole development streams three times the Metropolis steps lowered SW's RMSE on ALL by about 1 %.  This is a weakness of the computation, not of the model, and makes SW look slightly worse than it is.", "", "### What the filters did, no word", "", *of_acts(cells), "### SW's settings, geometric mean RMSE on ALL on the choice streams", "", *of_choice(choice),
            "## Part B: BRPC with a wider list, a check of robustness on streams that had been seen", "", "v5.40's test streams, its stored runs of our filter, its choice streams for the wider list.  Not a new test: the streams, our filter's errors and BRPC's old ones were known before.", "", *of_wider(wide),
            "## Part C: what returns save and new regimes cost, no claim", "", *of_shares(got),
            "## What may not be said", "", "Not that SW is the best switching model, nor that its result holds for near returns of another size, drift, other numbers of rows or parameters, or real plants.  Not that two methods are equal where neither is BETTER.  Nothing about the forecast of the response.  "
            "No break-even share from part C.", ""]
    return "\n".join(out)


def make(out, m: dict, edited: dict) -> dict:
    cells, choice, about = gather(Path(out), m)
    rows, got, wide = pairs(cells), shares(cells), wider(Path(out), m)
    word = rule(rows)
    keep = {c: {k: q[k] for k in ("errors", "seconds", "setting", "learned", "moves")} for c, q in cells.items()}
    return dict(plain(dict(verdict=word, comparisons=rows, cells=keep, settings=choice["cells"], learned=choice["learned"], shares=got, wide=dict(comparisons=wide["rows"], errors={c: q["errors"] for c, q in wide["cells"].items()}, pick=wide["pick"]["cells"], ends=wide["pick"]["ends"]), whole=about, edited=edited)),
                markdown=text(m, cells, choice, about, rows, got, wide, word, edited))
