"""The runner of v5.22, the paper's methods and ours with two emulators (docs/notes/v522_spec.md, binding; descriptive).  Run from the repository root:

    python -m tools.recall_compare.run_v522 manifest --out FOLDER --stage N (--study | the settings of a development launch)      FOLDER/manifest.json, or the check that it is the same
    python -m tools.recall_compare.run_v522 jobs PART --out FOLDER            the jobs of a part, one name per line, in the order they are run
    python -m tools.recall_compare.run_v522 run NAME --out FOLDER [--study]   one job: FOLDER/NAME.json, written last: a job whose JSON exists has ended
    python -m tools.recall_compare.run_v522 precheck                          the constants of the code are those of the specification

THE STAGES are those of stages.py.  The study is stage 1 and then, whatever it shows, stage 2, each a launch of its own with its own folder, figs/recall/s22/stage1 and stage2; stage 2
starts only when stage 1 is over beside it, with its text, on the same streams and with the same code.  Stage 3, the full design, runs in development alone.

THE PARTS, in this order; a job refuses to start while a job of an earlier part is missing:
    ours      ours_<run>                            our filters.  Without boundaries free and free-q under A, Ac and the ensembles that have all cells; the grid beside each, a
                                                    numerical reference.  Stage 3 also flat, veto and constant theta with the known boundaries, under every emulator.  Also the noise of
                                                    every batch and the projected targets
    ends      ends_<method>_<run>_<emulators>       B-E, C-E, RRA as published; stage 3 also matched.  Emulators: "A" = A and Ac; "E52100" = the ensembles of a group that begins with
                                                    this one (GROUP: 1 for RRA, 2 for B-E, 10 for C-E, so that no job is long)
    settings  settings_<method>_<run>_A             the other settings of the method's own detector (methods.SETTINGS): stage 1 with A and Ac, stage 3 with A alone, stage 2 has none
    drift     drift_<method>_<run>_<emulators>      MODE0: as published, and with prior [1, 30]
    cells     cells_<method>_<run>_<emulators>      the method's own detector with prior [1, 30] and noise 0.05, 0.10 and s_t.  Stage 3 also the given boundaries, and our filters with
                                                    the alarms of the run with prior [1, 30] and noise 0.05
    summary   summary                               summary.json, then tables.md (read this one)
<run> = PAPER_p3, MODE0_p3 (particle seed) or R4_s1080_k400 (stream seed, split id = particle seed).  Within a part: A and Ac first, then the ensembles; within these the long
jobs first.  So a launch that is stopped early leaves whole comparisons.

EVERY RUN WITH A that s13 holds is compared with it, number by number, before the job may end (methods.same_as_saved).

--study: E = v5.21's ensembles, from the freeze record and the files in figs/recall/s21, which HEAD has to hold (run_companion.ensembles); real responses; committed files only; and
v5.21 has to be over: its report is there (it is not opened).  Checked at the launch and at every job.  Everything but the stage follows from the stage.
Otherwise a DEVELOPMENT launch, of one of two kinds, in any folder outside the studies' own (stage 3 unless --stage says another):
    --streams SEED .. [--networks FOLDER]   stream seeds 9600-9699, split ids from 900, ARTIFICIAL responses; a development folder of v5.21 (run_v521 with training seeds 9400-9499:
                                          networks that learned A's own curve + noise), which stage 1 does not need.  E never meets a response of the plant in it
    --plant                               A and Ac alone on the study's own streams, the plant's responses: the reproduction of s13 and the times; summary.json holds these
and for both  --arms, --particles N (the first N particle seeds on PAPER and MODE0), --splits N (per stream seed, on the redraws the stage has), --methods: a part of the design.
With --plant or without all three methods there are no tables.

THE MANIFEST: what was given, the seeds and runs, the source (v5.21's freeze record), the constants, the digests of every repository module a job imports, of the launcher, the
specification, the data and s13's records, the versions of Python and the libraries, the jobs.  Every job makes it again and compares.
THE SUMMARY'S CODE, scores.py, report.py and summary.py (SUMMARY), is not in it: no other job imports these, and after a correction in one of them the runs stay and the summary is made
again (delete summary.json and tables.md, the same command).  The summary's own record and its text name the digests of the three files and the commit that made it."""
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
from typing import List, Optional

