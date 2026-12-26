"""Faults injected on purpose into v5.31: every one of them must make a check of test_v531.py fail.  Run from the repository root:

    python -m tools.recall_several.faults_v531 [--workers N] [number ... | from-to]

As v5.30's (tools/recall_learn/faults_v530.py): a fault is one or more edits of a temporary copy of this package, of the launcher and of the specification; before an edit its text must occur
exactly once in its file, and the checks themselves are not edited.  Everything else is a link to the repository's.  The named checks run on the copy, one process per fault, N faults at a time
(default 1), and one of them has to fail with its own words (a crash counts only where the fault says so).  Before the faults the unchanged copy has to pass every check that is named.  Streams of
the study are never built: see watched in test_v531.py."""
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
P, SP, LA = "tools/recall_several/", "docs/notes/v531_spec.md", "figs/recall/logs/s31_v531_run.sh"
FI, FO, GR, ST, RI, AR, RE, RP, RU, UN = (f"{P}{f}.py" for f in ("filters", "forecast", "grid", "streams", "rivals", "arms", "readings", "report", "run_v531", "unused"))
CRASH = "stops by itself"

# (what, checks, edits (file, old, new) ..[, CRASH])
FAULTS = [
    # ---- the guided move
    ("the first-stage weight is left out", "t_moves", (FI, " - np.log(n * a[i]), i", ", i")),
    ("a factor n is missing in it", "t_moves", (FI, "np.log(n * a[i]), i", "np.log(a[i]), i")),
    ("the blind share is left out of the density", "t_moves", (FI, "np.logaddexp(math.log(1.0 - BLIND) + student, math.log(BLIND) + prior)", "(math.log(1.0 - BLIND) + student)")),
    ("Student's density without the factor on the spread", "t_moves", (FI, " - size[i] - d * math.log(WIDEN))", " - size[i])")),
    ("Student's density of another ancestor", "t_moves", (FI, "np.linalg.inv(C[i]), th - m[i]) / WIDEN", "np.linalg.inv(C), th - m[i]) / WIDEN")),
    ("K_q without its truncation constant", "t_walls", (FI, "np.log(q * math.sqrt(2.0 * math.pi) * z)).sum(1)", "np.log(q * math.sqrt(2.0 * math.pi))).sum(1)")),
    ("points outside the box are pushed to the wall and count", "t_walls", (FI, "prior = np.where(inside, log_kernel(th, x[i], q), -np.inf)", "prior = log_kernel(np.clip(th, 0.0, BOX), x[i], q)")),
    # ---- the filter
    ("no Newton step: the proposal stays at the ancestor", "t_filter", (FI, "for _ in range(NEWTON):", "for _ in range(0):"), (FI, "lambda r, u: -0.5 * (r * r).sum(1) / s2 -", "lambda r, u: 0.0 * (r * r).sum(1) / s2 -")),
    ("the hazard is not in the weights of the stay part", "t_grid", (FI, "lw = lw + math.log(1.0 - h) + l", "lw = lw + l")),
    ("the mass of a class is spread over the wrong number of particles", "t_grid", (FI, "math.log(mass[j] / n) + l", "math.log(mass[j] / a.stay) + l")),
    ("first coordinates are counted, not vectors", "t_filter", (FI, "return len(np.unique(np.ascontiguousarray(th).view(np.dtype((np.void, th.dtype.itemsize * th.shape[1])))))", "return len(np.unique(th[:, 0]))")),
    ("no regulariser in the proposal's covariance", "t_filter", (FI, " + LEAST ** 2 * np.eye(d)).T", " + 1e-14 * np.eye(d)).T")),
    ("the Metropolis target forgets J at birth", "t_grid", (FI, " + log_jump(new[of], served[b][0], a.memory)", "")),
    ("the memory part has no factor m", "t_grid", (FI, "l + math.log(h * m / len(x))", "l + math.log(h / len(x))")),
    ("a cloud's density without truncation", "t_walls", (FI, "/ q ** 2 - z).sum(1)", "/ q ** 2).sum(1)")),
    ("m = 0 keeps clouds", "t_memory", (FI, "            if a.memory:\n                x, v = laws[end]", "            if True:\n                x, v = laws[end]")),
    ("the noise of the next batch is used", "t_look", (FI, "return -0.5 * (r * r).sum(1, dtype=np.float64) / st.s2[t], f", "return -0.5 * (r * r).sum(1, dtype=np.float64) / st.s2[min(t + 1, T - 1)], f")),
    ("theta at birth follows a moving theta", "t_paths", (FI, "parts.append((th, lw, born, k, past + l, f, birth))", "parts.append((th, lw, born, k, past + l, f, th))")),
    ("an accepted Metropolis step keeps the old path", "t_paths", (FI, "F[z[of[ok[of]]], WINDOW - 1 - n:] = f[ok[of], t - b - n:]", "pass"), ),
    ("mean paths over everybody, there or not", "t_paths", (FI, "there = np.flatnonzero(of & (born <= t - (WINDOW - 1 - u)))", "there = np.flatnonzero(of)[:len(F)]"), CRASH),
    ("constant and moving particles in one mean path", "t_paths", (FI, "enumerate((k == 0, k > 0)):", "enumerate((k >= 0, k > 0)):")),
    ("an uncovered batch gets the response 0", "t_paths", (FI, "/ s[:, None], np.nan), s", "/ s[:, None], 0.0), s")),
    # ---- the forecast
    ("an uncovered batch of a store is kept", "t_store", (FO, "    ok = s > 0\n", "    ok, s = s >= 0, np.maximum(s, 1e-300)\n"), CRASH),
    ("everybody's share of q = 0 for every row", "t_store", (FO, "still = (mass[0, ok] / s[ok])[:, None]", "still = np.full((int(ok.sum()), 1), mass[0].sum() / mass.sum())")),
    ("the present theta explains a store's rows", "t_store", (FO, "st.fam.ysim32(flat(st, *c.rows)[0], birth)", "st.fam.ysim32(flat(st, *c.rows)[0], S.theta[of])")),
    ("the present theta decides which store", "t_store", (FO, "D = cloud_density(birth, clouds)", "D = cloud_density(S.theta[of], clouds)")),
    ("m is missing in P(store | birth)", "t_store", (FO, "* m / len(clouds)\n", "/ len(clouds)\n")),
    ("new history is seen by its length", "t_kernel", (FO, "newest = (S.closed[-1].first, S.closed[-1].last) if S.closed else None", "newest = len(S.closed) or None")),
    ("before the first closure the kernel is chosen once", "t_kernel", (FO, " or (newest is None and t % EVERY == 1):", ":")),
    ("the variance is not integrated out", "t_kernel", (FO, "(A0 + 0.5 * len(r)) * math.log(B0 + 0.5 * float(r @ cho_solve(f, r)))", "0.5 * float(r @ cho_solve(f, r))")),
    ("no nugget in the prediction", "t_kernel", (FO, "C[np.diag_indices(len(C))] += kernel.nugget", "C[np.diag_indices(len(C))] += 1e-6")),
    ("the additive kernel is a product", "t_kernel", (FO, "return sum(np.exp(-0.5 * (A[:, j, None] - B[None, :, j]) ** 2 / length ** 2) for j in range(A.shape[1])) / A.shape[1]", "return np.exp(-0.5 * sum((A[:, j, None] - B[None, :, j]) ** 2 for j in range(A.shape[1])) / length ** 2)")),
    ("the forecast knows the batch's responses", "t_look", (FO, "        self.learn(st, t, S, [(p[4], p[5]) for p in parts])\n", "        self.learn(st, t, S, [(p[4], p[5]) for p in parts])\n        parts = [(*p[:3], p[3] + 0.01 * st.Y[t].mean(), *p[4:]) for p in parts]\n")),
    ("own rows one batch off", "t_forecast", (FO, "X, Y = flat(st, t - n, t - 1)", "X, Y = flat(st, t - n - 1, t - 2)")),
    ("recall is own", "t_forecast", (FO, "                out[name] += W * (mean + g)", "                out[name] += W * (mean + own[k])")),
    # ---- the paper's code
    ("the noise of the batch before its forecast", "t_look", (RI, "    pred = calib.predict_batch(x) if t else None\n    P.set_noise(calib, float(noise[t]))", "    P.set_noise(calib, float(noise[t]))\n    pred = calib.predict_batch(x) if t else None")),
    ("the published hazard everywhere", "t_paper", (RI, "hazard=c.hazard, forecast=True", "hazard=None, forecast=True")),
    ("the noise s_t^2 in place of s_t", "t_paper", (RI, "np.sqrt(np.asarray(st.s2, float))", "np.asarray(st.s2, float)")),
    ("a fixed noise that is not used", "t_paper", (RI, "np.full(len(st.X), c.fixed) if c.fixed else", "np.sqrt(st.s2) if c.fixed else")),
    ("no expanding support among the configurations", "t_paper", (RI, 'Config("B-BRPC-E", MANY), Config("C-BRPC-E", MANY), Config("BRPC-E", MANY))', "Config(\"B-BRPC-F\", 4096), Config(\"C-BRPC-F\", 4096))")),
    # ---- the streams
    ("anybody gets a stream of the study", "t_streams", (ST, "    if any(BLOCK[0] <= int(n) <= BLOCK[1] for n in numbers):", "    if False:")),
    ("the guard ends too early", "t_streams", (ST, "BLOCK, TRIAL = (31100, 31599)", "BLOCK, TRIAL = (31100, 31598)")),
    ("the error alone is not guarded", "t_streams", (ST, "    def __init__(self, kind: str, d: int, seed: int, real: bool = False):\n        guard(real, seed)\n", "    def __init__(self, kind: str, d: int, seed: int, real: bool = False):\n")),
    ("a method may run on cell I", "t_streams", (ST, 'if u.kind == "I" and not (real or generator):', "if False:")),
    ("the last stream of M5 is one of D5", "t_streams", (ST, "M5=range(31160, 31196)", "M5=range(31150, 31186)")),
    ("no projection", "t_error", (ST, "return self.features(X) @ u - self.fam.jacobian(X, th[None])[0] @ c", "return self.features(X) @ u")),
    ("I has another length", "t_error", (ST, "r.standard_normal((FEATURES, INPUTS)) / LENGTH", "r.standard_normal((FEATURES, INPUTS)) / 1.5")),
    ("I with functions of one input alone", "t_error", (ST, 'if self.kind == "I" else smooth(X)', "if False else smooth(X)"), CRASH),
    ("the error is twice as large", "t_error", (ST, "math.sqrt(SHARE * TOTAL / n)", "math.sqrt(4.0 * SHARE * TOTAL / n)")),
    ("the audit looks at the first batch alone", "t_audit", (ST, "    for th in st.theta:\n        if th.tobytes() in found:", "    for th in st.theta:\n        if found:"), CRASH),
    ("the audit starts at one place only and stays there", "t_audit", (ST, "best = another_basin(fam, X, z, tables, trend, grams, at, grid)", "best = th")),
    ("a return from the first batch on", "t_scores", (ST, "later = n >= 2", "later = n >= 1")),
    ("drifting stretches count as returns", "t_scores", (ST, "2 if level < 0 else int(level in seen)", "int(level in seen)")),
    ("errors against the noisy responses", "t_scores", (AR, 'np.asarray(f, float) - st.info["clean"]', "np.asarray(f, float) - st.Y")),
    # ---- readings and answers
    ("the interval is one-sided", "t_readings", (RE, "student.ppf(1.0 - LEVEL / 2.0, n - 1)", "student.ppf(1.0 - LEVEL, n - 1)")),
    ("BETTER at 1", "t_readings", (RE, 'return BETTER if g["high"] < 1.0', 'return BETTER if g["high"] <= 1.0')),
    ("WORSE at 1", "t_readings", (RE, 'WORSE if g["low"] > 1.0', 'WORSE if g["low"] >= 1.0')),
    ("at least 15 % by the mean", "t_readings", (RE, 'all(v["high"] < limit for v in (g, large or g))', 'all(v["ratio"] < limit for v in (g, large or g))')),
    ("at least 15 % without the large runs", "t_readings", (RE, "for v in (g, large or g))", "for v in (g, g))")),
    ("another word with more particles does not matter", "t_readings", (RE, "if direction(base) != direction(large):", "if False:")),
    ("the grid does not matter", "t_readings", (RE, "why = [] if within(grid, GRID)", "why = [] if True")),
    ("the arithmetic mean chooses", "t_readings", (RE, "float(np.exp(np.mean(np.log(list(v.values())))))", "float(np.mean(list(v.values())))")),
    ("no Holm step", "t_answers", (RE, 'out[first]["p"] <= LEVEL / 2.0', 'out[first]["p"] <= LEVEL')),
    ("the second passes without the first", "t_answers", (RE, "passed[second] = passed[first] and", "passed[second] = True and")),
    ("the smallest p counts for an answer", "t_answers", (RE, 'p=max(v[size]["p"]', 'p=min(v[size]["p"]')),
    ("I is no part of the answer", "t_answers", (RE, '("B", "M5"), ("B", "I5"))', '("B", "M5"))')),
    ("H on M is part of the answer", "t_answers", (RE, '("H", "C5"), ("B", "C5")', '("H", "C5"), ("H", "M5"), ("B", "C5")')),
    # ---- report, choice, runner
    ("P and Y on all streams", "t_report", (RP, 'late if kind in "PY" else every, grid,', "every, grid,")),
    ("a withheld word is shown", "t_report", (RP, "if why else said)", "if False else said)")),
    ("a run that broke down is passed over", "t_report", (RP, "    if one[1] == \"theta\" and any(math.isnan(a) or math.isnan(b) for a, b in v):\n        return X.ratio([], [])\n    if any(math.isnan(a) != math.isnan(b) for a, b in v):\n        return X.ratio([], [])\n", "")),
    ("the large run is the ordinary one", "t_report", (RP, 'size) for size in ("base", "large"))', 'size) for size in ("base", "base"))')),
    ("records of another stream are taken", "t_report", (RP, 'if r["digest"] != s["digest"] or', "if")),
    ("ONE is chosen with I5", "t_choice", (RU, 'TOGETHER = ("C5", "D5", "M5")', 'TOGETHER = ("C5", "D5", "M5", "I5")')),
    ("the choice is not checked", "t_choice", (RU, "    if any(made.get(k) != v for k, v in again.items()):", "    if False:")),
    ("a second choice after the winners", "t_choice", (RU, "    if late:\n        fail(f\"the choice is not made again", "    if False:\n        fail(f\"the choice is not made again")),
    ("clipped is raw", "t_choice", (RU, "clipped=readings.theta_rmse(A.clipped(run[\"theta\"])", "clipped=readings.theta_rmse(run[\"theta\"]")),
    ("the choice uses the held-out streams", "t_runner", (RU, 'return of[:plan["full"]], of[plan["full"]:]', 'return of[:plan["full"] + 1], of[plan["full"]:]')),
    ("changed code goes unseen", "t_runner", (RU, "for p in (*RUNS, *USED)}}", "for p in RUNS}}")),
    ("the study runs from files that are not committed", "t_runner", (RU, 'COMMITTED = ("calib", "tools/recall_several",', 'COMMITTED = ("calib",')),
    ("the specification has another margin", "t_spec", (SP, "below 0.85 (theta) or", "below 0.95 (theta) or")),
    ("the specification has other streams", "t_spec", (SP, "36 streams, 31160-31195", "36 streams, 31160-31194")),
    ("a used seed in a record is not seen", "t_unused", (UN, "look = RECORD if kind == \".json\" else CODE", "look = None if kind == \".json\" else CODE")),
    # ---- after the reviews of the code
    ("light particles pull the mean response to zero", "t_forecast", (FO, "heavy @ f[of] / heavy.sum()", "v @ f[of]")),
    ("no birth is served when none has BIRTH of the mass", "t_forecast", (FO, "        if not len(births): ", "        if False: "), CRASH),
    ("a better fit nearby counts as a gain", "t_audit", (ST, "/ float(own @ own) if away else 0.0,", "/ float(own @ own),")),
    ("the configurations without the one that has no detector", "t_paper", (RI, ', Config("BRPC-E", MANY))', ")")),
    ("a run that breaks down stops the job", "t_carried", (RI, "        except BREAKS as e:", "        except KeyError as e:"), CRASH),
    ("a ValueError stops the job", "t_carried", (RI, "RuntimeError, ValueError)", "RuntimeError)"), CRASH),
    ("after a breakdown theta is the middle of the box", "t_carried", (RI, 'theta = rows[-1]["theta"] if rows else', "theta = None if False else")),
    ("after a breakdown the simulator alone forecasts", "t_carried", (RI, "    if t0:\n", "    if False:\n")),
    ("after a breakdown the code stands one batch too early", "t_carried", (RI, "        for t in range(t0):", "        for t in range(t0 - 1):")),
    ("after a breakdown the code goes on learning", "t_carried", (RI, "        out.append(dict(theta=theta,", "        if calib:\n            calib.step_batch(torch.tensor(st.X[t]), torch.tensor(st.Y[t]))\n        out.append(dict(theta=theta,")),
    ("other random numbers after a breakdown", "t_carried", (RI, "        torch.manual_seed(int(seed))\n        calib = start(", "        torch.manual_seed(int(seed) + 1)\n        calib = start(")),
    ("an estimate that is no number is kept", "t_carried", (RI, 'if not (np.isfinite(r["theta"]).all() and', 'if not (True and')),
    ("a breakdown is not in the record", "t_carried", (AR, 'if r["broke"] else {}', "if False else {}"), CRASH),
    ("the ordinary budget's p alone", "t_answers", (RE, 'for size in ("gain", "large"))', 'for size in ("gain",))')),
    ("the large budget's p alone", "t_answers", (RE, 'for size in ("gain", "large"))', 'for size in ("large",))')),
    ("nobody is told who left the choice", "t_readings", (RE, "gone[k] = dict(", "dict("), CRASH),
    ("the winner's mean on all streams beside the rest", "t_readings", (RE, "winner=geo(winner))", "winner=means[winner])")),
    ("R looks at theta alone", "t_report", (RP, 'for k in ((q[0], "theta"), q))', 'for k in ((q[0], "theta"),))'), CRASH),
    ("R does not look at theta for a response", "t_report", (RP, 'for k in ((q[0], "theta"), q))', "for k in (q,))")),
    ("R looks at recall, not at own", "t_report", (RP, "for q in KEYS[kind] if q[0] in A.ARMS for k", "for q in KEYS[kind][:1] if q[0] in A.ARMS for k"), CRASH),
    ("R over all streams", "t_report", (RP, "for s in streams]))", "for s in scores]))")),
    ("a stream with a breakdown is left out", "t_report", (RP, "base, large = (pair(scores, streams,", "base, large = (pair(scores, [s for s in streams if s not in carried],")),
    ("the ratio without such streams is the one with them", "t_report", (RP, "[s for s in streams if s not in gone]", "streams")),
    ("the breakdowns of the rival for the response count for theta", "t_report", (RP, 'dict(P="T", Y="Y")', 'dict(P="Y", Y="T")')),
    ("the report is silent on who left the choice", "t_report", (RP, "for a, g in q[\"gone\"].items()]", "for a, g in ()]")),
    ("the headline hides theta on I and M", "t_report", (RP, 'OUTSIDE = dict(RETURNING=(("P", "I5"), ("H", "I5"), ("H", "M5")),', "OUTSIDE = dict(RETURNING=(),")),
    ("a NO is not marked as unadjusted", "t_report", (RP, 'if a["answer"] == "NO" else ""', 'if False else ""')),
    ("a bar in a name splits the row", "t_report", (RP, "[[f\"rival T: {c['T']['winner']}\"", "[[f\"rival T: {c['T']['winner']} | x\"")),
    ("the specification says ten configurations", "t_spec", (SP, "detectors, 11 configurations", "detectors, 10 configurations")),
    ("the launcher goes on without a part", "t_launch", (LA, "for part in ours rivals selection winner report; do", "for part in ours rivals selection report; do")),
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
            if old == new or f == f"{P}test_v531.py" or (root / f).read_text(encoding="utf-8").count(old) != 1 or not (root / f).resolve().is_relative_to(root)]


def check(root: Path, tests: str) -> tuple:
    """(kind: passed, failed, crashed or hangs; the words) of the checks on a copy, which comes first on the path."""
    env = {k: v for k, v in os.environ.items() if not k.startswith(("BRPC_", "PYTHONPATH"))}
    try:
        r = subprocess.run([sys.executable, "-W", "ignore", "-m", "tools.recall_several.test_v531", *tests.split()], cwd=root, capture_output=True, text=True, timeout=1500,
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
