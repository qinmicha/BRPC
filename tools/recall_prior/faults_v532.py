"""Faults injected on purpose into v5.32: every one of them must make a check of test_v532.py fail.  Run from the repository root:

    python -m tools.recall_prior.faults_v532 [--workers N] [number ... | from-to]

As v5.31's (tools/recall_several/faults_v531.py): a fault is one or more edits of a temporary copy of this package, of the launcher and of the specification; before an edit its text must occur
exactly once in its file, and the checks themselves are not edited.  The named checks run on the copy, and one of them has to fail with its own words (a crash counts only where the fault says so).
Before the faults the unchanged copy has to pass every check that is named.  The faults aim at what decides the result; the filter's inherited parts are held by t_same."""
from __future__ import annotations

import os
import shutil
import subprocess
import sys
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
P, SP, LA = "tools/recall_prior/", "docs/notes/v532_spec.md", "figs/recall/logs/s32_v532_run.sh"
LW, FI, ST, SC, AR, RE, RP, RU, UN = (f"{P}{f}.py" for f in ("laws", "filters", "streams", "scores", "arms", "readings", "report", "run_v532", "unused"))
CRASH = "stops by itself"

# (what, checks, edits (file, old, new) ..[, CRASH])
FAULTS = [
    # ---- the weights of the laws
    ("pooled keeps no uniform part", "t_weights", (LW, "new, broad = 1.0 - m, m\n", "new, broad = 0.0, 1.0\n")),
    ("last takes the oldest cloud", "t_weights", (LW, "new, each[-1] = 1.0 - m, m", "new, each[0] = 1.0 - m, m")),
    ("both has the uniform part of ours", "t_weights", (LW, "new, each, broad = (1.0 - m) / 2.0, np.full(C, m / C), (1.0 - m) / 2.0", "new, each, broad = 1.0 - m, np.full(C, m / C), (1.0 - m) / 2.0")),
    ("ours forgets to divide by the number of clouds", "t_weights", (LW, "new, each = 1.0 - m, np.full(C, m / C)", "new, each = 1.0 - m, np.full(C, m / 3.5)")),
    ("a replaced cloud gets a new state", "t_weights", (LW, "k = hit[0][1] if hit else self.next", "k = self.next"), CRASH),
    ("the origin of a birth is shifted by one state", "t_weights", (LW, "parts[:, 1 + self.clouds[i].state] =", "parts[:, 2 + self.clouds[i].state] =")),
    # ---- the pooled law
    ("no truncation constant", "t_broad", (LW, " - math.log(self.inside))", ")")),
    ("the centre is no pseudo-regime", "t_broad", (LW, "(centre + M.sum(0)) / (C + 1.0)", "M.mean(0)")),
    ("the clouds' own spread is left out", "t_broad", (LW, " + sum(c.cov for c in clouds) + own.T", " + own.T")),
    ("one degree of freedom too few", "t_broad", (LW, "d, C + 3, (centre", "d, C + 2, (centre")),
    ("the predictive scale without its factor", "t_broad", (LW, "psi * (C + 2.0) / ((C + 1.0) * self.freedom)", "psi / self.freedom")),
    ("T is not divided by U in the weights", "t_grid", (FI, "J.fresh(s.theta) * BOX ** d", "J.fresh(s.theta)")),
    # ---- ihmm
    ("the present state may follow itself", "t_states", (LW, "            w[1 + states.index(j)] = 0.0\n", "            pass\n")),
    ("tables are counts", "t_states", (LW, "sum(row.get(k, 0) > 0 for row in self.n.values())", "sum(row.get(k, 0) for row in self.n.values())")),
    ("the start state has no table", "t_states", (LW, "for row in self.n.values()) for k in states]", "for j2, row in self.n.items() if j2 != START) for k in states]")),
    ("a passage is counted the wrong way round", "t_states", (LW, "            row = self.n.setdefault(self.now, {})\n            row[k] = row.get(k, 0) + 1", "            row = self.n.setdefault(k, {})\n            row[self.now] = row.get(self.now, 0) + 1")),
    ("a state after itself is counted", "t_states", (LW, "        if self.now != k:\n", "        if True:\n")),
    ("a merger leaves passages from the state to itself", "t_states", (LW, "        self.n.get(k, {}).pop(k, None)\n", "")),
    ("a merged state has no alias", "t_alias", (LW, "            self.alias[old] = k\n", "")),
    ("a merged state counts instead of the survivor", "t_alias", (LW, "who[1:][of == k].sum()", "who[1:][of == k][-1]")),
    ("a passage is counted before it is predicted", "t_states", (LW, "        if states and self.now not in (START, k):", "        self.n.setdefault(self.now, {})[k] = self.n.get(self.now, {}).get(k, 0) + 1\n        if states and self.now not in (START, k):")),
    ("all pairs weigh the same", "t_states", (LW, "q = np.exp(self.logs - self.logs.max())", "q = np.ones(len(self.logs))")),
    ("the present state is taken for certain", "t_states", (LW, "for p, j in zip(who, (None, *states)) if p > 0.0)", "for p, j in zip(np.eye(len(who))[int(np.argmax(who))], (None, *states)) if p > 0.0)")),
    ("the counts of a merged state are lost", "t_alias", (LW, "row[k] = row.get(k, 0) + row.pop(old)", "row.pop(old)")),
    ("the present state is read in another order", "t_states", (LW, ".sum() for k in states])", ".sum() for k in sorted(states)])")),
    ("after a Metropolis step the origin stays", "t_grid", (FI, "new[ok], there[ok], again[ok]", "new[ok], there[ok], origin[z[ok]] * 0.0 + np.eye(columns)[0]")),
    # ---- the oracle
    ("the oracle has news in every batch", "t_teller", (LW, "        if not t or t not in self.first:\n            return None\n        level = self.first[t]", "        if not t:\n            return None\n        level = int(self.truth[t])")),
    ("it takes a new level for a returning one", "t_teller", (LW, "if level not in self.truth[:t]:", "if level not in self.truth[:t + 1]:")),
    ("it gets the farthest cloud of the level", "t_teller", (LW, "return min(of)[1] if of else None", "return max(of)[1] if of else None")),
    ("it hears new where the level left no cloud", "t_teller", (LW, "return min(of)[1] if of else None", "return min(of)[1] if of else NEW")),
    ("a cloud's level is that of its first batch", "t_teller", (LW, "int(np.bincount(truth[c.first:c.last + 1]).argmax())", "int(truth[c.first])")),
    ("a closure is known one batch too early", "t_teller", (LW, "for c in closures if c.batch < t}", "for c in closures if c.batch <= t}")),
    ("every arm is told", "t_teller", (AR, 'return Teller(theta, segments) if arm == "oracle" else None', "return Teller(theta, segments)")),
    # ---- the filter
    ("the hazard differs between arms", "t_same", (FI, "h, p = counts.hazard(t), counts.law()\n        J = memory", "h, p = counts.hazard(t) * (1.0 if arm == 'reset' or not t else 0.9), counts.law()\n        J = memory")),
    ("a cloud's particles without its weight", "t_grid", (FI, "np.repeat(J.each[J.used], ATOMS) / ATOMS", "np.repeat(J.each[J.used] * 0.0 + 0.5 / len(J.used), ATOMS) / ATOMS")),
    ("the mass by origin is that of all births", "t_grid", (FI, "w[born == t] @ origin[born == t], w[born", "w @ origin, w[born")),
    ("arms without clouds get fewer places", "t_budget", (FI, "ATOMS * (len(J.clouds) - len(J.used)) * equal", "0")),
    ("ours gets the extra places too", "t_budget", (FI, "(len(J.clouds) - len(J.used)) * equal", "len(J.clouds) * equal")),
    ("one large repetition", "t_repetitions", (AR, "REPETITIONS + i) for i in range(REPETITIONS)] for", "REPETITIONS + i) for i in range(1)] for")),
    ("the large runs repeat the ordinary random numbers", "t_repetitions", (AR, "REPETITIONS + i) for i in range(REPETITIONS)] for", "i) for i in range(REPETITIONS)] for")),
    # ---- the streams
    ("anybody gets a stream of the study", "t_streams", (ST, "    if any(lo <= int(n) <= hi for n in numbers for lo, hi in BLOCKS):", "    if False:")),
    ("N is made of fewer levels that return", "t_streams", (ST, "N=(15, 1, 10)", "N=(5, 3, 10)")),
    ("K is spread twice as wide", "t_streams", (ST, "CENTRE, SPREAD = (0.9, 2.1), 0.3", "CENTRE, SPREAD = (0.9, 2.1), 0.6")),
    ("C has generators of its own", "t_streams", (ST, 'if u.cell == "C" else [TAG', 'if u.cell == "Z" else [TAG')),
    ("s31 is opened", "t_unused", (UN, 'CLOSED = ("figs/recall/s31",)', 'CLOSED = ("figs/recall/s99",)')),
    # ---- the scores
    ("first visits count as returns", "t_scores", (SC, "RETURN if level in seen else FIRST", "RETURN if level in seen or level > 1 else FIRST")),
    ("the opening regime is a first visit", "t_scores", (SC, "OPENING if not seen else RETURN", "FIRST if not seen else RETURN")),
    ("three batches after a change", "t_scores", (SC, "EARLY, NEAR, BINS = 2,", "EARLY, NEAR, BINS = 3,")),
    ("the estimates of the repetitions are averaged, not their errors", "t_scores", (SC, "e = np.mean([((np.asarray(v, float) - np.asarray(truth, float)) ** 2).mean(1) for v in thetas], 0)", "e = ((np.mean(thetas, 0) - np.asarray(truth, float)) ** 2).mean(1)")),
    ("the categories depend on what came true", "t_scores", (SC, "for k, o in of.items() if o == l) for l in earlier)])", "for k, o in of.items() if (o == l if v and l == v.level else o != (v.level if v else -1) and l == earlier[-1])) for l in earlier)])")),
    ("two states of one level are not added up", "t_scores", (SC, "*(sum(run.now[t, 1 + k] for k, o in of.items() if o == l) for l in earlier)", "*(max([run.now[t, 1 + k] for k, o in of.items() if o == l], default=0.0) for l in earlier)")),
    ("a return comes true in any batch", "t_scores", (SC, "back[1].append(v is not None and of[k] == v.level)", "back[1].append(of[k] == level[t])")),
    ("states without mass are left out of the table", "t_scores", (SC, "        for k in run.stored[t]:", "        for k in [k for k in run.stored[t] if run.now[t, 1 + k] > 0.0]:")),
    ("a false return by label from the last batch's births alone", "t_scores", (SC, "run.now[t, 1:].sum() + run.before[t, 1:].sum() > 0.5", "run.now[t, 1:].sum() > 0.5")),
    ("one coordinate near a level is enough", "t_scores", (SC, "np.abs(theta[v.first + EARLY - 1] - truth[start[o]]).max()", "np.abs(theta[v.first + EARLY - 1] - truth[start[o]]).min()")),
    ("reset and pooled get a score for what they do not say", "t_scores", (SC, "arm in NAMING\n", "True\n")),
    # ---- the readings and the report
    ("a word without the large runs", "t_readings", (RE, "return a if a == b else WITHHELD", "return a")),
    ("Q1 is supported by one cell", "t_readings", (RE, "yes = all(v == BETTER", "yes = any(v == BETTER")),
    ("Q1 without the sentence on K", "t_readings", (RE, '"." if q2["K", "ALL"] == BETTER', '"." if q2["C", "ALL"] == BETTER')),
    ("Q3 does not name the right window", "t_readings", (RE, '{("K", "FIRST"): "in the first two batches of new regimes in K", ("N", "ALL"): "over all batches in N, where nothing returns"}', '{("N", "ALL"): "in the first two batches of new regimes in K", ("K", "FIRST"): "over all batches in N, where nothing returns"}')),
    ("Q4 hides opposite words", "t_readings", (RE, "    elif worse:\n", "    elif False:\n")),
    ("Q3 asks for harm in both", "t_readings", (RE, "if harm else WITHHELD if", "if len(harm) > 1 else WITHHELD if")),
    ("Q4: a withheld cell counts as not worse", "t_readings", (RE, "if better and not worse and WITHHELD not in v:", "if better and not worse:")),
    ("Q4: N can recommend", "t_readings", (RE, 'BETTER in (q4["C", "ALL"], q4["K", "ALL"])', "BETTER in v")),
    ("Q3 reads returns", "t_readings", (RE, '(("K", "FIRST"), ("N", "ALL"))', '(("K", "RET"), ("N", "ALL"))')),
    ("the ratio is upside down", "t_report", (RP, "return X.ratio([a[k] for k in both], [b[k] for k in both])", "return X.ratio([b[k] for k in both], [a[k] for k in both])")),
    ("the large run is the ordinary one", "t_report", (RP, '(contrast(theta, cell, way, pair, score) for way in ("ordinary", "large"))\n            more = {arm: {s: mean(theta, cell, "large"', '(contrast(theta, cell, way, pair, score) for way in ("ordinary", "ordinary"))\n            more = {arm: {s: mean(theta, cell, "ordinary"')),
    ("a table of R4 without the word", "t_report", (RP, "*of_probabilities(prob, plant, mark)]", "*of_probabilities(prob, plant)]")),
    ("every ensemble counts as a stream", "t_report", (RP, "out.setdefault(k[0] if isinstance(k, tuple) else k, [])", "out.setdefault(k, [])")),
    # ---- runner and launcher
    ("the specification has another number of streams", "t_launch", (SP, "36 streams, 32140-32175", "36 streams, 32140-32174"), CRASH),
    ("a failed job does not matter to the launcher", "t_launch", (LA, '    echo "ALLDONE $(date)" >> "$LOG"\n    exit 1\n', '    echo "ALLDONE $(date)" >> "$LOG"\n    exit 0\n')),
    ("changed code goes unseen", "t_launch", (RU, "for p in (*RUNS, *USED)}}", "for p in USED}}")),
]


