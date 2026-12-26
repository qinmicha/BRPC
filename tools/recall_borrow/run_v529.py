"""The runner of v5.29 (docs/notes/v529_spec.md, binding), on the pattern of v5.28's (recall_static.run_v528), whose functions it takes by import where they are free of that study.  From the repository root:

    python -m tools.recall_borrow.run_v529 manifest --out FOLDER (--study | --streams N [--full N --kinds R4,R20 --methods C-E --emulators "A,E 52100"])
    python -m tools.recall_borrow.run_v529 jobs PART --out FOLDER [--missing]
    python -m tools.recall_borrow.run_v529 run JOB --out FOLDER [--study]            one job: FOLDER/JOB.json, written last: a job whose JSON exists has ended
    python -m tools.recall_borrow.run_v529 precheck                                  the constants of the code are the specification's
    python -m tools.recall_borrow.run_v529 waits                                     whether v5.28's particle-grid check R lets this study start

PARTS; a part starts when the one before is complete:
    kernel     kernel_E52100                       l and rho of the discrepancy for an emulator, from the rows of mode 0
    ours       ours_R4_s4300_k4300_E52100          our arms, one stream, one emulator
    rivals     rivals_C-E_R4_s4300_k4300_E52100    every configuration of the paper's code on the first streams of a kind; C-E takes all ensembles in one job, B-E two, RRA one (named by the first)
    selection  selection                           for R4 and R20, under A and under E, two configurations: Y, the lowest mean RMSE of the response from the second batch on, and T, the lowest mean RMSE of theta
                                                   (choice.py), with the scores and the digests of the records.  Written once: neither it nor a rivals job is run again after it, and it is not made
                                                   while a winner job is there
    winner     winner_R4_s4312_k4312_E52100        these two alone (one run if they are the same) on the later streams
    report     report                              report.json, then report.md; made again whenever a record is newer than it
Every winner job and the report check selection.json against the records it came from and against the list of configurations (frozen).

WAITS.  The study starts only after v5.28 has ended and only if there the particles agreed with the grid (its reading R) on R4 and P20 under both emulator groups, with the filter code that is here now.  Read at every
launch from figs/recall/s28/report.json; what was read stands in the manifest beside the key, with v5.28's other cells.
THE MANIFEST is the freeze record.  Its key covers what a RECORD depends on, as in v5.28.  Every job makes it again and compares.  The specification, the launcher and what only reads records (SUMMARY) have their digests
beside the key; the report names every one that has changed since.
--study: committed files only, folder figs/recall/s29, the new redraws.  Otherwise DEVELOPMENT: the three old redraws of v5.22 and any folder outside the studies'."""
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
from typing import Dict, List, Optional

import tools.compare_brpc_plantsim as C
from tools.recall_compare import run_v522 as V
from tools.recall_emulator.run_v519 import read_json, sha256, write_bytes, write_json
from tools.recall_explore import common, core
from tools.recall_memory import kernel as K
from tools.recall_nine import run_companion as COMPANION
from tools.recall_nine import runner as R
from tools.recall_refit.run_v520 import versions
from tools.recall_static import run_v528 as V28
from tools.recall_static.run_v528 import GROUP, changed, ended, groups, tag

from . import arms as A
from . import choice, discrepancy, fail
from . import streams as S

ROOT = Path(__file__).resolve().parents[2]
VERSION, SPEC, DIR, LAUNCHER = "v5.29", "docs/notes/v529_spec.md", "figs/recall/s29", "figs/recall/logs/s29_v529_run.sh"
RUNS = tuple(f"tools/recall_borrow/{m}.py" for m in ("__init__", "laws", "discrepancy", "streams", "arms", "choice", "run_v529"))
SUMMARY = tuple(f"tools/recall_borrow/{m}.py" for m in ("readings", "report"))
USED = tuple(f"tools/recall_memory/{m}.py" for m in ("__init__", "kernel", "streams"))
CODE = tuple(dict.fromkeys((*RUNS, *USED, *V28.CODE)))
READS = (*SUMMARY, *V28.SUMMARY)                         # only read records; v5.28's readings.py gives the intervals
COMMITTED = tuple(dict.fromkeys((*V28.COMMITTED, "tools/recall_memory", "tools/recall_borrow", LAUNCHER, SPEC)))
PARTS, SETTINGS = ("kernel", "ours", "rivals", "selection", "winner", "report"), ("streams", "full", "kinds", "methods", "emulators")
NEEDED = tuple(f"{k} {g}" for k in ("R4", "P20") for g in ("E", "A"))                      # v5.28's cells of R without which the study does not start


