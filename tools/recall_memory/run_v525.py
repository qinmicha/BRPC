"""The runner of v5.25, the remembered discrepancy (docs/notes/v525_spec.md with its amendment, binding; exploratory).  Run from the repository root:

    python -m tools.recall_memory.run_v525 manifest --out FOLDER (--study | --seeds SEED .. --splits N)       FOLDER/manifest.json, the freeze record, or the check that the one there is the same
    python -m tools.recall_memory.run_v525 jobs PART --out FOLDER                                             the jobs of a part, one name per line, in the order they are run
    python -m tools.recall_memory.run_v525 run NAME --out FOLDER [--study]                                    one job: FOLDER/NAME.json, written last: a job whose JSON exists has ended
    python -m tools.recall_memory.run_v525 precheck                                                           the constants of the code are those of the specification
    python -m tools.recall_memory.run_v525 preflight                                                          the paper's six configurations on the paper's own stream: theta as s13's records, bit for bit; no score

THE PARTS, in this order; a job refuses to start while a job of an earlier part is missing:
    preflight  preflight                   the command above as a job: nothing starts before it has passed
    ours     ours_<stream>                 our arms, references, control and the kernel sensitivity on one stream: every forecast row, the gates, the labels
    paper    <B-E | C-E | RRA>_<stream>    one of the paper's methods on one stream, noise 0.05 and 0.10, prediction on; its theta compared with s13's saved run where there is one
    report   report                        report.json, then tables.md (read this one)
<stream> = R4_s1080_k400 (type, stream seed, split id = particle seed of the paper's methods).  In a part split by split, so a launch that is stopped early leaves whole comparisons.

--study: the 60 streams of the specification, folder figs/recall/s25, committed files only (COMMITTED equal to HEAD), no setting; checked at the launch and at every job.
Otherwise a DEVELOPMENT launch in any folder outside figs/recall: --seeds from 1083-1085, --splits 1 to 10 per seed (430 + 10 (seed - 1083) + j).  It has the plant's responses, on streams that are never
scored.  Stream seeds 1090-1092 and splits 500-529 are refused in both.
THE MANIFEST: what was given, the streams, the constants, the digests of every repository module a job imports (CODE, all of calib), of the launcher, the specification, the data and, in the study, of s13's
records, the versions of Python and the libraries, the jobs; beside them the commit.  Every job makes it again and compares, and stops at its end if it has imported a repository module that is not in it."""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import sys
import time
from importlib import metadata
from pathlib import Path
from types import SimpleNamespace
from typing import Dict, List

import numpy as np

import tools.compare_brpc_plantsim as C
from tools.recall_emulator.run_v519 import read_json, sha256, write_bytes, write_json
from tools.recall_explore import common, core
from tools.recall_nine import runner as R
from tools.recall_refit.run_v520 import versions

from . import kernel as K
from . import laws as L
from . import memory as M
from . import paper as P
from . import report as RE
from . import scores as X
from . import streams as S
from .streams import fail

ROOT = Path(__file__).resolve().parents[2]
STUDY, VERSION, SPEC, DIR = "v525", "v5.25 remembered discrepancy", "docs/notes/v525_spec.md", "figs/recall/s25"
LAUNCHER, FOLDERS = "figs/recall/logs/s25_v525_run.sh", ("figs/recall",)
PARTS, TEXT = ("preflight", "ours", "paper", "report"), "tables.md"
OWN = tuple(f"tools/recall_memory/{f}.py" for f in ("__init__", "streams", "kernel", "laws", "memory", "paper", "scores", "report", "run_v525"))
FILTER = tuple(f"tools/recall_compare/{f}.py" for f in ("__init__", "emulators", "particles"))          # v5.22's filter and nothing else of its package
CODE = (*OWN, *FILTER, "tools/compare_brpc_plantsim.py", *R.CODE)
COMMITTED = ("calib", "tools/recall_memory", *FILTER, "tools/compare_brpc_plantsim.py", *(f"tools/{p}" for p in R.MODULES), LAUNCHER, SPEC, *core.DATA)
SETTINGS = dict(seeds=dict(type=int, nargs="+"), splits=dict(type=int))
SAVED = {"R4": 18, "R20": 9}                             # streams of s13 with the paper's methods, for every configuration
FIELDS = ("point", "low", "high")


