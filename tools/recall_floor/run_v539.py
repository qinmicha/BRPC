"""The runner of v5.39 (docs/notes/v539_spec.md, binding).  Run from the repository root:

    python -m tools.recall_floor.run_v539 manifest --out FOLDER (--study | --streams N [--batches N])
    python -m tools.recall_floor.run_v539 jobs PART --out FOLDER [--missing]
    python -m tools.recall_floor.run_v539 run JOB --out FOLDER [--study]           one job: FOLDER/JOB.json, written last: a job whose JSON exists has ended
    python -m tools.recall_floor.run_v539 precheck                                 the constants of the code are the specification's

PARTS: test, test_BFQ_39000 ..: the four arms on a stream; report: report.json, then report.md.
THE MANIFEST is the freeze record, as in v5.37: its key covers what a RECORD depends on (plan, constants, the code that makes records with its imports and calib, library versions); every job makes it
again and compares.  The specification, the launcher and what only reads records (SUMMARY) have their digests beside the key; the report names every one that has changed since.
--study: committed files only, folder figs/recall/s39.  Otherwise DEVELOPMENT (streams.py) and any folder outside the studies'."""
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
from tools.recall_noise import filters
from tools.recall_refit.run_v520 import versions
from tools.recall_static.run_v528 import changed, ended

from . import arms as A
from . import fail, readings, unused
from . import streams as S

ROOT = Path(__file__).resolve().parents[2]
VERSION, SPEC, DIR, LAUNCHER = "v5.39", "docs/notes/v539_spec.md", "figs/recall/s39", "figs/recall/logs/s39_v539_run.sh"
RUNS = tuple(f"tools/recall_floor/{m}.py" for m in ("__init__", "streams", "arms", "unused", "run_v539"))
SUMMARY = tuple(f"tools/recall_floor/{m}.py" for m in ("readings", "report"))
FOLDERS = tuple(f"figs/recall/s{n}" for n in range(1, 60))
PARTS = ("test", "report")
SETTINGS = ("streams", "batches")


def imported() -> List[str]:
    """The other repository files, outside calib and this package, that this module's imports have loaded (all of them are in the key)."""
    files = {os.path.abspath(f) for m in list(sys.modules.values()) for f in [getattr(m, "__file__", None)] if f and f.endswith(".py") and os.path.isfile(f)}
    inside = sorted(os.path.relpath(f, ROOT) for f in files if f.startswith(f"{ROOT}/"))
    return [f for f in inside if not f.startswith((".venv", "calib/", "tools/recall_floor/"))]


USED = tuple(imported())
COMMITTED = tuple(dict.fromkeys(("calib", "tools/recall_floor", *sorted({"/".join(f.split("/")[:2]) for f in USED}), LAUNCHER, SPEC)))


# ------------------------------------------------------------------------------------------------------------ streams and jobs
def launch(given: dict, real: bool) -> dict:
    if real:
        if given:
            fail("the study has the specification's streams")
        return dict(units=[list(u) for u in S.units(True)], batches=0)
    n, batches = int(given.get("streams") or 0), int(given.get("batches") or 0)
    if not 1 <= n <= 12 or batches < 0:
        fail("a development run needs --streams, 1 to 12 seeds")
    return dict(units=[list(u) for u in S.units(False, n)], batches=batches)


def jobs(part: str, plan: dict) -> Dict[str, S.Unit]:
    """{name: unit} in the order they run."""
    return {"report": None} if part == "report" else {f"test_{u.name}": u for u in (S.Unit(*v) for v in plan["units"])}


# ------------------------------------------------------------------------------------------------------------ specification and manifest
def constants() -> dict:
    return dict(arms=A.ARMS, variance=[filters.SHAPE, filters.KEEP, filters.DRAWS, filters.LEVELS], settings=A.Settings()._asdict(), large=A.LARGE, floor=S.NOISE, cells=S.CELLS, levels=[S.OTHERS, S.END, S.TOP, S.NOISY, S.NEAR], plan=[S.VISITS, S.MORE, S.LENGTH, S.ROWS],
                sizes=[S.GENTLE, S.STEEP, S.QUIET, S.LOUD, S.OFFSET], slopes=S.SLOPES)


def precheck() -> None:
    me, X, n = SimpleNamespace(SPEC=str(ROOT / SPEC)), readings, r"(\d+(?:\.\d+)?)"
    half = lambda v: round(v / 2, 6)                      # the specification speaks in the plant's units
    want = dict(levels=[*S.OTHERS, S.END["B"], S.END["I"], S.TOP["B"], S.TOP["W"]], plan=[S.VISITS, S.MORE, S.LENGTH, len(S.CELLS)], slopes=[half(S.GENTLE), half(S.STEEP)], sizes=[half(S.NOISE), half(S.QUIET), half(S.LOUD), half(S.OFFSET)],
                seeds=[len(S.SEEDS), S.SEEDS[0], S.SEEDS[-1], S.TRIAL[0], S.TRIAL[-1]], runs=[A.Settings().stay, A.LARGE["stay"]], limits=[100 * (X.LOSS - 1), X.SLOW], jobs=[len(launch({}, True)["units"])])
    got = R.numbers_in(me, dict(levels=rf"{n}, {n}, {n}, {n} min and an end level at {n} or {n} min; box to {n} or {n} min", plan=r"(\d+) visits, the end level (\d+), of (\d+) batches; (\d+) cells", slopes=rf"flat {n}, steep {n} per min", sizes=rf"floor sd {n}; quiet {n}, loud {n}; simulator's error {n}",
                                seeds=r"(\d+) seeds, (\d+)-(\d+); development (\d+)-(\d+)", runs=r"one ordinary run \(([\d,]+) particles\) and one large \(([\d,]+)\)", limits=rf"loss above {n} %.*?more than {n}", jobs=r"(\d+) jobs and the report"))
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


def run(name: str, out, real: bool) -> dict:
    import torch
    torch.set_num_threads(1)
    t0, m = time.perf_counter(), read_manifest(out, real)
    plan = m["plan"]
    if name == "report":
        miss = [n for n in jobs("test", plan) if not ended(out, n)]
        if miss:
            fail(f"report: {len(miss)} jobs are not there yet ({' '.join(miss[:3])})")
        from . import report
        for f in ("report.md", "report.json"):
            (Path(out) / f).unlink(missing_ok=True)
        r = report.make(out, m, {p: v for p, v in beside().items() if m["beside"].get(p) != v})
    else:
        u = jobs("test", plan).get(name) or fail(f"{name}: not a job of this launch")
        r = A.ours(S.cut(S.make(u, real), plan["batches"]), u)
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