import numpy as np

import tools.compare_brpc_plantsim as C
from tools.recall_emulator.run_v519 import read_json, sha256, write_bytes, write_json
from tools.recall_explore import common
from tools.recall_explore import core
from tools.recall_nine import networks as N
from tools.recall_nine import run_companion as K
from tools.recall_nine import runner as R
from tools.recall_refit import filters as F
from tools.recall_refit.run_v520 import versions

from . import emulators as EM
from . import ours as O
from . import particles as PF
from . import methods as M
from . import stages as G
from . import streams as S
from .emulators import A, AC, fail
from .stages import DIR, EVERY, GROUP, PARTS, SPEC, STAGES, STUDY, VERSION, job_of, jobs, own_record, units

ROOT = Path(__file__).resolve().parents[2]
LAUNCHER, S13 = "figs/recall/logs/s22_v522_run.sh", f"{C.OUT}/runs"
OWN = ("emulators", "streams", "methods", "particles", "ours", "stages", "run_v522")
CODE = tuple(dict.fromkeys((*(f"tools/recall_compare/{f}.py" for f in ("__init__", *OWN)), "tools/compare_brpc_plantsim.py", *R.CODE)))
SUMMARY = tuple(f"tools/recall_compare/{f}.py" for f in ("scores", "report", "summary"))     # not in the key of the runs (module text)
COMMITTED = ("calib", "tools/recall_compare", "tools/compare_brpc_plantsim.py", *(f"tools/{p}" for p in R.MODULES), LAUNCHER, *R.LAUNCHERS, SPEC, *R.SPECS, *core.DATA)
FOLDERS = (DIR, C.OUT, *R.FOLDERS)
DEV_STREAMS, DEV_SPLIT_FROM = range(9600, 9700), 900
NO_OTHER = "the study takes --stage 1 or --stage 2 and no other setting; anything else needs a new amendment of the specification"
SETTINGS = dict(stage=dict(type=int, choices=tuple(STAGES)), networks=dict(type=str), streams=dict(type=int, nargs="+"), plant=dict(action="store_const", const=True),
                arms=dict(nargs="+", choices=(*S.ARMS, S.DRIFT)), particles=dict(type=int), splits=dict(type=int), methods=dict(nargs="+", choices=M.METHODS))


# ------------------------------------------------------------------------------------------------------------ the launch
def over(folder) -> None:
    """v5.21 has ended: its report is there.  Nothing of it is read."""
    miss = [f for f in ("report.json", "report.md") if not (Path(folder) / f).is_file()]
    if miss:
        fail(f"v5.21 is not over ({', '.join(miss)} not in {folder}): no network of E meets the plant's responses here before that report has been read")


