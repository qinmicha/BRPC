"""The runner of v5.49 (docs/notes/v549_spec.md, binding), v5.48's (tools/recall_rivals/run_v548.py).  Its functions run here under this module's names (the last lines): what is written below replaces v5.48's, everything else
is the same code.

    python -m tools.recall_map.run_v549 manifest --out FOLDER (--study | [--streams N --cells 3r0,Dr97 --batches N])
    python -m tools.recall_map.run_v549 jobs PART --out FOLDER [--missing]
    python -m tools.recall_map.run_v549 run JOB --out FOLDER [--study]
    python -m tools.recall_map.run_v549 precheck

PARTS: levels, every stream of a seed is built once, FOLDER/known keeps what is true of the queue's products; test; report."""
from __future__ import annotations

import re
import sys
import types
from types import SimpleNamespace

from tools.recall_pop import pop
from tools.recall_queue import network, simulator
from tools.recall_rivals import models
from tools.recall_rivals import run_v548 as V48
from tools.recall_rivals.run_v548 import R, U42, own
from tools.recall_several import streams as S5
from tools.recall_switch import switch

from . import arms as A
from . import fail, readings                                                    # noqa: F401
from . import streams as S

ROOT = V48.ROOT
VERSION, SPEC, DIR, LAUNCHER = "v5.49", "docs/notes/v549_spec.md", "figs/recall/s49", "figs/recall/logs/s49_v549_run.sh"
RUNS = tuple(f"tools/recall_map/{m}.py" for m in ("__init__", "streams", "arms", "run_v549"))
SUMMARY = ("tools/recall_map/readings.py", "tools/recall_map/report.py", "tools/recall_direct/report.py")
imported = lambda: [f for f in own(V48.V43.imported)() if not f.startswith("tools/recall_map/")]
USED = tuple(sorted({*imported(), *V48.V43.RUNS, *V48.RUNS, "tools/recall_queue/queue.c", *V48.V43.SUMMARY[:1]}))
COMMITTED = tuple(dict.fromkeys(("calib", "tools/recall_map", *sorted({"/".join(f.split("/")[:2]) for f in USED}), LAUNCHER, SPEC)))


def constants() -> dict:
    return dict(cells={c: list(v) for c, v in S.CELLS.items()}, arms={a: list(v) for a, v in {**A.ARMS, **A.CONTROLS}.items()}, controls=list(A.WHERE), gammas=models.GAMMAS.tolist(), hazard=[switch.ONE, switch.FIRST], most=switch.MOST, size={f: list(z["ordinary"]) for f, z in A.SIZE.items()}, repetitions=A.REPETITIONS, filter=A.Settings()._asdict(), least=pop.LEAST,
                streams=[S.TAG, S.REGIMES, S.LENGTH, S.ROWS, S.INPUTS, S.WAVES, S5.SHARE, S5.TOTAL, S5.COSINES, S5.THETA_LENGTH, A.NOISE], queue=[network.SCV["D"], simulator.UNIT["D"], list(simulator.LOWEST), list(simulator.HIGHEST), simulator.RATES, simulator.WARM, simulator.LENGTH])


def precheck() -> None:
    me, plan, n, pair = SimpleNamespace(SPEC=str(ROOT / SPEC)), launch({}, True), r"(\d+(?:\.\d+)?)", r"(\d+)-(\d+)"
    want = dict(plan=[S.REGIMES, S.LENGTH, S.ROWS, S.REGIMES - 1], rho=S.RHO, test=[S.STREAMS, *(x for f in S.DIMENSION for x in (S.SEEDS[f][0], S.SEEDS[f][-1]))], trial=[S.TRIAL[0], S.TRIAL[-1]], runs=[A.REPETITIONS], controls=A.WHERE, shape=[readings.TOP, readings.BESIDE[0], readings.TOP, readings.BESIDE[1]], error=[S5.TOTAL, S5.SHARE], noise=[A.NOISE], limits=[c.limit for c in readings.CLAIMS] + [readings.LOSS], jobs=[len(jobs(p, plan)) for p in ("levels", "test")])
    got = R.numbers_in(me, dict(plan=r"(\d+) regimes x (\d+) batches x (\d+) rows, (\d+) changes", rho=rf"rho = {n}, {n}, {n}, {n}", test=rf"Test: (\d+) streams a cell, {pair} for 3, {pair} for 5, {pair} for D", trial=r"Development: (\d+)-(\d+)", runs=r"(\d+) runs an arm", controls=rf"Controls, at rho {n} and {n} alone", shape=rf"the gain at rho {n} over that at {n}, and at {n} over that at {n}", error=rf"mean square {n}, a share {n} of it constant", noise=rf"noise sd {n}",
                limits=rf"(?s)\(1\) .*?upper end below {n}.*?\(2\) .*?upper end below {n}.*?\(3\) .*?upper end below {n}.*?whole interval lies above {n}", jobs=r"(\d+) jobs of levels, (\d+) test jobs"))
    R.compare(me, {k: [float(x) for x in v] for k, v in want.items()}, got)


def used() -> dict:
    """v5.42's search for earlier uses of a seed, with the numbers 52030-52099 and 52210-52299, in which this study's seeds lie, and development's.  The rest of the block has been used.  A number followed by eight hexadecimal digits is part of a digest, no seed."""
    turn = lambda p: re.compile(p.pattern.replace(r"44(?:[0-3]\d\d", r"52(?:(?:0[3-9]|2[1-9])\d").replace(r"(?!\d)", r"(?!\d|[0-9a-f]{8})"), p.flags)
    return own(U42.used, NAME=turn(U42.NAME), RECORD=turn(U42.RECORD), CODE=turn(U42.CODE), OWN=("tools/recall_map", SPEC, LAUNCHER, LAUNCHER[:-2] + "log", DIR))()


for _k, _v in list(vars(V48).items()):
    if _k not in globals():
        if isinstance(_v, types.FunctionType) and _v.__globals__ is vars(V48):
            _f = types.FunctionType(_v.__code__, globals(), _v.__name__, _v.__defaults__, _v.__closure__)
            _f.__kwdefaults__ = _v.__kwdefaults__
            _v = _f
        globals()[_k] = _v

if __name__ == "__main__":
    sys.exit(main())
