"""The report of v5.28 (docs/notes/v528_spec.md, binding): from the records of the jobs to report.json and report.md.  Not in the key of the runs: after a correction delete both and
give the same command; report.md names the files that changed since the launch."""
from __future__ import annotations

import math
from pathlib import Path

import numpy as np

from . import arms as A
from . import readings as X
from . import run_v528 as V
from . import streams as S

num = lambda v, d=3: "-" if v is None or not math.isfinite(v) else f"{v:.{d}f}"
span = lambda g: f"{num(g['mean'])} [{num(g['low'])}, {num(g['high'])}], median {num(g['median'])}, {g['positive']} of {g['n']} positive, SD {num(g['sd'])}"
OURS = (*A.ARMS, *(f"{a} grid" for a in A.ARMS))


def plain(x):
    """As JSON's own; a number that is none becomes null."""
    if isinstance(x, dict):
        return {str(k): plain(v) for k, v in x.items()}
    if isinstance(x, (list, tuple)):
        return [plain(v) for v in x]
    x = x.item() if isinstance(x, np.generic) else x
    return None if isinstance(x, float) and not math.isfinite(x) else x


def table(head, rows) -> list:
    return ["| " + " | ".join(map(str, r)) + " |" for r in (head, ["---"] * len(head), *rows)] + [""]


def gather(out, m: dict) -> tuple:
    """(tables {(kind, emulator): {run: {arm or "method cell": score}}}, facts).  Every record is checked against its stream's digest; the rivals of PAPER and MODE0 are v5.22's.
    The choice of the rival is made again from the same records and has to be the one in selection.json; every winner job has to carry that file's digest and its winner."""
    plan, tables, seen, facts = m["plan"], {}, {}, dict(seconds={}, same=0, estimates={}, stores=[], missing=[], redraws=0, selection={})

    def add(kind, e, run, r, law, theta):
        t = tables.setdefault((kind, e), {}).setdefault(run, {})
        if law in t:
            V.fail(f"{run}, {e}, {law}: two records")
        t[law] = X.score(theta, r["truth"], r["segments"])

    for name, (u, _, (e,)) in V.jobs("ours", plan).items():
        if V.optional(name) and not V.ended(out, name):
            facts["missing"].append(name)
            continue
        r = V.record(out, name, m)
        if (r["emulator"], r["unit"], seen.setdefault(u.name, r["digest"])) != (e, list(u), r["digest"]):
            V.fail(f"{name}: another stream or emulator")
        for law, theta in r["laws"].items():
            add(u.arm, e, u.name, r, law, theta)
        for a in A.OURS:
            d = np.array(r["laws"][a]) - np.array(r["laws"][f"{a} grid"])
            facts["estimates"].setdefault((u.arm, "A" if e == "A" else "E", a), []).append(float(np.sqrt((d ** 2).mean())))
        facts["stores"].append((u.arm, len(r["segments"]), len(r["filters"]["memory"]["stored"]), len(r["filters"]["memory"]["clouds"])))
        facts["same"] += r["same_as_v522"]
        for a, s in r["seconds"].items():
            facts["seconds"].setdefault((u.arm, "A" if e == "A" else "E", a), []).append(s)
        if u.arm in S.KNOWN:
            for f in sorted((V.ROOT / V.V522).glob(f"*_{u.name}_*.json")):
                old = V.read_json(f)
                for v in old["runs"]:
                    if v["emulator"] == e and v["method"] in plan["methods"]:
                        if old["digest"] != r["digest"]:
                            V.fail(f"{f.name}: another stream")
                        add(u.arm, e, u.name, r, f"{v['method']} {v['cell']}", v["theta"])
    if V.jobs("selection", plan):
        facts["selection"], facts["redraws"], digest = V.frozen(out, m), V.distinct(out, m), V.sha256(out / "selection.json")
    for part in ("rivals", "winner"):
        for name, (u, method, es) in V.jobs(part, plan).items():
            r = V.record(out, name, m)
            if part == "rivals":
                want = {(method, e, c) for e in es for c in A.cells(method)}
            else:
                a, c = facts["selection"]["A" if es == ["A"] else "E"]["winner"].split(" ", 1)
                want = {(a, es[0], c)}
            if r["digest"] != seen[u.name] or {(v["method"], v["emulator"], v["cell"]) for v in r["runs"]} != want or (part == "winner" and r["selection"] != digest):
                V.fail(f"{name}: not the runs of this job")
            for v in r["runs"]:
                add(u.arm, v["emulator"], u.name, r, f"{v['method']} {v['cell']}", v["theta"])
                facts["seconds"].setdefault((u.arm, "A" if v["emulator"] == "A" else "E", v["method"]), []).append(v["seconds"])
    return tables, facts


