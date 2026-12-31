"""The runner of v5.46 (docs/notes/v546_spec.md, binding), v5.43's (tools/recall_direct/run_v543.py) with this study's streams, arms and choice.  Its functions run here under this module's names (the last lines): what
is written below replaces v5.43's, everything else is the same code.

    python -m tools.recall_pop.run_v546 manifest --out FOLDER (--study | [--streams N --choice N --cells Ac0,Dc0 --batches N])
    python -m tools.recall_pop.run_v546 jobs PART --out FOLDER [--missing]
    python -m tools.recall_pop.run_v546 run JOB --out FOLDER [--study]
    python -m tools.recall_pop.run_v546 precheck

PARTS: levels, walk0, list1, walk1 .. list4, walk4, pick, test, report, as there.  FOLDER/known keeps which thetas are identified and what is true of the queue's products."""
from __future__ import annotations

import hashlib
import json
import re
import sys
import types
from importlib import metadata
from pathlib import Path
from types import SimpleNamespace

from tools.recall_direct import run_v543 as V43
from tools.recall_direct.run_v543 import R, U42, V40, own, read_json, screened, sha256, versions, wide, write_json
from tools.recall_queue import network, simulator, walk

from . import arms as A
from . import fail, pop, readings
from . import streams as S

ROOT = V43.ROOT
VERSION, SPEC, DIR, LAUNCHER = "v5.46", "docs/notes/v546_spec.md", "figs/recall/s46", "figs/recall/logs/s46_v546_run.sh"
RUNS = tuple(f"tools/recall_pop/{m}.py" for m in ("__init__", "streams", "pop", "rival", "arms", "run_v546"))
SUMMARY = ("tools/recall_pop/readings.py", "tools/recall_pop/report.py", "tools/recall_direct/report.py")
CHOSEN = "figs/recall/s43/pick.json"                     # v5.43's choice of BRPC's configurations, for the uniform cells of A and B
K1 = ("figs/recall/s45/manifest.json", "figs/recall/s45/report.json")          # v5.45: K1 is read from its report
FROM = dict(Au0="A0", Au10="A10", Bu0="B0", Bu10="B10")  # a cell -> v5.43's
SAME = dict(Du0="Dc0", Du10="Dc10", Ah0="Ac0", Bh0="Bc0", Am0="Ac0", Bm0="Bc0")          # a cell -> one that is tuned here; BRPC does not run in Am0, Bm0
KINDS = dict(ordinary="runs")
imported = lambda: [f for f in own(V43.imported)() if not f.startswith("tools/recall_pop/")]
USED = tuple(sorted({*imported(), *V43.RUNS, "tools/recall_queue/queue.c", *V43.SUMMARY[:1]}))
COMMITTED = tuple(dict.fromkeys(("calib", "tools/recall_pop", *sorted({"/".join(f.split("/")[:2]) for f in USED}), CHOSEN, LAUNCHER, SPEC)))


def constants() -> dict:
    return dict(cells={c: list(v) for c, v in S.CELLS.items()}, arms={c: A.arms(c) for c in S.CELLS}, times={a: A.times(a) for a in (*A.ARMS, A.HALF)}, setting=[A.GOES, A.STICKS], size={f: list(z["ordinary"]) for f, z in A.SIZE.items()}, repetitions=A.REPETITIONS, filter=A.Settings()._asdict(), least=pop.LEAST,
                streams=[S.LEVELS, S.VISITS, S.LENGTH, S.ROWS, S.SPREAD, S.BETWEEN, S.CENTRE, S.PATIENCE, S.MOVE, S.FEW, list(S.S5.INSIDE), S.S5.APART, A.NOISE], queue=[network.SCV["D"], simulator.UNIT["D"], list(simulator.LOWEST), list(simulator.HIGHEST), simulator.RATES, simulator.WARM, simulator.LENGTH],
                start=A.START, rounds=[walk.FULL, walk.ROUNDS], centres=[wide.CENTRES, wide.CLOSE], ladders=walk.LADDERS, outside=A.OUTSIDE, given=[FROM, SAME], again=A.A40.AGAIN)


