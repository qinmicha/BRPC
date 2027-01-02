"""BRPC, tuned: the paper's code as tools/recall_versus/rivals.py runs it, with 16384 particles and a configuration chosen for each cell, as in v5.53 (tools/recall_tunnel/arms.py: paper, run_v553.py: chosen), whose lines these are.

CHOICE: 12 configurations, then the neighbours of the best, v5.45's walk, at most ROUNDS times, on DRAWS, streams of development that nothing else reads, by this study's main score, theta MAE in the early revisit, geometric
mean over the draws.  The truth of the draws is used, which neither Entrance nor POP had for a cell.  The result is frozen in FROZEN before a stream of the study is built.  Changes are found by BRPC itself."""
from __future__ import annotations

import json
import math
from pathlib import Path

from tools.recall_fast.filters import own
from tools.recall_matched import scores
from tools.recall_queue import walk
from tools.recall_share import motion
from tools.recall_versus import rivals

from . import fail
from . import streams as S

TUNED, FROZEN = "BRPC, tuned", Path(__file__).with_name("brpc_choice.json")
DRAWS, ROUNDS, LARGE = range(60920, 60924), 4, "16384"
START = tuple(walk.BY_NAME[f"B-BRPC-F {LARGE} h {h:.2f} noise {q}"].name for q in ("running", "0.25", "0.35") for h in (0.05, 0.1, 0.2)) + tuple(f"C-BRPC-F {LARGE} noise {q}" for q in ("running", "0.25", "0.35"))


def run(st, name: str) -> dict:
    """theta: the mean of its posterior; its code gives no forecast"""
    c, at = walk.BY_NAME[name], []

    def step(calib, s, t):
        got = rivals.step(calib, s, t)
        at.extend([t] * (got[2] in rivals.P.THETA_RESTARTS and t > 0))
        return got
    with motion.walking(c.scale):
        r = own(rivals.run, step=step)(st, c, st.seed)
    return dict(theta=(r["theta"][:, 0] / r["mass"]).tolist(), restarts=at, broke=r["broke"], seconds=r["seconds"])


def early(st, theta) -> float:
    return scores.errors(dict(theta=theta, se=[0.0] * (len(theta) - 1)), st.theta[:, 0], scores.places(st.info["segments"], st.info["kinds"]))["mae"]["EARLY"]


def choose(cell: str, draws=DRAWS, batches: int = 0) -> dict:
    """{cell, draws, digests, table: the walk's, errors {configuration: [a number a draw]}, broke, seconds, winner}.  A configuration that broke down on a draw is out and is named."""
    sts = [S.make(cell, s, False, batches) for s in draws]
    table, errors, broke, seconds, k, todo = {}, {}, {}, 0.0, 0, list(START)
    while todo and k <= ROUNDS:
        for c in todo:
            runs = [run(st, c) for st in sts]
            errors[c], bad = [early(st, r["theta"]) for st, r in zip(sts, runs)], [st.seed for st, r in zip(sts, runs) if r["broke"]]
            seconds += sum(r["seconds"] for r in runs)
            if bad:
                broke[c] = bad
            table[c] = {"posterior mean": {"all draws": math.nan if bad else math.exp(sum(map(math.log, errors[c])) / len(sts))}}
        k += 1
        todo = [c for c in walk.due(table, k) if c not in table]
    return dict(cell=cell, draws=list(draws), digests=[st.digest for st in sts], table=table, errors=errors, broke=broke, seconds=seconds, rounds=k - 1, ended=not todo, winner=walk.picked(table)["winner"].rsplit(", ", 1)[0])


def freeze(chosen: list) -> dict:
    """What FROZEN holds, from a choice for every cell of part A on the intended draws"""
    got = {v["cell"]: v for v in chosen}
    if {*got} != {*S.CAUSES} or any(v["draws"] != list(DRAWS) or not {*START} <= {*v["table"]} or v["digests"] != [S.make(c, s, False).digest for s in DRAWS] for c, v in got.items()):
        fail("not a choice for every cell on the intended draws")
    return dict(arm=TUNED, score="theta MAE in the early revisit, geometric mean over the draws", draws=list(DRAWS), cells={c: dict(winner=got[c]["winner"], score=got[c]["table"][got[c]["winner"]]["posterior mean"]["all draws"], tried=len(got[c]["table"]), broke=got[c]["broke"], at_an_end=walk.inside(got[c]["winner"], got[c]["table"])) for c in S.CAUSES})


def frozen() -> dict:
    """{cell: the configuration}"""
    return {c: v["winner"] for c, v in json.loads(FROZEN.read_text())["cells"].items()} if FROZEN.is_file() else fail("BRPC has not been tuned")
