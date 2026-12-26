"""The runner of v5.32 (docs/notes/v532_spec.md, binding).  Run from the repository root:

    python -m tools.recall_prior.run_v532 manifest --out FOLDER (--study | --streams N [--cells K,R4 --emulators "A,E 52100" --batches N])
    python -m tools.recall_prior.run_v532 jobs PART --out FOLDER [--missing]
    python -m tools.recall_prior.run_v532 run JOB --out FOLDER [--study]             one job: FOLDER/JOB.json, written last: a job whose JSON exists has ended
    python -m tools.recall_prior.run_v532 precheck                                   the constants of the code are the specification's

PARTS; the second starts when the first is complete:
    ours       ours_K_32140              one stream with five parameters: all arms, two ordinary repetitions, and two large ones of three of them
               ours_R4_4700_E52100       one redraw of R4 under one emulator: all arms by particles and on the grid (exploratory)
    report     report                    report.json, then report.md
Nothing is chosen after the fact: there is no selection.

THE MANIFEST is the freeze record.  Its key covers what a RECORD depends on: streams, constants, the code that makes records (RUNS, what it imports of the other packages, calib), the source of E and
the data of R4, library versions.  Every job makes it again and compares.  The specification, the launcher and what only reads records (SUMMARY) have their digests beside the key; the report names
every one that has changed since.
--study: committed files only, folder figs/recall/s32, the study's streams.  Otherwise DEVELOPMENT (streams.py) and any folder outside the studies'."""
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

from tools.recall_compare import run_v522 as V22
from tools.recall_emulator.run_v519 import read_json, sha256, write_bytes, write_json
from tools.recall_explore import common, core
from tools.recall_nine import run_companion as K
from tools.recall_nine import runner as R
from tools.recall_refit.run_v520 import versions
from tools.recall_several.streams import cut
from tools.recall_static import run_v528 as B
from tools.recall_static.run_v528 import changed, ended, tag

from . import arms as A
from . import fail, filters, laws, readings, scores, unused
from . import streams as S

ROOT = Path(__file__).resolve().parents[2]
VERSION, SPEC, DIR, LAUNCHER = "v5.32", "docs/notes/v532_spec.md", "figs/recall/s32", "figs/recall/logs/s32_v532_run.sh"
RUNS = tuple(f"tools/recall_prior/{m}.py" for m in ("__init__", "laws", "filters", "streams", "scores", "arms", "unused", "run_v532"))
SUMMARY = tuple(f"tools/recall_prior/{m}.py" for m in ("readings", "report"))
FOLDERS = tuple(f"figs/recall/s{n}" for n in range(1, 60))
PARTS = ("ours", "report")
SETTINGS = ("streams", "cells", "emulators", "batches")


def imported() -> List[str]:
    """The other repository files, outside calib and this package, that this module's imports have loaded (all of them are in the key)."""
    files = {os.path.abspath(f) for m in list(sys.modules.values()) for f in [getattr(m, "__file__", None)] if f and f.endswith(".py") and os.path.isfile(f)}
    inside = sorted(os.path.relpath(f, ROOT) for f in files if f.startswith(f"{ROOT}/"))
    return [f for f in inside if not f.startswith((".venv", "calib/", "tools/recall_prior/"))]


USED = tuple(imported())
COMMITTED = tuple(dict.fromkeys((*B.COMMITTED, *sorted({"/".join(f.split("/")[:2]) for f in USED}), "tools/recall_prior", LAUNCHER, SPEC)))


# ------------------------------------------------------------------------------------------------------------ streams and jobs
def launch(given: dict, real: bool) -> dict:
    if real:
        if given:
            fail("the study has the specification's streams and emulators")
        return dict(units=[list(u) for u in S.units(True)], emulators=list(A.EMULATORS), batches=0)
    n, some = int(given.get("streams") or 0), lambda k, every: [v for v in every if v in (given.get(k) or ",".join(every)).split(",")]
    cells, emulators, batches = some("cells", (*S.CELLS, S.PLANT)), some("emulators", A.EMULATORS), int(given.get("batches") or 0)
    if not 1 <= n <= 3 or not cells or not emulators or batches < 0:
        fail("a development run needs --streams, 1 to 3 of every cell, and known cells and emulators")
    return dict(units=[list(u) for u in S.units(False, n) if u.cell in cells], emulators=emulators, batches=batches)