# ------------------------------------------------------------------------------------------------------------ streams and jobs
def launch(given: dict, real: bool) -> dict:
    if real:
        if given:
            fail("the study has the specification's streams, methods and emulators")
        return dict(units=[list(u) for u in S.units(True)], methods=list(GROUP), emulators=list(A.EMULATORS), full=dict(S.FULL))
    n, some = int(given.get("streams") or 0), lambda k, every: [v for v in every if v in (given.get(k) or ",".join(every)).split(",")]
    kinds, full, methods, emulators = some("kinds", S.KINDS), int(given.get("full") or n), some("methods", GROUP), some("emulators", A.EMULATORS)
    if not 1 <= full <= n <= len(S.OLD) or not kinds or not methods or not emulators:
        fail("a development run needs --streams, 1 to 3 of v5.22's old redraws, --full not above it, and a kind, a method and an emulator of the study")
    return dict(units=[list(u) for u in S.units(False, n) if u.arm in kinds], methods=methods, emulators=emulators, full={k: full for k in kinds})


def halves(plan: dict, kind: str) -> tuple:
    """(the streams of a kind on which every configuration runs and the rivals are chosen, the later ones, on which the winners alone run)."""
    mine = [u for u in (S.Unit(*u) for u in plan["units"]) if u.arm == kind]
    return mine[:plan["full"][kind]], mine[plan["full"][kind]:]


def cells(plan: dict) -> Dict[str, tuple]:
    """{"R4 A": (kind, emulators)}: what is chosen and read by itself."""
    out = {}
    for kind in plan["full"]:
        for g in ("A", "E"):
            es = [e for e in plan["emulators"] if (e == "A") == (g == "A")]
            if es:
                out[f"{kind} {g}"] = (kind, es)
    return out


cell_of = lambda u, e: f"{u.arm} {'A' if e == 'A' else 'E'}"


def jobs(part: str, plan: dict) -> Dict[str, tuple]:
    """{name: (unit, method or None, emulators)} in the order they run: the slow ones first."""
    first, later = ([u for k in plan["full"] for u in halves(plan, k)[i]] for i in (0, 1))
    if part == "kernel":
        return {f"kernel_{tag(e)}": (None, None, [e]) for e in plan["emulators"]}
    if part == "ours":
        return {f"ours_{u.name}_{tag(e)}": (u, None, [e]) for u in first + later for e in reversed(plan["emulators"])}
    if part == "rivals":
        return {f"rivals_{m}_{u.name}_{g}": (u, m, es) for m in plan["methods"] for u in first for g, es in reversed(groups(plan, m).items())}
    if part == "winner":
        return {f"winner_{u.name}_{tag(e)}": (u, None, [e]) for u in later for e in reversed(plan["emulators"])}
    return {part: ()}


# ------------------------------------------------------------------------------------------------------------ specification and manifest
def constants() -> dict:
    return dict(v528=V28.constants(), births=[discrepancy.BIRTH, discrepancy.SMALL], arms=list(A.FORECASTS), by=choice.BY, copies=list(choice.COPIES), starts=K.MODE0_STARTS, box=K.BOX, groups=GROUP)


