"""The report of v5.31 (docs/notes/v531_spec.md, binding): from the records of the jobs to report.json and report.md.  Not in the key of the runs: after a correction delete both and give the same
command; report.md names the files that changed since the launch."""
from __future__ import annotations

import math
from pathlib import Path

import numpy as np

from . import arms as A
from . import readings as X
from . import run_v531 as V
from . import streams as S

HEADLINES = {"P": "theta, learn / rival T (best of eleven)", "Y": "response PRED, recall / rival Y (best of eleven)", "H": "theta, learn / learn m=0", "B": "response REV, recall / own"}


def plain(x):
    if isinstance(x, dict):
        return {str(k): plain(v) for k, v in x.items()}
    if isinstance(x, (list, tuple)):
        return [plain(v) for v in x]
    x = x.item() if isinstance(x, np.generic) else x
    return None if isinstance(x, float) and not math.isfinite(x) else x


num = lambda v, d=3: "-" if v is None or not math.isfinite(v) else f"{v:.{d}f}"
span = lambda g: f"{num(g['ratio'], 2)} [{num(g['low'], 2)}, {num(g['high'], 2)}]"
table = lambda head, rows: ["| " + " | ".join(map(str, r)) + " |" for r in (head, ["---"] * len(head), *rows)] + [""]


# ------------------------------------------------------------------------------------------------------------ scores
def gather(out, m: dict) -> tuple:
    """(scores {cell: {stream: {key: number}}}, facts).  Keys of ours: (arm, "theta" or (forecast, set), "base" or "large"); of the rivals ("T" | "Y" | "ONE" | "T fixed", "theta" or ("rival", set))."""
    plan, scores, facts = m["plan"], {}, dict(ours={}, grid=[], seconds={}, failed=[], carried={})
    made = V.frozen(out, m)
    digest = V.sha256(Path(out) / "selection.json")
    facts["selection"], facts["streams"] = dict(cells=made["cells"], one=made["one"]), V.distinct(out, m)
    for name, u in V.jobs("ours", plan).items():
        r = V.record(out, name, m)
        if r["unit"] != list(u):
            V.fail(f"{name}: another stream")
        if name.startswith("grid_"):
            facts["grid"].append((u.name, X.pooled([X.theta_rmse(v["theta"], r["truth"]) for v in r["runs"]]), X.theta_rmse(r["grid"]["theta"], r["truth"]), max(X.switches(v["theta"], r["grid"]["theta"])["distance"] for v in r["runs"])))
            continue
        sets, s = S.masks(r["segments"], len(r["truth"])), scores.setdefault(u.cell, {}).setdefault(u.name, {})
        for size, runs in (("base", r["runs"]), ("large", r["large"])):
            for arm, reps in runs.items():
                s[arm, "theta", size] = X.pooled([X.theta_rmse(v["theta"], r["truth"]) for v in reps])
                for f in reps[0]["response"]:
                    for k, only in sets.items():
                        s[arm, (f, k), size] = X.pooled([X.response_rmse(v["response"][f], only) for v in reps])
                facts["seconds"].setdefault((u.cell, f"{arm}, {size}"), []).extend(v["seconds"] for v in reps)
        a, b = r["runs"]["learn"]
        facts["ours"].setdefault(u.cell, {})[u.name] = dict(audit=r["audit"], true=sum(1 for v in r["segments"]) - 1, changes=[len(v["changes"]) for v in (a, b)], closed=[len(v["closed"]) for v in (a, b)],
            stores=[v["stores"] for v in (a, b)], hazard=a["hazard"], still=a["still"], kernel=a["kernel"], between=X.switches(a["theta"], b["theta"]), large=X.switches(a["theta"], r["large"]["learn"][0]["theta"]))
        s["digest"] = r["digest"]
    for part in ("rivals", "winner"):
        for name, u in V.jobs(part, plan).items():
            r, s, c = V.record(out, name, m), scores[u.cell][u.name], made["cells"][u.cell]
            of = V.wanted(made, u.cell)
            want = plan["configs"] if part == "rivals" else [v.name for v in of]
            if r["digest"] != s["digest"] or list(r["runs"]) != want or r.get("selection") != (digest if part == "winner" else None):
                V.fail(f"{name}: not the runs of this job")
            facts["failed"] += [f"{u.name}, {k}: {v['failed']}" for k, v in r["runs"].items() if "failed" in v]
            sets = S.masks(r["segments"], len(r["truth"]))

            def add(key: str, config: str, kind: str) -> None:
                run = r["runs"].get(config)
                if run is None:
                    return
                s[key, "theta"] = X.theta_rmse(A.clipped(run["theta"]) if kind == "clipped" else run["theta"], r["truth"])
                if "failed" in run:
                    facts["carried"].setdefault((u.cell, key), []).append(u.name)
                for k, only in sets.items():
                    s[key, ("rival", k)] = X.response_rmse(run["response"], only)

            config, kind = c["T"]["winner"].rsplit(", ", 1)
            add("T", config, kind)
            add("T fixed", of[-1].name, kind)
            add("Y", c["Y"]["winner"], "clipped")
            if made["one"]:
                add("ONE", *made["one"]["winner"].rsplit(", ", 1))
            for k, v in r["runs"].items():
                if "failed" not in v:
                    facts["seconds"].setdefault((u.cell, k), []).append(v["seconds"])
    return scores, facts


