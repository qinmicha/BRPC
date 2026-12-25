"""The runner of v5.24, stage 1 (docs/notes/v524_spec.md, binding).  Run from the repository root:

    python -m tools.recall_multi.run_v524 manifest --out FOLDER (--study | --streams N [--first SEED --visits V --length L --unseen U])
    python -m tools.recall_multi.run_v524 jobs PART --out FOLDER [--missing]        the jobs of a part, one per line; --missing: those that have not ended
    python -m tools.recall_multi.run_v524 run JOB --out FOLDER [--study]
    python -m tools.recall_multi.run_v524 precheck                                  the constants of the code are the specification's

PARTS and jobs; a job is one stream under the arms of its part, and every arm has a result file of its own, <cell>_<seed>_<arm>.json, written when the arm has ended:
    filters   S3_6000         the stream's own record (.._stream) and every particle arm of its cell, two runs each
    exact     S3_6000_E       cells with d = 3 and F5
    large     S3_6000_x16     the gate's second runs on the first four streams of every cell
    integrals S5_9880_J       the gate's repeated jump integrals on development batches fixed before the run (integrals.py), S5 and D5
    paper     S5_6000_P       the paper's code, cells S5 and D5, the first sixteen streams
    report    report          report.json, then report.md
A job skips the arms whose file exists.  The report starts only when every file of the other parts is there.

THE MANIFEST is the freeze record: the seeds and the design, the constants, the digests of the code (this package, all of calib, the launcher) and of the specification, the
versions of the libraries, and beside them the commit.  Every job makes it again and compares; so an edit or an update during the study stops the jobs that have not started.
--study: committed files only, the folder figs/recall/s24, seeds from 6000.  Otherwise a DEVELOPMENT run: seeds 9800-9899, any folder outside figs/recall/s24."""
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

from . import arms as A
from . import exact, filters, integrals, jump, model, readings, report, review_arms, scores, streams

ROOT = Path(__file__).resolve().parents[2]
VERSION, SPEC, DIR, LAUNCHER = "v5.24 stage 1", "docs/notes/v524_spec.md", "figs/recall/s24", "figs/recall/logs/s24_v524_run.sh"
MODULES = ("__init__", "model", "streams", "jump", "exact", "filters", "integrals", "review_arms", "paper_arms", "arms", "scores", "readings", "report", "run_v524")
CODE = tuple(f"tools/recall_multi/{m}.py" for m in MODULES)
COMMITTED = ("calib", *CODE, LAUNCHER, SPEC)
LIBRARIES = ("numpy", "scipy", "torch", "gpytorch")
PARTS = ("filters", "exact", "large", "integrals", "paper", "report")
CELLS = dict(S3=16, S5=16, D3=64, D5=32, N3=16, N5=16, U3=16, U5=16, F5=8)      # streams per cell; F5 is the gate's factorised family
FIRST, DEVELOPMENT = 6000, range(9800, 9900)
SETTINGS = ("streams", "first", "visits", "length", "unseen")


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


# ------------------------------------------------------------------------------------------------------------ seeds and jobs
def launch(given: dict, real: bool) -> dict:
    """The seeds of every cell and the design of the streams."""
    if real:
        if given:
            fail("the study has the specification's seeds and design")
        return dict(cells={c: list(range(FIRST, FIRST + n)) for c, n in CELLS.items()}, design=asdict(streams.Design()))
    n, first = int(given.get("streams") or 0), int(given.get("first") or DEVELOPMENT[0])
    seeds = list(range(first, first + n))
    if not seeds or seeds[0] not in DEVELOPMENT or seeds[-1] not in DEVELOPMENT:
        fail(f"a development run needs --streams, with all seeds from {DEVELOPMENT[0]} to {DEVELOPMENT[-1]}")
    ds = streams.Design(**{k: int(given[k]) for k in ("visits", "length", "unseen") if given.get(k)})
    if ds.visits < 2 or ds.length < 3 or ds.unseen < 2:
        fail("a development stream needs two visits, three batches a visit and two unseen regimes, or a window is empty")
    return dict(cells={c: seeds for c in CELLS}, design=asdict(ds))


