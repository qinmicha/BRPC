"""The runner of v5.30 (docs/notes/v530_spec.md, binding).  Run from the repository root:

    python -m tools.recall_learn.run_v530 manifest --out FOLDER (--study | --streams N [--full N --kinds R4,SWING --methods C-E --emulators "A,E 52100"])
    python -m tools.recall_learn.run_v530 jobs PART --out FOLDER [--missing [--needed]]           --needed: without the jobs that nothing waits for
    python -m tools.recall_learn.run_v530 run JOB --out FOLDER [--study]             one job: FOLDER/JOB.json, written last: a job whose JSON exists has ended
    python -m tools.recall_learn.run_v530 precheck                                   the constants of the code are the specification's

PARTS; a part starts when the one before is complete:
    ours       ours_SWING_s4530_k4530_E52100          our arms and the grids, one stream, one emulator
    rivals     rivals_C-E_SWING_s4530_k4530_E52100    every configuration of the paper's code on the first 12 SWING redraws and on MODE0, particle seed 0; C-E takes all ensembles in one job,
                                                      B-E two, RRA one (named by the first)
    selection  selection                              under A and under E the configuration with the lowest mean RMSE on these 12 (recall_static.choice), with the scores and the digests of the
                                                      records it was made from.  Written once: neither it nor a rivals job of SWING is run again after it, and it is not made while a winner job
                                                      of SWING is there
    winner     winner_SWING_s4542_k4542_E52100        that configuration alone on the later SWING redraws; on R4, all 24, v5.28's frozen winner (arms.FROZEN)
    report     report                                 report.json, then report.md
A job on PAPER or MODE0 serves no reading: if it fails, the others go on, the report names it, and the launcher's exit code is 1.  The report is made again whenever a record is newer than it.
Every winner job on SWING and the report check selection.json against the records it came from and against the list of configurations (frozen).
Where v5.22 and v5.28 have the same run (PAPER, MODE0; in development the old redraws), `free-q` and `memory` must give their records number for number (same_as_before).

THE MANIFEST is the freeze record.  Its key covers what a RECORD depends on: streams, jobs' design, constants, the source of E (v5.21's freeze record and the 25 networks by digest), the code
that makes records (RUNS, what it imports of the other packages, calib), data, the older records that are read, library versions.  Every job makes it again and compares.  The specification, the
launcher and what only reads records (SUMMARY) have their digests beside the key; the report names every one that has changed since.
--study: committed files only, folder figs/recall/s30, the new redraws.  Otherwise DEVELOPMENT (streams.py) and any folder outside the studies'."""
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

import tools.compare_brpc_plantsim as C
from tools.recall_compare import run_v522 as V
from tools.recall_emulator.run_v519 import read_json, sha256, write_bytes, write_json
from tools.recall_explore import common, core
from tools.recall_nine import run_companion as K
from tools.recall_nine import runner as R
from tools.recall_refit.run_v520 import versions
from tools.recall_static import choice
from tools.recall_static import run_v528 as B
from tools.recall_static.run_v528 import GROUP, SETTINGS, changed, ended, groups, tag

from . import arms as A
from . import fail, filters, unused
from . import streams as S

ROOT = Path(__file__).resolve().parents[2]
VERSION, SPEC, DIR, LAUNCHER = "v5.30", "docs/notes/v530_spec.md", "figs/recall/s30", "figs/recall/logs/s30_v530_run.sh"
V528 = B.DIR
RUNS = tuple(f"tools/recall_learn/{m}.py" for m in ("__init__", "filters", "streams", "arms", "unused", "run_v530"))
SUMMARY = tuple(f"tools/recall_learn/{m}.py" for m in ("readings", "report"))
CODE = tuple(dict.fromkeys((*RUNS, *B.CODE)))
COMMITTED = tuple(dict.fromkeys((*B.COMMITTED, "tools/recall_learn", LAUNCHER, SPEC)))
FOLDERS = (DIR, V528, "figs/recall/s29", *V.FOLDERS)
PARTS = ("ours", "rivals", "selection", "winner", "report")


# ------------------------------------------------------------------------------------------------------------ streams and jobs
def launch(given: dict, real: bool) -> dict:
    if real:
        if given:
            fail("the study has the specification's streams, methods and emulators")
        return dict(units=[list(u) for u in S.units(True)], methods=list(GROUP), emulators=list(A.EMULATORS), full=S.FULL)
    n, some = int(given.get("streams") or 0), lambda k, every: [v for v in every if v in (given.get(k) or ",".join(every)).split(",")]
    kinds, full = some("kinds", S.KINDS), int(given.get("full") or n)
    if not 1 <= full <= n <= 3 or not kinds:
        fail("a development run needs --streams, 1 to 3 of every kind, and --full not above it")
    return dict(units=[list(u) for u in S.units(False, n) if u.arm in kinds], methods=some("methods", GROUP), emulators=some("emulators", A.EMULATORS), full=full)


