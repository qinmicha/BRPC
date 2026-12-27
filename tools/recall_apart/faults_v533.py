"""Faults injected on purpose into v5.33: every one of them must make a check of test_v533.py fail.  Run from the repository root:

    python -m tools.recall_apart.faults_v533 [--workers N] [number ... | from-to]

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
P, SP, LA = "tools/recall_apart/", "docs/notes/v533_spec.md", "figs/recall/logs/s33_v533_run.sh"
EV, FI, FO, ST, SC, AR, RE, RP, RU, UN = (f"{P}{f}.py" for f in ("evidence", "filters", "forecast", "streams", "scores", "arms", "readings", "report", "run_v533", "unused"))
CRASH = "stops by itself"

# (what, checks, edits (file, old, new) ..[, CRASH])
FAULTS = [
    # ---- the evidence
    ("eleven batches of a closure judge a birth", "t_ratio", (EV, "last - ROWS + 1", "last - ROWS")),
    ("old residuals play no part", "t_ratio", (EV, "r - j.A @ (j.y[None] - f(j.X, x)).T.astype(float)", "r")),
    ("the predictive covariance is the prior one", "t_ratio", (EV, "np.linalg.cholesky(C - A @ cross)", "np.linalg.cholesky(C)")),
    ("the new batch has no noise in the base density", "t_ratio", (EV, "kernel(st.X[t], st.X[t]) + kernel.nugget * np.eye(st.X.shape[1])", "kernel(st.X[t], st.X[t]) + 0.5 * kernel.nugget * np.eye(st.X.shape[1])")),
    ("tau^2 is left out", "t_ratio", (EV, ".sum(0) / tau2 -", ".sum(0) -")),
    ("the determinant is left out", "t_ratio", (EV, " / tau2 - np.log(np.diag(chol)).sum()", " / tau2")),
    ("a cloud's closures are added, not averaged", "t_ratio", (EV, "log(self.rho / l.shape[1]) + np", "log(self.rho) + np")),
    ("no part for a new error", "t_ratio", (EV, "np.logaddexp(log(1.0 - self.rho), log(", "np.logaddexp(-np.inf, log(")),
    ("the bracket forgets 1 - rho", "t_bracket", (EV, "log(1.0 - self.rho) + D[:, i], np.flatnonzero", "-np.inf + 0.0 * D[:, i], np.flatnonzero")),
    ("B is left out where S_k alone is small", "t_far", (EV, "near = D + top >", "near = D >")),
    ("S_k is left out before B is asked", "t_far", (EV, " - np.maximum(top, 0.0) - math.log(self.each)", " - 0.0 * top - math.log(self.each)")),
    ("the bound of B is the error at the prior's mean", "t_far", (EV, "return np.array(top)[None] - height(self.chol, r, self.tau2)[:, None]", "return np.array(top)[None] + 0.0 * height(self.chol, r, self.tau2)[:, None]")),
    ("the error is booked on the next closure", "t_bracket", (EV, "back[of, k.index] = b[:, c]", "back[of, k.index + 1] = b[:, c]")),
    ("the origin of a birth is shifted by one state", "t_bracket", (EV, "origin[:, 1 + e.state] = part", "origin[:, 2 + e.state] = part")),
    ("half a_0 too much", "t_bracket", (EV, "self.new = 1.0 - m if entries else 1.0", "self.new = 1.0 - m / 2 if entries else 1.0")),
    ("tau^2 has no prior", "t_errors", (EV, "(F.B0 + 0.5 * q) / (F.A0 + 0.5 * n)", "q / n")),
    ("the kernel from the last closure alone", "t_errors", (EV, "closed[-F.LAST:]", "closed[-1:]")),
    ("the kernel is chosen once", "t_errors", (EV, "        if key != self.seen:\n", "        if self.seen is None:\n")),
    ("`mix` keeps all of a_0 on U", "t_mix", (EV, "self.new, self.T = self.new / 2.0, Broad(", "self.new, self.T = self.new, Broad(")),
    ("`mix` without its broad part", "t_mix", (EV, "(self.T.density(x) if self.T else 0.0)", "0.0")),
    # ---- the filter
    ("no cut", "t_cut", (FI, " if cut and rho else 0.0", " if False else 0.0")),
    ("the cut reaches the fresh births alone", "t_cut", (FI, "born_now(x, seen + c, lx, fx)", "born_now(x, seen, lx, fx)")),
    ("the atoms' weights without the evidence", "t_grid", (FI, "seen = whole + np.concatenate(", "seen = whole + 0.0 * np.concatenate(")),
    ("the evidence of the first cloud for all", "t_grid", (FI, "J.gain(i, x[i * ATOMS", "J.gain(0, x[i * ATOMS")),
    ("the guided places without the broad part", "t_same", (FI, "np.log(h * J.fresh(s.theta) * BOX ** d)", "math.log(h * J.new)")),
    ("a cloud forgets its older closures", "t_forecast", (FI, "for k in e.kept) + (kept,)", "for k in e.kept[:0]) + (kept,)")),
    ("a Metropolis step under the law of the present batch", "t_carried", (FI, "= served[b].density(new[of], columns)", "= served[t].density(new[of], columns)")),
    ("after a Metropolis step the errors stay", "t_carried", (FI, "origin[z[ok]], back[z[ok]] = there[ok], again[0][ok], again[1][ok]", "origin[z[ok]] = there[ok], again[0][ok]")),
    ("resampling mixes up the errors", "t_carried", (FI, "birth[i], origin[i], back[i]", "birth[i], origin[i], back[i[::-1]]")),
    ("the extra places are left out", "t_tries", (FI, "(tries(a, t) - ATOMS * len(entries) if extra else a.jump)", "a.jump")),
    ("`mix` gets fewer places", "t_tries", (FI, "(tries(a, t) - ATOMS * len(entries) if extra", "(tries(a, t) - ATOMS * len(entries) * (1 + broad) if extra")),
    ("the atoms come on top of the total", "t_tries", (FI, "(tries(a, t) - ATOMS * len(entries) if extra", "(tries(a, t) if extra")),
    ("the total follows the arm's own archive", "t_tries", (FI, "(tries(a, t) - ATOMS * len(entries) if extra", "(a.jump + ATOMS * len(entries) if extra")),
    ("the references without any extra places", "t_tries", (FI, "tries(self.a, t) - self.a.jump if t else 0", "0")),
    ("the total counts one more cloud than can be there", "t_tries", (FI, "min(CLOUDS, t // a.shortest)", "min(CLOUDS, 1 + t // a.shortest)")),
    ("an arm reads the true levels", "t_look", (FI, "        h, p, parts = counts.hazard(t), counts.law(), []", "        h, p, parts = counts.hazard(t) * (0.99 if st.theta[t, 0] > 1.5 else 1.0), counts.law(), []")),
    ("`both` is rho = 1", "t_launch", (EV, "response=1.0, both=0.5", "response=1.0, both=1.0"), CRASH),
    # ---- the forecast
    ("the loan by theta alone for every rule", "t_forecast", (FO, "if not S.rho:", "if True:")),
    ("`theta` lends by the error's probability", "t_forecast", (FO, "if not S.rho:", "if False:")),
    ("the wrong closure's rows", "t_forecast", (FO, "c = S.closed[j]", "c = S.closed[j - 1]")),
    # ---- the runs
    ("one large repetition", "t_repetitions", (AR, "REPETITIONS + n), k, st) for n in range(REPETITIONS)]", "REPETITIONS + n), k, st) for n in range(1)]")),
    ("the large runs repeat the ordinary random numbers", "t_repetitions", (AR, "REPETITIONS + n), k, st)", "n), k, st)")),
    ("a forecast in every run", "t_repetitions", (AR, "n < FORECASTS), k, st)", "True), k, st)")),
    ("the forecast is scored against the noisy responses", "t_repetitions", (AR, '(r.pred[k] - i["clean"])', "(r.pred[k] - st.Y)")),
    # ---- the streams
    ("anybody gets a stream of the study", "t_streams", (ST, "    if any(BLOCK[0] <= int(n) <= BLOCK[1] for n in numbers):", "    if False:")),
    ("B has one error function per level", "t_streams", (ST, "[1 + VISITS * len(at) + i for i in range(VISITS)]", "[1 + VISITS * len(at)] * VISITS")),
    ("a new error with the old one's projection", "t_streams", (ST, "self.base.__dict__, kept={})", "self.base.__dict__)")),
    ("the masked error is not projected", "t_streams", (ST, " - self.fam.jacobian(X, th[None])[0] @ self.p", "")),
    ("a copy may stand beside its base", "t_streams", (ST, ".min() > 1 for k in range(BASES)", ".min() > 0 for k in range(BASES)")),
    ("a copy may come before its base", "t_streams", (ST, "where[k + BASES][0] > where[k][0] and ", "")),
    ("refused base levels are not counted", "t_refused", (ST, '            drawn["refused"] += 1  ', "            pass  ")),
    ("a copy too far away is kept", "t_margin", (ST, "if far > NEAREST or best", "if best")),
    ("a base level is not asked whether another basin fits as well", "t_refused", (ST, "if margin(world, t, th) < S5.GAP:", "if False:")),
    ("neither is a level of A and B", "t_refused", (ST, "if all(margin(world, world.version(i), th) >= S5.GAP for i in dict.fromkeys(v)):", "if True:")),
    ("nor a masked copy", "t_margin", (ST, "if margin(world, k, u, [th, *(v for _, v in rivals)]) >= S5.GAP:", "if True:")),
    ("the gap is judged on the coarser rows", "t_margin", (ST, "if excess < HOPEFUL:", "if False:")),
    ("the distance without the constructed curve", "t_margin", (ST, "far = float(((k(common(), u) - was) ** 2).mean())", "far = (1.0 - c) ** 2 * m")),
    ("the first possible copy is taken", "t_margin", (ST, "if far > NEAREST or best is not None and far >= best[2]:", "if far > NEAREST or best is not None:")),
    ("the audit looks at the first error function alone", "t_audit", (ST, "    for truth, at in of.values():", "    for truth, at in [*of.values()][:1]:")),
    ("s32 is opened", "t_unused", (UN, '"figs/recall/s31", "figs/recall/s32")', '"figs/recall/s31")')),
    # ---- the scores
    ("a masked regime is a first visit like others", "t_scores", (SC, "return [MASKED if v.level in masked and v.kind == FIRST", "return [MASKED if False")),
    ("MASK10 has two batches", "t_scores", (SC, "MASK10=pick(MASKED, 0, T)", "MASK10=pick(MASKED, 0, EARLY)")),
    ("REV has the first batch of a return", "t_scores", (SC, "REV=pick(RETURN, 1, T)", "REV=pick(RETURN, 0, T)")),
    ("the error is back whenever the level is", "t_scores", (SC, "out.append((level, v) in seen)", "out.append(level in {a for a, _ in seen})")),
    ("the second batch counts its own births alone", "t_scores", (SC, "(run.before[t] if i else 0.0), 0.0", "0.0, 0.0")),
    ("the births of the batch before get the levels of this one", "t_scores", (SC, "(run.before, t - 1))[:1 + i]", "(run.before, t))[:1 + i]")),
    ("a wrong level counts as right", "t_scores", (SC, "levels_of(run.closures, level, at).items() if o == v.level)", "levels_of(run.closures, level, at).items())")),
    # ---- the readings and the report
    ("a word without the large runs", "t_readings", (RE, "return a if large is None or a == say(large) else WITHHELD", "return a")),
    ("Q1 reads returns in A", "t_readings", (RE, '"Q1": ("Q1", ("theta", "reset"), "B", "RET", None)', '"Q1": ("Q1", ("theta", "reset"), "A", "RET", None)')),
    ("Q1 is supported unless WORSE", "t_readings", (RE, '    if w["Q1"] == BETTER:', '    if w["Q1"] != WORSE:')),
    ("a withheld limit counts as kept", "t_readings", (RE, 'if w["Q2b"] == BETTER and not beyond and not off:', 'if w["Q2b"] == BETTER and not beyond:')),
    ("the limit in B is 1.05", "t_readings", (RE, '("both", "theta"), "B", "RET", RETURNS)', '("both", "theta"), "B", "RET", TIGHT)')),
    ("the response is enough although B is withheld", "t_readings", (RE, "    elif dumb(b) or dumb(near):", "    elif dumb(b):")),
    ("the response is enough beyond 1.10 in B", "t_readings", (RE, "    elif near == BEYOND:", "    elif False:")),
    ("a withheld window is put as harm not shown", "t_readings", (RE, "for of in ((WORSE,), (BETTER, UNDECIDED)))", "for of in ((WORSE,), (BETTER, UNDECIDED, WITHHELD)))")),
    ("the head of Q3 hides a withheld window", "t_readings", (RE, "WITHHELD if WITHHELD in quiet else ", "")),
    ("no reading is called WITHHELD", "t_readings", (RE, "WITHHELD if WITHHELD in quiet else ", "WITHHELD if quiet else ")),
    ("protection without BETTER", "t_readings", (RE, "for s, v in guards.items() if v == BETTER]", "for s, v in guards.items() if v != WORSE]")),
    ("Q4 without the condition in A", "t_readings", (RE, 'need = {"theta B": WORSE, "both B": WITHIN, "both A": WITHIN}', 'need = {"theta B": WORSE, "both B": WITHIN}')),
    ("the ratio is upside down", "t_report", (RP, "return X.ratio([a[k][score] for k in both], [b[k][score] for k in both])", "return X.ratio([b[k][score] for k in both], [a[k][score] for k in both])")),
    ("the large run is the ordinary one", "t_report", (RP, 'score) for way in ("ordinary", "large"))\n        words', 'score) for way in ("ordinary", "ordinary"))\n        words')),
    ("the refusals are left out", "t_report", (RP, "{r['refused']} were refused", "some were refused")),
    ("false returns of all new regimes together", "t_report", (RP, 'for of, hit in r["label"] if of == kind]', 'for of, hit in r["label"]]')),
    # ---- runner and launcher
    ("the specification has another number of streams", "t_launch", (SP, "30 streams, 33200-33229", "30 streams, 33200-33228"), CRASH),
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
            if old == new or f == f"{P}test_v533.py" or (root / f).read_text(encoding="utf-8").count(old) != 1 or not (root / f).resolve().is_relative_to(root)]


def check(root: Path, tests: str) -> tuple:
    """(kind: passed, failed, crashed or hangs; the words) of the checks on a copy, which comes first on the path."""
    env = {k: v for k, v in os.environ.items() if not k.startswith(("BRPC_", "PYTHONPATH"))}
    try:
        r = subprocess.run([sys.executable, "-W", "ignore", "-m", "tools.recall_apart.test_v533", *tests.split()], cwd=root, capture_output=True, text=True, timeout=5400,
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