def readings(tables: dict, plan: dict, selection: dict) -> dict:
    """({(kind, "A" or "E"): the readings the design has there}, with the merged tables; the cells that are incomplete).  A cell is read only with every planned run under every planned emulator.
    MODE0 has R alone and a loss without a word; where R fails no word stands."""
    out, incomplete = {}, []
    for kind in S.KINDS:
        for group in ("A", "E"):
            runs, names = {u.name for u in V.units(plan) if u.arm == kind}, [e for e in plan["emulators"] if (e == "A") == (group == "A")]
            if not runs or not names:
                continue
            mine = {e: tables.get((kind, e), {}) for e in names}
            if any({*t} != runs for t in mine.values()):                                 # MODE0 with a job missing
                incomplete.append((kind, group))
                continue
            t = X.mean_of(list(mine.values()))
            v = dict(table=t, r=X.reading_r(t))
            if kind == "R4":
                if group in selection:
                    v["p"] = X.reading_p(mine, [u.name for u in V.halves(plan)[0]], selection[group]["winner"])
                v["m"] = X.reading_m(t)
            elif kind == "MODE0":
                v["loss"] = X.gain(t, "memory", "free")
            else:
                v["n"] = X.reading_n(t)
            out[kind, group] = v if v["r"]["agree"] else X.withheld(v)
    return out, incomplete


SCOPE = ["What a gain in reading P means: conditional on these historical rows, on the frozen emulators and on this way of replaying the rows, the filter has a lower mean RMSE of theta than the chosen",
         "configuration of the paper's published code, on groupings of rows and orders of regimes that no study had used, with no change point given. The streams suit it: theta is constant inside a",
         "regime and a level that comes back is exactly the old one. The paper's code runs with its published detector settings, apart from the prior, the noise and C-E's warm-up named in a",
         "configuration; batches of four rows (R4) are outside the design it was published for. R4 and P20 are redraws of the same 1,200 plant rows of mode 1, PAPER is these rows in their order,",
         "MODE0 is mode 0's own rows, no redraw of the 1,200. E was chosen after looking at the 1,200 rows, and the idea came from three R4 redraws of them. An interval is over redraws, not over new",
         "plant data: nothing here is a confirmation on new data. A positive interval of a mean does not say that every stream gains: see the median and the counts.",
         "Only P is about the paper's code. M compares `memory` with `static`, the same filter without memory; N compares it with `free`, v5.22's filter, and R the particles with the grid."]


def p_rows(g: str, p: dict) -> list:
    """Reading P in the table: all redraws, and the last ones, which had no part in the choice."""
    n, k = p["gain"]["n"], p["last"]["n"]
    ensembles = f"; ensembles on our side {p['side']} of {len(p['each'])}" if g == "E" else ""
    return [[f"P, {g}", p["verdict"], f"rival chosen on the first {p['first']} and frozen: {p['winner']}"],
            [f"P, {g}, all {n} redraws", p["all_word"], f"descriptive, the {p['first']} of the choice are among them, which favours the rival: rival {num(p['theirs'])}, memory {num(p['ours'])}; gain {span(p['gain'])}{ensembles}"],
            [f"P, {g}, the last {k} alone", p["last_word"], f"independent of the choice: rival {num(p['theirs_last'])}, memory {num(p['ours_last'])}; gain {span(p['last'])}"]]


