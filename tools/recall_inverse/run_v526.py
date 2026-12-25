"""The runner of v5.26, a network that returns theta directly (docs/notes/v526_spec.md, its amendment wins; exploratory, descriptive).  Run from the repository root:

    python -m tools.recall_inverse.run_v526 manifest --out FOLDER (--study | --streams N --particles N [--epochs N])      FOLDER/manifest.json, or the check that the one there is the same
    python -m tools.recall_inverse.run_v526 jobs PART --out FOLDER                                                         the jobs of a part, one name per line
    python -m tools.recall_inverse.run_v526 run NAME --out FOLDER [--study]                                                one job: FOLDER/NAME.json, written last
    python -m tools.recall_inverse.run_v526 precheck                                                                       the constants of the code are those of the specification

THE PARTS, in this order; a job refuses to start while a job of an earlier part is missing:
    crossfit  fold_0 .. fold_4      cross.fold: simulator rows alone
    train     train_1 .. train_5    the twenty networks of a training draw, one file each: simulator rows alone.  A process of these two parts cannot open the plant's file once it has begun
    freeze    freeze                every network by the digest of its file, and the out-of-fold tables: before any network meets a stream
    streams   stream_PAPER, ..      all arms on one stream (laws.Arms), scored in no record: estimates, interval ends, log scores
    report    report                report.json, then tables.md (read this one)
--study: PAPER with particle seeds 0-2 and R4's three streams with the plant's responses, folder figs/recall/s26, committed files only (COMMITTED equal to HEAD), no setting; checked at the launch
and at every job.  Otherwise a DEVELOPMENT launch in any folder outside figs/recall: artificial responses, --streams 1-3 R4 streams, --particles 1-3, --epochs for shorter trainings.
THE MANIFEST: what was given, the plan, the constants, the digests of every repository module a job imports (CODE, all of calib), of the launcher, the specification and the data, the versions of
Python and the libraries, the jobs; beside them the commit.  Every job makes it again and compares, and stops at its end if it has imported a repository module that is not in it."""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import sys
import time
from pathlib import Path
from types import SimpleNamespace
from typing import Dict, List, Optional

import numpy as np

from tools.recall_emulator.run_v519 import no_physical, read_json, sha256, write_bytes, write_json
from tools.recall_explore import common, core
from tools.recall_nine import networks as N9
from tools.recall_nine import runner as R
from tools.recall_refit import networks as RN

from . import cross as CR
from . import laws as LW
from . import networks as NW
from . import report as RE
from . import scores as X
from . import streams as S
from .networks import KINDS, NAIVE, fail, name_of, seeds

ROOT = Path(__file__).resolve().parents[2]
STUDY, VERSION, SPEC, DIR = "v526", "v5.26 theta predicted directly", "docs/notes/v526_spec.md", "figs/recall/s26"
LAUNCHER, FOLDER, EARLIER = "figs/recall/logs/s26_v526_run.sh", "figs/recall", "figs/recall/s22/stage1"
PARTS, TEXT = ("crossfit", "train", "freeze", "streams", "report"), "tables.md"
OWN = tuple(f"tools/recall_inverse/{f}.py" for f in ("__init__", "networks", "streams", "laws", "scores", "cross", "report", "run_v526"))
FILTER = tuple(f"tools/recall_compare/{f}.py" for f in ("__init__", "emulators", "particles"))          # v5.22's filter and nothing else of its package
CODE = (*OWN, *FILTER, "tools/compare_brpc_plantsim.py", *R.CODE)
COMMITTED = ("calib", "tools/recall_inverse", *FILTER, "tools/compare_brpc_plantsim.py", *(f"tools/{p}" for p in R.MODULES), LAUNCHER, SPEC, *core.DATA)
SETTINGS = dict(streams=dict(type=int), particles=dict(type=int), epochs=dict(type=int))


# ------------------------------------------------------------------------------------------------------------ the launch
def plan(given: dict, real: bool) -> dict:
    """The streams, particle seeds and training budget of a launch (module text)."""
    if real:
        if given:
            fail("the study takes no settings")
        return dict(units=[list(u) for u in S.units(True)], particles=S.PARTICLES, epochs=RN.EPOCHS)
    n, p, e = given.get("streams"), given.get("particles"), given.get("epochs", RN.EPOCHS)
    if n not in (1, 2, 3) or p not in (1, 2, 3) or not 1 <= e <= RN.EPOCHS:
        fail(f"a development launch needs --streams 1-3 and --particles 1-3, and takes --epochs 1-{RN.EPOCHS}")
    return dict(units=[list(u) for u in S.units(False, n)], particles=p, epochs=e)