def precheck() -> None:
    me, plan, n = SimpleNamespace(SPEC=str(ROOT / SPEC)), launch({}, True), r"(\d+(?:\.\d+)?)"
    ends = lambda v: [x for f in "ABD" for x in (v[f][0], v[f][-1])]
    want = dict(plan=[S.REGIMES, S.LENGTH, S.ROWS, S.CHANGES], spread=[S.SPREAD / S.BOX], test=[S.STREAMS, *ends(S.SEEDS)], choice=[S.CHOSEN, *ends(S.CHOICE)], trial=[S.TRIAL[0], S.TRIAL[-1]], runs=[A.REPETITIONS], half=[A.times(A.HALF)], few=[S.FEW], moved=[S.MOVE, S.REGIMES - S.MOVE], inside=[*S.S5.INSIDE, S.S5.APART],
                start=[len(A.START), walk.FULL, walk.ROUNDS], jobs=[len(jobs(p, plan)) for p in ("levels", "walk0", "test")],
                limits=[readings.STEPS[0][1][0].most, readings.STEPS[1][1][0].upper, readings.STEPS[2][1][0].upper, readings.STEPS[3][1][0].upper, readings.STEPS[4][1][0].upper], loss=[readings.LOSS], kill=[readings.STEPS[1][1][0].upper, readings.STEPS[4][1][0].upper])
    pair, most = r"(\d+)-(\d+)", rf"at most {n}"
    got = R.numbers_in(me, dict(plan=r"(\d+) regimes x (\d+) batches x (\d+) rows, (\d+) changes", spread=rf"sd {n} of the box's side", test=rf"Test: (\d+) streams a cell, \d+ in Am0 and Bm0 \(the first ones\), {pair} for A, {pair} for B, {pair} for D", choice=rf"For BRPC's choice: (\d+) streams a cell, {pair}, {pair}, {pair}",
                trial=r"Development: (\d+)-(\d+)", runs=r"(\d+) ordinary runs", half=r"`POP half`\*\*, (\d+) run", few=r"(\d+) in Am0 and Bm0", moved=r"(\d+) regimes from one, then (\d+) from the other", inside=rf"(?s)uniform on {n} to {n} of the box.*?nearer than {n} to an earlier one", start=r"(\d+) configurations, then (\d+) rounds .* at most (\d+) rounds", jobs=r"(\d+) jobs of levels, (\d+) a round of the choice, (\d+) test jobs",
                limits=rf"(?s)\(1\) .*? {most}.*?\(2\) .*? {most}.*?\(3\) .*? {most}.*?\(4\) .*? {most}.*?\(5\) .*? {most}", loss=rf"any cell's whole interval lies above {n}\.", kill=rf"mean over u is above {n} or over h above {n},"))
    R.compare(me, {k: [float(x) for x in v] for k, v in want.items()}, got)


def used() -> dict:
    """v5.42's search for earlier uses of a seed, with these numbers.  A number followed by eight hexadecimal digits is part of a digest, no seed: one in calib/recall/test_theta_gate_v42.py holds 49025."""
    turn = lambda p: re.compile(p.pattern.replace("44(?:[0-3]", "49(?:[0-3]").replace(r"(?!\d)", r"(?!\d|[0-9a-f]{8})"), p.flags)
    return own(U42.used, NAME=turn(U42.NAME), RECORD=turn(U42.RECORD), CODE=turn(U42.CODE), OWN=("tools/recall_pop", SPEC, LAUNCHER, LAUNCHER[:-2] + "log", DIR))()


