"""What a job of v5.52 runs on its stream (docs/notes/v552_spec.md, Arms, binding).

    detected   every method finds the changes itself: POP by its filter; the arms of the entrance family by DETECTOR, the one detector of their local learner, so that they all have the same restarts
    given      every method is told the true first batches
Every stream has POP and the entrance family under `detected`; the first FULL streams of a cell have everything."""
from __future__ import annotations

import numpy as np

from . import entrance as E
from . import filters as F
from . import scores
from . import streams as S

DETECTED, GIVEN = "detected", "given"
BRPC, MAIN = "BRPC", "Entrance"
DETECTOR, FORM, SETTING = "BOCPD", "mixed", E.Setting(1.3, 10.0, 3)          # chosen on development streams
OTHER = {"hard": "mixed", "mixed": "hard"}[FORM]
SIDE = f"{MAIN}, {OTHER}"                                 # the form that was not chosen
FAMILY = (*E.HEADS, SIDE)
ARMS = (BRPC, *FAMILY, F.POP, F.FORGETS)


def wanted() -> list:
    """[(arm, form)] in the order of the pass: hard, then mixed, of every arm, as in the choice of the setting and in the early studies.  The two forms share one search and one recalled learner, and the first has the say over its
    random draws."""
    return [(a, f) for a in (MAIN, *(a for a in E.HEADS if a != MAIN)) for f in ("hard", "mixed")]


def family(st, source: str) -> tuple:
    """({arm: run}, {restarts, seconds, matches, early, searches: every search of Entrance with the truth beside it})"""
    mr, n = st.info["mr"], len(st.X)
    r = E.run(mr, n, source, [(a, f, SETTING) for a, f in wanted()], st.seed)
    get = lambda a, f: r["runs"][E.chosen(source, a, f, SETTING).name]
    searches = scores.related(E.matches(mr, n, r["restarts"], SETTING), mr, st.info["kinds"])
    return {BRPC: r["runs"][BRPC], **{a: get(a, FORM) if a != SIDE else get(MAIN, OTHER) for a in FAMILY}}, dict(restarts=r["restarts"], seconds=r["seconds"], matches=scores.matched(searches), early=scores.early(searches, st.info["segments"], st.info["kinds"]),
                                                                                                          searches=searches)


def test(st, u) -> dict:
    """One job's record: runs {reading: {arm: dict(theta, se)}}, errors {reading: {arm: scores.errors}}, family {reading: dict(restarts, seconds, matches, early, searches)}, filters {reading: {arm: ..}}"""
    changes, truth, at = [a for a, *_ in st.info["segments"]][1:], st.theta[:, 0], scores.places(st.info["segments"], st.info["kinds"])
    runs, more, own = {}, {}, {}
    for reading in (DETECTED, GIVEN)[:1 + S.full(u)]:
        runs[reading], more[reading] = family(st, DETECTOR if reading == DETECTED else GIVEN)
        for a in (F.POP, F.FORGETS)[:1 + S.full(u)]:
            r = F.run(st, a, changes if reading == GIVEN else None)
            runs[reading][a] = {k: r[k] for k in ("theta", "se")}
            own.setdefault(reading, {})[a] = {k: r[k] for k in ("change", "labels", "seconds")}
    return dict(unit=list(u), digest=st.digest, segments=[list(map(int, v)) for v in st.info["segments"]], kinds=list(st.info["kinds"]), truth=truth.tolist(), setting=[DETECTOR, FORM, *SETTING], runs=runs, family=more, filters=own,
                errors={k: {a: scores.errors(r, truth, at) for a, r in v.items()} for k, v in runs.items()})
