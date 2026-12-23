"""The runner of v5.21, the nine-feature ensembles with fresh training seeds (docs/notes/v521_spec.md, binding).  Run from the repository root; the command line and
the guards are runner.py's:

    python -m tools.recall_nine.run_v521 manifest --out FOLDER (--study | --ensembles 9400 9405 .. --streams 9500 .. --splits N)
    python -m tools.recall_nine.run_v521 jobs PART --out FOLDER
    python -m tools.recall_nine.run_v521 run NAME --out FOLDER [--study]
    python -m tools.recall_nine.run_v521 precheck

The parts, in this order; a job refuses to start while a job of an earlier part is missing:
    fit      fit_<first training seed>        the ten networks of one group of five training seeds: E's and F's, saved as E_<seed>.npz and F_<seed>.npz; stops
                                              if F had not E's validation rows and batches
    freeze   freeze                           the digests of all networks and of the records of their training, which five are an ensemble, the digests of data, code and
                                              BOTH specifications: the companion is frozen here, before any filter job.  Refused if a filter job has left anything in
                                              the folder; from then on no network is fitted again.  In both parts the process cannot open a file of physical rows.
                                              COMMIT freeze.json and E's files as soon as this job is done: the companion starts only from what HEAD holds
    filter   <R4 | R20 | P4 | P20>_s<stream seed>_k<split id>, mode0      one stream under every emulator, <job>.npz.  Every job first compares every file of the
                                              freeze record with its digest and keeps the record's own
    report   report                           report.json, then report.md (read this one)
--study: seeds of the specification, folder figs/recall/s21.  Otherwise a DEVELOPMENT run: training seeds 9400-9499 (--ensembles: the first of every five), stream
seeds 9500-9599, split ids from 900.  BLIND BY CONSTRUCTION, as v5.20's: its networks have learned A's own curve + noise and its streams have artificial responses."""
from __future__ import annotations

import hashlib
import sys
from pathlib import Path

from tools.recall_emulator import data as DA
from tools.recall_emulator import learners as L
from tools.recall_emulator.run_v519 import no_physical, read_json, sha256, write_bytes
from tools.recall_explore import core as C
from tools.recall_grid import exact as G
from tools.recall_refit import filters as F
from tools.recall_refit import networks as N20
from tools.recall_refit import scores as SC
from tools.recall_refit import streams as S

from . import networks as N
from . import runner as R
from . import scores as X
from .networks import NINE, SIX, fail

ME = sys.modules[__name__]                               # what runner.py takes as `me`
STUDY, VERSION, SPEC, DIR = "v521", "v5.21 nine-feature ensembles", R.SPECS[0], R.FOLDERS[0]
PARTS = ("fit", "freeze", "filter", "report")
MODE0 = True                                             # reading 1 has a condition on mode 0
SETTINGS = dict(ensembles=dict(type=int, nargs="+"), streams=dict(type=int, nargs="+"), splits=dict(type=int))
SEEDS = dict(ensembles=tuple(range(52100, 52200, N.MEMBERS)), streams=(3700, 3701, 3702))
SPLITS, SPLIT_FROM = 10, 830
DEV = dict(ensembles=range(9400, 9500), streams=range(9500, 9600))      # every training seed of an ensemble in it
DEV_SPLIT_FROM = 900


# ------------------------------------------------------------------------------------------------------------ seeds and jobs
def five(first: int) -> range:
    """The training seeds of an ensemble."""
    return range(int(first), int(first) + N.MEMBERS)


def launch(given: dict, real: bool) -> tuple:
    """({ensembles, streams, splits}, {}): the specification's seeds, or a development run's (module text)."""
    if real:
        if given:
            fail("the study has the specification's seeds")
        return {**{k: list(v) for k, v in SEEDS.items()}, "splits": R.split_ids(SPLIT_FROM, SEEDS["streams"], SPLITS)}, {}
    seeds = {k: [int(v) for v in given.get(k) or ()] for k in SEEDS}
    for k, on in DEV.items():
        used = [s for v in seeds[k] for s in (five(v) if k == "ensembles" else [v])]
        if not used or any(s not in on for s in used):
            fail(f"a development run needs --{k} with seeds from {on[0]} to {on[-1]}" + ", every ensemble with its four following ones" * (k == "ensembles"))
    N.groups([s for v in seeds["ensembles"] for s in five(v)])
    if len(set(seeds["streams"])) != len(seeds["streams"]):
        fail("a stream seed twice")
    if not 1 <= int(given.get("splits") or 0) <= SPLITS or 10 * len(seeds["streams"]) > 100:
        fail(f"a development run needs --splits, 1 to {SPLITS} per stream seed, and at most ten stream seeds (ids {DEV_SPLIT_FROM} + 10 i + j)")
    return dict(seeds, splits=R.split_ids(DEV_SPLIT_FROM, seeds["streams"], int(given["splits"]))), {}


