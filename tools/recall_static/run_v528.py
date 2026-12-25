"""The runner of v5.28 (docs/notes/v528_spec.md, binding).  Run from the repository root:

    python -m tools.recall_static.run_v528 manifest --out FOLDER (--study | --streams N [--full N --kinds R4,PAPER --methods C-E --emulators "A,E 52100"])
    python -m tools.recall_static.run_v528 jobs PART --out FOLDER [--missing [--needed]]          --needed: without the jobs that nothing waits for
    python -m tools.recall_static.run_v528 run JOB --out FOLDER [--study]            one job: FOLDER/JOB.json, written last: a job whose JSON exists has ended
    python -m tools.recall_static.run_v528 precheck                                  the constants of the code are the specification's

PARTS; a part starts when the one before is complete:
    ours       ours_R4_s4100_k4100_E52100          our arms and the grids, one stream, one emulator
    rivals     rivals_C-E_R4_s4100_k4100_E52100    every configuration of the paper's code on the first 12 R4 redraws; C-E takes all ensembles in one job, B-E two, RRA one (named by the
                                                   first)
    selection  selection                           under A and under E the configuration with the lowest mean RMSE there (choice.py), with the scores and the digests of the records it was
                                                   made from.  Written once: neither it nor a rivals job is run again after it, and it is not made while a winner job is there
    winner     winner_R4_s4112_k4112_E52100        that configuration alone on the later R4 redraws, whichever method it is of
    report     report                              report.json, then report.md
A MODE0 job of ours has no verdict to serve: if it fails, the others go on, the report names it, and the launcher's exit code is 1.  The report is made again whenever a record is newer than it.
Every winner job and the report check selection.json against the records it came from and against the list of configurations (frozen).
PAPER and MODE0 hold old rows: there `free` and `free-q` must give the records of v5.22's stage 2 number for number (same_as_v522), and the rivals' numbers are read from those records.

THE MANIFEST is the freeze record.  Its key covers what a RECORD depends on (the choice of the rival too): streams, jobs' design, constants, the source of E (v5.21's freeze record and the 25 networks by digest), the
code that makes records (RUNS, what it imports of the other packages, calib), data, v5.22's records, library versions.  Every job makes it again and compares.  The specification, the
launcher and what only reads records (SUMMARY) have their digests beside the key; the report names every one that has changed since.
--study: committed files only, folder figs/recall/s28, the new redraws.  Otherwise DEVELOPMENT: the three old redraws of v5.22 and any folder outside the studies'."""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import re
import sys
import time
from importlib import metadata
from pathlib import Path
from types import SimpleNamespace
from typing import Dict, List, Optional

import numpy as np

import tools.compare_brpc_plantsim as C
from tools.recall_compare import run_v522 as V
from tools.recall_emulator.run_v519 import read_json, sha256, write_bytes, write_json
from tools.recall_explore import common, core
from tools.recall_nine import run_companion as K
from tools.recall_nine import runner as R
from tools.recall_refit.run_v520 import versions

from . import arms as A
from . import choice, fail, filters
from . import streams as S

ROOT = Path(__file__).resolve().parents[2]
VERSION, SPEC, DIR, LAUNCHER = "v5.28", "docs/notes/v528_spec.md", "figs/recall/s28", "figs/recall/logs/s28_v528_run.sh"
V521, V522 = R.FOLDERS[0], "figs/recall/s22/stage2"
RUNS = tuple(f"tools/recall_static/{m}.py" for m in ("__init__", "filters", "streams", "arms", "choice", "run_v528"))
SUMMARY = tuple(f"tools/recall_static/{m}.py" for m in ("readings", "report"))
USED = tuple(f"tools/recall_multi/{m}.py" for m in ("__init__", "model", "streams", "jump", "filters"))
CODE = tuple(dict.fromkeys((*RUNS, *USED, *V.CODE)))
COMMITTED = tuple(dict.fromkeys((*V.COMMITTED, "tools/recall_multi", "tools/recall_static", LAUNCHER, SPEC)))
PARTS, GROUP = ("ours", "rivals", "selection", "winner", "report"), {"RRA": 1, "B-E": 2, "C-E": 5}
SETTINGS = ("streams", "full", "kinds", "methods", "emulators")
tag = lambda e: e.replace(" ", "")


