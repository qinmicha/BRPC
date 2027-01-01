"""What a job of v5.48 computes on one stream, as plain numbers for its record (docs/notes/v548_spec.md, The arms)."""
from __future__ import annotations

from tools.recall_direct.arms import about
from tools.recall_fast import filters as Q
from tools.recall_pop.arms import merged                                        # noqa: F401
from tools.recall_several.filters import Settings
from tools.recall_several.streams import NOISE
from tools.recall_switch.arms import SIZE

from . import models
from . import streams as S

ARMS, REPETITIONS = tuple(models.ARMS), 2
family = lambda cell: "A" if S.CELLS[cell].family == "A" else "B"                # the queue has the world and the particle numbers of family B, as in v5.45 and v5.46


def one(st, f: str, arm: str, rep: int, size=None) -> dict:
    z, seen = size or SIZE[f]["ordinary"], []
    r = models.run(Q.world(st, f, Settings()._replace(start=z.start), rep, exact=False), arm, z, NOISE ** 2, seen=seen)
    return dict(theta=r.mean.tolist(), change=r.change.tolist(), new=r.new.tolist(), born=r.born.tolist(), labels=r.labels.tolist(), best=[int(v) for v in r.best], share=float(r.share[-1]), kept=float(r.kept.mean()), most=max(k for k, _ in seen), full=[v for _, v in seen], evidence=float(r.lz.sum()), seconds=r.seconds)


def test(st, u: S.Unit) -> dict:
    """{arm: [runs]}"""
    i = st.info
    return dict(about(st, u), told=i["told"].tolist(), physical=i["physical"].tolist() if "physical" in i else None, runs={a: [one(st, family(u.cell), a, n) for n in range(REPETITIONS)] for a in ARMS})
