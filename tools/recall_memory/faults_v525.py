"""Injected faults of v5.25: every check of test_v525.py has to fail for at least one of them.  Run from the repository root:

    python -m tools.recall_memory.faults_v525 [NUMBER | FROM-TO ...]

A fault is an edit in a temporary copy of tools/recall_memory and the launcher (everything else is linked); the checks named with it run there with BRPC_V525_QUICK=1 and have to say FAIL.  CRASH marks a
fault that the code's own stop reports.  The unchanged copy runs first and has to pass.  With BRPC_V525_SMOKE (test_v525's module text) t_smoke is tried too, on copies of that folder with one number of a
record changed.  The repository's files are only read."""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
P, LA, SP = "tools/recall_memory", "figs/recall/logs/s25_v525_run.sh", "docs/notes/v525_spec.md"
ST, KE, LW, ME, PA, SC, RE, RU = (f"{P}/{f}.py" for f in ("streams", "kernel", "laws", "memory", "paper", "scores", "report", "run_v525"))
TE, CRASH = f"{P}/test_v525.py", "crash"                       # TE: for a rule that a check itself holds
UNIQUE = (ME, 'if copies and any(', 'if False and any(')

FAULTS = [
    # streams, rows and scales
    ("stream seeds 1090-1092 are no longer refused by name", "t_guards", (ST, 'if int(u.seed) in NEVER["seeds"] or int(u.split) in NEVER["splits"]:', 'if int(u.split) in NEVER["splits"]:')),
    ("split 529 is left out of the reserved ones", "t_guards", (ST, "splits=range(500, 530)", "splits=range(500, 529)")),
    ("a development run may build a scored stream", "t_guards", (ST, 'are never used")\n    kind = STUDY if study else DEVELOPMENT', 'are never used")\n    kind = STUDY if study or u.seed < 1083 else DEVELOPMENT')),
    ("any split goes with any stream seed", "t_guards", (ST, 'not 0 <= u.split - kind["first"] - SPLITS * (u.seed - kind["seeds"][0]) < SPLITS', 'not 0 <= u.split - kind["first"] < 3 * SPLITS')),
    ("another row is taken for the copy", "t_rows", (ST, "COPIES = (46, 179) ", "COPIES = (46, 178) "), CRASH),
    ("the copy is never dropped", "t_rows", (ST, "return rows[[twin.get(int(r)) not in near for r in rows]] if len(rows) else rows", "return rows"), UNIQUE),
    ("the two rows are always dropped", "t_rows", (ST, "twin.get(int(r)) not in near for r in rows", "int(r) not in twin for r in rows")),
    ("a row may be used twice in a stream", "t_rows", (ST, "if len(set(flat.tolist())) != len(flat):", "if False:")),
    ("the way back to raw NetRevenue forgets the -1", "t_scale", (ST, "np.expm1(np.abs(z))", "np.exp(np.abs(z))")),
    ("the standardised scale in single precision", "t_scale", (ST, "return e.ys.transform(e._ylog(y).reshape(-1, 1)).ravel().reshape(y.shape)", "return e.ys.transform(e._ylog(y).reshape(-1, 1)).ravel().astype(np.float32).reshape(y.shape)")),
    # the law of the discrepancy
    ("another length scale", "t_spec", (KE, "MODE0 = Kernel(0.96, 0.0144)", "MODE0 = Kernel(0.98, 0.0144)")),
    ("the likelihood without its determinant", "t_kernel", (KE, " + float(np.log(np.diag(f[0])).sum()) / n", "")),
    ("the gradient of rho without rho", "t_kernel", (KE, "rho * float(np.trace(W))]", "float(np.trace(W))]")),
    ("a fit that ends on the edge does not say so", "t_kernel", (KE, "< 1e-6])", "< -1])")),
    ("the constants fitted without theta in the kernel", "t_kernel", (KE, "return fit(x, y - f, th, MODE0_STARTS)", "return fit(x, y - f, None, SEGMENT_STARTS)")),
    ("the kernel without its factor 1/2", "t_forecast", (KE, "np.exp(-0.5 * squares(A, B) / k.l ** 2)", "np.exp(-squares(A, B) / k.l ** 2)")),
    # the theta laws
    ("other random numbers than v5.22's", "t_laws t_pilot", (LW, "s.unit.split, 0)", "s.unit.split, 1)")),
    ("the filter borrows without the veto", "t_laws", (LW, "used = (S8.veto_choice if how == \"particles\" else A16.borrows)(s.n, fired, ev, s.seg.tolist())", "used = fired")),
    ("LOCAL takes the borrowing run", "t_laws", (LW, 'local = [Law(*r["out"]["A"]["laws"][0], s.x, table) for r in rows]', 'local = [Law(*r["out"]["A"]["laws"][-1], s.x, table) for r in rows]')),
    ("the law of the batch after", "t_future", (LW, 'local = [Law(*r["out"]["A"]["laws"][0], s.x, table) for r in rows]', 'local = [Law(*r["out"]["A"]["laws"][0], s.x, table) for r in rows[1:] + rows[-1:]]')),
    ("the grid's law is not its posterior", "t_grid", (LW, "return dict(out, laws=[(self.g.x, np.exp(a - a.max())", "return dict(out, laws=[(self.g.x + 0.2, np.exp(a - a.max())")),
    ("W is another forecast with the grid's laws", "t_grid", (ME, "values[a].append(done[key])", 'values[a].append(done[key] + (0.05 if a == "W" and len(law.w) == 1201 else 0.0))')),
    ("the check against the grid leaves W out", "t_grid", (TE, "return [a for a in REAL if not abs(grid", "return [a for a in M.MAIN if not abs(grid")),
    ("the check against the grid divides by the grid's RMSE", "t_grid", (TE, "abs(grid[a] / particles[a] - 1) <= 0.01", "abs(particles[a] / grid[a] - 1) <= 0.01")),
    # the forecast
    ("one degree of freedom too few", "t_forecast", (ME, "K.SCALE + 0.5 * (r ** 2).sum(0), 2 * K.SHAPE + len(D)", "K.SCALE + 0.5 * (r ** 2).sum(0), K.SHAPE + len(D)")),
    ("the squares of the residuals count twice", "t_forecast", (ME, "K.SCALE + 0.5 * (r ** 2).sum(0)", "K.SCALE + (r ** 2).sum(0)")),
    ("the variance without the noise of the new row", "t_forecast", (ME, "u, b, nu = 1 + k.rho - (half", "u, b, nu = 1 - (half")),
    ("another nugget between the rows of D", "t_forecast", (ME, "K.c(law.x[D], law.x[D], k) + k.rho * np.eye(len(D))", "K.c(law.x[D], law.x[D], k) + 0.1 * np.eye(len(D))")),
    ("the residuals of the mean curve in place of each particle's", "t_forecast", (ME, "(y[D] - law.at(D)).T", "(y[D] - law.at(D) * 0 - law.w @ law.at(D)).T")),
    ("the point forecast without the weights", "t_forecast", (ME, "np.vstack([law.w @ mu, ends(", "np.vstack([mu.mean(0), ends(")),
    ("a 95 % interval", "t_spec t_forecast", (ME, "THIN, STEPS, TAILS = 128, 40, (0.05, 0.95)", "THIN, STEPS, TAILS = 128, 40, (0.025, 0.975)")),
    ("too few particles for an interval", "t_thin", (ME, "THIN, STEPS, TAILS = 128,", "THIN, STEPS, TAILS = 6,")),
    ("the draw goes through the particles in the order of their numbers", "t_thin", (ME, 'order = np.argsort(law.theta, kind="stable")', "order = np.arange(len(w))")),
    # the memory, the check, the arms
    ("of equal candidates the latest", "t_arms", (ME, "key=lambda g: (total[g], -g)", "key=lambda g: (total[g], g)")),
    ("the check without its floor", "t_arms", (ME, "s_hist < max(FLOOR2, s_sim)", "s_hist < s_sim")),
    ("the check with the borrowing law", "t_arms", (ME, "ok, s_hist, s_sim = check(local, y, H, now)", "ok, s_hist, s_sim = check(borrow, y, H, now)")),
    ("the check reads the batch to forecast", "t_future", (ME, "ok, s_hist, s_sim = check(local, y, H, now)", "ok, s_hist, s_sim = check(local, y, H, np.concatenate([now, new]))")),
    ("the label is the true level", "t_blind", (ME, "by_check.close(top, ok)", "by_check.of.append(level[g])")),
    ("a refused segment gets the candidate's label", "t_arms", (ME, "self.of[top] if accepted and top is not None", "self.of[top] if top is not None")),
    ("only the candidate's own rows, not its label's", "t_arms", (ME, "for r, label in zip(closed, self.of) if label == self.of[top]", "for q, r in enumerate(closed) if q == top")),
    ("arm 3 has the borrowing law", "t_identities t_arms", (ME, '"3": (local, H if ok', '"3": (borrow, H if ok')),
    ("arm 4 follows the veto", "t_identities t_arms", (ME, '"4": (borrow, H if ok else NONE, True)', '"4": (borrow, H_veto, True)')),
    ("of two nearest wrong levels the higher", "t_arms", (ME, "(abs(v - level[g]), v))", "(abs(v - level[g]), -v))")),
    ("the first segment's kernel from its second batch", "t_identities", (ME, "if last and g == 0:", "if t == 1:")),
    ("arm 2 gets arm 1's numbers", "t_arms", (ME, "key = id(law), np", "key = 0, np")),
    ("the copy of a row to forecast may be borrowed", "t_rows", (ME, "H = keep(pool, now, new)", "H = keep(pool, now)"), UNIQUE),
    ("... and the code stops there itself", "t_rows", (ME, "H = keep(pool, now, new)", "H = keep(pool, now)"), CRASH),
    ("the copies stay in the memory by default", "t_rows", (ME, "drop: bool = True", "drop: bool = False")),
    ("no stop at a borrowed copy", "t_rows", UNIQUE),
    ("raw forecasts through another transform", "t_identities", (ME, "raw={a: to_raw(v) for a, v in values.items()}", "raw={a: to_raw(v + 1e-9) for a, v in values.items()}")),
    # the paper's methods
    ("noise 0.10 is not set", "t_paper", (PA, 'm["sigma_eps_s"] = float(NOISE[noise])', 'm["sigma_eps_s"] = 0.05')),
    ("nearly the same theta passes for the same", "t_paper", (PA, "if not np.array_equal(old, theta):", "if np.abs(old - theta).max() > 1e-6:")),
    ("another configuration of the saved file", "t_paper", (PA, '(c["prior"], c["restart"], c["sigma_eps_s"]) == ("ours", "oracle", NOISE[noise])', 'c["sigma_eps_s"] == NOISE[noise]'), (PA, "if len(got) != 1:", "if not got:")),
    ("the saved stream is not compared", "t_paper", (PA, 'if record["digest"] != C.digest(s.st) or record["method"] != method:', 'if record["method"] != method:')),
    ("the runner's responses are not compared", "t_paper", (PA, 'if not np.array_equal(np.asarray(r["y_true_hist"], float), s.raw[rows]) or len(theta)', "if len(theta)")),
    ("wider intervals", "t_spec", (PA, "WIDTH = 1.645 ", "WIDTH = 1.96 ")),
    ("a width that knows the whole stream", "t_future_paper", (PA, "/ float(R.gt.y_scaler.scale_[0])", "/ float(R.gt.y_scaler.scale_[0]) * np.std(r[\"y_true_hist\"]) / np.std(r[\"y_true_hist\"][:20])")),
    ("the paper's deviations without the scale of its response scaler", "t_paper", (PA, "/ float(R.gt.y_scaler.scale_[0])", "/ 1.0")),
    ("the pre-flight takes a missing record", "t_preflight", (PA, "if not same_as_saved(s, method, noise, r[\"theta\"], folder):", "if same_as_saved(s, method, noise, r[\"theta\"], folder) is None:")),
    ("the pre-flight runs one noise for both", "t_preflight", (PA, '        method, noise = c.split(" ")\n', '        method, noise = c.split(" ")[0], "0.05"\n')),
    ("the pre-flight reports a score", "t_preflight", (PA, 'out[c] = dict(batches=len(r["theta"]),', 'out[c] = dict(score=r["runner"]["y_rmse"], batches=len(r["theta"]),')),
    # a stop in a sensitivity arm; the next boundary
    ("a stop in the fit of 1k and 3k stops the stream", "t_failed", (ME, "except (Exception, SystemExit) as e:", "except ValueError as e:")),
    ("a stop in the check of arms 3 and 4 is passed over", "t_failed", (ME, "ok, s_hist, s_sim = check(local, y, H, now)", 'ok, s_hist, s_sim = sensitive(("3k",), "x", lambda: check(local, y, H, now), (False, math.nan, math.nan))')),
    ("a forecast of arm 1 that is no number is passed over", "t_failed", (ME, "            if a not in OWN_KERNEL:\n                fail(", "            if a not in OWN_KERNEL and a != \"1\":\n                fail(")),
    ("a failed arm keeps the forecasts before the stop", "t_failed", (ME, "        values[a] = np.full_like(values[a], np.nan)", "        pass")),
    ("a failed stream stays in the kernel's comparison", "t_scores", (SC, "whole = [q for q in qs if not q.failed]", "whole = list(qs)")),
    ("the kernel's comparison keeps the first batch after the first segment", "t_scores", (SC, "(q.segment > 1) | ((q.segment == 1) & (q.n >= 2)) if how", "(q.segment > 0) if how")),
    ("... and says that it does not know of the end", "t_report", (RE, "leave out, for all four arms, the forecasts of the first segment and of the first batch after it", "leave out, for all four arms, the forecasts of the first segment")),
    ("the kernel's comparison shows measure a under the names of b and c", "t_report", (RE, "v, show = t.late[k], ", 'v, show = t.late["a"], ')),
    ("the kernel's comparison in measure a alone", "t_report", (RE, "    for k, words in X.MEASURES.items():\n        v, show = t.late", '    for k, words in list(X.MEASURES.items())[:1]:\n        v, show = t.late')),
    ("the report hides the failures", "t_report", (RE, 'f"Arms 1k and 3k failed on {len(units)} of', 'f"Arms 1k and 3k failed on 0 of')),
    ("the failures do not reach the report", "t_stored", (RU, 'failed=ours["failed"],', "failed={},")),
    ("arm 1 drops its rows when it knows that the segment ends", "t_boundary", (ME, '"1": (local, NONE, True), "2"', '"1": (local, NONE, not last), "2"')),
    ("arm 4 goes back to the local law when it knows that the segment ends", "t_boundary", (ME, '"4": (borrow, H if ok', '"4": (local if last else borrow, H if ok')),
    ("arm 3 borrows nothing when it knows that the segment ends", "t_boundary", (ME, '"3": (local, H if ok else NONE, True)', '"3": (local, H if ok and not last else NONE, True)')),
    ("a bad number of 3k is recorded for 1k", "t_failed", (ME, '            failed[a] = "a forecast is not finite', '            failed[a if a != "3k" else "1k"] = "a forecast is not finite')),
    # the scores and readings
    ("the copies are scored", "t_scores", (SC, '{"main": COPIES,', '{"main": (),')),
    ("the first batch counts as predicted", "t_scores", (SC, "first, on = q.n == 1, q.n >= 2", "first, on = q.n == 1, q.n >= 1")),
    ("measure b pools the batches", "t_scores", (SC, "np.sqrt(np.bincount(at, s) / np.bincount(at)).mean()", "np.sqrt((np.bincount(at, s) / np.bincount(at)).mean())")),
    ("one Best for all columns", "t_scores", (SC, "{s: best(v[how][k][s]) for s in STRATA}", '{s: best(v[how][k]["ALL"]) for s in STRATA}')),
    ("the ratio of the means", "t_scores t_readings", (SC, "return dict(mean=float(r.mean()), low=float(r.min()), high=float(r.max()), below", "return dict(mean=float(np.mean(a) / np.mean(b)), low=float(r.min()), high=float(r.max()), below")),
    ("the share of the first two batches", "t_scores", (SC, "[q.n == 1].sum() / x.sum()", "[q.n <= 2].sum() / x.sum()")),
    ("W's share of all batches, also those where it is not offered", "t_scores", (SC, 'out["all"]["wrong"] / out["all"]["wrong_offered"] if', 'out["all"]["wrong"] / out["all"]["batches"] if')),
    ("reading 2 on all batches from the second on", "t_readings", (SC, '("2", "4", "Best", "REV"', '("2", "4", "Best", "PRED"')),
    ("reading 3 against Best", "t_readings", (SC, '("3", "4", "1", "REV"', '("3", "4", "Best", "REV"')),
    ("a reading holds if it does on one stream type", "t_readings", (SC, 'met = {k: all(c["met"]', 'met = {k: any(c["met"]')),
    ("a limit itself does not count", "t_readings", (SC, "and value <= high)", "and value < high)")),
    ("a missed reading 3 ends nothing", "t_readings", (SC, 'ENDS, REPAIR = ("1", "2", "3")', 'ENDS, REPAIR = ("1", "2")')),
    ("a number that is none passes", "t_readings", (SC, "if not math.isfinite(value):", "if False:")),
    ("a wider limit", "t_spec", (SC, 'best={"R4": 0.85,', 'best={"R4": 0.86,')),
    # the report
    ("the whole stream's column shows the primary result", "t_report", (RE, '(("Best", "PRED", "a"), ("Best", "ALL", "a"), ("Best", "ALL", "b")', '(("Best", "PRED", "a"), ("Best", "PRED", "a"), ("Best", "ALL", "b")')),
    ("one missed reading does not end the direction", "t_report", (RE, 'if v["ended"]:', 'if len(v["ended"]) > 1:')),
    ("the four numbers with theta's at revisits", "t_report", (RE, 'z=("2", "1", "PRED")', 'z=("2", "1", "REV")')),
    ("the memory is credited though arm 4 is worse than arm 1", "t_report", (RE, 'if r["m"] < 1 else', "if True else")),
    ("the memory's step is the whole advantage over Best", "t_report", (RE, 'm=("4", "1", "PRED")', 'm=("4", "Best", "PRED")')),
    ("arm 3's step at revisits is arm 4's", "t_report", (RE, 'd_rev=("3", "1", "REV")', 'd_rev=("4", "1", "REV")')),
    ("a claim the amendment forbids", "t_report", (RE, "is not predicted by any method here: its forecast", "is unpredictable: its forecast")),
    ("rounded readings", "t_report", (RE, "f\"{c['value']:.4f}\"", "f\"{c['value']:.2f}\"")),
    ("a development run looks like the study", "t_report", (RE, "    if development:", "    if False:")),
    ("1k and 3k look as uninformed as the others", "t_report", (RE, "they know that the first segment has ended, which no other", "they know no more than others, which no other")),
    ("arm 1 is not compared with the six configurations", "t_report", (RE, 'for a in ("4", "1") for c in P.CONFIGURATIONS]', 'for a in ("4",) for c in P.CONFIGURATIONS]')),
    ("that comparison is not marked as no part of a reading", "t_report", (RE, "NOT PART OF ANY READING: ", "")),
    # the runner and the launcher
    ("arm 4 is stored with O's numbers", "t_stored", (RU, "forecasts={k: written(a.raw[k], a.values[k]) for k in M.ARMS}", 'forecasts={k: written(a.raw[v], a.values[v]) for k in M.ARMS for v in ["O" if k == "4" else k]}')),
    ("arm 4 is read with V's numbers", "t_stored", (RU, "raw={k: v[0] for k, v in both.items()}", 'raw={k: both["V" if k == "4" else k][0] for k in both}')),
    ("a job runs without a look at its launch", "t_command", (RU, "        check_launch(a.out, a.study)\n        rec = job(", "        rec = job(")),
    ("a manifest is made without a look at its launch", "t_command", (RU, "        check_launch(a.out, a.study)\n        precheck()", "        precheck()")),
    ("the study imports v5.22's own comparison", "t_code", (LW, "from tools.recall_compare import particles as PF", "from tools.recall_compare import ours, particles as PF")),
    ("the pre-flight after our arms", "t_runner", (RU, '("preflight", "ours", "paper", "report")', '("ours", "preflight", "paper", "report")')),
    ("the launcher leaves the pre-flight out", "t_launcher", (LA, "for part in preflight ours paper report", "for part in ours paper report")),
    ("the launcher need not be committed", "t_code", (RU, "for p in R.MODULES), LAUNCHER, SPEC, *core.DATA)", "for p in R.MODULES), SPEC, *core.DATA)")),
    ("the filter's modules are not in the manifest", "t_code", (RU, "CODE = (*OWN, *FILTER, ", "CODE = (*OWN, ")),
    ("the study writes anywhere", "t_code", (RU, "if os.path.realpath(out) != os.path.realpath(ROOT / DIR):", "if False:")),
    ("a job with modules that are not in the manifest", "t_runner", (RU, "    if more:", "    if False:")),
    ("a part starts before the one before it is whole", "t_runner", (RU, "    if miss:", "    if False:")),
    ("records of another stream are taken", "t_runner", (RU, 'bad = [k for k, v in want.items() if r.get(k) != v]', "bad = []")),
    ("the measures are not compared with the runner's", "t_runner", (RU, "    as_runner(q, runs)\n    return q", "    return q")),
    ("a folder of another launch is taken", "t_runner", (RU, '    if diff:\n        fail(f"{f} is the manifest', '    if False:\n        fail(f"{f} is the manifest')),
    ("a new manifest beside results that have none", "t_runner", (RU, 'if left and "manifest.json" not in left:', "if False:")),
    ("the limits are not in the manifest", "t_runner", (RU, "limits=X.LIMITS, ", "")),
    ("missing comparisons with the saved runs do not stop the report", "t_runner", (RU, 'if not m["development"] and same !=', "if False and same !=")),
    ("the launcher goes on after a failed job", "t_launcher", (LA, "[ $missing -eq 0 ] ||", "true ||")),
    ("four workers by default", "t_launcher", (LA, "WORKERS=${BRPC_V525_WORKERS:-2}", "WORKERS=${BRPC_V525_WORKERS:-4}")),
    ("any number of workers", "t_launcher", (LA, 'case "$WORKERS" in 1|2) ;; *) stop', "case \"$WORKERS\" in [1-9]*) ;; *) stop")),
    ("a report without its text counts as done", "t_launcher", (LA, '{ [ "$1" != report ] || [ -s "$O/tables.md" ]; }', "true")),
    ("the study's jobs run as development", "t_launcher", (LA, "then KIND=--study;", 'then KIND="";')),
]


