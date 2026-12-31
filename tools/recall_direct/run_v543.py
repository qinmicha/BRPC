"""The runner of v5.43 (docs/notes/v543_spec.md, binding).  Run from the repository root:

    python -m tools.recall_direct.run_v543 manifest --out FOLDER (--study | [--streams N --choice N --cells A10,Bd9 --batches N])
    python -m tools.recall_direct.run_v543 jobs PART --out FOLDER [--missing]
    python -m tools.recall_direct.run_v543 run JOB --out FOLDER [--study]          one job: FOLDER/JOB.json, written last: a job whose JSON exists has ended
    python -m tools.recall_direct.run_v543 precheck                                the constants of the code are the specification's

PARTS; a part starts when the one before is complete:
    levels          levels_A_46000: every stream of a seed is built once; which thetas are identified is kept in FOLDER/known, and the digests stand in the record
    walk0           BRPC's first list on its choice streams, walk0_A10_46200; list1, walk1 .. list4, walk4: the neighbours of the best (walk.py), and their runs;
                    from round 3 on nothing in a cell whose choice is inside its list
    pick            per cell BRPC's configuration for ALL; where v5.42 has chosen for the same cell, that one.  Written once
    test            test_A10_46000: all arms
    report          report.json, then report.md
THE MANIFEST is the freeze record, as in v5.42: its key covers streams, constants, the code that makes records, v5.42's choice, library versions; every job compares.  --study: committed files only, folder
figs/recall/s43.  Otherwise DEVELOPMENT, any folder outside the studies'."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import sys
import time
from importlib import metadata
from pathlib import Path
from types import SimpleNamespace
from typing import Dict

import numpy as np

from tools.recall_emulator.run_v519 import read_json, sha256, write_bytes, write_json
from tools.recall_explore import common, core
from tools.recall_fast import screened
from tools.recall_fast.filters import own
from tools.recall_nine import runner as R
from tools.recall_range.scores import errors
from tools.recall_refit.run_v520 import versions
from tools.recall_share import run_v540 as V40
from tools.recall_static.run_v528 import changed, ended
from tools.recall_switch import unused as U42
from tools.recall_switch import wide

from . import arms as A
from . import fail, readings
from . import streams as S
from . import walk

ROOT = Path(__file__).resolve().parents[2]
VERSION, SPEC, DIR, LAUNCHER = "v5.43", "docs/notes/v543_spec.md", "figs/recall/s43", "figs/recall/logs/s43_v543_run.sh"
CHOSEN = "figs/recall/s42/pick.json"                     # v5.42's choice of BRPC's configurations
SAME = dict(B10="S10", B4="S4", B0="S0", T4="T4", Bn1="S10", Bn3="S10")          # the cell of v5.40 whose choice serves: the same cell, or one that is the same to a method without a memory
RUNS = tuple(f"tools/recall_direct/{m}.py" for m in ("__init__", "streams", "walk", "arms", "run_v543"))
SUMMARY = tuple(f"tools/recall_direct/{m}.py" for m in ("readings", "report"))
WALKS = tuple(range(1, walk.ROUNDS + 1))
PARTS = ("levels", "walk0", *(p for k in WALKS for p in (f"list{k}", f"walk{k}")), "pick", "test", "report")
SINGLE = (*(f"list{k}" for k in WALKS), "pick", "report")
GIVEN = ("streams", "choice", "cells", "batches")
KINDS = dict(ordinary="runs", large="large")


def imported() -> list:
    """The other repository files, outside calib and this package, that this module's imports have loaded (all of them are in the key)."""
    files = {os.path.abspath(f) for m in list(sys.modules.values()) for f in [getattr(m, "__file__", None)] if f and f.endswith(".py") and os.path.isfile(f)}
    return [f for f in sorted(os.path.relpath(f, ROOT) for f in files if f.startswith(f"{ROOT}/")) if not f.startswith((".venv", "calib/", "tools/recall_direct/"))]


USED = tuple(imported())
COMMITTED = tuple(dict.fromkeys(("calib", "tools/recall_direct", *sorted({"/".join(f.split("/")[:2]) for f in USED}), LAUNCHER, SPEC)))


