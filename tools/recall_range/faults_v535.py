"""Faults injected on purpose into v5.35: every one of them must make a check of test_v535.py fail.  Run from the repository root:

    python -m tools.recall_range.faults_v535 [--workers N] [number ... | from-to]

As v5.33's (tools/recall_apart/faults_v533.py): a fault is one or more edits of a temporary copy of this package, of the launcher and of the specification; before an edit its text must occur
exactly once in its file, and the checks themselves are not edited.  The named checks run on the copy, and one of them has to fail with its own words (a crash counts only where the fault says so).
Before the faults the unchanged copy has to pass every check that is named.  The filter is v5.33's and its faults are that version's."""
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
P, SP, LA = "tools/recall_range/", "docs/notes/v535_spec.md", "figs/recall/logs/s35_v535_run.sh"
ST, SC, AR, RE, RP, RU, UN = (f"{P}{f}.py" for f in ("streams", "scores", "arms", "readings", "report", "run_v535", "unused"))
CRASH = "stops by itself"

# (what, checks, edits (file, old, new) ..[, CRASH])
FAULTS = [
    # ---- the cells and the seeds
    ("a stream too few with five parameters", "t_cells", (ST, "5: range(35000, 35024)", "5: range(35000, 35023)")),
    ("one parameter has the seeds of two", "t_cells", (ST, "1: range(35200, 35224)", "1: range(35100, 35124)")),
    ("5 rows in place of 4", "t_cells", (ST, "R4=Cell(rows=4), R2", "R4=Cell(rows=5), R2")),
    ("two parameters come with 10 rows", "t_cells", (ST, "P2=Cell(d=2)", "P2=Cell(d=2, rows=10)")),
    ("an offset of 3 in place of 2", "t_cells", (ST, "(0.5, 1.0, 2.0, 4.0, 8.0)}, P2", "(0.5, 1.0, 3.0, 4.0, 8.0)}, P2"), (ST, 'CELLS: Dict[str, Cell] = dict(', 'CELLS: Dict[str, Cell] = dict(K2=Cell(offset=3.0), ')),
    ("development may build the study's streams", "t_cells", (ST, "        if not real:\n            fail(\"a stream of the study is built", "        if False:\n            fail(\"a stream of the study is built")),
    ("the study's streams are built while the checks run", "t_cells", (ST, "if os.environ.get(CHECKS):", "if False:")),
    # ---- the streams
    ("fewer rows are the last ones", "t_streams", (ST, "S5.INPUTS))[:, :c.rows]", "S5.INPUTS))[:, -c.rows:]")),
    ("the noise belongs to other rows", "t_streams", (ST, "MOST))[:, :c.rows]", "MOST))[:, -c.rows:]")),
    ("every cell has levels of its own", "t_streams", (ST, "[TAG, c.d, u.seed, 3, drawn[\"again\"]]", "[TAG, c.d, u.seed, 3, drawn[\"again\"], c.rows]")),
    ("noise of half the size", "t_streams", (ST, "clean + S5.NOISE * noise", "clean + 0.5 * S5.NOISE * noise")),
    ("the told variance is the noise alone", "t_streams", (ST, "np.mean([variance(truth, v) for v in first])", "S5.NOISE ** 2")),
    ("nobody is told the variance", "t_streams", (ST, "if c.told else S5.noise", "if False else S5.noise")),
    # ---- the offset
    ("a return moves half as far", "t_offset", (ST, "new = th + k * L", "new = th + 0.5 * k * L")),
    ("the direction is no unit vector", "t_offset", (ST, "(u / np.linalg.norm(u))", "u")),
    ("the transposed factor", "t_offset", (ST, "k * L @ (u", "k * L.T @ (u")),
    ("the sd of the noise alone", "t_offset", (ST, "np.linalg.inv(J.T @ J) * variance(truth, th)", "np.linalg.inv(J.T @ J) * S5.NOISE ** 2")),
    ("the rows of another visit", "t_offset", (ST, "X[j * LENGTH:(j + 1) * LENGTH].reshape", "X[i * LENGTH:(i + 1) * LENGTH].reshape")),
    ("the first visit is the origin of every return", "t_offset", (ST, "new = moved(truth, now[o][-1], X[", "new = moved(truth, now[o][0], X[")),
    ("one direction for all returns", "t_offset", (ST, "5, drawn[\"again\"], i])", "5, drawn[\"again\"]])")),
    ("80 directions before the levels are drawn anew", "t_offset", (ST, "    for _ in range(TRIES):", "    for _ in range(2 * TRIES):")),
    ("the sd of one row a batch", "t_sd", (ST, "np.linalg.inv(J.T @ J) *", "20.0 * np.linalg.inv(J.T @ J) *")),
    ("the sd does not know the simulator's error", "t_sd", (ST, "return S5.NOISE ** 2 + float((truth.delta(truth.X, th) ** 2).mean())", "return S5.NOISE ** 2")),
    # ---- identification
    ("few starts of the search", "t_identified", (ST, "STARTS, ROUNDS, DISTINCT, STILL = 256, 60", "STARTS, ROUNDS, DISTINCT, STILL = 2, 60")),
    ("a far basin is one farther than half the range", "t_identified", (ST, "if np.abs(v - th).max() <= S5.APART or", "if np.abs(v - th).max() <= 1.5 or")),
    ("the gap is asked of nobody", "t_identified", (ST, "truth.sound(th, True) and margin(truth, th) >= S5.GAP", "truth.sound(th, True)")),
    ("the older check is dropped", "t_identified", (ST, "truth.sound(th, True) and margin(truth, th) >= S5.GAP", "margin(truth, th) >= S5.GAP")),
    ("the search looks for v5.34's numbers", "t_unused", (UN, 'N = r"35(', 'N = r"34(')),
    ("the search does not read names", "t_unused", (UN, "if NAME.search(f):", "if False:")),
    ("the search does not read records", "t_unused", (UN, 'RECORD if kind == ".json" else CODE', 'None if kind == ".json" else CODE')),
    # ---- the arms
    ("`theta` is v5.33's `both`", "t_arms", (AR, "A.of_run(A.one(st, arm, a, n), arm, st)", "A.of_run(A.one(st, 'both' if arm == 'theta' else arm, a, n), arm, st)")),
    ("both repetitions have the same random numbers", "t_arms", (AR, "one(k, settings, n) for n", "one(k, settings, 0) for n")),
    ("the large runs are ordinary ones", "t_arms", (AR, "REPETITIONS + n) for n", "n) for n"), (AR, "settings._replace(**large)", "settings")),
    ("no large runs with 4 rows", "t_arms", (AR, '("BASE", "R10", "R4", "R2", "K8")', '("BASE", "R10", "R2", "K8")')),
    ("no large runs at 8 sd", "t_arms", (AR, '("BASE", "R10", "R4", "R2", "K8")', '("BASE", "R10", "R4", "R2")')),
    ("the large runs lack the pooled prior", "t_arms", (AR, "{c: ARMS for c in", '{c: ("reset", *LAWS) for c in')),
    ("`mix` has no pooled part", "t_arms", (AR, "A.of_run(A.one(st, arm, a, n), arm, st)", "A.of_run(A.one(st, 'theta' if arm == 'mix' else arm, a, n), arm, st)")),
    # ---- the scores
    ("three batches after a return", "t_scores", (SC, "rmse(thetas, truth, batches(segments, RETURN))", "rmse(thetas, truth, [t for v in visits(segments) if v.kind == RETURN for t in range(v.first, v.first + 3)])")),
    ("LATE has all batches of a return", "t_scores", (SC, "range(v.first + EARLY, v.first", "range(v.first, v.first")),
    ("new regimes are scored as returns", "t_scores", (SC, "FIRST=rmse(thetas, truth, batches(segments, FIRST))", "FIRST=rmse(thetas, truth, batches(segments, RETURN))")),
    ("the curve starts a batch late", "t_scores", (SC, "[v.first + i for v in V if", "[v.first + min(i + 1, v.batches - 1) for v in V if")),
    # ---- the readings
    ("the ratio upside down", "t_readings", (RE, "np.asarray(ours, float) / np.asarray(theirs, float)", "np.asarray(theirs, float) / np.asarray(ours, float)")),
    ("three factors, no adjustment", "t_readings", (RE, "FAMILY = LEVEL / len(SEQUENCES)", "FAMILY = LEVEL")),
    ("a gain is read from the plain interval", "t_readings", (RE, 'BETTER if g["gain"] < 1.0', 'BETTER if g["high"] < 1.0')),
    ("harm is read from the ratio alone", "t_readings", (RE, 'WORSE if g["low"] > 1.0', 'WORSE if g["ratio"] > 1.0')),
    ("large runs that disagree change nothing", "t_readings", (RE, "if large is None or a == say(large) else WITHHELD", "if True else WITHHELD")),
    ("the large runs are not asked about a loss", "t_readings", (RE, "for g in (ordinary, large or ordinary))", "for g in (ordinary,))")),
    ("a range goes on behind a gap", "t_readings", (RE, "        if words[c] != BETTER:\n            return out, c\n        out.append(c)", "        if words[c] == BETTER:\n            out.append(c)")),
    ("the offsets in another order", "t_readings", (RE, '"K4", "K8"), par', '"K8", "K4"), par')),
    ("a better cell beyond the end is not mentioned", "t_readings", (RE, "say += split([c for c in cells[cells.index(stop) + 1:] if gain[rival, c] == BETTER]", "say += split([]")),
    ("claims from ordinary runs alone are not marked", "t_readings", (RE, 'ALONE = " (ordinary runs alone)"', 'ALONE = ""')),
    ("one sentence for both kinds of cells", "t_readings", (RE, 'parts = [c for c in cells if c not in bare[rival]], [c for c in cells if c in bare[rival]]', 'parts = cells, []')),
    ("nothing fixed is said about 8 sd", "t_readings", (RE, '+ f"  {FAR}" * ("K8" in v)', '')),
    ("Q2 of `mix` reads as recognition", "t_readings", (RE, '[UNEQUAL] * (law == "mix" and rival == "pooled")', '[]')),
    ("withheld returns are not named beside harm elsewhere", "t_readings", (RE, 'head = listed if not dumb["RET"] else', 'head = listed if True else')),
    ("the list of harm has no marks", "t_readings", (RE, 'f"{m}{where(v)}" for v, m in', 'f"{where(v)}" for v, m in')),
    ("harm over all batches is left out", "t_readings", (RE, 'HARMED = ("reset", "pooled"), ("RET", "FIRST", "ALL")', 'HARMED = ("reset", "pooled"), ("RET", "FIRST")'), CRASH),
    ("a withheld word reads as no harm", "t_readings", (RE, "in (WITHHELD, NOTHING)]", "in (NOTHING,)]")),
    ("no reading at all is called no harm", "t_readings", (RE, "else NOTHING if any(dumb.values()) else", "else")),
    ("what is not bounded is not said", "t_readings", (RE, "[c for c in rest if not safe[rival, c, s]]", "[]")),
    ("only the first flagged value is listed", "t_readings", (RE, 'bad = {s: [c for c in value if harm[rival, c, s] == WORSE] for', 'bad = {s: [c for c in value if harm[rival, c, s] == WORSE][:1] for')),
    ("every factor has the base's value of the first", "t_readings", (RE, 'VALUES[f][SEQUENCES[f].index(c)] for c in cells)', '("20" if c == "BASE" else VALUES[f][SEQUENCES[f].index(c)]) for c in cells)')),
    # ---- the report
    ("the rival over `theta`", "t_report", (RP, "X.ratio([a[s][score] for s in a], [b[s][score] for s in a])", "X.ratio([b[s][score] for s in a], [a[s][score] for s in a])")),
    ("the answers for `mix` are those of `theta`", "t_report", (RP, '(rows[law, r, c, s]["ordinary"], rows[law, r, c, s]["large"])', '(rows["theta", r, c, s]["ordinary"], rows["theta", r, c, s]["large"])')),
    ("the answers for `mix` are left out", "t_report", (RP, "    out = {}\n    for law in A.LAWS:", "    out = {}\n    for law in A.LAWS[:1]:"), CRASH),
    ("recognition of `theta` printed for `mix`", "t_report", (RP, 'recognised={law: told(q["runs"][law])', 'recognised={law: told(q["runs"]["theta"])')),
    ("the text names the other law", "t_readings", (RE, "a return `{law}` has", "a return `theta` has")),
    ("the large runs are not compared", "t_report", (RP, 'X.both(X.gained, *both(r, c, "RET"))', 'X.both(X.gained, both(r, c, "RET")[0])')),
    ("report.json has gain words beyond the end of a range", "t_report", (RP, "for c in (*got, *([stop] if stop else [])):", "for c in X.SEQUENCES[factor]:")),
    ("the numbers without a word are not marked", "t_report", (RP, 'for w in ("ordinary", "large")}, diagnostic=True)', 'for w in ("ordinary", "large")}, diagnostic=False)')),
    ("the plain upper end as the one that decides", "t_report", (RP, 'num(g["gain"]) if g', 'num(g["high"]) if g')),
    ("a move of exactly 0.15 does not count", "t_report", (RP, "v >= S.S5.APART for v", "v > S.S5.APART for v")),
    ("redrawn levels are not shown", "t_report", (RP, "{sum(v['drawn']['again'] for v in f)}, in", "0, in")),
    ("the change against the base upside down", "t_report", (RP, "X.ratio([math.exp(a[k]) for k in a], [math.exp(b[k]) for k in a])", "X.ratio([math.exp(b[k]) for k in a], [math.exp(a[k]) for k in a])")),
    ("the chance count is missing", "t_report", (RP, "about {gone * X.LEVEL / 2:.1f} would be called HARM by chance for each law, at most", "some may be chance")),
    ("answers without all cells", "t_report", (RP, "    if any(c not in cells for c in asked):\n        return rows, {}\n", ""), CRASH),
    ("P(a wrong level) as P(the right one)", "t_report", (RP, 'right=row("return", 0)', 'right=row("return", 1)')),
    ("the same stream may come twice", "t_report", (RP, "if len({*digests}) != len(digests):", "if False:")),
    ("records of other launches are read", "t_report", (RU, '(r.get("name"), r.get("manifest"), r.get("version")) != (name, m["key"], VERSION)', 'r.get("name") != name')),
    ("the summary forgets what may not be said", "t_report", (RP, '"## What may not be said", "", ', "")),
    # ---- the runner, the specification, the launcher
    ("the specification says 5 rows", "t_launch", (SP, "**Rows a batch**: 20, 10, 4, 2.", "**Rows a batch**: 20, 10, 5, 2.")),
    ("the specification has another block of seeds", "t_launch", (SP, "five parameters: 24 streams, 35000-35023", "five parameters: 24 streams, 35001-35024")),
    ("the specification adjusts for two factors", "t_launch", (SP, "the intervals have 1 - 0.05 / 3.", "the intervals have 1 - 0.05 / 2.")),
    ("the study takes settings", "t_launch", (RU, "        if given:\n", "        if False:\n")),
    ("development may write into a study's folder", "t_launch", (RU, "        if inside:", "        if False:")),
    ("the report counts as code of the records", "t_launch", (RU, '"arms", "unused", "run_v535")', '"arms", "unused", "run_v535", "report")')),
    ("changed code is not noticed", "t_launch", (RU, 'diff = changed(m, basis(m["given"], real))', "diff = []")),
    ("the launcher forgets a missing job", "t_launch", (LA, 'echo "ALLDONE $(date)" >> "$LOG"\n    exit 1\n  fi\ndone', 'echo "ALLDONE $(date)" >> "$LOG"\n  fi\ndone')),
    ("the launcher does not count changes of v5.33's package", "t_launch", (LA, "tools/recall_range tools/recall_apart ", "tools/recall_range ")),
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
            if old == new or f == f"{P}test_v535.py" or (root / f).read_text(encoding="utf-8").count(old) != 1 or not (root / f).resolve().is_relative_to(root)]


def check(root: Path, tests: str) -> tuple:
    """(kind: passed, failed, crashed or hangs; the words) of the checks on a copy, which comes first on the path."""
    env = {k: v for k, v in os.environ.items() if not k.startswith(("BRPC_", "PYTHONPATH"))}
    try:
        r = subprocess.run([sys.executable, "-W", "ignore", "-m", "tools.recall_range.test_v535", *tests.split()], cwd=root, capture_output=True, text=True, timeout=5400,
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
