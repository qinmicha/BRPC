"""What a job of v5.35 computes on one stream: four arms of v5.33 (tools/recall_apart/arms.py: `one`, `of_run`), unchanged, with v5.33's tries, a function of the batch number alone."""
from __future__ import annotations

from tools.recall_apart import arms as A
from tools.recall_several import streams as S5
from tools.recall_several.filters import LARGE, Settings

from . import streams as S

LAWS = ("theta", "mix")                                   # the two priors that name a regime, both with theta's evidence: 1/2 uniform, 1/2 stored; 1/4 uniform, 1/4 pooled, 1/2 stored
ARMS = ("reset", "pooled", *LAWS)
REPETITIONS = 2                                           # of the ordinary runs, numbers 0 and 1, and of the large ones, 2 and 3
#   {cell: arms with large runs}.  Without them a word rests on ordinary runs alone, and the report says so
MANY = {c: ARMS for c in ("BASE", "R10", "R4", "R2", "K8")}
KEEP = ("theta", "recorded", "closures", "clouds", "seconds", "brier", "label", "changes")


def several(st, unit, settings: Settings = Settings(), large: dict = LARGE, many: dict = MANY) -> dict:
    """{arm: [ordinary runs]}, {arm: [large runs]} and what is known of the stream."""
    i, c = st.info, S.CELLS[unit.cell]
    one = lambda arm, a, n: {k: v for k, v in A.of_run(A.one(st, arm, a, n), arm, st).items() if k in KEEP}
    facts = dict(drawn=i["drawn"], steps=i["steps"], s2=float(st.s2.mean()), variance=float(sum(S.variance(i["truth"], st.theta[a]) for a, _, _ in i["segments"]) / len(i["segments"])),
                 audit=S5.audit(st) if c.rows == S.MOST and len(st.X) == S.LEVELS * S.VISITS * S.LENGTH else None)          # the cells with fewer rows have the base's responses
    return dict(unit=list(unit), digest=st.digest, truth=st.theta.tolist(), segments=[list(v) for v in i["segments"]], runs={k: [one(k, settings, n) for n in range(REPETITIONS)] for k in ARMS},
                large={k: [one(k, settings._replace(**large), REPETITIONS + n) for n in range(REPETITIONS)] for k in many.get(unit.cell, ())}, facts=facts)
