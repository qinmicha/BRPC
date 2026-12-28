"""Faults injected on purpose into v5.37: every one of them must make a check of test_v537.py fail.  Run from the repository root:

    python -m tools.recall_versus.faults_v537 [--workers N] [number ... | from-to]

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
P, SP, LA = "tools/recall_versus/", "docs/notes/v537_spec.md", "figs/recall/logs/s37_v537_run.sh"
ST, RI, AR, RE, RP, RU, UN = (f"{P}{f}.py" for f in ("streams", "rivals", "arms", "readings", "report", "run_v537", "unused"))
CRASH = "stops by itself"

# (what, checks, edits (file, old, new) ..[, CRASH])
FAULTS = [
    # ---- streams
    ("a stream too few", "t_streams", (ST, "5: range(37000, 37024)", "5: range(37000, 37023)")),
    ("the choice is made on test streams", "t_streams", (ST, "CHOICE = range(37200, 37212)", "CHOICE = range(37000, 37012)")),
    ("5 rows in place of 4", "t_streams", (ST, "    rows: int = 4\n", "    rows: int = 5\n")),
    ("R4 has other rows than R20's first", "t_streams", (ST, "S5.INPUTS))[:, :c.rows], r.st", "S5.INPUTS))[:, -c.rows:], r.st")),
    ("something returns in N", "t_streams", (ST, "o if o not in order[:i] else next(more)", "o if o not in order[:i] else min(next(more), LEVELS + 8)")),
    ("N's levels may lie together", "t_streams", (ST, "if MS.far(th, at, S5.APART):", "if True:"), (ST, "th = r.uniform(*S5.INSIDE, c.d)", "th = r.uniform(*S5.INSIDE, c.d) if len(at) < LEVELS + 1 else at[-1] + 0.01 * r.standard_normal(c.d)")),
    ("the rows of S4 share nothing", "t_streams", (ST, "size=(n * LENGTH, 1, S5.INPUTS)", "size=(n * LENGTH, c.rows, S5.INPUTS)")),
    ("S4 stays in one part of the inputs", "t_streams", (ST, "gen(5).integers(BINS,", "gen(5).integers(1,")),
    ("the share is a ratio of variances", "t_streams", (ST, "(between - within) / (between + (n - 1) * within)", "(between - within) / between")),
    ("the noise is not the noise draws'", "t_streams", (ST, "err = clean -", "e = e * 1.1\n    err = clean -")),
    ("anybody may build a stream of the study", "t_streams", (ST, "        if not real:\n", "        if False:\n")),
    ("the checks may build a stream of the study", "t_streams", (ST, "if os.environ.get(CHECKS):", "if False:")),
    ("the search misses the seeds of the choice", "t_unused", (UN, "[0-2]\\d\\d|9", "[0-1]\\d\\d|9")),
    # ---- the rival and our arms
    ("the rule's variance is taken for a sd", "t_rivals", (RI, "float(np.sqrt(st.s2[t]))", "float(st.s2[t])")),
    ("`running` has seen the batch", "t_rivals", (RI, "max(total / n, NOISE ** 2)", "max((total + st.X.shape[1] * st.s2[t]) / (n + st.X.shape[1]), NOISE ** 2)")),
    ("`running` counts batches, not rows", "t_rivals", (RI, "n + st.X.shape[1]", "n + 1")),
    ("`running` forgets the experts' masses", "t_rivals", (RI, "m = np.exp(e.log_mass - top)", "m = 1.0")),
    ("the hazard is not passed on", "t_rivals", (RI, "hazard=c.hazard)), P.Simulator", "hazard=None)), P.Simulator")),
    ("the particles are not passed on", "t_rivals", (RI, "particles=c.particles", "particles=1024 + 1")),
    ("a breakdown goes to the middle of the box", "t_rivals", (RI, "last = rows[-1][:3] if rows else", "last = rows[-1][:3] if False else")),
    ("a breakdown is not reported", "t_rivals", (RI, "broke = (t, str(e))", "broke = None")),
    ("no hazard of 0.10", "t_rivals", (RI, "HAZARDS, NOISES = (0.05, 0.1, 0.2, 0.4)", "HAZARDS, NOISES = (0.05, 0.2, 0.4)")),
    ("the large runs are ordinary ones", "t_rivals", (RI, "1024, 16384, 65536 ", "1024, 16384, 16384 ")),
    ("the former prior is the main method's", "t_arms", (AR, 'PRESENT, CANDIDATE = "mix rule"', 'PRESENT, CANDIDATE = "theta rule"')),
    ("an arm without history is missing", "t_arms", (AR, 'ARMS = ("reset rule", ', "ARMS = (")),
    ("the large runs repeat the ordinary numbers", "t_arms", (AR, "REPETITIONS + n) for n", "n) for n")),
    ("the prior is always `mix`", "t_arms", (AR, "r = one(st, p, q, a, n)", 'r = one(st, "mix", q, a, n)')),
    ("all runs of the rival have one seed", "t_arms", (AR, "(rivals.run(st, c, s) for s in seeds)", "(rivals.run(st, c, seeds[0]) for s in seeds)")),
    ("clipping to another box", "t_arms", (AR, "0.0, BOX)", "0.0, 1.0)")),
    ("a twin that differs in its particles alone is lost", "t_arms", (AR, "return {c.name: done[c._replace(particles=rivals.LARGE)] for c in configs}", "return {n: v for n, v in zip([c.name for c in configs], done.values())}")),
    ("a twin is run again", "t_arms", (AR, "if big not in done:", "if True:")),
    ("a lack of memory is a breakdown", "t_rivals", (RI, "        if numerical(e):\n", "        if True:\n")),
    ("any ValueError is a breakdown", "t_rivals", (RI, "type(e) in (RuntimeError, ValueError) and any(w in str(e) for w in WORDS)", "type(e) is ValueError")),
    ("an estimate that is no number is kept", "t_rivals", (RI, 'if not np.isfinite(s["theta"]).all():', "if False:")),
    ("the experts' mass is taken for 1", "t_rivals", (RI, 'return s["theta"], s["mass"], P', 'return s["theta"], 1.0, P')),
    # ---- the choice
    ("theta is not divided by the mass", "t_choice", (RU, 'np.asarray(r["mass"], float)[:, None])', '1.0)')),
    ("raw comes before clipped", "t_choice", (RU, 'read = {"clipped": lambda r: A.clipped(raw(r)), "normal', 'read = {"raw": raw, "clipped": lambda r: A.clipped(raw(r)), "normal')),
    ("the choice forgets the first repetition", "t_choice", (RU, 'runs.setdefault(c, []).extend(v)', 'runs[c] = v')),
    ("the shortlist has two", "t_choice", (RI, "BEST = 3 ", "BEST = 2 ")),
    ("the second repetition has the seed of the first", "t_launch", (RU, '[u.seed + A.AGAIN * (part == "again")]', "[u.seed]")),
    ("the first round runs again after the shortlist", "t_choice", (RU, ' or part == "choice" and ended(out, "shortlist"):', ":")),
    ("a configuration that broke down stays in the choice", "t_choice", (RU, 'float("nan") if any(v["broke"] for v in runs[c]) else e[s]', "e[s]")),
    ("nothing is chosen for RET", "t_choice", (ST, 'if s in ("RET", "ALL"))', 'if s in ("ALL",))')),
    ("a changed choice is not noticed", "t_choice", (RU, "    if any(made.get(k) != v for k, v in again.items()):", "    if False:")),
    ("the shortlist and what follows run again after the selection", "t_choice", (RU, 'part in PARTS[:4] and ended(out, "selection")', 'False')),
    ("the selection is made after a test job", "t_choice", (RU, 'if any(ended(out, n) for n in jobs("test" if part == "selection" else "again", plan)):', "if False:")),
    ("the test streams get only the rival for RET", "t_choice", (RU, 'for v in choice["cells"].get(cell, {}).values())', 'for v in list(choice["cells"].get(cell, {}).values())[:1])')),
    # ---- readings
    ("the claims are asked in another order", "t_readings", (RE, 'RETURNS, NEW = (("R20", "RET"), ("R20", "ALL")', 'RETURNS, NEW = (("R20", "ALL"), ("R20", "RET")')),
    ("the large runs are not asked about a bound", "t_readings", (RE, 'for g in (pair["ordinary"], pair["large"]))', 'for g in (pair["ordinary"], pair["ordinary"]))')),
    ("a loss of 20 % passes", "t_readings", (RE, "CLEAR, LOSS, SMALL, SURE = 0.85, 1.10,", "CLEAR, LOSS, SMALL, SURE = 0.85, 1.20,")),
    ("a claim that fails at once and is worse is only not shown", "t_readings", (RE, 'else WORSE if pairs[stop]["word"] == WORSE else "NOT SHOWN"', 'else "NOT SHOWN"')),
    ("a loss on ALL is passed over", "t_readings", (RE, '[s for s, v in pairs.items() if v["word"] == WORSE]', '[s for s, v in pairs.items() if v["word"] == WORSE and s == "RET"]')),
    ("one place is enough to refute", "t_readings", (RE, "none = all(", "none = any(")),
    ("too sure without its interval", "t_readings", (RE, '"TOO SURE" if m + half < SURE', '"TOO SURE" if m < SURE')),
    ("harm is not listed", "t_readings", (RE, '(["; ".join(bad) + "."] if bad else [])', "[]")),
    ("no harm although there is no word", "t_readings", (RE, "else NOTHING if len(dumb) == len(places) else", "else")),
    ("a conflict is no conflict", "t_readings", (RE, 'return ("CONFLICT"', 'return ("SUPPORTED"')),
    ("the change needs no win over BRPC", "t_readings", (RE, "if beats and len(good) == 2", "if len(good) == 2")),
    ("one cell is enough for the change", "t_readings", (RE, "if beats and len(good) == 2", "if beats and len(good) >= 1")),
    ("SUPPORTED does not say where BRPC is better", "t_readings", (RE, "harm(against) if v)", "() if v)")),
    # ---- the report
    ("S4 RET gets a word in the tables", "t_report", (RP, 'if (c, s) not in X.MUTE else "")\n    names', 'if True else "")\n    names')),
    ("Q4 rests on S4 RET", "t_report", (RE, '("S4", "R4", ("ALL",))', '("S4", "R4", ("RET", "ALL"))')),
    ("the middle of the box is another point", "t_report", (RP, "A.BOX / 2)", "A.BOX / 3)")),
    ("a rival worse than the middle of the box is not named", "t_report", (RP, "if k == (\"R4\", \"RET\") or v[\"word\"] != X.BETTER]", "if False]")),
    ("an open Q2 is not called unresolved", "t_report", (RP, 'if "Ends at" in t and', "if False and")),
    ("complete streams are all streams", "t_report", (RP, 'if k not in without]', "]")),
    ("a breakdown is not named in the answers", "t_report", (RP, "    if whole:   ", "    if False:   ")),
    ("a breakdown of the large run leaves the stream complete", "t_report", (RP, 'for key in ("rivals", "rivals_large") for w in r[key][c]', 'for key in ("rivals",) for w in r[key][c]')),
    ("theirs over ours", "t_report", (RP, "[cells[c][w][a][s][k] for k in keys], [cells[c][w][b][s][k] for k", "[cells[c][w][b][s][k] for k in keys], [cells[c][w][a][s][k] for k")),
    ("the filter alone is that with the other noise", "t_report", (RP, 'filter_alone = lambda arm: "reset " + arm.split()[1]', 'filter_alone = lambda arm: "reset " + ("rule" if "learned" in arm else "learned")')),
    ("the shift forgets the control", "t_report", (RP, "[q[k] for k in p])", "[1.0 for k in p])")),
    ("the best for RET is used on ALL", "t_report", (RP, 's if s in rival else "ALL"', '"RET" if "RET" in rival else "ALL"')),
    ("the harm against BRPC is left out", "t_report", (RP, "places(a, (RIVAL, filter_alone(a),", "places(a, (filter_alone(a),")),
    ("the harm against the present method is left out", "t_report", (RP, "*((A.PRESENT,) if a == A.CANDIDATE else ())", "*()")),
    ("a test made with another choice is read", "t_report", (RP, 'if want and r["selection"] != V.sha256(Path(out) / "selection.json"):', "if False:")),
    ("the same stream may come twice", "t_report", (RP, 'if digests.setdefault(r["digest"], u) != u or list(digests.values()).count(u) != 1:', "if False:")),
    ("large runs of the rival may be missing", "t_report", (RP, 'list(r.get("rivals_large", {})) != want or ', ""), CRASH),
    ("breakdowns of the large runs are not reported", "t_report", (RP, 'for way, key in zip(FIELDS, ("rivals", "rivals_large")) for c, v in r.get', 'for way, key in zip(FIELDS, ("rivals",)) for c, v in r.get')),
    ("records of other launches are read", "t_report", (RU, '(r.get("name"), r.get("manifest"), r.get("version")) != (name, m["key"], VERSION)', 'r.get("name") != name')),
    ("answers without all cells", "t_report", (RP, "    if any(c not in cells or (c in S.RIVALS and RIVAL not in cells[c][\"ordinary\"]) for c in S.CELLS):\n        return rows, whole, {}\n", ""), CRASH),
    # ---- the runner, the specification, the launcher
    ("the specification says 5 rows", "t_launch", (SP, "**R4**: 5 parameters, 4 rows", "**R4**: 5 parameters, 5 rows")),
    ("the specification has other seeds", "t_launch", (SP, "24 streams, 37000-37023", "24 streams, 37001-37024")),
    ("the specification has another limit", "t_launch", (SP, "1.10 (loss above 10 % excluded)", "1.20 (loss above 10 % excluded)")),
    ("the study takes settings", "t_launch", (RU, "        if given:\n", "        if False:\n")),
    ("development may write into a study's folder", "t_launch", (RU, "        if inside:", "        if False:")),
    ("the readings count as code of the records", "t_launch", (RU, '"arms", "unused", "run_v537")', '"arms", "unused", "run_v537", "readings")')),
    ("the rival is not in the key", "t_launch", (RU, '"streams", "rivals", "arms"', '"streams", "arms"')),
    ("changed code is not noticed", "t_launch", (RU, 'diff = changed(m, basis(m["given"], real))', "diff = []")),
    ("the large runs of the rival have ordinary particles", "t_launch", (AR, "big = c._replace(particles=rivals.LARGE)", "big = c")),
    ("the large runs of the rival repeat a seed", "t_launch", (RU, "A.large(st, best, seeds[A.REPETITIONS:])", "A.large(st, best, seeds[:1])")),
    ("the launcher forgets a missing job", "t_launch", (LA, 'echo "ALLDONE $(date)" >> "$LOG"\n    exit 1\n  fi\ndone', 'echo "ALLDONE $(date)" >> "$LOG"\n  fi\ndone')),
    ("the launcher does not count changes of v5.36's package", "t_launch", (LA, " tools/recall_noise ", " ")),
    ("the report needs a file that is not in the key", "t_launch", (RP, "from . import streams as S\n", "from . import streams as S\nimport tools.recall_noise.report\n")),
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
            if old == new or f == f"{P}test_v537.py" or (root / f).read_text(encoding="utf-8").count(old) != 1 or not (root / f).resolve().is_relative_to(root)]


def check(root: Path, tests: str) -> tuple:
    """(kind: passed, failed, crashed or hangs; the words) of the checks on a copy, which comes first on the path."""
    env = {k: v for k, v in os.environ.items() if not k.startswith(("BRPC_", "PYTHONPATH"))}
    try:
        r = subprocess.run([sys.executable, "-W", "ignore", "-m", "tools.recall_versus.test_v537", *tests.split()], cwd=root, capture_output=True, text=True, timeout=5400,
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