# ------------------------------------------------------------------------------------------------------------ readings
KEYS = dict(P=(("learn", "theta"), ("T", "theta")), Y=(("learn", ("recall", "PRED")), ("Y", ("rival", "PRED"))), H=(("learn", "theta"), ("learn m=0", "theta")),
            B=(("learn", ("recall", "REV")), ("learn", ("own", "REV"))))


def pair(scores: dict, streams, one: tuple, two: tuple, size: str = "base") -> dict:
    """The ratio of two scores over these streams; a stream on which either is missing makes it empty: nothing is read from a part of a cell."""
    key = lambda k: (*k, size) if k[0] in A.ARMS else k
    v = [(scores[s].get(key(one)), scores[s].get(key(two))) for s in streams]
    if not v or any(a is None or b is None for a, b in v):
        return X.ratio([], [])
    if one[1] == "theta" and any(math.isnan(a) or math.isnan(b) for a, b in v):
        return X.ratio([], [])
    if any(math.isnan(a) != math.isnan(b) for a, b in v):
        return X.ratio([], [])
    return X.ratio(*zip(*v))


def contrast(kind: str, scores: dict, streams, grid: float, carried=()) -> dict:
    """One headline contrast with its R.  Its large runs have to agree with the ordinary ones in the mean RMSE of theta and of every score of ours that it compares, over its own streams.
    carried: the streams on which its rival broke down; they count, and `without` is the ratio without them."""
    base, large = (pair(scores, streams, *KEYS[kind], size) for size in ("base", "large"))
    used = dict.fromkeys(k for q in KEYS[kind] if q[0] in A.ARMS for k in ((q[0], "theta"), q))
    mean = lambda k, size: float(np.mean([scores[s][(*k, size)] for s in streams]))
    means = {f"{a}, {k if isinstance(k, str) else ' '.join(k)}": mean((a, k), "large") / mean((a, k), "base") for a, k in used}
    gone = [s for s in streams if s in carried]
    said = X.word(kind, base, large)
    why = [] if said == X.NOTHING else X.stable(base, large, means, grid)
    return dict(gain=base, large=large, carried=gone, without=pair(scores, [s for s in streams if s not in gone], *KEYS[kind]) if gone else None, means=means, plain=said, why=why, word=f"{X.WITHHELD}: {'; '.join(why)}" if why else said)