def jobs(part: str, cells: Dict[str, list]) -> List[str]:
    if part == "report":
        return ["report"]
    if part == "integrals":                              # the same batches in every launch
        return [f"{c}_{s}_J" for c in A.PAPER_CELLS for s, _ in integrals.BATCHES]
    name = [(c, s, i) for c, seeds in cells.items() for i, s in enumerate(seeds)]
    if part == "filters":
        return [f"{c}_{s}" for c, s, _ in name]
    if part == "exact":
        return [f"{c}_{s}_E" for c, s, _ in name if c[1] == "3" or c[0] == "F"]
    if part == "large":
        return [f"{c}_{s}_x16" for c, s, i in name if i < A.GATE_STREAMS]
    return [f"{c}_{s}_P" for c, s, i in name if c in A.PAPER_CELLS and i < A.PAPER_STREAMS]


def arms_of(job: str) -> List[str]:
    """The arms, and so the result files <cell>_<seed>_<arm>.json, of a job."""
    cell, _, *what = job.split("_")
    if not what:
        return ["stream", *A.of_cell(cell)]
    if what in (["E"], ["J"]):
        return what
    if what == ["x16"]:
        return [f"{a}x16" for a in (("G0",) if cell[0] == "F" else A.LARGE[int(cell[1])])]
    return sorted(set(A.paper_runs(cell).values()), key=list(A.PAPER).index)


def files_of(job: str) -> List[str]:
    return ["report"] if job == "report" else [f"{'_'.join(job.split('_')[:2])}_{a}" for a in arms_of(job)]


def ended(out, job: str) -> bool:
    return all((Path(out) / f"{f}.json").is_file() for f in files_of(job)) and (job != "report" or (Path(out) / "report.md").is_file())


# ------------------------------------------------------------------------------------------------------------ the specification
def constants() -> dict:
    return dict(h=model.H, q=model.Q, m=filters.M_PRIOR, atoms=filters.ATOMS, same_regime=filters.SAME_REGIME, clouds=filters.CLOUDS, takes=filters.TAKES, guided=asdict(A.G0),
                larger=asdict(A.G0_LARGER), two_budgets=A.TWO, search=dict(jump.SEARCH), steps=jump.STEPS, same=jump.SAME, profile=[jump.CELLS, jump.INNER], uniform=jump.UNIFORM, student=[A.STUDENT_POINTS, jump.FREEDOM, jump.WIDEN],
                memory_share=jump.MEMORY_SHARE, blind=[A.BLIND, A.BLIND_UNSEEN, A.BLIND_LARGER], review=review_arms.PARTICLES, grid=exact.POINTS, repetitions=A.REPS, gate_streams=A.GATE_STREAMS,
                paper=[A.PAPER_STREAMS, A.FIXED_NOISE, A.HAZARD, A.PAPER, A.CONTEST, A.READINGS], integrals=[integrals.BATCHES, integrals.POINTS, integrals.REPEATS, integrals.SEARCHES, integrals.ROUNDS, integrals.ROUND, integrals.LAST],
                family_mean={d: list(v) for d, v in streams.FAMILY_MEAN.items()}, resamples=scores.RESAMPLES, limits=readings.LIMITS)


