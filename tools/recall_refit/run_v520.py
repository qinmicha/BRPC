"""The runner of v5.20 (specification docs/notes/v520_spec.md, binding).  Run from the repository root:

    python -m tools.recall_refit.run_v520 manifest --out FOLDER (--study | --refits 9400 .. --nine 9420 .. --streams 9500 .. --splits N)
    python -m tools.recall_refit.run_v520 jobs PART --out FOLDER            the jobs of a part, one name per line
    python -m tools.recall_refit.run_v520 run NAME --out FOLDER [--study]   one job: FOLDER/NAME.json
    python -m tools.recall_refit.run_v520 precheck

The parts, in this order; a job refuses to start while a job of an earlier part is missing:
    fit      net_<training seed>              one network of C or E, trained on simulator rows and saved as net_<seed>.npz; its diagnostics there
    freeze   freeze                           the digests of every network, of the file in use, of data, code and specification; the diagnostics of A, D
                                              and E.  Refused if a filter job has left anything in the folder; from then on no network is fitted again
                                              In both parts the process cannot open a file of physical rows (v5.19's no_physical)
    filter   <R4 | R20 | P4 | P20>_s<stream seed>_k<split id>, mode0      one stream under every emulator (filters.record), <job>.npz.  Every job first
                                              compares every file of the freeze record with its digest and keeps the record's own
    report   report                           report.md (read this one), report.json: every record checked, scored, read (scores.py); stops without a
                                              verdict if a condition has no number
manifest: the constants of the specification (precheck), then FOLDER/manifest.json (seeds, design, sha256 of code and data, versions of Python and the
libraries, jobs), or the check that the one there is the same (a resumed launch).  Every job compares its own with it and carries its key.
--study: the specification's seeds, the folder figs/recall/s20 and committed files only (COMMITTED equal to HEAD; Finder's .DS_Store files do not
count), checked at the launch and at every job.
Without it a DEVELOPMENT run: training seeds 9400-9499, stream seeds 9500-9599, split ids 900-999, any folder outside figs/recall/s20.  BLIND BY
CONSTRUCTION: its networks learn A's own curve + noise, not the simulator's responses, and its streams have artificial responses (networks.py,
streams.py), so no development folder can hold a score of a refit on the plant's rows, nor how far a refit of the simulator lies from A."""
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

from tools.recall_emulator import data as DA
from tools.recall_emulator import learners as L
from tools.recall_emulator.run_v519 import no_physical, read_json, sha256, write_bytes, write_json
from tools.recall_explore import common as M
from tools.recall_explore import core as C
from tools.recall_grid import exact as E

from . import filters as F
from . import networks as N
from . import report as P
from . import scores as SC
from . import streams as S
from .networks import fail

ROOT = Path(__file__).resolve().parents[2]
STUDY, VERSION, SPEC = "v520", "v5.20 ordinary refits", "docs/notes/v520_spec.md"
DIR, LAUNCHER = "figs/recall/s20", "figs/recall/logs/s20_v520_run.sh"
PACKAGES = ("recall_refit", "recall_emulator", "recall_grid", "recall_const", "recall_explore")
COMMITTED = ("calib", *(f"tools/{p}" for p in PACKAGES), LAUNCHER, SPEC, *C.DATA)
CODE = (*(f"tools/recall_refit/{f}.py" for f in ("networks", "streams", "filters", "scores", "report", "run_v520")),
        *(f"tools/recall_emulator/{f}.py" for f in ("learners", "data", "choice", "frozen", "report", "variance", "run_v519")),
        *(f"tools/recall_grid/{f}.py" for f in ("arms", "exact", "particles")), *(f"tools/recall_const/{f}.py" for f in ("arms", "grid", "stress")),
        *(f"tools/recall_explore/{f}.py" for f in ("core", "common", "disperse")),
        *(f"tools/{p}/__init__.py" for p in PACKAGES))
