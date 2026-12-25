"""The runner of v5.27 (docs/notes/v527_spec.md, binding).  Run from the repository root:

    python -m tools.recall_shared.run_v527 manifest STAGE --out FOLDER (--study | --streams N [--first SEED --visits V --length L --unseen U --only CELL,CELL])
    python -m tools.recall_shared.run_v527 jobs PART --out FOLDER [--missing]
    python -m tools.recall_shared.run_v527 run JOB --out FOLDER [--study]
    python -m tools.recall_shared.run_v527 precheck                 the constants of the code are the specification's

STAGE 1 or 2; every stage has its own folder, FOLDER/stage1 and FOLDER/stage2, with its own manifest and its own report.  Stage 2 starts only behind a report of stage 1 that does not end the
study, and only with the code that made stage 1's records.
PARTS and jobs; a job is one stream under the arms of its part; every arm has a file of its own, <cell>_<seed>_<arm>.json, written when the arm has ended:
    filters   V5_55_7000      the stream's own record (.._stream) and every particle arm of its cell, two runs each
    exact     V3_55_7000_E    cells with d = 3: E and E+SJ
    paper     V5_55_7000_P    the paper's code on the first streams of a cell; stage 2 also runs it on stage 1's V5U and V5W
    report    report          report.json, then report.md
A job skips the arms whose file exists.

THE MANIFEST is the freeze record.  Its key covers what a RECORD depends on: seeds, design, arms, constants, the decisions taken from v5.24, the digests of the code that makes records (RUNS, all
of calib, what is imported of tools/recall_multi) and the library versions; every job makes it again and compares.  What only reads records (SUMMARY, the launcher, the specification) has its
digests beside the key: a correction there does not throw records away, and the report names every such file that has changed since the launch.
--study: committed files only, the folder figs/recall/s27, seeds from 7000.  Otherwise a DEVELOPMENT run: seeds 9530-9543 and 9700-9799, any folder outside figs/recall/s27."""
from __future__ import annotations

import argparse
import hashlib
import importlib.metadata
import json
import math
import os
import platform
import re
import subprocess
import sys
import time
from dataclasses import asdict
from pathlib import Path
from typing import Dict, List

import numpy as np

from tools.recall_multi import streams as S

from . import arms as A
from . import decisions, filters, shared, streams

ROOT = Path(__file__).resolve().parents[2]
VERSION, SPEC, DIR, LAUNCHER, V524 = "v5.27", "docs/notes/v527_spec.md", "figs/recall/s27", "figs/recall/logs/s27_v527_run.sh", "figs/recall/s24"
OWN, FROZEN = "tools/recall_shared/", "tools/recall_multi/"
RUNS = tuple(f"{OWN}{m}.py" for m in ("__init__", "shared", "streams", "filters", "paper", "arms", "decisions", "run_v527"))
SUMMARY = tuple(f"{OWN}{m}.py" for m in ("scores", "readings", "report", "summary", "precheck"))
USED = tuple(f"{FROZEN}{m}.py" for m in ("__init__", "model", "streams", "jump", "exact", "filters", "review_arms", "paper_arms", "arms"))
READ = tuple(f"{FROZEN}{m}.py" for m in ("integrals", "scores", "readings", "report"))
COMMITTED = ("calib", *RUNS, *SUMMARY, *USED, *READ, LAUNCHER, SPEC)
LIBRARIES = ("numpy", "scipy", "torch", "gpytorch")
PARTS = ("filters", "exact", "paper", "report")
FIRST, DEVELOPMENT = 7000, (*range(9530, 9544), *range(9700, 9800))
SETTINGS = ("streams", "first", "visits", "length", "unseen", "only")
AGAIN = ("V5U", "V5W")                                    # stage 1's cells whose paper arms run in stage 2
NAME = re.compile(r"(?P<cell>.+?)_(?P<seed>\d{4})(?:_(?P<what>[^_]+))?")


def fail(text: str):
    raise SystemExit(f"{VERSION}: {text}")


# ------------------------------------------------------------------------------------------------------------ files
def sha256(path) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def plain(x):
    """Arrays and numpy numbers as JSON's own; a number that is none becomes null."""
    if isinstance(x, dict):
        return {str(k): plain(v) for k, v in x.items()}
    if isinstance(x, (list, tuple)):
        return [plain(v) for v in x]
    if isinstance(x, (np.ndarray, np.generic)):
        return plain(x.tolist())
    return None if isinstance(x, float) and not math.isfinite(x) else x


