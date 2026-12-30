"""What a job of part A computes on one stream, as plain numbers for its record (docs/notes/v542_spec.md, Arms).

    `mix learned`, `reset learned`, `pool learned`   our filter as it was: in family A with the proposal of v5.37, in B with that of v5.40 (tools/recall_share/arms.py)
    SW        switch.py, with the same world: simulator, likelihood, noise law and guided places for a new label are the same code
Every run of `mix` and `reset` is made by v5.36's loop unchanged; of `mix` the split of its estimate into archived and other particles is read beside it (breakeven.py: watching)."""
from __future__ import annotations

import contextlib
from typing import Optional

from tools.recall_noise import filters as F
from tools.recall_noise.arms import of_run
from tools.recall_share import arms as A40
from tools.recall_several.filters import BOX, LARGE, Settings
from tools.recall_several.streams import NOISE

from . import breakeven
from . import streams as S
from . import switch as W

ARMS, SW, HDP = ("mix learned", "reset learned", "pool learned"), "SW", "SW hdp"        # the last one: the better of the two infinite-HMM settings, where it was not the chosen one and the rule needs it
SETTINGS = {f"{g} {s}": (g, s) for g in W.GOES for s in W.STICKS}         # SW's, one chosen per cell
REPETITIONS, MORE = 2, 1                                  # ordinary runs, numbers 0 and 1; large ones, number 2
SIZE = dict(A=dict(ordinary=W.Size(), large=W.LARGE), B=dict(ordinary=W.Size(192, 2048, 10240, 12288), large=W.Size(192, 4096, 20480, 24576)))   # SW's, by family: about the processor time of `mix learned` there


def world(st, family: str, a: Settings, rep: int):
    return (F if family == "A" else A40).Several(st, a, rep)


def ours(st, family: str, arm: str, a: Settings, rep: int) -> dict:
    prior = arm.split()[0]
    with A40.pooling() if prior == "pool" else contextlib.nullcontext():
        with breakeven.watching() as seen:
            r = F.run(world(st, family, a, rep), prior, "learned", NOISE ** 2)
        out = dict(of_run(r, prior, r.mean, st.theta, st.info["segments"], BOX), archive=len(r.clouds))
    if prior == "mix":
        out["split"] = dict(w=[v[0] for v in seen], A=[v[1].tolist() for v in seen], F=[v[2].tolist() for v in seen])
    return out


def place(st, family: str, size: W.Size, rep: int):
    """The world for SW.  It draws the opening batch's places by its own `start` whatever it is asked for, so that is set to SW's."""
    return world(st, family, Settings()._replace(start=size.start), rep)


def switching(st, family: str, setting: str, size: W.Size, rep: int) -> dict:
    r = W.run(place(st, family, size, rep), *SETTINGS[setting], size, NOISE ** 2)
    return dict(theta=r.mean.tolist(), change=r.change.tolist(), new=r.new.tolist(), labels=r.labels.tolist(), kept=float(r.kept.mean()), best=r.best, evidence=float(r.lz.sum()), places=[int(r.places[0]), int(r.places[1:].max()), int(r.places[1:].min())], seconds=r.seconds)


def about(st, u: S.Unit) -> dict:
    return dict(unit=list(u), digest=st.digest, truth=st.theta.tolist(), segments=[list(v) for v in st.info["segments"]])


def chosen_from(st, u: S.Unit, size: Optional[W.Size] = None) -> dict:
    """One run of every setting on a choice stream."""
    f = S.CELLS[u.cell].family
    return dict(about(st, u), settings={k: switching(st, f, k, size or SIZE[f]["ordinary"], 0) for k in SETTINGS})


def test(st, u: S.Unit, setting: str, learned: Optional[str] = None, settings: Settings = Settings(), large: dict = LARGE, size: Optional[dict] = None) -> dict:
    """{arm: [ordinary runs]}, {arm: [large runs]} and what is known of the stream.  learned: the setting of the arm HDP, None: it does not run."""
    f, big = S.CELLS[u.cell].family, settings._replace(**large)
    size, rivals = size or SIZE[f], {SW: setting, **({HDP: learned} if learned else {})}
    return dict(about(st, u), told=st.info["told"].tolist(), moves=st.info["moves"], drawn=st.info["drawn"], setting=setting, learned=learned,
                runs={**{k: [ours(st, f, k, settings, n) for n in range(REPETITIONS)] for k in ARMS}, **{k: [switching(st, f, v, size["ordinary"], n) for n in range(REPETITIONS)] for k, v in rivals.items()}},
                large={**{k: [ours(st, f, k, big, REPETITIONS + n) for n in range(MORE)] for k in ARMS}, **{k: [switching(st, f, v, size["large"], REPETITIONS + n) for n in range(MORE)] for k, v in rivals.items()}})
