"""report.md of v5.54 (docs/notes/v554_spec.md): tables, no verdict."""
from __future__ import annotations

import math

import numpy as np

from tools.recall_noise.readings import ratio

from . import arms as A
from . import fail, scores

MAIN, EDGE = "Entrance", scores.inner
called = lambda a: a.replace(MAIN, f"{MAIN} (theta-only adaptation)")
PUBLISHED = "+"                                           # its prior ends at 21 min
LEVELS = ("5", "10", "15", "20", "25", "30")
MARK = "(x) Outside the paper's setting, not a comparison: the paper has 20 rows a batch and levels in order, this stream 4 rows and levels at random, where its detector is often late.  The gap to the recall arms is the estimator's 2 % jump, not recall: Flat has it too."
mark = lambda a, out: called(a) + (" (x)" if out and "BRPC" in a else "")
TITLE = dict(paper="The paper's stream, 20 rows a batch", replay="Replay, 4 rows a batch")


def table(head, rows) -> list:
    return ["| " + " | ".join(map(str, r)) + " |" for r in (head, ["---"] * len(head), *rows)] + [""]


def mean(v) -> str:
    v = [x for x in v if x is not None]
    return f"{np.mean(v):.3f}" if v else "-"


def against(E: list, a: str, b: str, place: str) -> str:
    x, y = ([e[k]["mae"][place] for e in E] for k in (a, b))
    if None in x or None in y or len(x) < 2:
        return "-"
    g = ratio(x, y)
    return f"{g['ratio']:.3f} [{g['low']:.3f}, {g['high']:.3f}]" if math.isfinite(g["low"]) else "-"


def matches(found: list) -> list:
    """Rows by level, then all levels and all without 30 min."""
    rows = []
    for name, of in [*((f"{v} min", (v,)) for v in LEVELS), ("all", LEVELS), ("all but 30 min", LEVELS[:-1])]:
        q = [v for v in found if v["level"] in of]
        if q:
            m = [v for v in q if v["matched"]]
            rows.append([name, len(q), f"{len(m) / len(q):.2f}", *(mean([float(v[k]) for v in m]) for k in ("wrong", "top", "far"))])
    return rows


