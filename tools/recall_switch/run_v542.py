"""The runner of v5.42 (docs/notes/v542_spec.md, binding).  Run from the repository root:

    python -m tools.recall_switch.run_v542 manifest --out FOLDER (--study | --old FOLDER [--streams N --choice N --cells A10,B10 --wide N --batches N])
    python -m tools.recall_switch.run_v542 jobs PART --out FOLDER [--missing]
    python -m tools.recall_switch.run_v542 run JOB --out FOLDER [--study]          one job: FOLDER/JOB.json, written last: a job whose JSON exists has ended
    python -m tools.recall_switch.run_v542 precheck                                the constants of the code are the specification's

PARTS; a part starts when the one before is complete:
    list1, walk1 .. list3, walk3   part B, on v5.40's choice streams: which configurations of the paper's code a round of the walk needs in every cell (wide.py), and their runs, walk1_S4_40200
    finals, final   the configurations with a second repetition, and those runs
    pick            per cell of v5.40, for RET and for ALL, the configuration with the lowest geometric mean over both repetitions.  Written once
    wide            wide_S4_40000: the choice on v5.40's test streams; one that v5.40 ran itself is read from its records
    levels          part A: levels_A_44000, the thetas of a seed's levels, which its cells share
    choice          choice_A10_44200, every setting of the switching filter on a stream that is there for the choice alone
    setting         per cell the setting with the lowest geometric mean RMSE on ALL.  Written once
    test            test_A10_44000: our three arms and the switching filter with that setting
    report          report.json, then report.md

THE MANIFEST is the freeze record.  Its key covers what a RECORD depends on: streams, constants, the code that makes records (RUNS, what it imports of the other packages, calib), v5.40's records, library
versions.  Every job makes it again and compares.  The specification, the launcher and what only reads records (SUMMARY) have their digests beside the key; the report names every one that has changed since.
--study: committed files only, folder figs/recall/s42, the study's streams, v5.40's own folder.  Otherwise DEVELOPMENT, any folder outside the studies', and a development folder of v5.40 (--old)."""
from __future__ import annotations

import argparse
import contextlib
import hashlib
import json
import os
import sys
import time
from importlib import metadata
from pathlib import Path
from types import SimpleNamespace
from typing import Dict, List

import numpy as np

from tools.recall_emulator.run_v519 import read_json, sha256, write_bytes, write_json
from tools.recall_explore import common, core
from tools.recall_nine import runner as R
from tools.recall_noise import filters
from tools.recall_range.scores import errors
from tools.recall_refit.run_v520 import versions
from tools.recall_several.readings import choose
from tools.recall_share import arms as A40
from tools.recall_share import run_v540 as V40
from tools.recall_share import streams as S40
from tools.recall_static.run_v528 import changed, ended

from . import arms as A
from . import breakeven, fail, readings, unused, wide
from . import streams as S
from . import switch as W

ROOT = Path(__file__).resolve().parents[2]
VERSION, SPEC, DIR, OLD, LAUNCHER = "v5.42", "docs/notes/v542_spec.md", "figs/recall/s42", "figs/recall/s40", "figs/recall/logs/s42_v542_run.sh"
RUNS = tuple(f"tools/recall_switch/{m}.py" for m in ("__init__", "streams", "switch", "wide", "breakeven", "arms", "unused", "run_v542"))
SUMMARY = tuple(f"tools/recall_switch/{m}.py" for m in ("readings", "report"))
FOLDERS = tuple(f"figs/recall/s{n}" for n in range(1, 60))
WALKS = tuple(range(1, wide.ROUNDS + 1))
PARTS = (*(p for k in WALKS for p in (f"list{k}", f"walk{k}")), "finals", "final", "pick", "wide", "levels", "choice", "setting", "test", "report")
SINGLE = (*(f"list{k}" for k in WALKS), "finals", "pick", "setting", "report")
GIVEN = ("old", "streams", "choice", "cells", "wide", "batches")
KEYS = ("runs", "large")


def imported() -> List[str]:
    """The other repository files, outside calib and this package, that this module's imports have loaded (all of them are in the key)."""
    files = {os.path.abspath(f) for m in list(sys.modules.values()) for f in [getattr(m, "__file__", None)] if f and f.endswith(".py") and os.path.isfile(f)}
    inside = sorted(os.path.relpath(f, ROOT) for f in files if f.startswith(f"{ROOT}/"))
    return [f for f in inside if not f.startswith((".venv", "calib/", "tools/recall_switch/"))]