# ------------------------------------------------------------------------------------------------------------ streams and jobs
def launch(given: dict, real: bool) -> dict:
    if real and given:
        fail("the study has the specification's streams and settings")
    n, k, batches = (S.STREAMS, S.CHOSEN, 0) if real else (int(given.get(q) or d) for q, d in (("streams", 1), ("choice", 1), ("batches", 0)))
    cells = (given.get("cells") or ",".join(S.CELLS)).split(",")
    if not real and (not 1 <= n <= 8 or not 1 <= k <= 8 or not {*cells} <= {*S.CELLS} or batches < 0):
        fail("a development run: --streams and --choice are 1 to 8, the cells known")
    return dict(units=[list(u) for u in S.units(real, n) if u.cell in cells], choice=[list(u) for u in S.choice(real, k) if u.cell in cells], batches=batches)


def jobs(part: str, plan: dict) -> Dict[str, object]:
    """{name: unit} in the order they run."""
    if part in SINGLE:
        return {part: None}
    if part == "levels":
        out = {}
        for c, s in (*plan["choice"], *plan["units"]):
            out.setdefault(f"levels_{S.CELLS[c].family}_{s}", []).append((c, s))
        return out
    return {f"{part}_{u.name}": u for u in (S.Unit(*v) for v in plan["units" if part == "test" else "choice"])}


def stream(u: S.Unit, out, plan: dict, real: bool):
    return S.cut(screened.make(S, u, Path(out) / "known", real), plan["batches"])


# ------------------------------------------------------------------------------------------------------------ specification and manifest
def constants() -> dict:
    return dict(cells={c: list(v) for c, v in S.CELLS.items()}, arms={c: [A.arms(c), A.large(c)] for c in S.CELLS}, setting=[A.GOES, A.STICKS], size={f: {k: list(v) for k, v in z.items()} for f, z in A.SIZE.items()}, repetitions=[A.REPETITIONS, A.MORE],
                filter=A.Settings()._asdict(), large=A.LARGE, streams=[S.LEVELS, S.VISITS, S.LENGTH, S.MOST, A.NOISE], start=A.START, rounds=[walk.FULL, walk.ROUNDS], centres=[wide.CENTRES, wide.CLOSE], ladders=walk.LADDERS, same=SAME, again=A.A40.AGAIN)


def precheck() -> None:
    me, plan, n = SimpleNamespace(SPEC=str(ROOT / SPEC)), launch({}, True), r"(\d+(?:\.\d+)?)"
    want = dict(plan=[S.LEVELS, S.VISITS, S.LENGTH, A.NOISE], fewer=[S.FEWER], test=[S.STREAMS, S.SEEDS["A"][0], S.SEEDS["A"][-1], S.SEEDS["B"][0], S.SEEDS["B"][-1]], choice=[S.CHOSEN, S.CHOICE["A"][0], S.CHOICE["A"][-1], S.CHOICE["B"][0], S.CHOICE["B"][-1]], trial=[S.TRIAL[0], S.TRIAL[-1]],
                runs=[A.REPETITIONS, A.MORE], start=[len(A.START), walk.FULL, walk.ROUNDS], drift=[S.CELLS["Ad3"].drift, S.CELLS["Ad9"].drift], steps=[len(readings.STEPS)], jobs=[len(jobs(p, plan)) for p in ("levels", "walk0", "test")])
    got = R.numbers_in(me, dict(plan=rf"(\d+) levels x (\d+) visits x (\d+) batches, noise sd {n}", test=r"Test: (\d+) streams a cell, (\d+)-(\d+) for A and (\d+)-(\d+) for B", choice=r"For BRPC's choice: (\d+) streams a cell, (\d+)-(\d+) and (\d+)-(\d+)", trial=r"Development: (\d+)-(\d+)", fewer=r"in T4 and the attacking cells the first (\d+)",
                runs=r"(\d+) ordinary runs, and (\d+) large one", start=r"(\d+) configurations, then (\d+) rounds .* at most (\d+) rounds", drift=rf"k = {n} and {n} posterior sds", steps=r"(\d+) steps in a fixed order", jobs=r"(\d+) jobs of levels, (\d+) a round of the choice, (\d+) test jobs"))
    R.compare(me, {k: [float(x) for x in v] for k, v in want.items()}, got)