def launch(given: dict, real: bool) -> tuple:
    """(plan, source): which runs, methods and emulators, and what they rest on (module text; stages.py)."""
    stage = given.get("stage", None if real else 3)
    if real:
        if set(given) != {"stage"} or stage not in G.RUN:
            fail(NO_OTHER)
        over(ROOT / R.FOLDERS[0])
    if stage not in STAGES:
        fail(f"--stage: {', '.join(map(str, STAGES))}")
    has, plant, nets = STAGES[stage], real or bool(given.get("plant")), given.get("networks")
    if not real and (plant == bool(given.get("streams")) or (plant and nets) or not (plant or nets or has["ensembles"] is None)):
        fail("a development launch needs either --plant, or --streams and, unless it is stage 1, --networks")
    ens, source, folder = [], {}, R.FOLDERS[0] if real else nets
    if folder and has["ensembles"]:
        rec, digest = K.ensembles(folder, real)
        ens = [f"E {int(v)}" for v in rec["seeds"]["ensembles"]]
        ens = ens[::EVERY] if has["ensembles"] == "five" else ens
        source = dict(folder=str(folder), freeze=digest, networks={k: v["sha256"] for k, v in rec["networks"].items() if v["kind"] == N.NINE and f"E {v['ensemble']}" in ens})
    if not plant:
        bad = [s for s in given["streams"] if s not in DEV_STREAMS]
        if bad or len(set(given["streams"])) != len(given["streams"]) or len(given["streams"]) > 10:
            fail(f"development streams: at most ten seeds from {DEV_STREAMS[0]} to {DEV_STREAMS[-1]}, none twice")
    for k, most in (("particles", len(S.PARTICLES)), ("splits", C.SPLITS)):
        if given.get(k) is not None and not 1 <= given[k] <= most:
            fail(f"--{k}: 1 to {most}")
    per = {a: n and (given.get("splits") or (n if plant else 1)) for a, n in has["splits"].items()}
    ids = S.PARTICLES[:given.get("particles") or has["particles"]]
    us = S.units(splits=per, particles=ids) if plant else S.units(given["streams"], DEV_SPLIT_FROM, per, ids, DEV_SPLIT_FROM - 1)
    us = [u for u in us if u.arm in (given.get("arms") or (*S.ARMS, S.DRIFT))]
    if not us:
        fail(f"stage {stage} has no run on these streams")
    methods = [m for m in M.METHODS if m in (given.get("methods") or M.METHODS)]
    return dict(stage=stage, plant=plant, units=[list(u) for u in us], arms=[a for a in (*S.ARMS, S.DRIFT) if any(u.arm == a for u in us)], methods=methods, ensembles=ens,
                all_cells=ens if has["ensembles"] == "five" else ens[::EVERY], tables=methods == list(M.METHODS) and (real or not plant)), source


# ------------------------------------------------------------------------------------------------------------ the specification
def design() -> dict:
    """What the runs depend on; the summary has its own (summary.design)."""
    return dict(cells={k: list(v) for k, v in M.CELLS.items()}, settings={m: {k: list(v) for k, v in s.items()} for m, s in M.SETTINGS.items()}, endpoints=M.ENDPOINTS, others=M.OTHERS,
                drifting=M.DRIFTING, own=M.OWN, told=M.TOLD, stages={str(k): v for k, v in STAGES.items()}, ends=G.ENDS, rest=G.REST, steps=O.STEPS, splits=S.SPLITS, seeds=S.SEEDS,
                particles=S.PARTICLES, every=EVERY, groups=GROUP, points=F.POINTS, filter=[PF.M, PF.SHARE, core.context().S["h"]], floor=core.context().prob.sigma_floor, clip=[EM.LOW, EM.HIGH])


def spec() -> str:
    return R.spec_text(SimpleNamespace(SPEC=str(ROOT / SPEC)))


