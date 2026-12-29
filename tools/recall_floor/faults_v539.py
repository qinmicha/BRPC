"""Faults injected on purpose into v5.39: every one of them must make a check of test_v539.py fail.  Run from the repository root:

    python -m tools.recall_floor.faults_v539 [--workers N] [number ... | from-to]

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
P, SP, LA = "tools/recall_floor/", "docs/notes/v539_spec.md", "figs/recall/logs/s39_v539_run.sh"
ST, AR, RE, RP, RU, UN = (f"{P}{f}.py" for f in ("streams", "arms", "readings", "report", "run_v539", "unused"))
CRASH = "stops by itself"

# (what, checks, edits (file, old, new) ..[, CRASH])
FAULTS = [
    ("the step from 10 to 12 min is left to chance", "t_streams", (ST, " and ((o[:-1] == NOISY) & (o[1:] == NEAR)).any()", "")),
    ("a seed too few", "t_streams", (ST, "range(39000, 39040)", "range(39000, 39039)")),
    ("anybody may build a stream of the study", "t_streams", (ST, "        if not real:\n", "        if False:\n")),
    ("the checks may build a stream of the study", "t_streams", (ST, "if os.environ.get(CHECKS):", "if False:")),
    ("the inside level is at 28 min", "t_streams", (ST, "I=27.0", "I=28.0")),
    ("the wide box is the other one", "t_streams", (ST, "W=36.0", "W=30.0")),
    ("the cells of a seed have other inputs", "t_streams", (ST, "np.random.default_rng([TAG, u.seed, k])", "np.random.default_rng([TAG, u.seed, k, CELLS.index(u.cell)])")),
    ("the cells of a seed have other noise", "t_streams", (ST, "gen(4).standard_normal", "gen(4 + CELLS.index(u.cell)).standard_normal")),
    ("the flat end is steeper at the bound", "t_streams", (ST, "(14, GENTLE), (36, GENTLE))", "(14, GENTLE), (36, 0.10))")),
    ("the derivative is per minute", "t_streams", (ST, "return MINUTES * np.interp(", "return np.interp(")),
    ("no simulator's error", "t_streams", (ST, "clean + (OFFSET * sign[level])", "clean + (0.0 * sign[level])")),
    ("the simulator's error comes on top of the noise", "t_streams", (ST, "np.sqrt(told - OFFSET ** 2)", "np.sqrt(told + 3 * OFFSET ** 2)")),
    ("the loud noise is everywhere", "t_streams", (ST, "np.where((level == NOISY) & (noise", "np.where((level >= 0) & (noise")),
    ("quiet cells are loud", "t_streams", (ST, '(noise == "M")', '(noise == "Q")')),
    ("the rule has no floor", "t_streams", (ST, "max(NOISE ** 2, fam.least(x, y) / ROWS)", "fam.least(x, y) / ROWS")),
    ("the least SSE leaves the box", "t_streams", (ST, "np.clip(m @ y / (m @ m), self.g[0], self.g[-1])", "m @ y / (m @ m)")),
    ("the best fit takes the error for a shift of the response's size", "t_streams", (ST, "np.asarray(b, float) * np.sqrt(12.0 / 13.0)", "np.asarray(b, float)")),
    ("the best fit has the wrong sign", "t_streams", (ST, "u = self.curve(th) + ", "u = self.curve(th) - ")),
    ("the search misses part of the block", "t_unused", (UN, "[0-2]\\d\\d|9", "[0-1]\\d\\d|9")),
    ("the prior is always `mix`", "t_arms", (AR, "one(st, *arm.split(), a._replace", 'one(st, "mix", arm.split()[1], a._replace')),
    ("the large run is an ordinary one", "t_arms", (AR, "settings._replace(**large), 1)", "settings, 1)")),
    ("the large run repeats the ordinary numbers", "t_arms", (AR, "settings._replace(**large), 1)", "settings._replace(**large), 0)")),
    ("theta is not in minutes", "t_arms", (AR, "S.LOW + S.MINUTES * r.mean", "S.MINUTES * r.mean")),
    ("the best fit is not recorded", "t_arms", (AR, 'minutes(st.info["best"])', "minutes(st.theta[:, 0])")),
    ("the wide cells run in the box to 30 min", "t_arms", (AR, "S.TOP[u.cell[0]]", "30.0")),
    ("the archive's kernel gets wider with the box", "t_arms", (AR, '(F31, "Q"), ', "")),
    ("the archive's draws get wider with the box", "t_arms", (AR, ', (model, "Q"))', ")")),
    ("the scales of movement get wider with the box", "t_arms", (AR, "tuple(v * less for v in a.scales)", "tuple(a.scales)")),
    ("the laws keep the old box", "t_arms", (AR, '(laws, "BOX"), ', "")),
    ("the filter's loop keeps the old box", "t_arms", (AR, '(F36, "BOX"), ', "")),
    ("the box is not put back", "t_arms", (AR, "    finally:\n        for m, k, v in old:\n            setattr(m, k, v)", "    finally:\n        pass")),
    ("the large runs are not asked", "t_readings", (RE, "return dict(out, word=say[0] if say[0] == say[1] else WITHHELD)", "return dict(out, word=say[0])")),
    ("a bound holds with one kind of runs", "t_readings", (RE, 'return all(pair[k]["high"] < limit for k in KINDS)', 'return any(pair[k]["high"] < limit for k in KINDS)')),
    ("Q1 overlooks a loss", "t_readings", (RE, 'if bad else "NO LOSS', 'if len(bad) > 1 else "NO LOSS')),
    ("Q2: a loss without the bound is hidden by an open bound", "t_readings", (RE, 'if wide["word"] == WORSE:', 'if wide["word"] == WORSE and bound["word"] == WORSE:')),
    ("Q2: a small loss counts for the bound", "t_readings", (RE, "        if under(bound, LOSS):\n", "        if False:\n")),
    ("Q2 does without the third step", "t_readings", (RE, 'contrast["word"] == WORSE and under(wide, LOSS) else CAUSE', 'contrast["word"] == WORSE else CAUSE')),
    ("Q2 does without the contrast", "t_readings", (RE, 'return BOUND if contrast["word"] == WORSE and under', "return BOUND if under")),
    ("Q2 cannot fail at the bound", "t_readings", (RE, "return NONE if under(bound, LOSS) else OPEN", "return OPEN")),
    ("Q3 looks at the difference alone", "t_readings", (RE, "        return RELATIVE\n", "        return MORE\n")),
    ("Q3 overlooks what is withheld", "t_readings", (RE, 'if {own["word"], against["word"]} & {WITHHELD, NOTHING}:', "if False:")),
    ("Q4 goes on without a gain", "t_readings", (RE, 'if bound["word"] != BETTER:', 'if bound["word"] == WORSE:')),
    ("Q4 forgets the margin", "t_readings", (RE, "return ONLY if over(wide, GAIN) else LARGER", "return ONLY")),
    ("harm does not count what is withheld", "t_readings", (RE, "bad, held, dumb = of(WORSE), of(WITHHELD), of(NOTHING)", "bad, held, dumb = of(WORSE), [], of(NOTHING)")),
    ("a cell counts as safe by its interval's lower end", "t_readings", (RE, 'safe = [c for c in cells if under(places[c, "ALL"], LOSS)]', 'safe = [c for c in cells if places[c, "ALL"]["ordinary"]["low"] < LOSS]')),
    ("three early batches", "t_report", (RP, "slice(a, a + min(2, n))", "slice(a, a + min(3, n))")),
    ("first visits count as returns", "t_report", (RP, '"FIRST" if l not in seen else "END"', '"END"')),
    ("the step counts as another return", "t_report", (RP, '"STEP" if step else "FIRST"', '"FIRST"')),
    ("Q3 takes every step from the noisy level", "t_report", (RP, "== S.NOISY and l == S.NEAR", "== S.NOISY")),
    ("the quiet cells are not taken off in Q3", "t_report", (RP, '(("M", 1), ("Q", -1))', '(("M", 1), ("M", -1))')),
    ("harm leaves borrowing out", "t_report", (RP, "for a, b in PAIRS for c in S.CELLS for s in PLACES", "for a, b in PAIRS[:1] for c in S.CELLS for s in PLACES")),
    ("the contrast is with 27 min", "t_report", (RP, '"BF" + n, "WF" + n, "END", LEARNED, RULE)', '"BF" + n, "IF" + n, "END", LEARNED, RULE)')),
    ("Q2 reads the steep cell for the wide box", "t_report", (RP, 'r(g, "WF" + n, "END")', 'r(g, "BS" + n, "END")')),
    ("Q4 compares the noise laws", "t_report", (RP, "for a, b in ((RULE, RESET), (LEARNED, RESET_L)):", "for a, b in ((RULE, RESET), (LEARNED, RULE)):")),
    ("both targets are the truth", "t_report", (RP, "((th - aim[g])[w[s]] ** 2)", '((th - aim["truth"])[w[s]] ** 2)')),
    ("claims are on the best fit", "t_report", (RP, 'out[f"Q4: does `{a}` gain on `{b}` at returns to a flat 30 min, and more with the bound than without it?"] = word["truth"]', 'out[f"Q4: does `{a}` gain"] = word["best"]')),
    ("Q2 claims on the best fit", "t_report", (RP, "need the bound?\"] = word[\"truth\"]", "need the bound?\"] = word[\"best\"]")),
    ("the two boxes may have other observations", "t_report", (RP, '!= r["observed"]:', "is None:")),
    ("the same stream twice", "t_report", (RP, 'if r["digest"] in digests:', "if False:")),
    ("the return to 12 min is not disclosed", "t_report", (RP, "- After the review the level is 12 min, because", "- The level is so because")),
    ("the specification has another limit", "t_launch", (SP, "a loss above 5 %, or", "a loss above 6 %, or")),
    ("the specification has another noise", "t_launch", (SP, "quiet 0.03, loud", "quiet 0.04, loud")),
    ("the specification has another box", "t_launch", (SP, "box to 30 or 36 min", "box to 30 or 40 min")),
    ("development may write into a study's folder", "t_launch", (RU, "        if inside:", "        if False:")),
    ("the streams are not in the key", "t_launch", (RU, '("__init__", "streams", "arms"', '("__init__", "arms"')),
    ("changed code is not noticed", "t_launch", (RU, 'diff = changed(m, basis(m["given"], real))', "diff = []")),
    ("the launcher forgets a missing job", "t_launch", (LA, 'echo "ALLDONE $(date)" >> "$LOG"\n    exit 1\n  fi\ndone', 'echo "ALLDONE $(date)" >> "$LOG"\n  fi\ndone')),
    ("the launcher does not count changes of v5.36's package", "t_launch", (LA, " tools/recall_noise ", " ")),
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
            if old == new or f == f"{P}test_v539.py" or (root / f).read_text(encoding="utf-8").count(old) != 1 or not (root / f).resolve().is_relative_to(root)]


def check(root: Path, tests: str) -> tuple:
    """(kind: passed, failed, crashed or hangs; the words) of the checks on a copy, which comes first on the path."""
    env = {k: v for k, v in os.environ.items() if not k.startswith(("BRPC_", "PYTHONPATH"))}
    try:
        r = subprocess.run([sys.executable, "-W", "ignore", "-m", "tools.recall_floor.test_v539", *tests.split()], cwd=root, capture_output=True, text=True, timeout=5400,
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
