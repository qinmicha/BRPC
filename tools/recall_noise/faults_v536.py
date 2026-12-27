"""Faults injected on purpose into v5.36: every one of them must make a check of test_v536.py fail.  Run from the repository root:

    python -m tools.recall_noise.faults_v536 [--workers N] [number ... | from-to]

As v5.33's (tools/recall_apart/faults_v533.py): a fault is one or more edits of a temporary copy of this package, of the launcher and of the specification; before an edit its text must occur
exactly once in its file, and the checks themselves are not edited.  The named checks run on the copy, and one of them has to fail with its own words (a crash counts only where the fault says so).
Before the faults the unchanged copy has to pass every check that is named.  """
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
P, SP, LA = "tools/recall_noise/", "docs/notes/v536_spec.md", "figs/recall/logs/s36_v536_run.sh"
ST, FI, SC, AR, RE, RP, RU, UN = (f"{P}{f}.py" for f in ("streams", "filters", "scores", "arms", "readings", "report", "run_v536", "unused"))
CRASH = "stops by itself"

# (what, checks, edits (file, old, new) ..[, CRASH])
FAULTS = [
    # ---- streams
    ("a stream too few with five parameters", "t_streams", (ST, "5: range(36000, 36024)", "5: range(36000, 36023)")),
    ("5 rows in place of 4", "t_streams", (ST, "    rows: int = 4\n", "    rows: int = 5\n")),
    ("the first four rows are not R20's", "t_streams", (ST, "S5.INPUTS))[:, :c.rows], r.st", "S5.INPUTS))[:, -c.rows:], r.st")),
    ("three loud levels", "t_streams", (ST, "LOUD, LOUDER = 0.6, 2", "LOUD, LOUDER = 0.6, 3")),
    ("loud by visit, not by level", "t_streams", (ST, "Y = clean + sd[level][:, None] * e", "Y = clean + np.repeat(np.tile(sd, VISITS), LENGTH)[:, None] * e")),
    ("told forgets the loud noise", "t_streams", (ST, "variance(truth, v) - S5.NOISE ** 2 + q ** 2 for", "variance(truth, v) for")),
    ("told is one level's for all", "t_streams", (ST, "for v, q in zip(at, sd)])[level]", "for v, q in zip(at, sd)])[level * 0]")),
    ("anybody builds a stream of the study", "t_streams", (ST, "        if not real:\n            fail(\"a stream of the study is built", "        if False:\n            fail(\"a stream of the study is built")),
    ("the guard forgets the redraws", "t_streams", (ST, "BLOCKS = ((36000, 36299), (4800, 4839))", "BLOCKS = ((36000, 36299),)")),
    ("the search forgets the redraws", "t_unused", (UN, "9[0-4]\\d)|48[0-3]\\d)", "9[0-4]\\d))")),
    ("the search takes grid points for a redraw", "t_unused", (UN, "(?<!POINTS., )", "")),
    # ---- the filter
    ("the density without the change of shape", "t_density", (FI, "z = lambda a, b: gammaln(a) + log_lower", "z = lambda a, b: log_lower")),
    ("half the rows", "t_density", (FI, "return z(a + 0.5 * n, b", "return z(a + 0.25 * n, b")),
    ("no floor", "t_density", (FI, "gammaln(a) + log_lower(a, b / self.floor) - a * np.log(b)", "gammaln(a) - a * np.log(b)")),
    ("small probabilities become nothing", "t_density", (FI, "low = p < 1e-200                                      #", "low = p < -1.0                                        #"), CRASH),
    ("the recorded law has no floor", "t_density", (FI, "gammaincinv(a, np.where(low, 0.5, u * p))", "gammaincinv(a, np.where(low, 0.5, u))")),
    ("a change keeps b", "t_density", (FI, "return phi * a, phi * b", "return phi * a, b")),
    ("a change knows 50 rows", "t_density", (FI, "SHAPE, KEEP = 1.0, 5.0", "SHAPE, KEEP = 1.0, 25.0")),
    ("a change forgets nothing", "t_brute t_density", (FI, "a0, b0 = s.passed(a1[i], b1[i])", "a0, b0 = a1[i], b1[i]")),
    ("new regimes start from the prior", "t_brute", (FI, "a0, b0 = s.passed(a1[i], b1[i])", "a0, b0 = np.full(m, SHAPE), np.full(m, SHAPE * floor)")),
    ("a regime starts twice as noisy", "t_brute", (FI, "a0, b0 = np.full(m, SHAPE), np.full(m, SHAPE * floor)", "a0, b0 = np.full(m, SHAPE), np.full(m, 2 * SHAPE * floor)")),
    ("the plug's likelihood stays in the weight", "t_brute", (FI, "v.logv - np.where(inside, world.log(t, v.theta), 0.0)", "v.logv")),
    ("the batch is judged by its own rows alone", "t_brute", (FI, "l = s.log(a0, b0, rows + n, S + e) - s.log(a0, b0, rows, S)", "l = s.log(a0, b0, n, e)")),
    ("the past rows are miscounted", "t_brute", (FI, "e, rows = world.sse(t, t, th, s.v), n * (t - born)", "e, rows = world.sse(t, t, th, s.v), n * (t - born + 1)")),
    ("a moved particle keeps its old SSE", "t_brute", (FI, "th[to], prior0[to], S[to], origin[to] = new[ok], lj2[ok], S2[ok], again[ok]", "th[to], prior0[to], origin[to] = new[ok], lj2[ok], again[ok]")),
    ("the Metropolis step has the variance of the present batch's rows only", "t_brute", (FI, "s.log(a0[z[of]], b0[z[of]], n * (t - b), S2[of])", "s.log(a0[z[of]], b0[z[of]], n, S2[of])")),
    ("the constant of the normal law is missing", "t_density", (FI, " - 0.5 * n * math.log(2.0 * math.pi)", "")),
    ("the interval is that of half the rows", "t_calibrated", (FI, "a1, b1 = a0 + 0.5 * n * (t - born + 1), b0 + 0.5 * S", "a1, b1 = a0 + 0.25 * n * (t - born + 1), b0 + 0.25 * S")),
    ("`rule` is served as told", "t_same", (AR, 'told(st) if noise == "told" else st', "told(st)")),
    ("fewer tries for an arm with stored clouds", "t_same", (FI, "tries(a, t) - a.jump - ATOMS * len(J.used)", "tries(a, t) - a.jump - 2 * ATOMS * len(J.used)")),
    ("`mix` without its pooled part", "t_same", (FI, 'mix="both"', 'mix="ours"')),
    ("a stay weight without 1 - h", "t_same", (FI, "math.log(1.0 - h) + l", "l")),
    ("`running` uses the batch itself", "t_running", (FI, "self.world.s2[t] = max(self.total / self.n, self.floor)", "self.world.s2[t] = max((self.total + self.world.rows * self.world.s2[t]) / (self.n + self.world.rows), self.floor)")),
    ("`running` without a floor", "t_running", (FI, "max(self.total / self.n, self.floor)", "self.total / self.n")),
    ("`running` counts the known noise as 20 rows", "t_running", (FI, "floor, 2.0 * SHAPE * floor, 2.0 * SHAPE", "floor, 20.0 * SHAPE * floor, 20.0 * SHAPE")),
    ("`running` takes the best particle's SSE", "t_running", (FI, "float(w @ sse)", "float(sse.min())")),
    ("ancestors in the order of the places", "t_ancestors", (FI, "g.permutation(systematic(w, m, g))", "systematic(w, m, g)")),
    ("the filter changes the stream", "t_arms", (FI, "replace(st, s2=np.array(st.s2, float))", "st")),
    ("the plant's shared numbers are changed", "t_plant", (FI, "like.pf.s2 = np.array(like.pf.s2, float)", "pass"), CRASH),
    ("the plant's SSE keeps the s^2", "t_plant", (FI, "self.like.pf.s2, 1.0 / v", "self.like.pf.s2, self.like.pf.s2")),
    ("the plant's floor is the synthetic one", "t_plant", (AR, "float(o.sh.lik.s2f)\n", "NOISE ** 2\n")),
    ("the plant's theta in box units", "t_plant", (AR, "p, lo + (hi - lo) * r.mean / BOX, truth", "p, r.mean, truth")),
    ("the large runs repeat the ordinary numbers", "t_arms", (AR, "REPETITIONS + n) for n", "n) for n")),
    ("large runs for no law at 20 rows", "t_arms", (AR, 'R20=("rule", "learned", "running"))', 'R20=("rule",))')),
    # ---- scores and readings
    ("the variance's law upside down", "t_scores", (SC, "np.log(q[:, :, 1] / v)", "np.log(v / q[:, :, 1])")),
    ("the opening regime counts", "t_scores", (SC, "later = np.arange(v.shape[1]) >= segments[0][1]", "later = np.arange(v.shape[1]) >= 0")),
    ("the batch after a change counts as elsewhere", "t_scores", (SC, "rest = ~at & ~after &", "rest = ~at &")),
    ("a normal interval in place of Student's", "t_readings", (RE, "float(student.ppf(1.0 - LEVEL / 2.0, n - 1))", "1.96")),
    ("better and worse exchanged", "t_readings", (RE, 'BETTER if g["high"] < 1.0', 'BETTER if g["high"] > 1.0')),
    ("a loss of 20 % passes", "t_readings", (RE, "LEVEL, LIMIT, SHARE = 0.05, 1.10, 0.5", "LEVEL, LIMIT, SHARE = 0.05, 1.20, 0.5")),
    ("large runs are not asked about the loss", "t_readings", (RE, "for g in (ordinary, large or ordinary))", "for g in (ordinary, ordinary))")),
    ("withheld passes for undecided", "t_readings", (RE, "for w in (NOTHING, WITHHELD) if w in words", "for w in (NOTHING,) if w in words")),
    ("a claim jumps over a failure", "t_readings", (RE, "            return out, c\n", "            continue\n")),
    ("Q2 asks for the same word again", "t_readings", (RE, "all(held.values())", "all(held.values()) and WITHHELD not in [plenty[q, p] for p in held]")),
    ("one prior within the bound is enough", "t_readings", (RE, "else all(held.values())", "else any(held.values())")),
    ("a loss within the bound is not named in Q2", "t_readings", (RE, "if held[p] and plenty[q, p] == WORSE else", "if False else")),
    ("a loss within the bound is not named in the recommendation", "t_readings", (RE, "if q == best and w == WORSE]", "if False]")),
    ("a loss within the bound is a veto again", "t_readings", (RE, "and kept[q] is True for q in NEW}", "and kept[q] is True and WORSE not in [w for (k, _), w in plenty.items() if k == q] for q in NEW}")),
    ("the recommendation hides the harm", "t_readings", (RE, "It has {len(harm[best])} HARM places", "It has HARM places")),
    ("two priors are enough against `running`", "t_readings", (RE, "if all(w == BETTER for (_, k)", "if any(w == BETTER for (_, k)")),
    ("a conflict is no conflict", "t_readings", (RE, "    if good and bad:\n", "    if False:\n")),
    ("R20 decides between the two laws", "t_readings", (RE, 'CONTEST = ("R4", "V4")', 'CONTEST = ("R4", "R20")')),
    ("Q5 hides a single prior", "t_readings", (RE, 'if len({*v.values()}) == 1 else', 'if True else')),
    ("harm is not listed", "t_readings", (RE, '(["; ".join(harm[q]) + "."] if harm[q] else [])', "[]")),
    ("no harm although there is no word", "t_readings", (RE, '"HARM NOT SHOWN" if not dumb[q] else', '"HARM NOT SHOWN" if True else')),
    ("a law is recommended in spite of Q2", "t_readings", (RE, " and kept[q] is True for q in NEW}", " for q in NEW}")),
    ("one law needs no gain", "t_readings", (RE, 'gain[q, "R4"] == BETTER and', '(q == "running" or gain[q, "R4"] == BETTER) and')),
    ("the gain is asked in another order", "t_readings", (RE, 'FEW, MANY, BORROW = ("R4", "V4", "C4")', 'FEW, MANY, BORROW = ("V4", "R4", "C4")')),
    # ---- the report
    ("theirs over ours", "t_report", (RP, "X.ratio([a[s][score] for s in a], [b[s][score] for s in a]) if a and b", "X.ratio([b[s][score] for s in a], [a[s][score] for s in a]) if a and b")),
    ("the half-way point is `told`", "t_report", (RP, "b[s][score] ** (1 - X.SHARE) * c[s][score] ** X.SHARE", "c[s][score]")),
    ("the large runs are not compared", "t_report", (RP, "word=X.judged(g, l)", "word=X.judged(g)")),
    ("the plant's ensembles are not pooled", "t_report", (RP, "for e in E]))) for k", "for e in E[:1]]))) for k")),
    ("the plant's ratios have intervals", "t_report", (RP, "*(num(X.ratio([w[A.name(p, q)]", "*(span(X.ratio([w[A.name(p, q)]"), (RP, 'for s in w[A.name(p, q)]])["ratio"]) for k', 'for s in w[A.name(p, q)]])) for k')),
    ("the plant loses its warning", "t_report", (RP, "4 rows a batch: EXPLORATORY, no word", "4 rows a batch")),
    ("the same stream may come twice", "t_report", (RP, "digests.setdefault(r[\"digest\"], u) != u or (emulator is None and list(digests.values()).count(u) != 1)", "digests.setdefault(r[\"digest\"], u) is None")),
    ("other arms are read", "t_report", (RP, 'list(r["runs"]) != arms(noises) or ', "")),
    ("records of other launches are read", "t_report", (RU, '(r.get("name"), r.get("manifest"), r.get("version")) != (name, m["key"], VERSION)', 'r.get("name") != name')),
    ("answers without all cells", "t_report", (RP, "    if any(c not in cells for c in S.CELLS):\n        return rows, halves, {}\n", ""), CRASH),
    # ---- the runner, the specification, the launcher
    ("the specification says 5 rows", "t_launch", (SP, "**R4**: 5 parameters, 4 rows", "**R4**: 5 parameters, 5 rows")),
    ("the specification has other seeds", "t_launch", (SP, "24 streams, 36000-36023", "24 streams, 36001-36024")),
    ("the specification keeps another certainty", "t_launch", (SP, "KEEP = 5, worth 10 rows", "KEEP = 6, worth 12 rows")),
    ("the study takes settings", "t_launch", (RU, "        if given:\n", "        if False:\n")),
    ("development may write into a study's folder", "t_launch", (RU, "        if inside:", "        if False:")),
    ("the report counts as code of the records", "t_launch", (RU, '"arms", "unused", "run_v536")', '"arms", "unused", "run_v536", "report")')),
    ("the filter is not in the key", "t_launch", (RU, '("__init__", "filters", "streams"', '("__init__", "streams"')),
    ("changed code is not noticed", "t_launch", (RU, 'diff = changed(m, basis(m["given"], real))', "diff = []")),
    ("the launcher forgets a missing job", "t_launch", (LA, 'echo "ALLDONE $(date)" >> "$LOG"\n    exit 1\n  fi\ndone', 'echo "ALLDONE $(date)" >> "$LOG"\n  fi\ndone')),
    ("the launcher does not count changes of v5.35's package", "t_launch", (LA, "tools/recall_noise tools/recall_range ", "tools/recall_noise ")),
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
            if old == new or f == f"{P}test_v536.py" or (root / f).read_text(encoding="utf-8").count(old) != 1 or not (root / f).resolve().is_relative_to(root)]


def check(root: Path, tests: str) -> tuple:
    """(kind: passed, failed, crashed or hangs; the words) of the checks on a copy, which comes first on the path."""
    env = {k: v for k, v in os.environ.items() if not k.startswith(("BRPC_", "PYTHONPATH"))}
    try:
        r = subprocess.run([sys.executable, "-W", "ignore", "-m", "tools.recall_noise.test_v536", *tests.split()], cwd=root, capture_output=True, text=True, timeout=5400,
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
