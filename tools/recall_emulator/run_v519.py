"""The runner of v5.19, stage 1 (specification docs/notes/v519_spec.md): the choice of a PlantSim emulator from simulator rows only.  Run from the
repository root:

    python -m tools.recall_emulator.run_v519 manifest --out FOLDER [--study | --seeds S .. [--budget small | full]]
    python -m tools.recall_emulator.run_v519 jobs PART --out FOLDER             the jobs of a part, one name per line
    python -m tools.recall_emulator.run_v519 run NAME --out FOLDER [--study]    one job: FOLDER/NAME.json
    python -m tools.recall_emulator.run_v519 precheck

THE CHOOSING PROCEDURE on a training set: a four-fold cross-validation, repeated five times (own folds, initial weights, batches and stopping rows),
the measures pooled over the five, one choice from them (choice.py).  NESTED CROSS-VALIDATION: every seed cuts the 1,600 rows into five outer folds of
its own; on the 1,280 rows outside each of them the whole procedure is applied, what it chose is refitted to them and predicts the 320 rows left out.
The final choice is the same procedure on all 1,600 rows, so the outer check judges exactly what makes that choice.

The parts, in this order; a job refuses to start while a job of an earlier part is missing:
    cv       cv_<seed>_<k>, k = 0 .. 4         the procedure's 20 fits outside outer fold k of this seed; all candidates refitted there and the
                                               rows left out predicted
             cv_all                            the procedure's 20 fits on all rows
    choice   choice                            the choice of every outer fold; the outer check: the refits of what was chosen against the refitted
                                               network on the rows left out, pooled over the seeds; the choice on all 1,600 rows
    final    final                             only after a pass: the chosen candidate fitted to the 1,600 rows and its variance, frozen as
                                               emulator.npz (sha256 in final.json); after a failure a record that says so
    report   report                            select.md (read this one), select.json; the 400 held-out rows are read here, after the freeze, and
                                               only if there is one
PASS: the outer check holds, and the choice on all rows is not candidate 1 (there would be nothing new to study).
Random numbers: a training set is (seed, k), all rows are (first seed, 5).  Outer folds default_rng([5192, seed, 0]), the four folds of repeat r =
0 .. 4 default_rng([5192, seed, 1 + k, r]); networks learners.seed_of((seed, k, r, j), member) with j = the fold left out; j = 4, r = 0: none left
out, the refits and the final fit.

manifest: the constants of the specification (precheck), then FOLDER/manifest.json (seeds, budget, design, sha256 of the code and of the data file,
versions of Python, numpy, scipy, scikit-learn and PyTorch, jobs), or the check that the one there is the same (a resumed launch).  Every job compares
its own with it and carries its key.
--study: seeds 3600-3604, full budget, the folder figs/recall/s19/select and committed files only (this package, the launcher, the specification and
the data file equal to HEAD; Finder's .DS_Store files do not count), checked at the launch and at every job.
Without it a development run: any different seeds from 9200 on, any folder outside figs/recall/s19.  DEVELOPMENT IS BLIND BY CONSTRUCTION: it uses the
real inputs and folds, but the responses of the simulator are not read; data.artificial makes others, so no development folder can hold a score on
real responses.
NO PHYSICAL ROW: nothing here opens a file of physical rows, and every process of this runner refuses to (no_physical)."""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import platform
import re
import subprocess
import sys
import time
from importlib import metadata
from pathlib import Path
from typing import Sequence

import numpy as np

from . import choice as C
from . import data as D
from . import frozen as Z
from . import learners as L
from . import report as P
from . import variance as V

