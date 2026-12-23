"""A second simulator of the factory of v5.18, for the tests only: slow, and written from the sentences of docs/notes/v518_spec.md, not from
factory.py.  On purpose nothing is shared and the construction differs: machines are objects with a state, every instant looks at every one of
them (no event queue), a failure and the end of a repair are events of their own, dispatch makes one move and then looks at everything again,
and time is exact: with unit = exact all times are integers (multiples of 2^-80 min), so simultaneous events are simultaneous and no sum is
rounded.  unit = float adds the same doubles as factory.simulate and can be compared bit for bit.

equations() is a third view, without events or a clock: the recursions a finished log has to satisfy."""
from __future__ import annotations

import math
from bisect import insort
from fractions import Fraction

SCALE = 1 << 80


def exact(x) -> int:
    v = Fraction(x) * SCALE
    if v.denominator != 1:
        raise ValueError(f"{x} is not a multiple of 2^-80")
    return int(v)


class Machine:
    """state: free, working, repair, finished (holds the bicycle until it can move on)."""

    def __init__(self, stage: str, number: int):
        self.stage, self.number, self.state = stage, number, "free"
        self.bicycle = self.since = self.left = self.ready = self.entered = self.done = None
        self.to_failure = None                           # productive time to the next failure; None: never

    def start(self, now, bicycle, work):
        self.state, self.bicycle, self.since, self.left, self.entered = "working", bicycle, now, work, now

    def next_change(self):
        """When it finishes, fails or is repaired; None: nothing to come."""
        if self.state == "working":
            return self.since + (self.left if self.to_failure is None else min(self.left, self.to_failure))
        return self.ready if self.state == "repair" else None

    def release(self):
        self.state, self.bicycle = "free", None