def precheck() -> None:
    """The constants of the code against the numbers in the specification's own sentences."""
    from . import paper_arms as P
    text, ds, L, g = " ".join((ROOT / SPEC).read_text(encoding="utf-8").split()), streams.Design(), readings.LIMITS, A.G0
    cfg, big, G = P.Config(), g.larger(), A.G0_LARGER
    numbered = {k: int(k[1]) for k in A.CONTEST if k[1].isdigit()}         # the constant hazard has no number
    want = {
        r"\(q = ([\d.]+) of the range / (\d)\), h = ([\d.]+), a JOINT jump": [3 * model.Q, 3, model.H],
        r"m = 1/(\d): memory as prior": [1 / filters.M_PRIOR],
        r"Stay part: ([\d,]+) particles, systematic ancestors": [g.stay],
        r"properly weighted sample of ([\d,]+) points for U L_t": [g.jump],
        r"from the best (\d+) of (\d+) stratified points": list(jump.SEARCH["profile"][::-1]),
        r"\(at most (\d+) centres, (\d+) cells per coordinate, (\d+) % uniform\)": [jump.SEARCH["profile"][1], jump.CELLS, 100 * jump.UNIFORM["profile"]],
        r"Student-t mixture at the end points \(([\d,]+) points\)": [A.STUDENT_POINTS],
        r"a cloud = (\d+) atoms of the posterior BEFORE a batch in which the jump part takes more than half": [filters.ATOMS],
        r"whose mean is within ([\d.]+) \(largest coordinate difference\); at most (\d+)\.": [filters.SAME_REGIME, filters.CLOUDS],
        r"added as profile centres with share ([\d.]+);": [jump.MEMORY_SHARE],
        r"blind; ([\d,]+) particles \(not less .*? family U: ([\d,]+)\)": [A.BLIND, A.BLIND_UNSEEN],
        r"stratified share ([\d.]+), the same particle numbers as X": [A.settings("B", _any("S")).jump / A.BLIND],
        r"(\d+) more stay particles per regime of the family \((\d+); family U: (\d+)\)": [filters.ATOMS, ds.regimes, ds.unseen],
        r"the review's code \(([\d,]+) particles;": [review_arms.PARTICLES],
        r"restart from the prior by a guided sample of ([\d,]+) points, then G0": [g.start],
        r"restart from (\d+) atoms of its own posterior .*?, drawn up to ([\d,]+) and moved once by K": [filters.ATOMS, g.start],
        r"tensor grid, (\d+) points per axis; without change points and with restarts": [exact.POINTS],
        r"([\d,]+) particles, fixed support (\d+), lambda_delta = (\d)": [A.PUBLISHED_PARTICLES * (cfg.particles == A.PUBLISHED_PARTICLES), cfg.support, cfg.lambda_delta],
        r"noise treatment with sigma = ([\d.]+)\.": [A.FIXED_NOISE], r"constant hazard ([\d.]+) for B-BRPC-E and B-BRPC-F": [A.HAZARD],
        r"(\d+) configurations without change points \+ (\d) oracle \+ (\d) sensitivity = (\d+), one run each on (\d+) streams of S and the first (\d+) of D": [
            len(A.PUBLISHED), sum(k[:3] == "PT-" for k in A.PAPER), sum(k[:2] == "PH" for k in A.PAPER), sum(v[3] == A.PUBLISHED_PARTICLES for v in A.PAPER.values()), A.PAPER_STREAMS,
            A.PAPER_STREAMS],
        r"methods had the published ([\d,]+) particles, our arms cost about ([\d,]+) simulator": [A.PUBLISHED_PARTICLES, A.BLIND],
        r"Configuration (\d) \(equal cost\), added: ([\d,]+) particles, matched noise": [3, A.MORE_PARTICLES],
        r"asks for ([\d,]+) parameter vectors per batch at ([\d,]+) particles": [3 * A.MORE_PARTICLES, A.MORE_PARTICLES],
        r"P\* is the lowest W5 RMSE over configurations (\d) to (\d) and both readings": [min(numbered.values()), max(v for k, v in numbered.items() if A.PAPER[k][3] <= A.MORE_PARTICLES)],
        r"in S5 and D5, on (\d) development batches each fixed before the run, (\d+) repeated jump samples \((\d+) and ([\d,]+) points\)": [
            len(integrals.BATCHES), integrals.REPEATS, *integrals.POINTS],
        r"made with another proposal \(relative standard error <= ([\d.]+) %\)": [100 * L["reference"]],
        r"agrees within (\d) combined standard errors, and within (\d) %": [L["integral_errors"], 100 * L["integral_share"]],
        r"all arms of the readings: ([\d,]+)/(\d+) and ([\d,]+)/([\d,]+) \(stay / jump points\)": [g.stay, g.jump, G.stay, G.jump],
        r"Added to configurations 1-3: configuration (\d), as 3 with ([\d,]+) particles": [max(numbered.values()), A.MOST_PARTICLES],
        r"beside the conditions against P\* \(([\d.]+), three quarters of the streams\), the upper end of the interval below (\d) against EVERY": [L["headline"], 4 * L["share"] / 3],
        r"the prior mean ([\d.]+), and the family's mean target \(estimated on seeds (\d+)-(\d+),": [1.5, streams.MEAN_SEEDS[0], streams.MEAN_SEEDS[-1]],
        r"AddSinFamily\(dx = (\d), d\), d = 3 and 5 .*?, (\d+) rows per batch, noise ([\d.]+);": [ds.inputs, ds.rows, ds.noise],
        r"(\d) regimes x (\d) visits x (\d+) batches in random order": [ds.regimes, ds.visits, ds.length],
        r"uniform on the whole prior box, at least ([\d.]+) apart": [ds.apart], r"every return shifted by ([\d.]+) in every coordinate": [ds.near],
        r"U unseen only: (\d+) regimes, one visit each": [ds.unseen],
        r"Streams: S (\d+), N (\d+), U (\d+) per d; D (\d+) at d = 3 and (\d+) at d = 5": [CELLS[c] for c in ("S3", "N3", "U3", "D3", "D5")],
        r"Seeds (\d+)-(\d+) \(fresh;.*?(\d+) streams\.": [FIRST, FIRST + max(CELLS.values()) - 1, sum(n for c, n in CELLS.items() if c[0] != "F")],
        r"bootstrap interval over streams \(([\d,]+) resamples\)": [scores.RESAMPLES],
        r"exact no-change-point mean <= ([\d.]+) x the exact filter's RMSE": [L["distance"]],
        r"the same arm with (\d+) times the stay particles and (\d) times the jump points is at most half as far": [big.stay / g.stay, big.jump / g.jump],
        r"in S, N, U: \|mean\| <= (\d), sd <= (\d)": [L["evidence_mean"], L["evidence_sd"]],
        r"and GM at both d, (\d) streams per family, .*? <= ([\d.]+) x that arm's RMSE on W5": [A.GATE_STREAMS, L["distance"]],
        r"once at d = 5, (\d) streams, G0, the d = 3 limits": [CELLS["F5"]],
        r"RMSE\(GM\) / RMSE\(R2\) <= ([\d.]+) \(point estimate": [L["first"]],
        r"each d: GM / G0 <= ([\d.]+) with the interval's upper end below 1": [L["returns"]],
        r"W2 GM / G0 <= ([\d.]+), W4 GM / G0 <= ([\d.]+)\.": [L["near_early"], L["near_late"]], r"No recurrence: W5 GM / G0 <= ([\d.]+)\.": [L["unseen"]],
        r"BOTH cells GM / P\* <= ([\d.]+) on W5": [L["headline"]],
        r"([\d,]+) forward calls \((\d+) screen, (\d+) draws, ([\d,]+) stay\), (\d+) Jacobian calls": [
            A.planned_cost("G0")["forward"], jump.SEARCH["profile"][0], g.jump, g.stay, A.planned_cost("G0")["jacobian"]]}
    for pattern, numbers in want.items():
        found = re.search(pattern, text)
        got = [float(v.replace(",", "")) for v in found.groups()] if found else None
        if got is None or not np.allclose(got, numbers, rtol=0, atol=1e-12):
            fail(f"the constants are not those of {SPEC}: {pattern!r} has {got}, the code {numbers}")