# ------------------------------------------------------------------------------------------------------------ streams and jobs
def launch(given: dict, real: bool) -> dict:
    if real:
        if given:
            fail("the study has the specification's streams, methods and emulators")
        return dict(units=[list(u) for u in S.units(True)], methods=list(GROUP), emulators=list(A.EMULATORS), full=S.FULL)
    n, some = int(given.get("streams") or 0), lambda k, every: [v for v in every if v in (given.get(k) or ",".join(every)).split(",")]
    kinds, full = some("kinds", S.KINDS), int(given.get("full") or n)
    if not 1 <= full <= n <= 3 or not kinds:
        fail("a development run needs --streams, 1 to 3 of v5.22's old redraws, and --full not above it")
    return dict(units=[list(u) for u in S.units(False, n) if u.arm in kinds], methods=some("methods", GROUP), emulators=some("emulators", A.EMULATORS), full=full)


def groups(plan: dict, method: str) -> Dict[str, list]:
    """{name of a group: emulators}: A alone, then the ensembles."""
    ens, k = [e for e in plan["emulators"] if e != "A"], GROUP[method]
    return {**({"A": ["A"]} if "A" in plan["emulators"] else {}), **{tag(ens[i]): ens[i:i + k] for i in range(0, len(ens), k)}}


def units(plan: dict) -> List[S.Unit]:
    return [S.Unit(*u) for u in plan["units"]]


def halves(plan: dict) -> tuple:
    """(the R4 streams on which every configuration runs and the rival is chosen, the later ones, on which the winner alone runs)."""
    r4 = [u for u in units(plan) if u.arm == "R4"]
    return r4[:plan["full"]], r4[plan["full"]:]


def jobs(part: str, plan: dict) -> Dict[str, tuple]:
    """{name: (unit, method or None, emulators)} in the order they run: the slow kinds first."""
    if part == "report" or (part == "selection" and not plan["methods"]):
        return {"report": ()} if part == "report" else {}
    if part == "selection":
        return {"selection": ()} if halves(plan)[0] else {}
    if part == "winner":
        return {f"winner_{u.name}_{tag(e)}": (u, None, [e]) for u in halves(plan)[1] for e in reversed(plan["emulators"])} if plan["methods"] else {}
    if part == "ours":
        slow = sorted(units(plan), key=lambda u: ("PAPER", "P20", "MODE0", "R4").index(u.arm))
        return {f"ours_{u.name}_{tag(e)}": (u, None, [e]) for u in slow for e in reversed(plan["emulators"])}
    return {f"rivals_{m}_{u.name}_{g}": (u, m, es) for m in plan["methods"] for u in halves(plan)[0] for g, es in reversed(groups(plan, m).items())}


def ended(out, job: str) -> bool:
    """Its JSON is there; of the report, its text too, and no record is newer: one made again, or one that the report had to do without."""
    f = Path(out) / f"{job}.json"
    if job != "report" or not f.is_file():
        return f.is_file()
    made = f.stat().st_mtime_ns
    return f.with_name("report.md").is_file() and not any(p.is_file() and p.stat().st_mtime_ns > made for p in f.parent.glob("*.json"))


def optional(job: str) -> bool:
    """A job without which the others go on (module text)."""
    return job.startswith("ours_MODE0_")


# ------------------------------------------------------------------------------------------------------------ specification and manifest
def constants() -> dict:
    s = filters.Settings()
    return dict(filter=s._asdict(), atoms=filters.ATOMS, kernel=filters.Q, same=filters.SAME_REGIME, most=filters.CLOUDS, takes=filters.TAKES, step=[filters.STEP, filters.LEAST],
                uniform=filters.UNIFORM["profile"], arms=[*A.OURS, *A.OLDER], cells=A.CELLS, extra=A.EXTRA, added=[A.M.CUSUM(warmup_batches=1), A.M.ADAPTIVE], early=choice.EARLY, groups=GROUP)


