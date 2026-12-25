"""The stages of v5.22, their runs and their jobs (docs/notes/v522_spec.md, binding, fourth amendment).  Functions of the plan of a launch (run_v522.launch) and of finished
records; everything here is in the key of the runs.

STAGES.  1 and 2 are the study.  In both the change points are given to nobody: ours is free and free-q (the grid beside them, a numerical reference), and the paper's methods run
with their own detectors, as published, with prior [1, 30], and that with noise 0.10 and with adaptive noise.  PAPER and MODE0; P20 and R4 with the first split of every stream seed.
    1   A and Ac; besides, the other settings of the methods' detectors; particle seeds 0-9 on PAPER and MODE0
    2   A and Ac again and the five ensembles (every fourth, starting with the first); particle seeds 0-2; no other settings
    3   the full design of the specification before that amendment: all ensembles, given boundaries, the replay of alarms, R20 and P4.  Development launches alone: the study needs a
        new amendment for it, which names the cells
On MODE0 the methods run as published and with prior [1, 30], in every stage (second amendment).

A PLAN: stage; plant (the plant's responses or artificial ones); units; arms; methods; ensembles, and all_cells, those that have all cells; tables: is there anything to compare?"""
from __future__ import annotations

from pathlib import Path
from typing import Dict, List

from tools.recall_emulator.run_v519 import read_json

from . import methods as M
from . import streams as S
from .emulators import A, AC, fail

STUDY, VERSION, SPEC, DIR = "v522", "v5.22 two emulators", "docs/notes/v522_spec.md", "figs/recall/s22"
PARTS = ("ours", "ends", "settings", "drift", "cells", "summary")
GROUP = {"RRA": 1, "B-E": 2, "C-E": 10}                  # ensembles per job
LONG = ("P4", "R4", "PAPER", S.DRIFT, "P20", "R20")      # the longest runs first
EVERY = 4                                                # of the ensembles, starting with the first
FIRST = {"P20": 1, "R4": 1, "R20": 0, "P4": 0}           # splits per stream seed in stages 1 and 2
STAGES = {1: dict(splits=FIRST, particles=10, ensembles=None, settings=(A, AC)),
          2: dict(splits=FIRST, particles=3, ensembles="five", settings=()),
          3: dict(splits=S.SPLITS, particles=10, ensembles="all", settings=(A,))}
RUN = (1, 2)                                             # the stages of the study
ENDS, REST = ("published",), ("prior", "prior fixed", "prior matched")                      # of stages 1 and 2


def folder(out, stage: int) -> Path:
    """The folder of a stage beside that of another one."""
    return Path(out).parent / f"stage{stage}"


def units(plan: dict) -> List[S.Unit]:
    return [S.Unit(*u) for u in plan["units"]]


def cells(part: str, method: str, stage: int) -> tuple:
    """The configurations of a method in a part."""
    return dict(ends=ENDS if stage in RUN else M.ENDPOINTS, settings=tuple(M.SETTINGS[method]) if STAGES[stage]["settings"] else (), drift=M.DRIFTING,
                cells=REST if stage in RUN else M.OTHERS)[part]


def groups(plan: dict, method: str, part: str) -> Dict[str, list]:
    """{name of the group: emulators} in the order they are run: A and Ac first, then the ensembles that have all cells, then the others."""
    if part == "settings":
        who = STAGES[plan["stage"]]["settings"]
        return {"A": list(who)} if who else {}
    five = plan["all_cells"]
    order = [*five, *(e for e in plan["ensembles"] if e not in five)] if part == "ends" else five
    k = GROUP[method]
    return {"A": [A, AC], **{order[i].replace(" ", ""): order[i:i + k] for i in range(0, len(order), k)}}


def jobs(part: str, plan: dict) -> List[str]:
    if part == "ours":
        return [f"ours_{u.name}" for u in units(plan)]
    if part == "summary":
        return [part]
    out = []
    for method in sorted(plan["methods"], key=list(GROUP).index):
        for i, name in enumerate(groups(plan, method, part)):
            for u in (u for u in units(plan) if (u.arm == S.DRIFT) == (part == "drift")):
                share = (i - 1) * GROUP[method] if i else -1                  # A first; then all methods at about the same ensemble
                out.append((share, list(GROUP).index(method), LONG.index(u.arm), f"{part}_{method}_{u.name}_{name}"))
    return [v[-1] for v in sorted(out, key=lambda v: v[:3])]


def job_of(name: str, plan: dict) -> tuple:
    """(part, method, unit, emulators) of a job of the paper's methods."""
    part, method, rest = name.split("_", 2)
    run, group = rest.rsplit("_", 1)
    (u,) = [u for u in units(plan) if u.name == run]
    return part, method, u, groups(plan, method, part)[group]


def own_record(out, name: str, m: dict) -> dict:
    """The record of a finished job of the launch with the manifest m."""
    r = read_json(Path(out) / f"{name}.json")
    bad = [k for k, v in dict(name=name, manifest=m["key"], development=m["development"], version=VERSION).items() if r.get(k) != v]
    if bad:
        fail(f"{name}.json is not that job of this launch ({', '.join(bad)})")
    return r