def units(p: dict) -> List[S.Unit]:
    return [S.Unit(*u) for u in p["units"]]


def jobs(part: str, p: dict) -> List[str]:
    return dict(crossfit=[f"fold_{k}" for k in range(NW.FOLDS)], train=[f"train_{d}" for d in range(1, len(NW.FIRST) + 1)], streams=[f"stream_{u.name}" for u in units(p)]).get(part, [part])


def check_launch(out, real: bool) -> None:
    """The kind of the launch and its folder (module text)."""
    if not real:
        if common.in_folder(out, str(ROOT / FOLDER)):
            fail(f"a development run may not write to {FOLDER} or inside it")
        return
    if os.path.realpath(out) != os.path.realpath(ROOT / DIR):
        fail(f"the study writes to {DIR} only")
    bad = R.uncommitted(ROOT, COMMITTED)
    if bad:
        fail("the study runs only from committed files: " + "; ".join(bad[:6]) + " ..." * (len(bad) > 6))


# ------------------------------------------------------------------------------------------------------------ the specification
def design() -> dict:
    return dict(first=NW.FIRST, cross=[NW.FOLDS, NW.FOLD_SEED, NW.CROSS, CR.SIZES, CR.PARTITIONS], noise=NW.NOISE, rho=NW.RHO, fixed=NW.FIXED, shares=NW.PI.tolist(), filter=[LW.PF.M, LW.PF.SHARE, LW.NUMBER],
                floor=LW.FLOOR, ends=LW.ENDS, models=LW.MODELS, rule=X.RULE, limit=X.LIMIT, honest=X.HONEST, uniform=X.UNIFORM, judged=X.JUDGED, middle=X.MIDDLE)


def precheck() -> None:
    """core.precheck (the settings of our filter) and: the code's constants are the specification's."""
    core.precheck()
    c, study, never, dev = core.context(), S.STUDY, S.NEVER, S.DEVELOPMENT
    step = round(float(c.S["q"]) * float(c.prob.hi[0] - c.prob.lo[0]) / 3.0 * c.prob.err_scale, 4)
    r4 = [u for u in study if u[0] == S.R4]
    inv0, inv10, rho = NW.INV0, NW.INV10, NW.RHO
    me = SimpleNamespace(SPEC=str(ROOT / SPEC))
    want = dict(
        draws=[NW.FIRST[0], NW.FIRST[-1] + NW.MEMBERS - 1], noise=[NW.NOISE[inv10], NW.FIXED], rho=[rho[inv10], rho[inv0], NW.temper(rho[inv0], 4), NW.temper(rho[inv0], 20)],
        cross=[NW.FOLDS, NW.FOLD_SEED, NW.MEMBERS, NW.CROSS, NW.CROSS + NW.FOLDS * NW.MEMBERS - 1], points=[LW.F.POINTS], filter=[LW.PF.M, LW.PF.SHARE, step, c.S["h"]], floor=[LW.FLOOR],
        law=[c.prob.sigma_floor], streams=[u[2] for u in r4] + [r4[0][1], r4[-1][1]], small=[0, S.PARTICLES - 1, *(u[2] for u in r4), len(NW.FIRST)],
        never=[never["seeds"][0], never["seeds"][-1], never["splits"][0], never["splits"][-1]], development=[dev["seeds"][0], dev["seeds"][-1], dev["splits"][0]], limits=[X.RULE["clear"], X.RULE["level"]],
        grid=[X.LIMIT], miss=[X.LIMIT], log=[1 - X.UNIFORM, X.UNIFORM, -round(math.log(X.UNIFORM / (NW.HIGH - NW.LOW)), 2)], honest=list(X.HONEST), judged=list(X.JUDGED), interval=[100 * (LW.ENDS[1] - LW.ENDS[0]), *LW.ENDS])
    got = R.numbers_in(me, dict(
        draws=r"Five training draws, seeds (\d+)-(\d+) in consecutive fives", noise=r"y \+ (0\.\d+) e, e standard normal, new for every row in every minibatch \(validation: (\w+) fixed draws\)",
        rho=r"rho = (\d) for INV10 and (0\.\d+) for INV0 \(T_4 = (\d\.\d+), T_20 = (\d\.\d+)\)", cross=r"\((\w+) folds of data\.folds, seed (\d+); (\w+) networks per fold and model, seeds (\d+)-(\d+);",
        points=r"on recall_grid's ([\d,]+) points", filter=r"\(tools\.recall_compare\.particles: ([\d,]+) particles, redraw share (0\.\d+), q (0\.\d+) min per batch, h (0\.\d+),",
        floor=r"FWD with the noise fixed at (0\.\d+) \(FWD10, alone and free\)", law=r"s_t\^2 = max\((0\.\d+)\^2, smallest SSE_t / N\)", streams=r"splits (\d+), (\d+), (\d+) of stream seeds (\d+)-(\d+)",
        small=r"PAPER \(headline\) with particle seeds (\d)-(\d), and R4 \(splits (\d+), (\d+), (\d+)\) as a robustness table; (\w+) training draws", never=r"Never seeds (\d+)-(\d+) or splits (\d+)-(\d+)\.",
        development=r"development stream seeds (\d+)-(\d+), split ids from (\d+)\)", limits=r"\|mean D\| >= (0\.\d+) min and at least four of five draws of one sign = clear; \|mean D\| <= (0\.\d+) min = level; else unclear",
        grid=r"v5\.22's limit of (0\.\d+) min on the mean RMSE", miss=r"misses the grid by more than (0\.\d+) min in a training draw", log=r"at the truth of (0\.\d+) x the law \+ (0\.\d+) x the uniform law \(no batch below -(\d\.\d+);", honest=r"honest between (0\.\d+) and (0\.\d+) without",
        judged=r"\*\*Coverage\*\* is judged at (\d+)-(\d+) min, without the first batch after a change", interval=r"the central (\d+) % interval \(laws on the grid: recall_grid\.exact\.ends at (0\.\d+) and (0\.\d+);"))
    R.compare(me, want, got)
    if (X.RULE["draws"], X.RULE["of"], len(NW.FIRST)) != (4, 5, 5):
        fail(f"the constants are not those of {SPEC}: four of five draws")


