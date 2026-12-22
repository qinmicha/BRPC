"""Reading 4 of v5.17: end-to-end time of the grid and of the efficient 1,024-particle filter, with latency and memory (specification
docs/notes/v517_spec.md, binding).  A step of its own: one process, one thread, after the study's runs (it refuses to start while a run of
run_v517 is going on).

What is timed: a fresh stream from its first to its last batch, by arms.run with one arm: per batch the mean curve, min SSE, distances and
selection, the likelihoods of the arm's own points or particles, both filters, the evidence, mean and interval; per closed segment the forward
filter and the smoother.  Nothing is taken from an earlier pass; loaded once and not counted: the emulator, the mean curves' set-up, the grid's
transition matrix (its building time is reported).  The implementations:
  grid            the 1,201-point grid as scored: one likelihood evaluation of 1,201 points per batch, used by every replay and the smoother;
  pf1024          the standard filter in its fastest valid form (arms.ParticleArm, once): flat in one pass, R_n replayed at n = 1 .. 6, then both
                  go on; a new likelihood evaluation of 1,024 particles at every step of every filter.  Reading 4: grid against this one;
  grid shared     no role: the filter's points are the points of the min-SSE search, so one evaluation can serve both; the same numbers;
  pf1024 scored   no role: the filter of the accuracy runs (flat replayed at n = 1 .. 6 too);
  existing        no role: core.Bank, every query replayed from the prior (one pass, first seed).
Same emulator call and noise scale for all.  The streams: TIMED seeds, the four fresh settings; REPEATS passes per implementation, the order
turned round from repeat to repeat.  A stream's time = the median over the repeats; an implementation's = the sum over streams and settings.
Seconds: the wall clock (perf_counter); processor seconds are kept beside them, their ratio shows a second thread or a busy machine.
Memory: the peak of the arrays a pass allocates (tracemalloc; the transition matrix included), in a pass of its own."""
from __future__ import annotations

import gc
import os
import subprocess
import time
import tracemalloc
from typing import Sequence

import numpy as np

from calib.recall import dim_screen as D
from tools.recall_explore import core as C

from . import arms as A
from . import exact as E
from . import gen_v517 as G
from . import particles as P

TIMED = 4                                        # the first seeds of the study (a development set: its own)
REPEATS = 3
SETTINGS = tuple((p, c) for p in ("four", "drift") for c in G.CONDITIONS[p])
IMPLEMENTATIONS = ("grid", "pf1024", "grid shared", "pf1024 scored")
READ = ("grid", "pf1024")                        # reading 4: first <= second
THREADS = ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "VECLIB_MAXIMUM_THREADS")


class SharedGrid(A.Shared):
    """arms.Shared whose min SSE keeps the squared errors at the search's 1,201 points: the grid arm's log likelihoods (same numbers)."""

    def __init__(self, xy):
        super().__init__(xy)
        self.L, self.points = {}, np.linspace(self.prob.lo[0], self.prob.hi[0], E.POINTS[0])[:, None]

    def arrive(self, t: int) -> None:
        for i in range(len(self.lik.data), int(t) + 1):
            x, y = self.xy[i]
            sse = ((y[None, :] - D.lik_sim(self.prob, x, self.points)) ** 2).sum(1)
            self.mu[i], self.mse[i] = self.mc.mean(x, y), float(sse.min())
            self.lik.add_batch(x, y, self.mse[i])
            self.L[i] = -0.5 * sse / self.lik.data[i][2]


def once(name: str, st, segs, seed: int, sid: int) -> tuple:
    """(wall seconds, processor seconds, clocks of arms.run, rows) of one pass."""
    gc.collect()
    w0, c0 = time.perf_counter(), time.process_time()
    sh = (SharedGrid if name == "grid shared" else A.Shared)(st.batches)
    if name.startswith("grid"):
        arm = A.GridArm(sh, E.POINTS[0], getattr(sh, "L", None))
    elif name == "existing":
        arm = A.Existing(sh, segs, seed, sid)
    else:
        arm = A.ParticleArm(sh, *G.ARMS[G.STANDARD], seed, sid, once=name == "pf1024")
    rows, sec = A.run(sh, segs, {name: arm})
    return time.perf_counter() - w0, time.process_time() - c0, sec, rows