BUNDLE = "nn_std.bundle.joblib"
BUNDLE_SHA = "d66ba37b83c0"                              # how consultation 42 names the file in use
LIBRARIES = dict(numpy="numpy", scipy="scipy", sklearn="scikit-learn", torch="torch", pandas="pandas", joblib="joblib")
PARTS = ("fit", "freeze", "filter", "report")
SPLITS, SPLIT_FROM = 10, 800
SEEDS = dict(refits=tuple(range(52000, 52020)), nine=tuple(range(52020, 52025)), streams=(3610, 3611, 3612))
DEV = dict(refits=range(9400, 9500), nine=range(9400, 9500), streams=range(9500, 9600))
DEV_SPLIT_FROM = 900


def split_ids(first: int, streams: Sequence[int], per: int) -> list:
    """Split ids per stream seed: first + 10 i + j, so j = the calibration block of v5.7 (split id mod 10)."""
    return [[first + SPLITS * i + j for j in range(per)] for i in range(len(streams))]


# ------------------------------------------------------------------------------------------------------------ jobs
def jobs(part: str, seeds: dict) -> list:
    if part not in PARTS:
        fail(f"{part}: not a part ({', '.join(PARTS)})")
    if part == "fit":
        return [f"net_{s}" for s in (*seeds["refits"], *seeds["nine"])]
    if part != "filter":
        return [part]
    return [f"{p}_s{s}_k{k}" for p in ("P4", "R4", "P20", "R20") for s, ids in zip(seeds["streams"], seeds["splits"]) for k in ids] + [S.MODE0]


def part_of(name: str, seeds: dict) -> str:
    for p in PARTS:
        if name in jobs(p, seeds):
            return p
    fail(f"{name}: not a job of this launch")


def stream_of(name: str, seeds: dict) -> tuple:
    """(part, stream seed, split id) of a filter job; mode 0 has no split, and its seed changes nothing."""
    m = re.fullmatch(r"([A-Z]+\d+)_s(\d+)_k(\d+)", name)
    return (m[1], int(m[2]), int(m[3])) if m else (S.MODE0, int(seeds["streams"][0]), None)


def check_order(out, part: str, seeds: dict) -> None:
    before = PARTS[:PARTS.index(part)]
    miss = [n for p in before for n in jobs(p, seeds) if not (Path(out) / f"{n}.json").is_file()]
    if miss:
        fail(f"{part} comes after {', '.join(before)}: {len(miss)} jobs are not there yet ({' '.join(miss[:4])}" + " ..." * (len(miss) > 4) + ")")


# ------------------------------------------------------------------------------------------------------------ guards
def uncommitted(root=None) -> list:
    """What of COMMITTED is not as in HEAD (changed, staged, deleted, new), and paths HEAD does not hold (the launcher sits in a gitignored
    folder: git status alone would not name an unadded one).  Files called .DS_Store, and only they, are left out."""
    git = lambda *a: subprocess.run(["git", "-C", str(ROOT if root is None else root), *a], capture_output=True, text=True)
    st = git("status", "--porcelain", "--no-renames", "--untracked-files=all", "--", *COMMITTED)
    if st.returncode:
        return [f"git status failed: {st.stderr.strip()}"]
    lines = [v for v in st.stdout.splitlines() if v[3:].strip('"').split("/")[-1] != ".DS_Store"]
    return lines + [f"not in HEAD: {p}" for p in COMMITTED if not git("ls-tree", "HEAD", "--", p).stdout.strip()]


def check_launch(out, study: bool) -> None:
    """The kind of the launch and its folder (module text)."""
    if not study:
        if M.in_folder(out, str(ROOT / DIR)):
            fail(f"a development run may not write to {DIR} or inside it")
        return
    if os.path.realpath(out) != os.path.realpath(ROOT / DIR):
        fail(f"the study writes to {DIR} only")
    bad = uncommitted()
    if bad:
        fail(f"the study runs only from committed files ({', '.join(COMMITTED)} equal to HEAD): " + "; ".join(bad[:6]) + " ..." * (len(bad) > 6))