ROOT = D.ROOT
STUDY, VERSION, SPEC = "v519", "v5.19 stage 1", "docs/notes/v519_spec.md"
DIR, LAUNCHER = "figs/recall/s19/select", "figs/recall/logs/s19_v519_select.sh"
HOME = "figs/recall/s19"                                 # where no development run may write
COMMITTED = ("tools/recall_emulator", LAUNCHER, SPEC, D.NPZ)
CODE = tuple(f"tools/recall_emulator/{f}.py" for f in ("data", "learners", "choice", "variance", "frozen", "report", "run_v519"))
SEEDS = (3600, 3601, 3602, 3603, 3604)
DEV_FROM = 9200
OUTER, INNER, ALL = 5, 4, 5                              # ALL: the k of the training set that is all rows
REPEATS = dict(full=5, small=2)                          # four-fold cross-validations per choice, by budget
FOLD_TAG = 5192
PARTS = ("cv", "choice", "final", "report")
ARTEFACT = "emulator.npz"
LIBRARIES = dict(numpy="numpy", scipy="scipy", sklearn="scikit-learn", torch="torch")


def fail(msg: str) -> None:
    raise SystemExit(f"recall_emulator: {msg}")


def sha256(path) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def write_bytes(path, content: bytes) -> None:
    """At once or not at all: a job whose JSON exists has ended."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(f"{path.name}.tmp{os.getpid()}")
    tmp.write_bytes(content)
    os.replace(tmp, path)


def write_json(path, obj) -> None:
    write_bytes(path, json.dumps(obj, allow_nan=False).encode())


def read_json(path) -> dict:
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    except FileNotFoundError:
        fail(f"{path} is missing")
    except ValueError as e:
        fail(f"{path} is not readable JSON: {e}")


def no_physical() -> None:
    """From here on this process cannot open a file whose name contains `physical` or `panels` (observations of the plant)."""
    def hook(event, args):
        if event == "open" and isinstance(args[0], (str, bytes)):
            name = os.path.basename(os.fsdecode(args[0])).lower()
            if "physical" in name or "panels" in name:
                fail(f"{name}: no physical row may enter this stage")
    sys.addaudithook(hook)


# ------------------------------------------------------------------------------------------------------------ jobs
def jobs(part: str, seeds: Sequence[int]) -> list:
    if part not in PARTS:
        fail(f"{part}: not a part ({', '.join(PARTS)})")
    return [*(f"cv_{s}_{k}" for s in seeds for k in range(OUTER)), "cv_all"] if part == "cv" else [part]


def part_of(name: str, seeds: Sequence[int]) -> str:
    part = name.split("_")[0]
    if part not in PARTS or name not in jobs(part, seeds):
        fail(f"{name}: not a job of this launch")
    return part


def check_order(out, part: str, seeds: Sequence[int]) -> None:
    miss = [n for p in PARTS[:PARTS.index(part)] for n in jobs(p, seeds) if not (Path(out) / f"{n}.json").is_file()]
    if miss:
        fail(f"{part} comes after {', '.join(PARTS[:PARTS.index(part)])}: {len(miss)} jobs are not there yet ({' '.join(miss[:4])}"
             + " ..." * (len(miss) > 4) + ")")


# ------------------------------------------------------------------------------------------------------------ guards
def in_folder(folder, inside: str) -> bool:
    """folder is `inside` (relative to the repository) or in it: real paths without case, and by identity where it exists."""
    home = ROOT / inside
    f, s = os.path.realpath(folder), os.path.realpath(home)
    if (f.lower() + os.sep).startswith(s.lower().rstrip(os.sep) + os.sep):
        return True
    return home.is_dir() and any(q.exists() and os.path.samefile(q, home) for q in (Path(f), *Path(f).parents))


def uncommitted(root=None) -> list:
    """What of COMMITTED is not as in HEAD (changed, staged, deleted, new), and paths HEAD does not hold (the launcher sits in a gitignored
    folder: git status alone would not name an unadded one).  Files called .DS_Store, and only they, are left out (one path per line: no renames)."""
    git = lambda *a: subprocess.run(["git", "-C", str(ROOT if root is None else root), *a], capture_output=True, text=True)
    st = git("status", "--porcelain", "--no-renames", "--untracked-files=all", "--", *COMMITTED)
    if st.returncode:
        return [f"git status failed: {st.stderr.strip()}"]
    lines = [v for v in st.stdout.splitlines() if v[3:].strip('"').split("/")[-1] != ".DS_Store"]
    return lines + [f"not in HEAD: {p}" for p in COMMITTED if not git("ls-tree", "HEAD", "--", p).stdout.strip()]


def check_launch(out, study: bool) -> None:
    """The kind of the launch and its folder (module text)."""
    if not study:
        if in_folder(out, HOME):
            fail(f"a development run may not write to {HOME} or inside it")
        return
    if os.path.realpath(out) != os.path.realpath(ROOT / DIR):
        fail(f"the study writes to {DIR} only")
    bad = uncommitted()
    if bad:
        fail(f"the study runs only from committed files ({', '.join(COMMITTED)} equal to HEAD): " + "; ".join(bad[:6]) + " ..." * (len(bad) > 6))


def check_seeds(seeds, study: bool) -> tuple:
    seeds = tuple(int(s) for s in seeds or ())
    if study:
        if seeds and seeds != SEEDS:
            fail(f"the study's seeds are {SEEDS}")
        return SEEDS
    if not seeds or len(set(seeds)) != len(seeds) or min(seeds) < DEV_FROM:
        fail(f"a development run needs --seeds with one or more different numbers from {DEV_FROM} on")
    return seeds


# ------------------------------------------------------------------------------------------------------------ the specification
def spec_numbers() -> dict:
    """The constants as the specification prints them."""
    t = " ".join((ROOT / SPEC).read_text(encoding="utf-8").split())
    word = dict(four=4, five=5, nine=9, fourfold=4, tenth=10)
    num = lambda v: float(word.get(v, v.replace(",", "")))
    f = lambda p: [num(v) for v in re.search(p, t).groups()]
    try:
        return dict(
            data=f(r"the original ([\d,]+) training rows of factory_aggregated\.npz \(train_test_split (0\.\d+), random state (\d+)\)\. The other (\d+) "),
            networks=f(r"2\. an ensemble of (\w+) networks on (\w+) features \(W, R, M1, M2, Q, theta, (\d+) / theta, (\d+) W / \(M1 theta\), "
                       r"(\d+) W / \(M2 theta\)\)"),
            process=f(r"Gaussian process, ARD Matern-(\d)/(\d) on the same (\w+) features"),
            blend=f(r"GP weight (\d) u\^2 - (\d) u\^3, u = clip\(\(theta - (\d+)\) / (\d+), 0, 1\)"),
            folds=f(r"Nested cross-validation: (\w+) outer, (\w+) inner folds, grouped by input vector, balanced by integer theta and membership of the "
                    r"physical box; seeds (\d+)-(\d+)\."),
            measure=f(r"d_L = argmin over t in \[(\d+), (\d+)\] of sum_i w_i \[y_i - f_\{-i\}\(x_i, t\)\]\^2, minus L; out-of-fold curves, rows in the "
                      r"physical box weighted (\w+)\."),
            choice=f(r"smallest RMS of d_L over L = (\d+)\.\.(\d+), subject to: response RMSE at theta (\d+)-(\d+), (\d+)-(\d+), (\d+)-(\d+) and in the "
                     r"physical box each <= (\d\.\d+) times the refitted NN's, and RMS of d_L over (\d+)-(\d+) <= (\d\.\d+) times the refitted NN's\. "
                     r"Ties by candidate order\."),
            check=f(r"every safeguard kept, and RMS of d_L over (\d+)-(\d+) at least (\d+) % below the refitted NN's\. Otherwise v5\.19 stops here\."),
            floor=f(r"predicted sd not below the (\w+) percentile of its cross-fitted values"))
    except (AttributeError, ValueError):
        fail(f"{SPEC}: a constant of stage 1 was not found or is no number")


def precheck() -> None:
    """The code's constants are the specification's."""
    ends, probe = [v for r in C.REGIONS.values() if r for v in r], L.features([[12.0, 60.0, 2.0, 3.0, 70.0]], [8.0])[0]
    if len(probe) != 9:
        fail(f"{len(probe)} features, not those of {SPEC}")
    f = C.SAFE[0] / C.SAFE[1]
    want = dict(
        data=[D.N_TRAIN, D.TEST_SHARE, D.SPLIT_STATE, D.N_ROWS - D.N_TRAIN], networks=[L.MEMBERS, len(probe), probe[6] * 8, probe[7] * 16 / 12,
                                                                                    probe[8] * 24 / 12],
        process=[5, 2, len(probe)], blend=[3, 2, *L.BLEND], folds=[OUTER, INNER, SEEDS[0], SEEDS[-1]],
        measure=[C.minutes()[0], C.minutes()[-1], L.IN_BOX_WEIGHT], choice=[*C.UPPER, *ends, f, *C.LOWER, f],
        check=[*C.UPPER, 100 - 100 * C.GAIN[0] / C.GAIN[1]], floor=[V.PERCENTILE])
    got = spec_numbers()
    bad = [k for k in want if not np.allclose(want[k], got[k], rtol=0, atol=1e-12)]
    if bad or SEEDS != tuple(range(SEEDS[0], SEEDS[-1] + 1)) or not math.isclose(L.blend_weight(13.0), 3 * 0.3 ** 2 - 2 * 0.3 ** 3) or \
            list(probe[:6]) != [12, 60, 2, 3, 70, 8] or list(D.LEVELS) != list(range(1, 31)) or list(D.BOX_LO) != [10, 50, 1, 1, 50] or \
            list(D.BOX_HI) != [15, 100, 3, 3, 100]:
        fail(f"the constants are not those of {SPEC}: {', '.join(bad) or 'seeds, blend, features, levels or box'}")


# ------------------------------------------------------------------------------------------------------------ manifest
def design() -> dict:
    """Every constant a record depends on."""
    return json.loads(json.dumps(dict(
        data=dict(file=D.NPZ, rows=D.N_ROWS, training=D.N_TRAIN, share=D.TEST_SHARE, state=D.SPLIT_STATE, box=[D.BOX_LO.tolist(), D.BOX_HI.tolist()]),
        network=dict(hidden=L.HIDDEN, validation=L.VAL_SHARE, batch=L.BATCH, lr=L.LR, decay=L.DECAY, patience=L.PATIENCE, margin=L.MARGIN,
                     members=L.MEMBERS),
        process=dict(start=L.GP_START, bounds=L.GP_BOUNDS, jitter=L.JITTER, residual=L.RESIDUAL), blend=L.BLEND, budgets=L.BUDGETS,
        folds=dict(outer=OUTER, inner=INNER, repeats=REPEATS),
        measure=dict(steps=C.STEPS, weight=L.IN_BOX_WEIGHT, upper=C.UPPER, lower=C.LOWER, regions=C.REGIONS, safe=C.SAFE, gain=C.GAIN),
        variance=dict(knots=V.KNOTS, degree=V.DEGREE, ridge=V.RIDGE, percentile=V.PERCENTILE))))


def versions() -> dict:
    """Of what the random numbers and the arithmetic of a record come from; none is imported for it."""
    return dict(python=platform.python_version(), **{k: metadata.version(v) for k, v in LIBRARIES.items()})


def basis(seeds: Sequence[int], budget: str, study: bool) -> dict:
    """What a record depends on; key = its digest."""
    b = dict(study=STUDY, development=not study, seeds=list(seeds), budget=budget, design=design(), versions=versions(),
             code={p: sha256(ROOT / p) for p in CODE}, data={D.NPZ: sha256(ROOT / D.NPZ)})
    return dict(b, key=hashlib.sha256(json.dumps(b, sort_keys=True).encode()).hexdigest())


def changed(old: dict, now: dict) -> list:
    """The names of what a manifest holds and is not so now."""
    parts = [(a, k) for a in ("design", "versions", "code", "data") for k in sorted({*now[a], *old.get(a, {})})]
    return [k for k in ("study", "development", "seeds", "budget", "jobs", "spec") if k in now and old.get(k) != now[k]] + \
        [f"{a} {k}" for a, k in parts if now[a].get(k) != old.get(a, {}).get(k)]


def make_manifest(out, seeds, budget: str, study: bool) -> dict:
    """Writes the manifest, or checks that the one there is this launch's."""
    git = subprocess.run(["git", "-C", str(ROOT), "rev-parse", "HEAD"], capture_output=True, text=True)
    m = dict(basis(seeds, budget, study), spec=dict(file=SPEC, sha256=sha256(ROOT / SPEC)), commit=git.stdout.strip(),
             jobs=[n for p in PARTS for n in jobs(p, seeds)])
    f = Path(out) / "manifest.json"
    if not f.is_file():
        write_json(f, m)
        return m
    old = read_json(f)
    diff = changed(old, m)
    if diff:
        fail(f"{f} is the manifest of other runs (different: {', '.join(diff)}); records of two versions are not mixed")
    return old


