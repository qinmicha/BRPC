"""The runner of v5.40 (docs/notes/v540_spec.md, binding).  Run from the repository root:

    python -m tools.recall_share.run_v540 manifest --out FOLDER (--study | --streams N [--choice N --cells S10,S0 --configs "NAME,NAME" --batches N])
    python -m tools.recall_share.run_v540 jobs PART --out FOLDER [--missing]
    python -m tools.recall_share.run_v540 run JOB --out FOLDER [--study]           one job: FOLDER/JOB.json, written last: a job whose JSON exists has ended
    python -m tools.recall_share.run_v540 precheck                                 the constants of the code are the specification's

PARTS; a part starts when the one before is complete:
    choice     choice_S4_40200   every configuration of the paper's code on the streams that are there for the choice alone
    shortlist  shortlist         per cell, the 3 best configurations for RET and the 3 best for ALL
    again      again_S4_40200    their second repetition on the same streams: a test stream has two as well; and both repetitions of the best one for each score with half and with double the motion scale
    selection  selection         per cell, for RET and for ALL, the configuration of the shortlist, and its reading (clipped to the box or not, divided by the experts' mass or not), with the lowest geometric mean over
                                 both repetitions, with the digests of the records it was made from.  Written once: nothing it rests on is run again after it, and it is not made while a test job is there
    test       test_S4_40000     our arms on a test stream and the chosen configurations on the same stream, with more particles too
    report     report            report.json, then report.md

THE MANIFEST is the freeze record.  Its key covers what a RECORD depends on: streams, constants, the code that makes records (RUNS, what it imports of the other packages, calib), library versions.
Every job makes it again and compares.  The specification, the launcher and what only reads records (SUMMARY) have their digests beside the key; the report names every one that has changed since.
--study: committed files only, folder figs/recall/s40, the study's streams.  Otherwise DEVELOPMENT (streams.py) and any folder outside the studies'."""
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

import numpy as np

from tools.recall_emulator.run_v519 import read_json, sha256, write_bytes, write_json
from tools.recall_explore import common, core
from tools.recall_nine import runner as R
from tools.recall_noise import filters
from tools.recall_range.scores import errors
from tools.recall_refit.run_v520 import versions
from tools.recall_several.readings import choose
from tools.recall_static.run_v528 import changed, ended
from tools.recall_versus import rivals

from . import arms as A
from . import fail, motion, readings, simulator, unused
from . import streams as S

ROOT = Path(__file__).resolve().parents[2]
VERSION, SPEC, DIR, LAUNCHER = "v5.40", "docs/notes/v540_spec.md", "figs/recall/s40", "figs/recall/logs/s40_v540_run.sh"
RUNS = tuple(f"tools/recall_share/{m}.py" for m in ("__init__", "simulator", "streams", "motion", "arms", "unused", "run_v540"))
SUMMARY = tuple(f"tools/recall_share/{m}.py" for m in ("readings", "report"))
FOLDERS = tuple(f"figs/recall/s{n}" for n in range(1, 60))
PARTS = ("choice", "shortlist", "again", "selection", "test", "report")
SETTINGS = ("streams", "choice", "cells", "configs", "batches")


def imported() -> List[str]:
    """The other repository files, outside calib and this package, that this module's imports have loaded (all of them are in the key)."""
    files = {os.path.abspath(f) for m in list(sys.modules.values()) for f in [getattr(m, "__file__", None)] if f and f.endswith(".py") and os.path.isfile(f)}
    inside = sorted(os.path.relpath(f, ROOT) for f in files if f.startswith(f"{ROOT}/"))
    return [f for f in inside if not f.startswith((".venv", "calib/", "tools/recall_share/"))]


USED = tuple(imported())
COMMITTED = tuple(dict.fromkeys(("calib", "tools/recall_share", *sorted({"/".join(f.split("/")[:2]) for f in USED}), LAUNCHER, SPEC)))


