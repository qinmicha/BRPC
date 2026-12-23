"""The factory of v5.18 (specification docs/notes/v518_spec.md, section Factory): one event loop.  The coarse and the fine simulator are the same
loop with other service times; both get the same arrivals.  Minutes and dollars.

simulate() knows no random numbers: it takes the arrival time of every potential customer n = 0, 1, .. and three service times for each of them,
lost customers included, so a customer's shocks never depend on what happened to others.  At one instant (the specification's order):
  1. the holding cost is accrued up to now, with the stock before now
  2. deliveries due now are received
  3. services ending now are finished; a finished inspection is the shipment
  4. dispatch until nothing moves: finished cleanings to free inspectors (first finished first, ties by cleaner), then the assembler's finished
     bicycle to a free cleaner, then the first waiting customer and a kit to the free assembler; always the lowest free machine.  One pass in this
     order is enough: a move only makes room upstream of itself.
  5. arrivals now, by id: lost if the six places are taken, else accepted; dispatch after each
A kit is used at the start of assembly, and right after it Q kits are ordered if on hand + outstanding <= R.  Events at or after END do not happen.

Failures.  A cleaner fails after exponential productive time (mean 480 min), is repaired in exactly 30 min and goes on with the same bicycle.
In the cleaner's own productive clock (it runs only while it cleans) the failures are a Poisson process of rate 1/480, because the exponential
law has no memory.  Dispatch looks at the past only, so whichever cleaner gets a bicycle, and whenever, its next D productive minutes hold
K | D ~ Poisson(D/480) failures, independent of everything before (strong Markov property); intervals of different bicycles do not overlap, so
the K are independent given the D.  Each failure adds 30 min, none happens in a repair, blocked or idle: the bicycle leaves service D + 30 K
after it entered.  A failure at the very instant of completion (probability 0) is not counted: completion wins.  Hence the loop only needs
D + 30 K.  test_v518.t_failures checks both halves: the explicit process gives the same trace path by path, and its K have that law."""
from __future__ import annotations

import math
from collections import deque
from heapq import heapify, heappop, heappush
from typing import NamedTuple

import numpy as np

END = 14400.0                                            # ten days of 24 hours: [0, END)
PLACES = 6                                               # waiting places of the CustomerBuffer
LEAD = 480.0                                             # from order to delivery
CV = 0.30                                                # fine service times: coefficient of variation
MTBF, REPAIR = 480.0, 30.0                               # a cleaner's productive minutes between failures (mean), minutes of a repair
PRICE, MATERIAL, ORDER, MACHINE, HOLDING = 500.0, 300.0, 50.0, 20.0, 0.20     # per shipment, assembly start, order, machine-hour, kit-day
TAGS = dict(design=0, arrivals=1, assembly=2, cleaning=3, inspection=4, failures=5)
KINDS = ("coarse", "fine")


class Design(NamedTuple):
    """W minutes, R and Q kits, M1 cleaners, M2 inspectors, theta = mean minutes between customers."""
    W: int
    R: int
    M1: int
    M2: int
    Q: int
    theta: int