def check_seeds(seeds: dict, study: bool) -> dict:
    """The seeds of a launch as the manifest holds them: the specification's, or a development run's (module text)."""
    want = dict({k: list(v) for k, v in SEEDS.items()}, splits=split_ids(SPLIT_FROM, SEEDS["streams"], SPLITS))
    if study:
        if seeds and seeds != want:
            fail("the study has the specification's seeds")
        return want
    seeds = {k: [int(v) for v in seeds.get(k) or ()] for k in SEEDS} | {"splits": [[int(k) for k in v] for v in seeds.get("splits") or ()]}
    nets, ids = seeds["refits"] + seeds["nine"], [k for v in seeds["splits"] for k in v]
    for k in SEEDS:
        if not seeds[k] or any(s not in DEV[k] for s in seeds[k]):
            fail(f"a development run needs --{k} with seeds from {DEV[k][0]} to {DEV[k][-1]}")
    if len(set(nets)) != len(nets) or len(set(seeds["streams"])) != len(seeds["streams"]):
        fail("a seed twice")
    if len(seeds["splits"]) != len(seeds["streams"]) or seeds["splits"] != split_ids(DEV_SPLIT_FROM, seeds["streams"], len(seeds["splits"][0])) or \
            not 1 <= len(seeds["splits"][0]) <= SPLITS or max(ids) >= DEV_SPLIT_FROM + 100:
        fail(f"a development run needs --splits, 1 to {SPLITS} per stream seed (ids {DEV_SPLIT_FROM} + 10 i + j)")
    return seeds


# ------------------------------------------------------------------------------------------------------------ the specification
def spec_numbers() -> dict:
    """The constants as the specification prints them."""
    t = " ".join((ROOT / SPEC).read_text(encoding="utf-8").split())
    word = dict(Twenty=20, twenty=20, five=5, six=6, nine=9, ten=10, eight=8)
    num = lambda v: float(word.get(v, v.replace(",", "")))
    f = lambda p: [num(v) for v in re.search(p, t).groups()]
    try:
        return dict(
            refits=f(r"C: primary\. (\w+) networks of the recorded recipe \((\w+) inputs, (\d+)-(\d+)-(\d+), (\d+) epochs, best validation checkpoint, "
                     r"deterministic CPU\), training seeds (\d+)-(\d+), the original ([\d,]+) rows, the recorded validation split with random state (\d+)\."),
            nine=f(r"D: mean prediction of the (\w+) C networks; E: (\w+) networks on v5\.19's (\w+) features, seeds (\d+)-(\d+) \(their mean\)\."),
            filter=f(r"Moving model, ([\d,]+)-point grid, exact interval ends \(v5\.17\); q (0\.\d+), h (0\.\d+), eps (0\.\d+), W (0\.\d+), (\w+)-batch refresh"),
            noise=f(r"the adaptive variance max\((0\.\d+)\^2, min over theta of SSE / N\) recomputed for each emulator"),
            streams=f(r"R4, R20, P4 on v5\.7's deduplicated (\d+)-row geometry, and P20; stream seeds (\d+)-(\d+), (\w+) paired splits each, split ids (\d+)-(\d+)\."),
            mode0=f(r"Mode 0 uninterrupted, (\d+) batches of (\d+), once per emulator without correction\. Never seeds (\d+)-(\d+) or splits (\d+)-(\d+)\."),
            early=f(r"Readings \(all required; C against A; early = n <= (\d)\)"),
            one=f(r"all-batch RMSE ratio <= (0\.\d+); at (\d+) and at (\d+) min separately at most (0\.\d+) min worse\. Mode 0: ratio <= (1\.\d+)\. In addition "
                  r"at least (\d+) of the (\d+) networks each have a lower RMSE than A averaged over the (\w+) stream-rule combinations\."),
            two=f(r"coverage of the central (\d+) % interval at (\d+)-(\d+) min >= (0\.\d+), lost at most (0\.\d+) overall and (0\.\d+) at any level; interval "
                  r"score no worse\."),
            three=f(r"early first-visit MAE veto / flat <= (1\.\d+), the first segment left out\."),
            four=f(r"R4 and R20 separately: early revisit gain \(flat minus veto MAE\) >= (\d)/(\d) of A's when that is positive, else >= (\d)\."))
    except (AttributeError, ValueError):
        fail(f"{SPEC}: a constant was not found or is no number")