# ------------------------------------------------------------------------------------------------------------ manifest
def basis(given: dict, real: bool) -> dict:
    """What a record depends on; key = its digest."""
    code = {**{p: sha256(ROOT / p) for p in (*CODE, LAUNCHER)}, "calib/**/*.py": R.code()["calib/**/*.py"]}
    b = json.loads(json.dumps(dict(study=STUDY, development=not real, given=given, seeds=plan(given, real), source={}, design=design(), versions=R.versions(), code=code, data=R.data(),
                                   specs={SPEC: sha256(ROOT / SPEC)})))
    return dict(b, key=hashlib.sha256(json.dumps(b, sort_keys=True).encode()).hexdigest())


def make_manifest(out, given: dict, real: bool) -> dict:
    """Writes the manifest, or checks that the one there is this launch's.  A folder that holds results without a manifest is refused: nobody could say with what code they were made."""
    left = sorted(p.name for p in Path(out).glob("*") if p.suffix in (".json", ".npz", ".txt", ".md"))
    if left and "manifest.json" not in left:
        fail(f"{out} holds results of an earlier launch ({', '.join(left[:3])}{' ...' * (len(left) > 3)}) and no manifest.json: they are not continued under a new one. Bring its manifest.json back, or move the "
             "folder away")
    m = basis(given, real)
    m.update(commit=core.git("rev-parse", "HEAD"), jobs=[n for p in PARTS for n in jobs(p, m["seeds"])])
    f = Path(out) / "manifest.json"
    if not f.is_file():
        write_json(f, m)
        return m
    old = read_json(f)
    diff = R.changed(old, m)
    if diff:
        fail(f"{f} is the manifest of other runs (different: {', '.join(diff)}); records of two versions are not mixed{R.advice(diff)}")
    return old


def read_manifest(out, real: bool) -> dict:
    """The folder's manifest, checked against this code and this kind of launch."""
    m = read_json(Path(out) / "manifest.json")
    if m.get("study") != STUDY or m.get("development") is not (not real):
        fail(f"{out}/manifest.json is that of a {'development' if m.get('development') else 'study'} folder of {m.get('study')}")
    now = basis(m["given"], real)
    diff = R.changed(m, now) or ["key"] * (m["key"] != now["key"])
    if diff:
        fail(f"{out}/manifest.json: changed since the launch: {', '.join(diff)}; records of two versions are not mixed{R.advice(diff)}")
    return m