def copy(to: Path) -> None:
    """A copy with the files of this version as files of its own and links to everything else."""
    (to / P).mkdir(parents=True)
    for f in [*(ROOT / P).glob("*.py"), ROOT / P / "pilot.json"]:
        shutil.copy(f, to / P / f.name)
    for f in (LA, SP):
        (to / f).parent.mkdir(parents=True)
        shutil.copy(ROOT / f, to / f)
    rest = [*(p for p in (ROOT / "tools").iterdir() if p.name not in ("recall_memory", "__pycache__")), *(p for p in (ROOT / "figs/recall").iterdir() if p.name != "logs"),
            *(ROOT / f for f in ("calib", "physical_data.csv", "factory_aggregated.npz", "nn_std.bundle.joblib"))]
    for p in rest:
        (to / p.relative_to(ROOT)).symlink_to(p)


def look(root: Path, edits) -> list:
    """The edits whose text is not there exactly once, or whose file is not the copy's own."""
    return [f"{f}: {(root / f).read_text(encoding='utf-8').count(old)} times: {old[:90]!r}" for f, old, new in edits
            if old == new or (root / f).read_text(encoding="utf-8").count(old) != 1 or not (root / f).resolve().is_relative_to(root)]


def check(root: Path, tests: str, **more) -> tuple:
    """(kind: passed, failed, crashed or hangs; the words) of the checks on a copy, which comes first on the path."""
    env = {k: v for k, v in os.environ.items() if not k.startswith(("BRPC_", "PYTHONPATH"))}
    try:
        r = subprocess.run([sys.executable, "-W", "ignore", "-m", "tools.recall_memory.test_v525", *tests.split()], cwd=root, capture_output=True, text=True, timeout=1200 + 300 * len(tests.split()),
                           env=dict(env, OMP_NUM_THREADS="1", VECLIB_MAXIMUM_THREADS="1", PYTHONDONTWRITEBYTECODE="1", PYTHONPATH=str(ROOT), BRPC_V525_QUICK="1", **more))
    except subprocess.TimeoutExpired:
        return "hangs", ""
    said = [v[6:] for v in r.stdout.splitlines() if v.startswith("FAIL")] + [v[6:] for v in r.stderr.splitlines() if v.startswith("FAIL")]
    if r.returncode == 0:
        return "passed", ""
    return ("failed", said[0]) if said else ("crashed", (r.stderr.strip().splitlines() or ["no words"])[-1])


