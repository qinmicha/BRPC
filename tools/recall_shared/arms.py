"""The arms of v5.27 on one stream and what a result file holds of them (docs/notes/v527_spec.md, "Arms", "Stage 1", "Stage 2").

    G0  GM  R2       v5.24's filters: no memory | stored regimes as jump prior | told the change points
    <filter>+SJ      with the correction;  C+SH, C+AVG: the candidate C (GM, or G0 if v5.24 says so) with the two other rules for b^;  C+b: told the true b (no role)
    E  E+SJ          exact filter of the flat model, d = 3: raw, and shown what G0+SJ was shown
    P-<method>-<particles>          the paper's code, matched noise;  ..+own, ..+ours: with the correction, by its own restarts or by our segments
At d = 5 every filter arm but C+AVG and C+b runs at two budgets: the name alone 4,096/512 stay/jump points, the name with "x4" 16,384/2,048."""
from __future__ import annotations

import re
import time
from dataclasses import replace
from typing import Dict, List

import numpy as np

from tools.recall_multi import exact
from tools.recall_multi.arms import G0, G0_LARGER, LARGER
from tools.recall_multi.model import Likelihood

from . import filters
from .shared import Archive

REPS, NOISE = 2, 0.2
STAGES: Dict[int, Dict[str, int]] = {                      # streams per cell
    1: dict(V5_55=48, S5=16, V5_00=16, V3_55=24, V5U=24, V5W=24),
    2: dict(V5_25=48, V5_90=24, D5=24, V5R=24, V5I=24, V5T=24, V5M=24, V5Q=24, S3=24, V3_00=24, V3_90=24, D3=24)}
MAIN = "V5_55"
ABLATED = (MAIN, "S5", "V5_00")                            # cells with C+AVG
BASIC = ("G0", "GM", "G0+SJ", "GM+SJ")
METHODS, PARTICLES, PUBLISHED = ("B-BRPC-F", "C-BRPC-F", "BRPC-F"), (8192, 16384), 1024
DESCRIBED = ("B-BRPC-F", 16384)                            # PB: the paper's configuration of the split into filter, memory and correction, and of the cells that only describe
PAPER_STREAMS = {MAIN: 32, "D5": 16}                       # all configurations; 12 streams with PB and PB+own in the other cells of d = 5 with a discrepancy
FEW = 12
READINGS = ("mean", "clipped")                             # theta as the paper's runner reports it, and the same clipped to the box


def candidate(d: dict) -> str:
    return d["CANDIDATE"]


def of_cell(cell: str, d: dict) -> List[str]:
    """The filter arms of a cell; d: the decisions in force."""
    c = candidate(d)
    if cell[1] == "3":
        return list(BASIC)
    two = [*BASIC, f"{c}+SH"] + (["R2", "R2+SJ"] if cell == MAIN else [])
    return two + [a + LARGER for a in two] + [f"{c}+AVG"] * (cell in ABLATED) + [f"{c}+b"] * (cell == MAIN)


def split(name: str) -> tuple:
    """(filter, rule or "", "" or LARGER)"""
    budget = LARGER if name.endswith(LARGER) else ""
    base, _, rule = name[:len(name) - len(budget)].partition("+")
    return base, rule, budget


def settings(base: str, budget: str):
    g = G0_LARGER if budget else G0
    return {"G0": g, "GM": replace(g, memory="prior"), "R2": replace(g, restart="prior")}[base]


# ------------------------------------------------------------------------------------------------------------ filter arms
def particle(st, name: str, rep: int) -> filters.Run:
    base, rule, budget = split(name)
    if rule == "b":
        rows = {st.X[t].tobytes(): st.info["b"][t] for t in range(len(st.X))}         # the true curve is known on the stream's rows: batch by batch
        given = lambda X, t: np.concatenate([rows[x.tobytes()] for x in np.asarray(X).reshape(-1, *st.X.shape[1:])]) if len(X) else np.zeros(0)
        return filters.run(st, settings(base, budget), rep, given=given)
    return filters.run(st, settings(base, budget), rep, archive=Archive(st.fam, NOISE, rule) if rule else None)


def response(st, forecast: np.ndarray) -> np.ndarray:
    """[batches]: mean squared error of a forecast against the NOISELESS responses (nan at batch 0)."""
    return ((forecast - st.info["clean"]) ** 2).mean(1)


