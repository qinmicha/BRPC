"""The streams of v5.12's companion (docs/notes/v521_companion_spec.md, binding).  v5.21 has v5.20's streams (tools/recall_refit/streams.py), called as they are.

R4, R20, P4, P20 on ONE panel of a verified panel file, by v5.12's own code (calib/recall): panels_v512.load checks the file against its manifest, its guard lets
only the study's seeds and split ids through (the delivered file) or only others (a development file), dim_real.make_real_stream (--row_split v512) makes the
stream: 180 screened rows per level, at 15-30 min never one of the split's 20 calibration rows.  P20 has 9 batches of 20 per level here, not 10 as in v5.21.
B: v5.7's correction from the panel's own labelled calibration rows as in v5.12 (dim_real.emu_corr_v512), a version per left-out level, for all four streams:
v5.12 defines it for P20 too.  Boundaries: the true ones.

RESPONSES are the file's NetRevenue.  real = the file is the delivered one.  A development file has to be v5.12's generator's (its manifest says so): A's curve +
noise, so nothing of a development run is about the plant."""
from __future__ import annotations

import copy
from types import SimpleNamespace

import numpy as np

from calib.recall import dim_real as R
from calib.recall import panels_v512 as PV
from tools.recall_const import stress as T
from tools.recall_explore import core as C
from tools.recall_refit import streams as S

from .networks import fail


def panels(csv) -> SimpleNamespace:
    """The verified panels of a file (panels_v512.load)."""
    P = PV.load(csv)
    if P.kind != "delivered" and not P.manifest.get("generator"):
        fail(f"{P.rel}: a development file that v5.12's generator did not write")
    return P


def make(part: str, seed: int, split: int, csv) -> SimpleNamespace:
    """The stream in the form of recall_refit.streams.make; panels: the verified file."""
    P, (name, rows, _) = panels(csv), S.GEOMETRY[part]
    st = R.make_real_stream(name, int(seed), batch=rows, row_split=R.V512, split_id=int(split), response="real", panels=str(P.path))
    return SimpleNamespace(part=part, seed=int(seed), split=int(split), real=P.kind == "delivered", panels=P, batches=st.batches,
                           level=np.array([S.LEVELS[b["reg"]] for b in st.batches]), segments=[(int(s["tau"]), int(s["len"])) for s in st.segments],
                           theta=np.array([T.minutes(st.fam, b["th"]) for b in st.batches]),
                           visits=[S.START] + [S.REVISIT if s["revisit"] else S.FIRST for s in st.segments[1:]])


def corrections(st: SimpleNamespace) -> tuple:
    """({version: a PlantProblem that holds the version's correction}, {version: its record}), as recall_refit.streams.corrections."""
    probs, rec, used = {}, {}, {i for b in st.batches for i in b["rows"]}
    for v in S.VERSIONS:
        a, r = R.emu_corr_v512(v, st.panels, st.seed, st.split, "real")
        if not r["rows"] or used & set(r["rows"]):
            fail(f"{st.part} s{st.seed} k{st.split}: the calibration rows of {v} are missing or in the stream")
        p = copy.copy(C.context().prob)
        p.corr_form, p.corr_a = "v57", a
        probs[v], rec[v] = p, {k: r[k] for k in ("a", "b", "tau", "N", "levels")}
    return probs, rec
