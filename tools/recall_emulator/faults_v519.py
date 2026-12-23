"""Faults injected on purpose into v5.19, stage 1: every one of them must make a check of test_v519.py fail.  Run from the repository root:

    python -m tools.recall_emulator.faults_v519 [number ...]

A fault is one or more edits of a temporary copy of the package, the launcher, the specification and factory_aggregated.npz; nothing in the repository is
touched (calib/, which the checks compare with, is read from it).  The named checks then run on the copy, one process at a time, and one of them has
to fail with its own words, not by a crash (a crash is shown as one and counts as not caught unless the fault says so).  Before the faults the unchanged
copy has to pass every check that is named.  Development seeds and artificial responses only, as in the checks."""
from __future__ import annotations

import os
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SPEC, LAUNCHER, NPZ = "docs/notes/v519_spec.md", "figs/recall/logs/s19_v519_select.sh", "factory_aggregated.npz"
P = "tools/recall_emulator/"
DA, LE, CH, VA, FR, RE, RU, NO = (f"{P}{f}.py" for f in ("data", "learners", "choice", "variance", "frozen", "report", "run_v519", "noise_v519"))
CRASH = "stops by itself"                                # the code notices the fault before a check does

# (what, checks, edits (file, old, new) ..[, CRASH])
FAULTS = [
    # ---- rows and scale
    ("another random split", "t_rows", (DA, "SPLIT_STATE = 2000, 1600, 0.2, 0", "SPLIT_STATE = 2000, 1600, 0.2, 1")),
    ("the held-out rows as training rows", "t_rows", (DA, "shuffle=True)[int(held)]", "shuffle=True)[int(not held)]")),
    ("the box without its ends", "t_rows", (DA, "np.all((X >= BOX_LO) & (X <= BOX_HI), axis=1)", "np.all((X > BOX_LO) & (X < BOX_HI), axis=1)")),
    ("responses of zero count in the median", "t_rows", (DA, "np.median(np.abs(y[y != 0]))", "np.median(np.abs(y))")),
    ("the sample sd in the scale", "t_rows", (DA, "float(z.std()))", "float(z.std(ddof=1)))")),
    ("back to dollars without the sign", "t_rows", (DA, "return np.sign(z) * self.c", "return self.c")),
    ("from scale to scale without a change", "t_rows", (DA, "if other == self else other.of(self.dollars(u))", "")),
    ("a development run reads the simulator's responses, then replaces them", "t_rows",
     (DA, '        y = z["y"].astype(float).reshape(-1) if artificial_seed is None else', '        y = z["y"].astype(float).reshape(-1)\n'
                                                                                    '        y = y if artificial_seed is None else')),
    ("a development run uses the simulator's responses", "t_rows", (DA, " if artificial_seed is None else artificial(X, theta, artificial_seed)", "")),
    # ---- folds
    ("equal input vectors can end in two folds", "t_folds", (DA, "rows = np.flatnonzero(group == group[i])", "rows = np.array([i])")),
    ("folds drawn without balance", "t_folds", (DA, "        fold[rows] = at\n", "        at = int(rng.integers(k))\n        fold[rows] = at\n")),
    ("folds balanced by theta, not by the box", "t_folds", (DA, "of = [2 * level + box, level, box.astype(int),", "of = [2 * level, level, 0 * level,")),
    ("folds balanced by the box, not by theta", "t_folds", (DA, "of = [2 * level + box, level, box.astype(int),", "of = [box + 0, 0 * level, "
                                                                                                                "box.astype(int),")),
    ("equal folds: always the first one", "t_folds", (DA, "tie = rng.random(k)", "tie = np.arange(k)")),
    ("every seed has the same outer folds", "t_folds", (RU, "[FOLD_TAG, seed, 0]", "[FOLD_TAG, 0, 0]")),
    ("every seed has the same inner folds", "t_folds", (RU, "[FOLD_TAG, seed, 1 + k, r]", "[FOLD_TAG, 0, 1 + k, r]")),
    ("every outer fold has the same inner generator", "t_folds", (RU, "[FOLD_TAG, seed, 1 + k, r]", "[FOLD_TAG, seed, 1, r]")),
    ("the repeated cross-validations have the same folds", "t_folds", (RU, "[FOLD_TAG, seed, 1 + k, r]", "[FOLD_TAG, seed, 1 + k, 0]")),
    # ---- inputs, blend, networks
    ("both load ratios with M1", "t_inputs", (LE, "10.0 * X[:, 0] / (X[:, 3] * t)", "10.0 * X[:, 0] / (X[:, 2] * t)")),
    ("a blend without the smooth ends", "t_inputs", (LE, "return 3.0 * u ** 2 - 2.0 * u ** 3", "return u")),
    ("the blend's two shares exchanged", "t_evaluate", (LE, "p[4] = (1.0 - g) * p[2] + g * p[3]", "p[4] = g * p[2] + (1.0 - g) * p[3]")),
    ("networks of different folds share their seeds", "t_inputs", (LE, "[FIT_TAG, *(int(v) for v in key), int(member)]", "[FIT_TAG, int(key[0]), int(member)]")),
    ("the five networks are one", "t_network", (LE, "seed_of(key, m), b[", "seed_of(key, 1), b[")),
    ("the median of the five networks", "t_network", (LE, "out[2] = np.mean(", "out[2] = np.median(")),
    ("the stopping rows are trained on", "t_network", (LE, "    ten = lambda v: torch", "    a = np.arange(len(u))\n    ten = lambda v: torch")),
    ("training stops by the training error", "t_network", (LE, "v = mse(net(xv).squeeze(-1), yv).item()", "v = mse(net(x).squeeze(-1), y).item()")),
    ("the last weights instead of the best epoch's", "t_network", (LE, "p.detach().numpy().copy()", "p.detach().numpy()")),
    ("a patience of 29 epochs", "t_network", (LE, "= 0.10, 128, 1e-3, 1e-6, 30, 1e-6", "= 0.10, 128, 1e-3, 1e-6, 29, 1e-6")),
    ("AdamW's own default weight decay", "t_network", (LE, "lr=LR, weight_decay=DECAY)", "lr=LR)")),
    ("the last batch of an epoch is dropped", "t_network", (LE, "for i in epoch_order(torch, len(a)).split(BATCH):",
                                                           "for i in epoch_order(torch, len(a))[:len(a) // BATCH * BATCH].split(BATCH):")),
    ("no activation after the first layer", "t_network", (LE, "            if k < len(layers) - 1:", "            if 0 < k < len(layers) - 1:")),
    # ---- the Gaussian process
    ("another kernel in the predictions", "t_process", (LE, "f = np.multiply(r, 1.0 / 3.0, out=two[:n])", "f = np.multiply(r, 0.0, out=two[:n])")),
    ("a wrong gradient by the length scales", "t_process", (LE, "(5.0 / 3.0) * (1.0 + r)", "(1.0 + r)")),
    ("a noise variance of at least 1e-3", "t_process", (LE, "(1e-5, 1e5), 1e-10, 1e-3", "(1e-3, 1e5), 1e-10, 1e-3")),
    ("a parameter at its bound is not named", "t_process", (LE, "< 1e-6}", "< 0}")),
    ("a solution that is none goes on", "t_process", (LE, "    if not residual <= RESIDUAL:", "    if False:")),
    ("rounding alone stops the process", "t_process", (LE, "(1e-5, 1e5), 1e-10, 1e-3", "(1e-5, 1e5), 1e-10, 1e-5"), CRASH),
    ("chunks of queries overwrite each other", "t_process", (LE, "out[s:s + chunk] = C * (f @ self.a)", "out[:n] = C * (f @ self.a)")),
    # ---- predictions of new rows
    ("weight 4 outside the box, 1 inside", "t_evaluate", (LE, "np.where(in_box(rows.X), IN_BOX_WEIGHT, 1.0)", "np.where(in_box(rows.X), 1.0, IN_BOX_WEIGHT)")),
    ("curves on the fit's own scale", "t_evaluate", (LE, "return {c: f.scale.to(to, v).reshape(n, T)", "return {c: v.reshape(n, T)")),
    ("predictions on the fit's own scale", "t_evaluate", (LE, "pred = np.array([f.scale.to(common, p[c])", "pred = np.array([p[c]")),
    ("the last rows are left out of the squared errors", "t_evaluate", (LE, "for s in range(0, len(y), chunk):", "for s in range(0, len(y) - chunk, chunk):")),
    ("absolute instead of squared errors", "t_evaluate", (LE, "w[e, None] * (y[e, None] - v) ** 2", "w[e, None] * np.abs(y[e, None] - v)")),
    ("a prediction that is no number goes on", "t_evaluate", (LE, "    if not (np.isfinite(pred).all() and np.isfinite(sse).all()):", "    if False:")),
    # ---- measure and choice
    ("the last of equal minima", "t_measure", (CH, "return np.argmin(sse, axis=-1) -", "return sse.shape[-1] - 1 - np.argmin(sse[..., ::-1], axis=-1) -")),
    ("d without the sign of the level", "t_measure", (CH, "- (LEVELS - LEVELS[0]) * STEPS", "- 0 * LEVELS")),
    ("30 min in the measure of the choice", "t_measure", (CH, "UPPER, LOWER = (15, 29)", "UPPER, LOWER = (15, 30)")),
    ("roots averaged over the seeds instead of pooled squares", "t_choice",
     (CH, 'mse=sum(s["squares"] for s in sets) / sum(s["rows"] for s in sets)[None])', 'mse=np.mean([s["squares"] / s["rows"][None] for s in sets], axis=0))')),
    ("a limit on the squares instead of the roots", "t_choice", (CH, "int(new) * limit[1] ** 2 <= int(old) * limit[0] ** 2",
                                                                "int(new) * limit[1] <= int(old) * limit[0]")),
    ("the safeguard on d over 1-14 is forgotten in the choice", "t_measure t_choice", (CH, 'for r in rows if all(s["ok"] for s in r["safeguards"])]',
                                                                                      'for r in rows if all(s["ok"] for s in r["safeguards"][:-1])]')),
    ("no safeguards in the choice", "t_measure t_choice", (CH, 'for r in rows if all(s["ok"] for s in r["safeguards"])]', "for r in rows]")),
    ("ties: the higher number", "t_choice", (CH, 'key=lambda c: (int(p["upper"][c - 1]), c)', 'key=lambda c: (int(p["upper"][c - 1]), -c)')),
    ("the outer check without the safeguards", "t_choice", (CH, "ok=int(b) > 0 and within(a, b, GAIN)), *safeguards(p, 0, 1)]", "ok=within(a, b, GAIN))]")),
    ("the outer check with a gain of 5 %", "t_choice", (CH, "ok=int(b) > 0 and within(a, b, GAIN))", "ok=within(a, b, (95, 100)))")),
    ("the outer check the other way round", "t_choice", (CH, 'a, b = p["upper"]', 'b, a = p["upper"]')),
    # ---- leakage
    ("the inner fits see the fold they are judged on", "t_leak", (RU, "L.fit(rows.take(fold != j), (*key, j), budget)", "L.fit(rows, (*key, j), budget)")),
    ("the refit sees the outer fold", "t_leak", (RU, 'L.fit(inside, (seed, k, 0, INNER), m["budget"])', 'L.fit(rows, (seed, k, 0, INNER), m["budget"])')),
    ("a choice is measured on the scale of all rows", "t_leak", (RU, "within = D.Scale.fit(inside.y)", "within = common")),
    ("the refit is measured on the scale of its own rows", "t_leak", (RU, "L.evaluate(f, rows.take(out), common, C.minutes())", "L.evaluate(f, rows.take(out), within, C.minutes())")),
    ("a choice compares with responses on the scale of all rows", "t_runner", (RU, 'D.Scale.fit(rows.y[a["inside"]]).of(rows.y[a["inside"]])', 'y[a["inside"]]')),
    ("a choice that contradicts itself is frozen", "t_runner", (RU, 'if c["passed"] != (c["outer"]["passed"] and c["choice"]["chosen"] != 1)', 'if False and (c["outer"]["passed"] and c["choice"]["chosen"] != 1)')),
    ("the repeated cross-validations have the same networks", "t_leak", (RU, '(seed, k, r), m["budget"]) for r, v', '(seed, k, 0), m["budget"]) for r, v')),
    # ---- the choice's job
    ("the choice of an outer fold looks at the outer fold", "t_runner",
     (RU, '        a = got[name]\n', '        a = got[name]\n        if name != "cv_all":\n            a = dict(inside=a["outside"], pred=a["pred_out"][None], '
      'sse=a["sse_out"][None])\n')),
    ("an outer fold's choice from its first cross-validation alone", "t_runner", (RU, '[[choose(f"cv_{s}_{k}") for', '[[choose(f"cv_{s}_{k}", [0]) for')),
    ("the final choice from its first cross-validation alone", "t_runner", (RU, 'for s in seeds], choose("cv_all")\n', 'for s in seeds], choose("cv_all", [0])\n')),
    ("a seed's outer folds are judged with another seed's choices", "t_runner", (RU, "for c in L.CANDIDATES)) for s, v in zip(seeds, inner)]",
                                                                                 "for c in L.CANDIDATES)) for s, v in zip(seeds, inner[::-1])]")),
    ("the outer check judges candidate 4, whatever was chosen", "t_runner", (RU, '[outside(s, [c["chosen"] for c in v], first,',
                                                                             "[outside(s, [4] * OUTER, first,")),
    ("the outer check compares with candidate 2 instead of the refitted network", "t_runner", (RU, 'm["seeds"], [1] * OUTER', 'm["seeds"], [2] * OUTER')),
    ("the outer check with the last seed only", "t_runner", (RU, "pooled = C.pool([v for _, v in judged])", "pooled = C.pool([judged[-1][1]])")),
    ("the final choice from the outer folds' predictions", "t_runner", (RU, "    check = C.outer_check(C.part(pooled, [0, 1]))\n",
                                                                       "    check, again = C.outer_check(C.part(pooled, [0, 1])), C.choose(C.part(pooled, range(2, 6)))\n")),
    ("the candidates beside the outer check are shifted by one", "t_runner", (RU, "C.part(pooled, range(2, 6))", "C.part(pooled, range(1, 5))")),
    ("a pass although the choice is candidate 1", "t_runner", (RU, 'passed=check["passed"] and again["chosen"] != 1', 'passed=check["passed"]'), CRASH),
    # ---- the frozen file
    ("a fit is frozen after a failed outer check", "t_runner", (RU, '    if not c["passed"]:', "    if False:")),
    ("the 400 rows are read after a failure too", "t_runner", (RU, "    held = None\n", "    held = None\n    D.held_out(artificial_seed(m))\n")),
    ("the variance of candidate 1's residuals", "t_runner", (RU, "cross_fitted(out, m, rows, k)", "cross_fitted(out, m, rows, 1)")),
    ("the square of the mean residual", "t_runner", (RU, "(r ** 2).mean(0), fold)", "r.mean(0) ** 2, fold)")),
    ("the final fit with the last seed", "t_runner", (RU, '(m["seeds"][0], ALL, 0, INNER)', '(m["seeds"][-1], ALL, 0, INNER)')),
    ("the audit without the floor", "t_runner", (RU, "np.maximum(own, var.floor)", "own")),
    ("the report accepts any frozen file", "t_runner", (RU, 'Z.Frozen.load(Path(out) / ARTEFACT, f["sha256"])', "Z.Frozen.load(Path(out) / ARTEFACT)"), CRASH),
    ("the report accepts a frozen file made from another choice", "t_runner",
     (RU, ' or em.about["choice"] != sha256(Path(out) / "choice.json")', "")),
    ("a failure is reported as something else", "t_runner", (RE, "    elif failed:", "    elif False:")),
    ("the digest is missing in the verdict", "t_runner", (RE, """{f['artefact']}, sha256 {f['sha256']}.""", """{f['artefact']}.""")),
    ("a table loses a header", "t_runner", (RE, 'table(["theta", "rows", "in the box",', 'table(["theta", "rows",')),
    # ---- the variance
    ("the variance without its floor", "t_variance t_frozen", (VA, "np.maximum(np.exp(self.log(X, theta)), self.floor ** 2)", "np.exp(self.log(X, theta))")),
    ("a floor of the variance where the sd is meant", "t_variance t_frozen", (VA, "self.floor ** 2)", "self.floor)")),
    ("the floor from sds that have seen their rows", "t_variance", (VA, "np.percentile(own, PERCENTILE)",
                                                                   "np.percentile(np.sqrt(regress(X, theta, u).of(X, theta)), PERCENTILE)")),
    ("cross-fitting that is none", "t_variance", (VA, "regress(X[~out], theta[~out], u[~out])", "regress(X, theta, u)")),
    ("the ridge also on the intercept", "t_variance", (VA, "np.diag([0.0] + [RIDGE]", "np.diag([RIDGE] + [RIDGE]"),
     (VA, "+ 0.5 * RIDGE * float(b[1:] @ b[1:])", "+ 0.5 * RIDGE * float(b @ b)")),
    ("the search for the coefficients ends by the size of its step", "t_variance", (VA, "if g @ step < 1e-10:", "if np.abs(step).max() < 1e-9:"), CRASH),
    ("the load ratios without the logarithm", "t_variance", (VA, "np.log1p(a), np.log1p(b)", "a, b")),
    ("the second load ratio with M1", "t_variance", (VA, "return X[:, 0] / (X[:, 2] * t), X[:, 0] / (X[:, 3] * t)", "return X[:, 0] / (X[:, 2] * t), X[:, 0] / "
                                                                                                                  "(X[:, 2] * t)")),
    ("a knot at 12 instead of 10 min", "t_variance", (VA, "KNOTS, DEGREE = (5.0, 10.0,", "KNOTS, DEGREE = (5.0, 12.0,")),
    ("the audit's load is the smaller ratio", "t_variance", (VA, "np.maximum(*loads(X, theta))", "np.minimum(*loads(X, theta))")),
    ("squared residuals that are no numbers go on", "t_variance", (VA, "    if not (np.isfinite(u).all() and (u >= 0).all() and u.mean() > 0):", "    if False:"),
     CRASH),
    # ---- the interface
    ("the interface's x_s in double precision", "t_frozen", (FR, 'self.old["x_sd"]).astype(np.float32).astype(np.float64)', 'self.old["x_sd"])')),
    ("the interface's y_s in double precision", "t_frozen", (FR, "return z.astype(np.float32).astype(np.float64)", "return z")),
    ("the interface with inputs first", "t_frozen", (FR, "np.tile(X, (len(t), 1)), np.repeat(t, len(X))", "np.repeat(X, len(t), axis=0), np.tile(t, len(X))")),
    ("theta outside 1-30 min is clipped in silence", "t_frozen", (FR, "        if not ((t >= LEVELS[0] - EDGE)", "        if False and not ((t >= LEVELS[0] - "
                                                                                                               "EDGE)")),
    ("another file is accepted", "t_frozen", (FR, "if hashlib", "if False and hashlib")),
    ("the frozen blend with exchanged shares", "t_frozen", (FR, "g = blend_weight(theta) if g is None", "g = 1.0 - blend_weight(theta) if g is None")),
    ("the frozen blend evaluates both parts everywhere", "t_frozen", (FR, "on = share > 0", "on = share >= (0.0 if self.candidate == 4 else 1.0)")),
    # ---- guards and records
    ("development runs on the simulator's responses", "t_runner", (RU, 'return m["seeds"][0] if m["development"] else None', "return None")),
    ("a record of another manifest is accepted", "t_runner", (RU, '("name", name), ("manifest", m["key"]),', '("name", name),')),
    ("changed arrays are accepted", "t_runner", (RU, ' or sha256(f) != rec.get("arrays")', "")),
    ("the folds in the arrays are not compared", "t_runner", (RU, ' and np.array_equal(a["fold"], fold)', "")),
    ("a part does not wait for the one before", "t_runner", (RU, '    check_order(out, part, m["seeds"])\n', "")),
    ("the jobs do not look for uncommitted files", "t_runner", (RU, "        check_launch(a.out, a.study)\n        rec = job(", "        rec = job(")),
    ("PyTorch's version is not in the manifest", "t_runner t_imports", (RU, 'sklearn="scikit-learn", torch="torch")', 'sklearn="scikit-learn")')),
    ("a module is not in the manifest", "t_imports", (RU, '("data", "learners", "choice", "variance", "frozen", "report", "run_v519")',
                                                     '("data", "learners", "choice", "frozen", "report", "run_v519")')),
    ("the jobs do not compare the specification", "t_runner", (RU, 'now = dict(basis(m["seeds"], m["budget"], study), spec=dict(file=SPEC, sha256=sha256(ROOT / SPEC)))',
                                                              'now = basis(m["seeds"], m["budget"], study)')),
    ("a file of physical rows can be opened", "t_guards", (RU, 'if "physical" in name or "panels" in name:', 'if "panels" in name:')),
    ("the guard against physical rows is not switched on", "t_guards", (RU, "    no_physical()\n    sys.exit(main())", "    sys.exit(main())")),
    ("the held-out rows are read by the choice", "t_guards", (RU, "def choice_job(out, m: dict) -> dict:\n", "def choice_job(out, m: dict) -> dict:\n"
                                                                                                         "    D.held_out(artificial_seed(m))\n")),
    ("development seeds from 3000 on", "t_guards", (RU, "DEV_FROM = 9200", "DEV_FROM = 3000")),
    ("a development run may write next to the study's folder", "t_guards", (RU, "if in_folder(out, HOME):", "if in_folder(out, DIR):")),
    ("upper case in the folder's name gets past the guard", "t_guards", (RU, "(f.lower() + os.sep).startswith(s.lower()", "(f + os.sep).startswith(s"),
     (RU, "    return home.is_dir() and any(", "    return False and any(")),
    ("a constant of the specification is not compared", "t_spec", (RU, "bad = [k for k in want if not", 'bad = [k for k in want if k != "check" and not')),
    ("an unadded launcher is not noticed", "t_committed", (RU, 'if not git("ls-tree", "HEAD", "--", p).stdout.strip()]', "if False]")),
    ("the data file may differ from HEAD", "t_committed", (RU, "LAUNCHER, SPEC, D.NPZ)", "LAUNCHER, SPEC)")),
    # ---- the simulation of the outer check
    ("the simulated errors are not scaled where the noise is", "t_noise", (NO, "m[4] - 2.0 * curve * m[2][who]", "m[4] - 2.0 * m[2][who]")),
    ("the simulated rows in the box count once", "t_noise", (NO, "np.where(D.in_box(rows.X), L.IN_BOX_WEIGHT, 1.0)[:, None], np.search", "np.ones((len(rows.y), 1)), np.search")),
    ("the ensemble holds the network it is compared with", "t_noise", (NO, "np.mean(e[1:], axis=0)", "np.mean(e, axis=0)")),
    ("every simulated choice from one cross-validation", "t_noise", (NO, "for r in range(repeats)]))", "for r in range(1)]))")),
    # ---- the launcher
    ("the final fit before the choice", "t_launcher", (LAUNCHER, "for part in cv choice final report", "for part in cv final choice report")),
    ("the choice while the cross-validation still runs", "t_launcher",
     (LAUNCHER, '-I{} /bin/bash "$SELF" --one {}\n', '-I{} /bin/bash "$SELF" --one {} &\n  [ $part = report ] && wait\n')),
    ("the launcher goes on after a failed job", "t_launcher", (LAUNCHER, '  [ $missing -eq 0 ] || { echo "ALLDONE $(date)" >> "$LOG"; exit 1; }\n', "")),
    ("the launcher forgets --study", "t_launcher", (LAUNCHER, "then KIND=--study; LOG=figs", 'then KIND=""; LOG=figs')),
    ("the launcher counts Finder's files as uncommitted", "t_launcher", (LAUNCHER, """grep -Evc '/\\.DS_Store"?$'""", "grep -c .")),
    ("finished jobs run again", "t_launcher", (LAUNCHER, '  [ -s "$O/$2.json" ] && exit 0\n', "")),
    ("the launcher starts although the manifest was refused", "t_launcher",
     (LAUNCHER, '  stop "the seeds, the folder, the committed files', '  echo "the seeds, the folder, the committed files')),
    ("a development launch without its folder starts the study", "t_launcher", (LAUNCHER, "[ $nset -eq 1 ] && stop", "[ $nset -eq 9 ] && stop")),
    ("a study with another budget", "t_launcher", (LAUNCHER, '[ $nset -eq 0 ] && [ -n "${BRPC_V519_BUDGET:-}" ] && stop',
                                                  '[ $nset -eq 9 ] && [ -n "${BRPC_V519_BUDGET:-}" ] && stop')),
]


