"""The runner of v5.47 (docs/notes/v547_spec.md, binding), v5.43's (tools/recall_direct/run_v543.py) with this study's streams, arms and choice.  Its functions run here under this module's names (the last lines): what
is written below replaces v5.43's, everything else is the same code.

    python -m tools.recall_forecast.run_v547 manifest --out FOLDER (--study | [--streams N --choice N --cells Dret,Enew --batches N])
    python -m tools.recall_forecast.run_v547 jobs PART --out FOLDER [--missing]
    python -m tools.recall_forecast.run_v547 run JOB --out FOLDER [--study]
    python -m tools.recall_forecast.run_v547 precheck

PARTS: levels, walk0, list1, walk1 .. list4, walk4, pick, test, report, as there; the walk goes by the CRPS of BRPC's forecasts, not by theta.  FOLDER/known keeps which thetas are identified and what is true of the
queue's products."""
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
from tools.recall_pop import pop
from tools.recall_pop import streams as S46
from tools.recall_queue import network, simulator, walk
from tools.recall_queue import streams as S45

from . import arms as A
from . import fail, filters, readings, rival, scores
from . import streams as S

ROOT = V43.ROOT
VERSION, SPEC, DIR, LAUNCHER = "v5.47", "docs/notes/v547_spec.md", "figs/recall/s47", "figs/recall/logs/s47_v547_run.sh"
RUNS = tuple(f"tools/recall_forecast/{m}.py" for m in ("__init__", "streams", "scores", "filters", "rival", "arms", "run_v547"))
SUMMARY = ("tools/recall_forecast/readings.py", "tools/recall_forecast/report.py", "tools/recall_direct/report.py")
imported = lambda: [f for f in own(V43.imported)() if not f.startswith("tools/recall_forecast/")]
USED = tuple(sorted({*imported(), *V43.RUNS, "tools/recall_queue/queue.c", *V43.SUMMARY[:1]}))
COMMITTED = tuple(dict.fromkeys(("calib", "tools/recall_forecast", *sorted({"/".join(f.split("/")[:2]) for f in USED}), LAUNCHER, SPEC)))


def constants() -> dict:
    return dict(cells={c: list(v) for c, v in S.CELLS.items()}, arms=A.ARMS, setting=[filters.GOES, filters.STICKS], size={f: list(z["ordinary"]) for f, z in filters.SIZE.items()}, repetitions={c: A.times(c) for c in S.CELLS}, filter=filters.Settings()._asdict(), least=pop.LEAST, parts=[filters.KNOWN, filters.NEW, filters.CLOUD, rival.COMPONENTS, rival.FRESH, *rival.KINDS, scores.TAIL],
                queue=[S45.PRODUCTS, S45.VISITS, S45.LENGTH, S45.ROWS, S45.NEAR, S45.RANGE, network.SCV, simulator.UNIT, list(simulator.LOWEST), list(simulator.HIGHEST), simulator.RATES, simulator.WARM, simulator.LENGTH, simulator.GRID, simulator.RUNS],
                others=[S46.LEVELS, S46.VISITS, S46.LENGTH, S46.ROWS, S46.SPREAD, S46.CENTRE, S46.PATIENCE, list(S46.S5.INSIDE), S46.S5.APART, filters.NOISE], start=A.START, rounds=[walk.FULL, walk.ROUNDS], centres=[wide.CENTRES, wide.CLOSE], ladders=walk.LADDERS, outside=A.OUTSIDE, again=A.A40.AGAIN)


