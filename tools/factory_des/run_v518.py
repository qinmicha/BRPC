"""The runner of v5.18, stage 1 (specification docs/notes/v518_spec.md): FactoryDES-1's emulator and its blind numerical gate.  Run from the
repository root:

    python -m tools.factory_des.run_v518 manifest --out FOLDER [--study | --seeds TRAINING NETWORK GATE]
    python -m tools.factory_des.run_v518 jobs PART --out FOLDER             the jobs of a part, one name per line
    python -m tools.factory_des.run_v518 run NAME --out FOLDER [--study]    one job: FOLDER/NAME.json
    python -m tools.factory_des.run_v518 precheck

The parts, in this order; a job refuses to start while a job of an earlier part is missing:
    train      train_00 .. train_39   2,000 designs x 4 coarse replications, 50 designs per job
    emulator   emulator               the network, trained on them: emulator.npz, its sha256 in emulator.json
    coarse     coarse_0 .. coarse_9   the gate's 100 designs x 30 coarse replications, 10 designs per job
    noise      noise                  sigma^2 of stage 2 = mean (C_ir - f_i)^2 over these 3,000 runs, frozen before any fine run exists
    fine       fine_0 .. fine_9       the fine replications of the same designs, with the same arrivals
    gate       gate                   the decision; then, without a role, the estimates' own noise and the tables: gate.md, gate.json
Every job after the emulator records the sha256 of emulator.npz, every one after the noise that of noise.json; the gate stops if they are not one.

manifest: the constants of the specification (precheck), then FOLDER/manifest.json (design, seeds, sha256 of the code, versions of Python, numpy and
torch, jobs), or the check that the one there is the same (a resumed launch).  Every job compares its own code, design, seeds and versions with it
and carries its key.
--study: seeds 3500, 3501, 3502, the folder figs/recall/s18/gate and committed code only (this package, the launcher, the specification equal to
HEAD; Finder's .DS_Store files do not count), checked at the launch and at every job.
Without it a development run: three different seeds from 9100 on, any folder outside figs/recall/s18.  DEVELOPMENT IS BLIND BY CONSTRUCTION: the
event loop runs as in the study (its cost and its conservation laws are the real ones), then every number is replaced by one of an artificial
factory before anything is written, so no development folder can hold a response, a throughput or a gate statistic of the specified factory."""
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

from . import designs as D
from . import emulator as E
from . import factory as F
from . import gate as G

ROOT = Path(__file__).resolve().parents[2]
STUDY, VERSION, SPEC = "v518", "v5.18 stage 1", "docs/notes/v518_spec.md"
DIR, LAUNCHER = "figs/recall/s18/gate", "figs/recall/logs/s18_v518_gate.sh"
HOME = "figs/recall/s18"                                 # where no development run may write
COMMITTED = ("tools/factory_des", LAUNCHER, SPEC)
CODE = tuple(f"tools/factory_des/{f}.py" for f in ("factory", "designs", "emulator", "gate", "run_v518"))
SEEDS = (3500, 3501, 3502)                               # training runs, network, gate runs
DEV_FROM = 9100
PARTS = ("train", "emulator", "coarse", "noise", "fine", "gate")
CHUNK = dict(train=50, coarse=10, fine=10)               # designs per job
COLS = ("N", "lost", "waiting", "wip", "A", "S", "O", "received", "stock", "held", "work", "blocked", "Y")
ARTEFACT = "emulator.npz"


def fail(msg: str) -> None:
    raise SystemExit(f"factory_des: {msg}")


