"""The streams of v5.22 (docs/notes/v522_spec.md, binding): those of the earlier comparison "s13" (tools/compare_brpc_plantsim.py), rebuilt by its own code.

    PAPER   mode 1 of physical_data.csv in its order, 20 rows per batch: one stream, 60 batches; particle seeds 0-9
    P20 R4  headline with PAPER, never pooled;   R20 P4  secondary.  Redraws of the same 1,200 rows; stream seeds 1080-1082, split ids 400 + 10 (seed - 1080) + j,
            j < 2 (P20, R4) or j < 1; the particle seed is the split id.  Stages 1 and 2 have P20 and R4 with j < 1 alone (stages.py)
    MODE0   mode 0 of the file in its order, the paper's drifting mode, 20 rows per batch, 60 batches; particle seeds 0-9 (second amendment).  Theta moves from row to row; the
            truth of a batch is the mean theta of its rows, as in the paper's runner.  It has no segments, visits or levels: only what needs none runs on it
A UNIT is one run of a method: (arm, stream seed, split id, particle seed), named PAPER_p3, MODE0_p3 or R4_s1080_k400.

RESPONSES.  real: the plant's.  Otherwise artificial ones, A's curve at the row's true theta + 0.10 e (dim_real.emu_response), for a development run that has a network
of E's kind.  The paper's runner reads raw rows and standardises them itself, so artificial responses are taken to raw units and back once, and both sides get the
result; compare_brpc_plantsim.FedStream then checks every batch element by element, as in s13.
rows(st): all 1,200 rows of mode 1 with responses of the stream's kind, for the projected targets (methods.targets)."""
from __future__ import annotations

import contextlib
from types import SimpleNamespace
from typing import List, NamedTuple, Optional

import numpy as np

import tools.compare_brpc_plantsim as C
from calib.recall import dim_real as D
from tools.recall_refit import streams as S

from .emulators import fail

PAPER, DRIFT = "PAPER", "MODE0"
HEADLINE, SECONDARY = (PAPER, "P20", "R4"), ("R20", "P4")
ARMS = HEADLINE + SECONDARY                              # the streams with change points
ONCE = (PAPER, DRIFT)                                    # one stream, ten particle seeds
SPLITS = {"P20": 2, "R4": 2, "R20": 1, "P4": 1}          # per stream seed
SEEDS, PARTICLES = C.SEEDS, C.REPRO_SEEDS                # 1080-1082; 0-9


class Unit(NamedTuple):
    arm: str
    seed: Optional[int]                                  # of the stream; PAPER and MODE0 have none
    split: Optional[int]                                 # PAPER and MODE0 with artificial responses: the number of their noise
    particle: int

    @property
    def stream(self) -> str:
        return self.arm if self.arm in ONCE else f"{self.arm}_s{self.seed}_k{self.split}"

    @property
    def name(self) -> str:
        return f"{self.arm}_p{self.particle}" if self.arm in ONCE else self.stream


def units(seeds=SEEDS, first: int = C.K0, splits=SPLITS, particles=PARTICLES, paper: Optional[int] = None) -> List[Unit]:
    """All units, in the order of ARMS and with MODE0 at the end.  first: the split id of the first stream seed; paper: see Unit.split."""
    out = [Unit(PAPER, None, paper, int(p)) for p in particles]
    for arm in ARMS[1:]:
        for i, s in enumerate(seeds):
            out += [Unit(arm, int(s), first + C.SPLITS * i + j, first + C.SPLITS * i + j) for j in range(splits[arm])]
    out += [Unit(DRIFT, None, paper, int(p)) for p in particles]
    for u in out:
        refuse(u)
    return out


def refuse(u: Unit) -> None:
    """Seeds and splits kept for v5.12, in every kind of run."""
    if any(v is not None and v in S.NEVER["seeds"] for v in (u.seed, u.particle)) or any(v is not None and v in S.NEVER["splits"] for v in (u.split, u.particle)):
        fail(f"{u.name}: kept for v5.12")


