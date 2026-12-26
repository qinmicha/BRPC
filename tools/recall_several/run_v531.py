"""The runner of v5.31 (docs/notes/v531_spec.md, binding).  Run from the repository root:

    python -m tools.recall_several.run_v531 manifest --out FOLDER (--study | --streams N [--full N --batches N --cells C5,D5 --configs "BRPC-F 1024,C-BRPC-F 1024"])
    python -m tools.recall_several.run_v531 jobs PART --out FOLDER [--missing]
    python -m tools.recall_several.run_v531 run JOB --out FOLDER [--study]           one job: FOLDER/JOB.json, written last: a job whose JSON exists has ended
    python -m tools.recall_several.run_v531 precheck                                 the constants of the code are the specification's

PARTS; a part starts when the one before is complete:
    ours       ours_C5_31100     `learn` and `learn m=0`, two repetitions and one large run of each, and the stream's audit
               grid_C2_31200     d = 2: `learn` by particles and on the grid
    rivals     rivals_C5_31100   every configuration of the paper's code on the first 12 streams of every cell with d = 5
    selection  selection         per cell the lowest geometric mean for theta (raw and clipped to the box) and for the response, and one configuration for C5, D5 and M5 together, with the digests of
                                 the records it was made from.  Written once: neither it nor a rivals job is run again after it, and it is not made while a winner job is there
    winner     winner_C5_31112   on the later streams these configurations alone, and the one chosen for theta with a fixed noise of 0.2
    report     report            report.json, then report.md

THE MANIFEST is the freeze record.  Its key covers what a RECORD depends on: streams, jobs' design, constants, the code that makes records (RUNS, what it imports of the other packages, calib), library
versions.  Every job makes it again and compares.  The specification, the launcher and what only reads records (SUMMARY) have their digests beside the key; the report names every one that has
changed since.
--study: committed files only, folder figs/recall/s31, the study's streams.  Otherwise DEVELOPMENT (streams.py), never cell I, and any folder outside the studies'."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
import time
from importlib import metadata
from pathlib import Path
from types import SimpleNamespace
from typing import Dict, List

from tools.recall_emulator.run_v519 import read_json, sha256, write_bytes, write_json
from tools.recall_explore import common, core
from tools.recall_nine import runner as R
from tools.recall_refit.run_v520 import versions
from tools.recall_static.run_v528 import changed, ended

from . import arms as A
from . import fail, filters, forecast, readings, rivals, unused
from . import streams as S

ROOT = Path(__file__).resolve().parents[2]
VERSION, SPEC, DIR, LAUNCHER = "v5.31", "docs/notes/v531_spec.md", "figs/recall/s31", "figs/recall/logs/s31_v531_run.sh"
RUNS = tuple(f"tools/recall_several/{m}.py" for m in ("__init__", "filters", "forecast", "grid", "streams", "rivals", "arms", "readings", "unused", "run_v531"))
SUMMARY = ("tools/recall_several/report.py",)
PACKAGES = ("recall_multi", "recall_shared", "recall_static", "recall_learn", "recall_compare", "recall_grid", "recall_nine", "recall_refit", "recall_emulator", "recall_const", "recall_explore")
FOLDERS = tuple(f"figs/recall/s{n}" for n in range(1, 60))
PARTS = ("ours", "rivals", "selection", "winner", "report")
SETTINGS = ("streams", "full", "batches", "cells", "configs")
TOGETHER = ("C5", "D5", "M5")                            # the cells of the rival ONE


def imported() -> List[str]:
    """The other repository files, outside calib and this package, that this module's imports have loaded (all of them are in the key)."""
    files = {os.path.abspath(f) for m in list(sys.modules.values()) for f in [getattr(m, "__file__", None)] if f and f.endswith(".py") and os.path.isfile(f)}
    inside = sorted(os.path.relpath(f, ROOT) for f in files if f.startswith(f"{ROOT}/"))
    return [f for f in inside if not f.startswith((".venv", "calib/", "tools/recall_several/"))]


USED = tuple(imported())
COMMITTED = ("calib", "tools/recall_several", *sorted({f for f in USED if f.count("/") == 1}), *(f"tools/{p}" for p in PACKAGES), LAUNCHER, SPEC)