USED = tuple(imported())
COMMITTED = tuple(dict.fromkeys(("calib", "tools/recall_switch", *sorted({"/".join(f.split("/")[:2]) for f in USED}), LAUNCHER, SPEC)))


# ------------------------------------------------------------------------------------------------------------ streams and jobs
def launch(given: dict, real: bool) -> dict:
    """old: v5.40's folder; its own manifest says which streams part B has."""
    if real:
        if given:
            fail("the study has the specification's streams and settings")
        old, n, k, w, cells, batches = str(ROOT / OLD), S.STREAMS, len(S.CHOICE["A"]), 0, [*S.CELLS], 0
    else:
        old, n, k, w, batches = given.get("old") or "", *(int(given.get(q) or d) for q, d in (("streams", 1), ("choice", 1), ("wide", 0), ("batches", 0)))
        cells = (given.get("cells") or ",".join(S.CELLS)).split(",")
        if not os.path.isfile(f"{old}/selection.json") or not 1 <= n <= 6 or not 1 <= k <= 6 or not {*cells} <= {*S.CELLS} or min(w, batches) < 0:
            fail("a development run needs --old, a finished development folder of v5.40; --streams and --choice are 1 to 6, the cells known")
    plan = read_json(Path(old) / "manifest.json")
    if plan["study"] != V40.VERSION or plan["development"] is not (not real):
        fail(f"{old} is not {'the study' if real else 'a development launch'} of v5.40")
    plan, few = plan["plan"], lambda v: [u for i, u in enumerate(v) if not w or [x[0] for x in v[:i]].count(u[0]) < w]
    return dict(old=old, walk=plan["choice"], wide=few(plan["units"]), units=[list(u) for u in S.units(real, n) if u.cell in cells], choice=[list(u) for u in S.choice(real, k) if u.cell in cells], batches=batches)


def jobs(part: str, plan: dict) -> Dict[str, object]:
    """{name: unit} in the order they run."""
    if part in SINGLE:
        return {part: None}
    if part == "levels":
        return {f"levels_{f}_{s}": (f, s) for f, s in dict.fromkeys((S.CELLS[c].family, s) for c, s in (*plan["choice"], *plan["units"]))}
    kind, of = (S40.Unit, plan["wide"] if part == "wide" else plan["walk"]) if part.startswith(("walk", "final", "wide")) else (S.Unit, plan["units"] if part == "test" else plan["choice"])
    return {f"{part}_{u.name}": u for u in (kind(*v) for v in of)}


# ------------------------------------------------------------------------------------------------------------ specification and manifest
def constants() -> dict:
    return dict(cells={c: list(v) for c, v in S.CELLS.items()}, arms=A.ARMS, settings=list(A.SETTINGS), size={f: {k: list(v) for k, v in z.items()} for f, z in A.SIZE.items()}, grid=W.GRID, moves=[W.STEPS, *W.REACH], variance=[filters.SHAPE, filters.KEEP], repetitions=[A.REPETITIONS, A.MORE],
                filter=A.Settings()._asdict(), large=A.LARGE, streams=[S.LEVELS, S.VISITS, S.LENGTH, S.ROWS, S.S5.NOISE, S.STEP], ladders=wide.LADDERS, walk=[wide.ROUNDS, wide.CENTRES, wide.CLOSE, wide.FINAL], again=A40.AGAIN)


