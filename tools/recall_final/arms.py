"""What a job of v5.50 computes on one stream, as plain numbers for its record (docs/notes/v550_spec.md, The arms).  The filters are v5.48's (tools/recall_rivals/models.py), the forecasts v5.47's (tools/recall_forecast/):
its loop hands the state before every batch to its forecaster, whatever transitions the histories have.  BRPC has the configuration that v5.47 chose for the same cell."""
from __future__ import annotations

import json
import time
from pathlib import Path
from types import SimpleNamespace

from tools.recall_direct.arms import about
from tools.recall_fast import filters as Q
from tools.recall_fast.filters import own
from tools.recall_forecast import arms as A47
from tools.recall_forecast import filters as F47
from tools.recall_forecast import scores
from tools.recall_pop import pop
from tools.recall_pop.arms import merged                                        # noqa: F401
from tools.recall_rivals import models
from tools.recall_several.filters import Settings
from tools.recall_several.streams import NOISE
from tools.recall_switch.arms import SIZE

from . import streams as S

MINE, POP, GUARD, SINGLE, RIVAL, SW, NEITHER = "CRP + T", "POP", "CRP", "change-point + T", "BRPC", "SW", "popular + T"
ROOT, CHOSEN = Path(__file__).resolve().parents[2], "figs/recall/s47/pick.json"                     # v5.47's choice of BRPC's configurations
REPETITIONS, FEWER, TWICE = 2, 1, ("c0", "c10")           # runs of an arm in the cells TWICE, and elsewhere
times = lambda cell: REPETITIONS if S.CELLS[cell].kind in TWICE else FEWER
family = lambda cell: "A" if S.CELLS[cell].family == "A" else "B"                # the queue has the world and the particle numbers of family B, as in v5.45 to v5.48
FORECAST = (*S.QUEUE, "Ac10", "Bc10")                     # v5.47's cells


def arms(cell: str) -> tuple:
    """MINE and POP everywhere.  The rival without reuse where products are alike, the same transitions without T where they are not, NEITHER in the two orders, SW where v5.47's safeguard was asked, BRPC where the response is
    forecast."""
    k = S.CELLS[cell].kind
    return (MINE, POP, *((SINGLE,) if k in ("c0", "c10") else ()), *((GUARD,) if k in ("u0", "u10", "h0") else ()), *((NEITHER,) if k in S.ROUND else ()), *((SW,) if k == "new" else ()), *((RIVAL,) if cell in FORECAST else ()))


def chosen() -> dict:
    """{cell: (configuration, form of its forecast)}"""
    return {c: tuple(v["winner"].rsplit(", ", 1)) for c, v in json.loads((ROOT / CHOSEN).read_text())["cells"].items()}


class Popular(pop.Flagged):
    """NEITHER: SW's restaurant alone, v5.42's setting `popular`.  No passages are remembered, every segment is counted as in the CRP, and, as in SW, the present label is left out of a change."""

    def where(self, goes: str) -> tuple:
        return super().where("popular")


MODELS, ARMS = {**models.MODELS, "popular": Popular}, {**models.ARMS, NEITHER: models.Arm("popular", True)}


class Clocked(F47.Forecaster):
    """v5.47's forecaster, and the time it takes, which is not the filter's."""
    spent = 0.0

    def pop(self, *a) -> None:
        t = time.process_time()
        super().pop(*a)
        self.spent += time.process_time() - t


def one(st, f: str, arm: str, rep: int, ahead: bool = False, size=None) -> dict:
    """A run of one of our filters; ahead: with the scores of its forecasts."""
    z, seen, look = size or SIZE[f]["ordinary"], [], Clocked(st, [st.seed, rep, "ABDE".index(st.cell[0])])
    go = own(models.run, MODELS=MODELS, ARMS=ARMS, **(dict(pop=SimpleNamespace(**dict(vars(pop), run=own(F47.POP, watch=look.pop)))) if ahead else {}))
    r = go(Q.world(st, f, Settings()._replace(start=z.start), rep, exact=False), arm, z, NOISE ** 2, fit=F47.student if ahead else pop.student, seen=seen)
    return dict(theta=r.mean.tolist(), change=r.change.tolist(), new=r.new.tolist(), born=r.born.tolist(), labels=r.labels.tolist(), best=[int(v) for v in r.best], share=float(r.share[-1]), kept=float(r.kept.mean()), most=max(k for k, _ in seen), full=[v for _, v in seen],
                evidence=float(r.lz.sum()), seconds=r.seconds - look.spent, **(dict(ahead=scores.columns(look.rows), expected=look.change) if ahead else {}))


def test(st, u: S.Unit) -> dict:
    """{arm: [runs]}; config: BRPC's configuration in a cell of FORECAST, and the form of its forecast"""
    i, ahead, n = st.info, u.cell in FORECAST, times(u.cell)
    runs = {a: [one(st, family(u.cell), a, k, ahead) for k in range(n)] for a in arms(u.cell) if a != RIVAL}
    config = chosen()[u.cell] if ahead else None
    if ahead:
        runs[RIVAL] = A47.paper(st, [u.seed + k * A47.A40.AGAIN for k in range(n)], config[:1])[config[0]]
    return dict(about(st, u), told=i["told"].tolist(), physical=i["physical"].tolist() if "physical" in i else None, config=config, runs=runs, **(dict(oracle=A47.oracle(st)) if ahead else {}))