# ------------------------------------------------------------------------------------------------------------ streams and jobs
def launch(given: dict, real: bool) -> dict:
    if real:
        if given:
            fail("the study has the specification's streams and configurations")
        return dict(units=[list(u) for u in S.units(True)], configs=list(rivals.BY_NAME), full=S.FULL, batches=0)
    n, some = int(given.get("streams") or 0), lambda k, every: [v for v in every if v in (given.get(k) or ",".join(every)).split(",")]
    cells, configs, full, cut = some("cells", [c for c in S.STUDY if c != "I5"]), some("configs", list(rivals.BY_NAME)), int(given.get("full") or n), int(given.get("batches") or 0)
    if not 1 <= full <= n <= 3 or not cells or not configs or cut < 0:
        fail("a development run needs --streams, 1 to 3 of every cell but I5, --full not above it, and known cells and configurations")
    return dict(units=[list(u) for u in S.units(False, n) if u.cell in cells], configs=configs, full=full, batches=cut)


def units(plan: dict, cell: str = "") -> List[S.Unit]:
    return [u for u in (S.Unit(*v) for v in plan["units"]) if u.cell.startswith(cell)]


def halves(plan: dict, cell: str) -> tuple:
    """(the streams on which every configuration runs and the rivals are chosen, the held-out ones)."""
    of = units(plan, cell)
    return of[:plan["full"]], of[plan["full"]:]


def jobs(part: str, plan: dict) -> Dict[str, S.Unit]:
    """{name: unit} in the order they run."""
    cells = [c for c in S.CELLS if units(plan, c)]
    if part == "report":
        return {"report": None}
    if part == "selection":
        return {"selection": None} if cells else {}
    if part == "ours":
        return {**{f"grid_{u.name}": u for c in S.GRIDS for u in units(plan, c)}, **{f"ours_{u.name}": u for c in cells for u in units(plan, c)}}
    k = ("rivals", "winner").index(part)
    return {f"{part}_{u.name}": u for c in cells for u in halves(plan, c)[k]}


# ------------------------------------------------------------------------------------------------------------ specification and manifest
def constants() -> dict:
    a, names = filters, ("BOX", "WINDOW", "BLIND", "NEWTON", "FARTHEST", "FREEDOM", "WIDEN", "LEAST", "STEP", "SAME_REGIME", "CLOUDS", "ATOMS")
    return dict(filter={k: v._asdict() for k, v in A.ARMS.items()}, large=a.LARGE, numbers={k: getattr(a, k) for k in names}, repetitions=[A.REPETITIONS, A.FIRST_LARGE],
                forecast=[forecast.ISOTROPIC, forecast.ADDITIVE, forecast.NUGGETS, forecast.A0, forecast.B0, forecast.LAST, forecast.EVERY, forecast.BIRTH, forecast.STORE, forecast.LIGHT],
                stream=[S.TOTAL, S.SHARE, S.THETA_LENGTH, S.COSINES, S.FEATURES, S.LENGTH, S.REFERENCE, S.COARSE, S.APART, S.INSIDE, S.GAP, S.PERIOD, S.AMPLITUDE, S.AMBIGUOUS, S.EVERY, S.LEVELS, S.DRIFT],
                configs=[list(c) for c in rivals.CONFIGS])


