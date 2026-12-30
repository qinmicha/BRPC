"""Faults injected on purpose into v5.40: every one of them must make a check of test_v540.py fail.  Run from the repository root:

    python -m tools.recall_share.faults_v540 [--workers N] [number ... | from-to]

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
P, SP, LA = "tools/recall_share/", "docs/notes/v540_spec.md", "figs/recall/logs/s40_v540_run.sh"
SI, ST, AR, RE, RP, RU, UN, MO = (f"{P}{f}.py" for f in ("simulator", "streams", "arms", "readings", "report", "run_v540", "unused", "motion"))
CRASH = "stops by itself"

# (what, checks, edits (file, old, new) ..[, CRASH])
FAULTS = [
    # ---- the simulator
    ("x8 does not join the waves", "t_simulator", (SI, "u, v = 2.6 * damping * np.sin(p), np.sin(q)\n            out[i:i + PART] = u + (0.8 + X[:, 6] + 0.5 * X[:, 7] * u) * v", "u, v = 2.6 * damping * np.sin(p), np.sin(q)\n            out[i:i + PART] = u + (0.8 + X[:, 6]) * v")),
    ("a wrong derivative by t3", "t_simulator", (SI, "-by_u * u * x[2] * (0.5 + x[3])", "-by_u * u * x[2]")),
    ("parts of a long call are mixed up", "t_simulator", (SI, "self.values(X, TH[i:i + PART])", "self.values(X, TH[:len(TH) - i][-PART:])")),
    ("the least SSE is that of the best start", "t_simulator", (SI, "for _ in range(STEPS):", "for _ in range(0):")),
    ("the error is not projected", "t_simulator", (SI, "return self.raw(X, th) - self.fam", "return self.raw(X, th) - 0.0 * self.fam")),
    ("the error is twice as large", "t_simulator", (SI, "math.sqrt(2.0 * size / FEATURES)", "math.sqrt(4.0 * size / FEATURES)")),
    ("the error does not depend on theta", "t_simulator", (SI, "X @ self.w.T + self.v @ th + self.u", "X @ self.w.T + self.u")),
    ("the error is twice as rough in x", "t_simulator", (SI, "LENGTH_X, LENGTH_T, FEATURES = 0.10, 0.75,", "LENGTH_X, LENGTH_T, FEATURES = 0.10, 0.375,")),
    ("no theta is refused", "t_simulator", (SI, "return R.margin(truth, th) >= R.S5.GAP", "return True")),
    # ---- streams
    ("a stream too few", "t_streams", (ST, "S0=48", "S0=47")),
    ("the choice is made on test streams", "t_streams", (ST, "range(40200, 40212)", "range(40000, 40012)")),
    ("5 rows in place of 4", "t_streams", (ST, "    rows: int = 4\n", "    rows: int = 5\n")),
    ("S4 has other rows than T4's first", "t_streams", (ST, "X[:, :c.rows].copy()", "X[:, -c.rows:].copy()")),
    ("a kept return goes to a level of its own", "t_streams", (ST, "if i not in rank or rank[i] < n", "if i not in rank or rank[i] < n - 1")),
    ("the returns that stay differ from cell to cell", "t_streams", (ST, "rank[i] < n else", "(rank[i] + 3 * n) % len(later) < n else")),
    ("two replaced visits share a level", "t_streams", (ST, "LEVELS + later.index(i)", "LEVELS + later.index(i) // 2")),
    ("the first visits after which nothing returns come early", "t_streams", (ST, "enumerate(r.permutation(later))", "enumerate(later)")),
    ("the levels may lie together", "t_streams", (ST, "if MS.far(th, at, S5.APART):", "if True:"), (ST, "th = r.uniform(*S5.INSIDE, D)", "th = r.uniform(*S5.INSIDE, D) if len(at) < 6 else at[-1] + 0.01 * r.standard_normal(D)")),
    ("the noise has another size", "t_streams", (ST, "Y = clean + S5.NOISE * e", "Y = clean + 1.1 * S5.NOISE * e")),
    ("anybody may build a stream of the study", "t_streams", (ST, "        if not real:\n", "        if False:\n")),
    ("the checks may build a stream of the study", "t_streams", (ST, "if os.environ.get(CHECKS):", "if False:")),
    ("the search misses the last hundred", "t_unused", (UN, "[0-3]\\d\\d|9", "[0-2]\\d\\d|9")),
    ("a count of draws is taken for a seed", "t_unused", (UN, "{N}\\s*,|_", "{N}|_")),
    # ---- the arms
    ("`pool` borrows half", "t_arms", (AR, "BORROWED = 1.0 - (1.0 - M_PRIOR) / 2.0", "BORROWED = M_PRIOR")),
    ("the broad law gets more than the uniform part leaves", "t_arms", (AR, "new=1.0 - BORROWED, broad=BORROWED", "new=0.5, broad=BORROWED")),
    ("`pool` borrows before anything is stored", "t_arms", (AR, "if J.broad else J", "if True else J"), CRASH),
    ("`pool` stays in the filter after its run", "t_arms", (AR, "        F.Memory = own\n", "        pass\n")),
    ("`pool` is v5.32's arm", "t_arms", (AR, 'F.PRIORS["pool"], F.Memory = "pooled", Pool', 'F.PRIORS["pool"] = "pooled"')),
    ("the proposal knows one fit alone", "t_arms", (AR, "SEARCH = (2048, 256)", "SEARCH = (2048, 1)")),
    ("the proposal has too few points", "t_arms", (AR, "self.a.jump + more if t else", "self.a.jump if t else")),
    ("the large runs repeat the ordinary numbers", "t_arms", (AR, "REPETITIONS + n) for n", "n) for n")),
    ("the main method is another", "t_arms", (AR, 'PRESENT, CANDIDATE = "mix rule"', 'PRESENT, CANDIDATE = "pool rule"')),
    ("an arm is missing", "t_arms", (AR, 'for p in ("reset", "mix", "pool"))', 'for p in ("reset", "mix"))')),
    ("draws far outside the box go into the simulator", "t_arms", (AR, "np.where(np.isfinite(v.logv)[:, None], v.theta, BOX / 2.0)", "v.theta")),
    ("the draws moved into the box count", "t_arms", (AR, "BOX / 2.0), v.logv)", "BOX / 2.0), np.where(np.isfinite(v.logv), v.logv, -12.0))")),
    # ---- the motion scale of the paper's code
    ("the scale is not handed over", "t_motion", (MO, "cfg.pf.random_walk_scale = scale", "cfg.pf.random_walk_scale = OWN")),
    ("another scale stands for the paper's", "t_motion", (MO, "OWN, SCALES = 0.08,", "OWN, SCALES = 0.1,")),
    ("the scale stays in v5.37's runner", "t_motion", (MO, "        rivals.P.settings, rivals.numerical = settings, numerical\n", "        pass\n")),
    ("a matrix that is not positive definite stops the job", "t_motion", (MO, "isinstance(e, (NotPSDError, NanError))", "isinstance(e, NanError)")),
    ("every error is a breakdown", "t_motion", (MO, "isinstance(e, (NotPSDError, NanError))", "isinstance(e, RuntimeError)")),
    ("the last scale runs for all", "t_motion", (MO, "[c for c in configs if c.scale == s]", "list(configs)")),
    ("only the lower end of a list is named", "t_motion", (MO, "and v in (min(lists[k]), max(lists[k]))]", "and v == min(lists[k])]")),
    # ---- the choice
    ("the runner-up gets the other scales, not the best", "t_choice", (RU, "list(order)[:1]", "list(order)[1:2]")),
    ("the moved scales are chosen on fewer repetitions", "t_choice", (RU, "if any(len(runs[c]) != (A.REPETITIONS if short else 1) for c in names):", "if False:")),
    ("a moved scale runs as the paper's own on the test streams", "t_choice", (RU, "motion.BY_NAME[n] for n in dict", 'motion.BY_NAME[n.split(" motion")[0]] for n in dict')),
    ("the choice forgets the first repetition", "t_choice", (RU, 'runs.setdefault(c, []).extend(v)', 'runs[c] = v'), CRASH),
    ("a configuration that broke down stays in the choice", "t_choice", (RU, 'float("nan") if any(v["broke"] for v in runs[c]) else e[s]', "e[s]")),
    ("nothing is chosen for RET", "t_choice", (ST, 'if s in ("RET", "ALL"))', 'if s in ("ALL",))')),
    ("a changed choice is not noticed", "t_choice", (RU, "    if any(made.get(k) != v for k, v in again.items()):", "    if False:")),
    ("the choice runs again after the selection", "t_choice", (RU, 'part in PARTS[:4] and ended(out, "selection")', 'False')),
    ("the selection is made after a test job", "t_choice", (RU, 'if any(ended(out, n) for n in jobs("test" if part == "selection" else "again", plan)):', "if False:")),
    ("theta is not divided by the mass", "t_choice", (RU, 'np.asarray(run["mass"], float)[:, None]', '1.0')),
    # ---- readings
    ("the claims go up", "t_readings", (RE, 'ALL = ("S10", "S7", "S4", "S0")', 'ALL = ("S0", "S4", "S7", "S10")')),
    ("the large runs are not asked whether the pooled prior is as good", "t_readings", (RE, 'pair[k]["low"] > SAME for k in KINDS', 'pair[k]["low"] > SAME for k in KINDS[:1]')),
    ("undecided is as good", "t_readings", (RE, "SAME = 0.95 ", "SAME = 0.5 ")),
    ("a better word below the end is not marked", "t_readings", (RE, "Below that, no claim: ", "And: ")),
    ("a claim holds down to the share that ended it", "t_readings", (RE, "got[-1] if got else None", "(stop or got[-1]) if got else None")),
    ("a gain at returns hides a loss on all batches", "t_readings", (RE, '    if whole["word"] == WORSE:\n        return REVERSED\n', "")),
    ("the trend is upside down", "t_readings", (RE, "{BETTER: LOWER, WORSE: HIGHER,", "{BETTER: HIGHER, WORSE: LOWER,")),
    ("harm is not listed", "t_readings", (RE, 'if bad else []) + ([f"Withheld', 'if False else []) + ([f"Withheld')),
    ("withheld places are not counted", "t_readings", (RE, "{len(held)} WITHHELD", "0 WITHHELD")),
    # ---- the report
    ("theirs over ours", "t_report", (RP, "[cells[c][w][a][s][k] for k in keys], [cells[c][w][b][s][k] for k", "[cells[c][w][b][s][k] for k in keys], [cells[c][w][a][s][k] for k")),
    ("the filter without borrowing has the other noise", "t_report", (RP, 'of_noise = lambda prior, arm: f"{prior} {arm.split()[1]}"', 'of_noise = lambda prior, arm: f"{prior} " + ("rule" if "learned" in arm else "learned")'), CRASH),
    ("`mix` is compared with `reset` in place of `pool`", "t_report", (RP, "w, text = claimed(a, pool)", "w, text = claimed(a, own)")),
    ("the best for ALL is used on RET", "t_report", (RP, 's if s in rival else "ALL"', '"ALL"')),
    ("the cost is read at another share", "t_report", (RP, 'X.cost(rows["S0", "ALL", a, own])', 'X.cost(rows["S10", "ALL", a, own])')),
    ("Q4 is read at 7/14", "t_report", (RP, 'rows["S10", s, a, RIVAL] for s', 'rows["S7", s, a, RIVAL] for s')),
    ("the trend forgets the lower share", "t_report", (RP, "[q[k] for k in p])", "[1.0 for k in p])")),
    ("harm against `pool` is left out", "t_report", (RP, "for b in (RIVAL, own, pool, *((A.PRESENT", "for b in (RIVAL, own, *((A.PRESENT")),
    ("a rival worse than the middle of the box is not named", "t_report", (RP, 'for (c, s), v in middle.items() if v["word"] != X.BETTER]', "for (c, s), v in middle.items() if False]")),
    ("a breakdown is not named in the answers", "t_report", (RP, "    if whole:   ", "    if False:   ")),
    ("complete streams are all streams", "t_report", (RP, "if k not in without]", "]")),
    ("the large runs are the ordinary ones", "t_report", (RP, 'zip(FIELDS, ("runs", "large")):', 'zip(FIELDS, ("runs", "runs")):')),
    ("a test made with another choice is read", "t_report", (RP, 'if want and r["selection"] != V.sha256(Path(out) / "selection.json"):', "if False:")),
    ("the same stream may come twice", "t_report", (RP, 'if digests.setdefault(r["digest"], u) != u or list(digests.values()).count(u) != 1:', "if False:")),
    ("the settled batches are all batches", "t_report", (RP, "SETTLED = 2 ", "SETTLED = 0 ")),
    ("BRPC's error by coordinate is not of the chosen reading and configuration", "t_report", (RP, 'if s == "ALL":\n', 'if s == "RET":\n')),
    ("the seconds for RET and ALL are one number", "t_report", (RP, 'f"{RIVAL} as chosen for {s}"', 'f"{RIVAL} as chosen for ALL"')),
    ("the archive is read at the first batch", "t_report", (RP, 'w["archive"][-1]', 'w["archive"][0]')),
    ("a choice at an end of its list is not told", "t_report", (RP, 'motion.ends(V.config_of(t["winner"]))', '"-"')),
    ("records of other launches are read", "t_report", (RU, '(r.get("name"), r.get("manifest"), r.get("version")) != (name, m["key"], VERSION)', 'r.get("name") != name')),
    # ---- the runner, the specification, the launcher
    ("the specification says 5 returns", "t_launch", (SP, "**S4**: 4 returns, 4 rows", "**S4**: 5 returns, 4 rows")),
    ("the specification has other seeds", "t_launch", (SP, "48 streams, 40000-40047", "48 streams, 40001-40048")),
    ("the specification has another error", "t_launch", (SP, "mean square 0.10, lengths", "mean square 0.05, lengths")),
    ("the specification has another motion scale", "t_launch", (SP, "also tried at 0.04 and 0.16", "also tried at 0.05 and 0.16")),
    ("the moved scales get the second seed twice", "t_launch", (RU, 'go(short["moved"][u.cell], seeds)', 'go(short["moved"][u.cell], seeds[1:] * 2)')),
    ("the motion scale's file is not in the key", "t_launch", (RU, '"streams", "motion", "arms"', '"streams", "arms"')),
    ("the specification has another limit", "t_launch", (SP, "0.95 (gain above 5 % excluded)", "0.90 (gain above 5 % excluded)")),
    ("the study takes settings", "t_launch", (RU, "        if given:\n", "        if False:\n")),
    ("development may write into a study's folder", "t_launch", (RU, "        if inside:", "        if False:")),
    ("the simulator is not in the key", "t_launch", (RU, '"__init__", "simulator", "streams"', '"__init__", "streams"')),
    ("changed code is not noticed", "t_launch", (RU, 'diff = changed(m, basis(m["given"], real))', "diff = []")),
    ("the second repetition has the seed of the first", "t_launch", (RU, "[u.seed, u.seed + A.AGAIN]", "[u.seed, u.seed]")),
    ("the large runs of the rival repeat a seed", "t_launch", (RU, "A.large(st, best, seeds[A.REPETITIONS:])", "A.large(st, best, seeds[:1])")),
    ("the launcher forgets a missing job", "t_launch", (LA, 'echo "ALLDONE $(date)" >> "$LOG"\n    exit 1\n  fi\ndone', 'echo "ALLDONE $(date)" >> "$LOG"\n  fi\ndone')),
    ("the launcher does not count changes of v5.37's package", "t_launch", (LA, " tools/recall_versus docs", " docs")),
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
            if old == new or f == f"{P}test_v540.py" or (root / f).read_text(encoding="utf-8").count(old) != 1 or not (root / f).resolve().is_relative_to(root)]


def check(root: Path, tests: str) -> tuple:
    """(kind: passed, failed, crashed or hangs; the words) of the checks on a copy, which comes first on the path."""
    env = {k: v for k, v in os.environ.items() if not k.startswith(("BRPC_", "PYTHONPATH"))}
    try:
        r = subprocess.run([sys.executable, "-W", "ignore", "-m", "tools.recall_share.test_v540", *tests.split()], cwd=root, capture_output=True, text=True, timeout=5400,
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
