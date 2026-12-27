"""What a job of v5.34 computes on one stream: v5.32's filter and laws (tools/recall_prior), four of its seven arms, large runs for the two that are compared."""
from __future__ import annotations

from tools.recall_prior import filters
from tools.recall_prior.arms import REPETITIONS, of_run
from tools.recall_several.filters import BOX, LARGE, Settings

ARMS = ("ours", "both", "pooled", "reset")
MANY = ("ours", "both")                                   # arms with large runs


def several(st, unit, settings: Settings = Settings(), large: dict = LARGE) -> dict:
    """{arm: [ordinary runs]}, repetitions 0 and 1, and {arm: [large runs]}, repetitions 2 and 3, as in v5.32."""
    seg = st.info["segments"]
    one = lambda arm, a, rep: of_run(r := filters.run(filters.Several(st, a, rep), arm), arm, r.mean, st.theta, seg, BOX)
    return dict(unit=list(unit), digest=st.digest, truth=st.theta.tolist(), segments=[list(v) for v in seg], width=BOX, runs={k: [one(k, settings, i) for i in range(REPETITIONS)] for k in ARMS},
                large={k: [one(k, settings._replace(**large), REPETITIONS + i) for i in range(REPETITIONS)] for k in MANY})
