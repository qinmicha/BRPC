"""The runner of v5.35 (docs/notes/v535_spec.md, binding).  Run from the repository root:

    python -m tools.recall_range.run_v535 manifest --out FOLDER (--study | --streams N [--cells BASE,R4 --batches N --large 0])
    python -m tools.recall_range.run_v535 jobs PART --out FOLDER [--missing]
    python -m tools.recall_range.run_v535 run JOB --out FOLDER [--study]             one job: FOLDER/JOB.json, written last: a job whose JSON exists has ended
    python -m tools.recall_range.run_v535 precheck                                   the constants of the code are the specification's

PARTS; the second starts when the first is complete:
    ours       ours_K0.5_35000           one stream under one condition: four arms, two ordinary repetitions, two large ones in the cells of arms.MANY, the stream's audit
    report     report                    report.json, then report.md
The cells come in the order rows, offset, parameters.  Nothing is chosen after the fact: there is no selection.

THE MANIFEST is the freeze record.  Its key covers what a RECORD depends on: streams, constants, the code that makes records (RUNS, what it imports of the other packages, calib), library versions.
Every job makes it again and compares.  The specification, the launcher and what only reads records (SUMMARY) have their digests beside the key; the report names every one that has changed since.
--study: committed files only, folder figs/recall/s35, the study's streams.  Otherwise DEVELOPMENT (streams.py) and any folder outside the studies'."""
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
from typing import Dict, List, Optional

from tools.recall_emulator.run_v519 import read_json, sha256, write_bytes, write_json
from tools.recall_explore import common, core
from tools.recall_nine import runner as R
from tools.recall_refit.run_v520 import versions
from tools.recall_several.streams import cut
from tools.recall_static.run_v528 import changed, ended
from tools.recall_apart import arms as A33
from tools.recall_apart import filters as F33
from tools.recall_apart.evidence import MIX, Broad

from . import arms as A
from . import fail, readings, scores, unused
from . import streams as S

ROOT = Path(__file__).resolve().parents[2]
VERSION, SPEC, DIR, LAUNCHER = "v5.35", "docs/notes/v535_spec.md", "figs/recall/s35", "figs/recall/logs/s35_v535_run.sh"
RUNS = tuple(f"tools/recall_range/{m}.py" for m in ("__init__", "streams", "scores", "arms", "unused", "run_v535"))
SUMMARY = tuple(f"tools/recall_range/{m}.py" for m in ("readings", "report"))
FOLDERS = tuple(f"figs/recall/s{n}" for n in range(1, 60))
PARTS = ("ours", "report")
SETTINGS = ("streams", "cells", "batches", "large")


def imported() -> List[str]:
    """The other repository files, outside calib and this package, that this module's imports have loaded (all of them are in the key)."""
    files = {os.path.abspath(f) for m in list(sys.modules.values()) for f in [getattr(m, "__file__", None)] if f and f.endswith(".py") and os.path.isfile(f)}
    inside = sorted(os.path.relpath(f, ROOT) for f in files if f.startswith(f"{ROOT}/"))
    return [f for f in inside if not f.startswith((".venv", "calib/", "tools/recall_range/"))]


USED = tuple(imported())
COMMITTED = tuple(dict.fromkeys(("calib", *sorted({"/".join(f.split("/")[:2]) for f in USED}), "tools/recall_range", LAUNCHER, SPEC)))


# ------------------------------------------------------------------------------------------------------------ streams and jobs
def launch(given: dict, real: bool) -> dict:
    if real:
        if given:
            fail("the study has the specification's streams")
        return dict(units=[list(u) for u in S.units(True)], batches=0, large=1)
    n, cells, batches, large = int(given.get("streams") or 0), (given.get("cells") or ",".join(S.CELLS)).split(","), int(given.get("batches") or 0), given.get("large", "1")
    if not 1 <= n <= 6 or not {*cells} <= {*S.CELLS} or batches < 0 or large not in ("0", "1"):
        fail("a development run needs --streams, 1 to 6 of every cell, known cells and --large 0 or 1")
    return dict(units=[list(u) for u in S.units(False, n) if u.cell in cells], batches=batches, large=int(large))


def jobs(part: str, plan: dict) -> Dict[str, Optional[S.Unit]]:
    """{name: its unit} in the order they run."""
    return {"report": None} if part == "report" else {f"ours_{u.name}": u for u in (S.Unit(*v) for v in plan["units"])}


