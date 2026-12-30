"""Streams of v5.40 and v5.42 (or of a study built like them) without asking again which thetas are identified.  That question takes 23 of the 24 s of a stream of v5.40 and 56 of the 61 s of one of v5.42's family A, and
every job of a seed asks it for the same thetas.  The numbers drawn are the same, so the stream is: compare its digest where a record has one.

An answer is kept under everything that it depends on: the source and the plain constants of every module of this repository that the streams are built from, the versions of numpy and scipy, the unit's fields besides
cell and seed, and, for the theta asked about, the process itself: its reference inputs, its responses there and the simulator's.  So a cell that changes the process asks again, and cells that share it share answers."""
from __future__ import annotations

import hashlib
import json
import os
import sys
from pathlib import Path

import numpy as np
import scipy

from .filters import own

ROOT = str(Path(__file__).resolve().parents[2])
PLAIN = (bool, int, float, str, range)


def modules(first) -> list:
    """`first` and the repository's modules that it uses, directly or through others."""
    found, todo = {}, [first]
    while todo:
        m = todo.pop()
        if m.__name__ in found or not (getattr(m, "__file__", None) or "").startswith(ROOT + os.sep):
            continue
        found[m.__name__] = m
        for v in list(vars(m).values()):
            v = v if isinstance(v, type(sys)) else sys.modules.get(getattr(v, "__module__", None) or "")
            if v is not None:
                todo.append(v)
    return [found[k] for k in sorted(found)]


def fingerprint(streams) -> str:
    h = hashlib.sha256(f"{np.__version__} {scipy.__version__}".encode())
    for m in modules(streams):
        h.update(m.__name__.encode() + Path(m.__file__).read_bytes())
        for k, v in sorted(vars(m).items()):              # as they are now, not only as the source has them
            if k.isupper() and (isinstance(v, PLAIN) or isinstance(v, (tuple, list)) and all(isinstance(x, PLAIN) for x in v)):
                h.update(f"{k}={v!r};".encode())
    return h.hexdigest()


def of_process(truth, th: np.ndarray) -> str:
    h = hashlib.sha256()
    for a in (truth.X, truth(truth.X, th), truth.fam.ysim(truth.X, th)):
        h.update(np.ascontiguousarray(a).tobytes())
    return h.hexdigest()


def make(streams, unit, folder, real: bool = False):
    """streams.make(unit, real).  streams: a module with make, world and identified(.., truth, theta).  folder: where the answers are kept, one file a seed and fingerprint.  Two jobs may write at the same time: the file
    stays whole, and an answer that is lost is asked again."""
    f = Path(folder) / f"identified_{streams.TAG}_{unit.seed}_{fingerprint(streams)[:16]}.json"
    known = json.loads(f.read_text()) if f.is_file() else {}
    before, more = len(known), {k: v for k, v in unit._asdict().items() if k not in ("cell", "seed")}

    def identified(*a) -> bool:
        k = json.dumps([more, *a[:-2], a[-1].tolist(), of_process(*a[-2:])], sort_keys=True, default=repr)
        if k not in known:
            known[k] = bool(streams.identified(*a))
        return known[k]

    names = dict(identified=identified, KNOWN={})         # v5.42's own look-up would answer first
    names["world"] = own(streams.world.__wrapped__, **names)
    if hasattr(streams, "near"):
        names["near"] = own(streams.near, **names)
    st = own(streams.make.__wrapped__, **names)(unit, real)
    if len(known) > before:
        f.parent.mkdir(parents=True, exist_ok=True)
        part = f.with_suffix(f".{os.getpid()}")
        part.write_text(json.dumps(known))
        os.replace(part, f)
    return st