# ------------------------------------------------------------------------------------------------------------ streams and jobs
def launch(given: dict, real: bool) -> dict:
    if real:
        if given:
            fail("the study has the specification's streams and configurations")
        return dict(units=[list(u) for u in S.units(True)], choice=[list(u) for u in S.choice(True)], configs=list(rivals.BY_NAME), batches=0)
    n, k, batches = int(given.get("streams") or 0), int(given.get("choice") or 2), int(given.get("batches") or 0)
    cells, configs = (given.get("cells") or ",".join(S.CELLS)).split(","), (given.get("configs") or ",".join(rivals.BY_NAME)).split(",")
    if not 1 <= n <= 6 or not 1 <= k <= 6 or not {*cells} <= {*S.CELLS} or not {*configs} <= {*rivals.BY_NAME} or batches < 0:
        fail("a development run needs --streams, 1 to 6 of every cell, --choice, 1 to 6, and known cells and configurations")
    return dict(units=[list(u) for u in S.units(False, n) if u.cell in cells], choice=[list(u) for u in S.choice(False, k) if u.cell in cells], configs=configs, batches=batches)


def jobs(part: str, plan: dict) -> Dict[str, S.Unit]:
    """{name: unit} in the order they run."""
    if part == "report":
        return {"report": None}
    if part in ("shortlist", "selection"):
        return {part: None} if plan["choice"] else {}
    return {f"{part}_{u.name}": u for u in (S.Unit(*v) for v in plan["units" if part == "test" else "choice"])}


# ------------------------------------------------------------------------------------------------------------ specification and manifest
def constants() -> dict:
    a, M = A.Settings(), simulator
    return dict(cells={c: list(v) for c, v in S.CELLS.items()}, arms=A.ARMS, borrowed=A.BORROWED, proposal=A.SEARCH, variance=[filters.SHAPE, filters.KEEP, filters.DRAWS, filters.LEVELS], repetitions=[A.REPETITIONS, A.MORE, A.AGAIN], settings=a._asdict(), large=A.LARGE,
                streams=[S.LEVELS, S.VISITS, S.LENGTH, S.MOST, S.S5.NOISE], simulator=[M.SIZE, M.LENGTH_X, M.LENGTH_T, M.FEATURES, M.REFERENCE, M.STARTS, M.BEST, M.STEPS], configs=[list(c) for c in rivals.CONFIGS], rival_large=rivals.LARGE, best=rivals.BEST,
                start=rivals.START, motion=[motion.OWN, *motion.SCALES])


def precheck() -> None:
    me, X, M = SimpleNamespace(SPEC=str(ROOT / SPEC)), readings, simulator
    pick, n = lambda v: [len(v), v[0], v[-1]], r"(\d+(?:\.\d+)?)"
    plan = launch({}, True)
    want = dict({c.lower(): list(v) for c, v in S.CELLS.items()}, plan=[S.LEVELS, S.VISITS, S.LENGTH, S.S5.NOISE], changes=[S.CHANGES], four=pick(S.SEEDS[:S.STREAMS["S10"]]), twenty=[S.STREAMS["T4"]], choice=pick(S.CHOICE), trial=[S.TRIAL[0], S.TRIAL[-1]], error=[M.SIZE, M.LENGTH_X, M.LENGTH_T],
                configs=[len(rivals.CONFIGS)], best=[rivals.BEST], motion=[motion.OWN, *motion.SCALES], pool=[1.0 - A.BORROWED, A.BORROWED], runs=[A.REPETITIONS, A.MORE, A.LARGE["stay"], rivals.LARGE], limits=[X.CLEAR, X.LOSS, X.SAME], jobs=[len(jobs(p, plan)) for p in ("choice", "again", "test")])
    got = R.numbers_in(me, dict({c.lower(): rf"\*\*{c}\*\*: (\d+) returns?, (\d+) rows" for c in S.CELLS}, plan=rf"(\d+) levels x (\d+) visits x (\d+) batches, noise sd {n}", changes=r"(\d+) changes", four=r"Test, 4 rows: (\d+) streams, (\d+)-(\d+)", twenty=r"20 rows: the first (\d+) of them",
                choice=r"choice of the rival: (\d+) streams, (\d+)-(\d+)", trial=r"Development: (\d+)-(\d+)", error=rf"mean square {n}, lengths {n} in x and {n} in theta", configs=r"(\d+) configurations", best=r"the (\d+) best configurations", motion=rf"motion scale, {n} in the paper's runner, .{{0,80}}?{n} and {n}", pool=rf"`pool`: {n} uniform and {n} on T",
                runs=r"(\d+) ordinary runs and (\d+) large one \(([\d,]+) stay particles; BRPC ([\d,]+)\)", limits=rf"Limits: {n} \(by at least 15 %\), {n} \(loss above 10 % excluded\), {n} \(gain above 5 % excluded\)", jobs=r"(\d+) choice jobs, 1 shortlist, (\d+) second repetitions, 1 selection, (\d+) test jobs"))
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