def precheck() -> None:
    me, plan, n = SimpleNamespace(SPEC=str(ROOT / SPEC)), launch({}, True), r"(\d+(?:\.\d+)?)"
    ends = lambda v: [x for f in "DEAB" for x in (v[f][0], v[f][-1])]
    want = dict(queue=[S45.REGIMES, S45.LENGTH, S45.ROWS], others=[S46.REGIMES, S46.LENGTH, S46.ROWS], test=[S.STREAMS, *ends(S.SEEDS)], choice=[S.CHOSEN, *ends(S.CHOICE)], trial=[S.TRIAL[0], S.TRIAL[-1]], runs=[A.REPETITIONS, A.FEWER], parts=[filters.KNOWN, filters.NEW, filters.CLOUD, rival.COMPONENTS, rival.FRESH], start=[len(A.START), walk.FULL, walk.ROUNDS],
                limits=[readings.STEPS[1][1].upper, readings.LOSS], jobs=[len(jobs(p, plan)) for p in ("levels", "walk0", "test")])
    four = ", ".join([r"(\d+)-(\d+)"] * 4)
    got = R.numbers_in(me, dict(queue=r"queue: (\d+) regimes x (\d+) batches x (\d+) rows", others=r"Ac10, Bc10: (\d+) regimes x (\d+) batches x (\d+) rows", test=rf"Test: (\d+) streams a cell, {four}", choice=rf"For BRPC's choice: (\d+) streams a cell, {four}", trial=r"Development: (\d+)-(\d+)", runs=r"(\d+) runs, (\d+) in Enear",
                parts=r"(\d+) draws of known labels, (\d+) of each law of a new one, (\d+) of each stored cloud of `mix learned`; for BRPC (\d+), and (\d+) of a new expert", start=r"(\d+) configurations, then (\d+) rounds .* at most (\d+) rounds", limits=rf"(?s)upper end of POP / SW at most {n}\..*?whole interval lies above {n}\.", jobs=r"(\d+) jobs of levels, (\d+) a round of the choice, (\d+) test jobs"))
    R.compare(me, {k: [float(x) for x in v] for k, v in want.items()}, got)


def used() -> dict:
    """v5.42's search for earlier uses of a seed, with these numbers.  A number followed by eight hexadecimal digits is part of a digest, no seed."""
    turn = lambda p: re.compile(p.pattern.replace("44(?:[0-3]", "50(?:[0-3]").replace(r"(?!\d)", r"(?!\d|[0-9a-f]{8})"), p.flags)
    return own(U42.used, NAME=turn(U42.NAME), RECORD=turn(U42.RECORD), CODE=turn(U42.CODE), OWN=("tools/recall_forecast", SPEC, LAUNCHER, LAUNCHER[:-2] + "log", DIR))()


def basis(given: dict, real: bool) -> dict:
    """v5.43's without an earlier study's choice."""
    libs, plan = {k: metadata.version(k) for k in ("gpytorch", "linear-operator")}, launch(given, real)
    code = {"calib/**/*.py": R.code()["calib/**/*.py"], **{p: sha256(ROOT / p) for p in (*RUNS, *USED)}}
    b = json.loads(json.dumps(dict(study=VERSION, development=not real, given=given, plan=plan, constants=constants(), versions=dict(versions(), **libs), code=code)))
    return dict(b, key=hashlib.sha256(json.dumps(b, sort_keys=True).encode()).hexdigest())


def stream(u: S.Unit, out, plan: dict, real: bool):
    return S.cut(S.make(u, real, str(Path(out) / "known")), plan["batches"])


def tables(out, m: dict, rounds: int) -> dict:
    """{cell: {configuration: {form of the forecast: {stream: CRPS on ALL}}}} over walk0 .. walk`rounds`; nan for one that broke down."""
    got = {}
    for k in range(rounds + 1):
        due = record(out, f"list{k}", m)["due"] if k else None
        for name, u in jobs(f"walk{k}", m["plan"]).items():
            r = record(out, name, m)
            if r["unit"] != list(u) or list(r["rivals"]) != (due[u.cell] if k else list(A.START)):
                fail(f"{name}: not the runs of this job")
            for c, runs in r["rivals"].items():
                for kind in rival.KINDS:
                    got.setdefault(u.cell, {}).setdefault(c, {}).setdefault(kind, {})[u.name] = float("nan") if runs[0]["broke"] else scores.means([v["ahead"][kind] for v in runs], r["segments"])["crps"]["ALL"]
    return got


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
