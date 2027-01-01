"""The runner of v5.48 (docs/notes/v548_spec.md, binding), v5.43's (tools/recall_direct/run_v543.py) without a choice: nothing is tuned.  Its functions run here under this module's names (the last lines): what is written
below replaces v5.43's, everything else is the same code.

    python -m tools.recall_rivals.run_v548 manifest --out FOLDER (--study | [--streams N --cells Ac0,Dc10 --batches N])
    python -m tools.recall_rivals.run_v548 jobs PART --out FOLDER [--missing]
    python -m tools.recall_rivals.run_v548 run JOB --out FOLDER [--study]
    python -m tools.recall_rivals.run_v548 precheck

PARTS: levels, every stream of a seed is built once, FOLDER/known keeps which thetas are identified and what is true of the queue's products; test; report."""
from __future__ import annotations

import hashlib
import json
import re
import sys
import time
import types
from importlib import metadata
from pathlib import Path
from types import SimpleNamespace

from tools.recall_direct import run_v543 as V43
from tools.recall_direct.run_v543 import R, U42, ended, own, sha256, versions, write_bytes, write_json
from tools.recall_pop import pop
from tools.recall_pop import streams as S46
from tools.recall_queue import network, simulator
from tools.recall_switch import switch

from . import arms as A
from . import fail, models, readings
from . import streams as S

ROOT = V43.ROOT
VERSION, SPEC, DIR, LAUNCHER = "v5.48", "docs/notes/v548_spec.md", "figs/recall/s48", "figs/recall/logs/s48_v548_run.sh"
PARTS, SINGLE, GIVEN = ("levels", "test", "report"), ("report",), ("streams", "cells", "batches")
RUNS = tuple(f"tools/recall_rivals/{m}.py" for m in ("__init__", "streams", "models", "arms", "run_v548"))
SUMMARY = ("tools/recall_rivals/readings.py", "tools/recall_rivals/report.py", "tools/recall_direct/report.py")
imported = lambda: [f for f in own(V43.imported)() if not f.startswith("tools/recall_rivals/")]
USED = tuple(sorted({*imported(), *V43.RUNS, "tools/recall_queue/queue.c", *V43.SUMMARY[:1]}))
COMMITTED = tuple(dict.fromkeys(("calib", "tools/recall_rivals", *sorted({"/".join(f.split("/")[:2]) for f in USED}), LAUNCHER, SPEC)))


def constants() -> dict:
    return dict(cells={c: list(v) for c, v in S.CELLS.items()}, arms={a: list(v) for a, v in models.ARMS.items()}, grid=switch.GRID, hazard=[switch.ONE, switch.FIRST], most=switch.MOST, size={f: list(z["ordinary"]) for f, z in A.SIZE.items()}, repetitions=A.REPETITIONS, filter=A.Settings()._asdict(), least=pop.LEAST,
                streams=[S46.LEVELS, S46.VISITS, S46.LENGTH, S46.ROWS, S46.SPREAD, S46.CENTRE, S46.PATIENCE, list(S46.S5.INSIDE), S46.S5.APART, A.NOISE], queue=[network.SCV["D"], simulator.UNIT["D"], list(simulator.LOWEST), list(simulator.HIGHEST), simulator.RATES, simulator.WARM, simulator.LENGTH])


def precheck() -> None:
    me, plan, n = SimpleNamespace(SPEC=str(ROOT / SPEC)), launch({}, True), r"(\d+(?:\.\d+)?)"
    A_, B_ = (A.SIZE[f]["ordinary"] for f in "AB")
    (_, two), (_, three) = readings.STEPS[1:]
    want = dict(plan=[S46.REGIMES, S46.LENGTH, S46.ROWS, S46.CHANGES], test=[S.STREAMS, *(x for f in "ABD" for x in (S.SEEDS[f][0], S.SEEDS[f][-1]))], trial=[S.TRIAL[0], S.TRIAL[-1]], runs=[A.REPETITIONS], spread=[S46.SPREAD / S46.BOX], hazard=[switch.ONE, switch.FIRST - switch.ONE],
                size=[A_.histories, B_.histories, A_.points, B_.points, A_.tries, B_.tries], gamma=[min(models.GAMMAS), max(models.GAMMAS)], limits=[two[0].most, two[1].upper, three[0].upper, readings.LOSS], jobs=[len(jobs(p, plan)) for p in ("levels", "test")])
    pair = r"(\d+)-(\d+)"
    got = R.numbers_in(me, dict(plan=r"(\d+) regimes x (\d+) batches x (\d+) rows, (\d+) changes", test=rf"Test: (\d+) streams a cell, {pair} for A, {pair} for B, {pair} for D", trial=r"Development: (\d+)-(\d+)", runs=r"(\d+) runs an arm", spread=rf"sd {n} of the box's side", hazard=r"Beta\((\d+), (\d+)\)",
                size=r"(\d+) or (\d+) histories, (\d+) or (\d+) points a cloud, (\d+) or (\d+) places", gamma=rf"gamma is learned on five values from {n} to {n}", limits=rf"(?s)\(2\) .*?at most {n}.*?at most {n}.*?\(3\) .*?at most {n}.*?whole interval lies above {n}\.", jobs=r"(\d+) jobs of levels, (\d+) test jobs"))
    R.compare(me, {k: [float(x) for x in v] for k, v in want.items()}, got)