def noted(m: dict) -> dict:
    return {}


def jobs(part: str, seeds: dict) -> list:
    if part == "fit":
        return [f"fit_{v}" for v in seeds["ensembles"]]
    if part != "filter":
        return [part]
    return [f"{p}_s{s}_k{k}" for p in ("P4", "R4", "P20", "R20") for s, ids in zip(seeds["streams"], seeds["splits"]) for k in ids] + [S.MODE0]


def stream_of(name: str, seeds: dict) -> tuple:
    """(part, stream seed, split id) of a filter job; mode 0 has no split, and its seed changes nothing."""
    if name == S.MODE0:
        return S.MODE0, int(seeds["streams"][0]), None
    part, s, k = name.split("_")
    return part, int(s[1:]), int(k[1:])


def names_of(part: str, seeds: dict) -> list:
    return ["A", *(f"B {v}" for v in S.VERSIONS if part in S.CORRECTED), *(f"{x} {v}" for x in ("E", "F") for v in seeds["ensembles"])]


def networks_of(seeds: dict) -> dict:
    """{name: (kind, training seed, first seed of its ensemble)}"""
    return {N.name_of(kind, s): (kind, s, v) for v in seeds["ensembles"] for kind in (NINE, SIX) for s in five(v)}


# ------------------------------------------------------------------------------------------------------------ the specification
def design() -> dict:
    """The constants a record or a reading depends on (more of them are in the code, whose digests stand beside)."""
    return dict(network=dict(hidden=L.HIDDEN, epochs=N20.EPOCHS, members=N.MEMBERS, inputs=N.WIDTH, rows=DA.N_TRAIN), filter=dict(points=F.POINTS, W=C.W25, eps=C.EPS, refresh=C.M_WIN),
                streams={k: list(v) for k, v in S.GEOMETRY.items()}, corrected=S.CORRECTED, plan=S.PLAN, limits=SC.LIMITS, early=SC.EARLY, inside=SC.INSIDE)