def precheck() -> None:
    me, X = SimpleNamespace(SPEC=str(ROOT / SPEC)), readings
    pick, n = lambda v: [len(v), v[0], v[-1]], r"(\d+(?:\.\d+)?)"
    plan = launch({}, True)
    want = dict(plan=[S.LEVELS, S.VISITS, S.LENGTH, S.ROWS, S.S5.NOISE], test=[S.STREAMS, S.SEEDS["A"][0], S.SEEDS["A"][-1], S.SEEDS["B"][0], S.SEEDS["B"][-1]], choice=[len(S.CHOICE["A"]), S.CHOICE["A"][0], S.CHOICE["A"][-1], S.CHOICE["B"][0], S.CHOICE["B"][-1]],
                trial=[S.TRIAL[0], S.TRIAL[-1]], settings=[len(A.SETTINGS)], size=[n for f in "AB" for k in ("ordinary", "large") for n in A.SIZE[f][k]], runs=[A.REPETITIONS, A.MORE], limits=[X.CLEAR, X.LOSS], lead=[X.LEAD], walk=[wide.ROUNDS], hazard=list(wide.LADDERS["hazard"]), noise=list(wide.LADDERS["noise"]), scale=list(wide.LADDERS["scale"]),
                jobs=[len(jobs(p, plan)) for p in ("walk1", "wide", "levels", "choice", "test")])
    many = lambda k: ", ".join([n] * len(wide.LADDERS[k]))
    got = R.numbers_in(me, dict(plan=rf"(\d+) levels x (\d+) visits x (\d+) batches of (\d+) rows, noise sd {n}", test=r"Test: (\d+) streams a cell, (\d+)-(\d+) for A and (\d+)-(\d+) for B", choice=r"For SW's setting: (\d+) streams a cell, (\d+)-(\d+) and (\d+)-(\d+)", trial=r"Development: (\d+)-(\d+)",
                settings=r"(\d+) settings", size=r"A: ordinary (\d+) histories, ([\d,]+) points a cloud, ([\d,]+) places tried, ([\d,]+) in the first batch; large (\d+), ([\d,]+), ([\d,]+), ([\d,]+)\. In B: (\d+), ([\d,]+), ([\d,]+), ([\d,]+); large (\d+), ([\d,]+), ([\d,]+), ([\d,]+)", runs=r"(\d+) ordinary runs and (\d+) large one", limits=rf"below {n} in both families.{{0,200}}?below {n}", walk=r"at most (\d+) rounds", lead=rf"upper ends below {n}",
                hazard=rf"hazard {many('hazard')}", noise=rf"sigma {many('noise')}", scale=rf"motion {many('scale')}", jobs=r"(\d+) jobs a round, \d+ second repetitions, (\d+) test jobs of part B, (\d+) of levels, (\d+) choice jobs, (\d+) test jobs of part A"))
    R.compare(me, {k: [float(x) for x in v] for k, v in want.items()}, got)


def of_old(old: str) -> str:
    """One digest of v5.40's records: names and contents."""
    h = hashlib.sha256()
    for f in sorted(Path(old).glob("*.json")):
        h.update(f"{f.name} {sha256(f)}\n".encode())
    return h.hexdigest()


def basis(given: dict, real: bool) -> dict:
    libs, plan = {k: metadata.version(k) for k in ("gpytorch", "linear-operator")}, launch(given, real)
    code = {"calib/**/*.py": R.code()["calib/**/*.py"], **{p: sha256(ROOT / p) for p in (*RUNS, *USED)}}
    b = json.loads(json.dumps(dict(study=VERSION, development=not real, given=given, plan=plan, constants=constants(), versions=dict(versions(), **libs), code=code, records={"v5.40": of_old(plan["old"])})))
    return dict(b, key=hashlib.sha256(json.dumps(b, sort_keys=True).encode()).hexdigest())


def beside() -> Dict[str, str]:
    return {p: sha256(ROOT / p) for p in (SPEC, LAUNCHER, *SUMMARY)}


def check_launch(out, real: bool) -> None:
    if not real:
        inside = [d for d in FOLDERS if common.in_folder(out, str(ROOT / d))]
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
    if real:                                             # before the first launch: no earlier run has used these numbers
        r = unused.used()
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


# ------------------------------------------------------------------------------------------------------------ part B: the walk of the paper's code
def numbers(runs: list, r: dict, cell: str) -> dict:
    """{reading: {score: RMSE}}; nan for a configuration that broke down."""
    if any(v["broke"] for v in runs):
        return {k: {s: float("nan") for s in S40.claimed(cell)} for k in V40.read_theta(runs[0])}
    return V40.rival_errors(runs, r["truth"], r["segments"])