# ------------------------------------------------------------------------------------------------------------ the event loop
def simulate(R, Q, M1, M2, arrivals, assembly, cleaning, inspection, end=END, places=PLACES, lead=LEAD, log=None) -> dict:
    """One factory over [0, end) (module text).  arrivals: ascending; cleaning: with its repairs.  log: a list that gets every event as (time,
    what, customer or order number, machine).  Returns the counts: N potential customers, lost, waiting and wip at the end, A assembly starts, S
    shipments, O orders, received deliveries, stock at the end, held = integral of the stock (kit-minutes), and per stage (assembler, cleaners,
    inspectors) work = machine-minutes in service before the end, repairs included, and blocked = machine-minutes holding a finished bicycle."""
    arrivals, assembly, cleaning, inspection = (np.asarray(v, float).tolist() for v in (arrivals, assembly, cleaning, inspection))
    t, i, N, inf = 0.0, 0, len(arrivals), math.inf
    stock, due, orders, received, held = R + Q, deque(), 0, 0, 0.0          # due: delivery times of the outstanding orders
    waiting, lost, starts, ships = deque(), 0, 0, 0
    idle, bench = True, None                                                # the assembler is free; (finished at, customer) it is blocked by
    cleaned = []                                                            # (finished at, cleaner, customer) of the blocked cleaners
    cleaners, inspectors = list(range(1, M1 + 1)), list(range(1, M2 + 1))   # free machines, lowest first
    busy = []                                                               # services under way: (end, stage, machine, customer, start)
    work, blocked = [0.0, 0.0, 0.0], [0.0, 0.0, 0.0]
    for h in (cleaners, inspectors):
        heapify(h)

    def dispatch():
        nonlocal stock, orders, starts, idle, bench
        while cleaned and inspectors:
            done, m, n = heappop(cleaned)
            k = heappop(inspectors)
            heappush(cleaners, m)
            blocked[1] += t - done
            heappush(busy, (t + inspection[n], 2, k, n, t))
            if log is not None:
                log.append((t, "inspect", n, k))
        if bench is not None and cleaners:
            done, n = bench
            m = heappop(cleaners)
            idle, bench = True, None
            blocked[0] += t - done
            heappush(busy, (t + cleaning[n], 1, m, n, t))
            if log is not None:
                log.append((t, "clean", n, m))
        if idle and waiting and stock > 0:
            n = waiting.popleft()
            idle = False
            stock -= 1
            starts += 1
            heappush(busy, (t + assembly[n], 0, 1, n, t))
            if log is not None:
                log.append((t, "assemble", n, 1))
            if stock + Q * len(due) <= R:
                due.append(t + lead)
                orders += 1
                if log is not None:
                    log.append((t, "order", orders, None))

    while True:
        now = min(arrivals[i] if i < N else inf, busy[0][0] if busy else inf, due[0] if due else inf)
        if now >= end:
            break
        held += stock * (now - t)
        t = now
        while due and due[0] == t:
            due.popleft()
            stock += Q
            received += 1
            if log is not None:
                log.append((t, "delivery", received, None))
        while busy and busy[0][0] == t:
            _, stage, m, n, start = heappop(busy)
            work[stage] += t - start
            if stage == 0:
                bench = (t, n)
            elif stage == 1:
                heappush(cleaned, (t, m, n))
            else:
                heappush(inspectors, m)
                ships += 1
            if log is not None:
                log.append((t, ("assembled", "cleaned", "shipped")[stage], n, m))
        dispatch()
        while i < N and arrivals[i] == t:
            if len(waiting) == places:
                lost += 1
                if log is not None:
                    log.append((t, "lost", i, None))
            else:
                waiting.append(i)
                if log is not None:
                    log.append((t, "accepted", i, None))
                dispatch()
            i += 1
    held += stock * (end - t)
    for _, stage, _, _, start in busy:
        work[stage] += end - start
    for done, _, _ in cleaned:
        blocked[1] += end - done
    if bench is not None:
        blocked[0] += end - bench[0]
    return dict(N=N, lost=lost, waiting=len(waiting), wip=len(busy) + len(cleaned) + (bench is not None), A=starts, S=ships, O=orders,
                received=received, stock=stock, held=held, work=work, blocked=blocked)


def revenue(r: dict, M1: int, M2: int) -> float:
    """Y in dollars: every installed machine is paid for all 240 hours; the initial stock is not charged."""
    return (PRICE * r["S"] - MATERIAL * r["A"] - ORDER * r["O"] - MACHINE * (1 + M1 + M2) * END / 60.0 - HOLDING / 1440.0 * r["held"])


