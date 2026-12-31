"""The runner of v5.44 (docs/notes/v544_spec.md, binding), v5.43's (tools/recall_direct/run_v543.py) with this study's streams, arms and choice.  Its functions run here under this module's names (the last lines): what is
written below replaces v5.43's, everything else is the same code.

    python -m tools.recall_variance.run_v544 manifest --out FOLDER (--study | [--streams N --choice N --cells A10,B0x4 --batches N])
    python -m tools.recall_variance.run_v544 jobs PART --out FOLDER [--missing]
    python -m tools.recall_variance.run_v544 run JOB --out FOLDER [--study]
    python -m tools.recall_variance.run_v544 precheck

PARTS: levels, walk0, list1, walk1 .. list4, walk4, pick, test, report, as there.  The study needs v5.43's pick.json."""
from __future__ import annotations

import json
import re
import sys
import time
import types
from pathlib import Path
from types import SimpleNamespace

from tools.recall_direct import run_v543 as V43
from tools.recall_direct.run_v543 import R, U42, V40, common, ended, own, read_json, record, sha256, wide, write_bytes, write_json          # noqa: F401

from . import arms as A
from . import fail, readings
from . import streams as S
from . import walk

ROOT = V43.ROOT
VERSION, SPEC, DIR, LAUNCHER = "v5.44", "docs/notes/v544_spec.md", "figs/recall/s44", "figs/recall/logs/s44_v544_run.sh"
CHOSEN = "figs/recall/s43/pick.json"                     # v5.43's choice of BRPC's configurations, for the cells with the usual error
RUNS = tuple(f"tools/recall_variance/{m}.py" for m in ("__init__", "streams", "walk", "arms", "run_v544"))
SUMMARY = tuple(f"tools/recall_variance/{m}.py" for m in ("readings", "report"))
imported = own(V43.imported)
USED = tuple(sorted({f for f in imported() if not f.startswith("tools/recall_variance/")} | {*V43.RUNS, *V43.SUMMARY[:1]}))
COMMITTED = tuple(dict.fromkeys(("calib", "tools/recall_variance", *sorted({"/".join(f.split("/")[:2]) for f in USED}), LAUNCHER, SPEC)))


def constants() -> dict:
    return dict(cells={c: list(v) for c, v in S.CELLS.items()}, arms=A.ARMS, setting=[A.GOES, A.STICKS], size={f: list(z["ordinary"]) for f, z in A.SIZE.items()}, filter=A.Settings()._asdict(), grid=A.GRID, sure=A.SURE, most=A.MOST,
                streams=[S.LEVELS, S.VISITS, S.LENGTH, S.MOST, A.NOISE], sizes=S.SIZES, still=[S.STILL, S.AWAY], start={c: walk.start(c) for c in S.CELLS}, rounds=[walk.FULL, walk.ROUNDS], centres=[wide.CENTRES, wide.CLOSE], ladders=walk.LADDERS, again=A.A40.AGAIN)


def precheck() -> None:
    me, plan, n = SimpleNamespace(SPEC=str(ROOT / SPEC)), launch({}, True), r"(\d+(?:\.\d+)?)"
    ends = lambda v: [x for f in "AB" for x in (v[f][0], v[f][-1])]
    want = dict(plan=[S.LEVELS, S.VISITS, S.LENGTH, S.MOST, A.NOISE], test=[S.STREAMS, *ends(S.SEEDS)], choice=[S.CHOSEN, *ends(S.CHOICE)], trial=[S.TRIAL[0], S.TRIAL[-1]], grid=[len(A.GRID), round(A.GRID[-1] / A.GRID[0], 1)], still=[S.AWAY, S.STILL], most=[A.MOST],
                start=[len(walk.HELD), len(walk.start(S.FREE[0])), walk.FULL, walk.ROUNDS], bounds=[readings.BOUND, 100 * readings.NEAR - 100], jobs=[len(jobs(p, plan)) for p in ("levels", "walk0", "test")])
    got = R.numbers_in(me, dict(plan=rf"(\d+) levels x (\d+) visits x (\d+) batches x (\d+) rows, noise sd {n}", test=r"Test: (\d+) streams a cell, (\d+)-(\d+) for A and (\d+)-(\d+) for B", choice=r"For BRPC's choice: (\d+) streams a cell, (\d+)-(\d+) and (\d+)-(\d+)", trial=r"Development: (\d+)-(\d+)",
                grid=rf"(\d+) values from 1 to {n} times the noise variance", still=rf"theta \+- {n} .* within {n} of it", most=r"cap of (\d+) labels", start=r"from (\d+) configurations, .* from (\d+); (\d+) rounds, at most (\d+)", bounds=rf"below {n},.* within (\d+) %", jobs=r"(\d+) jobs of levels, (\d+) a round of the choice, (\d+) test jobs"))
    R.compare(me, {k: [float(x) for x in v] for k, v in want.items()}, got)


def used() -> dict:
    """v5.42's search for earlier uses of a seed, with these numbers."""
    turn = lambda p: re.compile(p.pattern.replace("44(?:[0-3]", "47(?:[0-3]"), p.flags)
    return own(U42.used, NAME=turn(U42.NAME), RECORD=turn(U42.RECORD), CODE=turn(U42.CODE), OWN=("tools/recall_variance", SPEC, LAUNCHER, LAUNCHER[:-2] + "log", DIR))()


