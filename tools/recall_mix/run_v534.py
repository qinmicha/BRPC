"""The runner of v5.34 (docs/notes/v534_spec.md, binding).  Run from the repository root:

    python -m tools.recall_mix.run_v534 manifest --out FOLDER (--study | --streams N [--cells C,N --batches N])
    python -m tools.recall_mix.run_v534 jobs PART --out FOLDER [--missing]
    python -m tools.recall_mix.run_v534 run JOB --out FOLDER [--study]             one job: FOLDER/JOB.json, written last: a job whose JSON exists has ended
    python -m tools.recall_mix.run_v534 precheck                                   the constants of the code are the specification's

PARTS: ours (ours_K_34100: one stream, all arms), then report.  THE MANIFEST is the freeze record, as in v5.32: its key covers streams, constants, all code that makes records and library versions;
every job makes it again and compares.  What only reads records (SUMMARY), the specification and the launcher have their digests beside the key.
--study: committed files only, folder figs/recall/s34, the study's streams.  Otherwise DEVELOPMENT and any folder outside the studies'."""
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
from tools.recall_prior import filters, laws, scores
from tools.recall_refit.run_v520 import versions
from tools.recall_several.streams import cut
from tools.recall_static.run_v528 import changed, ended

from . import arms as A
from . import fail, readings, unused
from . import streams as S

ROOT = Path(__file__).resolve().parents[2]
VERSION, SPEC, DIR, LAUNCHER = "v5.34", "docs/notes/v534_spec.md", "figs/recall/s34", "figs/recall/logs/s34_v534_run.sh"
RUNS = tuple(f"tools/recall_mix/{m}.py" for m in ("__init__", "streams", "arms", "unused", "run_v534"))
SUMMARY = ("tools/recall_mix/readings.py", "tools/recall_mix/report.py", "tools/recall_prior/report.py")
FOLDERS = tuple(f"figs/recall/s{n}" for n in range(1, 60))
PARTS, SETTINGS = ("ours", "report"), ("streams", "cells", "batches")


def imported() -> List[str]:
    """The other repository files, outside calib and this package, that are loaded (all of them are in the key)."""
    files = {os.path.abspath(f) for m in list(sys.modules.values()) for f in [getattr(m, "__file__", None)] if f and f.endswith(".py") and os.path.isfile(f)}
    inside = sorted(os.path.relpath(f, ROOT) for f in files if f.startswith(f"{ROOT}/"))
    return [f for f in inside if not f.startswith((".venv", "calib/", "tools/recall_mix/"))]


USED = tuple(f for f in imported() if f not in SUMMARY)
COMMITTED = ("calib", *sorted({"/".join(f.split("/")[:2]) for f in USED}), "tools/recall_mix", LAUNCHER, SPEC)


# ------------------------------------------------------------------------------------------------------------ streams, jobs, manifest
def launch(given: dict, real: bool) -> dict:
    if real:
        if given:
            fail("the study has the specification's streams")
        return dict(units=[list(u) for u in S.units(True)], batches=0)
    n, cells, batches = int(given.get("streams") or 0), (given.get("cells") or ",".join(S.CELLS)).split(","), int(given.get("batches") or 0)
    if not 1 <= n <= 3 or not {*cells} <= {*S.CELLS} or batches < 0:
        fail("a development run needs --streams, 1 to 3 of every cell, and known cells")
    return dict(units=[list(u) for u in S.units(False, n) if u.cell in cells], batches=batches)


def jobs(part: str, plan: dict) -> Dict[str, S.Unit]:
    return {"report": None} if part == "report" else {f"ours_{u.name}": u for u in (S.Unit(*v) for v in plan["units"])}


def constants() -> dict:
    return dict(arms=[A.ARMS, A.MANY, A.REPETITIONS], numbers=[laws.M_PRIOR, laws.SAME_REGIME, laws.CLOUDS, laws.DRAWS, filters.ATOMS], several=A.Settings()._asdict(), large=A.LARGE, cells=S.LEVELS,
                clustered=[S.S.CENTRE, S.S.SPREAD], scores=[scores.EARLY, scores.NEAR, scores.BINS])


def precheck() -> None:
    me, pick = SimpleNamespace(SPEC=str(ROOT / SPEC)), lambda c: [len(S.STUDY[c]), S.STUDY[c][0], S.STUDY[c][-1]]
    want = dict(c=pick("C"), k=pick("K"), n=pick("N"), margin=[readings.MARGIN], trial=[S.TRIAL[0], S.TRIAL[-1]], large=[A.LARGE["stay"]])
    cell = lambda c: rf"\*\*{c}\*\*[^*]*?(\d+) streams, (\d+)-(\d+)"
    got = R.numbers_in(me, dict(c=cell("C"), k=cell("K"), n=cell("N"), margin=r"upper end <= (\d\.\d+)", trial=r"[Dd]evelopment seeds (\d+)-(\d+)", large=r"([\d,]+) stay particles"))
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
    streams, text = jobs("ours", m["plan"]), None
    if name == "report":
        miss = [n for n in streams if not ended(out, n)]
        if miss:
            fail(f"{len(miss)} streams are not there yet ({' '.join(miss[:3])})")
        from . import report
        for f in ("report.md", "report.json"):
            (Path(out) / f).unlink(missing_ok=True)
        r = report.make(out, m, {p: v for p, v in beside().items() if m["beside"].get(p) != v})
        text = r.pop("markdown")
    elif name in streams:
        r = A.several(cut(S.make(streams[name], real), m["plan"]["batches"]), streams[name])
        more = [f for f in imported() if f not in USED]
        if more:
            fail(f"imported, but not in the manifest: {', '.join(more)}")
    else:
        fail(f"{name}: not a job of this launch")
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