def read_theta(run: dict) -> Dict[str, np.ndarray]:
    """The four readings of a run of the paper's code.  normalised: theta divided by the experts' total mass, the mean of the posterior.  The order decides between equals: clipped first."""
    raw = np.asarray(run["theta"], float)
    norm = raw / np.asarray(run["mass"], float)[:, None]
    return {"clipped": A.clipped(raw), "normalised and clipped": A.clipped(norm), "raw": raw, "normalised": norm}


def rival_errors(runs: list, truth, segments) -> Dict[str, Dict[str, float]]:
    """{reading: {score: RMSE}} of the runs of one configuration on one stream, to 12 digits; the squared errors of the runs are averaged."""
    read = [read_theta(r) for r in runs]
    return {k: {s: round(v, 12) for s, v in errors([r[k] for r in read], truth, segments).items()} for k in read[0]}


def tables(out, m: dict, part: str, short: dict = None) -> tuple:
    """({cell: {score: {"configuration, reading": {stream: RMSE}}}}, digests of the records) of the first round, or with `short`, the shortlist, over both repetitions.  A configuration that broke down on
    a stream has no number there, which puts it out of the choice."""
    got, files = {}, {}
    for name, u in jobs(part, m["plan"]).items():
        parts, runs = [name] + [f"choice_{u.name}"] * (part == "again"), {}
        for k, n in enumerate(reversed(parts)):          # the first repetition comes first
            r, files[n] = record(out, n, m), sha256(Path(out) / f"{n}.json")
            if list(r["rivals"]) != (short["names"][u.cell] + short["moved"][u.cell] if k else m["plan"]["configs"]) or r["unit"] != list(u):
                fail(f"{n}: not the runs of this job")
            for c, v in r["rivals"].items():
                runs.setdefault(c, []).extend(v)
        names = short["names"][u.cell] + short["moved"][u.cell] if short else list(runs)
        if any(len(runs[c]) != (A.REPETITIONS if short else 1) for c in names):
            fail(f"{name}: a configuration has more or fewer repetitions than the others")
        for c in names:
            for kind, e in rival_errors(runs[c], r["truth"], r["segments"]).items():
                for s in S.claimed(u.cell):
                    got.setdefault(u.cell, {}).setdefault(s, {}).setdefault(f"{c}, {kind}", {})[u.name] = float("nan") if any(v["broke"] for v in runs[c]) else e[s]
    return got, files


def listed(out, m: dict) -> dict:
    """The shortlist from the records of the first round: {cell: {score: {winner, means, gone}}}, names {cell: the best rivals.BEST configurations for each score, by their best reading} and
    moved {cell: the very best for each score with half and with double the motion scale}: they enter in the second round, with both repetitions."""
    got, files = tables(out, m, "choice")
    cells, names = {c: {s: choose(t) for s, t in v.items()} for c, v in got.items()}, {}
    first = {}
    for c, v in cells.items():
        for t in v.values():
            order = dict.fromkeys(config_of(k) for k in sorted((k for k, x in t["means"].items() if x is not None), key=lambda k: t["means"][k]))
            names[c] = list(dict.fromkeys([*names.get(c, []), *list(order)[:rivals.BEST]]))
            first[c] = list(dict.fromkeys([*first.get(c, []), *list(order)[:1]]))
    return dict(cells=cells, names=names, moved={c: motion.moved(v) for c, v in first.items()}, records=files)