def units(plan: dict) -> List[S.Unit]:
    return [S.Unit(*u) for u in plan["units"]]


def halves(plan: dict) -> tuple:
    """(the SWING streams on which every configuration runs and the rival is chosen, the later ones, on which the winner alone runs)."""
    of = [u for u in units(plan) if u.arm == "SWING"]
    return of[:plan["full"]], of[plan["full"]:]


def jobs(part: str, plan: dict) -> Dict[str, tuple]:
    """{name: (unit, method or None, emulators)} in the order they run: the slow kinds first."""
    first, later = halves(plan)
    if part == "report":
        return {"report": ()}
    if part == "selection":
        return {"selection": ()} if first and plan["methods"] else {}
    if part == "winner":
        on = (later if plan["methods"] else []) + [u for u in units(plan) if u.arm == "R4" and A.FROZEN.split()[0] in plan["methods"]]
        return {f"winner_{u.name}_{tag(e)}": (u, None, [e]) for u in on for e in reversed(plan["emulators"])}
    if part == "ours":
        slow = sorted(units(plan), key=lambda u: ("PAPER", "P20", "MODE0", "SWING", "MIX", "R4").index(u.arm))
        return {f"ours_{u.name}_{tag(e)}": (u, None, [e]) for u in slow for e in reversed(plan["emulators"])}
    on = first + [u for u in units(plan) if u.arm == "MODE0" and u.particle == 0]
    return {f"rivals_{m}_{u.name}_{g}": (u, m, es) for m in plan["methods"] for u in on for g, es in reversed(groups(plan, m).items())}


def optional(job: str) -> bool:
    """A job without which the others go on (module text)."""
    return any(f"_{k}_" in job for k in S.KNOWN)


# ------------------------------------------------------------------------------------------------------------ specification and manifest
def constants() -> dict:
    return dict(filter={k: a._asdict() for k, a in A.OURS.items()}, prior=filters.Counts(filters.Settings()).prior.tolist(), hazard=[filters.ONE, filters.FIRST], points=filters.POINTS, frozen=A.FROZEN,
                swing=[*S.PERIOD, *S.AGAIN], mix=[*S.LEVELS, S.STRETCH], v528=B.constants())


def precheck() -> None:
    from . import readings as X
    B.precheck()                                         # v5.28's and v5.22's: their filters and configurations are their specifications'
    me, a, new, (lo, *_, hi) = SimpleNamespace(SPEC=str(ROOT / SPEC)), filters.Settings(), S.NEW, filters.SCALES[1:]
    pick = lambda k: [len(new[k]), new[k][0], new[k][-1]]
    want = dict(scales=[len(a.scales), 1 / lo, 1 / hi], hazard=[filters.ONE, filters.FIRST], constant=[filters.CONSTANT], m=[a.memory], stay=[a.stay, a.floor], jump=[a.jump, filters.ATOMS],
                shortest=[a.shortest], distinct=[a.distinct], points=[filters.POINTS], r4=pick("R4"), swing=pick("SWING"), mix=pick("MIX"), p20=pick("P20"), full=[S.FULL], period=[*S.PERIOD], again=[*S.AGAIN],
                keep=[X.KEEP], follow=[X.FOLLOW], few=[X.FEW], clear=[X.CLEAR, X.ENSEMBLES], grid=[X.GRID], configurations=[sum(len(A.cells(k)) for k in GROUP)])
    got = R.numbers_in(me, dict(
        scales=r"(\w+) scales, 0 and R/(\d+) to R/(\d+)", hazard=r"h_t = \((\d) \+ n_t\) / \((\d+) \+ t - 1\)", constant=r"a = (0\.\d+) for q = 0", m=r"m = (0\.\d+)", stay=r"([\d,]+) stay particles, at least (\d+) for every q",
        jump=r"(\d+) guided points and (\d+) atoms", shortest=r"at least (\d+) batches", distinct=r"fewer than a share of (0\.\d+)", points=r"The grid \((\d+) points\)", r4=r"\*\*R4\*\*: (\d+) new redraws, (\d+)-(\d+)",
        swing=r"\*\*SWING\*\* \(drift\): (\d+) redraws, (\d+)-(\d+)", mix=r"\*\*MIX\*\* \(switching\): (\d+) redraws, (\d+)-(\d+)", p20=r"\*\*P20\*\*: (\d+) redraws, (\d+)-(\d+)", full=r"on the first (\d+) redraws of SWING",
        period=r"P log-uniform on (\d+) to ([\d,]+) rows", again=r"a P from (\d+) to (\d+) is drawn again", keep=r"\*\*K\*\* \(R4\).*?margin (0\.\d+) min", follow=r"\*\*F\*\* \(SWING\).*?margin (0\.\d+) min",
        few=r"\*\*N\*\* \(P20.*?margin (0\.\d+) min", clear=r"mean at least (0\.\d+) min and, under E, at least (\d) of 5 ensembles", grid=r"differ by at most (0\.\d+) min", configurations=r"all (\d+) configurations"))
    R.compare(me, want, got)
    if f'"{A.FROZEN.split(" ", 1)[1]}"' not in R.spec_text(me):
        fail(f"{SPEC} does not name the frozen rival")


