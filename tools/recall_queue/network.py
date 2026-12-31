"""The network of Dai, Nguyen and Reiman (Operations Research 42, 1994, section 3.1): f, the approximation QNA in closed form AS IN THE TABLES of that paper, and the process, queue.c, an event simulation.

    routing      Poisson arrivals at station 1; 1 -> 2; 2 -> 1 or 3; 3 -> 2 or out, each with probability 1/2: a customer visits the stations 3, 4 and 2 times on average
    QNA          every station a GI/G/1 queue by itself.  With load r = rate x visits x m, c the squared coefficient of variation (SCV) of a service and a that of the arrivals:
                 a departure stream has r^2 c + (1 - r^2) a, a part q of a stream q (.) + 1 - q, and a merged stream 1 + w (sum of share x SCV - 1), w = 1 / (1 + 4 (1 - r)^2 (v - 1)), 1 / v = sum of squared shares.
                 These are three linear equations in a, solved by hand here: stations 1 and 3 receive from 2 alone (besides the Poisson stream).
                 A visit lasts m + m r (a + c) g / (2 (1 - r)), g = exp(-2 (1 - r) (1 - a)^2 / (3 r (a + c))) for a < 1 (Kraemer and Langenbach-Belz)
                 and g = exp(-(1 - r) (a - 1) / ((1 + r) (a + 10 c^2))) for a >= 1
    WHICH QNA    The paper's columns "QNA" come from Whitt's program, whose version it does not give.  Whitt's description (Bell System Technical Journal 62, 1983) has g = 1 for a >= 1, and puts 0.2 in the place of
                 smaller c in the departures.  With the formulas above all 20 totals of Table II and all 12 station times of Table III come out (the totals to five digits, the times to the printed three decimals), so these are used.  The second
                 g was found from the tables, not in a text
A time in the network is the sum of visits x time a visit.  Everything is finite only below load 1.  The module knows nothing of units or of rows: simulator.py."""
from __future__ import annotations

import ctypes
import hashlib
import os
import subprocess
import tempfile
from pathlib import Path

import numpy as np

VISITS = (3.0, 4.0, 2.0)
SCV = dict(A=(0.0, 0.0, 0.0), B=(2.25, 0.0, 0.25), C=(0.25, 0.25, 2.25), D=(0.0, 2.25, 2.25), E=(8.0, 8.0, 0.25))                 # service SCVs at the three stations
MEANS = {1: (1.0, 1.0, 1.0), 2: (4 / 3, 3 / 4, 2.0), 3: (4 / 3, 3 / 4, 1.0), 4: (4 / 3, 3 / 4, 3 / 2)}                         # Table I, mean service times
RATE = 0.225                                              # their arrival rate
# Table II, the mean time in the network, cases 1 to 4: their simulation, the half-width of its 95 % interval in per cent, their QNA
SIMULATED = dict(A=(40.390, 59.580, 40.720, 42.119), B=(52.399, 91.523, 61.680, 63.336), C=(44.244, 92.417, 44.263, 50.202), D=(55.813, 98.364, 47.718, 55.237), E=(134.426, 213.101, 138.722, 155.054))
WIDTH = dict(A=(3.75, 3.29, 4.78, 3.36), B=(2.64, 3.77, 3.44, 2.83), C=(1.96, 4.23, 4.69, 1.04), D=(2.58, 1.82, 2.51, 4.37), E=(4.77, 3.47, 3.97, 4.37))
QNA = dict(A=(20.519, 36.039, 23.985, 26.221), B=(42.020, 94.050, 72.230, 75.821), C=(31.298, 87.443, 33.222, 41.353), D=(71.417, 101.710, 40.215, 49.281), E=(265.110, 308.440, 243.750, 252.330))
STATIONS = {1: (2.244, 14.909, 2.525), 2: (8.013, 2.962, 32.909), 3: (7.945, 2.897, 2.396), 4: (7.974, 2.925, 6.831)}                # Table III, their QNA: a visit to each station in system D