def violations(r: dict, x: Design) -> list:
    """The conservation laws a finished run breaks (none in a correct one): customers, bicycles, kits, orders, machine time."""
    kits, m = x.R + x.Q, (1, x.M1, x.M2)
    laws = dict(customers=r["N"] == r["lost"] + r["waiting"] + r["A"], bicycles=r["A"] == r["S"] + r["wip"],
                kits=r["stock"] == kits + x.Q * r["received"] - r["A"], stock=0 <= r["stock"] <= kits, places=0 <= r["waiting"] <= PLACES,
                machines=0 <= r["wip"] <= sum(m), orders=r["O"] == r["A"] // x.Q,            # on hand + outstanding falls to R every Q issues
                deliveries=0 <= r["received"] <= r["O"], holding=0 <= r["held"] <= kits * END * (1 + 1e-12),
                time=all(a >= 0 and b >= 0 and a + b <= k * END * (1 + 1e-12) for a, b, k in zip(r["work"], r["blocked"], m)))
    return [k for k, v in laws.items() if not v]


# ------------------------------------------------------------------------------------------------------------ random numbers and service times
def generator(seed: int, design: int, rep: int, what: str) -> np.random.Generator:
    return np.random.default_rng([int(seed), int(design), int(rep), TAGS[what]])


def arrival_times(theta: float, seed: int, design: int, rep: int, end: float = END) -> np.ndarray:
    """The arrivals before end: running sums of exponential gaps of mean theta, gap n = the generator's n-th draw."""
    g, gaps = generator(seed, design, rep, "arrivals"), np.empty(0)
    while True:
        gaps = np.append(gaps, theta * g.standard_exponential(int(1.1 * end / theta) + 64))
        t = np.cumsum(gaps)
        if t[-1] >= end:
            return t[:np.searchsorted(t, end)]


def coarse_times(W: float, n: int, allowance: float = REPAIR / MTBF) -> tuple:
    """Assembly, cleaning, inspection of n customers: W/2, W (1 + 30/480) = 17 W/16, W."""
    return np.full(n, W / 2.0), np.full(n, W * (1.0 + allowance)), np.full(n, float(W))


def shocks(seed: int, design: int, rep: int, n: int) -> tuple:
    """Three standard normals and a uniform for each of the potential customers 0 .. n - 1 (the same whatever n is)."""
    return (*(generator(seed, design, rep, w).standard_normal(n) for w in ("assembly", "cleaning", "inspection")),
            generator(seed, design, rep, "failures").random(n))


def failure_count(u, lam) -> np.ndarray:
    """K ~ Poisson(lam) by inversion, the smallest k with u < P(K <= k): one uniform per customer."""
    u, lam = np.asarray(u, float), np.asarray(lam, float)
    k, j, p = np.zeros(u.shape, int), 0, np.exp(-lam)
    F = p.copy()
    while True:
        more = (u >= F) & ((p > 1e-17) | (j < lam))      # beyond the mode and p below rounding: F has stopped growing (u next to 1)
        if not more.any():
            return k
        j += 1
        k[more] = j
        p = p * lam / j
        F = F + p


def fine_times(W: float, z: tuple, cv: float = CV, mtbf: float = MTBF, repair: float = REPAIR) -> tuple:
    """Assembly, cleaning (with its repairs, D + 30 K), inspection from the shocks: lognormal, means W/2, W, W, log variance log(1 + cv^2)."""
    s = math.sqrt(math.log(1.0 + cv * cv))
    a, d, i = (mean * np.exp(s * v - s * s / 2.0) for mean, v in zip((W / 2.0, float(W), float(W)), z))
    return a, d + repair * failure_count(z[3], d / mtbf), i


def run(kind: str, x: Design, seed: int, design: int, rep: int, log=None) -> dict:
    """One replication of one design: the counts of simulate() and Y.  coarse and fine with the same (seed, design, rep) share the arrivals."""
    x = Design(*x)
    t = arrival_times(x.theta, seed, design, rep)
    if kind not in KINDS:
        raise ValueError(kind)
    times = coarse_times(x.W, len(t)) if kind == "coarse" else fine_times(x.W, shocks(seed, design, rep, len(t)))
    r = simulate(x.R, x.Q, x.M1, x.M2, t, *times, log=log)
    bad = violations(r, x)
    if bad:
        raise RuntimeError(f"{kind} {x} seed {seed} design {design} replication {rep}: broken conservation laws: {', '.join(bad)}")
    r["Y"] = revenue(r, x.M1, x.M2)
    return r