def reference(R, Q, M1, M2, arrivals, assembly, cleaning, inspection, points=None, clocks=None, end=14400.0, places=6, lead=480.0, repair=30.0,
              unit=float) -> dict:
    """cleaning: the work itself, WITHOUT repairs when failures are given.  points: {customer: productive minutes of its cleaning at which the
    cleaner fails, ascending}; clocks: per cleaner an endless iterator of productive minutes from one failure to the next (the process as the
    specification states it).  Returns the counts of factory.simulate, log (its events), down (failures and ends of repairs) and failed
    {customer: number of failures}."""
    arrivals, assembly, cleaning, inspection = ([unit(float(v)) for v in a] for a in (arrivals, assembly, cleaning, inspection))
    end, lead, repair, zero = unit(end), unit(lead), unit(repair), unit(0.0)
    assembler = Machine("assembler", 1)
    cleaners = [Machine("cleaner", k + 1) for k in range(M1)]
    inspectors = [Machine("inspector", k + 1) for k in range(M2)]
    everyone = [assembler, *cleaners, *inspectors]
    on_hand, outstanding, buffer = R + Q, [], []
    lost = issued = shipped = ordered = received = coming = 0
    held, now, log, down, failed = zero, zero, [], [], {}
    service, blocked = {m: zero for m in everyone}, {m: zero for m in everyone}

    def next_failure(cleaner):
        """Productive time from now to the next failure of a cleaner that starts a cleaning or goes on after a repair; None: none."""
        if clocks is not None:
            return unit(float(next(clocks[cleaner.number - 1])))
        p, k = [zero, *(unit(float(v)) for v in (points or {}).get(cleaner.bicycle, ()))], failed.get(cleaner.bicycle, 0)
        return p[k + 1] - p[k] if k + 1 < len(p) else None

    if clocks is not None:                               # the clock of a cleaner starts with the factory and runs on from bicycle to bicycle
        for c in cleaners:
            c.to_failure = next_failure(c)

    def leave(machine):
        blocked[machine] += now - machine.done
        machine.release()

    def one_move() -> bool:
        """The first move that is possible, looking downstream first; False when nothing can move."""
        nonlocal on_hand, issued, ordered
        lowest = lambda machines: min((m for m in machines if m.state == "free"), key=lambda m: m.number, default=None)
        finished = [m for m in cleaners if m.state == "finished"]
        to = lowest(inspectors)
        if finished and to:
            cleaner = min(finished, key=lambda m: (m.done, m.number))
            to.start(now, cleaner.bicycle, inspection[cleaner.bicycle])
            log.append((now, "inspect", cleaner.bicycle, to.number))
            leave(cleaner)
            return True
        to = lowest(cleaners)
        if assembler.state == "finished" and to:
            to.start(now, assembler.bicycle, cleaning[assembler.bicycle])
            if clocks is None:
                to.to_failure = next_failure(to)
            log.append((now, "clean", assembler.bicycle, to.number))
            leave(assembler)
            return True
        if assembler.state == "free" and buffer and on_hand > 0:
            assembler.start(now, buffer[0], assembly[buffer[0]])
            log.append((now, "assemble", buffer.pop(0), 1))
            on_hand -= 1
            issued += 1
            if on_hand + Q * len(outstanding) <= R:
                outstanding.append(now + lead)
                ordered += 1
                log.append((now, "order", ordered, None))
            return True
        return False

    while True:
        changes = [m.next_change() for m in everyone if m.next_change() is not None] + outstanding + arrivals[coming:coming + 1]
        if not changes or min(changes) >= end:
            break
        # accrue holding cost
        held += on_hand * (min(changes) - now)
        now = min(changes)
        # receive deliveries
        for d in [d for d in outstanding if d == now]:
            outstanding.remove(d)
            on_hand += Q
            received += 1
            log.append((now, "delivery", received, None))
        # finish services and repairs; a failure happens only where the service does not end now
        for m in everyone:
            if m.state == "working" and m.since + m.left == now:
                if m.to_failure is not None:
                    m.to_failure -= m.left
                service[m] += now - m.entered
                m.state, m.done = "finished", now
                log.append((now, dict(assembler="assembled", cleaner="cleaned", inspector="shipped")[m.stage], m.bicycle, m.number))
                if m.stage == "inspector":
                    shipped += 1
                    m.release()
            elif m.state == "repair" and m.ready == now:
                m.state, m.since, m.to_failure = "working", now, next_failure(m)
                down.append((now, "repaired", m.bicycle, m.number))
            elif m.state == "working" and m.to_failure is not None and m.since + m.to_failure == now:
                m.left -= m.to_failure
                m.state, m.ready, m.to_failure = "repair", now + repair, None
                failed[m.bicycle] = failed.get(m.bicycle, 0) + 1
                down.append((now, "failure", m.bicycle, m.number))
        # dispatch until nothing moves
        while one_move():
            pass
        # arrivals by id, dispatch after each
        while coming < len(arrivals) and arrivals[coming] == now:
            if len(buffer) >= places:
                lost += 1
                log.append((now, "lost", coming, None))
            else:
                buffer.append(coming)
                log.append((now, "accepted", coming, None))
            coming += 1
            while one_move():
                pass
    held += on_hand * (end - now)
    for m in everyone:
        if m.state in ("working", "repair"):
            service[m] += end - m.entered
        elif m.state == "finished":
            blocked[m] += end - m.done
    back = (lambda v: float(Fraction(v, SCALE))) if unit is exact else float
    total = lambda d: [back(sum((d[m] for m in g), zero)) for g in ([assembler], cleaners, inspectors)]
    events = lambda v: [(back(t), *e) for t, *e in v]
    return dict(N=len(arrivals), lost=lost, waiting=len(buffer), wip=sum(m.state != "free" for m in everyone), A=issued, S=shipped, O=ordered,
                received=received, stock=on_hand, held=back(held), work=total(service), blocked=total(blocked), log=events(log),
                down=events(down), failed=failed)