def read_manifest(out, study: bool) -> dict:
    """The folder's manifest, checked against this code and this kind of launch."""
    m = read_json(Path(out) / "manifest.json")
    if m.get("study") != STUDY or m.get("development") is not (not study):
        fail(f"{out}/manifest.json is that of a {'development' if m.get('development') else 'study'} folder")
    check_seeds(m["seeds"], study)
    now = dict(basis(m["seeds"], m["budget"], study), spec=dict(file=SPEC, sha256=sha256(ROOT / SPEC)))
    diff = changed(m, now) or ["key"] * (m["key"] != now["key"])
    if diff or (study and m["budget"] != "full"):
        fail(f"{out}/manifest.json: changed since the launch: {', '.join(diff) or 'budget'}; records of two versions are not mixed")
    return m


# ------------------------------------------------------------------------------------------------------------ cross-validation
def artificial_seed(m: dict):
    """None in the study; a development run's responses come from its first seed."""
    return m["seeds"][0] if m["development"] else None


def outer_folds(rows: D.Rows, seed: int) -> np.ndarray:
    return D.folds(rows.X, rows.theta, OUTER, np.random.default_rng([FOLD_TAG, seed, 0]))


def left_out(rows: D.Rows, seed: int, k: int) -> np.ndarray:
    """[n] true for the rows training set (seed, k) does not have: outer fold k, or none (k = ALL)."""
    return np.zeros(len(rows.y), bool) if k == ALL else outer_folds(rows, seed) == k