def frozen_before() -> str:
    """The digest of v5.28's selection.json, after a check that its winners are arms.FROZEN."""
    f = ROOT / V528 / "selection.json"
    if {v["winner"] for v in read_json(f)["groups"].values()} != {A.FROZEN}:
        fail(f"{f}: not the rival that this study takes for v5.28's")
    return sha256(f)


def old_file(u: S.Unit, e: str) -> Path:
    return ROOT / V528 / f"ours_{u.name}_{tag(e)}.json"


def old_records() -> Dict[str, str]:
    """Digests over the records of v5.22 and v5.28 on PAPER and MODE0 that same_as_before reads, and v5.28's choice."""
    new = hashlib.sha256("".join(f"{p.name} {sha256(p)}\n" for p in sorted((ROOT / V528).glob("ours_*.json")) if optional(p.name)).encode()).hexdigest()
    return {B.V522: B.old_records(), V528: new, f"{V528}/selection.json": frozen_before()}


def old_digests() -> List[str]:
    """The digests of all streams of redraws in the records of v5.22 and v5.28."""
    return sorted({*B.old_digests(), *(read_json(f)["digest"] for f in (ROOT / V528).glob("ours_*_A.json") if not optional(f.name))})


def basis(given: dict, real: bool) -> dict:
    libs = {k: metadata.version(k) for k in ("gpytorch", "linear-operator")}
    code = {**R.code(), **{p: sha256(ROOT / p) for p in CODE}}
    b = json.loads(json.dumps(dict(study=VERSION, development=not real, given=given, plan=launch(given, real), source=B.source(), constants=constants(), versions=dict(versions(), **libs),
                                   code=code, data=dict(R.data(), **old_records()), digests=old_digests())))
    return dict(b, key=hashlib.sha256(json.dumps(b, sort_keys=True).encode()).hexdigest())


def beside() -> Dict[str, str]:
    return {p: sha256(ROOT / p) for p in (SPEC, LAUNCHER, *SUMMARY, *B.SUMMARY)}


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
            fail(f"numbers of the new redraws have been used: {'; '.join(r['used'][:6])}")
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


def same_as_before(r: dict, u: S.Unit) -> int:
    """Compares free-q with v5.22's record of the same run and memory with v5.28's, particles and grid, where there are any; stops at any other number.  Gives how many were compared."""
    if not r["real"]:
        return 0
    e, n, old = r["emulator"], 0, []
    if (ROOT / B.V522 / f"ours_{u.name}.json").is_file():
        o = B.old_ours(u)
        old.append((o["digest"], {k: o["free"][e][k] for k in ("free-q", "free-q grid")}))
    if old_file(u, e).is_file():
        o = read_json(old_file(u, e))
        old.append((o["digest"], {k: o["laws"][k] for k in ("memory", "memory grid")}))
    for digest, laws in old:
        if digest != r["digest"]:
            fail(f"{u.name}: not the stream of the older record")
        for k, theta in laws.items():
            if theta != r["laws"][k]:
                fail(f"{u.name}, {e}, {k}: not the older record's numbers")
            n += len(theta)
    return n


def ours_job(out, m: dict, job: tuple, real: bool) -> dict:
    u, _, (e,) = job
    st, (emu, sets, rec) = S.make(u, real), V.loaded(m, [e])
    if real and u.arm in S.NEW and C.digest(st) in m["digests"]:
        fail(f"{u.name}: a stream of v5.22 or v5.28")
    r = A.ours(st, e, emu, sets, rec)
    return dict(r, same_as_before=same_as_before(r, u))