# ------------------------------------------------------------------------------------------------------------ the records
def clean(x):
    """For JSON: keys are words, numbers that are none become null."""
    if isinstance(x, dict):
        return {(" ".join(map(str, k)) if isinstance(k, tuple) else str(k)): clean(v) for k, v in x.items()}
    if isinstance(x, (list, tuple, np.ndarray)):
        return [clean(v) for v in x]
    x = x.item() if isinstance(x, np.generic) else x
    return None if isinstance(x, float) and not math.isfinite(x) else x


def own_record(out, name: str, m: dict) -> dict:
    """The record of a finished job of this launch."""
    r = read_json(Path(out) / f"{name}.json")
    bad = [k for k, v in dict(name=name, manifest=m["key"], development=m["development"], version=VERSION).items() if r.get(k) != v]
    if bad:
        fail(f"{name}.json is not that job of this launch ({', '.join(bad)})")
    return r


def training_rows() -> tuple:
    """(the 1,600 simulator rows, their standardised responses); stops unless their transforms are the file's."""
    r, u = RN.rows()
    RN.same_transforms(r)
    return r, u


def fold_job(name: str, out, m: dict) -> dict:
    return clean(CR.fold(int(name.split("_")[1]), *training_rows(), m["seeds"]["epochs"]))


def train_job(name: str, out, m: dict) -> dict:
    d, nets, (r, u) = int(name.split("_")[1]), {}, training_rows()
    for kind in KINDS:
        for s in seeds(NW.FIRST[d - 1]):
            t0, (net, rec) = time.perf_counter(), NW.fit(kind, s, r, u, m["seeds"]["epochs"])
            content = net.content()
            write_bytes(Path(out) / f"{name_of(kind, s)}.npz", content)
            nets[name_of(kind, s)] = dict(kind=kind, draw=d, seed=s, sha256=hashlib.sha256(content).hexdigest(), training=clean(rec), seconds=time.perf_counter() - t0)
    return dict(draw=d, rows=len(u), networks=nets)


def loaded(out, networks: dict) -> NW.Models:
    """The networks of a freeze record, every file by its digest."""
    return NW.Models({k: N9.load(Path(out) / f"{k}.npz", v["sha256"]) for k, v in networks.items()})


def freeze_job(name: str, out, m: dict) -> dict:
    """Every network by the digest of its file, and the out-of-fold tables."""
    nets = {k: v for j in jobs("train", m["seeds"]) for k, v in own_record(out, j, m)["networks"].items()}
    loaded(out, nets)                                    # all there, with these digests, in whole draws
    return dict(networks={k: {f: v[f] for f in ("kind", "draw", "seed", "sha256")} for k, v in nets.items()}, crossfit=clean(CR.table([own_record(out, j, m) for j in jobs("crossfit", m["seeds"])])))


def about(s) -> dict:
    """The stream: what its record holds of it, for the scores alone."""
    return clean(dict(unit=list(s.unit), digest=s.digest, segments=s.truth.segments, level=s.truth.level, truth=s.truth.theta, repetitions=s.seen.repetitions))


def measured(s, models: NW.Models, freeze: Optional[dict] = None, only=None) -> dict:
    """All arms on the stream s of streams.make.  The arms get s.seen; the truth meets their laws here, afterwards."""
    a = LW.Arms(s.seen, models, freeze)
    got, zero, unit, arms = a.run(only), a.sh.prob.err_zero, a.sh.prob.err_scale, {}
    for m, d in got.alone:
        arms.setdefault(m, {})[d] = {"alone": X.describe(a.g, got.alone[m, d], s.truth.theta, zero, unit), "free grid": X.describe(a.g, got.grid[m, d], s.truth.theta, zero, unit),
                                     "free": {p: dict(zip(("mean", "low", "high"), v.T)) for p, v in got.particles[m, d].items()}}
    return clean(dict(arms=arms, naive=got.naive, s2=got.s2, agree=got.agree))


def stream_job(name: str, out, m: dict) -> dict:
    (u,) = [u for u in units(m["seeds"]) if f"stream_{u.name}" == name]
    s, freeze = S.make(u, not m["development"], m["seeds"]["particles"]), own_record(out, "freeze", m)
    rows = S.check(s, training_rows()[0])
    return dict(about(s), strangers=rows, freeze=sha256(Path(out) / "freeze.json"), **measured(s, loaded(out, freeze["networks"]), freeze))


