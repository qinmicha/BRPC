"""The report of v5.30 (docs/notes/v530_spec.md, binding): from the records of the jobs to report.json and report.md.  Not in the key of the runs: after a correction delete both and give the
same command; report.md names the files that changed since the launch."""
from __future__ import annotations

from pathlib import Path

import numpy as np

from tools.recall_static.report import num, plain, span, table

from . import arms as A
from . import readings as X
from . import run_v530 as V
from . import streams as S

OURS = (*A.ARMS, *(f"{a} grid" for a in A.ARMS))
group = lambda e: "A" if e == "A" else "E"


def gather(out, m: dict) -> tuple:
    """(tables {(kind, emulator): {run: {arm or "method cell": score}}}, facts).  Every record is checked against its stream's digest.  The choice of the rival is made again from the same
    records and has to be the one in selection.json; every winner job has to carry that file's digest and the configuration it had to run."""
    plan, tables, seen, facts = m["plan"], {}, {}, dict(seconds={}, same=0, missing=[], redraws=0, selection={}, learned={}, paths={})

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
        q, grid = (r["filters"]["learn"][k] for k in ("particles", "grid"))
        facts["learned"].setdefault((u.arm, group(e)), []).append((len(r["segments"]), len(q["changes"]), len(q["stored"]), len(q["clouds"]), q["hazard"][-1], q["law"][0], 1.0 - q["scale"][0], len(grid["changes"]), [v[1:] for v in q["changes"]] != [v[1:] for v in grid["changes"]]))
        facts["paths"][u.name] = r["path"]
        facts["same"] += r["same_as_before"]
        for a, s in r["seconds"].items():
            facts["seconds"].setdefault((u.arm, group(e), a), []).append(s)
    if V.jobs("selection", plan):
        facts["selection"], digest = V.frozen(out, m), V.sha256(out / "selection.json")
    facts["redraws"] = V.distinct(out, m)
    for part in ("rivals", "winner"):
        for name, (u, method, es) in V.jobs(part, plan).items():
            if V.optional(name) and not V.ended(out, name):
                facts["missing"].append(name)
                continue
            r = V.record(out, name, m)
            if part == "rivals":
                want, chose = {(method, e, c) for e in es for c in A.cells(method)}, None
            else:
                a, c = (A.FROZEN if u.arm == "R4" else facts["selection"][group(es[0])]["winner"]).split(" ", 1)
                want, chose = {(a, es[0], c)}, None if u.arm == "R4" else digest
            if r["digest"] != seen.get(u.name, r["digest"]) or {(v["method"], v["emulator"], v["cell"]) for v in r["runs"]} != want or r.get("selection") != chose:
                V.fail(f"{name}: not the runs of this job")
            for v in r["runs"]:
                add(u.arm, v["emulator"], u.name, r, f"{v['method']} {v['cell']}", v["theta"])
                facts["seconds"].setdefault((u.arm, group(v["emulator"]), v["method"]), []).append(v["seconds"])
    return tables, facts


def readings(tables: dict, plan: dict, selection: dict) -> tuple:
    """({(kind, "A" or "E"): the readings the design has there}, the cells that are incomplete).  A cell is read only with every planned run of ours under every planned emulator."""
    out, incomplete = {}, []
    for kind in S.KINDS:
        for g in ("A", "E"):
            runs, names = {u.name for u in V.units(plan) if u.arm == kind}, [e for e in plan["emulators"] if group(e) == g]
            if not runs or not names:
                continue
            mine = {e: tables.get((kind, e), {}) for e in names}
            if any({s for s, v in t.items() if "learn" in v} != runs for t in mine.values()):
                incomplete.append((kind, g))
                continue
            v = dict(table=X.mean_of(list(mine.values())))
            if kind == "R4":
                v["K"], v["H"] = X.loss(mine, "memory", X.KEEP), X.better(mine, "learn m=0")
                v["parts"] = {k: X.gain(v["table"], "learn m=0", "learn", k) for k in ("revisit", "first")}
                if all(A.FROZEN in r for t in mine.values() for r in t.values()):
                    v["P"] = X.better(mine, A.FROZEN)
            elif kind == "SWING":
                v["F"], v["G"] = X.loss(mine, "free-q", X.FOLLOW), X.better(mine, "memory")
                if g in selection:
                    late, winner = [u.name for u in V.halves(plan)[1]], selection[g]["winner"]
                    v["P"], v["P all"] = X.better(mine, winner, late), X.better(mine, winner)
            elif kind == "P20":
                v["N"] = X.loss(mine, "memory", X.FEW)
            elif kind == "MIX":
                v["parts"] = {f"{a}, {k}": X.gain(v["table"], a, "learn", k) for a in ("learn m=0", "memory", "free-q") for k in ("rmse", "revisit", "first")}
            out[kind, g] = v
    return out, incomplete