def precheck() -> None:
    from . import readings as X
    V.precheck()                                         # v5.22's: its filters and configurations are its specification's
    me, s, minutes = SimpleNamespace(SPEC=str(ROOT / SPEC)), filters.Settings(), 29.0 / filters.BOX
    four, twenty = S.NEW["R4"], S.NEW["P20"]
    want = dict(h=[s.h], m=[s.memory], shortest=[s.shortest], particles=[s.stay, s.jump, filters.ATOMS], distinct=[s.distinct], kernel=[round(filters.Q * 29.0, 4)],
                same=[round(filters.SAME_REGIME * minutes, 2), filters.CLOUDS], r4=[len(four), four[0], four[-1]], full=[S.FULL, four[0], four[S.FULL - 1]], p20=[len(twenty), twenty[0], twenty[-1]], clear=[X.CLEAR, X.ENSEMBLES],
                harm=[X.HARM], first=[X.FIRST], grid=[X.GRID],
                step=[filters.STEP], early=[choice.EARLY], uniform=[100 * filters.UNIFORM["profile"]], configurations=[sum(len(A.cells(k)) for k in GROUP)])
    got = R.numbers_in(me, dict(
        h=r"h = (0\.\d+) per batch", m=r"m = (0\.\d+)", shortest=r"a regime of fewer than (\d+) batches is not stored", particles=r"([\d,]+) stay particles, (\d+) points .*?(\d+) atoms",
        distinct=r"fewer than a share of (0\.\d+)", kernel=r"sd (0\.\d+) min", same=r"within (1\.\d+) min .*?at most (\d+)", r4=r"R4: (\d+) redraws, stream seeds = split ids (\d+)-(\d+)",
        full=r"on the first (\d+), (\d+)-(\d+)",
        p20=r"P20: (\w+) redraws, (\d+)-(\d+)", clear=r"mean gain at least (0\.\d+) min .*?at least (\w+) of the five ensembles", harm=r"upper end below (0\.\d+) min: NO HARM WITHIN",
        first=r"upper end below (0\.\d+) min: no harm within", grid=r"differ by at most (0\.\d+) min",
        step=r"\(sd (\d\.\d+) times the regime", early=r"\"First two batches\", batches 1 to (\d+)", uniform=r"(\d+) % of the points uniform", configurations=r"(\d+) configurations under every emulator"))
    R.compare(me, want, got)


def source() -> dict:
    """Where E comes from: v5.21's freeze record and the networks used, by digest.  Every job loads the files by these digests (recall_nine.networks.load)."""
    f = ROOT / V521 / "freeze.json"
    nets = {k: v["sha256"] for k, v in read_json(f)["networks"].items() if v["kind"] == V.N.NINE and f"E {v['ensemble']}" in A.EMULATORS}
    return dict(folder=V521, freeze=sha256(f), networks=nets)


def old_records() -> str:
    """One digest over v5.22's records on PAPER and MODE0 that this study reads."""
    return hashlib.sha256("".join(f"{p.name} {sha256(p)}\n" for p in sorted((ROOT / V522).glob("*.json")) if re.search("_(PAPER|MODE0)_", p.name)).encode()).hexdigest()


def old_digests() -> List[str]:
    """The digests of all streams of redraws in v5.22's records."""
    return sorted({read_json(f)["digest"] for d in ("stage1", "stage2") for f in (ROOT / V522).parent.glob(f"{d}/ours_*.json") if not re.search("_(PAPER|MODE0)_", f.name)})


def basis(given: dict, real: bool) -> dict:
    libs = {k: metadata.version(k) for k in ("gpytorch", "linear-operator")}
    code = {**R.code(), **{p: sha256(ROOT / p) for p in CODE}}
    b = json.loads(json.dumps(dict(study=VERSION, development=not real, given=given, plan=launch(given, real), source=source(), constants=constants(), versions=dict(versions(), **libs),
                                   code=code, data=dict(R.data(), **{V522: old_records()}), digests=old_digests())))
    return dict(b, key=hashlib.sha256(json.dumps(b, sort_keys=True).encode()).hexdigest())