def smoke(home: Path, folder: Path) -> list:
    """t_smoke on the folder of a development launch as it is, and on copies with one number changed: the changes that it does not notice."""
    def run(change) -> tuple:
        d = home / "smoke"
        shutil.copytree(folder, d)
        change(d)
        out = check(home / "clean", "t_smoke", BRPC_V525_SMOKE=str(d))
        shutil.rmtree(d)
        return out

    def number(name, at, by):
        def change(d):
            (f,) = list(d.glob(f"{name}.json"))[:1]
            r = json.loads(f.read_text())
            v = r
            for k in at[:-1]:
                v = v[k]
            v[at[-1]] = v[at[-1]] * by
            f.write_text(json.dumps(r))
        return change
    todo = [("a theta of the paper's method", number("C-E_R20_s1083_k430", ("runs", "C-E 0.05", "theta", 30), 1 + 1e-15 * 8)), ("a forecast of the paper's method", number("RRA_R4_s1083_k430", ("runs", "RRA 0.10", "point", 500), 1.0001)),
            ("a forecast of arm 1", number("ours_R4_s1083_k430", ("forecasts", "1", "point", 600), 1.001)),
            ("the largest forecast of arm 4", number("ours_R4_s1083_k430", ("forecasts", "4", "point", 988), 1.5)), ("a result in the log", lambda d: (d / "s25_v525_run.log").write_text("RMSE 1\n"))]
    kind, words = run(lambda d: None)
    print(f"t_smoke on the folder as it is: {kind} {words}", flush=True)
    bad = ["the folder as it is"] * (kind != "passed")
    for what, change in todo:
        kind, words = run(change)
        print(f"{'caught' if kind == 'failed' else 'NOT CAUGHT':10s} smoke: {what}  [{kind}] {words[:170]}", flush=True)
        bad += [what] * (kind != "failed")
    return bad