def used() -> dict:
    """v5.42's search for earlier uses of a seed, with these numbers.  A number followed by eight hexadecimal digits is part of a digest, no seed."""
    turn = lambda p: re.compile(p.pattern.replace("44(?:[0-3]", "51(?:[0-3]").replace(r"(?!\d)", r"(?!\d|[0-9a-f]{8})"), p.flags)
    return own(U42.used, NAME=turn(U42.NAME), RECORD=turn(U42.RECORD), CODE=turn(U42.CODE), OWN=("tools/recall_rivals", SPEC, LAUNCHER, LAUNCHER[:-2] + "log", DIR))()


def basis(given: dict, real: bool) -> dict:
    """v5.43's without an earlier study's choice."""
    libs, plan = {k: metadata.version(k) for k in ("gpytorch", "linear-operator")}, launch(given, real)
    code = {"calib/**/*.py": R.code()["calib/**/*.py"], **{p: sha256(ROOT / p) for p in (*RUNS, *USED)}}
    b = json.loads(json.dumps(dict(study=VERSION, development=not real, given=given, plan=plan, constants=constants(), versions=dict(versions(), **libs), code=code)))
    return dict(b, key=hashlib.sha256(json.dumps(b, sort_keys=True).encode()).hexdigest())


def stream(u: S.Unit, out, plan: dict, real: bool):
    return S.cut(S.make(u, real, str(Path(out) / "known")), plan["batches"])


def run(name: str, out, real: bool) -> dict:
    t0, m = time.perf_counter(), read_manifest(out, real)
    plan = m["plan"]
    part = next((p for p in PARTS if name in jobs(p, plan)), None) or fail(f"{name}: not a job of this launch")
    miss = [n for p in PARTS[:PARTS.index(part)] for n in jobs(p, plan) if not ended(out, n)]
    if miss:
        fail(f"{part}: {len(miss)} jobs of an earlier part are not there yet ({' '.join(miss[:3])})")
    if part == "levels" and any(ended(out, n) for n in jobs("test", plan)):
        fail(f"{name}: test streams have run, what they rest on stays")
    if part == "report":
        from . import report
        for f in ("report.md", "report.json"):
            (Path(out) / f).unlink(missing_ok=True)
        r = report.make(out, m, {p: v for p, v in beside().items() if m["beside"].get(p) != v})
    elif part == "levels":
        r = dict(digests={S.Unit(*v).name: stream(S.Unit(*v), out, plan, real).digest for v in jobs(part, plan)[name]})
    else:
        u = jobs(part, plan)[name]
        st = stream(u, out, plan, real)
        if record(out, f"levels_{S.CELLS[u.cell].family}_{u.seed}", m)["digests"][u.name] != st.digest:
            fail(f"{u.name}: not the stream that was built first")
        r = A.test(st, u)
    text, more = r.pop("markdown", None), [f for f in imported() if f not in USED]
    if more:
        fail(f"imported, but not in the manifest: {', '.join(more)}")
    r.update(version=VERSION, name=name, manifest=m["key"], development=m["development"], job_seconds=time.perf_counter() - t0)
    write_json(Path(out) / f"{name}.json", r)
    if text is not None:
        write_bytes(Path(out) / "report.md", text.encode())
    return r


for _k, _v in list(vars(V43).items()):
    if _k not in globals():
        if isinstance(_v, types.FunctionType) and _v.__module__ == V43.__name__:
            _f = types.FunctionType(_v.__code__, globals(), _v.__name__, _v.__defaults__, _v.__closure__)
            _f.__kwdefaults__ = _v.__kwdefaults__
            _v = _f
        globals()[_k] = _v

if __name__ == "__main__":
    sys.exit(main())