def readings(scores: dict, facts: dict, plan: dict) -> dict:
    grid = float(np.mean([v[1] for v in facts["grid"]]) / np.mean([v[2] for v in facts["grid"]])) if facts["grid"] else math.nan
    out = dict(grid=grid, contrasts={}, beside={})
    for cell, t in scores.items():
        late, every = [u.name for u in V.halves(plan, cell)[1]], list(t)
        for kind in "PYHB":
            if kind == "B" and cell == "D5":
                continue                                  # no returns
            out["contrasts"][kind, cell] = contrast(kind, t, late if kind in "PY" else every, grid, facts["carried"].get((cell, dict(P="T", Y="Y").get(kind)), ()))
        b = out["beside"].setdefault(cell, {})
        b["P, all streams, the choice among them"], b["Y, all streams, the choice among them"] = pair(t, every, *KEYS["P"]), pair(t, every, *KEYS["Y"])
        for name, key in (("theta, learn / rival ONE, held out", "ONE"), ("theta, learn / rival T with a fixed noise of 0.2, held out", "T fixed")):
            b[name] = pair(t, late, KEYS["P"][0], (key, "theta"))
        b["response PRED, recall / rival T with a fixed noise of 0.2, held out"] = pair(t, late, KEYS["Y"][0], ("T fixed", ("rival", "PRED")))
        b["response PRED, recall with the isotropic kernel alone / rival Y, held out"] = pair(t, late, ("learn", ("recall iso", "PRED")), KEYS["Y"][1])
        for k in ("REV", "PRED", "ALL", "FIRST"):
            b[f"response {k}, recall / own"] = pair(t, every, ("learn", ("recall", k)), ("learn", ("own", k)))
        b["response PRED, recall / own of learn m=0"] = pair(t, every, KEYS["Y"][0], ("learn m=0", ("own", "PRED")))
    out["answers"] = X.answers(out["contrasts"]) if set(S.CELLS) <= set(scores) else None
    return out


# ------------------------------------------------------------------------------------------------------------ text
SCOPE = ["Synthetic streams, written by us; no plant data. The generating theta is the target: it is a stationary point of the least-squares fit, not always its global minimum (see the audit). Returns are exact,",
         "stretches have equal lengths and the simulator's error is smooth in theta: all three suit a memory. C5, D5 and M5 have an additive error, which suits our additive kernel; that of I5 comes from",
         "a squared-exponential kernel in all inputs, much of whose variance is additive too, and which projection and selection change. The rival is the best of eleven configurations. Hazard and scales are plug-in counts. Ratios below 1 favour `learn` or borrowing; a gain is credited to history only as far as H and B measure it. The interval of a ratio is",
         "over streams, 95 %, without a correction for the number of rows below; between the two answers Holm's rule is used."]
WHAT = dict(P="theta against the paper's code at the best of its eleven configurations", Y="the response against the paper's code at the best of its eleven configurations", H="theta with stored regimes against none",
            B="the response on returns with borrowed rows against none")
OUTSIDE = dict(RETURNING=(("P", "I5"), ("H", "I5"), ("H", "M5")), DRIFT=())     # said in the same sentence, no part of the answer


def sentence(name: str, a: dict, contrasts: dict) -> str:
    """The answer with the cells and scores it is about, and in the same sentence what is not in it."""
    kinds = dict.fromkeys(k for k, _ in X.ANSWERS[name])
    about = "; ".join(f"{WHAT[k]} on {', '.join(c for q, c in X.ANSWERS[name] if q == k)} ({k})" for k in kinds)
    left = "; ".join(f"{w}: {', '.join(a[k])}" for k, w in (("bad", "WORSE"), ("open", "undecided"), ("silent", "without a word")) if a[k])
    holm = "all are BETTER, but Holm's step between the two answers does not pass" if a["answer"] == "NOT SHOWN" and not left else ""
    why = f" [{left or holm}]" if left or holm else ""
    free = "; a NO rests on an unadjusted contrast, Holm's rule protects a YES alone" if a["answer"] == "NO" else ""
    beside = "; ".join(f"{WHAT[k]} on {c}: {contrasts[k, c]['word'].split(':')[0]}" for k, c in OUTSIDE[name])
    return f"**{name}: {a['answer']}**{why}{free}, asked whether the error is smaller in ALL of: {about}" + (f"; NOT part of this answer: {beside}" if beside else "") + "." + (" Nothing is said there about borrowing." if name == "DRIFT" else "")