def jobs(part: str, plan: dict) -> Dict[str, tuple]:
    """{name: (unit, emulator or None)} in the order they run."""
    if part == "report":
        return {"report": (None, None)}
    units = [S.Unit(*u) for u in plan["units"]]
    return {**{f"ours_{u.name}": (u, None) for u in units if u.cell != S.PLANT}, **{f"ours_{u.name}_{tag(e)}": (u, e) for u in units if u.cell == S.PLANT for e in plan["emulators"]}}


# ------------------------------------------------------------------------------------------------------------ specification and manifest
def constants() -> dict:
    return dict(arms=laws.ARMS, concentrations=laws.CONCENTRATIONS, numbers=[laws.SURE, laws.DRAWS, laws.M_PRIOR, laws.SAME_REGIME, laws.CLOUDS, filters.ATOMS], several=A.Settings()._asdict(), one=A.Few()._asdict(),
                large=A.LARGE, repetitions=[A.REPETITIONS, A.MANY], cells=S.LEVELS, clustered=[S.CENTRE, S.SPREAD], scores=[scores.EARLY, scores.NEAR, scores.BINS])


def precheck() -> None:
    me, a = SimpleNamespace(SPEC=str(ROOT / SPEC)), A.Settings()
    pick = lambda c: [len(S.STUDY[c]), S.STUDY[c][0], S.STUDY[c][-1]]
    want = dict(c=[*pick("C")], k=pick("K"), n=pick("N"), r4=pick("R4"), levels=S.LEVELS["C"], clustered=[*S.CENTRE, S.SPREAD], shortest=[a.shortest], atoms=[filters.ATOMS], same=[100 * laws.SAME_REGIME / filters.BOX],
                most=[laws.CLOUDS], oracle=[1 - laws.SURE, laws.SURE], pairs=[len(laws.CONCENTRATIONS)], large=[A.LARGE["stay"]], noisy=[readings.NOISY], grid=[readings.GRID], near=[100 * scores.NEAR])
    got = R.numbers_in(me, dict(
        c=r"\*\*C\*\*, d = 5: .*?(\d+) streams, (\d+)-(\d+)", k=r"\*\*K\*\*, d = 5.*?(\d+) streams, (\d+)-(\d+)", n=r"\*\*N\*\*, d = 5.*?(\d+) streams, (\d+)-(\d+)", r4=r"\*\*R4\*\*, exploratory: (\d+) new redraws, (\d+)-(\d+)",
        levels=r"\((\d+) levels x (\d+) visits x (\d+) batches", clustered=r"uniform on \[(\d\.\d), (\d\.\d)\] in every coordinate\) with sd (0\.\d+)", shortest=r"at least (\d+) batches", atoms=r"clouds of (\d+) atoms",
        same=r"within (\d+) % of the range in every coordinate is replaced", most=r"is replaced; at most (\d+)", oracle=r"told k: (0\.\d+) \| told k: (0\.\d+)", pairs=r"are learned: (\d+) pairs", large=r"v5\.31's ([\d,]+) stay particles",
        noisy=r"exceeds (1\.\d+)", grid=r"grid within (0\.\d+) min", near=r"the estimate is within (\d+) % of the range"))
    R.compare(me, {k: [float(x) for x in v] for k, v in want.items()}, got)


def basis(given: dict, real: bool) -> dict:
    libs = {k: metadata.version(k) for k in ("gpytorch", "linear-operator")}
    code = {"calib/**/*.py": R.code()["calib/**/*.py"], **{p: sha256(ROOT / p) for p in (*RUNS, *USED)}}
    b = json.loads(json.dumps(dict(study=VERSION, development=not real, given=given, plan=launch(given, real), source=B.source(), constants=constants(), versions=dict(versions(), **libs), code=code, data=R.data())))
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
    K.ensembles(B.V521, True)                            # v5.21's own check of its folder, once per launch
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


def ours_job(m: dict, u: S.Unit, emulator, real: bool) -> dict:
    if u.cell != S.PLANT:
        return A.several(cut(S.make(u, real), m["plan"]["batches"]), u)
    return A.plant(S.plant(u, real), u, emulator, *V22.loaded(m, [emulator]), batches=m["plan"]["batches"])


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
        for f in ("report.md", "report.json"):
            (Path(out) / f).unlink(missing_ok=True)
        r = report.make(out, m, {p: v for p, v in beside().items() if m["beside"].get(p) != v})
    else:
        r = ours_job(m, *jobs(part, plan)[name], real)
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
