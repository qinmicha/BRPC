"""Faults injected on purpose into v5.22: every one of them must make a check of test_v522.py fail.  Run from the repository root:

    python -m tools.recall_compare.faults_v522 [number ... | from-to]

As tools/recall_nine/faults_v521.py: a fault is one or more edits of a temporary copy of this package, of the launcher and of the specification; before an edit its text must occur
exactly once in its file (all are looked up before any check runs).  Everything else is a link to the repository's, and no edited file may be one.  The named checks then run on the
copy, one process at a time, and one of them has to fail with its own words, not by a crash (a crash counts only where the fault says that the code stops by itself).  Before the
faults the unchanged copy has to pass every check that is named.  The stand-in networks (BRPC_V522_STANDINS) are made once if they are not given."""
from __future__ import annotations

import os
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
P = "tools/recall_compare/"
EM, ST, ME, PA, GR, SC, RE, RU, SG, SU = (f"{P}{f}.py" for f in ("emulators", "streams", "methods", "particles", "ours", "scores", "report", "run_v522", "stages", "summary"))
LA, SP = "figs/recall/logs/s22_v522_run.sh", "docs/notes/v522_spec.md"
CRASH = "stops by itself"                                # the code notices the fault before a check does

# (what, checks, edits (file, old, new) ..[, CRASH])
FAULTS = [
    # ---- the emulator under test
    ("an ensemble is its first network", "t_emulators", (EM, "BLOCK) for n in self.nets], axis=0)", "BLOCK) for n in self.nets[:1]], axis=0)")),
    ("an ensemble is the median of its networks", "t_emulators", (EM, "return np.mean([L.forward", "return np.median([L.forward")),
    ("E gets the standardised theta", "t_emulators", (EM, "np.clip(X[:, 5] * e.theta_sd + e.theta_mu, LOW, HIGH)\n", "np.clip(X[:, 5], LOW, HIGH)\n")),
    ("E gets the standardised inputs", "t_emulators", (EM, "return X[:, :5] * e.xs.scale_ + e.xs.mean_, np.clip", "return X[:, :5], np.clip")),
    ("E without its clipping", "t_emulators", (EM, "np.clip(X[:, 5] * e.theta_sd + e.theta_mu, LOW, HIGH)\n", "X[:, 5] * e.theta_sd + e.theta_mu\n")),
    ("E's inputs in single precision", "t_emulators", (EM, "e, X = D.emulator(), np.asarray(X_full_s, float)", "e, X = D.emulator(), np.asarray(X_full_s, np.float32)")),
    ("Ac without its clipping", "t_emulators", (EM, "        X[:, 5] = clip_s(X[:, 5], self.mu, self.sd)\n", "")),
    ("the clipping ends at 25 min", "t_emulators", (EM, "float(DA.LEVELS[0]), float(DA.LEVELS[-1]) ", "float(DA.LEVELS[0]), 25.0 ")),
    ("... seen against the specification", "t_spec", (EM, "float(DA.LEVELS[0]), float(DA.LEVELS[-1]) ", "float(DA.LEVELS[0]), 25.0 ")),
    ("networks of two ensembles pass as one", "t_emulators", (EM, "        if emu.names != [A, name] or any", "        if False and any")),
    ("the wrong ensemble under the right name", "t_jobs", (RU, "under, s2 = sets.get(e, e),", "under, s2 = (e if e in (A, AC) else list(sets.values())[0]),")),
    # ---- every path of the runner
    ("the runner's nn_std stays A's", "t_emulators", (EM, "            R.nn_std, R.emu, R.PlantEmulatorNNStdTorch = nn_std, emu, torch_cls\n", "            R.emu, R.PlantEmulatorNNStdTorch = emu, torch_cls\n"), CRASH),
    ("... seen in the runner's DA and BC", "t_paths", (EM, "            R.nn_std, R.emu, R.PlantEmulatorNNStdTorch = nn_std, emu, torch_cls\n", "            R.emu, R.PlantEmulatorNNStdTorch = emu, torch_cls\n"), CRASH),
    ("the runner's emu stays A's", "t_emulators", (EM, "            R.nn_std, R.emu, R.PlantEmulatorNNStdTorch = nn_std, emu, torch_cls\n", "            R.nn_std, R.PlantEmulatorNNStdTorch = nn_std, torch_cls\n"), CRASH),
    ("... without the tripwire, a whole run with A while E is asked", "t_paths", (EM, "            R.nn_std, R.emu, R.PlantEmulatorNNStdTorch = nn_std, emu, torch_cls\n", "            R.nn_std, R.PlantEmulatorNNStdTorch = nn_std, torch_cls\n"),
     (EM, "            if e:\n                hooks", "            if False:\n                hooks")),
    ("the runner's torch class stays as it is", "t_torch", (EM, "            R.nn_std, R.emu, R.PlantEmulatorNNStdTorch = nn_std, emu, torch_cls\n", "            R.nn_std, R.emu = nn_std, emu\n"), CRASH),
    ("the torch class without E's clipping", "t_torch", (EM, "torch.clamp(x[:, 5].double() * e.theta_sd + e.theta_mu, LOW, HIGH)", "x[:, 5].double() * e.theta_sd + e.theta_mu")),
    ("the torch class without Ac's clipping", "t_torch", (EM, "torch.cat([x_full_s[:, :5], torch.clamp(x_full_s[:, 5:], lo, hi)], 1)", "x_full_s")),
    ("the tripwire is not on dim_real's network", "t_paths", (EM, 'for net in (keep["nn_std"].model, D.emulator().net)]', 'for net in (keep["nn_std"].model,)]')),
    ("a call to A that the runner swallows passes", "t_paths", (EM, "    if reached:\n", "    if False:\n")),
    ("the tripwire stays after the run", "t_paths", (EM, "        for h in hooks:\n            h.remove()\n", "")),
    ("the runner keeps the emulator after the run", "t_emulators", (EM, "            setattr(R, k, v)\n", "            pass\n")),
    ("the method runs with A while E is asked", "t_noise", (ME, "with EM.installed(R, under) as emu,", "with EM.installed(R, EM.A) as emu,")),
    ("the cache does not look at the particles", "t_cache", (EM, "key, rows = theta.numpy().tobytes(),", "key, rows = tuple(theta.shape),")),
    ("the cache never forgets", "t_cache", (EM, "            while len(self.sets) > KEPT:\n", "            while False:\n")),
    ("the cache keeps nothing", "t_cache", (EM, "            known = self.sets.setdefault(key, {})\n", "            known = self.sets[key] = {}\n")),
    # ---- streams
    ("one split of R4 per stream seed", "t_streams", (ST, '{"P20": 2, "R4": 2,', '{"P20": 2, "R4": 1,')),
    ("... seen against the specification", "t_spec", (ST, '{"P20": 2, "R4": 2,', '{"P20": 2, "R4": 1,')),
    ("particle seeds 1-10 on PAPER", "t_streams t_spec", (ST, "SEEDS, PARTICLES = C.SEEDS, C.REPRO_SEEDS", "SEEDS, PARTICLES = C.SEEDS, tuple(range(1, 11))")),
    ("the particle seed is not the split id", "t_streams", (ST, "first + C.SPLITS * i + j, first + C.SPLITS * i + j)", "first + C.SPLITS * i + j, j)")),
    ("the kept seeds are let through", "t_streams", (ST, '    if any(v is not None and v in S.NEVER["seeds"]', '    if False and any(v is not None and v in S.NEVER["seeds"]')),
    ("the kept splits are let through", "t_streams", (ST, 'any(v is not None and v in S.NEVER["splits"] for v in (u.split, u.particle))', "False")),
    ("a development stream with the plant's responses", "t_streams", (ST, 'split_id=u.split, response="emu")', 'split_id=u.split, response="real")')),
    ("the runner gets the plant's responses in the place of the artificial ones", "t_streams", (ST, "            if st.raw is not None:\n                self.y = st.raw\n", "            if False:\n                self.y = st.raw\n"), CRASH),
    ("our filters see other responses than the runner", "t_streams", (ST, '        b["y"] = R.batch_y_to_s(R.gt, st.raw[b["rows"]]).numpy()\n', '        b["y"] = R.batch_y_to_s(R.gt, st.raw[b["rows"]]).numpy() + 1e-9\n')),
    ("first visits and revisits exchanged", "t_streams", (ST, 'S.REVISIT if s["revisit"] else S.FIRST', 'S.FIRST if s["revisit"] else S.REVISIT')),
    ("MODE0 keeps the segments that dim_real cuts its drift into", "t_drift", (ST, "st.unit, st.real, st.raw, st.segments = u, bool(real), None, []", "st.unit, st.real, st.raw = u, bool(real), None")),
    ("MODE0's artificial responses at the batch's mean theta", "t_drift", (ST, 'e.theta_s(th[b["rows"]])))', 'e.theta_s(np.full(20, th[b["rows"]].mean()))))')),
    ("the runner reads the rows of mode 1 on MODE0", "t_drift", (ST, "            if st.unit.arm == DRIFT: ", "            if False: "), CRASH),
    ("MODE0 has artificial noise of its own for every particle seed", "t_drift", (ST, "default_rng([54, int(u.split), 0])", "default_rng([54, int(u.split), u.particle])")),
    ("our filters have one particle seed on PAPER", "t_drift", (ST, "repetition=u.particle if u.arm in ONCE else 0,", "repetition=0,")),
    ("our filters have one particle seed on MODE0", "t_drift", (ST, "split=u.split, repetition=u.particle, real=", "split=u.split, repetition=0, real=")),
    ("nine particle seeds on MODE0", "t_streams t_design t_spec", (ST, "out += [Unit(DRIFT, None, paper, int(p)) for p in particles]", "out += [Unit(DRIFT, None, paper, int(p)) for p in particles[:9]]")),
    ("the projected targets of a development stream from the plant's responses", "t_targets", (ST, "if st.real else D.emu_response", "if True else D.emu_response")),
    # ---- noise
    ("the adaptive noise is not set", "t_noise", (ME, "                self.cfg.model.sigma_eps = math.sqrt(s2[self._batch])\n", "                pass\n"), CRASH),
    ("the noise of the batch before", "t_noise", (ME, "math.sqrt(s2[self._batch])", "math.sqrt(s2[max(self._batch - 1, 0)])"), CRASH),
    ("... and the check of the run gone: seen in the particles' weights", "t_noise", (ME, "math.sqrt(s2[self._batch])", "math.sqrt(s2[max(self._batch - 1, 0)])"), (ME, "    if used != ([", "    if False and used != ([")),
    ("the noise reaches the record and not the particles", "t_noise", (ME, "            rec = super().step_batch(X, Y, verbose=verbose)\n",
                                                                "            now, self.cfg.model.sigma_eps = self.cfg.model.sigma_eps, 0.05\n            rec = super().step_batch(X, Y, verbose=verbose)\n            self.cfg.model.sigma_eps = now\n")),
    ("the discrepancy keeps the noise its expert was born with", "t_noise", (ME, "                        e.delta_state.obs_noise_var = self.cfg.model.sigma_eps ** 2\n", "                        pass\n")),
    ("E's runs with A's noise", "t_noise", (ME, "        s2 = scales(under, st.batches) if s2 is None else s2\n", "        s2 = scales(EM.A, st.batches) if s2 is None else s2\n")),
    ("another floor of the noise", "t_noise", (ME, "prob.sigma_floor ** 2", "0.05 ** 2")),
    ("the smallest SSE is not divided by the rows", "t_noise", (ME, '.min(), len(b["y"]), 1,', ".min(), 1, 1,")),
    ("the jobs take A's noise for every emulator", "t_jobs", (RU, 'mine["s2"][A if e == AC else e]', 'mine["s2"][A]')),
    # ---- configurations and runs
    ("matched keeps the detector", "t_runs", (ME, '"matched": ("ours", "oracle", ADAPTIVE)', '"matched": ("ours", "detect", ADAPTIVE)'), CRASH),
    ("as published with our prior", "t_runs", (ME, '"published": ("paper", "detect", None)', '"published": ("ours", "detect", None)')),
    ("the fixed noise is 0.05", "t_runs", (ME, '"fixed": ("ours", "oracle", C.SIG)', '"fixed": ("ours", "oracle", None)')),
    ("another particle seed", "t_runs", (ME, "C.run_brpc(method, st.unit.particle, st,", "C.run_brpc(method, st.unit.particle + 1, st,"), CRASH),
    ("C-E's shortcut with its detector", "t_lean", (ME, 'method == "C-E" and restart == "oracle", log, has)', 'method == "C-E", log, has)')),
    ("C-E's shortcut for B-E and RRA", "t_lean", (ME, 'method == "C-E" and restart == "oracle", log, has)', 'restart == "oracle", log, has)')),
    ("the mass outside the prior instead of outside [1, 30]", "t_runs", (ME, "R.gt.theta_sd, EM.LOW, EM.HIGH)[:3]", 'R.gt.theta_sd, *C.PRIORS[prior_of(self)])[:3]'), (ME, "# ------------------------------------------------------------------------------------------------------------ one run\n", "prior_of = lambda _: 'paper'\n\n\n")),
    ("E meets the plant's responses without being asked", "t_runs", (ME, "    if not (st.real and isinstance(under, EM.Ensemble)):\n", "    if True:\n")),
    ("the freeze record's digests are not compared", "t_runs", (ME, "named.get(EM.N.name_of(n.kind, n.seed)) != n.digest", "False")),
    ("a development freeze record is enough", "t_runs", (ME, 'if f.get("development") is not False or f.get("name")', 'if f.get("name")')),
    # ---- the settings of the methods' own detectors, the projected targets, the change batches
    ("the settings do not reach the detector", "t_settings", (ME, "dict(m, **knobs) for name", "dict(m) for name"), CRASH),
    ("... and the check of the run gone: seen in what the detector had", "t_settings", (ME, "dict(m, **knobs) for name", "dict(m) for name"), (ME, "    if any(has[k] != v for k, v in knobs.items()):\n", "    if False:\n")),
    ("the runner keeps the settings after the run", "t_settings", (ME, "        C.method_meta = keep\n", "        pass\n")),
    ("hazard 1/20 as a constant one", "t_settings", (ME, '"lambda 20": (dict(hazard_lambda=20.0), None)', '"lambda 20": (dict(hazard_type="constant", hazard_lambda=20.0), None)')),
    ("the constant hazard is 1/200", "t_settings t_spec", (ME, 'CONSTANT = dict(hazard_type="constant", hazard_lambda=50.0)', 'CONSTANT = dict(hazard_type="constant", hazard_lambda=200.0)')),
    ("the \"constant\" hazard falls with the run length", "t_settings", (ME, 'CONSTANT = dict(hazard_type="constant", hazard_lambda=50.0)', 'CONSTANT = dict(hazard_type="geometric", hazard_lambda=50.0)')),
    ("margin 0 with the published cooldown", "t_settings t_spec", (ME, "dict(restart_margin=0.0, restart_cooldown=0)", "dict(restart_margin=0.0, restart_cooldown=10)")),
    ("threshold 0.10 with the published kappa", "t_settings t_spec", (ME, "threshold=0.10, kappa=0.10)", "threshold=0.10, kappa=0.25)")),
    ("the detectors' settings with the published prior", "t_settings", (ME, '    return "ours", "detect", noise, knobs\n', '    return "paper", "detect", noise, knobs\n')),
    ("prior [1, 30] with noise 0.10 runs with 0.05", "t_runs t_spec", (ME, '"prior fixed": ("ours", "detect", C.SIG)', '"prior fixed": ("ours", "detect", None)')),
    ("the detector with adaptive noise is told the boundaries", "t_runs", (ME, '"prior matched": ("ours", "detect", ADAPTIVE)', '"prior matched": ("ours", "oracle", ADAPTIVE)'), CRASH),
    ("a run on MODE0 looks for s13's record", "t_drift", (ME, '    if r["cell"] not in HELD or not st.real or st.unit.arm not in S.ARMS:\n        return 0\n    f = saved_file(r["method"], r["cell"], st.unit)\n',
                                                         '    f = saved_file(r["method"], r["cell"], st.unit)\n    if r["cell"] not in HELD or not st.real or st.unit.arm not in S.ARMS:\n        return 0\n'), CRASH),
    ("true boundaries are asked for on MODE0", "t_drift", (ME, '    if restart == "oracle" and not st.segments:\n', "    if False:\n")),
    ("the projected target with A's curve for every emulator", "t_targets", (ME, "curves(under, a, e.theta_s(m))", "curves(EM.A, a, e.theta_s(m))")),
    ("the projected target to 0.1 min", "t_targets", (ME, "out[str(L)] = best(np.clip(near + np.linspace(-0.1, 0.1, 201), lo, hi))", "out[str(L)] = near")),
    ("the projected target of all levels together", "t_targets", (ME, "a, b = x[level == L], y[level == L]", "a, b = x, y")),
    ("a restart just before the change answers it", "t_answers", (ME, '"at once" if a in at', '"at once" if a in at or a - 1 in at')),
    ("a restart in a later segment answers a change", "t_answers", (ME, "any(a < t < b for t in at)", "any(a < t for t in at)")),
    ("the stream's start is a change", "t_answers", (ME, "    for s in segments[1:]:\n        a, b", "    for s in segments:\n        a, b")),
    ("the error of the batch after the change", "t_answers", (ME, 'float(r["theta"][a] - truth[a])', 'float(r["theta"][a + 1] - truth[a + 1])')),
    # ---- the reproduction of s13
    ("nothing is compared with s13", "t_saved", (ME, '    bad = [k for k in ("theta", "sd", "restarts") if c[k] != r[k]]\n', "    bad = []\n")),
    ("only the estimates are compared with s13", "t_saved", (ME, 'for k in ("theta", "sd", "restarts") if c[k]', 'for k in ("theta",) if c[k]')),
    ("a run that s13 lacks is skipped", "t_saved", (ME, '        fail(f"s13 has no {f.name}")\n', "        return 0\n")),
    ("another stream is compared", "t_saved", (ME, 'if s["digest"] != C.digest(st) or c["seed"]', 'if c["seed"]')),
    # ---- alarms and replay
    ("the renewal of the discrepancy counts as an alarm", "t_alarms", (ME, '("full", "wcusum"), ("delta_only",)', '("full", "wcusum", "delta_only"), ()')),
    ("an unknown kind of restart passes", "t_alarms", (ME, "    if odd:\n", "    if False:\n")),
    ("alarms one batch late", "t_alarms", (ME, "return [int(t) for t, k", "return [int(t) + 1 for t, k")),
    ("alarms one batch early", "t_alarms", (ME, "return [int(t) for t, k", "return [int(t) - 1 for t, k")),
    ("a run without a detector has alarms", "t_alarms", (ME, '    if configuration(r["method"], r["cell"])[1] != "detect":\n', "    if False:\n")),
    ("the replay begins a segment one batch after the alarm", "t_alarms", (GR, "at = sorted({0, *map(int, alarms)})", "at = sorted({0, *(int(a) + 1 for a in alarms)})")),
    ("the first segment is lost", "t_alarms", (GR, "at = sorted({0, *map(int, alarms)})", "at = sorted({*map(int, alarms)} or {0})")),
    ("the replay of an ensemble with A's curves", "t_jobs", (RU, "A if e == AC else e                                  #", "A                                  #")),
    ("the replay of another run's alarms", "t_jobs", (RU, '(e, "prior")]', '(emus[0], "prior")]'), (RU, "at, who = M.alarms(r),", "at, who = M.alarms(next(q for q in runs if q[\"cell\"] == \"prior\"))[1:],")),
    # ---- our filters
    ("constant theta goes on over the changes", "t_ours", (GR, "(self.g.U if n == 1 else self.a)", "(self.g.U if n == 1 and tau == 0 else self.a)")),
    ("constant theta forgets the batches before", "t_ours", (GR, "(self.g.U if n == 1 else self.a)", "self.g.U")),
    ("the history goes in wherever the rule fires", "t_ours", (GR, "np.where(use, borrow, flat).tolist()", "borrow.tolist()")),
    ("the veto with A's evidence for every emulator", "t_ours", (GR, '[-math.inf if o["ev"] is None else o["ev"] for o in q]', '[-math.inf if o["ev"] is None else o["ev"] for o in (r["out"][names[0], "grid"] for r in rows)]')),
    ("our filters take E on the plant's responses without being asked", "t_ours", (GR, "        if v.real and emu.refitted and not F.frozen_in(freeze, emu):\n", "        if False:\n")),
    ("the grid's veto with the limit of the particles' evidence", "t_ours", (GR, "use = SC.A16.borrows(n, fired,", "use = S8.veto_choice(n, fired,")),
    ("the particles' veto with the limit 1/2", "t_ours", (GR, "use = S8.veto_choice(n, fired, [0.0 if o[\"ev\"] is None else o[\"ev\"] for o in q], seg)", "use = S8.veto_choice(n, fired, [0.0 if o[\"ev\"] is None else o[\"ev\"] - 1 / 6 for o in q], seg)")),
    ("the grid under the name of our filter", "t_ours", (GR, 'FILTERS = {"particles": "", "grid": " grid"}', 'FILTERS = {"grid": "", "particles": " grid"}')),
    ("our filter with A's network for every emulator", "t_ours", (GR, "PF.Arm(self.sh, k, self.nets[k], stream)", "PF.Arm(self.sh, A_, None, stream)"), (GR, "MEAN = F.STATS", 'A_ = "A"\nMEAN = F.STATS')),
    ("another particle seed for every emulator", "t_share_v517", (GR, "PF.Arm(self.sh, k, self.nets[k], stream)", "PF.Arm(self.sh, k, self.nets[k], (stream[0], stream[1] + self.names.index(k)))")),
    ("another particle seed for detected boundaries", "t_share_v517", (GR, "stream, arms = PF.key(v.part, v.seed, v.split, v.repetition if repetition is None else repetition), {}", "stream, arms = PF.key(v.part, v.seed, v.split, v.repetition + (not constant) * len(segments)), {}")),
    ("the repetitions are one and the same", "t_share_grid", (GR, "stream, arms = PF.key(v.part, v.seed, v.split, v.repetition if repetition is None else repetition), {}", "stream, arms = PF.key(v.part, v.seed, v.split), {}")),
    ("flat and veto with one particle seed on PAPER", "t_share_v517", (GR, "stream, arms = PF.key(v.part, v.seed, v.split, v.repetition if repetition is None else repetition), {}", "stream, arms = PF.key(v.part, v.seed, v.split, repetition or 0), {}")),
    # ---- no change point given
    ("free and free-q with one particle seed on MODE0", "t_free", (GR, "stream = PF.key(v.part, v.seed, v.split, v.repetition if repetition is None else repetition)\n", "stream = PF.key(v.part, v.seed, v.split, repetition or 0)\n")),
    ("free takes the widest step", "t_free", (GR, 'f"free{tail}": m[STEPS.index(None)].tolist()', 'f"free{tail}": m[2].tolist()')),
    ("free-q weighs its filters alike", "t_free", (GR, 'f"free-q{tail}": (w * m).sum(0).tolist()', 'f"free-q{tail}": m.mean(0).tolist()')),
    ("free-q's weights forget all but the last batch", "t_free", (GR, "a = np.cumsum(np.asarray(z, float), 1)", "a = np.asarray(z, float)")),
    ("free-q's weights without the current batch", "t_free", (GR, "a = np.cumsum(np.asarray(z, float), 1)", "a = np.cumsum(np.asarray(z, float), 1) - np.asarray(z, float)")),
    ("the grid's evidences pile up", "t_free", (GR, "            a = a - z[-1]                                # a law again: the next evidence is one step's\n", "")),
    ("the grid's step in the scaler's unit", "t_free", (GR, "if q is None else q / sh.prob.err_scale, sh.lik.h", "if q is None else q, sh.lik.h")),
    ("the particles' step in the scaler's unit", "t_free", (PA, "self.q = np.full(1, q / sh.prob.err_scale)", "self.q = np.full(1, q)")),
    ("a widest step of 1 min", "t_free t_spec", (GR, "STEPS = (0.05, None, 2.0)", "STEPS = (0.05, None, 1.0)")),
    ("the three filters of free-q draw the same numbers", "t_free", (PA, "run = Run(pf, [*stream, TAG, number])", "run = Run(pf, [*stream, TAG, 0])")),
    ("free with A's network for every emulator", "t_free", (GR, "PF.Whole(sh, k, self.nets[k], stream,", "PF.Whole(sh, k, None, stream,"), CRASH),
    ("free starts again at the stream's true changes", "t_free", (PA, "            if t:\n                run.next(t)\n", "            if t and t not in (10, 20, 30, 40, 50):\n                run.next(t)\n            elif t:\n                old, run = run.steps, Run(pf, [*stream, TAG, number, t]).first(t, None, A.W)\n                run.steps = [*old, *run.steps]\n")),
    ("the seconds of free-q are those of one filter", "t_free", (GR, '(f"free-q{tail}", sum(sec))', '(f"free-q{tail}", sec[1])')),
    # ---- the particle filter
    ("the redrawn particles without their weights: the model redraws a quarter", "t_share", (PA, "np.log((1.0 - self.h) / (1.0 - self.p)), np.log(self.h / self.p)", "0.0, 0.0")),
    ("... seen against the grid with unmarked changes", "t_share_grid", (PA, "np.log((1.0 - self.h) / (1.0 - self.p)), np.log(self.h / self.p)", "0.0, 0.0")),
    ("the weights the wrong way round", "t_share", (PA, "new[who], v[who] = lo + (hi - lo) * at[:, None], self.v[1]", "new[who], v[who] = lo + (hi - lo) * at[:, None], -self.v[1]")),
    ("the others keep weight 1", "t_share", (PA, "np.log((1.0 - self.h) / (1.0 - self.p)), np.log", "0.0, np.log")),
    ("the weights are missing in the evidence", "t_share", (PA, "        self.steps.append((BR.log_value(ll),))\n", "        self.steps.append((BR.log_value(ll - v),))\n")),
    ("the weights are missing in the query filter's posterior", "t_share", (PA, "        self.w = D.norm_w(ll)\n        return self", "        self.w = D.norm_w(ll - v)\n        return self")),
    ("the weights are missing in the history filter", "t_share", (PA, "F.append((th, D.norm_w(self.loglik(b, th) + v)))", "F.append((th, D.norm_w(self.loglik(b, th))))")),
    ("the smoother with the proposal's density", "t_share", (PA, "            T = self._transition(th, F[b + 1 - s][0])    # of the model: h, not p\n", "            self.h, keep = self.p, self.h\n            T = self._transition(th, F[b + 1 - s][0])\n            self.h = keep\n")),
    ("the stored laws are the filtered ones", "t_share", (PA, "            self.smo[b] = th, ws / ws.sum()\n", "            self.smo[b] = th, w\n")),
    ("half of the particles are redrawn", "t_spec", (PA, "M, SHARE = 1024, 0.25", "M, SHARE = 1024, 0.5")),
    ("2,048 particles", "t_spec", (PA, "M, SHARE = 1024, 0.25", "M, SHARE = 2048, 0.25")),
    ("the first particles are redrawn, not a random subset", "t_share", (PA, "rng.permutation(n)[:k]", "np.sort(rng.permutation(n))[:k]")),
    ("the redrawn places at random, without strata", "t_share", (PA, "(np.arange(k) + rng.random(k)) / max(k, 1)", "rng.random(k)")),
    ("the ancestors without their weights", "t_share", (PA, "th = th[self.ancestors(w, rng)]", "th = th[self.ancestors(np.full(len(w), 1 / len(w)), rng)]")),
    ("the draws in another order than v5.17's", "t_share_v517", (PA, "        u = rng.random((n, 1))                           # the order of the draws is v5.17's\n        k = int(math.floor(n * self.p + rng.random()))\n",
                                                                "        k = int(math.floor(n * self.p + rng.random()))\n        u = rng.random((n, 1))\n")),
    ("the particles' noise is A's for every emulator", "t_ours", (PA, "self.sh, self.net, self.s2, self.p = sh, net, sh.s2[name], float(share)", 'self.sh, self.net, self.s2, self.p = sh, net, sh.s2["A"], float(share)')),
    ("the borrowed prior without its flat quarter", "t_share_v517", (PA, "upto(int(tau), t, sel, A.W)", "upto(int(tau), t, sel, 0.0)")),
    ("the emulator's name is not compared with its network", "t_ours", (PA, "(net is not None and net.name != name)", "False")),
    ("the grid is not checked", "t_ours", (GR, "    if len(x) != 1201 or not all(np.array_equal", "    if False and not all(np.array_equal")),
    # ---- scores and aggregation
    ("10-30 min for the middle levels", "t_scores t_spec", (SC, "MIDDLE = (10, 25) ", "MIDDLE = (10, 30) ")),
    ("all runs in one mean, the stream seeds by their number of splits", "t_scores", (SC, "np.mean([np.mean(v) for v in by.values()])", "np.mean([x for v in by.values() for x in v])")),
    ("runs that are not the same are paired", "t_scores", (SC, "    if any(set(runs) != m for m in many):\n", "    if False:\n")),
    ("pairs in the order of a list, not by run", "t_scores", (SC, "(d[ONE] if set(d) == {ONE} else d[r]) for s, d in got)) for r in runs}", "(d[ONE] if set(d) == {ONE} else sorted(d.values())[runs.index(r)]) for s, d in got)) for r in runs}")),
    ("the SD over the ensembles with n", "t_scores", (SC, "sd=float(v.std(ddof=1))", "sd=float(v.std())")),
    ("the SD inside an ensemble of the first one alone", "t_scores", (SC, "for d in ds])))", "for d in ds[:1]])))")),
    ("gains with the other sign", "t_scores", (SC, "lambda e: [(1, law, A), (-1, law, e)]", "lambda e: [(-1, law, A), (1, law, e)]")),
    ("the interaction against the ensembles' own gap", "t_scores", (SC, "(-1, b, e), (-1, a, A), (1, b, A)]", "(-1, b, e), (-1, a, A), (1, a, A)]")),
    ("the recall part is veto - flat", "t_scores", (SC, '"recall": ("flat", "veto")}', '"recall": ("veto", "flat")}')),
    ("both orders begin with the boundaries", "t_scores", (SC, '"prior first": ("published", "prior",', '"prior first": ("published", "boundaries",'), CRASH),
    ("the crossed part with the other sign", "t_scores", (SC, "sign = dict(prior=1, both=-1, published=-1, boundaries=1)", "sign = dict(prior=-1, both=1, published=1, boundaries=-1)")),
    ("the reference is the grid minus the grid", "t_report", (SC, "difference=contrast(book, arm, lambda e: [(1, law, e), (-1, on_grid(law), e)]", "difference=contrast(book, arm, lambda e: [(1, on_grid(law), e), (-1, on_grid(law), e)]")),
    ("the grid in the place of our filter in the gaps", "t_report t_scores", (SC, 'PARTS = {"whole": ("{M} matched", "veto")', 'PARTS = {"whole": ("{M} matched", "veto grid")')),
    ("a bare majority of the ensembles decides on a direction", "t_scores", (SC, '"theirs larger" if v.mean() < 0 and (v < 0).sum() >= SC.needed(n)', '"theirs larger" if v.mean() < 0 and (v < 0).sum() > n / 2')),
    ("theirs and ours exchanged", "t_scores", (SC, 'return "theirs larger" if v.mean() < 0 and (v < 0)', 'return "theirs larger" if v.mean() > 0 and (v > 0)')),
    ("the direction without the mean", "t_scores", (SC, '"theirs larger" if v.mean() < 0 and (v < 0)', '"theirs larger" if (v < 0)')),
    ("missing runs are not noticed", "t_scores", (SC, "                if set(got) != runs or any(", "                if any(")),
    ("the method's own run against the known boundaries", "t_scores", (SC, '(1, f"{method} prior", e), (-1, f"{w} @{method}", e)]', '(1, f"{method} prior", e), (-1, w, e)]')),
    ("the masses' share without a limit", "t_scores", (SC, "(m > 0.01).mean()", "(m > 0.0).mean()")),
    ("by batch since the change with the stream's first segment", "t_scores", (SC, 'np.full(s["len"], 0) if i == 0 else', 'np.full(s["len"], 0) if False else')),
    ("the fourth batch and later without the fourth", "t_scores", (SC, 'np.minimum(np.arange(1, s["len"] + 1), 4)', 'np.minimum(np.arange(0, s["len"]), 4)')),
    ("the errors against the projected target are those against the true theta", "t_scores", (SC, "    d = np.asarray(theta, float) - np.asarray(target, float)\n    m = C.metrics(theta, target, segments)\n", "    d = np.asarray(theta, float) - np.asarray(truth, float)\n    m = C.metrics(theta, truth, segments)\n")),
    ("our particle filter against the grid without a limit", "t_nobody", (SC, "                if not abs(d) <= LIMIT:\n", "                if False:\n")),
    ("the limit in one direction", "t_nobody", (SC, "                if not abs(d) <= LIMIT:\n", "                if not d <= LIMIT:\n")),
    ("the limit for every single run", "t_nobody", (SC, '                d = mean(difference(book, arm, [(1, law, e), (-1, on_grid(law), e)], "rmse"))\n', '                d = max(difference(book, arm, [(1, law, e), (-1, on_grid(law), e)], "rmse").values(), key=abs)\n')),
    ("a limit of 0.05 min", "t_nobody t_spec", (SC, "LIMIT = 0.02 ", "LIMIT = 0.05 ")),
    ("numbers beyond the limit are shown and used", "t_nobody", (SC, "out[arm][law][e] = {r: {k: math.nan for k in v} for r, v in runs.items()}", "pass")),
    ("an outcome without the numbers it needs", "t_nobody", (SC, "    if not np.isfinite(v).all():\n", "    if False:\n")),
    ("the best setting without RRA", "t_nobody", (SC, "        for law in unaided(book, arm):\n", "        for law in (w for w in unaided(book, arm) if w[0] != \"R\" or w == \"RRA published\"):\n")),
    ("the best of the four cells alone", "t_nobody", (SC, '(*laws(M.OWN), *(f"{m} {c}" for m in M.METHODS for c in M.SETTINGS[m]))', "laws(M.OWN)")),
    ("the best setting by its best run", "t_nobody", (SC, 'rm[law] = float(np.mean([mean({r: v["rmse"] for r, v in book[arm][law][e].items()}) for e', 'rm[law] = float(np.mean([min(v["rmse"] for v in book[arm][law][e].values()) for e')),
    ("the worst setting is the best", "t_nobody", (SC, "g: min((w for w in rm if", "g: max((w for w in rm if")),
    ("every setting against ours on R4", "t_nobody t_report", (SC, "if arm in DIRECT else [])", "if True else [])")),
    ("the first batch's difference is that of the whole", "t_nobody", (SC, 'return dict({k: reference(book, arm, law, who, k) for k in', 'return dict({k: reference(book, arm, law, who, "rmse") for k in')),
    ("the change batches' shares of three cases", "t_answers", (SC, "share=len(e) / len(found) if found", "share=len(e) / 3 if found")),
    # ---- the report
    ("nothing is said of a particle filter that is not used", "t_report", (RE, '+ ".**", ""] if q["withheld"] else []', '+ ".**", ""] if False else []')),
    ("free-q's weights are called a likelihood's", "t_report", (RE, "so that evidence is a pseudo-likelihood score and", "so that evidence is a likelihood and")),
    ("nobody is told that the lowest favours the paper's methods", "t_report", (RE, "It is chosen on the scored rows, so it favours the \"\n", "It is chosen for the \"\n")),
    ("the drift is called the paper's main setting", "t_report", (RE, "\"MODE0\": \"the paper's drifting mode,", "\"MODE0\": \"the paper's main setting,")),
    ("the paper's methods are said to wait", "t_report", (RE, "They can restart in the batch that raises the alarm, and then estimate it from the prior and this batch alone;", "They can restart in the batch that raises the alarm, but have to wait one batch;")),
    ("the paper's published numbers beside E", "t_text", (RE, 'for m in M.METHODS)}." if who == A else "")', 'for m in M.METHODS)}." if True else "")')),
    ("the lowest of A in every column", "t_report t_text", (RE, '{k: n["best"][k]["all"] for k in who})]]', '{k: n["best"][A]["all"] for k in who})]]')),
    ("the published settings against ours on R4 in the sentences", "t_report", (RE, '            if arm in X.DIRECT else "") + f"Lowest', '            if True else "") + f"Lowest')),
    ("the projected table holds the errors to the true theta", "t_report", (RE, 'pair(v[w][f"projected {k}"], bool(es))', "pair(v[w][k], bool(es))")),
    ("the change batches' MAE under RMSE's name", "t_report", (RE, "f\"{100 * x['share']:.0f}\", f(x[\"rmse\"])", "f\"{100 * x['share']:.0f}\", f(x[\"mae\"])")),
    ("the first batch's column of the reference holds the whole's difference", "t_report", (RE, 'f(t["distance"]["each"][A]), g(one["difference"]["each"][A])', 'f(t["distance"]["each"][A]), g(x["difference"]["each"][A])')),
    ("RRA's Table 1 is not mentioned", "t_report", (RE, '" **RRA\'s Table 1 mean is not reproduced.**"', '""')),
    ("the caveat on the experts' masses is gone", "t_report", (RE, 'L += [f"- {C.MASSNOTE}", ', "L += [")),
    ("a development run is not marked", "t_report t_text", (RE, 'v5.21\'s ensembles.**", ""] * dev', 'v5.21\'s ensembles.**", ""] * False')),
    ("no table marks who is told the change points", "t_text t_report", (RE, 'return (law if law in X.OURS or law in X.FREE else law.replace(" ", ", ", 1)) + f", {TOLD}" * X.told(law)', 'return law if law in X.OURS or law in X.FREE else law.replace(" ", ", ", 1)')),
    ("a cell that is told the change points is not marked", "t_text t_report", (RE, '"both": f"{TOLD}, prior [1, 30], noise 0.05"', '"both": "true boundaries, prior [1, 30], noise 0.05"')),
    ("ours with known change points is not marked", "t_text t_report", (RE, '"veto": f"ours, veto (recall), {TOLD}"', '"veto": "ours, veto (recall)"')),
    ("every configuration beside ours on R4", "t_text t_report", (RE, "(arm in X.DIRECT or w in low(q))]", "True]")),
    ("the other configurations are in no table", "t_text t_report", (RE, 'return ["## The other configurations with their own detectors"', 'return [] and ["## The other configurations with their own detectors"')),
    ("the lowest of R4 stands among the others too", "t_text t_report", (RE, "if w in v and w not in low(r[arm])]", "if w in v]")),
    ("Ac - A comes after the verdicts", "t_text", (RE, '*warning(dev), *clipping(r), "## What this is"', '*warning(dev), "## What this is"'), (RE, "*verdicts(r, five, early, verdict)]\n", "*verdicts(r, five, early, verdict), *clipping(r)]\n")),
    ("A - Ac under the name of Ac - A", "t_text", (RE, 'return x["each"].get(AC, math.nan) - x["each"].get(A, math.nan)', 'return x["each"].get(A, math.nan) - x["each"].get(AC, math.nan)')),
    ("stages 1 and 2 speak of recall", "t_text", (RE, "       *(f\"- {v}\" for v in RULES), f\"- {seconds(more)}\", \"\", *verdicts(", "       *(f\"- {v}\" for v in RULES), f\"- {NO_EVIDENCE}\", f\"- {seconds(more)}\", \"\", *verdicts(")),
    ("PAPER's standard error without its warning", "t_text", (RE, '" (particle noise only: one physical stream)" * (arm == S.PAPER)', '"" * (arm == S.PAPER)')),
    ("clear without the words on these rows", "t_text", (RE, "{' on these rows' * (q['word'] in (X.OURS_CLEAR, X.THEIRS_CLEAR))}", "")),
    ("the whole gap is called recall again", "t_report t_rule", (SC, "a better emulator helps ours more than this method of theirs", "a better emulator raises the advantage of recall")),
    ("the filter part takes the place of the whole gap in the sentence", "t_report", (RE, "{X.sentence(q['whole'])}", "{X.sentence(q['filter'])}")),
    ("widens the advantage, whoever is ahead", "t_report", (SC, 'q["label"], q["gap"]["each"][A] > 0 and q["gap"]["E"]["mean"] > 0', 'q["label"], True')),
    ("... ahead under A is enough", "t_report", (SC, '> 0 and q["gap"]["E"]["mean"] > 0', "> 0")),
    ("A's column holds Ac", "t_report", (RE, '[names(w), f(v["each"][A]), f(v["each"][AC]), f(v["E"]["mean"]), f(v["E"]["sd"])', '[names(w), f(v["each"][AC]), f(v["each"][AC]), f(v["E"]["mean"]), f(v["E"]["sd"])')),
    ("the interaction column holds the gap", "t_report", (RE, 'spread(v["gap"]["E"], True), spread(v["interaction"]["E"], True),', 'spread(v["gap"]["E"], True), spread(v["gap"]["E"], True),')),
    ("the replay's columns hold ours with known boundaries", "t_report", (RE, 'f"flat @{m}", f"veto @{m}", "flat", "veto")), g(get(', '"flat", "veto", "flat", "veto")), g(get(')),
    ("the grid's column holds the particles", "t_report", (RE, 'f(x["grid"]["each"][A]), g(x["difference"]["each"][A]), f(t["distance"]', 'f(x["grid"]["each"][A] + x["difference"]["each"][A]), g(x["difference"]["each"][A]), f(t["distance"]')),
    ("the report does not say what our filter is", "t_report", (RE, "one on every redraw, the same under every emulator", "the same under every emulator")),
    ("differences of exactly 0 count as below 0", "t_report", (RE, "ahead(v['interaction']['E'], 'below')", "f\"{v['interaction']['E']['n'] - v['interaction']['E']['above']} of {v['interaction']['E']['n']}\"")),
    ("the endpoints' mean over all ensembles under the name of the five", "t_report", (RE, 'f(sum(v["each"][e] for e in five) / len(five))', 'f(v["E"]["mean"])')),
    ("the steps of the first order under both names", "t_report", (RE, 'for s in (c[order] if order == "boundaries first" else c[order][:2])]', 'for s in (c[order] if order == "boundaries first" else c["boundaries first"][:2])]')),
    # ---- the runner
    ("every fifth ensemble", "t_design t_spec", (SG, "EVERY = 4 ", "EVERY = 5 ")),
    ("the endpoints with five ensembles alone", "t_design", (SG, 'if part == "ends" else five\n', "if False else five\n")),
    ("the other cells with all twenty", "t_design", (SG, 'if part == "ends" else five\n', "if True else five\n")),
    ("the endpoints last", "t_design", (SG, 'PARTS = ("ours", "ends", "settings", "drift", "cells", "summary")', 'PARTS = ("ours", "cells", "settings", "drift", "ends", "summary")')),
    ("the detectors' settings without Ac", "t_design", (SG, "ensembles=None, settings=(A, AC)", "ensembles=None, settings=(A,)")),
    ("the detectors' settings in stage 2 too", "t_design", (SG, 'ensembles="five", settings=()', 'ensembles="five", settings=(A, AC)')),
    ("stage 2 with ten particle seeds", "t_launch", (SG, 'particles=3, ensembles="five"', 'particles=10, ensembles="five"')),
    ("... seen against the specification", "t_spec", (SG, 'particles=3, ensembles="five"', 'particles=10, ensembles="five"')),
    ("stage 2 with all ensembles", "t_launch", (RU, 'ens[::EVERY] if has["ensembles"] == "five" else ens\n', "ens\n")),
    ("stages 1 and 2 with both splits of a stream seed", "t_launch", (SG, 'FIRST = {"P20": 1, "R4": 1,', 'FIRST = {"P20": 2, "R4": 2,')),
    ("... seen against the specification", "t_spec", (SG, 'FIRST = {"P20": 1, "R4": 1,', 'FIRST = {"P20": 2, "R4": 2,')),
    ("the matched endpoint runs in stages 1 and 2", "t_design t_jobs", (SG, "ends=ENDS if stage in RUN else M.ENDPOINTS", "ends=M.ENDPOINTS")),
    ("the cells that are told the change points run in stages 1 and 2", "t_design t_jobs", (SG, "cells=REST if stage in RUN else M.OTHERS", "cells=M.OTHERS")),
    ("one of the three other cells is left out of the stages", "t_design", (SG, 'REST = ("published",), ("prior", "prior fixed", "prior matched")', 'REST = ("published",), ("prior", "prior matched")')),
    ("... seen against the specification", "t_spec", (SG, 'REST = ("published",), ("prior", "prior fixed", "prior matched")', 'REST = ("published",), ("prior", "prior matched")')),
    ("the drift part on every stream", "t_design", (SG, '(u.arm == S.DRIFT) == (part == "drift")', 'True')),
    ("the drift with other cells", "t_design", (SG, "drift=M.DRIFTING,", 'drift=("published", "prior matched"),')),
    ("the summary asks for one run of ours on PAPER", "t_design", (SU, "w: {e: runs if w in X.OURS[:2] else one for e in ens}", "w: {e: one for e in ens}")),
    ("the study does not wait for v5.21", "t_launch", (RU, "        over(ROOT / R.FOLDERS[0])\n", "")),
    ("v5.21's record without its text is enough", "t_launch", (RU, 'for f in ("report.json", "report.md") if', 'for f in ("report.json",) if')),
    ("the study takes settings", "t_launch", (RU, 'if set(given) != {"stage"} or stage not in G.RUN:', "if stage not in G.RUN:")),
    ("the study takes stage 3", "t_launch", (RU, 'if set(given) != {"stage"} or stage not in G.RUN:', 'if set(given) != {"stage"}:')),
    ("a stage of the study writes into the other's folder", "t_launch", (RU, 'if os.path.realpath(out) != os.path.realpath(ROOT / DIR / f"stage{stage}"):', 'if os.path.realpath(out) not in [os.path.realpath(ROOT / DIR / f"stage{k}") for k in G.RUN]:')),
    ("a development launch with streams meets the plant's responses", "t_launch", (RU, "return dict(stage=stage, plant=plant,", "return dict(stage=stage, plant=True,")),
    ("networks and --plant together", "t_launch", (RU, 'plant == bool(given.get("streams")) or (plant and nets) or', 'plant == bool(given.get("streams")) or')),
    ("a stage that needs ensembles starts without them", "t_launch", (RU, ' or not (plant or nets or has["ensembles"] is None)):', "):")),
    ("a development run writes into a study's folder", "t_launch", (RU, "        if inside:\n", "        if False:\n")),
    ("the study runs from files that are not committed", "t_launch", (RU, "    bad = R.uncommitted(ROOT, COMMITTED)\n", "    bad = []\n")),
    ("s13's records are not in the manifest", "t_manifest", (RU, "dict(R.data(), **{S13: saved()})", "R.data()")),
    ("a job does not compare the manifest", "t_manifest", (RU, '    diff = R.changed(m, now) or ["key"] * (m["key"] != now["key"])\n', "    diff = []\n")),
    ("a module of the package is not in the manifest", "t_manifest", (RU, 'OWN = ("emulators", "streams", "methods", "particles",', 'OWN = ("emulators", "streams", "methods",')),
    # ---- change points and random numbers of a run (the review's faults)
    ("a run of a detector's setting is given the true change points", "t_settings", (ME, "    r = C.run_brpc(method, st.unit.particle, st, prior, restart,", '    r = C.run_brpc(method, st.unit.particle, st, prior, restart if cell in CELLS else "oracle",'), CRASH),
    ("... and nothing at the job stops it", "t_runs", (ME, "    told(cell, r, st)\n", "")),
    ("a cell that is told the change points may miss one", "t_runs", (ME, "if given != ([int", "if not set(given) <= set([int"), (ME, "(cell in TOLD and len(given) != len(r[\"restarts\"]))", "False")),
    ("a cell that is told the change points may restart elsewhere too", "t_runs", (ME, "(cell in TOLD and len(given) != len(r[\"restarts\"]))", "False")),
    ("the paper's methods on a redraw get the particle seed of the stream seed's first split", "t_runs", (ME, "    r = C.run_brpc(method, st.unit.particle, st, prior, restart,", "    r = C.run_brpc(method, st.unit.particle if st.unit.arm in S.ONCE else st.unit.particle - st.unit.particle % 10, st, prior, restart,"), CRASH),
    ("... and the job does not see it", "t_runs", (ME, '    if r["seed"] != (', '    if False and r["seed"] != (')),
    ("free and free-q with repetition 0 on every particle seed", "t_jobs", (RU, "free=ours.free([A, *five])", "free=ours.free([A, *five], repetition=0)")),
    ("ours with their alarms with repetition 0 on every particle seed", "t_jobs", (RU, "constant=False, only=[who])[who]))", "constant=False, only=[who], repetition=0)[who]))")),
    ("two particle seeds with the same estimates pass the summary", "t_gather", (SU, "tuple(theta)), run) != run:", "tuple(theta)), run) is None:")),
    ("our filter's random numbers do not depend on the split", "t_design", (PA, 'f"{part} {split} particles {repetition}"', 'f"{part} particles {repetition}"')),
    ("the change batches of A are pooled under E's name too", "t_answers", (SC, '.setdefault(e if e in (A, AC) else "E", []).extend(v)\n', '.setdefault(e if e in (A, AC) else "E", []).extend(v)\n        if e == A:\n            res[a][law].setdefault("E", []).extend(v)\n')),
    ("the mean over runs weighs the stream seed 1080 double", "t_scores", (SC, "return float(np.mean([np.mean(v) for v in by.values()]))", "return float(np.mean([np.mean(v) for v in by.values()] + [np.mean(v) for k, v in by.items() if k == 1080]))")),
    ("our filters are told the change points in stages 1 and 2", "t_jobs", (RU, 'known = m["seeds"]["stage"] == 3 and not drift', "known = not drift")),
    ("the alarms are replayed in stages 1 and 2", "t_jobs", (RU, 'if part == "cells" and m["seeds"]["stage"] == 3:', 'if part == "cells":')),
    # ---- the rule of the fourth amendment
    ("clear with one run on the other side", "t_rule", (SC, "side == len(v) and abs(m)", "side >= len(v) - 1 and abs(m)")),
    ("clear whatever the standard error", "t_rule", (SC, 'side == len(v) and abs(m) >= RULE["errors"] * se:', "side == len(v):")),
    ("clear from 0.02 min on", "t_rule", (SC, "RULE = dict(least=0.05,", "RULE = dict(least=0.02,")),
    ("... seen against the specification", "t_spec", (SC, "RULE = dict(least=0.05,", "RULE = dict(least=0.02,")),
    ("level however wide the standard error", "t_rule", (SC, 'abs(m) <= RULE["level"] and RULE["errors"] * se <= RULE["narrow"]:', 'abs(m) <= RULE["level"]:')),
    ("a verdict on numbers that are not to be used", "t_rule", (SC, "    if np.isfinite(v).all() and len(v) > 1:\n        if abs(m)", "    v = np.nan_to_num(v, nan=1.0)\n    m = float(np.mean(v)) if not math.isfinite(m) else m\n    se = float(v.std(ddof=1) / np.sqrt(len(v))) if len(v) > 1 else math.nan\n    side = int((np.sign(v) == np.sign(m)).sum())\n    if len(v) > 1:\n        if abs(m)")),
    ("the standard error over n", "t_rule", (SC, "se = float(v.std(ddof=1) / np.sqrt(len(v)))", "se = float(v.std() / np.sqrt(len(v)))")),
    ("theirs clear is ours", "t_rule", (SC, "word = OURS_CLEAR if m > 0 else THEIRS_CLEAR", "word = OURS_CLEAR")),
    ("D has the other sign", "t_rule", (SC, 'difference(book, arm, [(1, law, e), (-1, ours, e)], "rmse") for e in (five if who == "E" else [who])}', 'difference(book, arm, [(-1, law, e), (1, ours, e)], "rmse") for e in (five if who == "E" else [who])}')),
    ("clear overall on two of the three streams", "t_rule", (SC, 'if all(q["word"] == word and q["on"] >= SC.needed(q["of"]) for _, _, q in found):', 'if sum(q["word"] == word and q["on"] >= SC.needed(q["of"]) for _, _, q in found) >= 4:')),
    ("clear overall with three of five ensembles", "t_rule", (SC, 'q["on"] >= SC.needed(q["of"])', 'q["on"] >= SC.needed(q["of"]) - 1')),
    ("clear overall under A alone", "t_rule", (SC, 'for t, q in ((f"{arm} under A", a[arm]), (f"{arm} under E", e[arm]))]', 'for t, q in ((f"{arm} under A", a[arm]),)]')),
    ("clear overall without a stream that did not run", "t_rule", (SC, 'why = [f"{arm} did not run" for arm in S.HEADLINE if arm not in a or arm not in e]', "why = []\n    a, e = {k: a.get(k, next(iter(a.values()))) for k in S.HEADLINE}, {k: e.get(k, next(iter(e.values()))) for k in S.HEADLINE}")),
    ("the lowest of B-E's configurations stands for the lowest of all", "t_text", (SC, 'paired(book, arm, top["all"], "free", who, five), law=top["all"]', 'paired(book, arm, top["B-E"], "free", who, five), law=top["B-E"]')),
    ("the overall verdict from stage 2's own A", "t_stages", (SU, 'for a, q in early["results"].items() if a != S.DRIFT}', "for a, q in r.items() if a != S.DRIFT}")),
    ("a verdict overall in stage 1", "t_stages", (SU, "verdict=clean(verdict)", 'verdict=clean(verdict or X.overall(*[{a: q["verdicts"][A] for a, q in r.items() if a != S.DRIFT}] * 2))')),
    ("stage 2 does not compare its A runs with stage 1's", "t_stages", (SU, "                    if old is None or any(", "                    if False and any(")),
    ("... Ac's are not compared", "t_stages", (SU, "for e in (e for e in (A, AC) if e in emus):", "for e in (A,):")),
    # ---- stage after stage, and the summary's own key
    ("stage 2 does not wait for stage 1", "t_stages", (RU, "    stage_before(out, m[\"seeds\"], real)\n", "")),
    ("stage 2 starts beside an unfinished stage 1", "t_stages", (RU, "    if miss:\n        fail(f\"stage 2 comes after stage 1, which", "    if False:\n        fail(f\"stage 2 comes after stage 1, which")),
    ("stage 2 starts beside a stage 1 on other streams", "t_stages", (RU, ' or not {tuple(u) for u in plan["units"]} <= {tuple(u) for u in one["units"]}:', ":")),
    ("scores.py is in the key of the runs", "t_stages", (RU, 'OWN = ("emulators", "streams",', 'OWN = ("scores", "emulators", "streams",')),
    ("a job of a run imports the summary's files", "t_stages", (RU, "from . import streams as S\n", "from . import streams as S\nfrom . import summary as _\n")),
    ("the summary does not say which code made it", "t_stages", (SU, "    rec = dict(made_by=by_, stage", "    rec = dict(made_by={}, stage")),
    ("... its text neither", "t_stages", (SU, '", ".join(f"{f} {v[:12]}" for f, v in by_["code"].items())', '"code"')),
    ("another code of stage 1's text is not said", "t_stages", (SU, '* (not early["same_code"])', "* False")),
    ("records of another launch are read", "t_jobs", (SG, '    if bad:\n        fail(f"{name}.json is not that job', '    if False:\n        fail(f"{name}.json is not that job')),
    ("records of another stream are read", "t_jobs", (SU, '        if bad:\n            fail(f"{name} is not on its stream', '        if False:\n            fail(f"{name} is not on its stream')),
    ("a matched run with another noise is read", "t_jobs", (SU, 'if noise == M.ADAPTIVE and q["noise"] !=', 'if False and q["noise"] !=')),
    ("... only the endpoint's noise is compared", "t_jobs", (SU, 'if noise == M.ADAPTIVE and q["noise"] !=', 'if q["cell"] == "matched" and q["noise"] !=')),
    ("the projected targets of the jobs are A's for every emulator", "t_jobs", (RU, "M.targets(sets.get(e, e), st) for e in ours.names", "M.targets(A, st) for e in ours.names")),
    ("the summary scores every emulator against A's projected targets", "t_jobs", (SU, '["targets"].get(A if e == AC else e, {})', '["targets"].get(A, {})')),
    ("free with all ensembles", "t_jobs", (RU, "free=ours.free([A, *five])", "free=ours.free()")),
    ("particle seeds of one stream may have other grids, noise and targets", "t_gather", (SU, "        if mine.setdefault(u.stream, one) != one:\n", "        if mine.setdefault(u.stream, one) is None:\n")),
    ("the distance of our filter from another law's grid", "t_gather", (SU, "np.subtract(got[law], got[X.on_grid(law)])", 'np.subtract(got[law], got[X.on_grid(law).replace("veto", "flat").replace("free-q", "free")])')),
    ("the stream's start is counted among the alarms", "t_gather", (SU, "[t for t in M.alarms(q) if t > 0]", "[t for t in M.alarms(q)]")),
    ("a record with other runs than its name's is read", "t_jobs", (SU, '            if [(q["emulator"], q["cell"], q["method"]) for q in r["runs"]] !=', '            if False and [(q["emulator"], q["cell"], q["method"]) for q in r["runs"]] !=')),
    ("our filters' record of the first particle seed for every run on PAPER", "t_gather", (SU, '        r = check(f"ours_{u.name}", u)\n', '        r = check(f"ours_{next(w for w in units(plan) if w.stream == u.stream).name}", u)\n'), CRASH),
    ("the replays of the grid are lost", "t_gather", (SC, 'REPLAYED = ("flat", "veto", *GRID)', 'REPLAYED = ("flat", "veto")'), CRASH),
    ("ours under Ac is missing", "t_jobs", (SU, "for who in (e, *([AC] if e == A and not tail else [])):", "for who in (e,):"), CRASH),
    ("A's runs are not held against s13", "t_jobs", (RU, "            if e == A:\n                same += M.same_as_saved(r, st)\n", "")),
    ("the endpoints of Ac without its own runs", "t_jobs", (RU, "under, s2 = sets.get(e, e),", "under, s2 = sets.get(e, A),"), CRASH),
    ("a part starts before the one before has ended", "t_jobs", (RU, '    if miss:\n        fail(f"{part} comes after', '    if False:\n        fail(f"{part} comes after')),
    ("a method's job on another stream than our filters' job", "t_jobs", (RU, '    if mine["digest"] != C.digest(st):\n', "    if False:\n")),
    # ---- the specification and the launcher
    ("another step size in the second amendment", "t_spec", (SP, "q = 0.05, 0.4833 and", "q = 0.10, 0.4833 and")),
    ("another limit in the third amendment", "t_spec", (SP, "mean RMSE (limit 0.02 min)", "mean RMSE (limit 0.05 min)")),
    ("another constant hazard in the third amendment", "t_spec", (SP, "a constant hazard of 0.02 per", "a constant hazard of 0.05 per")),
    ("other particle seeds of ours in the third amendment", "t_spec", (SP, "run with particle seeds 0-9", "run with particle seeds 0-4")),
    ("another threshold in the second amendment", "t_spec", (SP, "with threshold 0.10 and kappa 0.10", "with threshold 0.15 and kappa 0.10")),
    ("another number of splits in the specification", "t_spec", (SP, "six splits each for R4 and P20", "five splits each for R4 and P20")),
    ("other ensembles in the specification", "t_spec", (SP, "(1, 5, 9, 13, 17)", "(1, 5, 9, 13, 18)")),
    ("another share of redraws in the specification", "t_spec", (SP, "a fixed share p = 0.25 of", "a fixed share p = 0.50 of")),
    ("another floor in the specification", "t_spec", (SP, "s_t^2 = max(0.10^2,", "s_t^2 = max(0.05^2,")),
    ("the launcher: the next part starts although a job is missing", "t_launcher", (LA, '  [ $missing -eq 0 ] || { echo "ALLDONE $(date)" >> "$LOG"; exit 1; }\n', "")),
    ("the launcher: the study's jobs without --study", "t_launcher", (LA, "KIND=--study;", 'KIND="";')),
    ("the launcher: finished jobs run again", "t_launcher", (LA, '  there "$2" && exit 0\n', "")),
    ("the launcher: a summary without its text has ended", "t_launcher", (LA, '&& { [ "$1" != summary ] || [ -s "$O/tables.md" ]; }; }', "; }")),
    ("the launcher: half a development launch", "t_launcher", (LA, 'else stop "a development run needs', 'else KIND=--study; LOG=/dev/null; echo "a development run needs')),
    ("the launcher: eight workers", "t_launcher", (LA, "WORKERS=${BRPC_V522_WORKERS:-6}", "WORKERS=${BRPC_V522_WORKERS:-8}")),
    ("the launcher: the other cells before the endpoints", "t_launcher", (LA, "for part in ours ends settings drift cells summary; do", "for part in ours cells settings drift ends summary; do")),
    ("the launcher: a part without jobs ends the launch", "t_launcher", (LA, '  [ -n "$JOBS" ] || continue ', '  [ -n "$JOBS" ] || exit 1 ')),
    ("the launcher: a part whose jobs cannot be asked for is passed over", "t_launcher", (LA, ' || { echo "MISSING the jobs of $part" >> "$LOG"; echo "ALLDONE $(date)" >> "$LOG"; exit 1; }\n', "\n")),
    ("the launcher: a refused manifest does not stop it", "t_launcher", (LA, '  stop "the settings, the folder,', '  echo "the settings, the folder,')),
]