def precheck() -> None:
    from . import readings as X
    V28.precheck()                                       # v5.28's: its filter and configurations are its specification's
    me, a, z = SimpleNamespace(SPEC=str(ROOT / SPEC)), A.OURS["memory"], A.OURS["static"]
    four, twenty = S.NEW["R4"], S.NEW["R20"]
    want = dict(filter=[a.h, a.memory, a.shortest, a.stay, a.jump, V28.filters.ATOMS], static=[z.memory], births=[discrepancy.BIRTH, discrepancy.SMALL],
                r4=[len(four), four[0], four[-1], four[0], four[S.FULL["R4"] - 1], four[S.FULL["R4"]], four[-1]], r20=[len(twenty), twenty[0], twenty[-1], twenty[0], twenty[S.FULL["R20"] - 1], twenty[S.FULL["R20"]], twenty[-1]],
                clear=[X.CLEAR["R4"], X.CLEAR["R20"], X.ENSEMBLES], history=[X.HISTORY], first=[X.FIRST], theta=[X.THETA], control=[X.CONTROL, X.GRID], configurations=[sum(len(A.cells(k)) for k in GROUP)])
    half = r"(\d+) redraws, (?:stream seeds = split ids )?(\d+)-(\d+);.*?Choice on (\d+)-(\d+), winners alone on (\d+)-(\d+)"
    got = R.numbers_in(me, dict(
        filter=r"h (0\.\d+), m (0\.\d+), shortest stored regime (\d+) batches, ([\d,]+) \+ (\d+) \+ (\d+) per cloud", static=r"filter without memory \(m = (\d)\)", births=r"each b with more than (0\.\d+) of the mass .*?each k with more than (0\.\d+)",
        r4=r"R4 \(setting B, main\): " + half, r20=r"R20 \(second, .*?\): " + half, clear=r"mean ratio <= (0\.\d+) on R4 and <= (0\.\d+) on R20 .*?a mean below 1 in at least (\d) of 5 ensembles",
        history=r"HELPS CLEARLY: upper end below 1 and mean <= (0\.\d+)", first=r"upper end <= (1\.\d+): NO PRICE", theta=r"Upper end below (0\.\d+): NO LOSS WITHIN", control=r"on REV above (\d\.\d), and .*?within (0\.\d+) min",
        configurations=r"v5\.28's (\d+) configurations"))
    R.compare(me, want, got)


def waits(folder=None) -> dict:
    """v5.28's reading R as this study needs it (module text): {"agree": {cell: bool}, "report": digest}.  Stops if v5.28 has not ended, or R fails in a cell of NEEDED, or it was another filter's."""
    d = Path(folder or ROOT / V28.DIR)
    if not all((d / f).is_file() for f in ("manifest.json", "report.json", "report.md")):
        fail(f"v5.28 has not ended: no report in {d.name}; this study waits for its reading R")
    m, r = read_json(d / "manifest.json"), read_json(d / "report.json")
    if (r.get("version"), r.get("manifest"), r.get("development")) != (V28.VERSION, m["key"], False) or [j for j in m["jobs"] if not ended(d, j) and not V28.optional(j)]:
        fail("v5.28's report is not that of its complete study, or a record is newer than it")
    if [p for p in ("tools/recall_static/filters.py", "tools/recall_static/arms.py") if m["code"].get(p) != sha256(ROOT / p)]:
        fail("v5.28's filter has changed since its study: its reading R is not one of this code")
    agree = {c: v["r"]["agree"] for c, v in r["readings"].items() if "r" in v}
    bad = [c for c in NEEDED if agree.get(c) is not True]
    if bad:
        fail(f"v5.28's reading R, particles against the grid, does not agree in {', '.join(bad)}: this study does not start")
    return dict(agree=agree, report=sha256(d / "report.json"))


def old_digests(real: bool) -> List[str]:
    """The digests of the redraws of v5.22 and, in the study, of v5.28."""
    new = {read_json(f)["digest"] for f in (ROOT / V28.DIR).glob("ours_*.json") if not re.search("_(PAPER|MODE0)_", f.name)} if real else set()
    return sorted({*V28.old_digests(), *new})


def basis(given: dict, real: bool) -> dict:
    libs = {k: metadata.version(k) for k in ("gpytorch", "linear-operator")}
    code = {**R.code(), **{p: sha256(ROOT / p) for p in CODE}}
    b = json.loads(json.dumps(dict(study=VERSION, development=not real, given=given, plan=launch(given, real), source=V28.source(), constants=constants(), versions=dict(versions(), **libs), code=code, data=R.data(),
                                   digests=old_digests(real))))
    return dict(b, key=hashlib.sha256(json.dumps(b, sort_keys=True).encode()).hexdigest())


def beside() -> Dict[str, str]:
    return {p: sha256(ROOT / p) for p in (SPEC, LAUNCHER, *READS)}