def rivals_job(out, m: dict, job: tuple, real: bool, only: Optional[str] = None) -> dict:
    u, method, es = job
    st, (emu, sets, rec) = S.make(u, real), V.loaded(m, es)
    mine = {e: record(out, f"ours_{u.name}_{tag(e)}", m) for e in es}
    if any(r["digest"] != C.digest(st) for r in mine.values()):
        fail(f"{u.name}: not the stream of our filters")
    return dict(S.about(st), method=method, runs=A.rivals(st, method, es, {e: r["s2"] for e, r in mine.items()}, sets, rec, only))


def distinct(out, m: dict) -> int:
    """Checks that every redraw has rows or an order of its own, none of them v5.22's or v5.28's in the study.  How many there are."""
    seen = {}
    for name, (u, _, _) in jobs("ours", m["plan"]).items():
        if u.arm in S.NEW:
            seen.setdefault(u.name, set()).add(record(out, name, m)["digest"])
    every = [d for v in seen.values() for d in v]
    if any(len(v) != 1 for v in seen.values()) or len({*every}) != len(every):
        fail("two redraws are the same stream, or one is not the same under every emulator")
    if not m["development"] and {*every} & {*m["digests"]}:
        fail("a new redraw is a stream of v5.22 or v5.28")
    return len(every)


def chosen(out, m: dict) -> dict:
    """The choice of the rival from the records of the rivals part on SWING: {"A", "E": choice.choose} and the digests of these records.  The same numbers whenever it is called."""
    plan, tables, files = m["plan"], {}, {}
    for name, (u, method, es) in jobs("rivals", plan).items():
        if u.arm != "SWING":
            continue
        r, files[name] = record(out, name, m), sha256(Path(out) / f"{name}.json")
        if [(v["emulator"], v["cell"]) for v in r["runs"]] != [(e, c) for e in es for c in A.cells(method)] or r["unit"] != list(u):
            fail(f"{name}: not the runs of this job")
        for v in r["runs"]:
            tables.setdefault(v["emulator"], {}).setdefault(u.name, {})[f"{method} {v['cell']}"] = choice.score(v["theta"], r["truth"], r["segments"])
    first, sets = [u.name for u in halves(plan)[0]], {g: [e for e in plan["emulators"] if (e == "A") == (g == "A")] for g in ("A", "E")}
    return dict(groups={g: choice.choose({e: tables[e] for e in es}, first) for g, es in sets.items() if es}, records=files)


def selection_job(out, m: dict, job: tuple, real: bool) -> dict:
    late = [n for n, (u, _, _) in jobs("winner", m["plan"]).items() if u.arm == "SWING" and ended(out, n)]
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
    if u.arm == "R4":                                    # nothing is chosen there
        method, cell = A.FROZEN.split(" ", 1)
        return rivals_job(out, m, (u, method, [e]), real, cell)
    method, cell = frozen(out, m)["A" if e == "A" else "E"]["winner"].split(" ", 1)
    return dict(rivals_job(out, m, (u, method, [e]), real, cell), selection=sha256(Path(out) / "selection.json"))


def report_job(out, m: dict, job: tuple, real: bool) -> dict:
    from . import report
    return report.make(out, m, {p: v for p, v in beside().items() if m["beside"].get(p) != v})


def unlisted() -> List[str]:
    """Repository modules this process has imported and the manifest does not hold (v5.28's report lends this one its table and number formats: no record depends on it)."""
    return [p for p in B.unlisted() if p not in (*CODE, *SUMMARY)]


def run(name: str, out, real: bool) -> dict:
    import torch
    torch.set_num_threads(1)
    t0, m = time.perf_counter(), read_manifest(out, real)
    part = next((p for p in PARTS if name in jobs(p, m["plan"])), None) or fail(f"{name}: not a job of this launch")
    miss = [n for p in PARTS[:PARTS.index(part)] for n in jobs(p, m["plan"]) if not ended(out, n) and not optional(n)]
    if miss:
        fail(f"{part}: {len(miss)} jobs of an earlier part are not there yet ({' '.join(miss[:3])})")
    if part in ("rivals", "selection") and not optional(name) and ended(out, "selection"):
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
    for k in ("study", "missing", "needed"):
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
        print("\n".join(n for n in jobs(a.name, read_json(Path(a.out) / "manifest.json")["plan"]) if not (a.missing and ended(a.out, n)) and not (a.needed and optional(n))))
    elif a.cmd == "run":
        r = run(a.name, a.out, a.study)
        print(f"{VERSION}: {a.name}, {r['job_seconds']:.1f} s")                  # never a result
    return 0


if __name__ == "__main__":
    sys.exit(main())