def _any(family: str):
    """A stand-in with what arms.settings reads of a stream."""
    ds = streams.Design()
    return type("AnyStream", (), dict(family=family, order=np.arange(ds.unseen if family == "U" else ds.regimes)))


# ------------------------------------------------------------------------------------------------------------ guards
def code() -> Dict[str, str]:
    """"calib/**/*.py": one digest over everything calib holds."""
    calib = "".join(f"{p.relative_to(ROOT)} {sha256(p)}\n" for p in sorted((ROOT / "calib").rglob("*.py")))
    return {**{p: sha256(ROOT / p) for p in (*CODE, LAUNCHER, SPEC)}, "calib/**/*.py": hashlib.sha256(calib.encode()).hexdigest()}


def versions() -> Dict[str, str]:
    return dict(python=platform.python_version(), **{k: importlib.metadata.version(k) for k in LIBRARIES})


def git(*a) -> subprocess.CompletedProcess:
    return subprocess.run(["git", "-C", str(ROOT), "--no-optional-locks", *a], capture_output=True, text=True)


def uncommitted() -> List[str]:
    """What of COMMITTED is not as in HEAD, and what HEAD does not hold (figs/ is gitignored, so git status alone would not name a launcher that was never added)."""
    st, held = git("status", "--porcelain", "--no-renames", "--untracked-files=all", "--", *COMMITTED), git("ls-tree", "--name-only", "HEAD", "--", *COMMITTED)
    if st.returncode or held.returncode:
        return [f"git failed: {(st.stderr + held.stderr).strip()}"]
    lines = [v for v in st.stdout.splitlines() if v[3:].strip('"').split("/")[-1] != ".DS_Store"]
    return lines + [f"not in HEAD: {p}" for p in COMMITTED if p not in held.stdout.splitlines()]