def copy(to: Path) -> None:
    (to / P).mkdir(parents=True)
    for f in sorted((ROOT / P).glob("*.py")):
        shutil.copy(f, to / P / f.name)
    for f in (SPEC, LAUNCHER, NPZ):
        (to / f).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(ROOT / f, to / f)


def check(root: Path, tests: str) -> tuple:
    """(kind: passed, failed, crashed or hangs; the words) of the checks on a copy.  The copy comes first on the path; calib/ is the repository's."""
    env = {k: v for k, v in os.environ.items() if not k.startswith(("BRPC_", "PYTHONPATH"))}
    try:
        r = subprocess.run([sys.executable, "-m", "tools.recall_emulator.test_v519", *tests.split()], cwd=root, capture_output=True, text=True,
                           timeout=120 + 60 * len(tests.split()), env=dict(env, OMP_NUM_THREADS="1", PYTHONDONTWRITEBYTECODE="1", PYTHONPATH=str(ROOT)))
    except subprocess.TimeoutExpired:
        return "hangs", ""
    said = [v[6:] for v in r.stdout.splitlines() if v.startswith("FAIL")]
    if r.returncode == 0:
        return "passed", ""
    return ("failed", said[0]) if said else ("crashed", (r.stderr.strip().splitlines() or ["no words"])[-1])