def write(path, text: str) -> None:
    """In one step: a file is there whole or not at all."""
    tmp = Path(f"{path}.tmp{os.getpid()}")
    tmp.write_text(text, encoding="utf-8")
    os.replace(tmp, path)


def write_json(path, obj) -> None:
    write(path, json.dumps(plain(obj), allow_nan=False) + "\n")


def read_json(path) -> dict:
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        fail(f"{path}: {e}")


def folder(out, stage: int) -> Path:
    return Path(out) / f"stage{stage}"


def stage_of(out) -> int:
    name = Path(out).name
    return int(name[-1]) if name in ("stage1", "stage2") else fail(f"{out} is not a stage's folder")


# ------------------------------------------------------------------------------------------------------------ seeds and jobs
def launch(stage: int, given: dict, real: bool) -> dict:
    """The seeds of every cell, of the paper's arms, and the design of the streams."""
    cells, late = dict(A.STAGES[stage]), {c: A.STAGES[1][c] for c in AGAIN} if stage == 2 else {}
    if real:
        if given:
            fail("the study has the specification's seeds and design")
        design, seeds = S.Design(), lambda n: list(range(FIRST, FIRST + n))
    else:
        n, first = int(given.get("streams") or 0), int(given.get("first") or DEVELOPMENT[0])
        if n < 1 or any(s not in DEVELOPMENT for s in range(first, first + n)):
            fail("a development run needs --streams, with all seeds in 9530-9543 or 9700-9799")
        only = [c for c in str(given.get("only") or "").split(",") if c]
        if set(only) - set(A.STAGES[1]) - set(A.STAGES[2]):
            fail(f"--only: unknown cells {only}")
        cells, late = ({c: n for c in v if not only or c in only} for v in (cells, late))
        design = S.Design(**{k: int(given[k]) for k in ("visits", "length", "unseen") if given.get(k)})
        if design.visits < 2 or design.length < shared.SHORTEST + 1 or design.unseen < 3:
            fail("a development stream needs two visits, five batches a visit and three unseen regimes, or an archive stays empty")
        seeds = lambda k: list(range(first, first + min(k, n)))
    paper = {c: seeds(min(A.paper_streams(c), n)) for c, n in cells.items() if A.paper_streams(c)}
    if stage == 1:
        paper = {c: v for c, v in paper.items() if c not in AGAIN}
    paper.update({c: seeds(A.paper_streams(c)) for c in late})
    return dict(cells={c: seeds(n) for c, n in cells.items()}, paper=paper, design=asdict(design))


def parse(job: str) -> tuple:
    """(cell, seed, what)"""
    m = NAME.fullmatch(job)
    return (m["cell"], int(m["seed"]), m["what"]) if m else fail(f"{job}: not a job")


def jobs(part: str, m: dict) -> List[str]:
    if part == "report":
        return ["report"]
    if part == "paper":
        return [f"{c}_{s}_P" for c, seeds in m["paper"].items() for s in seeds]
    return [f"{c}_{s}" + "_E" * (part == "exact") for c, seeds in m["cells"].items() if part == "filters" or c[1] == "3" for s in seeds]


def arms_of(job: str, d: dict) -> List[str]:
    cell, _, what = parse(job)
    return {None: lambda: ["stream", *A.of_cell(cell, d)], "E": lambda: ["E", "E+SJ"], "P": lambda: A.paper_of(cell, d)}[what]()


def files_of(job: str, d: dict) -> List[str]:
    return ["report"] if job == "report" else ["{}_{}_{}".format(*parse(job)[:2], a) for a in arms_of(job, d)]


def ended(out, job: str, d: dict) -> bool:
    return all((Path(out) / f"{f}.json").is_file() for f in files_of(job, d)) and (job != "report" or (Path(out) / "report.md").is_file())


# ------------------------------------------------------------------------------------------------------------ guards
def constants() -> dict:
    return dict(shortest=shared.SHORTEST, sizes=shared.SIZES, noises=shared.NOISES, floor=shared.FLOOR, search=[shared.GRID, shared.STARTS, shared.BEST, shared.STEPS, shared.STILL],
                averaged=[shared.MULTIPLES, shared.DECAYS], forecast=[filters.THIN, filters.OWN], repetitions=A.REPS, stages=A.STAGES, budgets=[asdict(A.G0), asdict(A.G0_LARGER)],
                paper=[A.METHODS, A.PARTICLES, A.PUBLISHED, A.DESCRIBED, A.PAPER_STREAMS, A.FEW],
                streams=[streams.TAG, streams.TOTAL, streams.SHARE, streams.ROUGH, streams.PRODUCTS, streams.TURN, streams.SOUND, streams.GAP, streams.INSIDE, streams.REFERENCE, streams.COARSE])


