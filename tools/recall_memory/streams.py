"""The streams of v5.25 (docs/notes/v525_spec.md with its amendment of 2026-12-24, binding).

R4 and R20 of the earlier comparison s13, rebuilt by its own code (tools/compare_brpc_plantsim.rebuilt): the plant's responses, 4 and 20 rows per batch, every level several times.

    study         stream seeds 1080-1082, splits 400 + 10 (seed - 1080) + j, j = 0 .. 9: 30 streams of each type
    development   stream seeds 1083-1085, splits 430 + 10 (seed - 1083) + j: for the checks, never scored
    never         stream seeds 1090-1092 and splits 500-529, in every kind of run
make() is the only door to these: a development process gets development streams alone, and a study stream needs study = True, which the runner sets after its checks.
paper() is the paper's own stream (mode 1 in its original order, batches of 20), for the pre-flight of the paper's methods alone (paper.preflight): nothing is scored on it.

WHAT A METHOD SEES of a Stream: rows (the physical row ids of every batch), x and y by row id (standardised as in the stream's batches), segments [(first batch, length)], n and seg of every
batch.  WHAT IT DOES NOT SEE is under `truth`: the level and the kind of every segment and the true theta; only the references O and W and the scores read it.

ROW IDS are positions in mode 1 of physical_data.csv, t - 1.  THE REPEATED OBSERVATION: t = 47 and t = 180 are the same inputs, revenue and theta (COPIES).  Its two rows are out of every score, and
a borrowed row whose copy is in the current segment or in the batch to forecast is dropped (without_copies); both are decided by row ids alone.  16 rows share their inputs with another row (alike)."""
from __future__ import annotations

import copy
from functools import lru_cache
from types import SimpleNamespace
from typing import List, NamedTuple, Optional

import numpy as np

import tools.compare_brpc_plantsim as C
from calib.recall import dim_real as D

ARMS = {"R4": 4, "R20": 20}                              # rows per batch
STUDY, DEVELOPMENT = dict(seeds=(1080, 1081, 1082), first=400), dict(seeds=(1083, 1084, 1085), first=430)
SPLITS = 10                                              # per stream seed
PAPER_SEED = 0                                           # of the pre-flight: the particle seed of s13's records of the paper's stream
NEVER = dict(seeds=range(1090, 1093), splits=range(500, 530))
COPIES = (46, 179)                                       # t = 47 and t = 180
LEVELS = (5, 10, 15, 20, 25, 30)                         # minutes, by the stream's level index


def fail(msg: str) -> None:
    raise SystemExit(f"recall_memory: {msg}")


class Unit(NamedTuple):
    arm: str
    seed: int
    split: int

    @property
    def name(self) -> str:
        return f"{self.arm}_s{self.seed}_k{self.split}"


def refuse(u: Unit, study: bool) -> None:
    """Stops unless u is a stream of this kind of run (module text)."""
    if int(u.seed) in NEVER["seeds"] or int(u.split) in NEVER["splits"]:
        fail(f"{u.name}: stream seeds 1090-1092 and splits 500-529 are never used")
    kind = STUDY if study else DEVELOPMENT
    if u.arm not in ARMS or u.seed not in kind["seeds"] or not 0 <= u.split - kind["first"] - SPLITS * (u.seed - kind["seeds"][0]) < SPLITS:
        fail(f"{u.name}: not a {'study' if study else 'development'} stream (seeds {kind['seeds'][0]}-{kind['seeds'][-1]}, splits {kind['first']} + 10 (seed - {kind['seeds'][0]}) + j, j < {SPLITS})")


def units(study: bool, splits: int = SPLITS, arms=tuple(ARMS)) -> List[Unit]:
    """All streams of a run, split by split: a launch that is stopped early leaves the same splits of every seed."""
    kind = STUDY if study else DEVELOPMENT
    out = [Unit(a, s, kind["first"] + SPLITS * i + j) for j in range(splits) for i, s in enumerate(kind["seeds"]) for a in arms]
    for u in out:
        refuse(u, study)
    return out


# ------------------------------------------------------------------------------------------------------------ rows and scales
@lru_cache(None)
def plant() -> SimpleNamespace:
    """The 1,200 rows of mode 1: x [1200, 5] and y standardised by emulator A's transforms, raw = NetRevenue, minutes = theta, inputs = W, R, M1, M2, Q."""
    d, e = D.plant_frame(1), D.emulator()
    inputs, raw = d[list(D.X_COLS)].to_numpy(float), d["NetRevenue"].to_numpy(float)
    if len(d) != 1200 or not np.array_equal(d["t"].to_numpy(int), np.arange(1, 1201)):
        fail("mode 1 of physical_data.csv is not t = 1 .. 1200")
    return SimpleNamespace(x=e.x_s(inputs), y=e.y_s(raw), raw=raw, minutes=d["CustomerLbd_min"].to_numpy(float), inputs=inputs)