def check_launch(out, real: bool) -> None:
    if not real:
        inside = [d for d in (DIR, V28.DIR, *V.FOLDERS) if common.in_folder(out, str(ROOT / d))]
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
    read = waits() if real else {}
    COMPANION.ensembles(V28.V521, True)                  # v5.21's own check of its folder, once per launch
    m, f = basis(given, real), Path(out) / "manifest.json"
    if f.is_file():
        old = read_json(f)
        diff = changed(old, m)
        if diff:
            fail(f"{f} is the manifest of other runs (different: {', '.join(diff[:8])}); records of two versions are not mixed{R.advice(diff)}")
        return old
    m.update(commit=core.git("rev-parse", "HEAD"), beside=beside(), waits=read, jobs=[n for p in PARTS for n in jobs(p, m["plan"])])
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


def kernel_job(out, m: dict, job: tuple, real: bool) -> dict:
    (e,) = job[2]
    emu, sets, _ = V.loaded(m, [e])
    return A.kernel(e, emu, sets)


def ours_job(out, m: dict, job: tuple, real: bool) -> dict:
    u, _, (e,) = job
    st, (emu, sets, rec) = S.make(u, real), V.loaded(m, [e])
    if real and C.digest(st) in m["digests"]:
        fail(f"{u.name}: a stream of v5.22 or v5.28")
    k = record(out, f"kernel_{tag(e)}", m)
    return A.ours(st, e, emu, sets, rec, K.Kernel(k["l"], k["rho"]))


def rivals_job(out, m: dict, job: tuple, real: bool, only: Optional[str] = None) -> dict:
    u, method, es = job
    st, (emu, sets, rec) = S.make(u, real), V.loaded(m, es)
    mine = {e: record(out, f"ours_{u.name}_{tag(e)}", m) for e in es}
    if any(r["digest"] != C.digest(st) for r in mine.values()):
        fail(f"{u.name}: not the stream of our filters")
    rows = [[int(i) for i in b["rows"]] for b in st.batches]
    if any((r["rows"], r["segments"], r["truth"]) != (rows, S.about(st)["segments"], S.about(st)["truth"]) for r in mine.values()):
        fail(f"{u.name}: not the rows, segments and truth of our filters")
    return dict(S.about(st), rows=rows, method=method, runs=A.rivals(st, method, es, {e: r["s2"] for e, r in mine.items()}, sets, rec, only))


def distinct(out, m: dict) -> int:
    """Checks that every redraw has rows or an order of its own, none of them v5.22's or v5.28's in the study.  How many there are."""
    seen = {}
    for name, (u, _, _) in jobs("ours", m["plan"]).items():
        seen.setdefault(u.name, set()).add(record(out, name, m)["digest"])
    every = [d for v in seen.values() for d in v]
    if any(len(v) != 1 for v in seen.values()) or len({*every}) != len(every):
        fail("two redraws are the same stream, or one is not the same under every emulator")
    if not m["development"] and {*every} & {*m["digests"]}:
        fail("a new redraw is a stream of v5.22 or v5.28")
    return len(every)


def paired(out, m: dict, parts=("ours", "rivals")) -> Dict[str, dict]:
    """{stream: its rows, segments, truth, digest, unit} after a check that every record of these parts, of whatever emulator and method, has the same ones: forecasts are compared row by row."""
    seen = {}
    for part in parts:
        for name, (u, _, _) in jobs(part, m["plan"]).items():
            r = record(out, name, m)
            mine = {k: r.get(k) for k in ("rows", "segments", "truth", "digest", "unit")}
            if mine["unit"] != list(u) or not mine["rows"] or seen.setdefault(u.name, mine) != mine:
                fail(f"{name}: not the rows, segments and truth of the other records of {u.name}")
    return seen


def scored(run: dict, r: dict, rows) -> dict:
    """The score of one run: a record's stream r, the rows of its batches."""
    return dict(choice.response(run["forecast"], rows, r["segments"]), theta=choice.error(run["theta"], r["truth"]))