def beside() -> Dict[str, str]:
    return {p: sha256(ROOT / p) for p in (SPEC, LAUNCHER, *SUMMARY)}


def changed(old: dict, now: dict) -> List[str]:
    out = []
    for k, v in now.items():
        if k != "key" and old.get(k) != v:
            out += [f"{k} {i}" for i in sorted({*v, *old.get(k, {})}) if old.get(k, {}).get(i) != v.get(i)] if isinstance(v, dict) and isinstance(old.get(k), dict) else [k]
    return out


def check_launch(out, real: bool) -> None:
    if not real:
        inside = [d for d in (DIR, *V.FOLDERS) if common.in_folder(out, str(ROOT / d))]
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
    K.ensembles(V521, True)                              # v5.21's own check of its folder, once per launch
    m, f = basis(given, real), Path(out) / "manifest.json"
    if f.is_file():
        old = read_json(f)
        diff = changed(old, m)
        if diff:
            fail(f"{f} is the manifest of other runs (different: {', '.join(diff[:8])}); records of two versions are not mixed{R.advice(diff)}")
        return old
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


def old_ours(u: S.Unit) -> dict:
    return read_json(ROOT / V522 / f"ours_{u.name}.json")


def same_as_v522(r: dict, u: S.Unit) -> int:
    """Compares free and free-q, particles and grid, with v5.22's record of the same run, where there is one; stops at any other number.  Gives how many were compared."""
    if not (ROOT / V522 / f"ours_{u.name}.json").is_file():
        return 0
    old, n = old_ours(u), 0
    if old["digest"] != r["digest"]:
        fail(f"{u.name}: not v5.22's stream")
    for k in (*A.OLDER, *(f"{k} grid" for k in A.OLDER)):
        if old["free"][r["emulator"]][k] != r["laws"][k]:
            fail(f"{u.name}, {r['emulator']}, {k}: not v5.22's numbers")
        n += len(r["laws"][k])
    return n


def ours_job(out, m: dict, job: tuple, real: bool) -> dict:
    u, _, (e,) = job
    st, (emu, sets, rec) = S.make(u, real), V.loaded(m, [e])
    if real and u.arm in S.NEW and C.digest(st) in m["digests"]:
        fail(f"{u.name}: a stream of v5.22")
    r = A.ours(st, e, emu, sets, rec)
    return dict(r, same_as_v522=same_as_v522(r, u))


def rivals_job(out, m: dict, job: tuple, real: bool, only: Optional[str] = None) -> dict:
    u, method, es = job
    st, (emu, sets, rec) = S.make(u, real), V.loaded(m, es)
    mine = {e: record(out, f"ours_{u.name}_{tag(e)}", m) for e in es}
    if any(r["digest"] != C.digest(st) for r in mine.values()):
        fail(f"{u.name}: not the stream of our filters")
    return dict(S.about(st), method=method, runs=A.rivals(st, method, es, {e: r["s2"] for e, r in mine.items()}, sets, rec, only))


def distinct(out, m: dict) -> int:
    """Checks that every redraw has rows or an order of its own, none of them v5.22's in the study.  How many there are."""
    seen = {}
    for name, (u, _, _) in jobs("ours", m["plan"]).items():
        if u.arm in S.NEW:
            seen.setdefault(u.name, set()).add(record(out, name, m)["digest"])
    every = [d for v in seen.values() for d in v]
    if any(len(v) != 1 for v in seen.values()) or len({*every}) != len(every):
        fail("two redraws are the same stream, or one is not the same under every emulator")
    if not m["development"] and {*every} & {*m["digests"]}:
        fail("a new redraw is a stream of v5.22")
    return len(every)