def precheck() -> None:
    me, a, (lo, *_, hi) = SimpleNamespace(SPEC=str(ROOT / SPEC)), filters.Settings(), filters.SCALES[1:]
    pick = lambda c: [len(S.STUDY[c]), S.STUDY[c][0], S.STUDY[c][-1]]
    want = dict(scales=[1 / lo, 1 / hi], m=[a.memory], stay=[a.stay, a.floor], jump=[a.jump, a.start], large=[filters.LARGE["stay"], filters.LARGE["jump"], filters.LARGE["floor"]], blind=[filters.BLIND],
                least=[filters.LEAST], shortest=[a.shortest], window=[filters.WINDOW], c5=pick("C5"), d5=pick("D5"), m5=pick("M5"), i5=pick("I5"), c2=pick("C2"), d2=pick("D2"), m2=pick("M2"), full=[S.FULL],
                total=[S.TOTAL], share=[100 * S.SHARE], rff=[S.FEATURES, S.LENGTH], configs=[len(rivals.CONFIGS)], margin=[readings.MARGIN["P"], readings.MARGIN["Y"]], many=[*readings.MANY], grid=[100 * (readings.GRID[1] - 1)],
                basin=[readings.SAME])
    cell = lambda c, more="": rf"\*\*{c[0]}{more}\*\* d = {c[1]}: (\d+) streams, (\d+)-(\d+)"
    got = R.numbers_in(me, dict(
        scales=r"R/(\d+) to R/(\d+)", m=r"m = (0\.\d+)", stay=r"([\d,]+) stay particles, at least (\d+) for every q", jump=r"(\d+) jump points, ([\d,]+) at batch 0", large=r"large runs: ([\d,]+), ([\d,]+), ([\d,]+)",
        blind=r"e = (0\.\d+)", least=r"\+ (0\.\d+)\^2 I", shortest=r"at least (\d+) batches", window=r"the last (\d+) batches", full=r"the first (\d+) streams of a cell", total=r"mean square (0\.\d+)", share=r"(\d+) % of it",
        rff=r"(\d+) random cosines of all inputs, length (0\.\d+)", configs=r"(\w+) configurations", margin=r"below (0\.\d+) \(theta\) or (0\.\d+) \(response\)", many=r"between (0\.\d+) and (1\.\d+)", grid=r"within (\d+) % of the grid",
        basin=r"farther than (0\.\d+) apart", **{c.lower(): cell(c) for c in S.STUDY}))
    R.compare(me, {k: [float(x) for x in v] for k, v in want.items()}, got)


def basis(given: dict, real: bool) -> dict:
    libs = {k: metadata.version(k) for k in ("gpytorch", "linear-operator")}
    code = {"calib/**/*.py": R.code()["calib/**/*.py"], **{p: sha256(ROOT / p) for p in (*RUNS, *USED)}}
    b = json.loads(json.dumps(dict(study=VERSION, development=not real, given=given, plan=launch(given, real), constants=constants(), versions=dict(versions(), **libs), code=code)))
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


# ------------------------------------------------------------------------------------------------------------ jobs
def record(out, name: str, m: dict) -> dict:
    r = read_json(Path(out) / f"{name}.json")
    if (r.get("name"), r.get("manifest"), r.get("version")) != (name, m["key"], VERSION):
        fail(f"{name}.json is not that job of this launch")
    return r


def score(r: dict, run: dict) -> dict:
    """{candidate's reading: RMSE} of one run of the paper's code: theta raw and clipped, the response from the second batch of a stretch on.  nan: it broke down, and is out of
    the choice.  (Its record has the last valid state carried forward, which only the held-out streams use.)"""
    if "failed" in run:
        return dict(raw=float("nan"), clipped=float("nan"), response=float("nan"))
    only = S.masks(r["segments"], len(r["truth"]))["PRED"]
    return dict(raw=readings.theta_rmse(run["theta"], r["truth"]), clipped=readings.theta_rmse(A.clipped(run["theta"]), r["truth"]), response=readings.response_rmse(run["response"], only))


def chosen(out, m: dict) -> dict:
    """The choices from the records of the rivals part: {cell: {"T", "Y"}}, ONE, and the digests of these records.  The same numbers whenever it is called.  A candidate for theta is a configuration
    and its reading, "BRPC-F 1024, clipped"."""
    plan, tables, files = m["plan"], {}, {}
    for name, u in jobs("rivals", plan).items():
        r, files[name] = record(out, name, m), sha256(Path(out) / f"{name}.json")
        if list(r["runs"]) != plan["configs"] or r["unit"] != list(u):
            fail(f"{name}: not the runs of this job")
        for c, run in r["runs"].items():
            s = score(r, run)
            for kind in ("raw", "clipped"):
                tables.setdefault(u.cell, {}).setdefault("T", {}).setdefault(f"{c}, {kind}", {})[u.name] = s[kind]
            tables[u.cell].setdefault("Y", {}).setdefault(c, {})[u.name] = s["response"]
    cells = {c: {k: readings.choose(t) for k, t in v.items()} for c, v in tables.items()}
    together = {}
    for c in TOGETHER:
        for k, v in tables.get(c, {}).get("T", {}).items():
            together.setdefault(k, {}).update(v)
    return dict(cells=cells, one=readings.choose(together) if together else None, records=files)