def sha256(path) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def write_json(path, obj) -> None:
    """At once or not at all: a job whose JSON exists has ended."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(f"{path.name}.tmp{os.getpid()}")
    tmp.write_text(json.dumps(obj, allow_nan=False), encoding="utf-8")
    os.replace(tmp, path)


def read_json(path) -> dict:
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    except FileNotFoundError:
        fail(f"{path} is missing")
    except ValueError as e:
        fail(f"{path} is not readable JSON: {e}")


# ------------------------------------------------------------------------------------------------------------ jobs
def jobs(part: str) -> list:
    if part not in PARTS:
        fail(f"{part}: not a part ({', '.join(PARTS)})")
    if part not in CHUNK:
        return [part]
    n = (D.N_TRAIN if part == "train" else D.N_GATE) // CHUNK[part]
    return [f"{part}_{k:0{len(str(n - 1))}d}" for k in range(n)]


def part_of(name: str) -> str:
    part = name.split("_")[0]
    if part not in PARTS or name not in jobs(part):
        fail(f"{name}: not a job of v5.18")
    return part


def rows_of(name: str) -> range:
    """The design ids of a job."""
    part, k = name.split("_")
    return range(int(k) * CHUNK[part], (int(k) + 1) * CHUNK[part])


def check_order(out, part: str) -> None:
    miss = [n for p in PARTS[:PARTS.index(part)] for n in jobs(p) if not (Path(out) / f"{n}.json").is_file()]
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
        fail(f"the study runs only from committed code and specification ({', '.join(COMMITTED)} equal to HEAD): " + "; ".join(bad[:6])
             + " ..." * (len(bad) > 6))


def check_seeds(seeds, study: bool) -> tuple:
    seeds = tuple(int(s) for s in seeds or ())
    if study:
        if seeds and seeds != SEEDS:
            fail(f"the study's seeds are {SEEDS}")
        return SEEDS
    if len(seeds) != 3 or len(set(seeds)) != 3 or min(seeds) < DEV_FROM:
        fail(f"a development run needs --seeds with three different numbers from {DEV_FROM} on (training runs, network, gate runs)")
    return seeds


# ------------------------------------------------------------------------------------------------------------ the specification
def spec_numbers() -> dict:
    """The constants as the specification prints them."""
    t = " ".join((ROOT / SPEC).read_text(encoding="utf-8").split())
    word = dict(four=4, six=6, two=2)
    num = lambda v: float(word.get(v, v.replace(",", "") if isinstance(v, str) else v))
    f = lambda p: [num(v) for v in re.search(p, t).groups()]
    try:
        return dict(
            end=f(r"\[0, (\d+)\), no warm-up"), places=f(r"CustomerBuffer: (\w+) waiting places, FIFO"),
            lead=f(r"capacity and initial stock R \+ Q\. After each issue, if on-hand plus outstanding <= R, order Q kits; any number of "
                   r"outstanding orders; lead time (\d+) min"),
            coarse=f(r"Coarse service: deterministic W/(\d), (\d+)W/(\d+), W "),
            fine=f(r"means W/2, W, W, CV (0\.\d+) \(log variance log (1\.\d+)\)\. Each cleaner fails after exponential productive time of mean "
                   r"(\d+) min, repaired in exactly (\d+) min"),
            money=f(r"Y = (\d+) S - (\d+) A - (\d+) O - (\d+) \(1 \+ M1 \+ M2\) (\d+) - \((0\.\d+) / (\d+)\) \* integral of on-hand kits"),
            tags=[1.0 * (re.search(r"tags 1-5 = arrivals, assembly, cleaning, inspection, failures; 0 = design generation", t) is not None)],
            box=f(r"over W (\d+)-(\d+), R (\d+)-(\d+), M1 and M2 (\d)-(\d), Q (\d+)-(\d+), theta (\d+)-(\d+) \(integers\)"),
            train=f(r"\(integers\): seed (\d+), ([\d,]+) distinct designs, (\w+) replications each"),
            network=f(r"Random ([\d,]+) / (\d+) split of the designs\. MLP (\d)-(\d+)-(\d+)-(\d+)-(\d), ReLU, seed (\d+) on the CPU"),
            adam=f(r"AdamW, learning rate (\de-\d), weight decay (\de-\d), MSE, batch (\d+), at most (\d+) epochs, patience (\d+)"),
            gate=f(r"Numerical gate \(seed (\d+); (\d+) independent designs, uniform over the physical box, theta cycling through (\d+), (\d+), "
                   r"\.\.\., (\d+); (\d+) paired replications; no training combination\)"),
            item1=f(r"falls from (\d+) to (\d+) and from (\d+) to (\d+) min by at least one pooled within-level SD"),
            item2=f(r"D\^2 > 0 and D\^2 >= (\d) max\(0, E\^2\): over all levels, and over (\d+)-(\d+) min alone"),
            item3=f(r"D\^2 >= < s_F\^2 > / (\d): over all levels, and over (\d+)-(\d+) min alone"),
            item4=f(r"At (\w+) or more of (\d+), (\d+), (\d+) min: dbar_L\^2 - s_\{d,L\}\^2 / n_L >= max\{ V_L / (\d+), (\d) max\(0, E_L\^2\) \}"))
    except AttributeError:
        fail(f"{SPEC}: a constant of stage 1 was not found")


def precheck() -> None:
    """The code's constants are the specification's, and its worked example holds."""
    a, c, i = (v[0] for v in F.coarse_times(16.0, 1))
    want = dict(
        end=[F.END], places=[F.PLACES], lead=[F.LEAD], coarse=[16.0 / a, c, i], fine=[F.CV, round(1 + F.CV ** 2, 10), F.MTBF, F.REPAIR],
        money=[F.PRICE, F.MATERIAL, F.ORDER, F.MACHINE, F.END / 60, F.HOLDING, 1440.0],
        tags=[1.0 * (F.TAGS == dict(design=0, arrivals=1, assembly=2, cleaning=3, inspection=4, failures=5))],
        box=[*(v for k in ("W", "R", "M1", "Q") for v in D.BOX[k]), *D.THETA], train=[SEEDS[0], D.N_TRAIN, D.REPS_TRAIN],
        network=[E.N_FIT, D.N_TRAIN - E.N_FIT, *E.WIDTHS, SEEDS[1]], adam=[E.LR, E.DECAY, E.BATCH, E.EPOCHS, E.PATIENCE],
        gate=[SEEDS[2], D.N_GATE, D.LEVELS[0], D.LEVELS[1], D.LEVELS[-1], D.REPS_GATE], item1=[v for s in G.STEPS for v in s],
        item2=[G.RATIO, G.UPPER[0], G.UPPER[-1]], item3=[G.SHARE, G.UPPER[0], G.UPPER[-1]], item4=[G.NEED, *G.MIDDLE, G.BATCH, G.RATIO])
    got = spec_numbers()
    bad = [k for k in want if [float(v) for v in want[k]] != got[k]]
    if bad or D.BOX["M1"] != D.BOX["M2"] or D.LEVELS != tuple(range(5, 31, 5)) or G.LEVELS != D.LEVELS or G.FALL != 1.0:
        fail(f"the constants are not those of {SPEC}: {', '.join(bad) or 'box, levels or item 1'}")
    log = []
    F.simulate(50, 50, 1, 1, [0.0], *F.coarse_times(10, 1), log=log)
    if log[-1][:2] != (25.625, "shipped"):
        fail("W = 10 and one customer at 0: the coarse factory does not ship at 25.625 min")


# ------------------------------------------------------------------------------------------------------------ manifest
def design() -> dict:
    """Every constant a record depends on."""
    return json.loads(json.dumps(dict(
        factory=dict(end=F.END, places=F.PLACES, lead=F.LEAD, cv=F.CV, mtbf=F.MTBF, repair=F.REPAIR, tags=F.TAGS,
                     money=dict(price=F.PRICE, material=F.MATERIAL, order=F.ORDER, machine=F.MACHINE, holding=F.HOLDING)),
        training=dict(box=D.BOX, theta=D.THETA, designs=D.N_TRAIN, replications=D.REPS_TRAIN),
        emulator=dict(widths=E.WIDTHS, fit=E.N_FIT, lr=E.LR, decay=E.DECAY, batch=E.BATCH, epochs=E.EPOCHS, patience=E.PATIENCE),
        gate=dict(designs=D.N_GATE, replications=D.REPS_GATE, levels=D.LEVELS, upper=G.UPPER, steps=G.STEPS, middle=G.MIDDLE, fall=G.FALL,
                  ratio=G.RATIO, share=G.SHARE, batch=G.BATCH, need=G.NEED, pooled=G.POOLED), chunk=CHUNK)))


def versions() -> dict:
    """Of what the random numbers and the arithmetic of a record come from; torch is not imported for it."""
    return dict(python=platform.python_version(), numpy=np.__version__, torch=metadata.version("torch"))


def basis(seeds: Sequence[int], study: bool) -> dict:
    """What a record depends on; key = its digest."""
    b = dict(study=STUDY, development=not study, seeds=list(seeds), design=design(), versions=versions(), code={p: sha256(ROOT / p) for p in CODE})
    return dict(b, key=hashlib.sha256(json.dumps(b, sort_keys=True).encode()).hexdigest())


def changed(old: dict, now: dict) -> list:
    """The names of what a manifest holds and is not so now."""
    parts = [(a, k) for a in ("design", "versions", "code") for k in sorted({*now[a], *old.get(a, {})})]
    return [k for k in ("study", "development", "seeds", "jobs", "spec") if k in now and old.get(k) != now[k]] + \
        [f"{a} {k}" for a, k in parts if now[a].get(k) != old.get(a, {}).get(k)]


def make_manifest(out, seeds, study: bool) -> dict:
    """Writes the manifest, or checks that the one there is this launch's."""
    git = subprocess.run(["git", "-C", str(ROOT), "rev-parse", "HEAD"], capture_output=True, text=True)
    m = dict(basis(seeds, study), spec=dict(file=SPEC, sha256=sha256(ROOT / SPEC)), commit=git.stdout.strip(),
             jobs=[n for p in PARTS for n in jobs(p)])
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
    now = dict(basis(m["seeds"], study), spec=dict(file=SPEC, sha256=sha256(ROOT / SPEC)))
    diff = changed(m, now) or ["key"] * (m["key"] != now["key"])
    if diff:
        fail(f"{out}/manifest.json: changed since the launch: {', '.join(diff)}; records of two versions are not mixed")
    return m