def text(records: list) -> str:
    if len({r["key"] for r in records}) != 1:
        fail("report: records of different code or data")
    out = ["# v5.54: entrance recall, theta-only adaptation, on the old PlantSim rows, exploratory", "",
           f"{'TRIAL.  ' if records[0]['trial'] else ''}v5.52's full method takes one input and cannot run on the five of PlantSim without new method code.  Entrance is here a theta-only adaptation: no discrepancy is borrowed, and the mixture is another one.  These 1200 rows were used for development and every stream is made of them again: nothing here is a confirmation, and no interval speaks of other plant data.  Specification: docs/notes/v554_spec.md.  Key {records[0]['key'][:12]}.  "
           f"{sum(r['seconds'] for r in records) / 3600:.1f} processor hours.  Entrance: eps {A.EPS:g}, beta {A.BETA:g}, m {A.M}, form mixed, frozen in v5.52.  Errors of theta in minutes, means over streams.  "
           "What the history brings is Entrance over Flat, the same filter with the same restarts.  In every batch 2 % of the recall arms' particles start anew, which BRPC does not have.  Noise: BRPC a fixed sd, 0.10 or as published 0.05; the recall arms the variance max(0.10^2, smallest SSE / rows); POP learns it above the same floor.", ""]
    for kind in ("paper", "replay"):
        R = [r for r in records if r["kind"] == kind]
        if not R:
            continue
        back = kind == "replay"
        out += [f"## {TITLE[kind]}: {len(R)} {'streams' if back else 'runs of ONE stream'}", ""]
        if not back:
            out += ["No level comes back, so EARLY is empty.  With the true changes every entrance is of another level; that does not hold under `detected`: after a false alarm the earlier part of the same level is an entrance, and recall then repairs the false alarm.  The runs differ in random numbers alone; no interval is given.", ""]
        for reading in (A.GIVEN, A.DETECTED):
            E = [scores.errors(r, reading) for r in R]
            names = [a for a in (*A.BRPC, *A.PAPERS, *A.RECALL, *A.HARD.values(), A.F52.POP, A.F52.FORGETS) if a in E[0]]
            keys = [(s, p) for s, p in (("mae", "EARLY"), ("mae", "ALL"), ("mae", "LATE"), ("mae", "FIRST"), ("rmse", "EARLY"), ("rmse", "ALL"), ("rmse", "LATE"), ("rmse", "FIRST")) if back or p in ("ALL", "FIRST")]
            out += [f"### Changes {reading}", "", "`x / y`: all batches / those not at 30 min.  FIRST leaves out the stream's start." + (f"  {PUBLISHED}: the prior of `as published` ends at 21 min, so it cannot hold 25 min either and its second figure still has those batches." if reading == A.DETECTED else ""), "",
                    *(["A restart inside a level, after a false alarm, makes entrances of the same level; ALL and LATE therefore contain what recall repairs of false alarms, beside what it brings at true returns.", ""] if reading == A.DETECTED else []),
                    *([MARK, ""] if back and reading == A.DETECTED else []),
                    *table(["arm", *(f"{s.upper()} {p}" for s, p in keys)], [[mark(a, back and reading == A.DETECTED), *(f"{mean([e[a][s][p] for e in E])} / {mean([e[a][s][EDGE(p)] for e in E])}{PUBLISHED * (a in A.PAPERS)}" for s, p in keys)] for a in names])]
            if back:
                places = ("EARLY", EDGE("EARLY"), "ALL", EDGE("ALL"))
                out += [f"{called(MAIN)} over each arm, MAE, geometric mean over streams with a 95 % interval over redraws of the same rows:", "", *table(["over", *places], [[mark(b, reading == A.DETECTED), *(against(E, MAIN, b, p) for p in places)] for b in names if b != MAIN]),
                        "The same over BRPC beside Flat, which has no history.  Where Flat / BRPC is about as small, the gap is not recall" + (": here it is the 2 % of particles that start anew in every batch." if reading == A.DETECTED else "."), "",
                        *table(["over", *(f"{n}, {p}" for p in ("EARLY", "ALL") for n in (f"{called(MAIN)} / BRPC", "Flat / BRPC"))], [[mark(b, reading == A.DETECTED), *(against(E, a, b, p) for p in ("EARLY", "ALL") for a in (MAIN, "Flat"))] for b in names if "BRPC" in b])]
            p = "EARLY" if back else "ALL"
            out += [f"MAE {p} by true level, min:", "", *table(["arm", *LEVELS], [[mark(a, back and reading == A.DETECTED), *(mean([e[a]["level"][v][p] for e in E]) for v in LEVELS)] for a in names])]
            found = [v for r in R for v in scores.matches(r, reading)]
            out += [f"Matches of {called(MAIN)} by the true level of the batch.  matched: share of the searches with an entrance within eps; wrong: weight on entrances of another level; top: share whose heaviest entrance is of another level; far: weighted distance in minutes.", ""]
            for where in ("EARLY", "FIRST", "ALL") if back else ("FIRST", "ALL"):
                out += [f"{where}:", "", *table(["level", "searches", "matched", "wrong", "top", "far"], matches([v for v in found if where in ("ALL", v["place"])]))]
            if reading == A.DETECTED:
                if back:
                    seen = [(k, r, t) for r in R for k, t in scores.alarms(r)]
                    arms = (("B-E", A.BRPC[1], A.DETECTED), ("B-E, given", A.BRPC[1], A.GIVEN), *((called(a), a, A.DETECTED) for a in ("Flat", MAIN, A.F52.POP)))
                    out += ["EARLY by what the detector of BRPC B-E did in the first two batches of a return, MAE, every return with equal weight.  immediate full: a full restart in the first; one batch late: in the second; delta-only: the first alarm resets the discrepancy and keeps theta, "
                            "which restarts no recall arm; neither batch: no alarm.  The last row is the EARLY of the table above.  A late or missing restart is part of BRPC and stays in its score; the rows show where its error comes from, and that Flat, without any history, has little of it.", "",
                            *table(["first alarm", "returns", *(n for n, *_ in arms)], [[name, len(q), *(mean([scores.head(r, reading_, a, t) for _, r, t in q]) for _, a, reading_ in arms)]
                                                                                       for name, q in [*((k, [v for v in seen if v[0] == k]) for k in scores.ALARMS), ("all returns", seen)]])]
                who = [(w, [r["restarts"][w] for r in R]) for w in R[0]["restarts"]]
                out += ["Restarts.  The recall arms restart with the full restarts of BRPC B-E; of POP a batch after the first with a chance of a change above one half counts.", "",
                        *table(["who", "restarts a stream", "true changes", "met within two batches"], [[w, *(f"{np.mean([scores.met(r, m)[i] for r, m in zip(R, v)]):.1f}" for i in range(3))] for w, v in [*who, ("BRPC B-E, full alone = the recall arms", [r["full"] for r in R])]])]
    return "\n".join(out) + "\n"