def check_launch(out, real: bool) -> None:
    home, here = os.path.realpath(ROOT / DIR), os.path.realpath(out)
    if not real:
        if here == home or here.startswith(home + os.sep):
            fail(f"a development run may not write to {DIR}")
        return
    if here != home:
        fail(f"the study writes to {DIR} only")
    bad = uncommitted()
    if bad:
        fail("the study runs only from committed files: " + "; ".join(bad[:6]) + " ..." * (len(bad) > 6))


def unlisted() -> List[str]:
    """Repository modules this process has imported and the manifest does not hold."""
    seen = {os.path.relpath(os.path.realpath(f), ROOT) for f in (getattr(m, "__file__", None) for m in list(sys.modules.values())) if f and os.path.isfile(f)}
    return sorted(p for p in seen if not p.startswith(("..", "calib/", ".venv/")) and p not in CODE)


def basis(given: dict, real: bool) -> dict:
    """What a record depends on; key = its digest."""
    b = plain(dict(study="v524", development=not real, given=given, **launch(given, real), constants=constants(), code=code(), versions=versions()))
    return dict(b, key=hashlib.sha256(json.dumps(b, sort_keys=True).encode()).hexdigest())


def changed(old: dict, now: dict) -> List[str]:
    out = []
    for k, v in now.items():
        if k != "key" and old.get(k) != v:
            out += [f"{k} {q}" for q in sorted({*v, *old[k]}) if v.get(q) != old[k].get(q)] if isinstance(v, dict) and isinstance(old.get(k), dict) else [k]
    return out or ["key"] * (old.get("key") != now["key"])


def manifest(out, given: dict, real: bool, make: bool) -> dict:
    """The folder's manifest, compared with this code and this launch; make: written if there is none."""
    f = Path(out) / "manifest.json"
    if make and not f.is_file():
        m = basis(given, real)
        Path(out).mkdir(parents=True, exist_ok=True)
        write_json(f, dict(m, commit=git("rev-parse", "HEAD").stdout.strip()))
        return read_json(f)
    old = read_json(f)
    now = basis(given if make else old.get("given") or {}, real)
    diff = changed(old, now)
    if diff:
        fail(f"{f} is not this launch's (different: {', '.join(diff[:8])}); records of two versions are not mixed.  Restore the files or the library versions, then the same command again")
    return old


# ------------------------------------------------------------------------------------------------------------ jobs
def compute(st, arm: str, m: dict) -> dict:
    if arm == "stream":
        return dict(theta=st.theta, order=st.order, length=st.length, s2=st.s2, info=st.info, search_seconds=st.search_seconds)
    if arm == "E":
        return A.exact_record(st)
    if arm in A.PAPER:
        return A.paper_record(st, arm)
    if arm.endswith("x16"):
        return A.large_record(st, arm[:-3])
    donor = None
    if A.split(arm)[0] == "GS":                          # the next stream of the cell, the first after the last
        seeds = m["cells"][st.cell]
        donor = streams.make(st.family, st.d, seeds[(seeds.index(st.seed) + 1) % len(seeds)], streams.Design(**m["design"]))
    return A.particle_record(st, arm, donor)


def run_job(job: str, out, real: bool) -> None:
    m = manifest(out, {}, real, make=False)
    part = next((p for p in PARTS if job in jobs(p, m["cells"])), None)
    if part is None:
        fail(f"{job}: not a job of this launch")
    if part == "report":
        return report_job(out, m)
    cell, seed = job.split("_")[:2]
    if part == "integrals":
        f = Path(out) / f"{job}.json"
        if not f.is_file():
            t0, r = time.perf_counter(), integrals.compute(cell, int(seed))
            if unlisted():
                fail(f"imported, but not in the manifest: {', '.join(unlisted())}")
            write_json(f, dict(r, name=job, version=VERSION, manifest=m["key"], wall=time.perf_counter() - t0))
        return None
    missing = [a for a in arms_of(job) if not (Path(out) / f"{cell}_{seed}_{a}.json").is_file()]
    st = streams.make(cell[0], int(cell[1:]), int(seed), streams.Design(**m["design"])) if missing else None
    for a in missing:
        t0 = time.perf_counter()
        r = compute(st, a, m)
        if unlisted():
            fail(f"imported, but not in the manifest: {', '.join(unlisted())}")
        write_json(Path(out) / f"{cell}_{seed}_{a}.json", dict(r, name=f"{cell}_{seed}_{a}", version=VERSION, manifest=m["key"], stream=st.digest, wall=time.perf_counter() - t0))


