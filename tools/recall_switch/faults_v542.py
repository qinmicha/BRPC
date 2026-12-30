"""Faults injected on purpose into v5.42: every one of them must make a check of test_v542.py fail.  Run from the repository root:

    python -m tools.recall_switch.faults_v542 [--workers N] [number ... | from-to]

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
P, SP, LA = "tools/recall_switch/", "docs/notes/v542_spec.md", "figs/recall/logs/s42_v542_run.sh"
ST, SW, WI, BE, AR, RE, RP, RU, UN = (f"{P}{f}.py" for f in ("streams", "switch", "wide", "breakeven", "arms", "readings", "report", "run_v542", "unused"))
CRASH = "stops by itself"

# (what, checks, edits (file, old, new) ..[, CRASH])
FAULTS = [
    # ---- the switching filter
    ("a return is weighed without the chance of its label", "t_enumeration", (SW, "p[:, 1:] = h[:, None, None] * after", "p[:, 1:] = h[:, None, None] * (after > 0)")),
    ("the hazard is not learned", "t_enumeration", (SW, "return (ONE + self.c) / (FIRST + t - 1)", "return np.full(len(self.c), ONE / FIRST)")),
    ("a label's own stickiness counts the steps of all", "t_enumeration", (SW, "(FIRST + self.at[i, self.cur])", "(FIRST + self.at.sum(1))")),
    ("a change may go to the label itself", "t_enumeration", (SW, "        there[i, self.cur] = False                        # a change goes to another label\n", "")),
    ("the concentrations are not learned", "t_enumeration", (SW, "lg[moved] += np.log(", "lg[moved] += 0.0 * np.log(")),
    ("passages are not counted", "t_enumeration", (SW, "self.n[h[change], j[change], k[change]] += 1.0", "pass")),
    ("a passage seen before opens a table too", "t_counts", (SW, "self.m[h[kind == 2], k[kind == 2]] += 1.0", "self.m[h[kind > 0], k[kind > 0]] += 1.0")),
    ("the chance of a new label is not learned", "t_enumeration", (SW, "new = (1.0 + self.fresh) / (2.0 + self.free) if", "new = np.full(H, 0.4) if")),
    ("the clouds are not reweighted", "t_enumeration", (SW, "u = Cloud((*c.of, t), c.x[v], np.log(u[v]),", "u = Cloud((*c.of, t), c.x[v], c.lw[v],")),
    ("the Metropolis steps see the last batch alone", "t_enumeration", (SW, "S2 = sum_of(world, of, y[ok], one)", "S2 = sum_of(world, of[-1:], y[ok], one)")),
    ("a return starts from the box again", "t_enumeration", (SW, "evidence, middle = np.append(top + np.log(whole), fresh)", "evidence, middle = np.append(np.minimum(top + np.log(whole), fresh + 0.5), fresh)")),
    ("the estimate is that of the label before the batch", "t_enumeration", (SW, "np.broadcast_to(to[:, None], weight.shape)", "np.broadcast_to(H.cloud[i, H.cur][:, None, None], weight.shape)")),
    ("the proposal's density is left out", "t_enumeration", (SW, "lw = v.logv[ok] - world.log(t, x) ", "lw = v.logv[ok] ")),
    ("gaps in a set of batches are filled", "t_counts", (SW, "ends = np.flatnonzero(np.diff(of) != 1)", "ends = np.flatnonzero(np.diff(of) != np.diff(of))")),
    ("the best histories are kept without a correction of their weights", "t_optimal t_few", (SW, "return i, np.concatenate([w[big], np.full(m, c)])", "return i, w[i]")),
    ("the kept weights are all equal", "t_optimal", (SW, "np.concatenate([w[big], np.full(m, c)])", "np.full(n, 1.0 / n)")),
    ("the filter looks one batch ahead", "t_switch", (SW, "s.start(t, w, a1, b1)\n        v = world.sample(t,", "s.start(t, w, a1, b1)\n        v = world.sample(min(t + (t > 0), T - 1),")),
    ("old labels are forgotten", "t_switch", (SW, "        there = np.arange(MOST)[None] < self.k[:, None]\n", "        there = np.arange(MOST)[None] >= self.k[:, None] - 1\n        there &= np.arange(MOST)[None] < self.k[:, None]\n")),
    ("a repetition has the same numbers", "t_switch", (AR, "return (F if family == \"A\" else A40).Several(st, a, rep)", "return (F if family == \"A\" else A40).Several(st, a, 0)")),
    ("the opening batch draws our filter's number", "t_switch", (AR, "Settings()._replace(start=size.start)", "Settings()"), CRASH),
    ("... and nobody counts", "t_switch", (AR, "Settings()._replace(start=size.start)", "Settings()"), (SW, "if places[t] != (size.tries if t else size.start):", "if False:")),
    ("the large run in B has the ordinary places", "t_switch", (AR, "W.Size(192, 4096, 20480, 24576)", "W.Size(192, 4096, 10240, 24576)")),
    ("the large run has more histories and not more points", "t_arms", (AR, "W.Size(192, 4096, 20480, 24576)", "W.Size(384, 2048, 20480, 24576)")),
    ("the first departure counts as evidence for new labels", "t_counts", (SW, "choice = change & (self.k > 1) & (self.k < MOST)", "choice = change")),
    ("... which the enumeration sees too", "t_enumeration", (SW, "choice = change & (self.k > 1) & (self.k < MOST)", "choice = change")),
    ("`SW hdp` runs with the chosen setting", "t_arms", (AR, "{HDP: learned}", "{HDP: setting}")),
    # ---- streams
    ("a stream too few", "t_streams", (ST, "STREAMS = 32", "STREAMS = 31")),
    ("the setting is chosen on test streams", "t_streams", (ST, "A=range(44200, 44212)", "A=range(44000, 44012)")),
    ("5 rows in place of 4", "t_streams", (ST, "= 542, 5, 3, 10, 4, 5, 8", "= 542, 5, 3, 10, 5, 5, 8")),
    ("4/14 has 7 returns", "t_streams", (ST, 'A4=Cell("A", 4)', 'A4=Cell("A", 7)')),
    ("near returns are exact", "t_streams", (ST, "    if c.near:\n", "    if False:\n")),
    ("near returns are twice as far", "t_streams", (ST, "math.sqrt(D), 200", "2.0 * math.sqrt(D), 200")),
    ("near returns start from the first visit", "t_streams", (ST, "        last[o] = i\n", "        last.setdefault(o, i)\n")),
    ("the noise has another size", "t_streams", (ST, "+ S5.NOISE * e", "+ 1.3 * S5.NOISE * e")),
    ("anybody may build a stream of the study", "t_streams", (ST, "        if not real:\n", "        if False:\n")),
    ("the checks may build a stream of the study", "t_streams", (ST, "if os.environ.get(CHECKS):", "if False:")),
    ("the looked-up levels are not used", "t_levels", (ST, "if (family, seed) in KNOWN else", "if False else")),
    ("every level looked up passes", "t_levels", (ST, "th.tolist() in KNOWN[family, seed] if", "True if")),
    ("v5.40's function stays replaced", "t_levels", (RU, "    finally:\n        S40.identified = own\n", "    finally:\n        pass\n")),
    ("the search misses the last hundred", "t_unused", (UN, "[0-3]\\d\\d|9", "[0-2]\\d\\d|9")),
    # ---- the arms
    ("family A gets v5.40's proposal", "t_arms", (AR, "return (F if family == \"A\" else A40).", "return A40.")),
    ("archived and other particles are mixed up", "t_arms", (BE, "1.0 - at[\"origin\"][:, 0]", "at[\"origin\"][:, 0]")),
    ("the watcher changes the noise law", "t_arms", (BE, "return super().after(t, w, sse, a, b)", "a *= 1.01\n        return super().after(t, w, sse, a, b)")),
    ("the watcher stays in the filter", "t_arms", (BE, "        F.LAWS[\"learned\"] = own\n", "        pass\n")),
    ("SW's large run is an ordinary one", "t_arms", (AR, "size[\"large\"], REPETITIONS + n", "size[\"ordinary\"], REPETITIONS + n")),
    ("SW's setting is not used", "t_arms", (AR, "rivals = size or SIZE[f], {SW: setting,", "rivals = size or SIZE[f], {SW: \"half own\",")),
    ("`pool` is `mix`", "t_arms", (AR, "prior = arm.split()[0]\n", "prior = arm.split()[0].replace(\"pool\", \"mix\")\n"), CRASH),
    # ---- part B
    ("the walk looks upwards alone", "t_walk", (WI, "else None) for by in (-1, 1)]", "else None) for by in (1,)]"), ),
    ("the walk never moves the motion scale", "t_walk", (WI, "    for k, steps in LADDERS.items():\n        v = getattr", "    for k, steps in list(LADDERS.items())[:2]:\n        v = getattr")),
    ("one round alone", "t_walk", (WI, "ROUNDS, CENTRES, CLOSE, FINAL = 3,", "ROUNDS, CENTRES, CLOSE, FINAL = 1,")),
    ("the centres are the worst", "t_walk", (WI, "sorted(out.items(), key=lambda kv: kv[1])", "sorted(out.items(), key=lambda kv: -kv[1])")),
    ("v5.40's choice is no centre", "t_walk", (WI, "(*centres(means(t)), *old)", "centres(means(t))")),
    ("a word without an interval stands", "t_readings", (RE, "    if NOTHING in (new[\"word\"], old[\"word\"]):\n", "    if False:\n")),
    ("a ladder's end counts as inside", "t_walk", (WI, "        if n is None:\n", "        if False:\n"), CRASH),
    ("a neighbour that did not run counts as run", "t_walk", (WI, "elif n not in table:", "elif False:")),
    ("v5.40's choice is not repeated", "t_walk", (WI, "for c in list(means(t))[:FINAL]), *old]", "for c in list(means(t))[:FINAL])]")),
    ("a configuration that broke down stays in the choice", "t_report", (RU, 'if any(v["broke"] for v in runs):', "if False:")),
    ("the choice rests on one repetition", "t_report", (RU, "if second and len(x) != A40.REPETITIONS:", "if False:")),
    ("another stream is taken for v5.40's", "t_launch", (RU, "u.seed + k * A40.AGAIN for k in seeds", "u.seed + 1 + k * A40.AGAIN for k in seeds")),
    ("the choice runs again after it was made", "t_launch", (RU, "part in rest[:-1] and done(choice)", "False")),
    # ---- part C
    ("C and G are mixed up", "t_breakeven", (BE, 'q["kind"] == 0, q["kind"] == 1', 'q["kind"] == 1, q["kind"] == 0')),
    ("the population is not balanced", "t_breakeven", (BE, "return 0.5 / n[kind]", "return np.full(len(kind), 1.0 / len(kind))")),
    ("a lower bound is called informative", "t_breakeven", (BE, '"NO" if e >= d / 2.0 else "NOT KNOWN"', '"NO" if e >= d / 2.0 else "YES"')),
    ("the opening regime counts as new", "t_breakeven", (BE, "if v.kind in (FIRST, RETURN):", "if True:")),
    ("the predicted saving forgets the cost", "t_breakeven", (BE, "- (1.0 - share) * bottom[\"C\"]", "- 0.0 * bottom[\"C\"]")),
    # ---- readings and report
    ("the claim needs one family", "t_readings", (RE, "if len(gain) == len(top) and", "if gain and")),
    ("the better `hdp` setting is not asked", "t_readings", (RE, " and (f not in learned or under(learned[f], CLEAR))", "")),
    ("SW's own win is judged on `hdp`", "t_readings", (RE, "    lost, won = ", "    top = {**top, **learned}\n    lost, won = ")),
    ("a lead of 15 % that is gone still stands", "t_readings", (RE, "under(old, LEAD) != under(new, LEAD)", "False")),
    ("the lead is read from the ordinary runs alone", "t_readings", (RE, "under(old, LEAD) != under(new, LEAD)", "(old[\"ordinary\"][\"high\"] < LEAD) != (new[\"ordinary\"][\"high\"] < LEAD)")),
    ("`SW hdp` runs where `hdp` was chosen", "t_report", (RU, "c: None if A.SETTINGS[cells[c][\"winner\"]][0] == \"hdp\" else hdp(got[c])", "c: None")),
    ("`SW hdp` is the better of all settings", "t_report", (RU, "if A.SETTINGS[k][0] == \"hdp\"})", "})")),
    ("a choice outside the list is not marked beside the word", "t_report", (RP, "; the choice is not inside the list\" * bool(end)", "\" * bool(end)")),

    ("the claim does not ask for 5 %", "t_readings", (RE, "CLEAR, LOSS = 0.95", "CLEAR, LOSS = 1.0")),
    ("the large runs are not asked", "t_readings", (RE, 'return all(pair[k]["high"] < limit for k in KINDS)', 'return all(pair[k]["high"] < limit for k in KINDS[:1])')),
    ("the cost is not asked", "t_readings", (RE, " and len(cost) == len(none)", "")),
    ("a win of the switching filter is not said", "t_readings", (RE, "    if len(lost) == len(top):\n", "    if False:\n")),
    ("... in one family", "t_readings", (RE, "    if lost:\n", "    if False:\n")),
    ("worse places are not named", "t_readings", (RE, '*text("Worse", bad), ', "")),
    ("a changed word is not said", "t_readings", (RE, 'if new["word"] == old["word"]:', "if True:")),
    ("SW over `mix`", "t_report", (RP, "[e[w][a][s][k] for k in e[w][a][s]], [e[w][b][s][k] for k in e[w][a][s]]", "[e[w][b][s][k] for k in e[w][a][s]], [e[w][a][s][k] for k in e[w][a][s]]")),
    ("the verdict is not in the first line", "t_report", (RP, 'out = [f"**{word[0]', 'out = ["", f"**{word[0]')),
    ("the large runs are the ordinary ones", "t_report", (RP, "FIELDS = dict(zip(X.KINDS, V.KEYS))", 'FIELDS = dict(zip(X.KINDS, ("runs", "runs")))')),
    ("BRPC's old choice stands for the new one", "t_report", (RP, '{s: t["winner"] for s, t in pick["cells"][u.cell].items()}', 'pick["before"][u.cell]'), CRASH),
    ("a test made with another choice is read", "t_report", (RP, 'if r["choice"] != V.sha256(Path(out) / "setting.json"):', "if False:")),
    ("the same stream may come twice", "t_report", (RP, 'if digests.setdefault(r["digest"], u) != u:', "if False:")),
    ("a changed choice is not noticed", "t_report", (RU, "    if any(made.get(k) != v for k, v in again.items()):", "    if False:")),
    # ---- the launch
    ("part A comes first", "t_plan", (RU, 'PARTS = (*(p for k', 'PARTS = ("choice", *(p for k'), ),
    ("v5.40's records are not in the key", "t_plan", (RU, '{"v5.40": of_old(plan["old"])}', '{"v5.40": ""}')),
    ("the study may write anywhere", "t_plan", (RU, "if os.path.realpath(out) != os.path.realpath(ROOT / DIR):", "if False:")),
    ("a limit of the specification is another one", "t_plan", (SP, "is below 0.95 in both families", "is below 0.97 in both families"), CRASH),
    ("the launcher does not watch the switching filter", "t_plan", (LA, "calib tools/recall_switch tools/recall_share", "calib tools/recall_share")),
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
            if old == new or f == f"{P}test_v542.py" or (root / f).read_text(encoding="utf-8").count(old) != 1 or not (root / f).resolve().is_relative_to(root)]


def check(root: Path, tests: str) -> tuple:
    """(kind: passed, failed, crashed or hangs; the words) of the checks on a copy, which comes first on the path."""
    env = {k: v for k, v in os.environ.items() if not k.startswith(("BRPC_", "PYTHONPATH"))}
    try:
        r = subprocess.run([sys.executable, "-W", "ignore", "-m", "tools.recall_switch.test_v542", *tests.split()], cwd=root, capture_output=True, text=True, timeout=5400,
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