def digests(paths) -> Dict[str, str]:
    return {p: sha256(ROOT / p) for p in paths}


def code() -> Dict[str, str]:
    """What makes records.  "calib/**/*.py": one digest over everything calib holds."""
    calib = "".join(f"{p.relative_to(ROOT)} {sha256(p)}\n" for p in sorted((ROOT / "calib").rglob("*.py")))
    return {**digests((*RUNS, *USED)), "calib/**/*.py": hashlib.sha256(calib.encode()).hexdigest()}


def versions() -> Dict[str, str]:
    return dict(python=platform.python_version(), **{k: importlib.metadata.version(k) for k in LIBRARIES})


def git(*a) -> subprocess.CompletedProcess:
    return subprocess.run(["git", "-C", str(ROOT), "--no-optional-locks", *a], capture_output=True, text=True)


def uncommitted() -> List[str]:
    """What of COMMITTED is not as in HEAD, and what HEAD does not hold (figs/ is gitignored: git status alone would not name a launcher that was never added)."""
    st, held = git("status", "--porcelain", "--no-renames", "--untracked-files=all", "--", *COMMITTED), git("ls-tree", "--name-only", "HEAD", "--", *COMMITTED)
    if st.returncode or held.returncode:
        return [f"git failed: {(st.stderr + held.stderr).strip()}"]
    lines = [v for v in st.stdout.splitlines() if v[3:].strip('"').split("/")[-1] != ".DS_Store"]
    return lines + [f"not in HEAD: {p}" for p in COMMITTED if p not in held.stdout.splitlines()]


def behind_v524(d: dict) -> str:
    """Why the decisions do not rest on v5.24's final report or this is not v5.24's code; "" if all is well."""
    f, m = ROOT / V524 / "report.json", ROOT / V524 / "manifest.json"
    if not f.is_file() or not m.is_file():
        return f"{V524} has no final report yet"
    if sha256(f) != d["V524_REPORT"]:
        return f"V524_REPORT is not the digest of {V524}/report.json"
    then = read_json(m)["code"]
    moved = [p for p, v in code().items() if p.startswith(("calib", FROZEN)) and then.get(p) != v]
    return f"not the code that v5.24 ran with: {', '.join(moved)}" if moved else ""


def check_launch(out, real: bool) -> None:
    home, here, stage = os.path.realpath(ROOT / DIR), os.path.realpath(out), stage_of(out)
    if not real:
        if here == home or here.startswith(home + os.sep):
            fail(f"a development run may not write to {DIR}")
        return
    if here != os.path.join(home, f"stage{stage}"):
        fail(f"the study writes to {DIR}/stage1 and {DIR}/stage2 only")
    d = decisions.values(development=False)
    why = decisions.fault(d) or behind_v524(d)
    if why:
        fail(why)
    bad = uncommitted()
    if bad:
        fail("the study runs only from committed files: " + "; ".join(bad[:6]) + " ..." * (len(bad) > 6))


def unlisted() -> List[str]:
    """Repository modules this process has imported and the manifest does not hold."""
    seen = {os.path.relpath(os.path.realpath(f), ROOT) for f in (getattr(m, "__file__", None) for m in list(sys.modules.values())) if f and os.path.isfile(f)}
    return sorted(p for p in seen if not p.startswith(("..", "calib/", ".venv/")) and p not in (*RUNS, *USED))


def basis(stage: int, given: dict, real: bool) -> dict:
    """What a record depends on; key = its digest."""
    b = plain(dict(study=VERSION, stage=stage, development=not real, given=given, decisions=decisions.values(not real), **launch(stage, given, real), constants=constants(), code=code(), versions=versions()))
    return dict(b, key=hashlib.sha256(json.dumps(b, sort_keys=True).encode()).hexdigest())


def changed(old: dict, now: dict) -> List[str]:
    out = []
    for k, v in now.items():
        if k != "key" and old.get(k) != v:
            out += [f"{k} {q}" for q in sorted({*v, *old[k]}) if v.get(q) != old[k].get(q)] if isinstance(v, dict) and isinstance(old.get(k), dict) else [k]
    return out or ["key"] * (old.get("key") != now["key"])