def precheck() -> None:
    """core.precheck (v5.8's settings, the veto's cut) and: the code's constants are the specification's."""
    C.precheck()
    K, l, s = C.context().S, SC.LIMITS, SEEDS
    ids = [k for v in split_ids(SPLIT_FROM, s["streams"], SPLITS) for k in v]
    want = dict(
        refits=[len(s["refits"]), 6, *L.HIDDEN, N.EPOCHS, s["refits"][0], s["refits"][-1], DA.N_TRAIN, N.SPLIT],
        nine=[len(s["refits"]), len(s["nine"]), L.features([[12.0, 60, 2, 3, 70]], [8.0]).shape[1], s["nine"][0], s["nine"][-1]],
        filter=[F.POINTS, K["q"], K["h"], K["eps"], K["wflat"], K["m"]], noise=[C.context().prob.sigma_floor],
        streams=[N.R.V55_SCREEN, s["streams"][0], s["streams"][-1], SPLITS, ids[0], ids[-1]], mode0=[60, 20, *(v[i] for v in S.NEVER.values() for i in (0, -1))],
        early=[SC.EARLY], one=[l["rmse"], *SC.LOW, l["low"], l["mode0"], SC.needed(len(s["refits"])), len(s["refits"]), len(S.STREAMS) * len(SC.LAWS)],
        two=[100 * (1 - 2 / SC.PENALTY), *SC.INSIDE, l["coverage"], l["lost"], l["lost_level"]], three=[l["first"]], four=[3 * l["gain"], 3, 0])
    got = spec_numbers()
    bad = [k for k in want if len(want[k]) != len(got[k]) or not np.allclose(want[k], got[k], rtol=0, atol=1e-12)]
    if bad or l["score"] != 0 or F.POINTS != E.POINTS[0] or ids != list(range(ids[0], ids[-1] + 1)) or any(
            v != tuple(range(v[0], v[-1] + 1)) for v in s.values()):
        fail(f"the constants are not those of {SPEC}: {', '.join(bad) or 'seeds, points or the interval score'}")


# ------------------------------------------------------------------------------------------------------------ manifest
def design() -> dict:
    """The constants a record or a reading depends on (more of them are in the code, whose digests stand beside)."""
    return json.loads(json.dumps(dict(
        network=dict(hidden=L.HIDDEN, epochs=N.EPOCHS, split=N.SPLIT, rows=DA.N_TRAIN), filter=dict(points=F.POINTS, W=C.W25, eps=C.EPS, refresh=C.M_WIN),
        streams={k: list(v) for k, v in S.GEOMETRY.items()}, corrected=S.CORRECTED, plan=S.PLAN, limits=SC.LIMITS, early=SC.EARLY, inside=SC.INSIDE)))


def versions() -> dict:
    return dict(python=platform.python_version(), **{k: metadata.version(v) for k, v in LIBRARIES.items()})


def basis(seeds: dict, study: bool) -> dict:
    """What a record depends on; key = its digest.  "calib/**/*.py": one digest over everything calib holds."""
    files = sorted((ROOT / "calib").rglob("*.py"))
    calib = hashlib.sha256("".join(f"{p.relative_to(ROOT)} {sha256(p)}\n" for p in files).encode()).hexdigest()
    b = dict(study=STUDY, development=not study, seeds=seeds, design=design(), versions=versions(),
             code={**{p: sha256(ROOT / p) for p in CODE}, "calib/**/*.py": calib}, data={p: sha256(ROOT / p) for p in C.DATA})
    if not b["data"][BUNDLE].startswith(BUNDLE_SHA):
        fail(f"{BUNDLE} is not the file in use ({BUNDLE_SHA}..)")
    return dict(b, key=hashlib.sha256(json.dumps(b, sort_keys=True).encode()).hexdigest(), spec=dict(file=SPEC, sha256=sha256(ROOT / SPEC)))


def changed(old: dict, now: dict) -> list:
    """The names of what a manifest holds and is not so now."""
    parts = [(a, k) for a in ("design", "versions", "code", "data") for k in sorted({*now[a], *old.get(a, {})})]
    return [k for k in ("study", "development", "seeds", "jobs", "spec") if k in now and old.get(k) != now[k]] + \
        [f"{a} {k}" for a, k in parts if now[a].get(k) != old.get(a, {}).get(k)]


