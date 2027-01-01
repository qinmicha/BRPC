"""The runner of v5.50 (docs/notes/v550_spec.md, binding), v5.48's (tools/recall_rivals/run_v548.py).  Its functions run here under this module's names (the last lines): what is written below replaces v5.48's, everything else
is the same code.

    python -m tools.recall_final.run_v550 manifest --out FOLDER (--study | [--streams N --cells Ac10,Ds30 --batches N])
    python -m tools.recall_final.run_v550 jobs PART --out FOLDER [--missing]
    python -m tools.recall_final.run_v550 run JOB --out FOLDER [--study]
    python -m tools.recall_final.run_v550 precheck

PARTS: levels, every stream of a seed is built once, FOLDER/known keeps which thetas are identified and what is true of the queue's products; test; report.  Nothing is tuned: BRPC's configurations are v5.47's, a record whose
digest is in the key."""
from __future__ import annotations

import hashlib
import json
import re
import sys
import types
from types import SimpleNamespace

from tools.recall_forecast import run_v547 as V47
from tools.recall_pop import pop
from tools.recall_pop import streams as S46
from tools.recall_queue import network, simulator
from tools.recall_queue import streams as S45
from tools.recall_rivals import models
from tools.recall_rivals import run_v548 as V48
from tools.recall_rivals.run_v548 import R, U42, own, sha256
from tools.recall_switch import switch

from . import arms as A
from . import fail, readings
from . import streams as S

ROOT = V48.ROOT
VERSION, SPEC, DIR, LAUNCHER = "v5.50", "docs/notes/v550_spec.md", "figs/recall/s50", "figs/recall/logs/s50_v550_run.sh"
RUNS = tuple(f"tools/recall_final/{m}.py" for m in ("__init__", "streams", "arms", "run_v550"))
SUMMARY = ("tools/recall_final/readings.py", "tools/recall_final/report.py", "tools/recall_direct/report.py")
imported = lambda: [f for f in own(V48.V43.imported)() if not f.startswith("tools/recall_final/")]
USED = tuple(sorted({*imported(), *V48.V43.RUNS, *V48.RUNS, *V47.RUNS, "tools/recall_queue/queue.c", *V48.V43.SUMMARY[:1]}))
COMMITTED = tuple(dict.fromkeys(("calib", "tools/recall_final", *sorted({"/".join(f.split("/")[:2]) for f in USED}), LAUNCHER, SPEC, A.CHOSEN)))


def constants() -> dict:
    f = A.F47
    return dict(cells={c: [*v, list(A.arms(c)), A.times(c)] for c, v in S.CELLS.items()}, order={k: list(v) for k, v in S.ROUND.items()}, arms={a: list(v) for a, v in A.ARMS.items()}, gammas=models.GAMMAS.tolist(), grid=switch.GRID, hazard=[switch.ONE, switch.FIRST], most=switch.MOST, size={k: list(z["ordinary"]) for k, z in A.SIZE.items()},
                filter=A.Settings()._asdict(), least=pop.LEAST, parts=[f.KNOWN, f.NEW, A.A47.rival.COMPONENTS, A.A47.rival.FRESH, A.scores.TAIL], streams=[S46.LENGTH, S46.ROWS, S46.SPREAD, S46.BETWEEN, S46.CENTRE, S46.PATIENCE, list(S46.S5.INSIDE), S46.S5.APART, A.NOISE],
                queue=[S45.PRODUCTS, S45.VISITS, S45.LENGTH, S45.ROWS, S45.NEAR, S45.RANGE, network.SCV, simulator.UNIT, list(simulator.LOWEST), list(simulator.HIGHEST), simulator.RATES, simulator.WARM, simulator.LENGTH], outside=A.A47.OUTSIDE, again=A.A47.A40.AGAIN)


def precheck() -> None:
    me, plan, n, pair = SimpleNamespace(SPEC=str(ROOT / SPEC)), launch({}, True), r"(\d+(?:\.\d+)?)", r"(\d+)-(\d+)"
    b = S.ROUND["r30"]
    (_, same), _, (_, harm), (_, ahead), (_, reuse) = readings.CLAIMS
    want = dict(plan=[S46.REGIMES, S46.LENGTH, S46.ROWS], queue=[S45.REGIMES, S45.LENGTH, S45.ROWS], long=[b.regimes, b.products, b.rounds], test=[S.STREAMS, *(x for f in "ABDQE" for x in (S.SEEDS[f][0], S.SEEDS[f][-1]))], trial=[S.TRIAL[0], S.TRIAL[-1]], runs=[A.REPETITIONS, A.FEWER],
                groups=[len(readings.GROUPS)], limits=[same[0].upper, harm[0].upper, harm[1].upper, ahead[2].upper, reuse[0].most, reuse[1].upper, readings.LOSS], jobs=[len(jobs(p, plan)) for p in ("levels", "test")])
    got = R.numbers_in(me, dict(plan=r"v5\.46's builder: (\d+) regimes x (\d+) batches x (\d+) rows", queue=r"v5\.45's queue: (\d+) regimes x (\d+) batches x (\d+) rows", long=r"(\d+) regimes, (\d+) products, (\d+) rounds",
                test=rf"Test: (\d+) streams a cell, {pair} for A, {pair} for B, {pair} for D, {pair} for Dret and Dnew, {pair} for E", trial=r"Development: (\d+)-(\d+)", runs=r"(\d+) runs an arm in c0 and c10, (\d+) elsewhere", groups=r"each of (\d+) groups",
                limits=rf"(?s)\(1\) .*?upper end at most {n}.*?\(3\) .*?upper end at most {n}.*?upper end at most {n}.*?\(4\) .*?upper end at most {n}.*?\(5\) .*?ratio at most {n}.*?upper end at most {n}.*?whole interval lies above {n}", jobs=r"(\d+) jobs of levels, (\d+) test jobs"))
    R.compare(me, {k: [float(x) for x in v] for k, v in want.items()}, got)


def used() -> dict:
    """v5.42's search for earlier uses of a seed, with these numbers.  A number followed by eight hexadecimal digits is part of a digest, no seed."""
    turn = lambda p: re.compile(p.pattern.replace("44(?:[0-3]", "55(?:[0-3]").replace(r"(?!\d)", r"(?!\d|[0-9a-f]{8})"), p.flags)
    return own(U42.used, NAME=turn(U42.NAME), RECORD=turn(U42.RECORD), CODE=turn(U42.CODE), OWN=("tools/recall_final", SPEC, LAUNCHER, LAUNCHER[:-2] + "log", DIR))()


def basis(given: dict, real: bool) -> dict:
    """v5.48's, and the record of v5.47's choice."""
    b = {k: v for k, v in own(V48.basis, **{k: globals()[k] for k in ("VERSION", "RUNS", "USED", "constants", "launch")})(given, real).items() if k != "key"}
    b = dict(b, records={A.CHOSEN: sha256(ROOT / A.CHOSEN)})
    return dict(b, key=hashlib.sha256(json.dumps(b, sort_keys=True).encode()).hexdigest())


for _k, _v in list(vars(V48).items()):
    if _k not in globals():
        if isinstance(_v, types.FunctionType) and _v.__globals__ is vars(V48):
            _f = types.FunctionType(_v.__code__, globals(), _v.__name__, _v.__defaults__, _v.__closure__)
            _f.__kwdefaults__ = _v.__kwdefaults__
            _v = _f
        globals()[_k] = _v

if __name__ == "__main__":
    sys.exit(main())
