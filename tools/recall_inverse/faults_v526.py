"""Injected faults of v5.26: every check of test_v526.py has to fail for at least one of them.  Run from the repository root:

    python -m tools.recall_inverse.faults_v526 [NUMBER | FROM-TO ...]

A fault is an edit in a temporary copy of tools/recall_inverse, the launcher and the specification (everything else is linked); the checks named with it run there and have to say FAIL.  CRASH marks a
fault that the code's own stop reports.  The unchanged copy runs first and has to pass.  With BRPC_V526_SMOKE (test_v526's module text) t_smoke is tried too, on copies of that folder with one thing
changed.  The repository's files are only read."""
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
P, LA, SP = "tools/recall_inverse", "figs/recall/logs/s26_v526_run.sh", "docs/notes/v526_spec.md"
NW, ST, LW, SC, CR, RE, RU = (f"{P}/{f}.py" for f in ("networks", "streams", "laws", "scores", "cross", "report", "run_v526"))
CRASH = "crash"

FAULTS = [
    # guards
    ("stream seeds 1090-1092 are no longer refused by name", "t_guards", (ST, '(u.seed is not None and int(u.seed) in NEVER["seeds"]) or ', "")),
    ("nor are the splits 500-529", "t_guards", (ST, ' or (u.split is not None and int(u.split) in NEVER["splits"])', "")),
    ("any stream may be a study stream", "t_guards", (ST, "ours = u in STUDY if study", "ours = u.part in ROWS if study")),
    ("a development run takes any stream seed", "t_guards", (ST, 'u.part == R4 and u.seed in DEVELOPMENT["seeds"])', "u.part == R4)")),
    ("a development run takes any split", "t_guards", (ST, 'u.split in DEVELOPMENT["splits"] and', "u.split is not None and")),
    ("a development run may write to figs/recall", "t_guards", (RU, "if common.in_folder(out, str(ROOT / FOLDER)):", "if False:")),
    ("the study starts from uncommitted files", "t_guards", (RU, "    if bad:\n        fail(\"the study runs only", "    if False:\n        fail(\"the study runs only")),
    ("the launcher need not be committed", "t_guards", (RU, 'R.MODULES), LAUNCHER, SPEC, *core.DATA)', "R.MODULES), SPEC, *core.DATA)")),
    ("a network meets the plant without a freeze record", "t_guards", (LW, "if seen.real and not NW.frozen_in(freeze, models):", "if False:")),
    ("a development freeze record is enough", "t_guards", (NW, 'f.get("development") is False and ', "")),
    ("the digests of the freeze record are not compared", "t_guards", (NW, "and named == got", "and set(named or {}) == set(got)")),
    # rows, scales, streams
    ("a row of the plant that is a simulator row passes", "t_rows", (ST, "    if both:\n", "    if False:\n")),
    ("the plant's responses are read with its inputs", "t_rows", (ST, ', usecols=["mode", "t", *D.X_COLS])', ")")),
    ("the scale is compared to 1e-3", "t_rows", (ST, "CLOSE = 1e-6 ", "CLOSE = 1e-3 ")),
    ("the scale of the responses is not compared in the study", "t_rows", (ST, "if s.seen.real else ()))", "if False else ()))")),
    ("R4's rows are split another way", "t_streams", (ST, 'row_split="both"', 'row_split="orig"')),
    ("the particle seeds of PAPER share their random numbers", "t_streams", (ST, "seen.split, repetition)", "seen.split, 0)")),
    # training
    ("the shares of 1 and 30 min are those of the other levels", "t_training", (NW, "(LEVELS == HIGH), 0.5, 1.0)", "(LEVELS == HIGH), 1.0, 1.0)")),
    ("the validation rows are not the training seed's", "t_training", (NW, "random_state=seed", "random_state=0")),
    ("the loop shuffles once", "t_training", (NW, "for i in L.epoch_order(torch, len(a)).split(L.BATCH):", "for i in torch.arange(len(a)).split(L.BATCH):")),
    ("the loss leaves out the classes' shares", "t_training", (NW, ".reshape(-1, k) + share, own[i])", ".reshape(-1, k), own[i])")),
    ("the class is the level below", "t_training", (NW, "np.searchsorted(LEVELS, r.theta).astype", "np.maximum(np.searchsorted(LEVELS, r.theta) - 1, 0).astype")),
    ("the row's own theta is an input", "t_training", (NW, "np.tile(LEVELS, n)) - mean", "np.repeat(r.theta, k)) - mean")),
    ("INV10's noise is the same in every epoch", "t_training", (NW, "noise * torch.randn(len(i), generator=gen))", "fixed[0][i])")),
    ("the validation rows' noise is one draw", "t_training", (NW, "for e in fixed]).mean()", "for e in fixed[:1]]).mean()")),
    ("INV10's noise has variance 0.10", "t_training", (NW, "INV10: 0.10}", "INV10: 0.10 ** 0.5}")),
    ("INV0 is trained with noise", "t_training", (NW, "NOISE, RHO = {INV0: 0.0,", "NOISE, RHO = {INV0: 0.05,")),
    ("INV0 and INV10 change their noise", "t_training", (NW, "NOISE[kind], int(seed))", "NOISE[INVERSE[1 - INVERSE.index(kind)]], int(seed))")),
    ("NAIVE gets theta instead of the response", "t_training", (NW, "np.column_stack([Z[:, :5], u]), Z[:, 5]", "np.column_stack([Z[:, :5], Z[:, 5]]), Z[:, 5]")),
    ("a short training leaves the epochs changed", "t_training", (NW, "        RN.EPOCHS = keep\n", "        pass\n")),
    # the ratio
    ("the ratio is not normalised by the shares", "t_ratio", (NW, "self.g(X, y, LEVELS) + np.log(PI)", "self.g(X, y, LEVELS)")),
    ("the ensemble averages the logs", "t_ratio", (NW, "return logsumexp(self.each(X, y, minutes), axis=0) - math.log(len(self.nets))", "return self.each(X, y, minutes).mean(0)")),
    ("T_N counts one row too many", "t_ratio", (NW, "1.0 + (int(n) - 1) * rho", "1.0 + int(n) * rho")),
    ("INV0 is not tempered", "t_ratio", (NW, "{INV0: 0.15, INV10: 0.0}", "{INV0: 0.0, INV10: 0.0}")),
    ("NAIVE's estimate is not cut to the box", "t_ratio", (NW, "float(np.clip(self.rows(X, y).mean(), LOW, HIGH))", "float(self.rows(X, y).mean())")),
    ("networks of two draws make an ensemble", "t_ratio", (NW, "if [n.seed for n in nets] != list(seeds(nets[0].seed)) or any(", "if len(nets) != MEMBERS or any(")),
    # draws, records
    ("every draw has the inverse law of draw 1 on the grid", "t_draws", (LW, "np.array([self.models.inverse[model, d].log_lik(", "np.array([self.models.inverse[model, 1].log_lik(")),
    ("every draw has the forward law of draw 1 on the grid", "t_draws", (LW, "name = FILE if model == FILE else self.models.emulator(d)\n", "name = FILE if model == FILE else self.models.emulator(1)\n")),
    ("every draw has the inverse particles of draw 1", "t_draws", (LW, "return Ratio(self, self.models.inverse[model, d], seed)", "return Ratio(self, self.models.inverse[model, 1], seed)")),
    ("every draw has the forward particles of draw 1", "t_draws", (LW, "        name = self.models.emulator(d)\n", "        name = self.models.emulator(1)\n")),
    ("every draw reports the noise of draw 1", "t_draws", (LW, "self.sh.s2[FILE if m == FILE else self.models.emulator(d)]", "self.sh.s2[FILE if m == FILE else self.models.emulator(1)]")),
    ("NAIVE's draws are all draw 1", "t_draws", (LW, "{d: [n.batch(X, y) for", "{d: [self.models.naive[1].batch(X, y) for")),
    ("the record's alone is the filter on the grid", "t_records", (RU, 'X.describe(a.g, got.alone[m, d], s.truth', 'X.describe(a.g, got.grid[m, d], s.truth')),
    ("the record's grid filter is alone", "t_records", (RU, 'X.describe(a.g, got.grid[m, d], s.truth', 'X.describe(a.g, got.alone[m, d], s.truth')),
    ("free is scored from the grid's estimates", "t_records", (RU, 'put((model, "free"), int(d), run, w)', 'put((model, "free"), int(d), run, v["free grid"])')),
    ("alone is scored from the grid's estimates", "t_records", (RU, "put((model, how), int(d), once, v[how])", 'put((model, how), int(d), once, v["free grid"])')),
    ("every particle seed is scored as the first", "t_records", (RU, 'put((model, "free"), int(d), run, w)', 'put((model, "free"), int(d), run, v["free"]["0"])')),
    ("the largest ratios of INV0 and INV10 are put together", "t_records", (RU, "t.agree.setdefault(k.split()[0], [])", "t.agree.setdefault(NW.INV0, [])")),
    ("the main table shows the first draw", "t_records", (SC, "for runs in book[arm].values()]))", "for runs in list(book[arm].values())[:1]]))")),
    # what an arm reads
    ("the arms are given the true thetas", "t_blind", (ST, "if u.part == PAPER else (0,), xy=xy)", "if u.part == PAPER else (0,), xy=xy, theta=C.truth_minutes(st))")),
    ("an estimate leans on the truth", "t_blind", (SC, "(zero + unit * E.stats(g, a)[0],", "(zero + unit * E.stats(g, a)[0] + 1e-6 * th,")),
    ("the cross-fit's ratio leans on the row's theta", "t_blind", (CR, "log_ratio(r.X, y, minutes) for m in INVERSE}", "log_ratio(r.X, y, minutes) + 1e-6 * r.theta[:, None] * g.x for m in INVERSE}")),
    ("alone remembers the batches before", "t_alone", (LW, "return g.U + np.asarray(L)", "return g.U + np.cumsum(np.asarray(L), 0)")),
    ("FWD10 keeps the noise of the batch", "t_alone", (LW, "return L * (np.array(self.sh.s2[name]) / FLOOR ** 2)[:, None] if model == FWD10 else L", "return L")),
    ("the largest ratio is reported tempered", "t_alone", (LW, "float(l.max()) * NW.temper(NW.RHO[m], len(y)) / len(y)", "float(l.max()) / len(y)")),
    ("NAIVE's estimate is that of the batch before", "t_alone", (LW, "{d: [n.batch(X, y) for X, (_, y) in zip(self.X, self.sh.xy)]", "{d: [n.batch(X, y) for X, (_, y) in zip(self.X, [self.sh.xy[0], *self.sh.xy])]")),
    # the filter
    ("the filter has another number: other random numbers than v5.22's", "t_free", (LW, "NUMBER = 1 ", "NUMBER = 2 ")),
    ("the inverse arm in the filter sees the next batch", "t_free", (LW, "return self.ensemble.log_lik(self.arms.X[t], self.arms.sh.xy[t][1],", "t = min(t + 1, len(self.arms.X) - 1)\n        return self.ensemble.log_lik(self.arms.X[t], self.arms.sh.xy[t][1],")),
    ("the grid filter sees the next batch", "t_free", (LW, "a = (dyn.predict(out[-1]) if t else g.U) + l\n", "a = (dyn.predict(out[-1]) if t else g.U) + L[min(t + 1, len(L) - 1)]\n")),
    ("the grid filter does not move", "t_free", (LW, "(dyn.predict(out[-1]) if t else g.U)", "(out[-1] if t else g.U)")),
    ("FWD10's particles have another noise than its grid", "t_free", (LW, "self.s2 = [FLOOR ** 2]", "self.s2 = [FLOOR]")),
    ("the interval is that of the unweighted particles", "t_free", (LW, "*B.wquantile(run.th[:, 0], run.w, ENDS)", "*np.quantile(run.th[:, 0], ENDS)")),
    ("a filter with A that is not v5.22's passes", "t_free", (LW, "                    fail(\"the particle filter with A is not v5.22's\")", "                    pass")),
    ("the particles of an inverse arm miss the tempering's half", "t_grid", (LW, "self.arms.sh.xy[t][1], self.arms.to_minutes(th[:, 0]))", "self.arms.sh.xy[t][1], self.arms.to_minutes(th[:, 0])) * 0.05")),
    # the cross-fit
    ("the networks of a fold see its rows", "t_cross", (CR, "np.flatnonzero(of != k)", "np.arange(len(of))")),
    ("all folds have the training seeds of the first", "t_cross", (CR, "return NW.CROSS + NW.MEMBERS * int(k)", "return NW.CROSS")),
    ("a batch mixes levels", "t_cross", (CR, "i = rng.permutation(np.flatnonzero(theta == level))", "i = rng.permutation(len(theta))[:(theta == level).sum()]")),
    ("the cross-fit's batches are not tempered", "t_cross", (CR, "U + total[m] / NW.temper(NW.RHO[m], n)", "U + total[m]")),
    ("its coverage counts 30 min", "t_cross", (CR, "judged = plant & (level <= X.JUDGED[1])", "judged = plant")),
    # scores
    ("the log score has no uniform part", "t_scores", (SC, "/ total / unit + UNIFORM / (HIGH - LOW))", "/ total / unit)"), CRASH),
    ("the log score is per unit of the file's scale", "t_scores", (SC, "/ total / unit +", "/ total +")),
    ("the first segment counts as after a change", "t_scores", (SC, "np.zeros(n, int) if i == 0 else np.arange(1, n + 1)", "np.arange(1, n + 1)")),
    ("coverage is judged with 30 min", "t_scores", (SC, "MIDDLE, JUDGED, EDGE = (10, 25), (5, 25), 30", "MIDDLE, JUDGED, EDGE = (10, 25), (5, 30), 30")),
    ("coverage is judged with the first batch after a change", "t_scores", (SC, "(later & (lv >= JUDGED[0])", "((lv >= JUDGED[0])")),
    ("a coverage at the limit is not honest", "t_scores", (SC, "HONEST[0] - TINY <= cover", "HONEST[0] + TINY < cover")),
    # limits and readings
    ("clear begins above 0.05", "t_limits", (SC, 'abs(m) >= RULE["clear"] - TINY', 'abs(m) > RULE["clear"] + TINY')),
    ("clear needs three draws", "t_limits", (SC, 'same >= RULE["draws"]', 'same >= RULE["draws"] - 1')),
    ("clear needs all five draws", "t_limits", (SC, 'same >= RULE["draws"]', 'same >= RULE["of"]')),
    ("draws of either sign count", "t_limits", (SC, "(np.sign(each) == np.sign(m)).sum()", "max((each > 0).sum(), (each < 0).sum())")),
    ("level ends below 0.02", "t_limits", (SC, 'abs(m) <= RULE["level"] + TINY', 'abs(m) < RULE["level"] - TINY')),
    ("the better arm is the other one", "t_limits t_readings", (SC, "who=(first if m > 0 else second)", "who=(second if m > 0 else first)")),
    ("a number that is none passes", "t_limits", (SC, "    if not np.isfinite(D).all():\n", "    if False:\n")),
    ("the SD over the runs is that of all numbers", "t_limits", (SC, "sd_runs=sd(runs)", "sd_runs=sd(D.ravel())")),
    ("D is the first arm's error - the second's", "t_limits t_readings", (SC, "np.array([of(second, d) - of(first, d) for d in draws])", "np.array([of(first, d) - of(second, d) for d in draws])")),
    ("reading 3 compares with FWD alone", "t_readings", (SC, '[((m, "alone"), (FWD, "free")) for m in INVERSE]', '[((m, "alone"), (FWD, "alone")) for m in INVERSE]')),
    ("INV10 stands beside, not in reading 1", "t_readings", (SC, '[((m, "free"), (FWD, "free")) for m in INVERSE], [(', '[((m, "free"), (FWD, "free")) for m in INVERSE[:1]], [((INV10, "free"), (FWD, "free")), (')),
    ("the second printing repeats the first", "t_readings", (SC, "judge(differences(book, a, b, key, grid)", "judge(differences(book, a, b, 'rmse', grid)")),
    ("the forward model is better if it is clear against one", "t_readings", (SC, "    if len(behind) == 2:", "    if behind:")),
    ("the sentence does not name the variant", "t_readings", (SC, '{big(inverse)} {variant} is better"', '{big(inverse)} is better"')),
    ("reading 3 says that the forward model is better, without the filter's name", "t_readings", (SC, 'if k == 3 else ("the inverse model", "the forward model")', 'if k == 5 else ("the inverse model", "the forward model")')),
    ("reading 3's question does not name the filter", "t_readings", (SC, "against the forward model with the filter: can the filter", "against the forward model: can the filter")),
    ("reading 3's sentence for one variant leaves out the other side", "t_readings", (SC, '" than {forward}" * (k == 3)', '" than {forward}" * (k == 5)')),
    ("an arm that is not named passes for a tie", "t_readings", (SC, 'if q["word"] == CLEAR else f"{q[\'first\'].split()[0]}: {q[\'word\']}"', 'if q["word"] == CLEAR else "level"')),
    ("particles 0.03 min from the grid are used", "t_missed", (SC, "LIMIT = 0.02 ", "LIMIT = 0.03 ")),
    ("only an error above the grid's is a miss", "t_report", (SC, "if not abs(far) <= LIMIT + TINY:", "if not far <= LIMIT + TINY:")),
    ("a draw that misses the grid stays on the particles", "t_missed t_report", (SC, "grid = gridded(book, a, b, miss)", "grid = []")),
    ("only the arm that misses is read on the grid", "t_missed", (SC, 'if d in grid and arm[1] == "free" else arm]', 'if d in grid and arm == first else arm]')),
    ("one miss puts every draw on the grid", "t_missed", (SC, "return [d for d in draws if any(how ==", "return [d for d in draws for _ in [0] if any((m, e) in bad for m, _ in (first, second) for e in draws) or any(how ==")),
    ("a miss of an arm in the filter puts its arm alone on the grid list", "t_missed", (SC, 'if any(how == "free" and (m, own', 'if any((m, own')),
    ("a miss of A is not seen", "t_missed", (SC, "own(book[m, how], d)) in bad", "d) in bad")),
    ("the comparison does not say that it is read on the grid", "t_report", (RE, ' + (f"; {X.on_grid(q)}" if q["grid"] else "")', "")),
    ("nor does the sentence", "t_missed", (SC, """note = f" ({'; '.join(notes)})" if notes else \"\"""", 'note = ""')),
    ("the main table keeps the particles' numbers of a draw that misses", "t_missed", (SC, "    for m, d, _ in miss:\n        grid = book", "    for m, d, _ in miss[:0]:\n        grid = book")),
    ("the main table has the grid's numbers for every draw", "t_missed", (SC, "    for m, d, _ in miss:\n        grid = book", "    for m, d in [(m, e) for m, _, _ in miss for e in book[m, 'free']]:\n        grid = book")),
    ("the distance of the trajectories is that of their means", "t_missed", (SC, "np.sqrt(np.mean((np.asarray(a[n]) - np.asarray(b[ONE if set(b) == {ONE} else n])) ** 2))", "abs(np.mean(np.asarray(a[n]) - np.asarray(b[ONE if set(b) == {ONE} else n])))")),
    # report, v5.22's records
    ("the readings stand in the order of their numbers", "t_report", (RE, "    for k in X.READINGS:\n", "    for k in sorted(X.READINGS):\n")),
    ("the paper's rows do not say which emulator they have", "t_report", (RE, 'f"{law}, with emulator A"', "law")),
    ("a development run's tables do not say so", "t_report", (RE, "    if development:\n", "    if False:\n")),
    ("the main table has the particles' numbers of a draw that misses", "t_report", (RU, "        book = X.filled(t.book, miss)\n", "        book = t.book\n")),
    ("a table has a column too few", "t_report", (RE, 'return table(["stream", "arm, free", "draw",', 'return table(["stream", "arm, free",')),
    ("a free with A that is not v5.22's passes", "t_earlier", (RU, 'if r["free"]["A"]["free"] != t.trajectories["A", "free"][0][run]:', "if False:")),
    ("a record of a development run passes for v5.22's", "t_earlier", (RU, 'r.get("development") is not False or ', "")),
    ("rows with the companion emulator are taken for A's", "t_earlier", (RU, 'if q["emulator"] == "A":', "if True:")),
    # the specification
    ("the specification has other training seeds", "t_spec", (SP, "seeds 54000-54024", "seeds 54100-54124")),
    ("the specification has another limit for the particles", "t_spec", (SP, "misses the grid by more than 0.02 min in a training draw", "misses the grid by more than 0.03 min in a training draw")),
    ("the specification has another limit", "t_spec", (SP, "|mean D| >= 0.05 min and at least four", "|mean D| >= 0.06 min and at least four")),
    ("the code has another fold seed", "t_spec", (NW, "FOLDS, FOLD_SEED, CROSS = 5, 5260, 54100", "FOLDS, FOLD_SEED, CROSS = 5, 5261, 54100")),
    # the runner
    ("a job does not wait for the parts before it", "t_runner", (RU, "    if miss:\n", "    if False:\n")),
    ("records of another launch are taken", "t_runner", (RU, 'manifest=m["key"], development=m["development"], version=VERSION).items() if r.get(k) != v]', 'development=m["development"], version=VERSION).items() if r.get(k) != v]')),
    ("another launch overwrites the manifest", "t_runner", (RU, "    if diff:\n        fail(f\"{f} is the manifest of other runs", "    if False:\n        fail(f\"{f} is the manifest of other runs")),
    ("results without a manifest are continued under a new one", "t_runner", (RU, '    if left and "manifest.json" not in left:\n', "    if False:\n")),
    ("a network alone does not count as a result", "t_runner", (RU, '(".json", ".npz", ".txt", ".md")', '(".json", ".txt", ".md")')),
    ("a constant changed since the launch is not noticed", "t_runner", (RU, "design=design(), ", "design={}, ")),
    ("an old text outlives the start of a new report", "t_runner", (RU, "        for f in (TEXT, f\"{name}.json\"):", "        for f in (f\"{name}.json\",):")),
    ("a training process may open the plant's file", "t_runner", (RU, '    if part in ("crossfit", "train"):\n', "    if False:\n")),
    ("a network changed after its training is frozen", "t_runner", (RU, "    loaded(out, nets)  ", "    len(nets)  ")),
    ("a module that is not in the manifest passes", "t_runner", (RU, "    if more:\n", "    if False:\n")),
    ("the plant's file is closed in name alone", "t_job", (RU, "from tools.recall_emulator.run_v519 import no_physical, read_json,", "no_physical = lambda: None\nfrom tools.recall_emulator.run_v519 import read_json,")),
    ("the manifest misses a file of the package", "t_code", (RU, '"cross", "report", "run_v526"))', '"cross", "run_v526"))')),
    ("the study imports a file that others edit", "t_code", (LW, "from tools.recall_compare.emulators import Ensemble\n", "from tools.recall_compare.emulators import Ensemble\nfrom tools.recall_compare.ours import STEPS\n")),
    # the launcher
    ("a later part starts although a job is missing", "t_launcher", (LA, '  [ $missing -eq 0 ] || { echo "ALLDONE $(date)" >> "$LOG"; exit 1; }\n', "")),
    ("finished jobs run again", "t_launcher", (LA, '  there "$2" && exit 0\n', "")),
    ("half of a development launch's settings start the study", "t_launcher", (LA, 'if [ -z "${BRPC_V526_DEV:-}" ] && [ -z "${BRPC_V526_OUT:-}" ]; then', 'if [ -z "${BRPC_V526_DEV:-}" ] || [ -z "${BRPC_V526_OUT:-}" ]; then')),
    ("a refused manifest does not stop the launch", "t_launcher", (LA, '  stop "the settings, the folder,', '  echo "the settings, the folder,')),
    ("the launcher takes three workers", "t_launcher", (LA, 'case "$WORKERS" in 1|2) ;;', 'case "$WORKERS" in 1|2|3) ;;')),
    ("a report without its text counts as done", "t_launcher", (LA, ' && { [ "$1" != report ] || [ -s "$O/tables.md" ]; }; }', "; }")),
]