# ------------------------------------------------------------------------------------------------------------ specification and manifest
def constants() -> dict:
    a = A.Settings()
    return dict(cells={c: list(v) for c, v in S.CELLS.items()}, arms=A.ARMS, laws=A.LAWS, mix=[MIX, Broad.__module__], repetitions=A.REPETITIONS, many=A.MANY, settings=a._asdict(), large=A.LARGE, tries=[F33.tries(a, t) for t in (1, 4, 50, 149)], rule=A33.RULES["theta"],
                streams=[S.LEVELS, S.VISITS, S.LENGTH, S.MOST], check=[S.STARTS, S.ROUNDS, S.DISTINCT, S.STILL, S.COMMON, S.HOPEFUL, S.TRIES, S.S5.GAP, S.S5.APART, S.S5.INSIDE, S.S5.REFERENCE, S.S5.COARSE], scores=[scores.EARLY, scores.THETA])


def precheck() -> None:
    me, a, X = SimpleNamespace(SPEC=str(ROOT / SPEC)), A.Settings(), readings
    at = lambda name, f: [getattr(S.CELLS[c], f) for c in X.SEQUENCES[name]]
    want = dict(base=[S.CELLS["BASE"].d, S.MOST, S.LEVELS, S.VISITS, S.LENGTH, S.S5.NOISE, S.S5.TOTAL], rows=at("rows", "rows"), offset=at("offset", "offset"), parameters=at("parameters", "d"),
                corner=[S.CELLS["C4"].d, S.CELLS["C4"].rows], told=[S.CELLS["N4"].rows], five=[len(S.SEEDS[5]), S.SEEDS[5][0], S.SEEDS[5][-1]], two=[len(S.SEEDS[2]), S.SEEDS[2][0], S.SEEDS[2][-1]], one=[len(S.SEEDS[1]), S.SEEDS[1][0], S.SEEDS[1][-1]],
                trial=[S.TRIAL[0], S.TRIAL[-1]], basin=[S.S5.APART, 100 * S.S5.GAP], tries=[S.TRIES], places=[a.jump, 2 * F33.ATOMS, F33.CLOUDS, a.shortest, A.LARGE["jump"]], large=[A.LARGE["stay"]], family=[X.LEVEL, len(X.SEQUENCES)], limit=[X.LIMIT],
                jobs=[len(S.units(True)), len(S.CELLS)])
    many = lambda n: r",? ".join([r"(\d+(?:\.\d+)?)"] * n)
    got = R.numbers_in(me, dict(
        base=r"\*\*BASE\*\*: (\d+) parameters, (\d+) rows, exact returns; (\d+) levels x (\d+) visits x (\d+) batches, noise sd (0\.\d+), error of nominal mean square (0\.\d+)", rows=rf"\*\*Rows a batch\*\*: {many(4)}\.", offset=rf"\*\*Offset of the return\*\*: {many(6)} local reference posterior sd",
        parameters=rf"\*\*Parameters\*\*: {many(3)}\.", corner=r"\*\*C4\*\*: (\d+) parameter, (\d+) rows", told=r"\*\*N4\*\*: (\d+) rows", five=r"five parameters: (\d+) streams, (\d+)-(\d+)", two=r"two: (\d+) streams, (\d+)-(\d+)", one=r"one: (\d+) streams, (\d+)-(\d+)",
        trial=r"Development: (\d+)-(\d+)", basin=r"farther than (0\.\d+) in some coordinate, all coordinates refitted, leaves at least (\d+) % more misfit", tries=r"after (\d+) directions", places=r"tries in batch t: (\d+) \+ (\d+) min\((\d+), floor\(t / (\d+)\)\).*?large runs ([\d,]+) in place of",
        large=r"large runs \(([\d,]+) stay particles", family=r"1 - (0\.\d+) / (\d+)", limit=r"upper 95 % end is <= (1\.\d+)", jobs=r"(\d+) jobs, (\d+) cells"))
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


def ours_job(m: dict, u: S.Unit, real: bool) -> dict:
    return A.several(cut(S.make(u, real), m["plan"]["batches"]), u, many=A.MANY if m["plan"]["large"] else {})


def run(name: str, out, real: bool) -> dict:
    import torch
    torch.set_num_threads(1)
    t0, m = time.perf_counter(), read_manifest(out, real)
    plan = m["plan"]
    part = next((p for p in PARTS if name in jobs(p, plan)), None) or fail(f"{name}: not a job of this launch")
    miss = [n for p in PARTS[:PARTS.index(part)] for n in jobs(p, plan) if not ended(out, n)]
    if miss:
        fail(f"{part}: {len(miss)} jobs of an earlier part are not there yet ({' '.join(miss[:3])})")
    if part == "report":
        from . import report
        for f in ("report.md", "report.json", "curves.png"):
            (Path(out) / f).unlink(missing_ok=True)
        r = report.make(out, m, {p: v for p, v in beside().items() if m["beside"].get(p) != v})
    else:
        r = ours_job(m, jobs(part, plan)[name], real)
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