# ------------------------------------------------------------------------------------------------------------ runs
def designs_of(part: str, seeds: Sequence[int]) -> np.ndarray:
    X = D.hypercube(seeds[0])
    return X if part == "train" else D.gate_designs(seeds[2], X)


def artificial(kind: str, x: F.Design, seed: int, i: int, rep: int) -> dict:
    """The counts of a made-up factory (development runs): they obey the conservation laws and the ledger, a coarse and a fine run share their
    customers, and nothing in them is a formula of the real factory."""
    x = F.Design(*x)
    both, g = (np.random.default_rng([seed, i, rep, 90 + k]) for k in (0, 1 + F.KINDS.index(kind)))
    m, share = (1, x.M1, x.M2), g.uniform(0.2, 0.6, 3)
    N = 1700 - 25 * x.theta + int(both.integers(0, 40))
    A = int(1300 - 25 * x.theta + 12 * (x.W - 12) * x.M1 + (40 if kind == "fine" else 0) + 15 * min(3.0, max(-3.0, g.standard_normal())))
    wip, waiting, O = int(g.integers(0, sum(m) + 1)), int(g.integers(0, F.PLACES + 1)), A // x.Q
    r = dict(N=N, lost=N - A - waiting, waiting=waiting, wip=wip, A=A, S=A - wip, O=O, received=O, stock=x.R + x.Q + O * x.Q - A,
             held=float(g.uniform(0.4, 0.6) * (x.R + x.Q) * F.END), work=[float(s * k * F.END) for s, k in zip(share, m)],
             blocked=[float(0.1 * s * k * F.END) for s, k in zip(share, m)])
    bad = F.violations(r, x)
    if bad:
        fail(f"the artificial factory breaks a conservation law: {', '.join(bad)}")
    return dict(r, Y=F.revenue(r, x.M1, x.M2))