# ------------------------------------------------------------------------------------------------------------ BRPC's choices
def tables(out, m: dict, rounds: int) -> dict:
    """{cell: {configuration: {reading: {stream: RMSE on ALL}}}} over walk0 .. walk`rounds`; nan for one that broke down."""
    got = {}
    for k in range(rounds + 1):
        due = record(out, f"list{k}", m)["due"] if k else None
        for name, u in jobs(f"walk{k}", m["plan"]).items():
            r = record(out, name, m)
            if r["unit"] != list(u) or list(r["rivals"]) != (due[u.cell] if k else walk.start(u.cell)):
                fail(f"{name}: not the runs of this job")
            for c, runs in r["rivals"].items():
                for kind, v in V40.rival_errors(runs, r["truth"], r["segments"]).items():
                    got.setdefault(u.cell, {}).setdefault(c, {}).setdefault(kind, {})[u.name] = float("nan") if runs[0]["broke"] else v["ALL"]
    return got


def listed(out, m: dict, k: int) -> dict:
    return dict(due={c: walk.due(c, t, k) for c, t in tables(out, m, k - 1).items()})


def picked(out, m: dict) -> dict:
    """{cell: {tuned, held: choose()}}; ends: what keeps a choice from lying inside its list; source: where it was made."""
    old, mine, cells, ends, source = read_json(ROOT / CHOSEN), tables(out, m, walk.ROUNDS), {}, {}, {}
    if old.get("development") is not False or old.get("version") != V43.VERSION:
        fail(f"{CHOSEN} is not v5.43's own choice")
    for c, t in mine.items():
        cells[c] = {k: walk.picked(k, t) for k in walk.kinds(c)}
        ends[c] = {k: walk.inside(k, v["winner"], t) for k, v in cells[c].items()}
        source[c] = {k: "here" for k in cells[c]}
        if "tuned" not in cells[c]:
            cells[c]["tuned"], ends[c]["tuned"], source[c]["tuned"] = old["cells"][c], old["ends"][c], f"v5.43 ({old['source'][c]})"
    return dict(cells=cells, ends=ends, source=source, tried={c: len(t) for c, t in mine.items()})


MAKERS = dict({f"list{k}": lambda out, m, k=k: listed(out, m, k) for k in range(1, walk.ROUNDS + 1)}, pick=picked)


def configs(choice: dict, cell: str) -> dict:
    return {a: V40.config_of(choice["cells"][cell][k]["winner"]) for a, k in ((A.RIVAL, "tuned"), (A.HELD, "held"))}


# ------------------------------------------------------------------------------------------------------------ jobs
def run(name: str, out, real: bool) -> dict:
    """v5.43's, with two configurations of BRPC for a test job."""
    import torch
    torch.set_num_threads(1)
    t0, m = time.perf_counter(), read_manifest(out, real)
    plan = m["plan"]
    part = next((p for p in PARTS if name in jobs(p, plan)), None) or fail(f"{name}: not a job of this launch")
    miss = [n for p in PARTS[:PARTS.index(part)] for n in jobs(p, plan) if not ended(out, n)]
    if miss:
        fail(f"{part}: {len(miss)} jobs of an earlier part are not there yet ({' '.join(miss[:3])})")
    if PARTS.index(part) <= PARTS.index("pick") and any(ended(out, n) for n in jobs("test", plan)):
        fail(f"{name}: test streams have run, the choice and what it rests on stay")
    if part == "report":
        from . import report
        for f in ("report.md", "report.json"):
            (Path(out) / f).unlink(missing_ok=True)
        r = report.make(out, m, {p: v for p, v in beside().items() if m["beside"].get(p) != v})
    elif part in MAKERS:
        r = MAKERS[part](out, m)
    elif part == "levels":
        r = dict(digests={S.Unit(*v).name: stream(S.Unit(*v), out, plan, real).digest for v in jobs(part, plan)[name]})
    else:
        u = jobs(part, plan)[name]
        st = stream(u, out, plan, real)
        if record(out, f"levels_{S.CELLS[u.cell].family}_{u.seed}", m)["digests"][u.name] != st.digest:
            fail(f"{u.name}: not the stream that was built first")
        if part == "test":
            r = dict(A.test(st, u, configs(fixed(out, m), u.cell)), pick=sha256(Path(out) / "pick.json"))
        else:
            k = int(part[4:])
            r = A.tried(st, u, record(out, f"list{k}", m)["due"][u.cell] if k else None)
    text, more = r.pop("markdown", None), [f for f in imported() if f not in USED and not f.startswith("tools/recall_variance/")]
    if more:
        fail(f"imported, but not in the manifest: {', '.join(more)}")
    r.update(version=VERSION, name=name, manifest=m["key"], development=m["development"], job_seconds=time.perf_counter() - t0)
    write_json(Path(out) / f"{name}.json", r)
    if text is not None:
        write_bytes(Path(out) / "report.md", text.encode())
    return r


del record                                               # v5.43's looks for v5.43's records: like every other function of its runner it is made anew here, with the names above in the place of its own
for _k, _v in list(vars(V43).items()):
    if _k not in globals():
        if isinstance(_v, types.FunctionType) and _v.__module__ == V43.__name__:
            _f = types.FunctionType(_v.__code__, globals(), _v.__name__, _v.__defaults__, _v.__closure__)
            _f.__kwdefaults__ = _v.__kwdefaults__
            _v = _f
        globals()[_k] = _v

if __name__ == "__main__":
    sys.exit(main())
