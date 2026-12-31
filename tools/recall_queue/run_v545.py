"""The runner of v5.45 (docs/notes/v545_spec.md, binding), v5.43's (tools/recall_direct/run_v543.py) with this study's streams, arms and choice.  Its functions run here under this module's names (the last lines): what
is written below replaces v5.43's, everything else is the same code.

    python -m tools.recall_queue.run_v545 manifest --out FOLDER (--study | [--streams N --choice N --cells Dret,Enew --batches N])
    python -m tools.recall_queue.run_v545 jobs PART --out FOLDER [--missing]
    python -m tools.recall_queue.run_v545 run JOB --out FOLDER [--study]
    python -m tools.recall_queue.run_v545 precheck

PARTS: levels, walk0, list1, walk1 .. list4, walk4, pick, test, report, as there.  FOLDER/known keeps what is true of a product (simulator.py)."""
from __future__ import annotations

import hashlib
import json
import re
import sys
import types
from importlib import metadata
from pathlib import Path
from types import SimpleNamespace

from tools.recall_direct import run_v543 as V43
from tools.recall_direct.run_v543 import R, U42, V40, own, sha256, versions, wide

from . import arms as A
from . import fail, network, simulator                   # noqa: F401
from . import pop
from . import streams as S
from . import walk

ROOT = V43.ROOT
VERSION, SPEC, DIR, LAUNCHER = "v5.45", "docs/notes/v545_spec.md", "figs/recall/s45", "figs/recall/logs/s45_v545_run.sh"
RUNS = tuple(f"tools/recall_queue/{m}" for m in ("__init__.py", "network.py", "queue.c", "simulator.py", "streams.py", "pop.py", "walk.py", "arms.py", "run_v545.py"))
SUMMARY = ("tools/recall_queue/readings.py", "tools/recall_queue/report.py", "tools/recall_direct/report.py")
imported = lambda: [f for f in own(V43.imported)() if not f.startswith("tools/recall_queue/")]
USED = tuple(sorted({*imported(), *V43.RUNS, *V43.SUMMARY[:1]}))
COMMITTED = tuple(dict.fromkeys(("calib", "tools/recall_queue", *sorted({"/".join(f.split("/")[:2]) for f in USED}), LAUNCHER, SPEC)))


def constants() -> dict:
    return dict(cells={c: list(v) for c, v in S.CELLS.items()}, arms={c: [A.ARMS, A.large(c)] for c in S.CELLS}, setting=[A.GOES, A.STICKS, A.WORLD], size={k: list(v) for k, v in A.SIZE[A.WORLD].items()}, repetitions=[A.REPETITIONS, A.MORE], filter=A.Settings()._asdict(), large=A.LARGE,
                streams=[S.PRODUCTS, S.VISITS, S.LENGTH, S.ROWS, S.NEAR, S.RANGE, A.NOISE], network=[network.SCV, network.MEANS], units=[simulator.UNIT, list(simulator.LOWEST), list(simulator.HIGHEST), simulator.RATES, simulator.WARM, simulator.LENGTH],
                truth=[simulator.GRID, simulator.RUNS, simulator.PLACES], start=A.START, rounds=[walk.FULL, walk.ROUNDS], centres=[wide.CENTRES, wide.CLOSE], ladders=walk.LADDERS, outside=A.OUTSIDE, pop=[pop.SHARE, pop.LEAST], unit=[simulator.UNIT_SEED, simulator.UNIT_PRODUCTS, simulator.LOW, simulator.UNROUNDED], again=A.A40.AGAIN)