def precheck() -> None:
    """core.precheck (v5.8's settings, the veto's cut) and: the code's constants are the specification's."""
    C.precheck()
    K, l, s = C.context().S, SC.LIMITS, SEEDS
    ids, nets, n = [k for v in R.split_ids(SPLIT_FROM, s["streams"], SPLITS) for k in v], [q for v in s["ensembles"] for q in five(v)], len(s["ensembles"])
    want = dict(
        E=[n, N.MEMBERS, L.features([[12.0, 60, 2, 3, 70]], [8.0]).shape[1], nets[0], nets[-1], N.MEMBERS, N.MEMBERS], F=[n, N.MEMBERS, N.WIDTH[SIX], N.WIDTH[SIX], N.WIDTH[NINE]], rows=[DA.N_TRAIN],
        filter=[F.POINTS, K["q"], K["h"], K["eps"], K["wflat"], K["m"]],
        streams=[N20.R.V55_SCREEN, 200, s["streams"][0], s["streams"][-1], SPLITS, ids[0], ids[-1]], mode0=[60, 20, *(v[i] for v in S.NEVER.values() for i in (0, -1))],
        early=[SC.EARLY], one=[l["rmse"], *SC.LOW, l["low"], l["mode0"], SC.needed(n), n, len(X.CELLS)],
        two=[100 * (1 - 2 / SC.PENALTY), *SC.INSIDE, l["coverage"], l["lost"], l["lost_level"], *SC.INSIDE], three=[l["first"]], four=[3 * l["gain"], 3, 0],
        out=[SC.needed(n - 1), n - 1], bound=[SC.needed(n), n, 95, round(X.share(SC.needed(n), n), 2)])
    R.compare(ME, want, R.numbers_in(ME, dict(
        E=r"E: primary\. (\w+) disjoint ensembles of (\w+) networks on v5\.19's (\w+) features, recipe of v5\.19's candidate 2, training seeds (\d+)-(\d+) in consecutive groups of (\w+)\. The "
          r"mean prediction of its (\w+) networks is one emulator\.",
        F=r"F: (\w+) ensembles of (\w+) with the (\w+) inputs alone \(the first (\w+) of the (\w+)\), otherwise the same: training seeds, validation subsets, batch permutations, budget and evaluation "
          r"precision matched to E's\.",
        rows=r"simulator's ([\d,]+) training rows only",
        filter=r"moving model, ([\d,]+)-point grid, exact interval ends, q (0\.\d+), h (0\.\d+), eps (0\.\d+), W (0\.\d+), (\w+)-batch refresh, flat and veto, fingerprints from A in every arm",
        streams=r"R4, R20, P4 on the (\d+)-row geometry, P20 on v5\.8's (\d+)-row stream, true boundaries; stream seeds (\d+)-(\d+), (\w+) paired splits each, split ids (\d+)-(\d+)\.",
        mode0=r"Mode 0 \(theta drifts\), (\d+) batches of (\d+), once per ensemble\. Never seeds (\d+)-(\d+) or splits (\d+)-(\d+)\.",
        early=r"Readings \(all required; E against A; early = n <= (\d)\)",
        one=r"RMSE ratio <= (0\.\d+); at (\d+) and at (\d+) min separately RMSE at most (0\.\d+) min worse\. Mode 0: ratio <= (1\.\d+)\. At least (\d+) of (\d+) ensembles with a lower RMSE than A averaged "
            r"over the (\w+);",
        two=r"coverage of the central (\d+) % interval at (\d+)-(\d+) min >= (0\.\d+), lost at most (0\.\d+) overall and (0\.\d+) at any level; interval score at (\d+)-(\d+) min no worse\.",
        three=r"Each stream: early first-visit MAE veto / flat <= (1\.\d+), the first segment left out\.",
        four=r"R4 and R20 separately: early revisit gain \(flat - veto MAE\) >= (\d)/(\d) of A's when that is positive, else >= (\d)\.",
        out=r"the verdict with each ensemble left out \((\d+) of (\d+)\)", bound=r"\((\d+) of (\d+) gives a one-sided (\d+) % lower bound of (0\.\d+) for the share of draws\)")))
    if l["score"] != 0 or F.POINTS != G.POINTS[0] or ids != list(range(ids[0], ids[-1] + 1)) or nets != list(range(nets[0], nets[-1] + 1)) or \
            s["streams"] != tuple(range(s["streams"][0], s["streams"][-1] + 1)) or S.GEOMETRY["P20"][2] != "both" or MODE0 is not True:
        fail(f"the constants are not those of {SPEC}: seeds, points, P20, mode 0 or the interval score")


# ------------------------------------------------------------------------------------------------------------ fit and freeze
def training_rows(m: dict) -> tuple:
    """(rows, standardised responses): the simulator's in the study, artificial ones in a development run; A's transforms verified in both (v5.20's functions)."""
    r, u = N20.rows(m["seeds"]["ensembles"][0] if m["development"] else None)
    N20.same_transforms(r)
    return r, u


def fit_job(name: str, out, m: dict) -> dict:
    if (Path(out) / "freeze.json").exists():
        fail("the networks are frozen: none is fitted again in this folder")
    no_physical()                                        # from here on this process cannot open a file of physical rows
    first, (r, u), nets = int(name.split("_")[1]), training_rows(m), {}
    for s in five(first):
        for kind in (NINE, SIX):
            net, rec = N.fit(kind, s, r, u)
            content = net.content()                      # the only time a network is written; from here on its digest is that of these bytes
            write_bytes(Path(out) / f"{N.name_of(kind, s)}.npz", content)
            nets[N.name_of(kind, s)] = dict(kind=kind, seed=s, ensemble=first, sha256=hashlib.sha256(content).hexdigest(), training=rec)
        bad = N.unmatched(*(nets[N.name_of(kind, s)]["training"] for kind in (NINE, SIX)))
        if bad:
            fail(f"training seed {s}: F is not matched to E ({', '.join(bad)})")
    return dict(networks=nets)