def text(m: dict, scores: dict, facts: dict, r: dict, edited: dict) -> str:
    L = [f"# {V.VERSION}: the complete method with several parameters" + " (DEVELOPMENT: no evidence)" * m["development"], "",
         f"Commit of the launch {m['commit'][:12]}, key {m['key'][:12]}. Changed since the launch, not in the key: {', '.join(edited) or 'nothing'}.", "", *SCOPE, ""]
    if facts["failed"]:
        L += [f"**Runs of the paper's code that broke down: {'; '.join(facts['failed'])}.** On the choosing streams such a configuration is out of the choice. A held-out stream counts, with the rival's last valid state carried",
              "forward: theta stays, and later batches are forecast without learning from any. The table of contrasts has the ratio without such streams.", ""]
    if r["answers"]:
        L += ["## Answers", "", *(f"- {sentence(k, v, r['contrasts'])}" for k, v in r["answers"].items()), ""]
    rows = [[f"{k} {c}", HEADLINES[k], v["word"], span(v["gain"]), num(v["gain"]["median"], 2), f"{v['gain']['below']} of {v['gain']['n']}", span(v["large"]), f"{span(v['without'])}, {len(v['carried'])} left out" if v["carried"] else "-"] for (k, c), v in r["contrasts"].items()]
    L += ["## Contrasts", "", "P and Y: held-out streams. H and B: all streams. H on M5 is reported and is no part of an answer.", "", *table(["reading", "ratio of", "word", "ratio [95 %]", "median", "below 1", "with four times the particles", "without streams on which the rival broke down"], rows)]
    L += ["## Beside them, no word", ""]
    for cell, b in r["beside"].items():
        L += [f"**{cell}**", "", *table(["ratio of", "ratio [95 %]", "median", "streams"], [[k, span(g), num(g["median"], 2), g["n"]] for k, g in b.items() if g["n"]])]
    L += ["## Scores, geometric means over all streams of a cell", ""]
    for cell, t in scores.items():
        shown = [("learn", ("learn", "theta", "base"), "recall"), ("learn m=0", ("learn m=0", "theta", "base"), "own"), ("learn, own rows", None, "own"), ("learn, simulator alone", None, "simulator")]
        geo = lambda key: (lambda v: float(np.exp(np.mean(np.log(v)))) if v and not any(x is None or math.isnan(x) for x in v) else math.nan)([s.get(key) for s in t.values()])
        body = [[n, num(geo(k)) if k else "-", *(num(geo(("learn m=0" if n == "learn m=0" else "learn", (f, q), "base"))) for q in S.SETS)] for n, k, f in shown]
        c = facts["selection"]["cells"][cell]
        body += [[f"rival T: {c['T']['winner']}", num(geo(("T", "theta"))), *(num(geo(("T", ("rival", q)))) for q in S.SETS)], [f"rival Y: {c['Y']['winner']}", num(geo(("Y", "theta"))), *(num(geo(("Y", ("rival", q)))) for q in S.SETS)]]
        L += [f"**{cell}**, {len(t)} streams", "", *table(["arm", "theta", *(f"response {q}" for q in S.SETS)], body)]
    if facts["selection"]["one"]:
        L += [f"Rival ONE for C5, D5 and M5 together: {facts['selection']['one']['winner']}. For D5 a user who is not told that theta only drifts can take ONE, but not D5's own rival.", ""]
    L += ["## Numerical reliability", "", f"d = 2, mean RMSE of the particles / grid: {num(r['grid'])} over {len(facts['grid'])} streams; largest distance of a run from the grid {num(max((v[3] for v in facts['grid']), default=math.nan))}.", ""]
    mean = lambda v: float(np.mean(v)) if len(v) else math.nan
    body = []
    for cell, f in facts["ours"].items():
        q = r["contrasts"]["H", cell]["means"]
        body.append([cell, num(mean([v["between"]["distance"] for v in f.values()])), num(mean([v["between"]["basins"] for v in f.values()]), 3), num(mean([v["large"]["distance"] for v in f.values()])),
                     num(mean([v["large"]["basins"] for v in f.values()]), 3), num(q["learn, theta"]), num(q["learn m=0, theta"])])
    L += table(["cell", "distance of two repetitions", "share of batches in different basins", "distance to the large run", "share in different basins", "mean RMSE large / ordinary, learn", ".. learn m=0"], body)
    names = {"PY": ("learn, recall PRED",), "B": ("learn, recall REV", "learn, own REV")}
    L += ["The same ratio of mean RMSEs for the responses, each over the streams of its contrast:", "",
          *table(["reading", "score", "large / ordinary"], [[f"{k} {c}", n, num(v["means"][n])] for (k, c), v in r["contrasts"].items() for n in names.get({"Y": "PY"}.get(k, k), ())])]
    L += ["## What `learn` recorded, and the audit of the streams", ""]
    body = []
    for cell, f in facts["ours"].items():
        v = list(f.values())
        a = [x["audit"] for x in v]
        n = S.LEVELS.get(cell[0], (0,))[0]
        body.append([cell, num(mean([x["true"] for x in v]), 1), num(mean([mean(x["changes"]) for x in v]), 1), num(mean([mean(x["stores"]) for x in v]), 1), num(mean([1 - x["still"] for x in v]), 2), num(mean([x["hazard"] for x in v])),
                     f"{sum(x['kernel'] is not None and x['kernel'][0] == 'additive' for x in v)} of {len(v)}", num(mean([x["ambiguous"] for x in a])), num(max(x["gain"] for x in a), 2), num(mean([x["square"] for x in a])), num(mean([x["additive"] for x in a]), 2),
                     f"{n * len(v)} of {sum(x['drawn']['levels'] for x in a)}", f"{(1 if cell[0] == 'D' else 6) * len(v) if cell[0] in 'DM' else 0} of {sum(x['drawn']['paths'] for x in a)}"])
    L += table(["cell", "true changes", "changes recorded", "closures in store", "mass of q > 0", "last hazard", "last kernel additive", "batches with a better distant basin", "largest gain of one", "mean square of the error", "additive share", "levels kept of drawn", "paths kept of drawn"], body)
    if "D5" in facts["ours"]:
        v = facts["ours"]["D5"].values()
        L += [f"D5: closures were stored on {sum(max(x['stores']) > 0 for x in v)} of {len(v)} streams, though no level ever returns.", ""]
    L += ["## Choice of the rivals, best of eleven, geometric means on the choosing streams", ""]
    for cell, c in facts["selection"]["cells"].items():
        for k, q in c.items():
            L.append(f"- {cell}, {k}: " + "; ".join(f"{a} {num(v)}" for a, v in sorted(q["means"].items(), key=lambda z: z[1] if z[1] is not None else math.inf)[:8]) + ".")
            L += [f"  - {a} left the choice: it broke down on {', '.join(g['broke'])}; on the other streams it has {num(g['rest'])}, the winner {num(g['winner'])} there." for a, g in q["gone"].items()]
    if facts["selection"]["one"]:
        L += [f"- ONE: {a} left the choice: it broke down on {', '.join(g['broke'])}; on the other streams it has {num(g['rest'])}, the winner {num(g['winner'])} there." for a, g in facts["selection"]["one"]["gone"].items()]
    L += ["", "## Cost", "", *table(["cell", "arm or configuration", "processor seconds per stream"], [[*k, num(mean(v), 0)] for k, v in sorted(facts["seconds"].items())])]
    return "\n".join(L)


def make(out, m: dict, edited: dict) -> dict:
    scores, facts = gather(Path(out), m)
    r = readings(scores, facts, m["plan"])
    name = lambda k: " ".join(k) if isinstance(k, tuple) and all(isinstance(v, str) for v in k) else str(k)
    return dict(plain(dict(answers=r["answers"], grid=r["grid"], contrasts={name(k): v for k, v in r["contrasts"].items()}, beside=r["beside"], selection=facts["selection"], failed=facts["failed"], ours=facts["ours"],
                           against_grid=facts["grid"], edited=edited, streams=facts["streams"], scores={c: {s: {name(k): v for k, v in q.items() if k != "digest"} for s, q in t.items()} for c, t in scores.items()})),
                markdown=text(m, scores, facts, r, edited))
