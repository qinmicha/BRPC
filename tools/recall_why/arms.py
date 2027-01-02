"""What a job of v5.55 runs (docs/notes/v555_spec.md).  Letters: tools/recall_why/entrance.py; c, told: whose changes the entrance family restarts at.

    own     its detector's, as in v5.52
    POP     those of this stream's run of POP, at the batch after which POP first believes in them (filters.restarts)
    true    the true ones
    route   its detector's own again, but handed in from outside as the two before are: what the handing in does by itself.  The early code then has another controller: one expert in the place of BOCPD's mixture of run lengths.  The
            batch of the restart is used in both.  The particles of Entrance have the same seeds in all four"""
from __future__ import annotations

import numpy as np

from tools.recall_matched import arms as A52
from tools.recall_matched import scores

from . import brpc as B
from . import entrance as E
from . import filters as F
from . import streams as S

OWN = [*map(E.switch, ("", "v", "m", "r", "f", "t", "vt", "vrft")), E.Switch("v", ""), E.Switch("", "v")]
POPS = [*map(E.switch, ("", "v", "rft", "vft", "vrt", "vrf", "vrft", "vmrft"))]
TRUE, ROUTE = [*map(E.switch, ("", "vrft"))], [*map(E.switch, ("", "v", "vrft"))]
POP_SIDE = {"POP": {}, "POP, last visit": dict(last=True), "POP, rule": dict(rule=True), "POP, BOCPD": dict(changes=True)}


def test(cell: str, seed: int, why: bool, real: bool, batches: int = 0) -> dict:
    """why: part A's arms too, else v5.52's two and its BRPC; v5.52's cells have the tuned BRPC on every stream.  runs {arm: {theta, se}}, an arm of the family named `letters|whose changes|form`; stored, lent, restarts by whose changes; began, of POP's runs; scores are made by the report"""
    st = S.make(cell, seed, real, batches)
    changes = [a for a, *_ in st.info["segments"]][1:]
    runs, family, filters = {}, {}, {}

    def add(whose: str, wanted, restarts=None):
        r = E.run(st, A52.DETECTED if restarts is None else A52.GIVEN, wanted, restarts)
        runs.update({f"{k}|{whose}|{f}": v for k, d in r["runs"].items() for f, v in d.items()})
        runs[f"BRPC|{whose}"] = r["BRPC"]
        family[whose] = {k: r[k] for k in ("restarts", "stored", "lent", "seconds")}

    def pop(name: str, **how):
        r = F.run(st, **how)
        runs[name] = {k: r[k] for k in ("theta", "se")}
        filters[name] = {k: r[k] for k in ("change", "labels", "began", "most", "seconds")}
    if cell in S.CAUSES:
        r = B.run(st, B.frozen()[cell])
        runs[B.TUNED], filters[B.TUNED] = dict(theta=r["theta"]), {k: r[k] for k in ("restarts", "broke", "seconds")}
    add("own", OWN if why else [E.switch("")])
    pop("POP")
    if why:
        mine = family["own"]["restarts"]
        add("POP", POPS, F.restarts(filters["POP"]["began"]))
        add("true", TRUE, changes)
        add("route", ROUTE, mine)
        for name, how in POP_SIDE.items():
            if how:
                pop(name, **(how if "changes" not in how else dict(how, changes=mine)))
    return dict(cell=cell, seed=seed, why=why, digest=st.digest, segments=[list(map(int, v)) for v in st.info["segments"]], kinds=list(st.info["kinds"]), truth=st.theta[:, 0].tolist(), runs=runs, family=family, filters=filters)


def errors(r: dict) -> dict:
    """{arm: {place: theta MAE}}, and the forecast's RMSE is left aside: only theta is asked about here"""
    at = scores.places(r["segments"], r["kinds"])
    return {a: scores.errors(dict(dict(se=[0.0] * (len(v["theta"]) - 1)), **v), np.array(r["truth"]), at)["mae"] for a, v in r["runs"].items()}