def copy(to: Path) -> None:
    """A copy with the files of this version as files of its own and links to everything else."""
    (to / P).mkdir(parents=True)
    for f in (ROOT / P).glob("*.py"):
        shutil.copy(f, to / P / f.name)
    for f in (LA, SP):
        (to / f).parent.mkdir(parents=True)
        shutil.copy(ROOT / f, to / f)
    rest = [*(p for p in (ROOT / "tools").iterdir() if p.name not in ("recall_inverse", "__pycache__")), *(p for p in (ROOT / "figs/recall").iterdir() if p.name != "logs"),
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
        r = subprocess.run([sys.executable, "-W", "ignore", "-m", "tools.recall_inverse.test_v526", *tests.split()], cwd=root, capture_output=True, text=True, timeout=900 + 200 * len(tests.split()),
                           env=dict(env, OMP_NUM_THREADS="1", VECLIB_MAXIMUM_THREADS="1", PYTHONDONTWRITEBYTECODE="1", PYTHONPATH=str(ROOT), **more))
    except subprocess.TimeoutExpired:
        return "hangs", ""
    said = [v[6:] for t in (r.stdout, r.stderr) for v in t.splitlines() if v.startswith("FAIL")]
    if r.returncode == 0:
        return "passed", ""
    return ("failed", said[0]) if said else ("crashed", (r.stderr.strip().splitlines() or ["no words"])[-1])


def smoke(home: Path, folder: Path) -> list:
    """t_smoke on the folder of a development launch as it is, and on copies with one thing changed: the changes that it does not notice."""
    def run(change) -> tuple:
        d = home / "smoke"
        shutil.copytree(folder, d)
        change(d)
        out = check(home / "clean", "t_smoke", BRPC_V526_SMOKE=str(d))
        shutil.rmtree(d)
        return out

    def record(name, change):
        def f(d):
            r = json.loads((d / name).read_text())
            change(r)
            (d / name).write_text(json.dumps(r))
        return f

    def nudge(r):
        r["arms"]["A"]["0"]["free"]["0"]["mean"][30] *= 1 + 1e-14
    todo = [("an estimate of free with A", record("stream_PAPER.json", nudge)), ("another freeze record", record("freeze.json", lambda r: r.update(note=1))), ("another launch's stream", record("stream_PAPER.json", lambda r: r.update(manifest="x"))),
            ("a result in the log", lambda d: (d / "s26_v526_run.log").write_text("RMSE 1\n")), ("a torn table", lambda d: (d / "tables.md").write_text((d / "tables.md").read_text().replace("| PAPER |", "| PAPER", 1)))]
    kind, words = run(lambda d: None)
    print(f"t_smoke on the folder as it is: {kind} {words}", flush=True)
    bad = ["the folder as it is"] * (kind != "passed")
    for what, change in todo:
        kind, words = run(change)
        caught = kind == "failed" or (kind == "crashed" and "recall_inverse:" in words)
        print(f"{'caught' if caught else 'NOT CAUGHT':10s} smoke: {what}  [{kind}] {words[:170]}", flush=True)
        bad += [what] * (not caught)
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
        if os.environ.get("BRPC_V526_SMOKE"):
            bad += smoke(home, Path(os.environ["BRPC_V526_SMOKE"]))
    print(f"{len(todo) - len([b for b in bad if isinstance(b, int)])} of {len(todo)} faults caught ({time.perf_counter() - t0:.0f} s)" + f"; NOT caught: {bad}" * bool(bad))
    return int(bool(bad))


if __name__ == "__main__":
    sys.exit(main())