def precheck() -> None:
    """core.precheck (the settings of our filters) and: the code's constants are the specification's."""
    core.precheck()
    O.same_grid()
    lo, hi = C.PRIORS["paper"], C.PRIORS["ours"]
    n = len(K.V21.SEEDS["ensembles"])
    ids, us, five = [k for s in C.SEEDS for k in C.split_ids(s)], S.units(), list(range(1, n + 1))[::EVERY]
    per, own, prob = lambda a: [sum(u.arm == a for u in us)], core.context().S["h"], core.context().prob
    ran = lambda a, us=us: [min(u.particle for u in us if u.arm == a), max(u.particle for u in us if u.arm == a)]
    one, two = (S.units(splits=STAGES[k]["splits"], particles=S.PARTICLES[:STAGES[k]["particles"]]) for k in G.RUN)
    runs = lambda us, once, *arms: [*ran(once, us), *(v for a in arms for v in sorted(u.split for u in us if u.arm == a))]
    step = round(float(core.context().S["q"]) * float(prob.hi[0] - prob.lo[0]) / 3.0 * prob.err_scale, 4)
    steps, ce, be = [step if q is None else q for q in O.STEPS], list(M.SETTINGS["C-E"].values()), list(M.SETTINGS["B-E"].values())
    noise = lambda v: M.DEFAULT_NOISE if v is None else v
    knob = lambda v, *k: [v[0][f"controller_wcusum_{a}"] for a in k]
    row = lambda v: [v[0]["restart_margin"], v[0]["restart_cooldown"]]
    want = dict(
        free=[step, own, PF.SHARE, PF.M, *hi], steps=steps, base=[noise(ce[0][1])],
        cusum=[*knob(ce[0], "warmup_batches"), *knob(ce[1], "warmup_batches", "threshold", "kappa"), *knob(ce[2], "warmup_batches"), *knob(ce[3], "warmup_batches"), noise(ce[3][1])],
        bocpd=[be[0][0]["hazard_lambda"], *row(be[1]), be[2][0]["hazard_lambda"], *row(be[2]), noise(be[3][1]), M.CELLS["prior fixed"][2]],
        drift=[len(S.make(us[-1], True).batches[0]["y"]), *ran(S.DRIFT), *lo, *hi], new=five, own=[*hi, M.CELLS["prior fixed"][2], *five],
        hazard=[1 / M.CONSTANT["hazard_lambda"], be[0][0]["hazard_lambda"]], seeds=ran(S.PAPER),
        ensembles=[n, N.MEMBERS], clip=[EM.LOW, EM.HIGH], paper=[1, 20], redraws=[S.SEEDS[0], S.SEEDS[-1], ids[0], ids[-1], *per("R4"), *per("R20")],
        particles=[S.PARTICLES[0], S.PARTICLES[-1]], priors=[*lo, *hi, M.DEFAULT_NOISE], fixed=[*hi, C.SIG], floor=[core.context().prob.sigma_floor, F.POINTS],
        constant=list(hi), alarms=[*hi, M.DEFAULT_NOISE], filter=[PF.M], share=[PF.SHARE, core.context().S["h"]], five=five, kept=[*(v[i] for v in S.S.NEVER.values() for i in (0, -1))],
        first=runs(one, S.PAPER, "P20"), first_drift=runs(one, S.DRIFT, "R4"), second=runs(two, S.PAPER), second_drift=runs(two, S.DRIFT),
        lowest=[len(M.METHODS) * len(G.ENDS + G.REST) + sum(map(len, M.SETTINGS.values()))])
    first = r"PAPER and MODE0 with particle seeds (\d+)-(\d+), P20 and R4 with splits (\d+), (\d+), (\d+) \(the first of every stream seed\)"
    second = r"with the five ensembles \(spec's five\); PAPER and MODE0 with seeds (\d+)-(\d+); A again on the same runs"
    me = SimpleNamespace(SPEC=str(ROOT / SPEC))
    got = R.numbers_in(me, dict(
        ensembles=r"E: v5\.21's (\w+) ensembles of (\w+), by digest", clip=r"Ac: A with E's clipping of theta to \[(\d+), (\d+)\] min",
        paper=r"PAPER \(the paper's own stream, mode (\d+), (\d+) rows, original order\)",
        redraws=r"\(stream seeds (\d+)-(\d+), splits (\d+)-(\d+)\): (\w+) splits each for R4 and P20 \(the first two of every stream seed\), (\w+) each for R20 and P4",
        particles=r"on PAPER particle seeds (\d+)-(\d+)\.", priors=r"x prior \[(\d+), (\d+)\] or \[(\d+), (\d+)\], noise (0\.\d+); then",
        fixed=r"then true boundaries, \[(\d+), (\d+)\] with noise (0\.\d+) \(fixed\)", floor=r"s_t\^2 = max\((0\.\d+)\^2, smallest SSE/N on the ([\d,]+)-point grid\)",
        constant=r"Constant theta inside a known segment, uniform prior on \[(\d+), (\d+)\]", alarms=r"alarms \(prior \[(\d+), (\d+)\], noise (0\.\d+)\)",
        free=r"\(q (0\.\d+) min per batch, h (0\.\d+), share (0\.\d+), ([\d,]+) particles, uniform start on \[(\d+), (\d+)\]\)", steps=r"three such filters with q = (0\.\d+), (0\.\d+) and (\d\.\d) min per batch",
        base=r"and this fixed grid, noise (0\.\d+) unless stated:",
        cusum=r"C-E: warm-up (\d); warm-up (\d) with threshold (0\.\d+) and kappa (0\.\d+); warm-up (\d); warm-up (\d) with noise (0\.\d+)\.",
        bocpd=r"B-E: hazard 1/(\d+); margin (\d) with cooldown (\d); hazard 1/(\d+) with margin (\d) and cooldown (\d); the last one with noise (0\.\d+)\. RRA: noise (0\.\d+)\.",
        drift=r"drifting mode, (\d+) rows, original order, particle seeds (\d+)-(\d+)\) .*?published settings with priors \[(\d+), (\d+)\] and \[(\d+), (\d+)\]\.",
        new=r"Emulators of the new cells: A, Ac and ensembles (\d+), (\d+), (\d+), (\d+), (\d+)\.",
        own=r"own detectors and prior \[(\d+), (\d+)\] also run with fixed noise (0\.\d+) and with the adaptive scale of ours, for all three methods, on A, Ac and ensembles (\d+), (\d+), (\d+), (\d+), (\d+)\.",
        hazard=r"a constant hazard of (0\.\d+) per batch is added .*? means lambda = (\d+)\.", seeds=r"\(flat, veto, free, free-q\) run with particle seeds (\d+)-(\d+) on PAPER and MODE0",
        filter=r"Particle filter: ([\d,]+) particles, systematic ancestors, unchanged model \(q, h\)\.", share=r"a fixed share p = (0\.\d+) of the particles is redrawn .*?with h = (0\.\d+) the old filter",
        five=r"every fourth ensemble starting with the first \((\d+), (\d+), (\d+), (\d+), (\d+)\)",
        first=first, first_drift=first, second=second, second_drift=second, lowest=r"because the lowest of (\d+) configurations on three seeds would be a winner's pick",
        kept=r"No seed (\d+)-(\d+) and no split (\d+)-(\d+)\."))
    R.compare(me, want, got)
    if any(S.SPLITS[a] != 2 for a in ("R4", "P20")) or S.HEADLINE != ("PAPER", "P20", "R4") or set(M.ENDPOINTS) | set(M.OTHERS) != set(M.CELLS) or G.ENDS + G.REST != M.OWN or \
            {u.arm for u in one} != {*S.HEADLINE, S.DRIFT} or [u for u in one if u.arm not in S.ONCE] != [u for u in two if u.arm not in S.ONCE] or [STAGES[k]["ensembles"] for k in G.RUN] != [None, "five"] or [bool(STAGES[k]["settings"]) for k in G.RUN] != [True, False] or \
            [list(M.SETTINGS[m].values())[-2:] for m in ("B-E", "RRA")] != [[(M.CONSTANT, None), (M.CONSTANT, M.ADAPTIVE)]] * 2 or M.CELLS["prior matched"][2] != M.ADAPTIVE:
        fail(f"the constants are not those of {SPEC}: splits, headline, cells, stages or the constant hazard")