def answered(r: dict, incomplete: list) -> dict:
    """The answer under E, from K, F and G."""
    get = lambda kind, k: r[kind, "E"][k]["word"] if (kind, "E") in r else "INCOMPLETE"
    return X.answer(dict(K=get("R4", "K"), F=get("SWING", "F"), G=get("SWING", "G")))


SCOPE = ["All streams are new orders of the same 2,400 plant rows (modes 0 and 1), seen in many studies: this is about other orders, not about new plant data, and it is no confirmation. An interval is over orders;",
         "every SWING redraw holds the same 1,200 rows, so an error of the emulator at low theta is in all of them. SWING's paths are smooth and, when a cycle is not complete, bent sines. E was chosen after",
         "looking at these rows. The hazard and the scales are learned by plug-in counts, not by an exact Bayesian model. K, F and N are tolerances: no loss within one does not say \"better\".",
         "MODE0 and PAPER were seen before, with `learn` too: they enter no reading. The paper's code runs with its published detector settings, apart from the prior, the noise and C-E's warm-up named in a",
         "configuration; batches of four rows (R4) are outside the design it was published for. No rival runs on MIX and P20: nothing is said there about the paper."]


def rows_of(r: dict, incomplete: list) -> list:
    """The table of the readings: K, F, G, then P, H, N, R."""
    L, get = [], lambda k, g: r.get((k, g), {})
    note = lambda g, v: f"; ensembles on our side {v['side']} of {len(v['each'])}" if g == "E" else ""
    against = lambda v: f"{v['other']} {num(v['theirs'])}, learn {num(v['ours'])}; gain of learn {span(v['gain'])}"
    for g in ("E", "A"):
        for k, kind in (("K", "R4"), ("F", "SWING")):
            if k in get(kind, g):
                v = r[kind, g][k]
                L.append([f"{k}, {g} ({kind})", v["word"], f"tolerance {v['limit']:.2f} min; loss of learn against {v['against']} {span(v['gain'])}"])
        if "G" in get("SWING", g):
            L.append([f"G, {g} (SWING)", r["SWING", g]["G"]["word"], against(r["SWING", g]["G"]) + note(g, r["SWING", g]["G"])])
        if "P" in get("SWING", g):
            v, every = r["SWING", g]["P"], r["SWING", g]["P all"]
            L.append([f"P, {g}, SWING, the last {v['gain']['n']}", v["word"], "MAIN reading of P under drift, independent of the choice: " + against(v) + note(g, v)])
            L.append([f"P, {g}, SWING, all {every['gain']['n']}", f"descriptive: {every['word']}", "the redraws of the choice are among them, which favours the rival: " + against(every) + note(g, every)])
        if "P" in get("R4", g):
            v = r["R4", g]["P"]
            L.append([f"P, {g}, R4", v["word"], "rival frozen in v5.28, nothing chosen here: " + against(v) + note(g, v)])
        if "H" in get("R4", g):
            v, more = r["R4", g]["H"], r["R4", g]["parts"]
            L += [[f"H, {g} (R4), what borrowing adds", v["word"], against(v) + note(g, v)],
                  [f"beside H, {g}: first two batches of returns", "no word", span(more["revisit"])], [f"beside H, {g}: first two batches of first visits", "no word", span(more["first"])]]
        for a in ("learn m=0", "memory", "free-q"):
            if "parts" in get("MIX", g):
                L.append([f"beside H, {g}: MIX, {a} minus learn", "no word", "; ".join(f"{w} {span(r['MIX', g]['parts'][f'{a}, {k}'])}" for w, k in (("all batches", "rmse"), ("returns", "revisit"), ("first visits", "first")))])
        if "N" in get("P20", g):
            v = r["P20", g]["N"]
            L.append([f"N, {g} (P20), beside the answer", v["word"], f"tolerance {v['limit']:.2f} min; loss of learn against {v['against']} {span(v['gain'])}"])
    for (kind, g), v in r.items():
        for k in ("K", "F", "G", "P", "P all", "H", "N"):
            if k in v:
                name = {"P": f"P, the last {v[k]['gain']['n']}", "P all": f"P, all {v[k]['gain']['n']}"}.get(k, k) if kind == "SWING" else k
                L.append([f"R for {name}, {kind}, {g}", "AGREE" if v[k]["r"]["agree"] else "DIFFER", "particles minus grid: " + ", ".join(f"{a} {d:+.4f}" for a, d in v[k]["r"]["difference"].items())])
    return L + [[f"{k}, {g}", "INCOMPLETE", "not every planned run under every planned emulator is there: no number"] for k, g in incomplete]