def gathered(out, m: dict) -> Dict[str, SimpleNamespace]:
    """{PAPER, R4: book and uncertainty {(model, how): {draw: {run: ..}}}, their trajectories and what else the report shows}; every record is checked against its stream, made again."""
    digest, types = sha256(Path(out) / "freeze.json"), {}
    for u in units(m["seeds"]):
        r, s = own_record(out, f"stream_{u.name}", m), S.make(u, not m["development"], m["seeds"]["particles"])
        bad = [k for k, v in dict(about(s), freeze=digest).items() if r.get(k) != v]
        if bad or set(r["arms"]) != set(LW.MODELS):
            fail(f"stream_{u.name} is not on its stream or not of these networks ({', '.join(bad) or 'arms'})")
        t = types.setdefault(u.part, SimpleNamespace(units=[], book={}, uncertainty={}, trajectories={}, agree={}, s2={}, truth={}, digest={}, seconds=0.0))
        t.units, t.seconds, once = [*t.units, u.name], t.seconds + r["seconds"], X.ONE if u.part == S.PAPER else u.name

        def put(arm: tuple, d: int, run: str, v: dict) -> None:
            for into, value in ((t.book, X.score(v["mean"], s.truth)), (t.trajectories, v["mean"]), *([(t.uncertainty, X.uncertainty(v, s.truth))] if "low" in v else [])):
                into.setdefault(arm, {}).setdefault(d, {})[run] = value
        for model, draws in r["arms"].items():
            for d, v in draws.items():
                for how in ("alone", "free grid"):
                    put((model, how), int(d), once, v[how])
                for p, w in v["free"].items():
                    run = f"p{p}" if u.part == S.PAPER else u.name
                    put((model, "free"), int(d), run, w)
                    t.truth[run], t.digest[run] = s.truth, s.digest
        for d, v in r["naive"].items():
            put((NAIVE, "alone"), int(d), once, dict(mean=v))
        for k, v in r["agree"].items():
            t.agree.setdefault(k.split()[0], []).extend(v)
        for d, v in r["s2"].items():
            t.s2.setdefault("A" if d == "0" else NW.FWD, []).extend(v)
    return types


def earlier(folder, types: Dict[str, SimpleNamespace]) -> dict:
    """v5.22's records of stage 1 on the streams of this study, where they exist: "same": the runs whose free with A is ours number for number (stops if one is not); "rows" {part: {the paper's method
    and configuration: {run: scores}}}, all with emulator A; "files" {name: sha256}."""
    out = dict(same=[], rows={}, files={})
    names = {S.PAPER: {f"PAPER_p{p}": f"p{p}" for p in range(10)}, S.R4: {n: n for n in (types[S.R4].units if S.R4 in types else [])}}
    for part, runs in names.items():
        for name, run in runs.items():
            for f in sorted([*Path(folder).glob(f"ours_{name}.json"), *(v for k in ("ends", "settings", "cells") for v in Path(folder).glob(f"{k}_*_{name}_A.json"))]):
                r, t = read_json(f), types[part]
                k = run if run in t.truth else next(iter(t.truth))                         # PAPER is one stream whatever the particle seed
                if not str(r.get("version")).startswith("v5.22 ") or r.get("development") is not False or r.get("real") is not True or r.get("digest") != t.digest[k] or r.get("truth") != t.truth[k].theta.tolist():
                    fail(f"{f} is no record of v5.22's stage 1 on {name}")
                out["files"][f.name] = sha256(f)
                if f.name.startswith("ours_"):
                    if run in t.truth:
                        if r["free"]["A"]["free"] != t.trajectories["A", "free"][0][run]:
                            fail(f"free with A on {name} is not v5.22's")
                        out["same"].append(name)
                    continue
                for q in r["runs"]:
                    if q["emulator"] == "A":
                        out["rows"].setdefault(part, {}).setdefault(f"{q['method']} {q['cell']}", {})[run] = X.score(q["theta"], t.truth[k])
    return out


