"""What a job of v5.43 computes on one stream, as plain numbers for its record (docs/notes/v543_spec.md, Arms).  Our filters and SW are the finished ones in the fast form of tools/recall_fast: SW with the torch
simulator, ours with their own."""
from __future__ import annotations

import numpy as np

from tools.recall_fast import filters as Q
from tools.recall_share import arms as A40
from tools.recall_several.filters import LARGE, Settings
from tools.recall_several.streams import NOISE
from tools.recall_switch.arms import SIZE

from . import streams as S
from . import walk

SW, RESET, MIX, RIVAL = "SW", "reset learned", "mix learned", "BRPC"
GOES, STICKS = "hdp", "shared"                            # SW's one setting, fixed before any stream of this study
REPETITIONS, MORE = 2, 1                                  # ordinary runs, numbers 0 and 1; large ones, number 2
START = tuple(walk.BY_NAME[f"B-BRPC-F 16384 h {h:.2f} noise {q}"].name for q in ("running", "0.35", "0.5") for h in (0.05, 0.1, 0.2)) + tuple(f"C-BRPC-F 16384 noise {q}" for q in ("0.5", "0.7", "1.0"))


def arms(cell: str) -> tuple:
    """`mix` runs where v5.42 has not compared it with SW."""
    return (SW, RESET, RIVAL) if cell in S.CLAIMS else (SW, RESET, MIX, RIVAL)


def large(cell: str) -> tuple:
    """The arms with a large run: in the cells of the claims alone."""
    return arms(cell) if cell in S.CLAIMS else ()


def about(st, u: S.Unit) -> dict:
    return dict(unit=list(u), digest=st.digest, truth=st.theta.tolist(), segments=[list(v) for v in st.info["segments"]])


def switching(st, family: str, big: bool, rep: int) -> dict:
    z = SIZE[family]["large" if big else "ordinary"]
    r = Q.switching(Q.world(st, family, Settings()._replace(start=z.start), rep, exact=False), GOES, STICKS, z, NOISE ** 2)
    return dict(theta=r.mean.tolist(), change=r.change.tolist(), new=r.new.tolist(), labels=r.labels.tolist(), best=[int(v) for v in r.best], evidence=float(r.lz.sum()), seconds=r.seconds)


def ours(st, family: str, arm: str, big: bool, rep: int) -> dict:
    r = Q.run(Q.world(st, family, Settings()._replace(**LARGE) if big else Settings(), rep), arm.split()[0], "learned", NOISE ** 2)
    return dict(theta=r.mean.tolist(), change=[float(v) for v in r.now.sum(1)], evidence=float(r.lz.sum()), seconds=r.seconds)


def paper(st, seed: int, names, big: bool = False) -> dict:
    """{configuration: runs}, with v5.40's seeds of repetitions."""
    reps = range(REPETITIONS, REPETITIONS + MORE) if big else range(REPETITIONS)
    return (A40.large if big else A40.paper)(st, [walk.BY_NAME[c] for c in names], [seed + k * A40.AGAIN for k in reps])


def tried(st, u: S.Unit, names) -> dict:
    """One run of every configuration on a choice stream."""
    return dict(about(st, u), rivals=A40.paper(st, [walk.BY_NAME[c] for c in names], [u.seed]) if names else {})


def test(st, u: S.Unit, config: str) -> dict:
    """{arm: [ordinary runs]}, {arm: [large runs]}; config: BRPC's configuration, without its reading."""
    f = S.CELLS[u.cell].family
    one = lambda a, big, n: switching(st, f, big, n) if a == SW else ours(st, f, a, big, n)
    get = lambda a, big: paper(st, u.seed, [config], big)[config] if a == RIVAL else [one(a, big, n) for n in (range(REPETITIONS, REPETITIONS + MORE) if big else range(REPETITIONS))]
    return dict(about(st, u), config=config, moves=st.info["moves"], drawn=st.info["drawn"], runs={a: get(a, False) for a in arms(u.cell)}, large={a: get(a, True) for a in large(u.cell)})


def split(run: dict, segments) -> dict:
    """What SW made of the regimes: the mean number of extra labels that its heaviest history gives to the batches of one true regime, and the probability of a change where there was none."""
    best, ch = run["best"], np.array(run["change"])
    true = np.zeros(len(ch), bool)
    true[[a for a, *_ in segments]] = True
    return dict(extra=float(np.mean([len({*best[a:a + n]}) - 1 for a, n, _ in segments])), inside=float(ch[~true].mean()), at=float(ch[true][1:].mean()), labels=float(run["labels"][-1]))