def grouping(st, a: Archive) -> dict:
    """The archive's groups against the regimes they come from (a segment's regime: that of most of its batches).  Diagnostics: no arm sees this."""
    name = lambda span: int(np.bincount(st.order[np.arange(*span) // st.length]).argmax())
    groups = [{name(s) for s in g.spans} for g in a.groups]
    seen = set().union(*groups) if groups else set()
    return dict(groups=len(groups), regimes=len(seen), split=sum(sum(r in g for g in groups) > 1 for r in seen), merged=sum(len(g) > 1 for g in groups), archived=len(a.closed),
                mixed=sum(len(set(st.order[np.arange(*s[:2]) // st.length])) > 1 for s in a.closed))


def record(st, runs: List[filters.Run]) -> dict:
    """[runs] first.  extra: simulator work of the correction (parameter vectors x rows) per batch, beside the filter's own calls."""
    T, out = len(st.X), dict(mean=np.array([r.mean for r in runs]), response=np.array([response(st, r.forecast) for r in runs]), seconds=[r.seconds for r in runs],
                             cost=np.array([r.n for r in runs])[:, st.length:].mean(1), costs=list(Likelihood.COSTS), segments=[int((np.diff(r.starts) > 0).sum()) for r in runs])
    if runs[0].archive is not None:
        a = [r.archive for r in runs]
        out.update(rho=[r.rho for r in runs], v=[r.v for r in runs], history=[x.history for x in a], grouping=[grouping(st, x) for x in a],
                   extra=[dict(searches=x.search.searches, points=x.search.points / T, general=x.search.general / T) for x in a])
    return out


def stream_record(st) -> dict:
    keep = {k: st.info.get(k) for k in ("moved", "drawn", "noise", "shares", "generating")}
    return dict(theta=st.theta, order=st.order, length=st.length, s2=st.s2, **keep)


def exact_records(st) -> Dict[str, dict]:
    """E and E+SJ; the second is shown the responses and noise scales of G0+SJ's first repetition."""
    out, r = {}, particle(st, "G0+SJ", 0)
    for name, view in (("E", st), ("E+SJ", replace(st, Y=st.Y - r.shown, s2=r.s2))):
        t0 = time.process_time()
        out[name] = dict(mean=exact.Grid(view).run()[0][None], seconds=[time.process_time() - t0], points=exact.POINTS)
    out["E+SJ"]["shown_to"] = r.mean                      # the filter that saw the same, for the gate
    return out


# ------------------------------------------------------------------------------------------------------------ the paper's code
def label(method: str, particles: int, how: str = "", hazard=None) -> str:
    return f"P-{method}-{particles}" + (f"-h{hazard:g}" if hazard else "") + (f"+{how}" if how else "")


NAME = re.compile(r"P-(.+?)-(\d+)(?:-h([\d.]+))?(?:\+(own|ours))?")


PB = label(*DESCRIBED)


def paper_streams(cell: str) -> int:
    return PAPER_STREAMS.get(cell, FEW if cell[1] == "5" and cell not in ("S5", "V5_00") else 0)


def contest(d: dict) -> List[str]:
    """The configurations without correction among which P* is chosen and which the candidate has to beat, every one."""
    return [label(m, n) for m in METHODS for n in PARTICLES] + [label(e[0], e[1], hazard=(*e, None)[2]) for e in d["EXTRA_PAPER"] if len(e) == 3 or e[0] not in METHODS or e[1] not in PARTICLES]


def with_correction() -> List[str]:
    return [label("B-BRPC-F", n, how) for how in ("own", "ours") for n in PARTICLES]


def paper_of(cell: str, d: dict) -> List[str]:
    if cell in PAPER_STREAMS:
        return contest(d) + with_correction() + ([label(m, PUBLISHED) for m in METHODS] if cell == MAIN else [])
    return [PB, PB + "+own"]


def paper_record(st, name: str) -> dict:
    """One run.  mean: theta as the paper's runner reports it; clipped: the same clipped to the box."""
    from . import paper                                    # PyTorch is loaded by these jobs only
    method, particles, hazard, how = NAME.fullmatch(name).groups()
    archive, shown = Archive(st.fam, NOISE, "SJ") if how == "own" else None, None
    if how == "ours":
        r = particle(st, "G0+SJ" + LARGER, 0)
        shown = r.shown, r.s2
    r = paper.run(method, st, st.seed, int(particles), archive, shown, hazard=float(hazard) if hazard else None)
    out = dict(mean=r["theta"][None], clipped=np.clip(r["theta"], st.fam.lo, st.fam.hi)[None], response=response(st, r["forecast_mean"])[None], seconds=[float(r["cpu"].sum())],
               calls=float(r["evals"][st.length:].mean()), outside=float(r["outside"].mean()), restarts=int(r["restarted"].sum()), closed=len(r["closed"]))
    if archive is not None:
        out.update(history=[archive.history], grouping=[grouping(st, archive)])
    return out