# ------------------------------------------------------------------------------------------------------------ the launch
def plan(given: dict, real: bool) -> dict:
    """The streams of a launch (module text)."""
    if real:
        if given:
            fail("the study takes no settings")
        return dict(streams=[list(u) for u in S.units(True)])
    seeds, splits = given.get("seeds") or [], given.get("splits") or 0
    if not seeds or len(set(seeds)) != len(seeds) or any(s not in S.DEVELOPMENT["seeds"] for s in seeds) or not 1 <= splits <= S.SPLITS:
        fail(f"a development launch needs --seeds from {S.DEVELOPMENT['seeds'][0]} to {S.DEVELOPMENT['seeds'][-1]}, none twice, and --splits from 1 to {S.SPLITS}")
    return dict(streams=[list(u) for u in S.units(False, splits) if u.seed in seeds])


def units(p: dict) -> List[S.Unit]:
    return [S.Unit(*u) for u in p["streams"]]


def jobs(part: str, p: dict) -> List[str]:
    """The names of a part's jobs (module text)."""
    if part == "ours":
        return [f"ours_{u.name}" for u in units(p)]
    return [f"{m}_{u.name}" for u in units(p) for m in ("RRA", "B-E", "C-E")] if part == "paper" else [part]


def unit_of(name: str, p: dict) -> tuple:
    """(what, stream) of a job of the parts ours and paper."""
    what, rest = name.split("_", 1)
    (u,) = [u for u in units(p) if u.name == rest]
    return what, u


def check_launch(out, real: bool) -> None:
    """The kind of the launch and its folder (module text)."""
    if not real:
        if any(common.in_folder(out, str(ROOT / d)) for d in FOLDERS):
            fail(f"a development run may not write to {FOLDERS[0]} or inside it")
        return
    if os.path.realpath(out) != os.path.realpath(ROOT / DIR):
        fail(f"the study writes to {DIR} only")
    bad = R.uncommitted(ROOT, COMMITTED)
    if bad:
        fail("the study runs only from committed files: " + "; ".join(bad[:6]) + " ..." * (len(bad) > 6) + "; a launcher that was only made executable: chmod 644" * any(v.endswith(LAUNCHER) and v.startswith(" M") for v in bad))


# ------------------------------------------------------------------------------------------------------------ the specification
def design() -> dict:
    return dict(kernel=list(K.MODE0), scale=[K.SHAPE, K.SCALE], floor=M.FLOOR2, thin=M.THIN, tails=M.TAILS, arms=M.ARMS, configurations=P.CONFIGURATIONS, width=P.WIDTH, filter=[L.PF.M, L.PF.SHARE],
                limits=X.LIMITS, strata=X.STRATA, copies=S.COPIES, alike=S.alike(), bins=X.BINS, box=K.BOX)