def simulate_job(name: str, m: dict, study: bool) -> dict:
    """The runs of one job, columns [designs][replications]; a broken conservation law stops it.  Development: module text."""
    part, X = part_of(name), designs_of(part_of(name), m["seeds"])
    kind, seed, reps = ("coarse", m["seeds"][0], D.REPS_TRAIN) if part == "train" else (part, m["seeds"][2], D.REPS_GATE)
    runs = {c: [] for c in COLS}
    for i in rows_of(name):
        x = F.Design(*(int(v) for v in X[i]))
        rows = [F.run(kind, x, seed, i, rep) for rep in range(reps)]
        if not study:
            rows = [artificial(kind, x, seed, i, rep) for rep in range(reps)]
        for c in COLS:
            runs[c].append([r[c] for r in rows])
    return dict(designs=[int(i) for i in rows_of(name)], x=[[int(v) for v in X[i]] for i in rows_of(name)], replications=reps, runs=runs,
                artificial=not study)


def shaped(v, shape: Sequence[int]) -> bool:
    """v is a nested list of numbers of this shape."""
    if not shape:
        return isinstance(v, (int, float)) and math.isfinite(v)
    return isinstance(v, list) and len(v) == shape[0] and all(shaped(w, shape[1:]) for w in v)


def load_runs(out, part: str, m: dict) -> tuple:
    """(designs [n, 6], columns {name: [n, replications(, 3)]}) of a part.  Everything a job has written is checked again: it belongs to this
    manifest, holds the designs the seeds give, obeys the conservation laws, and Y is the ledger of its counts."""
    X, reps = designs_of(part, m["seeds"]), D.REPS_TRAIN if part == "train" else D.REPS_GATE
    cols = {c: [] for c in COLS}
    for name in jobs(part):
        rec = read_json(Path(out) / f"{name}.json")
        ids = list(rows_of(name))
        bad = [k for k, v in (("name", name), ("manifest", m["key"]), ("designs", ids), ("x", X[ids].tolist()), ("replications", reps),
                              ("artificial", m["development"])) if rec.get(k) != v]
        shape = [c for c in COLS if not shaped(rec.get("runs", {}).get(c), (len(ids), reps, 3)[:3 if c in ("work", "blocked") else 2])]
        if bad or shape:
            fail(f"{name}.json is not that job: {', '.join(bad + shape)}")
        for a, i in enumerate(ids):
            x = F.Design(*(int(v) for v in X[i]))
            for r in range(reps):
                run = {c: rec["runs"][c][a][r] for c in COLS}
                broken = F.violations(run, x) + ["revenue"] * (run["Y"] != F.revenue(run, x.M1, x.M2))
                if broken:
                    fail(f"{name}.json, design {i}, replication {r}: {', '.join(broken)}")
        for c in COLS:
            cols[c] += rec["runs"][c]
    return X, {c: np.array(v) for c, v in cols.items()}