def peak(name: str, st, segs, seed: int, sid: int) -> float:
    """MB of the arrays alive at the worst moment of a pass, transition matrix included."""
    A._GRID.pop(E.POINTS[0], None)
    P._T.clear()
    gc.collect()
    tracemalloc.start()
    try:
        once(name, st, segs, seed, sid)
        return tracemalloc.get_traced_memory()[1] / 1e6
    finally:
        tracemalloc.stop()


def busy() -> list:
    """The processes that are in a run of the study."""
    r = subprocess.run(["ps", "-axo", "pid=,command="], capture_output=True, text=True).stdout.splitlines()
    return [x.strip() for x in r if "tools.recall_grid.run_v517 run " in x and int(x.split()[0]) != os.getpid()]


def record(seeds: Sequence[int], repeats: int = REPEATS) -> dict:
    """The timing of a study (its first TIMED seeds) or of a development set."""
    import torch
    torch.set_num_threads(1)
    if busy():
        C.fail("the timing is not measured while runs of the study are going on: " + "; ".join(busy()[:2]))
    t0, load, prob, S = time.perf_counter(), [os.getloadavg()], C.context().prob, C.context().S
    q = D.ThetaPF(prob, prob.sigma_floor, q=S["q"], hazard=S["h"], M=1).q[0]
    A._GRID.pop(E.POINTS[0], None)
    t1 = time.perf_counter()
    A.grid_of(prob, E.POINTS[0]).kernel(q)
    build = time.perf_counter() - t1
    wall, cpu, parts, lat = {}, {}, {}, {}
    streams = {(p, s): G.make(p, s) for s in seeds for p in ("four", "drift")}
    segs = lambda p, c, s: G.labels(streams[p, s], c)[0]
    for name in (*IMPLEMENTATIONS, "existing"):  # a pass that is not counted: caches, imports
        once(name, streams["drift", seeds[0]], [(0, 8), (8, 4)], seeds[0], 1)
    for k in range(int(repeats)):
        for s in seeds:
            for p, c in SETTINGS:
                for name in IMPLEMENTATIONS[::-1] if k % 2 else IMPLEMENTATIONS:
                    w, u, sec, _ = once(name, streams[p, s], segs(p, c, s), s, G.sids(p, s)[0])
                    key = f"{p} {c} s{s}"
                    wall.setdefault(name, {}).setdefault(key, []).append(w)
                    cpu.setdefault(name, {}).setdefault(key, []).append(u)
                    one = np.array(sec["arrive"]) + np.array(sec["select"]) + np.array(sec["query"][name])
                    lat.setdefault(name, dict(batch=[], close=[]))
                    lat[name]["batch"] += one.tolist()
                    lat[name]["close"] += sec["close"][name]
                    z = parts.setdefault(name, dict(shared=0.0, filters=0.0, smoothing=0.0))
                    for a, v in zip(z, (sum(sec["arrive"]) + sum(sec["select"]), sum(sec["query"][name]), sum(sec["close"][name]))):
                        z[a] += v / repeats
    old = {f"{p} {c} s{seeds[0]}": once("existing", streams[p, seeds[0]], segs(p, c, seeds[0]), seeds[0], G.sids(p, seeds[0])[0])[0]
           for p, c in SETTINGS}
    ms = lambda v: dict(median=1e3 * float(np.median(v)), q95=1e3 * float(np.quantile(v, 0.95)), largest=1e3 * float(np.max(v))) if v else None
    p, c = SETTINGS[0]
    mem = {name: {f"{p} {c}": peak(name, streams[p, seeds[0]], segs(p, c, seeds[0]), seeds[0], 1) for p, c in (SETTINGS[0], SETTINGS[-1])}
           for name in READ}
    load.append(os.getloadavg())
    stored = {"grid": 8 * E.POINTS[0] / 1e3, "pf1024": 16 * G.ARMS[G.STANDARD][0] / 1e3}                 # log masses; particles and weights
    return dict(version=G.VERSION, study=G.STUDY, part="timing", seeds=[int(s) for s in seeds], repeats=int(repeats),
                settings=[list(x) for x in SETTINGS], wall=wall, cpu=cpu, parts=parts, existing=old,
                latency_ms={n: {k: ms(v) for k, v in z.items()} for n, z in lat.items()}, kernel_seconds=build, memory_mb=mem,
                stored_kb_per_batch=stored, load=load, threads=dict(torch=torch.get_num_threads(), **{k: os.environ.get(k) for k in THREADS}),
                seconds=time.perf_counter() - t0)