def used() -> dict:
    """v5.42's search for earlier uses of a seed, with these numbers."""
    turn = lambda p: re.compile(p.pattern.replace("44(?:[0-3]", "46(?:[0-3]"), p.flags)
    mine = ("tools/recall_direct", SPEC, LAUNCHER, LAUNCHER[:-2] + "log", DIR)
    return own(U42.used, NAME=turn(U42.NAME), RECORD=turn(U42.RECORD), CODE=turn(U42.CODE), OWN=mine)()


def basis(given: dict, real: bool) -> dict:
    libs, plan = {k: metadata.version(k) for k in ("gpytorch", "linear-operator")}, launch(given, real)
    code = {"calib/**/*.py": R.code()["calib/**/*.py"], **{p: sha256(ROOT / p) for p in (*RUNS, *USED)}}
    b = json.loads(json.dumps(dict(study=VERSION, development=not real, given=given, plan=plan, constants=constants(), versions=dict(versions(), **libs), code=code, records={CHOSEN: sha256(ROOT / CHOSEN)})))
    return dict(b, key=hashlib.sha256(json.dumps(b, sort_keys=True).encode()).hexdigest())


def beside() -> Dict[str, str]:
    return {p: sha256(ROOT / p) for p in (SPEC, LAUNCHER, *SUMMARY)}


def check_launch(out, real: bool) -> None:
    if not real:
        inside = [d for d in (f"figs/recall/s{n}" for n in range(1, 60)) if common.in_folder(out, str(ROOT / d))]
        if inside:
            fail(f"a development run may not write to {inside[0]} or inside it")
        return
    if os.path.realpath(out) != os.path.realpath(ROOT / DIR):
        fail(f"the study writes to {DIR} only")
    bad = R.uncommitted(ROOT, COMMITTED)
    if bad:
        fail("the study runs only from committed files: " + "; ".join(bad[:6]) + " ..." * (len(bad) > 6))


def make_manifest(out, given: dict, real: bool) -> dict:
    """Writes the manifest, or checks that the one there is this launch's."""
    m, f = basis(given, real), Path(out) / "manifest.json"
    if f.is_file():
        old = read_json(f)
        diff = changed(old, m)
        if diff:
            fail(f"{f} is the manifest of other runs (different: {', '.join(diff[:8])}); records of two versions are not mixed{R.advice(diff)}")
        return old
    if real:
        r = used()
        if r["used"]:
            fail(f"seeds of the study have been used: {'; '.join(r['used'][:6])}")
        m.update(search=r)
    m.update(commit=core.git("rev-parse", "HEAD"), beside=beside(), jobs=[n for p in PARTS for n in jobs(p, m["plan"])])
    write_json(f, m)
    return m


def read_manifest(out, real: bool) -> dict:
    m = read_json(Path(out) / "manifest.json")
    if m.get("study") != VERSION or m.get("development") is not (not real):
        fail(f"{out}/manifest.json is not that of a {'study' if real else 'development'} folder of {VERSION}")
    diff = changed(m, basis(m["given"], real))
    if diff:
        fail(f"{out}/manifest.json: changed since the launch: {', '.join(diff[:8])}; records of two versions are not mixed{R.advice(diff)}")
    return m


def record(out, name: str, m: dict) -> dict:
    r = read_json(Path(out) / f"{name}.json")
    if (r.get("name"), r.get("manifest"), r.get("version")) != (name, m["key"], VERSION):
        fail(f"{name}.json is not that job of this launch")
    return r