# ------------------------------------------------------------------------------------------------------------ the recursions of a log
def equations(log: list, R, Q, M1, M2, arrivals, assembly, cleaning, inspection, end=14400.0, places=6, lead=480.0) -> list:
    """What is wrong with a log (nothing: []).  Bicycle j = the j-th accepted customer (first come, first served: also the j-th assembled).  With s,
    e, g, h the starts of assembly, cleaning, inspection and the shipment, and f = s + assembly, c = e + cleaning:

        s_j = max(arrival_j, e_(j-1), k_j)         the assembler is empty again when j - 1 enters cleaning; k_j = when kit j is there: 0 for the
                                                   first R + Q kits, else s_(mQ) + 480 with m = ceil((j - R - Q) / Q) (order m follows issue mQ)
        e_j = max(f_j, M1-th largest g_i, i < j)   fewer than M1 earlier bicycles are still in cleaning
        g   : in the order of (c, cleaner)         g = max(c, M2-th largest h of those that went before)
        h_j = g_j + inspection_j
        n is accepted iff fewer than six accepted customers before it have s > arrival_n

    Every time is the maximum of earlier ones, so these equations have one solution, and it is the work-conserving one.  A time that did not
    come before the end has to be at or after the end by the same formula.  Compared exactly (the maxima add nothing)."""
    at, machine = {}, {}
    for t, what, n, m in log:
        if (what, n) in at:
            return [f"{what} {n} twice"]
        at[what, n], machine[what, n] = t, m
    inf, bad, T = math.inf, [], [float(t) for t in arrivals]
    acc = [n for n in range(len(T)) if ("accepted", n) in at]
    see = lambda what, n: at.get((what, n), inf)

    def expect(what, n, value):
        got = see(what, n)
        if not (got == value if value < end else got == inf):
            bad.append(f"{what} {n}: at {got}, should be {value}")
    largest = lambda v, k: v[-k] if len(v) >= k else 0.0           # of an ascending list
    s, e = [see("assemble", n) for n in acc], [see("clean", n) for n in acc]
    left, waits = [], []                                           # ascending starts of inspection of the earlier ones; starts of assembly
    j = 0
    for n, t in enumerate(T):
        while waits and waits[0] <= t:
            waits.pop(0)
        if (len(waits) < places) != (("accepted", n) in at) or (("accepted", n) in at) == (("lost", n) in at) or \
                see("accepted" if ("accepted", n) in at else "lost", n) != t:
            bad.append(f"customer {n} at {t}: {len(waits)} of {places} places taken, accepted {('accepted', n) in at}")
        if ("accepted", n) not in at:
            continue
        j += 1                                                     # bicycle j, counted from 1
        m = -((R + Q - j) // Q)                                    # ceil((j - R - Q) / Q)
        kit = 0.0 if j <= R + Q else s[m * Q - 1] + lead
        expect("assemble", n, max(t, e[j - 2] if j > 1 else 0.0, kit))
        f = s[j - 1] + float(assembly[n])
        expect("assembled", n, f)
        expect("clean", n, max(f, largest(left, M1)))
        expect("cleaned", n, e[j - 1] + float(cleaning[n]))
        insort(left, see("inspect", n))
        insort(waits, s[j - 1])
    order = sorted((see("cleaned", n), machine.get(("cleaned", n)) or 0, n) for n in acc)
    gone = []
    for c, _, n in order:
        expect("inspect", n, max(c, largest(gone, M2)))
        h = see("inspect", n) + float(inspection[n])
        expect("shipped", n, h)
        insort(gone, see("shipped", n))
    for k in range(len(acc) // Q):                                 # order k + 1 at the issue of kit (k + 1) Q, received a lead time later
        expect("order", k + 1, s[(k + 1) * Q - 1])
        expect("delivery", k + 1, s[(k + 1) * Q - 1] + lead)
    kinds = ("accepted", "lost", "assemble", "assembled", "clean", "cleaned", "inspect", "shipped", "order", "delivery")
    extra = [k for k in at if k[0] not in kinds or (k[0] in kinds[2:8] and ("accepted", k[1]) not in at)
             or (k[0] in kinds[8:] and not 1 <= k[1] <= len(acc) // Q)]
    return bad + [f"unexpected {k}" for k in extra]