def times(rate, m1, m2, m3, scv, xp=np, only=None):
    """(mean time of a visit to station 1, 2, 3, mean time in the network), or the one with the number `only`.  Arrays that broadcast, numpy's (complex too: the derivative by a complex step) or, with xp=torch,
    tensors."""
    c1, c2, c3 = scv
    r1, r2, r3 = 3.0 * rate * m1, 4.0 * rate * m2, 2.0 * rate * m3
    q1, q2, q3 = r1 * r1, r2 * r2, r3 * r3
    w1, w2 = 1.0 / (1.0 + 3.2 * (1.0 - r1) ** 2), 1.0 / (1.0 + 2.4 * (1.0 - r2) ** 2)                                     # v = 1.8 and 1.6
    e1, e2, e3 = q1 * c1 - 1.0, q2 * c2 - 1.0, q3 * c3 - 1.0                                                            # departures - 1 = e + (1 - q) a
    b1, k1 = 1.0 + w1 / 3.0 * e2, w1 / 3.0 * (1.0 - q2)                                                                 # a1 = b1 + k1 a2
    b3, k3 = 1.0 + 0.5 * e2, 0.5 * (1.0 - q2)
    s1, s3 = 0.75 * w2 * (1.0 - q1), 0.125 * w2 * (1.0 - q3)
    a2 = (1.0 + w2 * (0.75 * e1 + 0.125 * e3) + s1 * b1 + s3 * b3) / (1.0 - s1 * k1 - s3 * k3)
    out = []
    for k, (m, r, a, c) in enumerate(((m1, r1, b1 + k1 * a2, c1), (m2, r2, a2, c2), (m3, r3, b3 + k3 * a2, c3))):
        if only not in (None, 3, k):
            continue
        g = xp.exp(xp.where(a.real < 1.0, -2.0 * (1.0 - r) * (1.0 - a) ** 2 / (3.0 * r * (a + c)), -(1.0 - r) * (a - 1.0) / ((1.0 + r) * (a + 10.0 * c * c))))
        out.append(m + m * r * (a + c) * g / (2.0 * (1.0 - r)))
    if only not in (None, 3):
        return out[0]
    out.append(VISITS[0] * out[0] + VISITS[1] * out[1] + VISITS[2] * out[2])
    return tuple(out) if only is None else out[3]


def library():
    """queue.c, compiled once a version of its source."""
    source = Path(__file__).with_name("queue.c")
    f = Path(tempfile.gettempdir()) / f"recall_queue_{hashlib.sha256(source.read_bytes()).hexdigest()[:16]}.so"
    if not f.is_file():
        part = f.with_suffix(f".{os.getpid()}")
        subprocess.run(["cc", "-O2", "-shared", "-fPIC", "-o", str(part), str(source), "-lm"], check=True)
        os.replace(part, f)
    lib, d, i = ctypes.CDLL(str(f)), np.ctypeslib.ndpointer(np.float64, flags="C"), np.ctypeslib.ndpointer(np.uint64, flags="C")
    lib.runs.argtypes, lib.runs.restype = [ctypes.c_long, d, d, d, ctypes.c_double, ctypes.c_double, i, d], ctypes.c_int
    return lib


LIB = []


def simulated(rate, m, scv, warm: float, length: float, seeds) -> np.ndarray:
    """One run of the network for every seed: [n, 4], times at the stations and in the network.  rate [n] or a number, m [n, 3] or [3]."""
    if not LIB:
        LIB.append(library())
    s = np.ascontiguousarray(seeds, np.uint64)
    out = np.empty((len(s), 4))
    if LIB[0].runs(len(s), np.ascontiguousarray(np.broadcast_to(np.asarray(rate, float), (len(s),))), np.ascontiguousarray(np.broadcast_to(np.asarray(m, float), (len(s), 3))), np.array(scv, float), warm, length, s, out):
        raise MemoryError("queue.c")
    return out