# ------------------------------------------------------------------------------------------------------------ BRPC's choice
def tables(out, m: dict, rounds: int) -> dict:
    """{cell: {configuration: {reading: {stream: RMSE on ALL}}}} over walk0 .. walk`rounds`; nan for one that broke down."""
    got = {}
    for k in range(rounds + 1):
        due = record(out, f"list{k}", m)["due"] if k else None
        for name, u in jobs(f"walk{k}", m["plan"]).items():
            r = record(out, name, m)
            if r["unit"] != list(u) or list(r["rivals"]) != (due[u.cell] if k else list(A.START)):
                fail(f"{name}: not the runs of this job")
            for c, runs in r["rivals"].items():
                e = {kind: v["ALL"] for kind, v in V40.rival_errors(runs, r["truth"], r["segments"]).items()}
                for kind, v in e.items():
                    got.setdefault(u.cell, {}).setdefault(c, {}).setdefault(kind, {})[u.name] = float("nan") if runs[0]["broke"] else v
    return got


def listed(out, m: dict, k: int) -> dict:
    return dict(due={c: walk.due(t, k) for c, t in tables(out, m, k - 1).items()})


def picked(out, m: dict) -> dict:
    """{cell: choose()}; ends: what keeps a choice from lying inside the list; from: where it was chosen."""
    old, mine = read_json(ROOT / CHOSEN), tables(out, m, walk.ROUNDS)
    cells, ends = {c: walk.picked(t) for c, t in mine.items()}, {}
    for c, t in cells.items():
        ends[c] = walk.inside(V40.config_of(t["winner"]), mine[c])
    for c, s in SAME.items():
        cells[c], ends[c] = old["cells"][s]["ALL"], old["ends"][s]["ALL"]
    return dict(cells=cells, ends=ends, source={c: f"v5.42, {SAME[c]}" if c in SAME else "here" for c in cells}, tried={c: len(t) for c, t in mine.items()})


MAKERS = dict({f"list{k}": lambda out, m, k=k: listed(out, m, k) for k in WALKS}, pick=picked)


def fixed(out, m: dict) -> dict:
    """The choice, after a check that it is what its records give."""
    made, again = record(out, "pick", m), json.loads(json.dumps(picked(out, m)))
    if any(made.get(k) != v for k, v in again.items()):
        fail("pick.json is not the choice that these records give")
    return made


# ------------------------------------------------------------------------------------------------------------ jobs
def run(name: str, out, real: bool) -> dict:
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
            r = dict(A.test(st, u, V40.config_of(fixed(out, m)["cells"][u.cell]["winner"])), pick=sha256(Path(out) / "pick.json"))
        else:
            k = int(part[4:])
            r = A.tried(st, u, record(out, f"list{k}", m)["due"][u.cell] if k else A.START)
    text, more = r.pop("markdown", None), [f for f in imported() if f not in USED]
    if more:
        fail(f"imported, but not in the manifest: {', '.join(more)}")
    r.update(version=VERSION, name=name, manifest=m["key"], development=m["development"], job_seconds=time.perf_counter() - t0)
    write_json(Path(out) / f"{name}.json", r)
    if text is not None:
        write_bytes(Path(out) / "report.md", text.encode())
    return r


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=("manifest", "jobs", "run", "precheck"))
    ap.add_argument("name", nargs="?")
    ap.add_argument("--out")
    for k in ("study", "missing"):
        ap.add_argument(f"--{k}", action="store_true")
    for k in GIVEN:
        ap.add_argument(f"--{k}")
    a = ap.parse_args(argv)
    if a.cmd != "precheck" and not a.out:
        fail("--out is missing")
    if a.cmd in ("manifest", "run"):
        check_launch(a.out, a.study)
    if a.cmd in ("manifest", "precheck"):
        precheck()
    if a.cmd == "manifest":
        m = make_manifest(a.out, {k: getattr(a, k) for k in GIVEN if getattr(a, k) is not None}, a.study)
        print(f"{a.out}/manifest.json: {len(m['jobs'])} jobs, key {m['key'][:12]}")
    elif a.cmd == "jobs":
        print("\n".join(n for n in jobs(a.name, read_json(Path(a.out) / "manifest.json")["plan"]) if not (a.missing and ended(a.out, n))))
    elif a.cmd == "run":
        r = run(a.name, a.out, a.study)
        print(f"{VERSION}: {a.name}, {r['job_seconds']:.1f} s")                  # never a result
    return 0


if __name__ == "__main__":
    sys.exit(main())