# ------------------------------------------------------------------------------------------------------------ emulator, noise, gate
def emulator_job(out, m: dict) -> dict:
    X, runs = load_runs(out, "train", m)
    em, rec = E.fit(X, runs["Y"], m["seeds"][1])
    if not np.isfinite(em.predict(X)).all():
        fail("the emulator's predictions are not finite numbers")
    tmp = Path(out) / f"{ARTEFACT}.tmp{os.getpid()}"
    em.save(tmp)
    os.replace(tmp, Path(out) / ARTEFACT)
    return dict(rec, artefact=ARTEFACT, sha256=sha256(Path(out) / ARTEFACT))


def frozen(out, noise: bool) -> dict:
    """The digests of what must not change any more: the emulator, and (noise) sigma^2.  Stops if the artefact is not the one of its job."""
    f = Path(out) / ARTEFACT
    if not f.is_file() or read_json(Path(out) / "emulator.json")["sha256"] != sha256(f):
        fail(f"{f} is missing or not the artefact emulator.json names")
    return dict(emulator=sha256(f), **(dict(noise=sha256(Path(out) / "noise.json")) if noise else {}))


def coarse_noise(em: E.Emulator, X, Y) -> float:
    """sigma^2 = mean of (C_ir - f_i)^2 over all coarse gate runs."""
    return float(((em.transform(Y) - em.predict(X)[:, None]) ** 2).mean())


def noise_job(out, m: dict) -> dict:
    X, runs = load_runs(out, "coarse", m)
    s2 = coarse_noise(E.Emulator.load(Path(out) / ARTEFACT), X, runs["Y"])
    return dict(sigma2=s2, sigma=math.sqrt(s2), runs=int(runs["Y"].size))