def tables(out, m: dict, rounds: int, second: bool = False) -> dict:
    """{cell: {score: {configuration: {reading: {stream: RMSE}}}}} over the first repetition: v5.40's 33 configurations, those with another motion scale that it tried, and this walk's first `rounds` rounds.  second:
    over both repetitions, for the configurations that have two."""
    got, old = {}, Path(m["plan"]["old"])
    for v in m["plan"]["walk"]:
        u = S40.Unit(*v)
        first, again = read_json(old / f"choice_{u.name}.json"), read_json(old / f"again_{u.name}.json")
        runs = {c: list(x) for c, x in first["rivals"].items()}
        for c, x in again["rivals"].items():
            runs.setdefault(c, []).extend(x)
        for k in range(1, rounds + 1):
            r = record(out, f"walk{k}_{u.name}", m)
            if r["digest"] != first["digest"] or list(r["rivals"]) != record(out, f"list{k}", m)["due"].get(u.cell, []):
                fail(f"walk{k}_{u.name}: not the runs of this job")
            runs.update({c: list(x) for c, x in r["rivals"].items()})
        if second:
            for c, x in record(out, f"final_{u.name}", m)["rivals"].items():
                runs[c] = runs[c][:1] + x
        for c, x in runs.items():
            if second and len(x) != A40.REPETITIONS:
                continue
            for kind, e in numbers(x if second else x[:1], first, u.cell).items():
                for s in S40.claimed(u.cell):
                    got.setdefault(u.cell, {}).setdefault(s, {}).setdefault(c, {}).setdefault(kind, {})[u.name] = e[s]
    return got


def before(m: dict) -> dict:
    """{cell: {score: v5.40's choice, "configuration, reading"}}"""
    return {c: {s: v["winner"] for s, v in t.items()} for c, t in read_json(Path(m["plan"]["old"]) / "selection.json")["cells"].items()}


def listed(out, m: dict, part: str) -> dict:
    """What the jobs of the next part run, from the records before it: due {cell: [configurations]}."""
    if part == "finals":
        got, old, due = tables(out, m, wide.ROUNDS), before(m), {}
        for c, t in got.items():
            names = wide.finalists(t, [V40.config_of(w) for w in old[c].values()])
            u = next(S40.Unit(*v) for v in m["plan"]["walk"] if v[0] == c)
            both = [k for k, x in read_json(Path(m["plan"]["old"]) / f"again_{u.name}.json")["rivals"].items()]
            due[c] = [k for k in names if k not in both]
        return dict(due=due)
    old = before(m)
    return dict(due={c: wide.due(t, [V40.config_of(w) for w in old[c].values()]) for c, t in tables(out, m, int(part[4:]) - 1).items()})


def picked(out, m: dict) -> dict:
    """{cell: {score: choose()}} over both repetitions, what keeps every choice from lying inside the list, and v5.40's choice."""
    one, two, old = tables(out, m, wide.ROUNDS), tables(out, m, wide.ROUNDS, True), before(m)
    cells = {c: {s: wide.picked(v) for s, v in t.items()} for c, t in two.items()}
    ends = {c: {s: wide.inside(V40.config_of(v["winner"]), one[c][s]) for s, v in t.items()} for c, t in cells.items()}
    return dict(cells=cells, ends=ends, before=old, tried={c: len(next(iter(t.values()))) for c, t in one.items()})


def setting(out, m: dict) -> dict:
    """{cell: choose()} of SW's settings on ALL; learned {cell of the rule at 10/14: the better `hdp` one, None where it was chosen}."""
    got = {}
    for name, u in jobs("choice", m["plan"]).items():
        r = record(out, name, m)
        if r["unit"] != list(u) or list(r["settings"]) != list(A.SETTINGS):
            fail(f"{name}: not the runs of this job")
        for k, v in r["settings"].items():
            got.setdefault(u.cell, {}).setdefault(k, {})[u.name] = errors([v["theta"]], r["truth"], r["segments"])["ALL"]
    cells, top = {c: choose(t) for c, t in got.items()}, [v[0] for v in readings.FAMILIES.values()]
    hdp = lambda t: choose({k: v for k, v in t.items() if A.SETTINGS[k][0] == "hdp"})["winner"]
    return dict(cells=cells, learned={c: None if A.SETTINGS[cells[c]["winner"]][0] == "hdp" else hdp(got[c]) for c in cells if c in top})


MAKERS = dict({f"list{k}": lambda out, m, k=k: listed(out, m, f"list{k}") for k in WALKS}, finals=lambda out, m: listed(out, m, "finals"), pick=picked, setting=setting)


def fixed(out, m: dict, name: str) -> dict:
    """A choice, after a check that it is what its records give."""
    made, again = record(out, name, m), json.loads(json.dumps(MAKERS[name](out, m)))
    if any(made.get(k) != v for k, v in again.items()):
        fail(f"{name}.json is not the choice that these records give")
    return made