def chosen(out, m: dict) -> dict:
    """The choice of the rival from the records of the rivals part: {"A", "E": choice.choose} and the digests of these records.  The same numbers whenever it is called."""
    plan, tables, files = m["plan"], {}, {}
    for name, (u, method, es) in jobs("rivals", plan).items():
        r, files[name] = record(out, name, m), sha256(Path(out) / f"{name}.json")
        if [(v["emulator"], v["cell"]) for v in r["runs"]] != [(e, c) for e in es for c in A.cells(method)] or r["unit"] != list(u):
            fail(f"{name}: not the runs of this job")
        for v in r["runs"]:
            tables.setdefault(v["emulator"], {}).setdefault(u.name, {})[f"{method} {v['cell']}"] = choice.score(v["theta"], r["truth"], r["segments"])
    first, groups = [u.name for u in halves(plan)[0]], {g: [e for e in plan["emulators"] if (e == "A") == (g == "A")] for g in ("A", "E")}
    return dict(groups={g: choice.choose({e: tables[e] for e in es}, first) for g, es in groups.items() if es}, records=files)


def selection_job(out, m: dict, job: tuple, real: bool) -> dict:
    late = [n for n in jobs("winner", m["plan"]) if ended(out, n)]
    if late:
        fail(f"the choice is not made again: {len(late)} winner jobs are there")
    return dict(chosen(out, m), redraws=distinct(out, m))


def frozen(out, m: dict) -> dict:
    """The groups of selection.json, after a check that they and the digests are what the rivals' records give and that every winner is one of the configurations of the design."""
    made, again = record(out, "selection", m), json.loads(json.dumps(chosen(out, m)))
    if any(made.get(k) != v for k, v in again.items()):
        fail("selection.json is not the choice that these records give")
    odd = {v["winner"] for v in made["groups"].values()} - {f"{k} {c}" for k in m["plan"]["methods"] for c in A.cells(k)}
    if odd:
        fail(f"selection.json: {', '.join(sorted(odd))} is not one of the configurations of the design")
    return made["groups"]


def winner_job(out, m: dict, job: tuple, real: bool) -> dict:
    u, _, (e,) = job
    method, cell = frozen(out, m)["A" if e == "A" else "E"]["winner"].split(" ", 1)
    return dict(rivals_job(out, m, (u, method, [e]), real, cell), selection=sha256(Path(out) / "selection.json"))


def report_job(out, m: dict, job: tuple, real: bool) -> dict:
    from . import report
    return report.make(out, m, {p: v for p, v in beside().items() if m["beside"].get(p) != v})


def unlisted() -> List[str]:
    """Repository modules this process has imported and the manifest does not hold."""
    return [p for p in V.unlisted() if p not in (*CODE, *SUMMARY)]


def run(name: str, out, real: bool) -> dict:
    import torch
    torch.set_num_threads(1)
    t0, m = time.perf_counter(), read_manifest(out, real)
    part = next((p for p in PARTS if name in jobs(p, m["plan"])), None) or fail(f"{name}: not a job of this launch")
    miss = [n for p in PARTS[:PARTS.index(part)] for n in jobs(p, m["plan"]) if not ended(out, n) and not optional(n)]
    if miss:
        fail(f"{part}: {len(miss)} jobs of an earlier part are not there yet ({' '.join(miss[:3])})")
    if part in ("rivals", "selection") and ended(out, "selection"):
        fail(f"{name}: the choice of the rival has been made, it and what it rests on stay")
    if part == "report":
        for f in ("report.md", "report.json"):
            (Path(out) / f).unlink(missing_ok=True)
    r = dict(ours=ours_job, rivals=rivals_job, selection=selection_job, winner=winner_job, report=report_job)[part](out, m, jobs(part, m["plan"])[name], real)
    text, more = r.pop("markdown", None), unlisted()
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
    ap.add_argument("--study", action="store_true")
    ap.add_argument("--missing", action="store_true")
    ap.add_argument("--needed", action="store_true")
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
        print("\n".join(n for n in jobs(a.name, read_json(Path(a.out) / "manifest.json")["plan"]) if not (a.missing and ended(a.out, n)) and not (a.needed and optional(n))))
    elif a.cmd == "run":
        r = run(a.name, a.out, a.study)
        print(f"{VERSION}: {a.name}, {r['job_seconds']:.1f} s")                  # never a result
    return 0


if __name__ == "__main__":
    sys.exit(main())