def make_manifest(out, seeds: dict, study: bool) -> dict:
    """Writes the manifest, or checks that the one there is this launch's."""
    m = dict(basis(seeds, study), commit=C.git("rev-parse", "HEAD"), jobs=[n for p in PARTS for n in jobs(p, seeds)])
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
    now = basis(m["seeds"], study)
    diff = changed(m, now) or ["key"] * (m["key"] != now["key"])
    if diff:
        fail(f"{out}/manifest.json: changed since the launch: {', '.join(diff)}; records of two versions are not mixed")
    return m


def own_record(out, name: str, m: dict) -> dict:
    """The record of a finished job of this launch."""
    r = read_json(Path(out) / f"{name}.json")
    bad = [k for k, v in dict(name=name, manifest=m["key"], development=m["development"], version=VERSION).items() if r.get(k) != v]
    if bad:
        fail(f"{name}.json is not that job of this launch ({', '.join(bad)})")
    return r


# ------------------------------------------------------------------------------------------------------------ fit and freeze
def kind_of(seed: int, m: dict) -> str:
    return N.REFIT if seed in m["seeds"]["refits"] else N.NINE


def training_rows(m: dict) -> tuple:
    """(rows, standardised responses): the simulator's in the study, artificial ones in a development run; the transforms verified in both."""
    r, u = N.rows(m["seeds"]["refits"][0] if m["development"] else None)
    N.same_transforms(r)
    return r, u


def fit_job(name: str, out, m: dict) -> dict:
    if (Path(out) / "freeze.json").exists():
        fail("the networks are frozen: none is fitted again in this folder")
    no_physical()                                        # from here on this process cannot open a file of physical rows
    seed = int(name.split("_")[1])
    r, u = training_rows(m)
    net, rec = N.fit(kind_of(seed, m), seed, r, u)
    write_bytes(Path(out) / f"{name}.npz", net.content())
    emu, who = (N.Emulators({seed: net}), f"C {seed}") if net.kind == N.REFIT else (N.Emulators(nine=[net]), "E")
    return dict(kind=net.kind, seed=seed, training=rec, transforms="those of the file in use, bit for bit", sha256=hashlib.sha256(net.content()).hexdigest(),
                simulator=N.diagnostics(emu, r, u, [who])[who])


def freeze_job(out, m: dict) -> dict:
    late = [p.name for n in jobs("filter", m["seeds"]) for p in Path(out).glob(f"{n}.*") if p.suffix in (".json", ".npz")]
    if late:
        fail(f"a filter job has already left files in {out} ({' '.join(sorted(late)[:4])}): the networks have to be frozen before any of them meets a stream")
    nets = {}
    for n in jobs("fit", m["seeds"]):
        rec = own_record(out, n, m)
        nets[n] = dict(kind=rec["kind"], seed=rec["seed"], sha256=rec["sha256"], record=sha256(Path(out) / f"{n}.json"))
    no_physical()
    r, u = training_rows(m)
    emu = emulators(out, dict(networks=nets), m)         # stops unless every file is the one its job wrote
    return dict(networks=nets, files=m["data"], code=m["code"], spec=m["spec"], commit=m["commit"], versions=m["versions"], seeds=m["seeds"],
                simulator=N.diagnostics(emu, r, u, ["A", "D", "E"]))


def check_freeze(out, m: dict) -> tuple:
    """(the freeze record, its sha256), after every file it names has been compared with its digest."""
    rec = own_record(out, "freeze", m)
    bad = [k for k in ("code", "spec", "commit", "versions", "seeds") if rec.get(k) != m[k]] + ["files"] * (rec.get("files") != m["data"])
    bad += ["networks"] * (sorted(rec["networks"]) != sorted(jobs("fit", m["seeds"])))
    bad += [f"{k} {p}" for k, p in (("data", p) for p in rec["files"]) if sha256(ROOT / p) != rec["files"][p]]
    for n, v in rec["networks"].items():
        f = Path(out) / f"{n}.npz"
        bad += [n] * (not f.is_file() or sha256(f) != v["sha256"] or sha256(Path(out) / f"{n}.json") != v["record"]
                      or v["seed"] != int(n.split("_")[1]) or v["kind"] != kind_of(v["seed"], m))
    if bad:
        fail(f"not as frozen: {', '.join(bad[:6])}" + " ..." * (len(bad) > 6))
    return rec, sha256(Path(out) / "freeze.json")