def report_job(name: str, out, m: dict) -> dict:
    types, frozen = gathered(out, m), own_record(out, "freeze", m)
    old = None if m["development"] else earlier(ROOT / EARLIER, types)
    res = {}
    for part, t in types.items():
        miss = X.missed(t.book)
        book = X.filled(t.book, miss)
        res[part] = dict(readings={k: X.readings(t.book, k, miss) for k in ("rmse", "rmse 10-25")}, missed=miss, reference={a: X.reference(t.book, t.trajectories, a) for a in LW.MODELS},
                         values={X.label(a): {k: X.average(book, a, k) for k in X.RMSE} for a in book}, uncertainty={X.label(a): {s: {w: X.pooled(v, s, w) for w in ("cover", "width", "log", "median")} for s in X.SUBSETS}
                                                                                                             for a, v in t.uncertainty.items()})
    trained = [own_record(out, j, m) for j in jobs("train", m["seeds"])]
    times = {"cross-fit": sum(own_record(out, j, m)["seconds"] for j in jobs("crossfit", m["seeds"])), "training": sum(r["seconds"] for r in trained), **{p: t.seconds for p, t in types.items()}}
    info = {"commit": m["commit"], "manifest": m["key"], "specification": f"sha256 {m['specs'][SPEC]}", "freeze record": f"sha256 {sha256(Path(out) / 'freeze.json')}, {len(frozen['networks'])} networks",
            "code": f"{len(m['code'])} digests in manifest.json, all together {hashlib.sha256(json.dumps(m['code'], sort_keys=True).encode()).hexdigest()}",
            "streams": "; ".join(f"{p}: {', '.join(t.units)}, runs {', '.join(t.truth)}" for p, t in types.items()), "epochs at most": m["seeds"]["epochs"],
            "v5.22's records": "not looked for in a development run" if old is None else f"{len(old['files'])} files of {EARLIER}; free with A is the same number for number on: {', '.join(old['same']) or 'none yet'}"}
    text = RE.report(res, types, frozen["crossfit"], old, info, times, m["development"])
    return dict(clean(dict(results=res, earlier=old, times=times)), text=hashlib.sha256(text.encode()).hexdigest(), markdown=text)


JOBS = dict(crossfit=fold_job, train=train_job, freeze=freeze_job, streams=stream_job, report=report_job)


# ------------------------------------------------------------------------------------------------------------ the command line
def unlisted() -> List[str]:
    """Repository modules this process has imported and the manifest does not hold."""
    return [p for p in R.unlisted() if p not in CODE]


def job(name: str, out, real: bool) -> dict:
    import torch
    torch.set_num_threads(1)
    t0, m = time.perf_counter(), read_manifest(out, real)
    part = next((p for p in PARTS if name in jobs(p, m["seeds"])), None) or fail(f"{name}: not a job of this launch")
    miss = [n for p in PARTS[:PARTS.index(part)] for n in jobs(p, m["seeds"]) if not (Path(out) / f"{n}.json").is_file()]
    if miss:
        fail(f"{part} comes after {', '.join(PARTS[:PARTS.index(part)])}: {len(miss)} jobs are not there yet ({' '.join(miss[:4])}" + " ..." * (len(miss) > 4) + ")")
    if part in ("crossfit", "train"):
        no_physical()                                    # from here on this process cannot open the plant's file
    if part == "report":                                 # an earlier text does not outlive the start of a new one
        for f in (TEXT, f"{name}.json"):
            (Path(out) / f).unlink(missing_ok=True)
    rec = JOBS[part](name, out, m)
    text, more = rec.pop("markdown", None), unlisted()
    if more:
        fail(f"imported, but not in the manifest: {', '.join(more)}")
    rec.update(version=VERSION, name=name, manifest=m["key"], development=m["development"], seconds=time.perf_counter() - t0)
    write_json(Path(out) / f"{name}.json", rec)          # last: a job whose JSON exists has ended
    if text is not None:
        write_bytes(Path(out) / TEXT, text.encode())     # ... but for the text: it never stands without the record
    return rec


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("manifest")
    p.add_argument("--out", required=True)
    p.add_argument("--study", action="store_true")
    for k, v in SETTINGS.items():
        p.add_argument(f"--{k}", default=None, **v)
    p = sub.add_parser("jobs")
    p.add_argument("part", choices=PARTS)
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
        precheck()
        m = make_manifest(a.out, {k: getattr(a, k) for k in SETTINGS if getattr(a, k) is not None}, a.study)
        print(f"{a.out}/manifest.json: {len(m['jobs'])} jobs, key {m['key'][:12]}")
    else:
        check_launch(a.out, a.study)
        rec = job(a.name, a.out, a.study)
        print(f"{VERSION}: {a.name}, {rec['seconds']:.1f} s")                    # never a result
    return 0


if __name__ == "__main__":
    sys.exit(main())