def load(out, m: dict) -> tuple:
    """(cells, records of the jump integrals): every record of the launch, checked: this manifest, one and the same stream under every arm."""
    files = [(j, f) for p in PARTS[:-1] for j in jobs(p, m["cells"]) for f in files_of(j)]
    gone = [f for _, f in files if not (Path(out) / f"{f}.json").is_file()]
    if gone:
        fail(f"the report comes last: {len(gone)} result files are not there yet ({' '.join(gone[:4])} ..)")
    rec: Dict[str, dict] = {c: {s: {} for s in seeds} for c, seeds in m["cells"].items()}
    repeated = []
    for _, f in files:
        cell, seed, arm = f.split("_")
        r = read_json(Path(out) / f"{f}.json")
        if r.get("name") != f or r.get("manifest") != m["key"] or r.get("version") != VERSION:
            fail(f"{f}.json is not a record of this launch")
        if arm == "J":
            repeated.append(r)
        else:
            rec[cell][int(seed)][arm] = {k: np.array(v, float) if k in ("mean", "restarts", "normalised", *A.READINGS) else v for k, v in r.items()}
    for c, by in rec.items():
        for s, arms in by.items():
            if len({r["stream"] for r in arms.values()}) != 1:
                fail(f"{c}_{s}: the arms did not run on the same stream")
    return {c: scores.Cell(c, {s: by[s].pop("stream") for s in by}, by) for c, by in rec.items()}, repeated


def report_job(out, m: dict) -> None:
    for f in ("report.md", "report.json"):               # an earlier report does not outlive the start of a new one
        (Path(out) / f).unlink(missing_ok=True)
    cells, repeated = load(out, m)
    r = readings.evaluate(cells, repeated)
    said = readings.outcome(r)
    notes = [f"Specification {SPEC}; commit {m['commit'][:12]}, manifest {m['key'][:12]}; {sum(len(v) for v in m['cells'].values())} streams."]
    if m["development"]:
        notes.insert(0, f"**DEVELOPMENT RUN, seeds {min(map(min, m['cells'].values()))} and up, design {m['given']}: it tests the machinery and decides nothing.**\n")
    text = report.write(r, cells, said, notes)
    write_json(Path(out) / "report.json", dict(name="report", version=VERSION, manifest=m["key"], development=m["development"], outcome=said, readings=r,
                                               text=hashlib.sha256(text.encode()).hexdigest()))
    write(Path(out) / "report.md", text)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("precheck")
    p = sub.add_parser("manifest")
    p.add_argument("--out", required=True)
    p.add_argument("--study", action="store_true")
    for k in SETTINGS:
        p.add_argument(f"--{k}", type=int)
    p = sub.add_parser("jobs")
    p.add_argument("part", choices=PARTS)
    p.add_argument("--out", required=True)
    p.add_argument("--missing", action="store_true")
    p = sub.add_parser("run")
    p.add_argument("job")
    p.add_argument("--out", required=True)
    p.add_argument("--study", action="store_true")
    a = ap.parse_args(argv)
    if a.cmd == "precheck":
        precheck()
    elif a.cmd == "jobs":
        print("\n".join(j for j in jobs(a.part, read_json(Path(a.out) / "manifest.json")["cells"]) if not (a.missing and ended(a.out, j))))
    elif a.cmd == "manifest":
        check_launch(a.out, a.study)
        precheck()
        m = manifest(a.out, {k: getattr(a, k) for k in SETTINGS if getattr(a, k) is not None}, a.study, make=True)
        print(f"{a.out}/manifest.json: key {m['key'][:12]}")
    else:
        check_launch(a.out, a.study)
        t0 = time.perf_counter()
        run_job(a.job, a.out, a.study)
        print(f"{VERSION}: {a.job}, {time.perf_counter() - t0:.1f} s")       # never a result
    return 0


if __name__ == "__main__":
    sys.exit(main())