def chosen(out, m: dict) -> dict:
    """The choice of the rivals from the records of the rivals part: {"R4 A", ..: choice.choose} and the digests of these records.  The same numbers whenever it is called."""
    plan, tables, files, same = m["plan"], {}, {}, paired(out, m)
    for name, (u, method, es) in jobs("rivals", plan).items():
        r, files[name] = record(out, name, m), sha256(Path(out) / f"{name}.json")
        if [(v["method"], v["emulator"], v["cell"]) for v in r["runs"]] != [(method, e, c) for e in es for c in A.cells(method)] or r["unit"] != list(u):
            fail(f"{name}: not the runs of this job")
        for v in r["runs"]:
            tables.setdefault((u.arm, v["emulator"]), {}).setdefault(u.name, {})[f"{method} {v['cell']}"] = scored(v, r, same[u.name]["rows"])
    return dict(groups={c: choice.choose({e: tables[kind, e] for e in es}, [u.name for u in halves(plan, kind)[0]]) for c, (kind, es) in cells(plan).items()}, records=files)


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
    odd = {v["winner"] for g in made["groups"].values() for v in g.values()} - {f"{k} {c}" for k in m["plan"]["methods"] for c in A.cells(k)}
    if odd:
        fail(f"selection.json: {', '.join(sorted(odd))} is not one of the configurations of the design")
    return made["groups"]


def winners(group: dict) -> List[str]:
    """The configurations that run on the later streams of a cell: Y's, then T's if it is another."""
    return list(dict.fromkeys(group[r]["winner"] for r in choice.BY))


def winner_job(out, m: dict, job: tuple, real: bool) -> dict:
    u, _, (e,) = job
    made = [rivals_job(out, m, (u, method, [e]), real, cell) for method, cell in (w.split(" ", 1) for w in winners(frozen(out, m)[cell_of(u, e)]))]
    return dict({k: v for k, v in made[0].items() if k not in ("method", "runs")}, runs=[v for r in made for v in r["runs"]], selection=sha256(Path(out) / "selection.json"))


def report_job(out, m: dict, job: tuple, real: bool) -> dict:
    from . import report
    return report.make(out, m, {p: v for p, v in beside().items() if m["beside"].get(p) != v})


def unlisted() -> List[str]:
    """Repository modules this process has imported and the manifest does not hold."""
    return [p for p in V28.unlisted() if p not in (*CODE, *READS)]


def run(name: str, out, real: bool) -> dict:
    import torch
    torch.set_num_threads(1)
    t0, m = time.perf_counter(), read_manifest(out, real)
    part = next((p for p in PARTS if name in jobs(p, m["plan"])), None) or fail(f"{name}: not a job of this launch")
    miss = [n for p in PARTS[:PARTS.index(part)] for n in jobs(p, m["plan"]) if not ended(out, n)]
    if miss:
        fail(f"{part}: {len(miss)} jobs of an earlier part are not there yet ({' '.join(miss[:3])})")
    if part in ("rivals", "selection") and ended(out, "selection"):
        fail(f"{name}: the choice of the rivals has been made, it and what it rests on stay")
    if part == "report":
        for f in ("report.md", "report.json"):
            (Path(out) / f).unlink(missing_ok=True)
    r = dict(kernel=kernel_job, ours=ours_job, rivals=rivals_job, selection=selection_job, winner=winner_job, report=report_job)[part](out, m, jobs(part, m["plan"])[name], real)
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
    ap.add_argument("cmd", choices=("manifest", "jobs", "run", "precheck", "waits"))
    ap.add_argument("name", nargs="?")
    ap.add_argument("--out")
    ap.add_argument("--study", action="store_true")
    ap.add_argument("--missing", action="store_true")
    for k in SETTINGS:
        ap.add_argument(f"--{k}")
    a = ap.parse_args(argv)
    if a.cmd not in ("precheck", "waits") and not a.out:
        fail("--out is missing")
    if a.cmd in ("manifest", "run"):
        check_launch(a.out, a.study)
    if a.cmd in ("manifest", "precheck"):
        precheck()
    if a.cmd == "manifest":
        m = make_manifest(a.out, {k: getattr(a, k) for k in SETTINGS if getattr(a, k) is not None}, a.study)
        print(f"{a.out}/manifest.json: {len(m['jobs'])} jobs, key {m['key'][:12]}")
    elif a.cmd == "waits":
        waits()
        print("v5.28 has ended and its particles agree with the grid where this study needs it")
    elif a.cmd == "jobs":
        print("\n".join(n for n in jobs(a.name, read_json(Path(a.out) / "manifest.json")["plan"]) if not (a.missing and ended(a.out, n))))
    elif a.cmd == "run":
        r = run(a.name, a.out, a.study)
        print(f"{VERSION}: {a.name}, {r['job_seconds']:.1f} s")                  # never a result
    return 0


if __name__ == "__main__":
    sys.exit(main())