def selection_job(out, m: dict, u) -> dict:
    late = [n for n in jobs("winner", m["plan"]) if ended(out, n)]
    if late:
        fail(f"the choice is not made again: {len(late)} winner jobs are there")
    distinct(out, m)
    return chosen(out, m)


def distinct(out, m: dict) -> int:
    """Checks that all streams differ.  How many there are."""
    every = [record(out, n, m)["digest"] for n in jobs("ours", m["plan"])]
    if len({*every}) != len(every):
        fail("two units are the same stream")
    return len(every)


def frozen(out, m: dict) -> dict:
    """selection.json, after a check that it is what the rivals' records give."""
    made, again = record(out, "selection", m), json.loads(json.dumps(chosen(out, m)))
    if any(made.get(k) != v for k, v in again.items()):
        fail("selection.json is not the choice that these records give")
    return made


def wanted(choice: dict, cell: str) -> List[rivals.Config]:
    """The configurations of a winner job: T, Y and ONE of its cell, and T with a fixed noise."""
    c = choice["cells"][cell]
    names = [c["T"]["winner"].rsplit(", ", 1)[0], c["Y"]["winner"]] + ([choice["one"]["winner"].rsplit(", ", 1)[0]] if choice["one"] else [])
    of = [rivals.BY_NAME[n] for n in dict.fromkeys(names)]
    return [*of, of[0]._replace(fixed=S.NOISE)]


def same_stream(out, m: dict, st, u: S.Unit) -> None:
    if record(out, f"ours_{u.name}", m)["digest"] != st.digest:
        fail(f"{u.name}: not the stream of our filters")


def report_job(out, m: dict) -> dict:
    from . import report
    return report.make(out, m, {p: v for p, v in beside().items() if m["beside"].get(p) != v})


def run(name: str, out, real: bool) -> dict:
    import torch
    torch.set_num_threads(1)
    t0, m = time.perf_counter(), read_manifest(out, real)
    plan = m["plan"]
    part = next((p for p in PARTS if name in jobs(p, plan)), None) or fail(f"{name}: not a job of this launch")
    miss = [n for p in PARTS[:PARTS.index(part)] for n in jobs(p, plan) if not ended(out, n)]
    if miss:
        fail(f"{part}: {len(miss)} jobs of an earlier part are not there yet ({' '.join(miss[:3])})")
    if part in ("rivals", "selection") and ended(out, "selection"):
        fail(f"{name}: the choice of the rivals has been made, it and what it rests on stay")
    if part == "report":
        for f in ("report.md", "report.json"):
            (Path(out) / f).unlink(missing_ok=True)
        r = report_job(out, m)
    elif part == "selection":
        r = selection_job(out, m, None)
    else:
        u = jobs(part, plan)[name]
        choice = frozen(out, m) if part == "winner" else None
        st = S.cut(S.make(u, real), plan["batches"])
        if part == "ours":
            r = A.on_grid(st, u) if name.startswith("grid_") else A.ours(st, u)
        else:
            same_stream(out, m, st, u)
            r = A.paper(st, u, [rivals.BY_NAME[c] for c in plan["configs"]] if part == "rivals" else wanted(choice, u.cell))
            if choice:
                r["selection"] = sha256(Path(out) / "selection.json")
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
    for k in SETTINGS:
        ap.add_argument(f"--{k}")
    a = ap.parse_args(argv)
    if a.cmd != "precheck" and not a.out:
        fail("--out is missing")
    if a.cmd in ("manifest", "run"):
        check_launch(a.out, a.study)
    if a.cmd in ("manifest", "precheck"):
        precheck()
    if a.cmd == "manifest":
        m = make_manifest(a.out, {k: getattr(a, k) for k in SETTINGS if getattr(a, k) is not None}, a.study)
        print(f"{a.out}/manifest.json: {len(m['jobs'])} jobs, key {m['key'][:12]}")
    elif a.cmd == "jobs":
        print("\n".join(n for n in jobs(a.name, read_json(Path(a.out) / "manifest.json")["plan"]) if not (a.missing and ended(a.out, n))))
    elif a.cmd == "run":
        r = run(a.name, a.out, a.study)
        print(f"{VERSION}: {a.name}, {r['job_seconds']:.1f} s")                  # never a result
    return 0


if __name__ == "__main__":
    sys.exit(main())