# ------------------------------------------------------------------------------------------------------------ manifest
def saved() -> str:
    """One digest over s13's records."""
    files = sorted((ROOT / S13).glob("*.json"))
    return hashlib.sha256("".join(f"{p.name} {sha256(p)}\n" for p in files).encode()).hexdigest()


def basis(given: dict, real: bool) -> dict:
    """What a record depends on; key = its digest."""
    plan, source = launch(given, real)
    libs = {k: metadata.version(k) for k in ("gpytorch", "linear-operator")}
    b = json.loads(json.dumps(dict(study=STUDY, development=not real, given=given, seeds=plan, source=source, design=design(), versions=dict(versions(), **libs),
                                   code={**R.code(), **{p: sha256(ROOT / p) for p in (*CODE, LAUNCHER)}}, data=dict(R.data(), **{S13: saved()}), specs={SPEC: sha256(ROOT / SPEC)})))
    return dict(b, key=hashlib.sha256(json.dumps(b, sort_keys=True).encode()).hexdigest())


def check_launch(out, real: bool, stage: Optional[int] = None) -> None:
    """The kind of the launch and its folder (module text).  stage: None = that of the folder's manifest."""
    if not real:
        inside = [d for d in FOLDERS if common.in_folder(out, str(ROOT / d))]
        if inside:
            fail(f"a development run may not write to {inside[0]} or inside it")
        return
    stage = read_json(Path(out) / "manifest.json")["seeds"]["stage"] if stage is None else stage
    if stage not in G.RUN:
        fail(NO_OTHER)
    if os.path.realpath(out) != os.path.realpath(ROOT / DIR / f"stage{stage}"):
        fail(f"stage {stage} of the study writes to {DIR}/stage{stage} only")
    bad = R.uncommitted(ROOT, COMMITTED)
    if bad:
        fail("the study runs only from committed files: " + "; ".join(bad[:6]) + " ..." * (len(bad) > 6) + "; a launcher that was only made executable: chmod 644" * any(LAUNCHER in v for v in bad))