def precheck() -> None:
    """core.precheck (the settings of our filter) and: the code's constants are the specification's."""
    core.precheck()
    c, s, never, l = core.context(), S.STUDY, S.NEVER, X.LIMITS
    step = round(float(c.S["q"]) * float(c.prob.hi[0] - c.prob.lo[0]) / 3.0 * c.prob.err_scale, 4)
    share, box = [100 * l["wrong_share"]], [K.MODE0.l, K.MODE0.rho]
    me = SimpleNamespace(SPEC=str(ROOT / SPEC))
    want = dict(
        streams=[s["seeds"][0], s["seeds"][-1], s["first"], S.SPLITS, s["seeds"][0], S.SPLITS - 1, len(S.units(True)) // len(S.ARMS)], never=[never["seeds"][0], never["seeds"][-1], never["splits"][0], never["splits"][-1]],
        development=[S.DEVELOPMENT["seeds"][0], S.DEVELOPMENT["seeds"][-1], S.DEVELOPMENT["first"], S.DEVELOPMENT["first"] + 3 * S.SPLITS - 1],
        filter=[L.PF.M, L.PF.SHARE, step, c.S["h"], c.prob.sigma_floor, c.S["eps"], c.S["m"], c.S["wflat"], 1 - c.S["wflat"]], kernel=box, scale=[K.SHAPE, math.sqrt(K.SCALE)],
        law=[math.sqrt(K.SCALE), 2 * K.SHAPE], interval=[100 * M.TAILS[0], 100 * M.TAILS[1], M.THIN], check=[math.sqrt(M.FLOOR2)], noise=[0.05, P.NOISE["0.10"]], width=[P.WIDTH],
        one=[l["best"]["R4"], l["best"]["R20"]], two=[l["revisit"]], three=[l["history"]], four=[l["first"]["3"], l["first"]["4"]], five=[l["whole"], *l["one"]], six=[*share, l["wrong"]],
        copies=[v + 1 for v in S.COPIES], alike=[len(S.alike())], grid=[L.POINTS])
    got = R.numbers_in(me, dict(
        streams=r"rebuilt\(arm, seed, split\), stream seeds (\d+)-(\d+), splits (\d+) \+ (\d+) \(seed - (\d+)\) \+ j, j = 0\.\.(\d+): (\d+) streams each",
        never=r"Never stream seeds (\d+)-(\d+) or splits (\d+)-(\d+)\.", development=r"\(development streams: seeds (\d+)-(\d+), splits (\d+)-(\d+)\)",
        filter=r"([\d,]+) particles, redraw share (0\.\d+) with its importance weights, q (0\.\d+) min, h (0\.\d+), noise s_t\^2 = max\((0\.\d+)\^2, smallest SSE / N\), retrieval eps (0\.\d+) over windows of m = (\d+) "
               r"batches, .*? prior (0\.\d+) U \+ (0\.\d+) H",
        kernel=r"l = (0\.\d+), rho = (0\.\d+): one maximum-likelihood fit", scale=r"tau\^2 ~ inverse gamma\((\d+), (0\.\d+)\^2\)", law=r"b_i = (0\.\d+)\^2 \+ r_i' C\^-1 r_i / 2; nu = (\d+) \+ \|D\|",
        interval=r"the (\d+) % and (\d+) % points of the mixture after thinning to (\d+) equally weighted particles", check=r"Borrow the rows H iff S_hist < max\((0\.\d+)\^2, S_sim\)",
        noise=r"noise (0\.\d+) \(published\) and (0\.\d+) \(sigma_eps_s\)", width=r"mean \+- (1\.\d+) sd on the standardised scale",
        one=r"1\. PRED: arm 4 / Best <= (0\.\d+) on R4 and <= (0\.\d+) on R20", two=r"2\. REV: arm 4 / Best <= (0\.\d+)", three=r"3\. REV: arm 4 / arm 1 <= (0\.\d+)",
        four=r"4\. FIRST: arm 3 / arm 1 <= (1\.\d+) and arm 4 / arm 1 <= (1\.\d+)", five=r"5\. ALL: arm 4 / arm 1 <= (1\.\d+), and N1: arm 4 / arm 1 within (0\.\d+)-(1\.\d+)",
        six=r"6\. W accepted in at most (0\.\d+) % of its batches, and W / arm 1 <= (1\.\d+) on PRED", copies=r"rows t = (\d+) and t = (\d+) are the same observation", alike=r"; (\d+) rows share an input vector",
        grid=r"theta laws from the ([\d,]+)-point grid"))
    R.compare(me, want, got)
    if P.CONFIGURATIONS != tuple(f"{m} {v}" for m in ("B-E", "C-E", "RRA") for v in ("0.05", "0.10")) or X.ENDS != ("1", "2", "3") or X.REPAIR != ("4", "5", "6"):
        fail(f"the constants are not those of {SPEC}: configurations or the roles of the readings")


# ------------------------------------------------------------------------------------------------------------ manifest
def s13(*names: str) -> str:
    """One digest over s13's records of the paper's methods whose names begin so, after brpc_ or sigma_."""
    files = sorted(f for a in names for part in ("brpc", "sigma") for f in (ROOT / P.S13).glob(f"{part}_{a}_*.json"))
    return hashlib.sha256("".join(f"{p.name} {sha256(p)}\n" for p in files).encode()).hexdigest()


def basis(given: dict, real: bool) -> dict:
    """What a record depends on; key = its digest."""
    libs = {k: metadata.version(k) for k in ("gpytorch", "linear-operator")}
    code = {**{p: sha256(ROOT / p) for p in (*CODE, LAUNCHER)}, "calib/**/*.py": R.code()["calib/**/*.py"]}
    b = json.loads(json.dumps(dict(study=STUDY, development=not real, given=given, seeds=plan(given, real), source={}, design=design(), versions=dict(versions(), **libs), code=code,
                                   data=dict(R.data(), **{f"{P.S13}, the paper's stream": s13("PAPER")}, **({f"{P.S13}, R4 and R20": s13(*S.ARMS)} if real else {})), specs={SPEC: sha256(ROOT / SPEC)})))
    return dict(b, key=hashlib.sha256(json.dumps(b, sort_keys=True).encode()).hexdigest())


def make_manifest(out, given: dict, real: bool) -> dict:
    """Writes the manifest, or checks that the one there is this launch's.  A folder that holds results without a manifest is refused: nobody could say with what code they were made."""
    left = sorted(p.name for p in Path(out).glob("*") if p.suffix in (".json", ".txt", ".md"))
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


def unlisted() -> List[str]:
    """Repository modules this process has imported and the manifest does not hold."""
    return [p for p in R.unlisted() if p not in CODE]


# ------------------------------------------------------------------------------------------------------------ the records
def clean(x):
    """For JSON: numbers that are none become null."""
    if isinstance(x, dict):
        return {str(k): clean(v) for k, v in x.items()}
    if isinstance(x, (list, tuple, np.ndarray)):
        return [clean(v) for v in x]
    x = x.item() if isinstance(x, np.generic) else x
    return None if isinstance(x, float) and not math.isfinite(x) else x


def numbers(x) -> np.ndarray:
    return np.array([math.nan if v is None else v for v in x], float)


def about(s) -> dict:
    """The stream and its forecast rows: what every record of the stream holds.  level and revisit are for the scores alone."""
    rows, n = np.concatenate(s.rows[1:]), [len(r) for r in s.rows[1:]]
    of = lambda v: np.repeat(np.asarray(v)[1:], n)
    return clean(dict(unit=list(s.unit), digest=C.digest(s.st), segments=[list(v) for v in s.segments], row=rows, batch=of(np.arange(len(s.rows))), n=of(s.n), segment=of(s.seg),
                      revisit=np.array(s.truth.revisit)[of(s.seg)], level=np.array(S.LEVELS)[np.array(s.truth.level)[of(s.seg)]], response=s.raw[rows], response_s=s.y[rows]))


def written(raw: np.ndarray, std: np.ndarray) -> dict:
    """Forecast and ends of the interval, raw NetRevenue and standardised (_s)."""
    return clean({**dict(zip(FIELDS, raw)), **dict(zip((f"{k}_s" for k in FIELDS), std))})


def read(r: dict) -> tuple:
    return tuple(np.vstack([numbers(r[f"{k}{tail}"]) for k in FIELDS]) for tail in ("", "_s"))


def preflight_job(name: str, out, m: dict) -> dict:
    return dict(identical_to_s13=P.preflight())


def ours_job(name: str, out, m: dict) -> dict:
    s = S.make(unit_of(name, m["seeds"])[1], not m["development"])
    laws = L.run(s)
    a = M.run(s, laws)
    return dict(about(s), forecasts={k: written(a.raw[k], a.values[k]) for k in M.ARMS}, gates=clean(a.gates), labels=clean(a.labels), fit=clean(a.fit), failed=a.failed, kinds=s.truth.revisit,
                levels=[S.LEVELS[v] for v in s.truth.level], theta=clean(laws.theta), truth=clean(s.truth.theta), seconds=dict(filters=laws.seconds, forecasts=a.seconds))


def paper_job(name: str, out, m: dict) -> dict:
    method, u = unit_of(name, m["seeds"])
    s, runs = S.make(u, not m["development"]), {}
    for noise in P.NOISE:
        r = P.run(s, method, noise)
        same = P.same_as_saved(s, method, noise, r["theta"]) if not m["development"] else False
        runs[f"{method} {noise}"] = dict(written(r["raw"], r["std"]), sd=clean(r["sd"]), theta=clean(r["theta"]), runner=r["runner"], same_as_s13=same, seconds=r["seconds"])
    return dict(about(s), method=method, runs=runs)


def own_record(out, name: str, m: dict) -> dict:
    """The record of a finished job of this launch."""
    r = read_json(Path(out) / f"{name}.json")
    bad = [k for k, v in dict(name=name, manifest=m["key"], development=m["development"], version=VERSION).items() if r.get(k) != v]
    if bad:
        fail(f"{name}.json is not that job of this launch ({', '.join(bad)})")
    return r


def as_runner(q, runs: dict) -> None:
    """Our three measures on all rows, the copies in, are what the paper's runner writes for its own runs."""
    v = X.one(q, tuple(runs), "copies in")
    for c, r in runs.items():
        got = [v[k]["ALL"][c] for k in X.MEASURES]
        if not np.allclose(got, [r["runner"][k] for k in ("y_pointwise_rmse", "y_rmse", "y_rel_rmse")], rtol=1e-9, atol=0):
            fail(f"{c} on {q.unit.name}: our measures are not the runner's")


def gathered(out, u: S.Unit, m: dict) -> SimpleNamespace:
    """One stream with all methods, from its four records; each is checked against the stream, made again."""
    want, recs = about(S.make(u, not m["development"])), {w: own_record(out, f"{w}_{u.name}", m) for w in ("ours", *P.METHODS)}
    for w, r in recs.items():
        bad = [k for k, v in want.items() if r.get(k) != v]
        if bad:
            fail(f"{w}_{u.name} is not on its stream ({', '.join(bad)})")
    runs = {c: v for w in P.METHODS for c, v in recs[w]["runs"].items()}
    if tuple(runs) != P.CONFIGURATIONS or tuple(recs["ours"]["forecasts"]) != tuple(M.ARMS):
        fail(f"{u.name}: not the methods of the design")
    both = {k: read(v) for k, v in {**recs["ours"]["forecasts"], **runs}.items()}
    if any(v.shape != (3, len(want["row"])) for pair in both.values() for v in pair):
        fail(f"{u.name}: not one forecast per row")
    ours = recs["ours"]
    q = SimpleNamespace(unit=u, **{k: np.array(want[k]) for k in ("row", "batch", "n", "segment", "revisit", "level")}, y=np.array(want["response"]), y_s=np.array(want["response_s"]),
                        raw={k: v[0] for k, v in both.items()}, std={k: v[1] for k, v in both.items()}, gates=ours["gates"], labels=ours["labels"], kinds=ours["kinds"], levels=ours["levels"], fit=ours["fit"], failed=ours["failed"],
                        same={c: v["same_as_s13"] for c, v in runs.items()}, seconds={"ours": sum(ours["seconds"].values()), **{c: v["seconds"] for c, v in runs.items()}})
    as_runner(q, runs)
    return q


def report_job(name: str, out, m: dict) -> dict:
    qs = {a: [gathered(out, u, m) for u in units(m["seeds"]) if u.arm == a] for a in S.ARMS}
    same = {a: {c: sum(q.same[c] for q in v) for c in P.CONFIGURATIONS} for a, v in qs.items()}
    if not m["development"] and same != {a: dict.fromkeys(P.CONFIGURATIONS, k) for a, k in SAVED.items()}:
        fail(f"not every saved run of s13 was compared: {same}")
    types = {a: X.tables(v) for a, v in qs.items()}
    rows = X.conditions(types)
    v = X.verdict(rows)
    times = {a: {k: float(np.mean([q.seconds[k] for q in x])) for k in ("ours", *P.CONFIGURATIONS)} for a, x in qs.items()}
    info = {"commit": m["commit"], "manifest": m["key"], "specification": f"sha256 {m['specs'][SPEC]}", "data": "; ".join(f"{k} {d[:16]}" for k, d in m["data"].items()),
            "code": f"{len(m['code'])} digests in manifest.json, all together {hashlib.sha256(json.dumps(m['code'], sort_keys=True).encode()).hexdigest()}",
            "streams": "; ".join(f"{a} " + " ".join(f"{q.unit.seed}:{q.unit.split}" for q in x) for a, x in qs.items()),
            "pre-flight": "theta of " + ", ".join(own_record(out, "preflight", m)["identical_to_s13"]) + " on the paper's own stream, particle seed 0, is that of s13's records, bit for bit",
            "theta trajectories of the paper's methods that are s13's saved ones, number for number": ", ".join(f"{a} {sum(x.values())} runs" for a, x in same.items())}
    text = RE.report(types, rows, v, info, times, m["development"])
    keep = lambda t: dict(units=[list(u) for u in t.units], values=t.values, standardised=t.std, own_kernel=t.late, failed=t.failed, best=t.best, share=t.share, by_n=t.by_n, coverage=t.coverage, gates=t.gates)
    return dict(readings=clean(rows), verdict=v, types={a: clean(keep(t)) for a, t in types.items()}, times=times, same_as_s13=same, text=hashlib.sha256(text.encode()).hexdigest(), markdown=text)


JOBS = dict(preflight=preflight_job, ours=ours_job, paper=paper_job, report=report_job)


# ------------------------------------------------------------------------------------------------------------ the command line
def job(name: str, out, real: bool) -> dict:
    import torch
    torch.set_num_threads(1)
    t0, m = time.perf_counter(), read_manifest(out, real)
    part = next((p for p in PARTS if name in jobs(p, m["seeds"])), None) or fail(f"{name}: not a job of this launch")
    before = PARTS[:PARTS.index(part)]
    miss = [n for p in before for n in jobs(p, m["seeds"]) if not (Path(out) / f"{n}.json").is_file()]
    if miss:
        fail(f"{part} comes after {', '.join(before)}: {len(miss)} jobs are not there yet ({' '.join(miss[:4])}" + " ..." * (len(miss) > 4) + ")")
    if part == "report":                                 # an earlier text does not outlive the start of a new one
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
    sub.add_parser("preflight")
    a = ap.parse_args(argv)
    if a.cmd == "precheck":
        precheck()
    elif a.cmd == "preflight":
        import torch
        torch.set_num_threads(1)
        for c, r in P.preflight().items():
            print(f"{c}: theta of all {r['batches']} batches of the paper's own stream is that of s13's record, bit for bit ({r['seconds']:.0f} s)")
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
        print(f"{VERSION}: {a.name}, {rec['job_seconds']:.1f} s")                 # never a result
    return 0


if __name__ == "__main__":
    sys.exit(main())