def copy(to: Path) -> None:
    """A copy with the files of this version as files of its own and links to everything else."""
    (to / P).mkdir(parents=True)
    for f in (ROOT / P).glob("*.py"):
        shutil.copy(f, to / P / f.name)
    for f in (LA, SP):
        (to / f).parent.mkdir(parents=True)
        shutil.copy(ROOT / f, to / f)
    rest = [*(p for p in (ROOT / "tools").iterdir() if p.name not in ("recall_compare", "__pycache__")), *(p for p in (ROOT / "figs/recall").iterdir() if p.name != "logs"), *(p for p in (ROOT / "figs/recall/logs").glob("*.sh") if p.name != Path(LA).name),
            *(ROOT / f for f in ("calib", "physical_data.csv", "factory_aggregated.npz", "nn_std.bundle.joblib", "docs/notes/v521_spec.md", "docs/notes/v521_companion_spec.md"))]
    for p in rest:
        (to / p.relative_to(ROOT)).symlink_to(p)


def look(root: Path, edits) -> list:
    """The edits whose text is not there exactly once, or whose file is not the copy's own."""
    return [f"{f}: {(root / f).read_text(encoding='utf-8').count(old)} times: {old[:90]!r}" for f, old, new in edits
            if old == new or (root / f).read_text(encoding="utf-8").count(old) != 1 or not (root / f).resolve().is_relative_to(root)]