def stage_before(out, plan: dict, real: bool) -> Optional[dict]:
    """The manifest of stage 1 beside a stage 2 that compares, after the check that stage 1 is over, with the same code and on the same streams; else None (module text)."""
    if plan["stage"] != 2 or not plan["tables"]:
        return None
    d = G.folder(out, 1)
    if not (d / "manifest.json").is_file():
        fail(f"stage 2 comes after stage 1: {d} has no manifest.json")
    m = read_manifest(d, real)
    one = m["seeds"]
    miss = [f"{n}.json" for p in PARTS for n in jobs(p, one) if not (d / f"{n}.json").is_file()] + [TEXT] * (not (d / TEXT).is_file())
    if miss:
        fail(f"stage 2 comes after stage 1, which is not over: {', '.join(miss[:4])}" + " ..." * (len(miss) > 4) + f" not in {d}")
    if one["stage"] != 1 or not one["tables"] or one["plant"] != plan["plant"] or one["arms"] != plan["arms"] or not {tuple(u) for u in plan["units"]} <= {tuple(u) for u in one["units"]}:
        fail(f"{d} is not a stage 1 with the streams of this stage 2")
    return m


def make_manifest(out, given: dict, real: bool) -> dict:
    """Writes the manifest, or checks that the one there is this launch's."""
    m = basis(given, real)
    stage_before(out, m["seeds"], real)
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


def unlisted() -> List[str]:
    """Repository modules this process has imported and the manifest does not hold, but for the summary's (module text)."""
    return [p for p in R.unlisted() if p not in (*CODE, *SUMMARY)]


# ------------------------------------------------------------------------------------------------------------ jobs
def loaded(m: dict, names) -> tuple:
    """(recall_nine's Emulators with these ensembles, {name: emulators.Ensemble}, the freeze record cut to their networks)."""
    names = [e for e in names if e not in (A, AC)]
    if not names:
        return N.Emulators(), {}, None
    rec = read_json(Path(m["source"]["folder"]) / "freeze.json")
    if sha256(Path(m["source"]["folder"]) / "freeze.json") != m["source"]["freeze"]:
        fail("v5.21's freeze record has changed since the launch")
    rec["networks"] = {k: v for k, v in rec["networks"].items() if v["kind"] == N.NINE and f"E {v['ensemble']}" in names}
    nets = R.load_networks(m["source"]["folder"], rec, (N.NINE,))
    return N.Emulators(nets), EM.ensembles(nets), rec


def ours_job(name: str, out, m: dict) -> dict:
    (u,) = [u for u in units(m["seeds"]) if f"ours_{u.name}" == name]
    drift, five = u.arm == S.DRIFT, m["seeds"]["all_cells"]
    known = m["seeds"]["stage"] == 3 and not drift     # stages 1 and 2 give nobody a change point
    st, (emu, sets, rec) = S.make(u, m["seeds"]["plant"]), loaded(m, five if drift else m["seeds"]["ensembles"])
    v = S.seen(st)
    ours = O.Ours(v, emu, rec)
    return dict(S.about(st), key=PF.key(v.part, v.seed, v.split, v.repetition), s2=ours.s2, free=ours.free([A, *five]), laws=ours.run(v.segments, constant=True) if known else {},
                targets={} if drift else {e: M.targets(sets.get(e, e), st) for e in ours.names}, seconds=[[*k, s] for k, s in ours.seconds.items()])


def small(r: dict) -> dict:
    """A run without digits that nobody reads: the particles' range to 1e-4 min, the masses to 1e-9."""
    return dict(r, low=np.round(r["low"], 4).tolist(), high=np.round(r["high"], 4).tolist(), outside=np.round(r["outside"], 9).tolist())