def inner_folds(rows: D.Rows, seed: int, k: int, r: int) -> np.ndarray:
    """The four folds of repeat r; rows: those of training set (seed, k)."""
    return D.folds(rows.X, rows.theta, INNER, np.random.default_rng([FOLD_TAG, seed, 1 + k, r]))


def training_set(name: str, seeds: Sequence[int]) -> tuple:
    """(seed, k) of a cv job."""
    return (seeds[0], ALL) if name == "cv_all" else tuple(int(v) for v in name.split("_")[1:])


def cross_validate(rows: D.Rows, common: D.Scale, fold, key: tuple, budget: str) -> tuple:
    """(predictions [4, n], squared errors [4, 30, T], records) of four folds, every row predicted by fits that did not see it; key = (seed, k, r)."""
    grid = C.minutes()
    pred, sse, rec = np.full((len(L.CANDIDATES), len(rows.y)), np.nan), 0.0, []
    for j in range(INNER):
        f, r = L.fit(rows.take(fold != j), (*key, j), budget)
        pred[:, fold == j], s = L.evaluate(f, rows.take(fold == j), common, grid)
        sse, rec = sse + s, rec + [r]
    return pred, sse, rec


def cv_job(name: str, m: dict) -> tuple:
    """(record, arrays) of the choosing procedure's fits on one training set, and of the refits there if some rows are left out."""
    seed, k = training_set(name, m["seeds"])
    rows = D.training(artificial_seed(m))
    common, out = D.Scale.fit(rows.y), left_out(rows, seed, k)
    inside = rows.take(~out)
    within = D.Scale.fit(inside.y)                       # a choice is measured on the scale of its own rows: nothing of the rows left out enters it
    fold = [inner_folds(inside, seed, k, r) for r in range(REPEATS[m["budget"]])]
    pred, sse, rec = zip(*(cross_validate(inside, within, v, (seed, k, r), m["budget"]) for r, v in enumerate(fold)))
    rec, arrays = [r for v in rec for r in v], dict(inside=np.flatnonzero(~out), fold=np.array(fold), pred=np.array(pred), sse=np.array(sse))
    if k != ALL:
        f, r = L.fit(inside, (seed, k, 0, INNER), m["budget"])
        p, s = L.evaluate(f, rows.take(out), common, C.minutes())
        rec.append(r)
        arrays.update(outside=np.flatnonzero(out), pred_out=p, sse_out=s)
    return dict(seed=seed, outer=k, fits=rec, artificial=m["development"]), arrays