def check(root: Path, tests: str, standins: str) -> tuple:
    """(kind: passed, failed, crashed or hangs; the words) of the checks on a copy, which comes first on the path."""
    env = {k: v for k, v in os.environ.items() if not k.startswith(("BRPC_", "PYTHONPATH"))}
    try:
        r = subprocess.run([sys.executable, "-W", "ignore", "-m", "tools.recall_compare.test_v522", *tests.split()], cwd=root, capture_output=True, text=True,
                           timeout=600 + 600 * len(tests.split()), env=dict(env, OMP_NUM_THREADS="1", PYTHONDONTWRITEBYTECODE="1", PYTHONPATH=str(ROOT), BRPC_V522_STANDINS=standins))
    except subprocess.TimeoutExpired:
        return "hangs", ""
    said = [v[6:] for v in r.stdout.splitlines() if v.startswith("FAIL")]
    if r.returncode == 0:
        return "passed", ""
    return ("failed", said[0]) if said else ("crashed", (r.stderr.strip().splitlines() or ["no words"])[-1])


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
        nets = os.environ.get("BRPC_V522_STANDINS")
        if not nets:
            nets = str(home / "standins")
            Path(nets).mkdir()
            for a in (("manifest", "--ensembles", "9450", "9455", "--streams", "9550", "--splits", "1"), ("run", "fit_9450"), ("run", "fit_9455"), ("run", "freeze")):
                subprocess.run([sys.executable, "-W", "ignore", "-m", "tools.recall_nine.run_v521", *a, "--out", nets], check=True, capture_output=True, cwd=ROOT)
        every = sorted({t for _, _, tests, *_ in todo for t in tests.split()})
        kind, words = check(home / "clean", " ".join(every), nets)
        print(f"the unchanged copy, {' '.join(every)}: {kind} {words}", flush=True)
        if kind != "passed":
            return 1
        for k, what, tests, *edits in todo:
            root, stops = home / f"f{k}", edits[-1] == CRASH
            copy(root)
            for f, old, new in (e for e in edits if e != CRASH):
                (root / f).write_text((root / f).read_text(encoding="utf-8").replace(old, new), encoding="utf-8")
            kind, words = check(root, tests, nets)
            caught = kind == "failed" or (stops and kind == "crashed")
            bad += [k] * (not caught)
            print(f"{'caught' if caught else 'NOT CAUGHT':10s} {k:3d} {what}  [{tests}: {kind}] {words[:170]}", flush=True)
            shutil.rmtree(root)
    print(f"{len(todo) - len(bad)} of {len(todo)} faults caught ({time.perf_counter() - t0:.0f} s)" + f"; NOT caught: {bad}" * bool(bad))
    return int(bool(bad))


if __name__ == "__main__":
    sys.exit(main())