def freeze_job(name: str, out, m: dict) -> dict:
    late = [p.name for n in jobs("filter", m["seeds"]) for p in Path(out).glob(f"{n}.*") if p.suffix in (".json", ".npz")]
    if late:
        fail(f"a filter job has already left files in {out} ({' '.join(sorted(late)[:4])}): the networks have to be frozen before any of them meets a stream")
    nets, records = {}, {}
    for n in jobs("fit", m["seeds"]):
        nets.update({k: {q: v[q] for q in ("kind", "seed", "ensemble", "sha256")} for k, v in R.own_record(ME, out, n, m)["networks"].items()})
        records[n] = sha256(Path(out) / f"{n}.json")
    no_physical()
    emu = N.Emulators(R.load_networks(out, dict(networks=nets), (NINE, SIX)))            # stops unless every file is the one its job wrote
    return dict(networks=nets, ensembles={k: [N.name_of(n.kind, n.seed) for n in v] for k, v in emu.sets.items()}, records=records,
                **{k: m[k] for k in ("code", "specs", "data", "commit", "versions", "given", "seeds")})


def not_frozen(folder, rec: dict, seeds: dict, now: dict, kinds=(NINE, SIX)) -> list:
    """What is not as the freeze record says: code, specifications and data (now: their digests), the list of networks and ensembles of these seeds, and every
    network's file of these kinds."""
    want, nets = networks_of(seeds), rec.get("networks") or {}
    bad = [f"{a} {k}" for a in ("code", "specs", "data") for k in sorted({*now[a], *(rec.get(a) or {})}) if now[a].get(k) != (rec.get(a) or {}).get(k)]
    bad += ["networks"] * ({k: (v["kind"], v["seed"], v["ensemble"]) for k, v in nets.items()} != want)
    bad += ["ensembles"] * (rec.get("ensembles") != {f"{x} {v}": [N.name_of(kind, s) for s in five(v)] for kind, x in N.LETTER.items() for v in seeds["ensembles"]})
    files = {k: Path(folder) / f"{k}.npz" for k, v in nets.items() if v["kind"] in kinds}
    return bad + [k for k, f in files.items() if not f.is_file() or sha256(f) != nets[k]["sha256"]]


def check_freeze(out, m: dict) -> tuple:
    """(the freeze record, its sha256), after everything it names has been compared."""
    rec = R.own_record(ME, out, "freeze", m)
    bad = [k for k in ("commit", "versions", "given", "seeds") if rec.get(k) != m[k]] + not_frozen(out, rec, m["seeds"], m)
    bad += [n for n in jobs("fit", m["seeds"]) if not (Path(out) / f"{n}.json").is_file() or sha256(Path(out) / f"{n}.json") != rec["records"].get(n)]
    if bad:
        fail(f"not as frozen: {', '.join(bad[:6])}" + " ..." * (len(bad) > 6))
    return rec, sha256(Path(out) / "freeze.json")


# ------------------------------------------------------------------------------------------------------------ filters and report
def filter_job(name: str, out, m: dict) -> dict:
    frozen, digest = check_freeze(out, m)
    st = S.make(*stream_of(name, m["seeds"]), real=not m["development"])
    probs, rec = S.corrections(st)
    return R.filter_run(name, out, st, N.Emulators(R.load_networks(out, frozen, (NINE, SIX)), probs), rec, frozen, digest)


def report_job(name: str, out, m: dict) -> dict:
    frozen, digest = check_freeze(out, m)
    runs = {}
    for n in jobs("filter", m["seeds"]):
        key = stream_of(n, m["seeds"])
        runs.update([R.load_run(ME, n, out, m, digest, S.make(*key, real=not m["development"]), names_of(key[0], m["seeds"]))])
    E, others = [f"E {v}" for v in m["seeds"]["ensembles"]], ("F", "B")
    r = X.results(X.tables(runs), E, others, True)
    r["mode0"] = X.mode0_parts(next(v for k, v in runs.items() if k[0] == S.MODE0), X.arms_of(E, others))
    nets = {k: v["training"] for n in jobs("fit", m["seeds"]) for k, v in R.own_record(ME, out, n, m)["networks"].items()}
    fits = {k: [nets[n] for n in v] for k, v in frozen["ensembles"].items()}
    return R.report_record(ME, m, dict(r, training=fits), digest, {
        "freeze record": f"sha256 {digest[:12]}, {len(frozen['networks'])} networks; it also holds the companion's specification and code",
        "responses": "artificial, A's own curve + noise: those that the networks have learned and those of the streams" if m["development"] else "the plant's"}, fits)


JOBS = dict(fit=fit_job, freeze=freeze_job, filter=filter_job, report=report_job)

if __name__ == "__main__":
    sys.exit(R.main(ME))