def load_cv(out, m: dict, name: str, rows: D.Rows) -> dict:
    """The arrays of a cv job, checked: it belongs to this manifest, its arrays are the ones it wrote, its rows and folds are the seeds'.  inside [n];
    fold [R, n], pred [R, 4, n], sse [R, 4, 30, T] of the R repeats; of an outer fold outside [o], pred_out [4, o], sse_out [4, 30, T]."""
    seed, k = training_set(name, m["seeds"])
    rec, f = read_json(Path(out) / f"{name}.json"), Path(out) / f"{name}.npz"
    bad = [a for a, b in (("name", name), ("manifest", m["key"]), ("seed", seed), ("outer", k), ("artificial", m["development"])) if rec.get(a) != b]
    if bad or not f.is_file() or sha256(f) != rec.get("arrays"):
        fail(f"{name} is not that job or its arrays are not the ones it wrote" + f" ({', '.join(bad)})" * bool(bad))
    with np.load(f, allow_pickle=False) as z:
        a = {n: z[n] for n in z.files}
    where, repeats = left_out(rows, seed, k), REPEATS[m["budget"]]
    inside, one = np.flatnonzero(~where), (len(L.CANDIDATES), len(D.LEVELS), len(C.minutes()))
    fold = [inner_folds(rows.take(inside), seed, k, r) for r in range(repeats)]
    ok = np.array_equal(a["inside"], inside) and np.array_equal(a["fold"], fold) and a["sse"].shape == (repeats, *one) and \
        a["pred"].shape == (repeats, one[0], len(inside)) and (k == ALL or (
            np.array_equal(a["outside"], np.flatnonzero(where)) and a["sse_out"].shape == one and a["pred_out"].shape == (one[0], where.sum())))
    if not ok or not all(np.isfinite(v).all() for v in a.values()):
        fail(f"{name}.npz does not hold the rows, folds and finite predictions of this seed")
    return a