def copy(to: Path) -> None:
    """The files of this version as files of the copy's own, links to everything else at the top, in tools/, docs/notes/ and figs/recall/."""
    own = {"tools", "docs", "figs", ".git"}
    for d in (P, "docs/notes", "figs/recall/logs"):
        (to / d).mkdir(parents=True)
    for f in (ROOT / P).glob("*.py"):
        shutil.copy(f, to / P / f.name)
    for f in (SP, LA):
        shutil.copy(ROOT / f, to / f)
    for d in ("", "tools", "docs", "docs/notes", "figs", "figs/recall", "figs/recall/logs"):
        for f in (ROOT / d).iterdir():
            at = to / d / f.name
            if not at.exists() and not (d == "" and f.name in own):
                at.symlink_to(f)
    (to / ".git").symlink_to(ROOT / ".git")


def look(root: Path, edits) -> list:
    """The edits whose text is not there exactly once, or whose file is not the copy's own or holds the checks."""
    return [f"{f}: {(root / f).read_text(encoding='utf-8').count(old)} times: {old[:90]!r}" for f, old, new in edits
            if old == new or f == f"{P}test_v532.py" or (root / f).read_text(encoding="utf-8").count(old) != 1 or not (root / f).resolve().is_relative_to(root)]


def check(root: Path, tests: str) -> tuple:
    """(kind: passed, failed, crashed or hangs; the words) of the checks on a copy, which comes first on the path."""
    env = {k: v for k, v in os.environ.items() if not k.startswith(("BRPC_", "PYTHONPATH"))}
    try:
        r = subprocess.run([sys.executable, "-W", "ignore", "-m", "tools.recall_prior.test_v532", *tests.split()], cwd=root, capture_output=True, text=True, timeout=1500,
                           env=dict(env, OMP_NUM_THREADS="1", PYTHONDONTWRITEBYTECODE="1", PYTHONPATH=str(root)))
    except subprocess.TimeoutExpired:
        return "hangs", ""
    said = [v[6:] for v in r.stdout.splitlines() if v.startswith("FAIL")]
    if r.returncode == 0:
        return "passed", ""
    return ("failed", said[0]) if said else ("crashed", (r.stderr.strip().splitlines() or ["no words"])[-1])