def sentence(r: dict, a: dict, words: dict) -> str:
    said = {"YES": "YES: one filter, with nothing set per data set, kept up with `memory` where theta is constant and returns and with `free-q` where it drifts, within the tolerances, and was better than `memory` there",
            "NO": f"NO: {', '.join(f'{k} is {words[k]}' for k in a['failed'])}", "NO ANSWER": f"NO ANSWER: {', '.join(f'{k} is {words[k]}' for k in a['silent'])}"}[a["answer"]]
    p, every, h = r.get(("SWING", "E"), {}).get("P"), r.get(("SWING", "E"), {}).get("P all"), r.get(("R4", "E"), {}).get("H")
    beside = [f"against the paper's code under drift (P, last {p['gain']['n']} redraws of SWING, E): {p['word']}, gain {span(p['gain'])}; on all {every['gain']['n']}, the choice among them: {every['word']}, gain {span(every['gain'])}" if p else "no reading of P on SWING",
              f"what borrowing closed regimes adds (H, R4, E): {h['word']}, gain {span(h['gain'])}" if h else "no reading of H"]
    return f"**{said}.** Beside it, {'; '.join(beside)}."


def text(m: dict, r: dict, facts: dict, edited: dict) -> str:
    L = [f"# {V.VERSION}: one particle filter for constant and for drifting theta" + " (DEVELOPMENT, old redraws and artificial responses: no evidence)" * m["development"], "",
         f"Commit of the launch {m['commit'][:12]}, key {m['key'][:12]}. RMSE of theta in minutes against the mean theta of a batch's rows; per run, then the mean. E: mean over the ensembles, then over the streams.",
         "Changed since the launch, not in the key: " + (", ".join(edited) or "nothing") + ".", "", *SCOPE, ""]
    if facts["missing"]:
        L += [f"**INCOMPLETE: {len(facts['missing'])} jobs on PAPER or MODE0 have failed: {', '.join(facts['missing'])}.** They serve no reading.", ""]
    if ("R4", "E") in r or ("SWING", "E") in r:
        words = {k: r[kind, "E"][k]["word"] if (kind, "E") in r else "INCOMPLETE" for k, kind in (("K", "R4"), ("F", "SWING"), ("G", "SWING"))}
        L += ["## Answer, under E", "", sentence(r, answered(r, facts["incomplete"]), words), ""]
    L += ["## Readings", "", *table(["reading", "result", "numbers"], rows_of(r, facts["incomplete"]))]
    for kind, k in (("R4", "K"), ("SWING", "F"), ("SWING", "G"), ("SWING", "P"), ("R4", "P"), ("R4", "H")):
        if k in r.get((kind, "E"), {}):
            L.append(f"{k} on {kind} per ensemble: " + "; ".join(f"{e} {num(v)}" for e, v in r[kind, "E"][k]["each"].items()) + ".")
    L += ["", "A lead under A alone, however clear, is no evidence for E. The reading under E is the main one.", ""]
    L += ["## What `learn` learned and stored", ""]
    mean = lambda v, i, d=1: num(float(np.mean([x[i] for x in v])), d)
    L += table(["kind", "emulators", "constant regimes per run", "changes recorded, particles", "changes recorded, grid", "runs in which these differ", "regimes stored", "clouds at the end", "last hazard", "last prior weight of q = 0", "posterior mass of q > 0"],
               [[k, g, mean(v, 0), mean(v, 1), mean(v, 7), f"{sum(x[8] for x in v)} of {len(v)}", mean(v, 2), mean(v, 3), mean(v, 4, 3), mean(v, 5, 2), mean(v, 6, 2)] for (k, g), v in facts["learned"].items()])
    L += ["Under slow drift a recorded change is a knife-edge: it needs more than half of the mass on later births, and a small difference between particles and grid can decide it; n_t and the counts feed on it, so the two can part from there on.", ""]
    none = [f"{k}, {g}: {sum(x[2] == 0 for x in v)} of {len(v)} runs" for (k, g), v in facts["learned"].items() if k in ("SWING", "MODE0")]
    if none:
        L += [f"Runs under drift in which `learn` stored no regime at all: {'; '.join(none)}. A win under drift without stored clouds is no evidence for borrowing: there `learn` and `learn m=0` are the same filter.", ""]
    for (k, g), v in r.items():
        t = v["table"]
        head = f"## {k}, {g}" + {"MODE0": ": seen before, enters no reading", "PAPER": ": seen before, enters no reading", "MIX": ": switching, no rival; visits are those of the constant stretches; `late` = the 96 drifting batches and the 80 later batches of the constant stretches together"}.get(k, "")
        everywhere = [a for a in next(iter(t.values())) if all(a in x for x in t.values())]
        some = X.part(t, [s for s in t if len(t[s]) > len(everywhere)])
        full = len(OURS) + sum(len(A.cells(c)) for c in m["plan"]["methods"])
        for on, said in ((t, f", all {len(t)} runs" * bool(some)), (some, f", the {len(some)} on which " + ("every configuration ran" if full <= max(map(len, some.values()), default=0) else "more configurations ran (not all: jobs are missing)"))):
            if on:
                arms = sorted(everywhere if on is t else next(iter(on.values())), key=lambda a: (a not in OURS, OURS.index(a) if a in OURS else float(X.column(on, a).mean())))
                cell = lambda a, key: num(float(np.nanmean(X.column(on, a, key)))) if np.isfinite(X.column(on, a, key)).any() else "-"
                L += [head + said, "", *table(["arm", *X.KEYS], [[a, *(cell(a, key) for key in X.KEYS)] for a in arms])]
        if k in ("R4", "SWING", "MIX"):
            show, path = [*A.ARMS, *([v["P"]["other"]] if "P" in v else [])], facts["paths"]
            order = sorted(t, key=lambda s: path[s]["period"]) if k == "SWING" else list(t)
            more = lambda s: [] if path[s] is None else [num(path[s]["period"], 0), *(num(path[s][q], 2) for q in ("step", "largest", "within"))]
            L += table(["stream", *(["period, rows", "mean step", "largest step", "SD of theta in a batch"] if k != "R4" else []), *show], [[s, *more(s), *(num(t[s][a]["rmse"]) for a in show)] for s in order])
    for g, c in facts["selection"].items():
        L += [f"Choice of the rival under {g} on {len(c['streams'])} redraws of SWING, mean RMSE: " + "; ".join(f"{a} {num(v)}" for a, v in sorted(c["means"].items(), key=lambda q: q[1])) + ".", ""]
    L += ["## Checks and cost", "", f"Values of free-q and of memory equal to the records of v5.22 and v5.28 of the same runs (PAPER and MODE0, in development the old redraws): {facts['same']}. Redraws that differ from each other"
          + " and from those of v5.22 and v5.28" * (not m["development"]) + f": {facts['redraws']}.", ""]
    return "\n".join(L + table(["kind", "emulator", "arm or method", "seconds per run"], [[*k, num(float(np.mean(v)), 1)] for k, v in sorted(facts["seconds"].items())]))


def make(out, m: dict, edited: dict) -> dict:
    tables, facts = gather(Path(out), m)
    r, facts["incomplete"] = readings(tables, m["plan"], facts["selection"])
    return dict(plain(dict(answer=answered(r, facts["incomplete"]), readings={f"{k} {g}": v for (k, g), v in r.items()}, tables={f"{k} {e}": v for (k, e), v in tables.items()}, edited=edited,
                           same_as_before=facts["same"], missing=facts["missing"], incomplete=[f"{k} {g}" for k, g in facts["incomplete"]], redraws=facts["redraws"],
                           learned={f"{k} {g}": v for (k, g), v in facts["learned"].items()}, selection={g: v["winner"] for g, v in facts["selection"].items()})), markdown=text(m, r, facts, edited))