# ------------------------------------------------------------------------------------------------------------ choice
def choice_job(out, m: dict) -> dict:
    rows, seeds, first = D.training(artificial_seed(m)), m["seeds"], [1] * OUTER
    y, n = D.Scale.fit(rows.y).of(rows.y), len(rows.y)
    got = {k: load_cv(out, m, k, rows) for k in jobs("cv", seeds)}

    def choose(name: str, repeats=slice(None)) -> dict:
        """The choosing procedure on the training set of this job."""
        a = got[name]
        X, t, v = rows.X[a["inside"]], rows.theta[a["inside"]], D.Scale.fit(rows.y[a["inside"]]).of(rows.y[a["inside"]])
        return C.choose(C.pool([C.measures(X, t, v, p, s) for p, s in zip(a["pred"][repeats], a["sse"][repeats])]))

    def outside(s: int, *picks) -> tuple:
        """(predictions [len(picks), n], measures) of one seed's refits on the rows they have not seen; a pick: the candidate of every outer fold."""
        pred, sse = np.empty((len(picks), n)), 0.0
        for k in range(OUTER):
            a, c = got[f"cv_{s}_{k}"], [p[k] - 1 for p in picks]
            pred[:, a["outside"]], sse = a["pred_out"][c], sse + a["sse_out"][c]
        return pred, C.measures(rows.X, rows.theta, y, pred, sse)
    inner, again = [[choose(f"cv_{s}_{k}") for k in range(OUTER)] for s in seeds], choose("cv_all")
    names = ("procedure", "network", *(f"candidate {c}" for c in L.CANDIDATES))
    judged = [outside(s, [c["chosen"] for c in v], first, *([c] * OUTER for c in L.CANDIDATES)) for s, v in zip(seeds, inner)]
    pooled = C.pool([v for _, v in judged])
    check = C.outer_check(C.part(pooled, [0, 1]))
    alone = [dict(seed=s, outer=[c["chosen"] for c in v], **C.outer_check(C.part(C.pool([a]), [0, 1]))) for s, v, (_, a) in zip(seeds, inner, judged)]
    r, d = y - np.array([p for p, _ in judged]), np.array([v["d"] for _, v in judged])                      # [seeds, names, n], [seeds, names, 30]
    at30 = r[:, :, rows.theta == D.LEVELS[-1]]
    return dict(passed=check["passed"] and again["chosen"] != 1, outer=check, choice=again,
                inner=[dict(seed=s, outer=k, **c) for s, v in zip(seeds, inner) for k, c in enumerate(v)], seeds_alone=alone,
                repeats_alone=[choose("cv_all", [r])["chosen"] for r in range(REPEATS[m["budget"]])],
                candidates_outside=C.choose(C.part(pooled, range(2, 6)))["candidates"],
                levels={v: C.by_level(rows.theta, r[:, c], d[:, c]) for c, v in enumerate(names[:2])}, box_rows=[
                    int((D.in_box(rows.X) & (rows.theta == v)).sum()) for v in D.LEVELS],
                at30=[dict(what=v, mean=float(at30[:, c].mean()), sd=float(at30[:, c].mean(0).std(ddof=1)), rows=at30.shape[2],
                           d=float(d[:, c, -1].mean()) / C.STEPS) for c, v in enumerate(names)])