def precheck() -> None:
    me, plan, n = SimpleNamespace(SPEC=str(ROOT / SPEC)), launch({}, True), r"(\d+(?:\.\d+)?)"
    ends = lambda v: [x for f in "DE" for x in (v[f][0], v[f][-1])]
    want = dict(plan=[S.REGIMES, S.LENGTH, S.ROWS, S.CHANGES], test=[S.STREAMS, *ends(S.SEEDS)], choice=[S.CHOSEN, S.FEWER, *ends(S.CHOICE)], trial=[S.TRIAL[0], S.TRIAL[-1]], row=[simulator.WARM, simulator.LENGTH], rates=simulator.RATES, near=[S.NEAR], unit=[simulator.UNIT["D"], simulator.UNIT["E"]],
                top=simulator.HIGHEST, truth=[simulator.RUNS, simulator.GRID], runs=[A.REPETITIONS, A.MORE], start=[len(A.START), walk.FULL, walk.ROUNDS], jobs=[len(jobs(p, plan)) for p in ("levels", "walk0", "test")])
    got = R.numbers_in(me, dict(plan=r"(\d+) regimes x (\d+) batches x (\d+) rows, (\d+) changes", test=r"Test: (\d+) streams a cell, (\d+)-(\d+) for D and (\d+)-(\d+) for E", choice=r"For BRPC's choice: (\d+) streams a cell, (\d+) in near, (\d+)-(\d+) and (\d+)-(\d+)", trial=r"Development: (\d+)-(\d+)", row=r"(\d+) time units pass, then the visits that end within (\d+)",
                rates=rf"arrival rate, uniform on {n} to {n}", near=rf"any two {n} posterior sds of one visit apart", unit=rf"UNIT is {n} for D and {n} for E", top=rf"from 0\.2 to {n}, {n} and {n}", truth=r"from (\d+) runs at each of (\d+) arrival rates", runs=r"(\d+) ordinary runs, and (\d+) large one",
                start=r"(\d+) configurations, then (\d+) rounds .* at most (\d+) rounds", jobs=r"(\d+) jobs of levels, (\d+) a round of the choice, (\d+) test jobs"))
    R.compare(me, {k: [float(x) for x in v] for k, v in want.items()}, got)


def used() -> dict:
    """v5.42's search for earlier uses of a seed, with these numbers."""
    turn = lambda p: re.compile(p.pattern.replace("44(?:[0-3]", "48(?:[0-3]"), p.flags)
    return own(U42.used, NAME=turn(U42.NAME), RECORD=turn(U42.RECORD), CODE=turn(U42.CODE), OWN=("tools/recall_queue", SPEC, LAUNCHER, LAUNCHER[:-2] + "log", DIR))()


def basis(given: dict, real: bool) -> dict:
    """v5.43's without an earlier study's choice."""
    libs, plan = {k: metadata.version(k) for k in ("gpytorch", "linear-operator")}, launch(given, real)
    code = {"calib/**/*.py": R.code()["calib/**/*.py"], **{p: sha256(ROOT / p) for p in (*RUNS, *USED)}}
    b = json.loads(json.dumps(dict(study=VERSION, development=not real, given=given, plan=plan, constants=constants(), versions=dict(versions(), **libs), code=code)))
    return dict(b, key=hashlib.sha256(json.dumps(b, sort_keys=True).encode()).hexdigest())


def stream(u: S.Unit, out, plan: dict, real: bool):
    return S.cut(S.make(u, real, str(Path(out) / "known")), plan["batches"])


def picked(out, m: dict) -> dict:
    """{cell: walk.picked()}; ends: what keeps a choice from lying inside the list."""
    mine = tables(out, m, walk.ROUNDS)
    cells = {c: walk.picked(t) for c, t in mine.items()}
    return dict(cells=cells, ends={c: walk.inside(V40.config_of(t["winner"]), mine[c]) for c, t in cells.items()}, tried={c: len(t) for c, t in mine.items()})


MAKERS = dict({f"list{k}": lambda out, m, k=k: listed(out, m, k) for k in range(1, walk.ROUNDS + 1)}, pick=picked)

for _k, _v in list(vars(V43).items()):
    if _k not in globals():
        if isinstance(_v, types.FunctionType) and _v.__module__ == V43.__name__:
            _f = types.FunctionType(_v.__code__, globals(), _v.__name__, _v.__defaults__, _v.__closure__)
            _f.__kwdefaults__ = _v.__kwdefaults__
            _v = _f
        globals()[_k] = _v

if __name__ == "__main__":
    sys.exit(main())