def to_raw(y_s) -> np.ndarray:
    """Standardised responses in raw NetRevenue: the inverse transform of the paper's runner (tested on all rows)."""
    e, y = D.emulator(), np.asarray(y_s, float)
    z = e.ys.inverse_transform(y.reshape(-1, 1)).ravel()
    return (np.sign(z) * e.c * np.expm1(np.abs(z))).reshape(y.shape)


def to_std(raw) -> np.ndarray:
    """Raw NetRevenue on the standardised scale, in double precision (the streams' own responses are rounded to single precision, as the runner's)."""
    e, y = D.emulator(), np.asarray(raw, float)
    return e.ys.transform(e._ylog(y).reshape(-1, 1)).ravel().reshape(y.shape)


def groups(columns: np.ndarray) -> List[tuple]:
    """The groups of two or more rows that are equal in all these columns."""
    at: dict = {}
    for i, v in enumerate(map(tuple, columns)):
        at.setdefault(v, []).append(i)
    return [tuple(v) for v in at.values() if len(v) > 1]


@lru_cache(None)
def alike() -> tuple:
    """The rows whose inputs another row has too (module text); stops if the data do not repeat exactly the observation of COPIES."""
    p = plant()
    if groups(np.column_stack([p.inputs, p.raw, p.minutes])) != [COPIES]:
        fail("the repeated observations of mode 1 are not t = 47 and t = 180 alone")
    return tuple(sorted(i for g in groups(p.inputs) for i in g))


def without_copies(rows, *near) -> np.ndarray:
    """The rows but those whose other copy is in one of `near` (module text)."""
    rows, near = np.asarray(rows, int), {int(v) for part in near for v in part}
    twin = dict(zip(COPIES, COPIES[::-1]))
    return rows[[twin.get(int(r)) not in near for r in rows]] if len(rows) else rows


# ------------------------------------------------------------------------------------------------------------ a stream
def seen(st, unit: Unit, raw: Optional[np.ndarray] = None) -> SimpleNamespace:
    """The Stream (module text) of a stream of dim_real.  raw [1200]: other responses in raw NetRevenue in place of the plant's (for the checks); st is then a copy that holds them too."""
    p = plant()
    y, own = (p.y, st) if raw is None else (D.emulator().y_s(raw), copy.copy(st))
    if raw is not None:
        own.batches = [dict(b, y=y[np.asarray(b["rows"], int)]) for b in st.batches]
    rows = [np.asarray(b["rows"], int) for b in own.batches]
    flat, segments = np.concatenate(rows), [(int(s["tau"]), int(s["len"])) for s in own.segments]
    n = np.concatenate([np.arange(1, length + 1) for _, length in segments])
    seg = np.repeat(np.arange(len(segments)), [length for _, length in segments])
    if len(set(flat.tolist())) != len(flat):
        fail(f"{unit.name}: a row is used twice")
    if [t for t, _ in segments] != np.cumsum([0, *(length for _, length in segments)])[:-1].tolist() or len(n) != len(rows):
        fail(f"{unit.name}: the segments do not cover the stream")
    if not all(np.array_equal(b["x"], p.x[r]) and np.array_equal(b["y"], y[r]) for b, r in zip(own.batches, rows)):
        fail(f"{unit.name}: a batch does not hold the inputs and responses of its rows")
    truth = SimpleNamespace(level=[int(s["reg"]) for s in own.segments], revisit=[bool(s["revisit"]) for s in own.segments], theta=C.truth_minutes(own))
    return SimpleNamespace(unit=unit, st=own, rows=rows, x=p.x, y=y, raw=p.raw if raw is None else np.asarray(raw, float), plant=raw is None, segments=segments, n=n, seg=seg, truth=truth)


def paper() -> SimpleNamespace:
    """The paper's own stream (module text)."""
    return seen(C.rebuilt("PAPER", PAPER_SEED), Unit("PAPER", PAPER_SEED, PAPER_SEED))


def make(u: Unit, study: bool) -> SimpleNamespace:
    """The Stream of a unit, with the plant's responses."""
    refuse(u, study)
    alike()
    return seen(C.rebuilt(u.arm, int(u.seed), int(u.split)), u)