def chosen(out, m: dict) -> dict:
    """The choice from the two repetitions of the shortlist: {cell: {score: {winner, means, gone}}} and the digests of the records.  The same numbers whenever it is called.  A candidate is a configuration and its reading,
    "C-BRPC-F 1024 noise rule, clipped"."""
    got, files = tables(out, m, "again", fixed(out, m, "shortlist"))
    return dict(cells={c: {s: choose(t) for s, t in v.items()} for c, v in got.items()}, records=files, shortlist=sha256(Path(out) / "shortlist.json"))


def fixed(out, m: dict, name: str) -> dict:
    """shortlist.json or selection.json, after a check that it is what its records give."""
    made, again = record(out, name, m), json.loads(json.dumps((listed if name == "shortlist" else chosen)(out, m)))
    if any(made.get(k) != v for k, v in again.items()):
        fail(f"{name}.json is not the choice that these records give")
    return made


def config_of(candidate: str) -> str:
    return candidate.rsplit(", ", 1)[0]


def wanted(choice: dict, cell: str) -> List[motion.Config]:
    """The configurations that a test stream needs: the best for RET and the best for ALL."""
    return [motion.BY_NAME[n] for n in dict.fromkeys(config_of(v["winner"]) for v in choice["cells"].get(cell, {}).values())]


def run(name: str, out, real: bool) -> dict:
    import torch
    torch.set_num_threads(1)
    t0, m = time.perf_counter(), read_manifest(out, real)
    plan = m["plan"]
    part = next((p for p in PARTS if name in jobs(p, plan)), None) or fail(f"{name}: not a job of this launch")
    miss = [n for p in PARTS[:PARTS.index(part)] for n in jobs(p, plan) if not ended(out, n)]
    if miss:
        fail(f"{part}: {len(miss)} jobs of an earlier part are not there yet ({' '.join(miss[:3])})")
    if part in PARTS[:4] and ended(out, "selection") or part == "choice" and ended(out, "shortlist"):
        fail(f"{name}: the choice of the rival has been made, it and what it rests on stay")
    if part == "report":
        from . import report
        for f in ("report.md", "report.json"):
            (Path(out) / f).unlink(missing_ok=True)
        r = report.make(out, m, {p: v for p, v in beside().items() if m["beside"].get(p) != v})
    elif part in ("shortlist", "selection"):
        if any(ended(out, n) for n in jobs("test" if part == "selection" else "again", plan)):
            fail(f"the {part} is not made after a job that uses it")
        r = (listed if part == "shortlist" else chosen)(out, m)
    else:
        u = jobs(part, plan)[name]
        choice = fixed(out, m, "selection") if part == "test" and plan["choice"] else None
        short = fixed(out, m, "shortlist") if part == "again" else None
        st = S.cut(S.make(u, real), plan["batches"])
        if part in ("choice", "again"):                  # repetition 0 of all configurations; repetition 1 of the shortlist, 0 and 1 of the moved ones
            go, seeds = lambda names, s: A.paper(st, [motion.BY_NAME[c] for c in names], s), [u.seed, u.seed + A.AGAIN]
            r = dict(A.about(st, u), rivals={**go(short["names"][u.cell], seeds[1:]), **go(short["moved"][u.cell], seeds)} if short else go(plan["configs"], seeds[:1]))
        else:
            r = A.ours(st, u)
            if choice:
                best, seeds = wanted(choice, u.cell), [u.seed + k * A.AGAIN for k in range(A.REPETITIONS + A.MORE)]
                r.update(rivals=A.paper(st, best, seeds[:A.REPETITIONS]), rivals_large=A.large(st, best, seeds[A.REPETITIONS:]), selection=sha256(Path(out) / "selection.json"))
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