def wanted(pick: dict, cell: str) -> List[str]:
    return list(dict.fromkeys(V40.config_of(v["winner"]) for v in pick["cells"].get(cell, {}).values()))


@contextlib.contextmanager
def looked_up(old: str, seed: int):
    """v5.40's streams without asking again which thetas are identified: a record of its cell S0 has all levels of the seed.  The digest of the whole stream is compared afterwards.  Without such a record: as before."""
    f, own = next((f for f in (Path(old) / f"{k}_S0_{seed}.json" for k in ("test", "choice")) if f.is_file()), None), S40.identified
    if f:
        there = {tuple(v) for v in read_json(f)["truth"]}
        S40.identified = lambda truth, th: tuple(th.tolist()) in there
    try:
        yield
    finally:
        S40.identified = own


def of_paper(u, names: List[str], m: dict, real: bool, seeds: range, large: bool = False) -> tuple:
    """(what is known of a stream of v5.40, {configuration: runs}); refused if it is not the stream that v5.40 had."""
    plan = read_json(Path(m["plan"]["old"]) / "manifest.json")["plan"]
    with looked_up(m["plan"]["old"], u.seed):
        st = S40.cut(S40.make(u, real), plan["batches"])
    stored = next(f for f in (f"test_{u.name}", f"choice_{u.name}") if os.path.isfile(f"{m['plan']['old']}/{f}.json"))
    if read_json(Path(m["plan"]["old"]) / f"{stored}.json")["digest"] != st.digest:
        fail(f"{u.name}: not the stream that v5.40 had")
    return A40.about(st, u), (A40.large if large else A40.paper)(st, [wide.BY_NAME[c] for c in names], [u.seed + k * A40.AGAIN for k in seeds]) if names else {}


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
    done = lambda p: any(ended(out, n) for n in jobs(p, plan))
    for choice, rest in (("pick", PARTS[:PARTS.index("wide")]), ("setting", ("levels", "choice", "setting"))):
        if part in rest and done("wide" if choice == "pick" else "test") or part in rest[:-1] and done(choice):
            fail(f"{name}: the choice has been made, it and what it rests on stay")
    if part == "report":
        from . import report
        for f in ("report.md", "report.json"):
            (Path(out) / f).unlink(missing_ok=True)
        r = report.make(out, m, {p: v for p, v in beside().items() if m["beside"].get(p) != v})
    elif part in MAKERS:
        r = MAKERS[part](out, m)
    elif part.startswith(("walk", "final")):
        u, of = jobs(part, plan)[name], "finals" if part == "final" else f"list{part[4:]}"
        about, runs = of_paper(u, record(out, of, m)["due"].get(u.cell, []), m, real, range(1, 2) if part == "final" else range(1))
        r = dict(about, rivals=runs)
    elif part == "wide":
        u, f = jobs(part, plan)[name], Path(plan["old"]) / f"test_{name[5:]}.json"
        names, stored = wanted(record(out, "pick", m), u.cell), read_json(f)
        new = [c for c in names if c not in stored["rivals"]]
        about, ordinary = of_paper(u, new, m, real, range(A40.REPETITIONS))
        big = of_paper(u, new, m, real, range(A40.REPETITIONS, A40.REPETITIONS + A40.MORE), True)[1]
        r = dict(about, stored=[c for c in names if c not in new], rivals={c: ordinary.get(c) or stored["rivals"][c] for c in names}, rivals_large={c: big.get(c) or stored["rivals_large"][c] for c in names}, pick=sha256(Path(out) / "pick.json"))
    elif part == "levels":
        r = S.levels(*jobs(part, plan)[name], real)
    else:
        u = jobs(part, plan)[name]
        f = S.CELLS[u.cell].family
        S.KNOWN[f, u.seed] = record(out, f"levels_{f}_{u.seed}", m)["levels"]
        st = S.cut(S.make(u, real), plan["batches"])
        chosen = fixed(out, m, "setting") if part == "test" else None
        r = A.chosen_from(st, u) if part == "choice" else dict(A.test(st, u, chosen["cells"][u.cell]["winner"], chosen["learned"].get(u.cell)), choice=sha256(Path(out) / "setting.json"))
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
