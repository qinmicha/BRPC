"""The streams of v5.26 (docs/notes/v526_spec.md, its amendment wins), as v5.22 has them (tools.recall_compare.streams, compared in the checks), and the two checks of the plant's rows.

    PAPER   mode 1 in its order, 60 batches of 20 rows; particle seeds 0-2: three runs on one stream
    R4      4 rows per batch, every level four times: stream seeds 1080-1082 with splits 400, 410, 420; one run each
A DEVELOPMENT run has artificial responses alone, A's curve at the row's theta + 0.10 e (dim_real.emu_response, number = the split): R4 of stream seeds 9600-9699 and split ids 900-999, and
PAPER's rows with such a number.  Stream seeds 1090-1092 and splits 500-529 are refused in every kind of run.

make(unit, study) gives  seen    what the arms get: part, seed, split, real, repetitions and xy, the batches' standardised inputs and responses, nothing else
                         truth   theta in minutes, segments [(first batch, length)] and level per batch: for the scores alone"""
from __future__ import annotations

from types import SimpleNamespace
from typing import List, NamedTuple, Optional

import numpy as np

import tools.compare_brpc_plantsim as C
from calib.recall import dim_real as D
from tools.recall_compare import particles as PF
from tools.recall_emulator import data as DA
from tools.recall_emulator import learners as L
from tools.recall_explore import core

from .networks import fail

PAPER, R4 = "PAPER", "R4"
ROWS = {PAPER: 20, R4: 4}
STUDY = ((PAPER, None, None), (R4, 1080, 400), (R4, 1081, 410), (R4, 1082, 420))
PARTICLES = 3                                            # particle seeds 0, 1, 2 on PAPER
NEVER = dict(seeds=range(1090, 1093), splits=range(500, 530))
DEVELOPMENT = dict(seeds=range(9600, 9700), splits=range(900, 1000))
CLOSE = 1e-6                                             # check 2


class Unit(NamedTuple):
    part: str
    seed: Optional[int]                                  # PAPER has none
    split: Optional[int]                                 # PAPER of a development run: the number of its artificial responses

    @property
    def name(self) -> str:
        return self.part if self.part == PAPER else f"{self.part}_s{self.seed}_k{self.split}"


def refuse(u: Unit, study: bool) -> None:
    """Stops unless u is a stream of this kind of run (module text)."""
    if (u.seed is not None and int(u.seed) in NEVER["seeds"]) or (u.split is not None and int(u.split) in NEVER["splits"]):
        fail(f"{u.name}: stream seeds 1090-1092 and splits 500-529 are never used")
    ours = u in STUDY if study else u.split in DEVELOPMENT["splits"] and (u.seed is None if u.part == PAPER else u.part == R4 and u.seed in DEVELOPMENT["seeds"])
    if not ours:
        fail(f"{u.name} (split {u.split}): not a {'study' if study else 'development'} stream")


def units(study: bool, streams: int = 3) -> List[Unit]:
    """PAPER and the R4 streams; streams: how many of these a development run has."""
    out = [Unit(*u) for u in STUDY] if study else [Unit(PAPER, None, 900), *(Unit(R4, 9600 + i, 900 + 10 * i) for i in range(streams))]
    for u in out:
        refuse(u, study)
    return out


def key(seen, repetition: int) -> tuple:
    """(seed, stream number) of the particle filter's generators: recall_compare.particles.key, written there for v5.22's streams."""
    return PF.key(seen.part, seen.seed, seen.split, repetition)


def make(u: Unit, study: bool, particles: int = PARTICLES) -> SimpleNamespace:
    """The stream (module text).  study: the plant's responses."""
    refuse(u, study)
    if study:
        st = C.rebuilt(u.part, u.seed or 0, u.split)
    else:
        how = dict(split_id=int(u.split), response="emu")
        st = D.make_real_stream("plant1", 0, batch=ROWS[PAPER], row_split="orig", **how) if u.part == PAPER else D.make_real_stream("plant1-replay", int(u.seed), batch=ROWS[R4], row_split="both", **how)
    seg = C.segments_of(st)
    if [s["tau"] for s in seg] != np.cumsum([0, *(s["len"] for s in seg)])[:-1].tolist() or sum(s["len"] for s in seg) != len(st.batches):
        fail(f"{u.name}: the segments do not cover the stream")
    xy = [(np.array(b["x"], float), np.array(b["y"], float)) for b in st.batches]
    seen = SimpleNamespace(part=u.part, seed=u.seed, split=u.split, real=bool(study), repetitions=tuple(range(particles)) if u.part == PAPER else (0,), xy=xy)
    truth = SimpleNamespace(theta=C.truth_minutes(st), segments=[(s["tau"], s["len"]) for s in seg], level=np.array([core.LEVELS[b["reg"]] for b in st.batches]))
    return SimpleNamespace(unit=u, seen=seen, truth=truth, digest=C.digest(st), rows=[np.asarray(b["rows"], int) for b in st.batches])


# ------------------------------------------------------------------------------------------------------------ check 2
def inputs(modes=(0, 1)) -> dict:
    """{mode: W, R, M1, M2, Q of its 1,200 rows in the order of t}, from the plant's file; its responses are not read."""
    import pandas as pd
    d = pd.read_csv(D.ROOT / "physical_data.csv", usecols=["mode", "t", *D.X_COLS])
    return {m: d[d["mode"] == m].sort_values("t")[list(D.X_COLS)].to_numpy(float) for m in modes}


def strangers(plant=None, simulator=None) -> dict:
    """How many rows were compared; stops if a row of the plant has the input vector of one of the 2,000 simulator rows, the 400 that nobody trains on among them (their inputs alone are read)."""
    plant = np.concatenate(list(inputs().values())) if plant is None else np.asarray(plant, float)
    if simulator is None:
        with np.load(DA.ROOT / DA.NPZ, allow_pickle=False) as z:
            simulator = z["X"].astype(float)
    known = set(map(tuple, simulator))
    both = sum(tuple(v) in known for v in plant)
    if both:
        fail(f"{both} rows of the plant have the input vector of a simulator row")
    return dict(plant=len(plant), simulator=len(simulator))


def on_scale(r: DA.Rows, x, X, y=None, dollars=None) -> None:
    """Stops unless the standardised inputs x of raw inputs X, and the standardised responses y of raw ones, are what the transforms fitted to the training rows r give, to 1e-6."""
    F = L.features(r.X, r.theta)[:, :5]
    far = [np.abs((np.asarray(X, float) - F.mean(0)) / F.std(0) - x).max()] + ([] if y is None else [np.abs(DA.Scale.fit(r.y).of(dollars) - y).max()])
    if not max(far) <= CLOSE:
        fail(f"the stream is not on the scale of the training rows (differences {', '.join(f'{v:.1e}' for v in far)})")


def check(s: SimpleNamespace, r: DA.Rows) -> dict:
    """Check 2 on a stream of make: the counts of strangers.  The raw responses are read in the study alone."""
    rows, X = np.concatenate(s.rows), inputs((1,))[1]
    x, y = (np.concatenate([v[i] for v in s.seen.xy]) for i in (0, 1))
    on_scale(r, x, X[rows], *((y, D.plant_frame(1)["NetRevenue"].to_numpy(float)[rows]) if s.seen.real else ()))
    return strangers()