def before(out, m: dict) -> dict:
    """Stage 1's manifest, for stage 2: its report is there, does not end the study, and its records come from this code, these decisions and this design."""
    one = folder(Path(out).parent, 1)
    old, r = read_json(one / "manifest.json"), read_json(one / "report.json")
    if r.get("manifest") != old["key"]:
        fail(f"{one}/report.json is not of {one}/manifest.json")
    if r["readings"]["stop"]["ends"] and not m["development"]:
        fail("stage 1 ended the study: " + "; ".join(r["readings"]["stop"]["why"]))
    diff = [k for k in ("development", "decisions", "design", "constants", "code", "versions") if old[k] != m[k]]
    if diff:
        fail(f"stage 1 was run with other {', '.join(diff)}")
    return old


def manifest(out, given: dict, real: bool, make: bool) -> dict:
    """The folder's manifest, compared with this code and this launch; make: written if there is none."""
    f, stage = Path(out) / "manifest.json", stage_of(out)
    if make and not f.is_file():
        m = basis(stage, given, real)
        if stage == 2:
            before(out, m)
        Path(out).mkdir(parents=True, exist_ok=True)
        write_json(f, dict(m, commit=git("rev-parse", "HEAD").stdout.strip(), summary=digests((*SUMMARY, *READ, LAUNCHER, SPEC))))
        return read_json(f)
    old = read_json(f)
    diff = changed(old, basis(stage, given if make else old.get("given") or {}, real))
    if diff:
        fail(f"{f} is not this launch's (different: {', '.join(diff[:8])}); records of two versions are not mixed.  Restore the files or the library versions, then the same command again")
    return old


# ------------------------------------------------------------------------------------------------------------ jobs
def run_job(job: str, out, real: bool) -> None:
    m = manifest(out, {}, real, make=False)
    part = next((p for p in PARTS if job in jobs(p, m)), None)
    if part is None:
        fail(f"{job}: not a job of this launch")
    if part == "report":
        from . import summary                             # outside the manifest's key
        return summary.report_job(Path(out), m)
    cell, seed, _ = parse(job)
    missing = [a for a in arms_of(job, m["decisions"]) if not (Path(out) / f"{cell}_{seed}_{a}.json").is_file()]
    if not missing:
        return None
    st, together = streams.make(cell, seed, S.Design(**m["design"])), {}
    for a in missing:
        t0 = time.perf_counter()
        if a == "stream":
            r = A.stream_record(st)
        elif part == "paper":
            r = A.paper_record(st, a)
        elif part == "exact":
            together = together or A.exact_records(st)
            r = together[a]
        else:
            r = A.record(st, [A.particle(st, a, rep) for rep in range(A.REPS)])
        if unlisted():
            fail(f"imported, but not in the manifest: {', '.join(unlisted())}")
        write_json(Path(out) / f"{cell}_{seed}_{a}.json", dict(r, name=f"{cell}_{seed}_{a}", version=VERSION, manifest=m["key"], stream=st.digest, wall=time.perf_counter() - t0))


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("precheck")
    p = sub.add_parser("manifest")
    p.add_argument("stage", type=int, choices=(1, 2))
    p.add_argument("--out", required=True)
    p.add_argument("--study", action="store_true")
    for k in SETTINGS:
        p.add_argument(f"--{k}", type=str if k == "only" else int)
    for name in ("jobs", "run"):
        p = sub.add_parser(name)
        p.add_argument("part" if name == "jobs" else "job", **(dict(choices=PARTS) if name == "jobs" else {}))
        p.add_argument("--stage", type=int, choices=(1, 2), required=True)
        p.add_argument("--out", required=True)
        p.add_argument("--missing" if name == "jobs" else "--study", action="store_true")
    a = ap.parse_args(argv)
    if a.cmd == "precheck":
        from . import precheck
        precheck.check()
        return 0
    out = folder(a.out, a.stage)
    if a.cmd == "jobs":
        m = read_json(out / "manifest.json")
        print("\n".join(j for j in jobs(a.part, m) if not (a.missing and ended(out, j, m["decisions"]))))
    elif a.cmd == "manifest":
        from . import precheck
        check_launch(out, a.study)
        precheck.check()
        m = manifest(out, {k: getattr(a, k) for k in SETTINGS if getattr(a, k) is not None}, a.study, make=True)
        print(f"{out}/manifest.json: key {m['key'][:12]}")
    else:
        check_launch(out, a.study)
        t0 = time.perf_counter()
        run_job(a.job, out, a.study)
        print(f"{VERSION}: {a.job}, {time.perf_counter() - t0:.1f} s")       # never a result
    return 0


if __name__ == "__main__":
    sys.exit(main())