def gate_job(out, m: dict) -> dict:
    """The decision, then what has no role (the estimates' own noise, the tables), then gate.md."""
    now = frozen(out, True)
    for name in jobs("coarse") + ["noise"] + jobs("fine"):
        rec = read_json(Path(out) / f"{name}.json")
        if rec["frozen"] != {k: v for k, v in now.items() if k == "emulator" or part_of(name) == "fine"}:
            fail(f"{name}.json was made with another emulator or another sigma^2 than the ones in the folder")
    X, c = load_runs(out, "coarse", m)
    f, em = load_runs(out, "fine", m)[1], E.Emulator.load(Path(out) / ARTEFACT)
    if (c["N"] != f["N"]).any():
        fail("a coarse run and its fine partner do not have the same number of customers")
    s2 = read_json(Path(out) / "noise.json")["sigma2"]
    if s2 != coarse_noise(em, X, c["Y"]):
        fail("noise.json is not sigma^2 of the coarse runs")
    theta, dollars, units = X[:, 5], dict(coarse=c["Y"], fine=f["Y"]), (em.transform(c["Y"]), em.transform(f["Y"]), em.predict(X))
    if not all(np.isfinite(v).all() for v in (*dollars.values(), *units)):
        fail("a response or a prediction is not a finite number: a defect, not a verdict")
    g = G.decide(theta, dollars, *units)
    own = G.margins(theta, dollars, *units)                                 # beside the limits, after the decision, never read by it
    levels, rec = G.by_level(theta, X, dollars, dict(coarse=c, fine=f), *units, F.END), read_json(Path(out) / "emulator.json")
    facts = {"seeds": f"training runs {m['seeds'][0]}, network {m['seeds'][1]}, gate runs {m['seeds'][2]}", "commit": m["commit"],
             "versions": ", ".join(f"{k} {v}" for k, v in m["versions"].items()),
             "specification": f"{SPEC}, sha256 {m['spec']['sha256'][:12]}", "emulator": f"{ARTEFACT}, sha256 {now['emulator'][:12]}, weights of "
             f"epoch {rec['best_epoch']} of {rec['epochs']}, validation MSE {rec['validation_mse']:.4g}",
             "response": f"sign(Y) log(1 + |Y| / c), c = {em.c:,.0f} dollars, minus {em.mean:.4g}, divided by {em.sd:.4g}",
             "sigma^2 for stage 2 (coarse gate runs only, frozen before the fine runs)": f"{s2:.4g}, sigma {math.sqrt(s2):.4g}",
             "runs": f"{c['Y'].size + f['Y'].size:,} gate runs; every one obeys the conservation laws and its revenue is the ledger of its counts"}
    tmp = Path(out) / f"gate.md.tmp{os.getpid()}"
    tmp.write_text(G.report(g, own, levels, facts, artificial=m["development"]), encoding="utf-8")
    os.replace(tmp, Path(out) / "gate.md")
    return dict(g, items={str(k): v for k, v in g["items"].items()}, margins=dict(role="none", method=G.JACKKNIFE, rows=own), levels=levels,
                sigma2=s2)


def job(name: str, out, study: bool) -> dict:
    t0, part, m = time.perf_counter(), part_of(name), read_manifest(out, study)
    check_order(out, part)
    if part in CHUNK:
        rec = simulate_job(name, m, study)
    else:
        rec = dict(emulator=emulator_job, noise=noise_job, gate=gate_job)[part](out, m)
    k = PARTS.index(part)
    if k > PARTS.index("emulator"):
        rec["frozen"] = frozen(out, k > PARTS.index("noise"))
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
        read_json(Path(a.out) / "manifest.json")
        print("\n".join(jobs(a.part)))
    elif a.cmd == "manifest":
        check_launch(a.out, a.study)
        seeds = check_seeds(a.seeds, a.study)
        precheck()
        m = make_manifest(a.out, seeds, a.study)
        print(f"{a.out}/manifest.json: {len(m['jobs'])} jobs, key {m['key'][:12]}")
    else:
        part_of(a.name)
        check_launch(a.out, a.study)
        rec = job(a.name, a.out, a.study)
        print(f"{VERSION}: {a.name}, {rec['seconds']:.1f} s")                    # never a result
    return 0


if __name__ == "__main__":
    sys.exit(main())
