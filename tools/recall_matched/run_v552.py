"""The runner of v5.52 (docs/notes/v552_spec.md, binding), v5.43's (tools/recall_direct/run_v543.py) without a choice and without a screening: its functions run here under this module's names (the last lines); what is written
below replaces v5.43's, everything else is the same code.

    python -m tools.recall_matched.run_v552 manifest --out FOLDER (--study | [--streams N --cells exact4,middle20 --batches N])
    python -m tools.recall_matched.run_v552 jobs PART --out FOLDER [--missing]
    python -m tools.recall_matched.run_v552 run JOB --out FOLDER [--study]
    python -m tools.recall_matched.run_v552 precheck

PARTS: test, one job a stream; report.
A test job that fails for good: FOLDER/dropped.txt, one job a line, written by hand by the specification's rule.  Such a job counts as ended, and the report leaves its seed out everywhere."""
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
from tools.recall_direct.run_v543 import R, U42, own, sha256, versions, write_bytes, write_json
from tools.recall_rivals import run_v548 as V48

from . import arms as A
from . import entrance as E
from . import fail, readings
from . import filters as F
from . import streams as S

ROOT = V43.ROOT
VERSION, SPEC, DIR, LAUNCHER = "v5.52", "docs/notes/v552_spec.md", "figs/recall/s52", "figs/recall/logs/s52_v552_run.sh"
CRITERIA = "docs/notes/v552_criteria.md"
PARTS, SINGLE, GIVEN = ("test", "report"), ("report",), ("streams", "cells", "batches")
RUNS = tuple(f"tools/recall_matched/{m}.py" for m in ("__init__", "streams", "entrance", "filters", "scores", "arms", "run_v552"))
SUMMARY = ("tools/recall_matched/readings.py", "tools/recall_matched/report.py", "tools/recall_direct/report.py")
RECORDS = (E.TUNED, CRITERIA)                             # in the key
imported = lambda: [f for f in own(V43.imported)() if not f.startswith("tools/recall_matched/")]
USED = tuple(sorted({*imported(), *V43.RUNS, *V48.RUNS, *V43.SUMMARY[:1]}))
COMMITTED = tuple(dict.fromkeys(("calib", "tools/recall_matched", *sorted({"/".join(f.split("/")[:2]) for f in USED}), LAUNCHER, SPEC, *RECORDS)))


def dropped(out) -> list:
    """The jobs given up, each a test job that has been tried and has no record."""
    f = Path(out) / "dropped.txt"
    names = f.read_text().split() if f.is_file() else []
    for n in names:
        if n not in jobs("test", V43.read_json(Path(out) / "manifest.json")["plan"]) or V43.ended(out, n) or not (Path(out) / f"{n}.txt").is_file():
            fail(f"dropped.txt: {n} is no test job that was tried and has no record")
    return names


def ended(out, name: str) -> bool:
    return V43.ended(out, name) or name in dropped(out)


def constants() -> dict:
    heads = {a: {k: v for k, v in vars(E.chosen(source, *w)).items()} for source in (A.DETECTOR, "given") for a, w in [(f"{source} {x}", (x if x != A.SIDE else A.MAIN, A.OTHER if x == A.SIDE else A.FORM, A.SETTING)) for x in A.FAMILY]}
    return dict(cells={c: list(v) for c, v in S.CELLS.items()}, classes=S.SCENES, streams=[S.STREAMS, S.FULL, S.SEGMENTS, S.REGIMES, S.SHORT, S.LONG, S.EARLY, S.MOVES, S.MILD, S.EARLIEST, S.RANGE, S.PATHS, S.NEAR, S.PAIRS, S.CLOSE, S.FAR], heads=heads, sigma=E.SIGMA,
                size=list(F.SIZE["A"]["ordinary"]), filter=F.Settings()._asdict(), noise=F.NOISE, parts=[F.F47.KNOWN, F.F47.NEW], limits=[readings.GAIN, readings.LOSS])