def p_sentences(g: str, p: dict) -> list:
    n, k, last = p["gain"]["n"], p["last"]["n"], p["last"]
    if p["verdict"] == X.UNUSED:
        return [f"Under {g} no sentence about the paper's code: {X.UNUSED}.", ""]
    said = {"BETTER": "its interval excludes 0: the lead is there without the redraws of the choice.", "WORSE": "its interval lies below 0: there the rival is better.",
            "NOT DECIDED": "its interval includes 0: they alone do not show a lead."}.get(p["last_word"], "no interval.")
    L = [f"Under {g}, on the {k} redraws after the choice alone, the gain is {num(last['mean'])} min [{num(last['low'])}, {num(last['high'])}]; {said}" if k else f"Under {g} there is no redraw after the choice."]
    if "CLEARLY BETTER" == p["all_word"] and p["last_word"] != "BETTER":
        L.append(f"So \"clearly better\" holds on all {n} redraws, which is descriptive, and not on the last {k}: it may not be written without saying so.")
    return L + [""]


def text(m: dict, r: dict, facts: dict, edited: dict) -> str:
    L = [f"# {V.VERSION}: static theta with remembered regimes against the paper's code" + " (DEVELOPMENT, old redraws: no evidence)" * m["development"], "",
         f"Commit of the launch {m['commit'][:12]}, key {m['key'][:12]}. RMSE of theta in minutes against the nominal theta; per run, then the mean. E: mean over the ensembles, then over the streams.",
         "Changed since the launch, not in the key: " + (", ".join(edited) or "nothing") + ".", "", *SCOPE, ""]
    if facts["missing"]:
        L += [f"**INCOMPLETE: {len(facts['missing'])} jobs of ours on MODE0 have failed: {', '.join(facts['missing'])}.** They serve no reading.", ""]
    L += ["## Readings", ""]
    rows, get = [], lambda k, g: r.get((k, g), {})
    for g in ("E", "A"):
        rows += p_rows(g, get("R4", g)["p"]) if "p" in get("R4", g) else []
        if "m" in get("R4", g):
            q = r["R4", g]["m"]
            rows += [[f"M, {g}, all batches", q["all"], f"`static` minus `memory` {span(q['gains']['rmse'])}"], [f"M, {g}, revisits, first two batches", q["revisits"], f"`static` minus `memory` {span(q['gains']['revisit'])}"],
                     [f"M, {g}, first visits, first two batches", q["first"], f"loss of `memory` against `static` {span(q['harm'])}"]]
    for k in ("P20", "PAPER"):
        for g in ("E", "A"):
            if "n" in get(k, g):
                rows.append([f"N, {k}, {g}", r[k, g]["n"]["verdict"], f"loss against free {span(r[k, g]['n']['loss'])}" + " (one physical stream; the spread is particle noise)" * (k == "PAPER")])
    for g in ("E", "A"):
        if "loss" in get("MODE0", g):
            rows.append([f"beside N: MODE0, {g}", "no reading", f"known limitation, theta drifts there: loss of memory against free {span(r['MODE0', g]['loss'])} (one physical stream; the spread is particle noise)" + f"; {X.UNUSED}" * (not r["MODE0", g]["r"]["agree"])])
        elif ("MODE0", g) in facts["incomplete"]:
            rows.append([f"beside N: MODE0, {g}", "INCOMPLETE", "not every planned run under every planned emulator is there: no number"])
    for (k, g), v in r.items():
        rows.append([f"R, {k}, {g}", "AGREE" if v["r"]["agree"] else "DIFFER", ", ".join(f"{a} {v['r']['difference'][a]:+.4f}" for a in v["r"]["difference"])
                     + "; RMS distance of the trajectories " + ", ".join(num(float(np.mean(facts["estimates"][k, g, a]))) for a in A.OURS)])
    L += table(["reading", "result", "numbers"], rows)
    for g in ("E", "A"):
        L += p_sentences(g, r["R4", g]["p"]) if "p" in get("R4", g) else []
    if "p" in get("R4", "E"):
        p = r["R4", "E"]["p"]
        L += ["Gain over the frozen rival per ensemble, all redraws" + f" ({X.UNUSED})" * (p["verdict"] == X.UNUSED) + ": " + "; ".join(f"{e} {num(v['mean'])}" for e, v in p["each"].items()) + ".", ""]
    if "p" in get("R4", "A") or "p" in get("R4", "E"):
        L += ["A lead under A alone, however clear, is no evidence for E. The reading under E is the main one.", ""]
    if "m" in get("R4", "E") or "m" in get("R4", "A"):
        L += ["M says what the memory adds. If it is UNDECIDED, it is open whether a lead in P comes from the memory or from the constant theta.", ""]
    for g in ("E", "A"):
        if "p" in get("R4", g):
            p, c = r["R4", g]["p"], facts["selection"][g]
            word = f"; {X.UNUSED}" * (p["verdict"] == X.UNUSED)
            L += [f"## R4, {g}: the choice of the rival on the first {p['first']} redraws, and every method's lowest there (memory {num(p['ours_first'])}{word})", "",
                  "Mean RMSE: " + "; ".join(f"{a} {num(v)}" for a, v in sorted(c["means"].items(), key=lambda q: q[1])) + ".", ""]
            L += table(["method", "configuration", "RMSE", "gain of memory"], [[k, v["best"].split(" ", 1)[1], num(v["theirs"]), span(v["gain"])] for k, v in p["methods"].items()])
    for (k, g), v in r.items():
        t = v["table"]
        head = f"## {k}, {g}" + {"MODE0": ": drift, a known limitation (theta constant inside a regime does not suit it); enters no reading", "PAPER": ": rivals from v5.22's records"}.get(k, "")
        everywhere = [a for a in next(iter(t.values())) if all(a in x for x in t.values())]
        some = X.part(t, [s for s in t if len(t[s]) > len(everywhere)])                  # the streams on which more ran
        for on, arms, word in ((t, everywhere, f", all {len(t)} streams" * bool(some)), (some, list(next(iter(some.values()), {})), f", the first {len(some)} streams, where every configuration ran")):
            if not on:
                continue
            arms = sorted(arms, key=lambda a: (a not in OURS, OURS.index(a) if a in OURS else float(X.column(on, a).mean())))
            L += [head + word, ""]
            with np.errstate(all="ignore"):
                cell = lambda a, key: num(float(np.nanmean(X.column(on, a, key)))) if np.isfinite(X.column(on, a, key)).any() else "-"
                L += table(["arm", *X.KEYS], [[a, *(cell(a, key) for key in X.KEYS)] for a in arms])
        if k == "R4":
            show = [*A.ARMS, *([v["p"]["winner"]] if "p" in v else [])]
            L += table(["stream", *show], [[s, *(num(t[s][a]["rmse"]) for a in show)] for s in t])
    L += ["## Checks and cost", "", f"Values of free and free-q equal to v5.22's records of the same runs (PAPER and MODE0, in development the old redraws too): {facts['same']}. Redraws that differ from each other" + " and from v5.22's" * (not m["development"])
          + f": {facts['redraws']}. The choice of the rival, made again from its records, is the one the runs were made with.", ""]
    st = facts["stores"]
    L += table(["kind", "regimes per run", "stored per run", "clouds at the end"], [[k, *(num(float(np.mean([v[i] for v in st if v[0] == k])), 1) for i in (1, 2, 3))] for k in S.KINDS if any(v[0] == k for v in st)])
    L += table(["kind", "emulator", "arm or method", "seconds per run"], [[*k, num(float(np.mean(v)), 1)] for k, v in sorted(facts["seconds"].items())])
    return "\n".join(L)


def make(out, m: dict, edited: dict) -> dict:
    tables, facts = gather(Path(out), m)
    r, facts["incomplete"] = readings(tables, m["plan"], facts["selection"])
    return dict(plain(dict(readings={f"{k} {g}": v for (k, g), v in r.items()}, tables={f"{k} {e}": v for (k, e), v in tables.items()}, edited=edited, same_as_v522=facts["same"], missing=facts["missing"], incomplete=[f"{k} {g}" for k, g in facts["incomplete"]],
                           selection={g: v["winner"] for g, v in facts["selection"].items()}, redraws=facts["redraws"])), markdown=text(m, r, facts, edited))
