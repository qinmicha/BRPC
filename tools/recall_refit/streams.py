"""The streams of v5.20 (specification docs/notes/v520_spec.md, binding).

    R4, R20   the staircase replay, 4 and 20 rows per batch: every level 5, 10 .. 30 min several times;   P4   the levels once, 4 rows per batch.
              v5.7's own streams (dim_real.make_real_stream, --row_split v55): 180 screened rows per level, the duplicate row left out, at 15-30
              min the 20 calibration rows of the split left out too
    P20       the levels once, 20 rows per batch: v5.8's and v5.17's stream (--row_split both, all 200 rows of a level), because the specification
              names it beside, not on, the 180-row geometry, which has no such stream
    mode0     the 1,200 rows of PlantSim mode 0 in order, 60 batches of 20, theta moving all the time: no boundary, so no history and veto = flat
Boundaries: the true ones.  All emulators of a job see one and the same stream object: that is the pairing across arms.
Responses: the plant's (real) in the study.  A development run never sees them: artificial ones, A's curve at the rows' true theta + 0.10 e
(dim_real.emu_response; mode 0: the same with default_rng([520, 2])).
B on a stream: v5.7's correction, cross-fitted by level.  a comes from v5.7's code and calibration rows (dim_real.emu_corr, form v57; the rows are none
of the stream's), one version per left-out level.  NOT DEFINED for P20, whose stream holds the calibration rows, nor for mode 0."""
from __future__ import annotations

import copy
from types import SimpleNamespace
from typing import Dict, Optional

import numpy as np

from calib.recall import dim_real as R
from calib.recall import summarize_v55 as S5
from tools.recall_const import stress as T
from tools.recall_explore import core as C

from .networks import NOISE, TAG, fail

GEOMETRY = {"R4": ("plant1-replay", 4, "v55"), "R20": ("plant1-replay", 20, "v55"), "P4": ("plant1", 4, "v55"), "P20": ("plant1", 20, "both")}
STREAMS = tuple(GEOMETRY)
MODE0 = "mode0"
CORRECTED = ("R4", "R20", "P4")                          # where B is defined
PLAN = S5.PLAN["primary"]                                # {level: the version whose correction has not seen it}
VERSIONS = tuple(sorted(set(PLAN.values())))
START, FIRST, REVISIT = 0, 1, 2                          # visits: the stream's first segment, a new level, a level seen before
LEVELS = C.LEVELS                                        # 5, 10 .. 30 min
NEVER = dict(seeds=C.RESERVED, splits=range(500, 530))   # v5.12's own: refused in every kind of run


def make(part: str, seed: int, split: Optional[int], real: bool) -> SimpleNamespace:
    """batches (x, y), segments [(first batch, length)], per batch theta (minutes) and level (0 in mode 0), visits per segment, real."""
    if int(seed) in NEVER["seeds"] or (split is not None and int(split) in NEVER["splits"]):
        fail(f"stream seed {seed}, split {split}: kept for v5.12")
    if part == MODE0:
        st = T.make("mode0", int(seed), 0.0)             # the seed changes nothing here
        batches = st.batches if real else artificial_mode0(st.batches)
        return SimpleNamespace(part=part, seed=int(seed), split=None, real=bool(real), batches=batches, segments=[(0, len(batches))],
                               theta=np.asarray(st.theta, float), level=np.zeros(len(batches), int), visits=[START])
    name, rows, how = GEOMETRY[part]
    st = R.make_real_stream(name, int(seed), batch=rows, row_split=how, split_id=int(split), response="real" if real else "emu")
    level = np.array([LEVELS[b["reg"]] for b in st.batches])
    return SimpleNamespace(part=part, seed=int(seed), split=int(split), real=bool(real), batches=st.batches, level=level,
                           segments=[(int(s["tau"]), int(s["len"])) for s in st.segments],
                           theta=np.array([T.minutes(st.fam, b["th"]) for b in st.batches]),
                           visits=[START] + [REVISIT if s["revisit"] else FIRST for s in st.segments[1:]])


def artificial_mode0(batches) -> list:
    emu, d = R.emulator(), R.plant_frame(0)
    th, e, out, i = emu.theta_s(d["CustomerLbd_min"].to_numpy(float)), np.random.default_rng([TAG, 2]).standard_normal(len(d)), [], 0
    for b in batches:
        on = slice(i, i + len(b["y"]))
        out.append(dict(x=b["x"], y=np.diag(emu.y_sim(b["x"], th[on])) + NOISE * e[on]))
        i = on.stop
    return out


def corrections(st: SimpleNamespace) -> tuple:
    """({version: a PlantProblem that holds the version's correction}, {version: its record}) of a stream; empty where B is not defined."""
    if st.part not in CORRECTED:
        return {}, {}
    probs, rec = {}, {}
    for v in VERSIONS:
        a, r = R.emu_corr(v, st.seed, st.split, "real" if st.real else "emu", form="v57")
        used = {i for b in st.batches for i in b["rows"]}
        if not r["rows"] or used & set(r["rows"]):
            fail(f"{st.part} s{st.seed} k{st.split}: the calibration rows of {v} are missing or in the stream")
        p = copy.copy(C.context().prob)
        p.corr_form, p.corr_a = "v57", a
        probs[v], rec[v] = p, {k: r[k] for k in ("a", "b", "tau", "N", "levels")}
    return probs, rec


def queries(st: SimpleNamespace) -> Dict[str, np.ndarray]:
    """One entry per batch: seg, visit, t (batch), n (its number in the segment), level, theta."""
    q = [(g, st.visits[g], tau + i, i + 1) for g, (tau, length) in enumerate(st.segments) for i in range(length)]
    out = {k: np.array(v) for k, v in zip(("seg", "visit", "t", "n"), zip(*q))}
    if out["t"].tolist() != list(range(len(st.theta))):
        fail(f"{st.part}: the segments do not cover the stream")
    return dict(out, level=st.level.copy(), theta=st.theta.copy())
