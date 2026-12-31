"""Faults injected on purpose into v5.43: every one of them must make a check of test_v543.py fail.  Scores, directions, order of the claims and stream construction alone.  Run from the repository root:

    python -m tools.recall_direct.faults_v543 [--workers N] [number ... | from-to]

The machinery is v5.42's (tools/recall_switch/faults_v542.py)."""
from __future__ import annotations

import subprocess
import sys
from types import SimpleNamespace

from tools.recall_fast.filters import own
from tools.recall_switch import faults_v542 as F

P, SP, LA = "tools/recall_direct/", "docs/notes/v543_spec.md", "figs/recall/logs/s43_v543_run.sh"
ST, AR, RE, RP, RU = (f"{P}{f}.py" for f in ("streams", "arms", "readings", "report", "run_v543"))
WK = f"{P}walk.py"
FAULTS = [
    ("the drift is measured without the factor sqrt(5)", "drift", (ST, "at + size * math.sqrt(D) * L @", "at + size * L @")),
    ("the drift stops one batch early", "drift", (ST, "/ (LENGTH - 1.0)", "/ LENGTH")),
    ("every visit goes on where the last one ended", "drift", (ST, "        first.append(th)\n", "        first.append(last[-1] if c.drift and last else th)\n")),
    ("theta drifts but the responses do not", "drift", (ST, "for x, th in zip(X, theta)", "for x, th in zip(X, np.repeat(first, LENGTH, 0))")),
    ("the stream says that theta is constant", "drift", (ST, "truth.fam, X, Y, theta, S5.noise", "truth.fam, X, Y, np.repeat(first, LENGTH, 0), S5.noise")),
    ("the two sizes have directions of their own", "drift", (ST, "seed, 5, i])", "seed, 5, i, int(c.drift)])")),
    ("near returns start from the level, not from its last theta", "near", (ST, "truth, first[j], rows(j)", "truth, at[o], rows(j)")),
    ("the covariance is that of the wrong visit", "near", (ST, "truth, first[j], rows(j)", "truth, first[j], rows(i)")),
    ("first visits move too", "near", (ST, "if c.near and o in seen:", "if c.near and (o in seen or i and (seen.setdefault(o, i - 1) or True)):")),
    ("the cells with 4 rows have the last ones", "cells", (ST, "X[:, :c.rows].copy(), e[:, :c.rows]", "X[:, -c.rows:].copy(), e[:, -c.rows:]")),
    ("the answer whether a theta is identified is not used for levels", "cells", (ST, "if identified(family, truth, th):", "if identified(family, truth, th) or True:")),
    ("... nor for the ends of moves", "cells", (ST, "S5.APART) and ask(c.family, truth, th)", "S5.APART)")),
    ("everybody may build a study stream", "cells", (ST, "        if not real:\n            fail(\"a stream of the study", "        if False:\n            fail(\"a stream of the study")),
    ("the errors are those of theta at the start of a regime", "scores", (RU, "from tools.recall_range.scores import errors\n", "from tools.recall_range import scores as _s\n\n\ndef errors(x, truth, seg):\n    t = np.array(truth)\n    return _s.errors(x, np.repeat(t[::10], 10, 0), seg)\n\n")),
    ("the ratio is upside down", "words", (RE, "g = {k: ratio([v[a][s] for s in v[a]], [v[b][s] for s in v[a]])", "g = {k: ratio([v[b][s] for s in v[a]], [v[a][s] for s in v[a]])")),
    ("the large runs are not asked", "words", (RE, "if \"large\" in g else", "if False else")),
    ("one family is enough for a step", "words", (RE, "if any(v != BETTER for v in w.values()):", "if all(v != BETTER for v in w.values()):")),
    ("claims go on after a step that failed", "words", (RE, "            return got, s, f\"", "            if s[0] == \"BRPC\":\n                continue\n            return got, s, f\"")),
    ("`reset` comes before BRPC", "words", (RE, "for rival in (\"BRPC\", \"reset learned\"))", "for rival in (\"reset learned\", \"BRPC\"))")),
    ("the harm line names what is BETTER", "words", (RE, "bad = of(WORSE)", "bad = of(BETTER)")),
    ("SW breaks only where it is WORSE", "words", (RE, "if p[\"word\"] == WORSE or calm[r][\"word\"] == BETTER != p[\"word\"]]", "if p[\"word\"] == WORSE]")),
    ("not all the seeds that two cells share are used", "words", (RP, "seeds = [s for s in a[A.SW] if s in b[A.SW]]", "seeds = [*b[A.SW]][-len(a[A.SW]):] if len(b[A.SW]) == len(a[A.SW]) else [*a[A.SW]][:8]")),
    ("near returns are recorded from the level", "near", (ST, "np.abs(th - first[j]).max()", "np.abs(th - at[o]).max()")),
    ("a settled cell goes on", "walk", (WK, "if k > FULL and not inside(", "if k > ROUNDS and not inside(")),
    ("the walk stops where the choice is not inside", "walk", (WK, "if k > FULL and not inside(", "if k > FULL and inside(")),
    ("extra labels count the first one", "scores", (AR, "len({*best[a:a + n]}) - 1", "len({*best[a:a + n]})")),
]

if __name__ == "__main__":
    names = dict(P=P, SP=SP, LA=LA, FAULTS=FAULTS)
    run = SimpleNamespace(TimeoutExpired=subprocess.TimeoutExpired, run=lambda cmd, **k: subprocess.run([c.replace("recall_switch.test_v542", "recall_direct.test_v543") for c in cmd], **k))
    names.update(copy=own(F.copy, **names), look=own(F.look, P=P), check=own(F.check, subprocess=run))
    sys.exit(own(F.main, **names)())