def k1(root=ROOT) -> dict:
    """Kill rule K1, from v5.45's report of its study: `SW pop` better than SW in Dnew and Enew, on ALL, against the projection.  Refuses the study otherwise; else what the manifest records."""
    m, r = (read_json(Path(root) / p) if (Path(root) / p).is_file() else None for p in K1)
    if m is None or r is None:
        fail(f"K1 cannot be read: {' or '.join(K1)} is missing")
    if m.get("study") != "v5.45" or m.get("development") is not False:
        fail(f"K1 cannot be read: {K1[0]} is not that of v5.45's study")
    seen = {c: r["comparisons"][f"{c} | ALL | SW pop"] for c in ("Dnew", "Enew")}          # SW / SW pop
    better = [c for c, g in seen.items() if g["word"] == "WORSE" and g["ordinary"]["low"] is not None and g["ordinary"]["low"] > 1.0]
    if len(better) < 2:
        fail(f"K1: `SW pop` is shown better than SW in {', '.join(better) or 'neither'} of Dnew and Enew, not in both; " + "; ".join(f"SW / SW pop in {c} {g['ordinary']}" for c, g in seen.items()))
    return dict(files={p: sha256(Path(root) / p) for p in K1}, ratios={c: g["ordinary"] for c, g in seen.items()})


def make_manifest(out, given: dict, real: bool) -> dict:
    """v5.43's, for the study behind K1."""
    old = (Path(out) / "manifest.json").is_file()
    seen = k1() if real and not old else None
    m = _make(out, given, real)
    if real and old and "k1" not in m:
        fail(f"{out}/manifest.json does not record K1: a launch was cut off while it was written; delete it if no job has run")
    if seen:
        m.update(k1=seen)
        write_json(Path(out) / "manifest.json", m)
    return m


def basis(given: dict, real: bool) -> dict:
    libs, plan = {k: metadata.version(k) for k in ("gpytorch", "linear-operator")}, launch(given, real)
    code = {"calib/**/*.py": R.code()["calib/**/*.py"], **{p: sha256(ROOT / p) for p in (*RUNS, *USED)}}
    b = json.loads(json.dumps(dict(study=VERSION, development=not real, given=given, plan=plan, constants=constants(), versions=dict(versions(), **libs), code=code, records={CHOSEN: sha256(ROOT / CHOSEN)})))
    return dict(b, key=hashlib.sha256(json.dumps(b, sort_keys=True).encode()).hexdigest())


def stream(u: S.Unit, out, plan: dict, real: bool):
    known = Path(out) / "known"
    return S.cut(S.make(u, real, str(known)) if S.CELLS[u.cell].family == "D" else screened.make(S, u, known, real), plan["batches"])


def picked(out, m: dict) -> dict:
    """{cell: walk.picked()}; ends: what keeps a choice from lying inside the list; source: where it was chosen."""
    mine, old = tables(out, m, walk.ROUNDS), read_json(ROOT / CHOSEN)
    cells = {c: walk.picked(t) for c, t in mine.items()}
    ends = {c: walk.inside(V40.config_of(t["winner"]), mine[c]) for c, t in cells.items()}
    source = {c: "here" for c in cells}
    for c, s in SAME.items():
        if s in cells:
            cells[c], ends[c], source[c] = cells[s], ends[s], f"{s}, not tuned for this cell"
    for c, s in FROM.items():
        cells[c], ends[c], source[c] = old["cells"][s], old["ends"][s], f"{f'v5.43, {s}' if old['source'][s] == 'here' else old['source'][s]}, 10 batches a regime"
    return dict(cells=cells, ends=ends, source=source, tried={c: len(t) for c, t in mine.items()})


MAKERS = dict({f"list{k}": lambda out, m, k=k: listed(out, m, k) for k in range(1, walk.ROUNDS + 1)}, pick=picked)


for _k, _v in list(vars(V43).items()):
    if _k not in globals():
        if isinstance(_v, types.FunctionType) and _v.__module__ == V43.__name__:
            _f = types.FunctionType(_v.__code__, globals(), _v.__name__, _v.__defaults__, _v.__closure__)
            _f.__kwdefaults__ = _v.__kwdefaults__
            _v = _f
        globals()[_k] = _v
_make = types.FunctionType(V43.make_manifest.__code__, globals(), "_make")

if __name__ == "__main__":
    sys.exit(main())