def make(u: Unit, real: bool) -> SimpleNamespace:
    """The stream as dim_real.make_real_stream gives it (batches, segments, fam), with unit, real and raw (the artificial responses of all rows in raw units)."""
    refuse(u)
    if not real and u.split is None:
        fail(f"{u.name}: artificial responses need a number for their noise")
    if u.arm == DRIFT:
        return drifting(u, real)
    if real:
        st = C.rebuilt(u.arm, 0 if u.arm == PAPER else u.seed, None if u.arm == PAPER else u.split)
        st.raw = None
    else:
        name, B = C.ARMS.get(u.arm, ("plant1", 20))
        st = D.make_real_stream(name, u.seed or 0, batch=B, row_split="orig" if u.arm == PAPER else "both", split_id=u.split, response="emu")
        through_raw(st)
    st.unit, st.real = u, bool(real)
    return st


def through_raw(st) -> None:
    """Artificial responses in raw units and back (module text)."""
    R, st.raw = C.runner(), np.full(1200, np.nan)
    for b in st.batches:
        st.raw[b["rows"]] = R.gt.y_s_to_raw(np.asarray(b["y"], float))
        b["y"] = R.batch_y_to_s(R.gt, st.raw[b["rows"]]).numpy()


def drifting(u: Unit, real: bool) -> SimpleNamespace:
    """MODE0: dim_real's batches of mode 0, without the segments that it cuts the drift into.  Artificial responses: A's curve at the theta of every single row + 0.10 e."""
    st, e, th = D.make_real_stream("plant0", 0, batch=20), D.emulator(), D.plant_frame(0)["CustomerLbd_min"].to_numpy(float)
    st.unit, st.real, st.raw, st.segments = u, bool(real), None, []
    for b in st.batches:
        b["seg"], b["reg"] = 0, 0
    if not real:
        noise = D.SIGMA_PLANT * np.random.default_rng([54, int(u.split), 0]).standard_normal(len(th))
        for b in st.batches:
            b["y"] = np.diagonal(e.y_sim(b["x"], e.theta_s(th[b["rows"]]))) + noise[b["rows"]]
        through_raw(st)
    return st


def about(st) -> dict:
    """What a record says of its stream."""
    return dict(unit=list(st.unit), real=st.real, digest=C.digest(st), segments=C.segments_of(st), truth=C.truth_minutes(st).tolist())


def rows(st) -> tuple:
    """(inputs [1200, 5], responses, level) of all rows of mode 1, standardised, the level in minutes (module text)."""
    d, e = D.plant_frame(1), D.emulator()
    x, th = e.x_s(d[list(D.X_COLS)].to_numpy(float)), d["CustomerLbd_min"].to_numpy(float)
    y = e.y_s(d["NetRevenue"].to_numpy(float)) if st.real else D.emu_response(st.unit.split, x, e.theta_s(th))
    return x, y, np.round(th).astype(int)


@contextlib.contextmanager
def fed():
    """Inside, the runner is handed a stream's artificial responses instead of the rows' own (module text)."""
    keep = C.FedStream

    class Fed(keep):
        def __init__(self, st, R):
            super().__init__(st, R)
            if st.unit.arm == DRIFT:                     # the parent has read the rows of mode 1
                d = D.plant_frame(0)
                self.X, self.y, self.th = d[list(D.X_COLS)].to_numpy(np.int64), d["NetRevenue"].to_numpy(float), d["CustomerLbd_min"].to_numpy(float)
            if st.raw is not None:
                self.y = st.raw
            elif not st.real:
                fail("artificial responses without their raw values")
    C.FedStream = Fed
    try:
        yield
    finally:
        C.FedStream = keep


def seen(st) -> SimpleNamespace:
    """The stream in the form of recall_refit.streams.make, for our filters and the scores, with repetition: that of particles.key, the particle seed where the stream has ten.
    MODE0 has no segments, levels or visits."""
    seg, u = C.segments_of(st), st.unit
    if not seg:
        return SimpleNamespace(part=u.arm, seed=u.seed, split=u.split, repetition=u.particle, real=st.real, batches=st.batches, segments=[], theta=C.truth_minutes(st), level=None, visits=[])
    return SimpleNamespace(part=u.arm, seed=u.seed, split=u.split, repetition=u.particle if u.arm in ONCE else 0, real=st.real, batches=st.batches, segments=[(s["tau"], s["len"]) for s in seg],
                           theta=C.truth_minutes(st), level=np.array([S.LEVELS[b["reg"]] for b in st.batches]),
                           visits=[S.START] + [S.REVISIT if s["revisit"] else S.FIRST for s in seg[1:]])