def emulators(out, frozen: dict, m: dict, corrections=None) -> N.Emulators:
    nets = {s: N.load(Path(out) / f"net_{s}.npz", frozen["networks"][f"net_{s}"]["sha256"]) for s in (*m["seeds"]["refits"], *m["seeds"]["nine"])}
    return N.Emulators({s: nets[s] for s in m["seeds"]["refits"]}, [nets[s] for s in m["seeds"]["nine"]], corrections)


# ------------------------------------------------------------------------------------------------------------ filters
def filter_job(name: str, out, m: dict) -> dict:
    frozen, digest = check_freeze(out, m)
    st = S.make(*stream_of(name, m["seeds"]), real=not m["development"])
    probs, rec = S.corrections(st)
    emu = emulators(out, frozen, m, probs)
    a, seconds = F.record(st, emu, frozen)
    tmp = Path(out) / f"{name}.tmp{os.getpid()}.npz"
    np.savez(tmp, **a)
    os.replace(tmp, Path(out) / f"{name}.npz")
    return dict(part=st.part, seed=st.seed, split=st.split, real=st.real, names=emu.names, freeze=digest, arrays=sha256(Path(out) / f"{name}.npz"),
                corrections=rec, filter_seconds=seconds)


def names_of(part: str, m: dict) -> list:
    return ["A", *(f"B {v}" for v in S.VERSIONS if part in S.CORRECTED), *(f"C {s}" for s in m["seeds"]["refits"]), "D", "E"]


def load_run(name: str, out, m: dict, digest: str) -> tuple:
    """((part, seed, split), (names, arrays)) of a filter job, checked: this launch, this freeze record, the arrays it wrote, the design of its
    stream (rebuilt), laws that do not borrow are flat's, intervals in order and in the box."""
    rec, f, key = own_record(out, name, m), Path(out) / f"{name}.npz", stream_of(name, m["seeds"])
    want = dict(part=key[0], seed=key[1], split=key[2], real=not m["development"], names=names_of(key[0], m), freeze=digest)
    bad = [k for k, v in want.items() if rec.get(k) != v] + ["arrays"] * (not f.is_file() or sha256(f) != rec.get("arrays"))
    if bad:
        fail(f"{name} is not that run ({', '.join(bad)})")
    with np.load(f, allow_pickle=False) as z:
        a = {k: z[k] for k in z.files}
    q, shape = S.queries(S.make(*key, real=not m["development"])), (len(rec["names"]), len(F.FILTER_LAWS), len(a["n"]), len(F.STATS))
    bad = [k for k, v in q.items() if not np.array_equal(a[k], v)] + ["shape"] * (a["stat"].shape != shape or a["ev"].shape != (shape[0], shape[2]))
    if not bad:
        flat, borrow = a["stat"][:, 0], a["stat"][:, 1]
        lo, hi, pit = (a["stat"][..., F.STATS.index(k)] for k in ("lo", "hi", "pit"))
        bad += ["flat"] * (not np.array_equal(flat[:, ~a["fired"]], borrow[:, ~a["fired"]]) or not np.isneginf(a["ev"][:, ~a["fired"]]).all())
        bad += ["intervals"] * (not (np.isfinite(a["stat"]).all() and (lo <= hi).all() and lo.min() > 1 - 1e-6 and hi.max() < 30 + 1e-6))
        bad += ["pit"] * (not ((pit >= 0) & (pit <= 1 + 1e-12)).all()) + ["evidence"] * (not np.isfinite(a["ev"][:, a["fired"]]).all())
    if bad:
        fail(f"{name}.npz does not hold what this run writes ({', '.join(bad)})")
    return key, (rec["names"], a)


# ------------------------------------------------------------------------------------------------------------ report
def results(T: dict, seeds: Sequence[int]) -> dict:
    """Every number of the report.  T: the tables of all runs, "all" and "no30" (scores.table); seeds: C's training seeds."""
    whats = sorted({k[3] for k in T["all"]})
    arm = lambda a: seeds if a == "C" else a
    values = {scope: {a: {p: {law: {w: SC.value(t, arm(a), p, law, w) for w in whats} for law in SC.LAWS} for p in (*S.STREAMS, S.MODE0)} for a in P.ARMS}
              for scope, t in T.items()}
    return dict(main=SC.readings(T["all"], seeds), spread=SC.spread(T["all"], seeds), better=SC.better(T["all"], seeds), no30=SC.readings(T["no30"], seeds),
                no30_spread=SC.spread(T["no30"], seeds), values=values)