def paper_job(name: str, out, m: dict) -> dict:
    part, method, u, emus = job_of(name, m["seeds"])
    st, (emu, sets, rec) = S.make(u, m["seeds"]["plant"]), loaded(m, emus)
    runs, replays, same, mine = [], [], 0, own_record(out, f"ours_{u.name}", m)
    if mine["digest"] != C.digest(st):
        fail(f"{name} and ours_{u.name} are not on the same stream")
    for e in emus:
        under, s2 = sets.get(e, e), mine["s2"][A if e == AC else e]                     # the noise of our filters
        for cell in G.cells(part, method, m["seeds"]["stage"]):
            r = M.run(method, cell, under, st, s2, rec)
            if e == A:
                same += M.same_as_saved(r, st)
            runs.append(small(r))
    if part == "cells" and m["seeds"]["stage"] == 3:
        t0, ours = time.perf_counter(), O.Ours(S.seen(st), emu, rec)
        for e in emus:
            (r,) = [r for r in runs if (r["emulator"], r["cell"]) == (e, "prior")]
            at, who = M.alarms(r), A if e == AC else e                                  # Ac is A for our filters (ours.py)
            replays.append(dict(emulator=e, alarms=at, **ours.run(O.segments_from(at, len(st.batches)), constant=False, only=[who])[who]))
        return dict(S.about(st), method=method, runs=runs, replays=replays, same_as_s13=same, replay_seconds=time.perf_counter() - t0)
    return dict(S.about(st), method=method, runs=runs, same_as_s13=same)


def summary_job(name: str, out, m: dict) -> dict:
    """The summary, by code that is not in the key of the runs (module text)."""
    from . import summary
    summary.precheck()
    return summary.make(out, m, stage_before(out, m["seeds"], not m["development"]))


JOBS = dict(ours=ours_job, ends=paper_job, settings=paper_job, drift=paper_job, cells=paper_job, summary=summary_job)
TEXT = "tables.md"


# ------------------------------------------------------------------------------------------------------------ the command line
def part_of(name: str, plan: dict) -> str:
    for p in PARTS:
        if name in jobs(p, plan):
            return p
    fail(f"{name}: not a job of this launch")


def job(name: str, out, real: bool) -> dict:
    import torch
    torch.set_num_threads(1)
    t0, m = time.perf_counter(), read_manifest(out, real)
    part = part_of(name, m["seeds"])
    miss = [n for p in PARTS[:PARTS.index(part)] for n in jobs(p, m["seeds"]) if not (Path(out) / f"{n}.json").is_file()]
    if miss:
        fail(f"{part} comes after {', '.join(PARTS[:PARTS.index(part)])}: {len(miss)} jobs are not there yet ({' '.join(miss[:4])}" + " ..." * (len(miss) > 4) + ")")
    if part == "summary":                                # an earlier text does not outlive the start of a new one
        for f in (TEXT, f"{name}.json"):
            (Path(out) / f).unlink(missing_ok=True)
    rec = JOBS[part](name, out, m)
    text, more = rec.pop("markdown", None), unlisted()
    if more:
        fail(f"imported, but not in the manifest: {', '.join(more)}")
    rec.update(version=VERSION, name=name, manifest=m["key"], development=m["development"], job_seconds=time.perf_counter() - t0)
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
    if a.cmd in ("precheck", "manifest"):
        from . import summary                            # its constants too; no job but the summary imports it
        if a.cmd == "manifest":
            check_launch(a.out, a.study, a.stage or 0)
        precheck()
        summary.precheck()
    if a.cmd == "precheck":
        return 0
    if a.cmd == "jobs":
        print("\n".join(jobs(a.part, read_json(Path(a.out) / "manifest.json")["seeds"])))
    elif a.cmd == "manifest":
        m = make_manifest(a.out, {k: getattr(a, k) for k in SETTINGS if getattr(a, k) is not None}, a.study)
        print(f"{a.out}/manifest.json: {len(m['jobs'])} jobs, key {m['key'][:12]}")
    else:
        check_launch(a.out, a.study)
        rec = job(a.name, a.out, a.study)
        print(f"{VERSION}: {a.name}, {rec['job_seconds']:.1f} s")                 # never a result
    return 0


if __name__ == "__main__":
    sys.exit(main())