# ------------------------------------------------------------------------------------------------------------ the frozen emulator
def cross_fitted(out, m: dict, rows: D.Rows, candidate: int) -> tuple:
    """(residuals [R, n] of the candidate in the R cross-validations on all rows, the folds of the first [n])"""
    a = load_cv(out, m, "cv_all", rows)
    return D.Scale.fit(rows.y).of(rows.y) - a["pred"][:, candidate - 1], a["fold"][0]


def final_job(out, m: dict) -> dict:
    c = read_json(Path(out) / "choice.json")
    if c["passed"] != (c["outer"]["passed"] and c["choice"]["chosen"] != 1) or c["outer"]["passed"] != all(r["ok"] for r in c["outer"]["conditions"]):
        fail("choice.json contradicts itself")
    if not c["passed"]:
        return dict(frozen=False, reason="the outer check failed" if not c["outer"]["passed"] else "the choice on all rows is candidate 1")
    rows, k = D.training(artificial_seed(m)), c["choice"]["chosen"]
    r, fold = cross_fitted(out, m, rows, k)
    var, own = V.fit(rows.X, rows.theta, (r ** 2).mean(0), fold)
    f, rec = L.fit(rows, (m["seeds"][0], ALL, 0, INNER), m["budget"], Z.PARTS[k])
    em = Z.Frozen(k, f, var, Z.old_transforms(rows), dict(version=VERSION, manifest=m["key"], commit=m["commit"], development=m["development"],
                                                          candidate=L.NAMES[k], choice=sha256(Path(out) / "choice.json")))
    tmp = Path(out) / f"{ARTEFACT}.tmp{os.getpid()}"
    digest = em.save(tmp)
    os.replace(tmp, Path(out) / ARTEFACT)
    box, sd = D.in_box(rows.X), np.maximum(own, var.floor)
    return dict(frozen=True, candidate=k, artefact=ARTEFACT, sha256=digest, fit=rec, variance=dict(
        floor=var.floor, intercept=float(var.b[0]), coefficients=dict(zip(V.NAMES, var.b[1:].tolist())), at_floor=float((own <= var.floor).mean()),
        audit=V.audit(rows.X, rows.theta, box, r, sd)))