def numbers(main: dict) -> None:
    """Stops if a condition is missing or twice there, or has no value or no limit: a defect is no verdict."""
    n = {k: len({(c["setting"], c["what"]) for c in main["conditions"] if c["reading"] == k}) for k in SC.ASKED}
    if n != SC.ASKED or len(main["conditions"]) != sum(SC.ASKED.values()):
        fail(f"not the conditions of the specification, so no verdict: {n}")
    bad = [f"{c['setting']}, {c['what']}" for c in main["conditions"] if not (math.isfinite(c["value"]) and math.isfinite(c["limit"]))]
    if bad:
        fail(f"no number, so no verdict: {'; '.join(bad[:4])}" + " ..." * (len(bad) > 4))


def report_job(out, m: dict) -> dict:
    frozen, digest = check_freeze(out, m)
    runs = dict(load_run(n, out, m, digest) for n in jobs("filter", m["seeds"]))
    r = results({"all": SC.table(runs), "no30": SC.table(runs, without=(30,))}, m["seeds"]["refits"])
    numbers(r["main"])
    fits = {n: own_record(out, n, m) for n in jobs("fit", m["seeds"])}
    r["simulator"] = [("A, the file in use", frozen["simulator"]["A"], None), *((f"{'C' if v['kind'] == N.REFIT else 'one of E'} {v['seed']}", v["simulator"],
                       v["training"]) for v in fits.values()), ("D", frozen["simulator"]["D"], None), ("E", frozen["simulator"]["E"], None)]
    text = P.report(r, m, dict(sha256=digest[:12], networks=len(frozen["networks"])))
    clean = lambda x: {str(k): clean(v) for k, v in x.items()} if isinstance(x, dict) else [clean(v) for v in x] if isinstance(x, (list, tuple)) else \
        None if isinstance(x, float) and not math.isfinite(x) else x
    write_bytes(Path(out) / "report.md", text.encode())
    return dict(clean(r), passed=r["main"]["passed"], freeze=digest, text=hashlib.sha256(text.encode()).hexdigest())


def job(name: str, out, study: bool) -> dict:
    import torch
    torch.set_num_threads(1)
    t0, m = time.perf_counter(), read_manifest(out, study)
    part = part_of(name, m["seeds"])
    check_order(out, part, m["seeds"])
    rec = dict(fit=lambda: fit_job(name, out, m), freeze=lambda: freeze_job(out, m), filter=lambda: filter_job(name, out, m), report=lambda: report_job(out, m))[part]()
    rec.update(version=VERSION, name=name, manifest=m["key"], development=m["development"], seconds=time.perf_counter() - t0)
    write_json(Path(out) / f"{name}.json", rec)          # last: a job whose JSON exists has ended
    return rec


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("manifest")
    p.add_argument("--out", required=True)
    p.add_argument("--study", action="store_true")
    for k in SEEDS:
        p.add_argument(f"--{k}", type=int, nargs="+", default=None)
    p.add_argument("--splits", type=int, default=None)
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
        given = {k: getattr(a, k) for k in SEEDS if getattr(a, k)}
        if a.study and (given or a.splits):
            fail("--study takes no seeds")
        seeds = check_seeds({} if a.study else dict(given, splits=split_ids(DEV_SPLIT_FROM, given.get("streams", []), a.splits or 0)), a.study)
        precheck()
        m = make_manifest(a.out, seeds, a.study)
        print(f"{a.out}/manifest.json: {len(m['jobs'])} jobs, key {m['key'][:12]}")
    else:
        check_launch(a.out, a.study)
        rec = job(a.name, a.out, a.study)
        print(f"{VERSION}: {a.name}, {rec['seconds']:.1f} s")                    # never a result
    return 0


if __name__ == "__main__":
    sys.exit(main())