def main(argv=None) -> int:
    pick, t0, bad = [int(v) for v in (sys.argv[1:] if argv is None else argv)], time.perf_counter(), []
    todo = [(k, *f) for k, f in enumerate(FAULTS, 1) if not pick or k in pick]
    if set(pick) - set(range(1, len(FAULTS) + 1)):
        raise SystemExit(f"the faults have the numbers 1 to {len(FAULTS)}")
    with tempfile.TemporaryDirectory() as td:
        home = Path(td).resolve()
        copy(home / "clean")
        every = sorted({t for _, _, tests, *_ in todo for t in tests.split()})
        kind, words = check(home / "clean", " ".join(every))
        print(f"the unchanged copy, {' '.join(every)}: {kind} {words}", flush=True)
        if kind != "passed":
            return 1
        for k, what, tests, *edits in todo:
            root, stops = home / f"f{k}", edits[-1] == CRASH
            copy(root)
            for f, old, new in (e for e in edits if e != CRASH):
                text = (root / f).read_text(encoding="utf-8")
                if text.count(old) != 1:
                    raise SystemExit(f"fault {k} ({what}): its text is {text.count(old)} times in {f}")
                (root / f).write_text(text.replace(old, new), encoding="utf-8")
            kind, words = check(root, tests)
            caught = kind == "failed" or (stops and kind == "crashed")
            bad += [k] * (not caught)
            print(f"{'caught' if caught else 'NOT CAUGHT':10s} {k:3d} {what}  [{tests}: {kind}] {words[:150]}", flush=True)
            shutil.rmtree(root)
    print(f"{len(todo) - len(bad)} of {len(todo)} faults caught ({time.perf_counter() - t0:.0f} s)" + f"; NOT caught: {bad}" * bool(bad))
    return int(bool(bad))


if __name__ == "__main__":
    sys.exit(main())