def report_job(out, m: dict) -> dict:
    c, f = (read_json(Path(out) / f"{n}.json") for n in ("choice", "final"))
    held = None
    if f["frozen"]:                                      # the 400 rows are read only here, when the frozen file is there and is the one of its job
        em = Z.Frozen.load(Path(out) / ARTEFACT, f["sha256"])
        if em.about["manifest"] != m["key"] or em.about["choice"] != sha256(Path(out) / "choice.json"):
            fail(f"{ARTEFACT} was made from another choice")
        rows = D.held_out(artificial_seed(m))
        mean, sd = em.at(rows.X, rows.theta), np.sqrt(em.variance.of(rows.X, rows.theta))
        held = V.audit(rows.X, rows.theta, D.in_box(rows.X), em.fit.scale.of(rows.y) - mean, sd)
    gp = [r["gp"] for n in jobs("cv", m["seeds"]) for r in read_json(Path(out) / f"{n}.json")["fits"]]
    rec = dict(passed=c["passed"], outer=c["outer"], choice=c["choice"], final=f, held_out=held, process=P.process_summary(gp))
    text = P.report(c, f, held, rec["process"], m, L.NAMES)
    write_bytes(Path(out) / "select.md", text.encode())
    write_json(Path(out) / "select.json", dict(rec, manifest=m["key"], development=m["development"]))
    return dict(report="select.md")


def job(name: str, out, study: bool) -> dict:
    t0, m = time.perf_counter(), read_manifest(out, study)
    part = part_of(name, m["seeds"])
    check_order(out, part, m["seeds"])
    if part == "cv":
        rec, arrays = cv_job(name, m)
        tmp = Path(out) / f"{name}.tmp{os.getpid()}.npz"
        np.savez(tmp, **arrays)
        os.replace(tmp, Path(out) / f"{name}.npz")
        rec["arrays"] = sha256(Path(out) / f"{name}.npz")
    else:
        for p in PARTS[1:PARTS.index(part)]:
            if read_json(Path(out) / f"{p}.json").get("manifest") != m["key"]:
                fail(f"{p}.json belongs to another manifest")
        rec = dict(choice=choice_job, final=final_job, report=report_job)[part](out, m)
    rec.update(version=VERSION, name=name, manifest=m["key"], development=m["development"], seconds=time.perf_counter() - t0)
    write_json(Path(out) / f"{name}.json", rec)
    return rec


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("manifest")
    p.add_argument("--out", required=True)
    p.add_argument("--study", action="store_true")
    p.add_argument("--seeds", type=int, nargs="+", default=None)
    p.add_argument("--budget", choices=sorted(L.BUDGETS), default=None)
    p = sub.add_parser("jobs")
    p.add_argument("part")
    p.add_argument("--out", required=True)
    p = sub.add_parser("run")
    p.add_argument("name")
    p.add_argument("--out", required=True)
    p.add_argument("--study", action="store_true")
    sub.add_parser("precheck")
    a = ap.parse_args(argv)
    if a.cmd == "precheck":
        precheck()
    elif a.cmd == "jobs":
        print("\n".join(jobs(a.part, read_json(Path(a.out) / "manifest.json")["seeds"])))
    elif a.cmd == "manifest":
        check_launch(a.out, a.study)
        seeds = check_seeds(a.seeds, a.study)
        if a.study and a.budget not in (None, "full"):
            fail("the study has the full budget")
        precheck()
        m = make_manifest(a.out, seeds, "full" if a.study else a.budget or "small", a.study)
        print(f"{a.out}/manifest.json: {len(m['jobs'])} jobs, key {m['key'][:12]}")
    else:
        check_launch(a.out, a.study)
        rec = job(a.name, a.out, a.study)
        print(f"{VERSION}: {a.name}, {rec['seconds']:.1f} s")                    # never a result
    return 0


if __name__ == "__main__":
    no_physical()
    sys.exit(main())