def precheck() -> None:
    me, plan, n = SimpleNamespace(SPEC=str(ROOT / SPEC)), launch({}, True), r"(\d+(?:\.\d+)?)"
    want = dict(plan=[S.SEGMENTS, S.REGIMES, 30, S.SHORT, S.LONG], test=[S.STREAMS, S.SEEDS[0], S.SEEDS[-1], S.FULL], trial=[S.TRIAL[0], S.TRIAL[-1]], rows=list(S.ROWS), moves=[*S.MOVES, S.MILD], near=[*S.NEAR[0], *S.NEAR[1]], alike=[S.CLOSE, S.FAR], setting=[*A.SETTING],
                limits=[readings.GAIN, readings.LOSS], jobs=[len(jobs("test", plan))])
    got = R.numbers_in(me, dict(plan=r"(\d+) segments of (\d+) regimes; a first visit has (\d+) batches, a return (\d+) to (\d+)", test=r"Test: (\d+) streams a cell, seeds (\d+)-(\d+); the first (\d+) have", trial=r"Development: (\d+)-(\d+)", rows=r"(\d+) and (\d+) rows a batch",
                moves=rf"by {n} to {n} along the path.*?`mild` by at most {n}", near=rf"{n} to {n} in a2 and {n} to {n} in a1", alike=rf"responses at most {n} apart and thetas at least {n}", setting=rf"eps {n}, beta {n}, m {n}", limits=rf"dynamic R <= {n}, static R <= {n}", jobs=r"(\d+) test jobs"))
    R.compare(me, {k: [round(float(x), 9) for x in v] for k, v in want.items()}, got)
    if f"detector {A.DETECTOR}, form {A.FORM}" not in Path(me.SPEC).read_text():
        fail("the specification names another detector or form")


def used() -> dict:
    """v5.42's search for earlier uses of a seed, with these numbers.  A number followed by eight hexadecimal digits is part of a digest, no seed."""
    turn = lambda p: re.compile(p.pattern.replace("44(?:[0-3]", "57(?:[0-3]").replace(r"(?!\d)", r"(?!\d|[0-9a-f]{8})"), p.flags)
    return own(U42.used, NAME=turn(U42.NAME), RECORD=turn(U42.RECORD), CODE=turn(U42.CODE), OWN=("tools/recall_matched", SPEC, LAUNCHER, LAUNCHER[:-2] + "log", DIR))()


def basis(given: dict, real: bool) -> dict:
    libs, plan = {k: metadata.version(k) for k in ("gpytorch", "linear-operator")}, launch(given, real)
    code = {"calib/**/*.py": R.code()["calib/**/*.py"], **{p: sha256(ROOT / p) for p in (*RUNS, *USED)}}
    b = json.loads(json.dumps(dict(study=VERSION, development=not real, given=given, plan=plan, constants=constants(), versions=dict(versions(), **libs), code=code, records={p: sha256(ROOT / p) for p in RECORDS}), default=str))
    return dict(b, key=hashlib.sha256(json.dumps(b, sort_keys=True).encode()).hexdigest())


def run(name: str, out, real: bool) -> dict:
    import torch
    torch.set_num_threads(1)
    t0, m = time.perf_counter(), read_manifest(out, real)
    plan = m["plan"]
    part = next((p for p in PARTS if name in jobs(p, plan)), None) or fail(f"{name}: not a job of this launch")
    if part == "report":
        miss = [n for n in jobs("test", plan) if not ended(out, n)]
        if miss:
            fail(f"report: {len(miss)} jobs of an earlier part are not there yet ({' '.join(miss[:3])})")
        from . import report
        for f in ("report.md", "report.json"):
            (Path(out) / f).unlink(missing_ok=True)
        r = report.make(out, m, {p: v for p, v in beside().items() if m["beside"].get(p) != v})
    else:
        u = jobs(part, plan)[name]
        r = A.test(S.make(u, real, plan["batches"]), u)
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