def main(argv=None) -> int:
    pick, t0, bad, given, workers = set(), time.perf_counter(), [], list(sys.argv[1:] if argv is None else argv), 1
    if given[:1] == ["--workers"]:
        workers, given = int(given[1]), given[2:]
    for v in given:
        a, b = (v.split("-") * 2)[:2]
        pick |= set(range(int(a), int(b) + 1))
    if pick - set(range(1, len(FAULTS) + 1)):
        raise SystemExit(f"the faults are 1 to {len(FAULTS)}")
    todo = [(k, *f) for k, f in enumerate(FAULTS, 1) if not pick or k in pick]
    with tempfile.TemporaryDirectory() as td:
        home = Path(td).resolve()
        copy(home / "clean")
        wrong = [f"fault {k} ({what}): {v}" for k, what, _, *edits in todo for v in look(home / "clean", [e for e in edits if e != CRASH])]
        if wrong:
            raise SystemExit("\n".join(wrong))
        print(f"{len(todo)} faults: every text occurs exactly once in its file", flush=True)
        every = " ".join(sorted({t for _, _, tests, *_ in todo for t in tests.split()}))
        kind, words = check(home / "clean", every)
        print(f"the unchanged copy, {every}: {kind} {words}", flush=True)
        if kind != "passed":
            return 1

        def one(fault: tuple) -> tuple:
            k, what, tests, *edits = fault
            root, stops = home / f"f{k}", edits[-1] == CRASH
            copy(root)
            for f, old, new in (e for e in edits if e != CRASH):
                (root / f).write_text((root / f).read_text(encoding="utf-8").replace(old, new), encoding="utf-8")
            kind, words = check(root, tests)
            shutil.rmtree(root)
            return k, what, tests, kind, words, kind == "failed" or (stops and kind == "crashed")

        with ThreadPoolExecutor(workers) as pool:
            for k, what, tests, kind, words, caught in pool.map(one, todo):
                bad += [k] * (not caught)
                print(f"{'caught' if caught else 'NOT CAUGHT':10s} {k:3d} {what}  [{tests}: {kind}] {words[:170]}", flush=True)
    print(f"{len(todo) - len(bad)} of {len(todo)} faults caught ({time.perf_counter() - t0:.0f} s)" + f"; NOT caught: {bad}" * bool(bad))
    return int(bool(bad))


if __name__ == "__main__":
    sys.exit(main())