def main(argv=None) -> int:
    pick, t0, bad = set(), time.perf_counter(), []
    for v in sys.argv[1:] if argv is None else argv:
        a, b = (v.split("-") * 2)[:2]
        pick |= set(range(int(a), int(b) + 1))
    todo = [(k, *f) for k, f in enumerate(FAULTS, 1) if not pick or k in pick]
    if pick - set(range(1, len(FAULTS) + 1)):
        raise SystemExit(f"the faults have the numbers 1 to {len(FAULTS)}")
    with tempfile.TemporaryDirectory() as td:
        home = Path(td).resolve()
        copy(home / "clean")
        wrong = [f"fault {k} ({what}): {v}" for k, what, _, *edits in todo for v in look(home / "clean", [e for e in edits if e != CRASH])]
        if wrong:
            raise SystemExit("\n".join(wrong))
        print(f"{len(todo)} faults: every text occurs exactly once in its file", flush=True)
        every = sorted({t for _, _, tests, *_ in todo for t in tests.split()})
        kind, words = check(home / "clean", " ".join(every))
        print(f"the unchanged copy, {' '.join(every)}: {kind} {words} ({time.perf_counter() - t0:.0f} s)", flush=True)
        if kind != "passed":
            return 1
        for k, what, tests, *edits in todo:
            root, stops = home / f"f{k}", edits[-1] == CRASH
            copy(root)
            for f, old, new in (e for e in edits if e != CRASH):
                (root / f).write_text((root / f).read_text(encoding="utf-8").replace(old, new), encoding="utf-8")
            got = [check(root, t) for t in tests.split()]    # every check that is named has to notice it
            caught = all(kind == "failed" or (stops and kind == "crashed") for kind, _ in got)
            bad += [k] * (not caught)
            print(f"{'caught' if caught else 'NOT CAUGHT':10s} {k:3d} {what}  [{', '.join(f'{t}: {kind}' for t, (kind, _) in zip(tests.split(), got))}] {got[0][1][:170]}", flush=True)
            shutil.rmtree(root)
        if os.environ.get("BRPC_V525_SMOKE"):
            bad += smoke(home, Path(os.environ["BRPC_V525_SMOKE"]))
    print(f"{len(todo) - len([b for b in bad if isinstance(b, int)])} of {len(todo)} faults caught ({time.perf_counter() - t0:.0f} s)" + f"; NOT caught: {bad}" * bool(bad))
    return int(bool(bad))


if __name__ == "__main__":
    sys.exit(main())
