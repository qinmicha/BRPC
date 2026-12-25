"""Faults injected on purpose into v5.24, stage 1: every one of them must make a check of test_v524.py fail.  Run from the repository root:

    python -m tools.recall_multi.faults_v524 [number ... | from-to]

As tools/recall_nine/faults_v521.py: a fault is one or more edits of a temporary copy of this package, of the launcher and of the specification; before an edit its text must
occur exactly once in its file (all of them are looked up first, before any check runs).  calib/ is a link to the repository's, and no edited file may be one.  The named
checks then run on the copy, one process at a time, and one of them has to fail with its own words, not by a crash (a crash is shown as one and counts as not caught unless
the fault says so).  Before the faults the unchanged copy has to pass every check that is named.  Development seeds only, as in the checks."""
from __future__ import annotations

import os
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
P, SP, LA = "tools/recall_multi/", "docs/notes/v524_spec.md", "figs/recall/logs/s24_v524_run.sh"
LINKS = ("calib", ".venv")
MO, ST, JU, EX, FI, RV, AR, SC, RE, RP, RU, IN = (f"{P}{f}.py" for f in ("model", "streams", "jump", "exact", "filters", "review_arms", "arms", "scores", "readings", "report", "run_v524",
                                                                              "integrals"))
CRASH = "stops by itself"                                # the code notices the fault before a check does

# (what, checks, edits (file, old, new) ..[, CRASH])
FAULTS = [
    # ---- model
    ("the small motion is not truncated, only clipped", "t_draws", (MO, "ndtri(a + rng.random(th.shape) * (b - a))", "rng.standard_normal(th.shape)")),
    ("multinomial ancestors", "t_draws", (MO, "(rng.random() + np.arange(n)) / n * c[-1]", "rng.random(n) * c[-1]")),
    ("Jacobian without the slope of the mean term", "t_family", (MO, "return out + (self.ci * self.n_k * slope)[:, None, :]", "return out")),
    ("the likelihood has noise 0.2 in every batch", "t_family", (MO, "return -0.5 * (r * r).sum(1, dtype=np.float64) / self.st.s2[t]", "return -0.5 * (r * r).sum(1, dtype=np.float64) / 0.04")),
    ("a profile's own coordinate is not taken out", "t_family", (MO, "r = rest + own[:, k]", "r = rest")),
    ("Jacobian calls are not counted", "t_cost", (MO, '        self.count(t, "jacobian", len(th))\n', "")),
    ("the calls that additivity saves are not counted", "t_cost", (MO, '("general", len(centres) * d * cells)', '("general", 0)')),
    ("the noise rule's search is not counted", "t_cost", (MO, '        self.n[:, self.COSTS.index("search")] = st.searched\n', "")),
    # ---- streams
    ("a near-return is cut off at the box, not reversed", "t_streams", (ST, "return np.where((new < 0.0) | (new > 3.0), th - near * sign, new)", "return np.clip(new, 0.0, 3.0)")),
    ("N is a stream of its own", "t_streams", (ST, 'base = "S" if family == "N" else family', "base = family")),
    ("N is not shifted", "t_streams", (ST, "th + near * sign\n", "th.copy()\n")),
    ("a regime may come twice in a row", "t_streams", (ST, "if (np.diff(order) != 0).all():", "if True:")),
    ("D without the noise rule", "t_streams", (ST, "return max(noise ** 2, min_sse(fam, X, y) / len(y))", "return noise ** 2")),
    ("D's noise scale is that of the whole stream", "t_streams", (ST, "    return Stream(family, int(seed), fam,", "    s2 = np.full(T, s2.mean())\n    return Stream(family, int(seed), fam,")),
    ("D's responses come from the simulator", "t_streams", (ST, "if phis else fam.ysim(X[t], theta[t])[0]", "if False else fam.ysim(X[t], theta[t])[0]")),
    ("regimes are apart in the Euclidean distance", "t_streams", (ST, "np.abs(th - o).max() >= apart", "((th - o) ** 2).sum() >= apart ** 2")),
    ("every segment is a return", "t_streams", (ST, "o in order[:i] for", "o in order[:i + 1] for")),
    ("three batches in the early windows", "t_streams", (ST, "early: int = 2", "early: int = 3")),
    ("the first segment is scored", "t_streams", (ST, "np.tile(np.arange(length), len(order))\n    back, later = returns(order)[seg], seg > 0", "np.tile(np.arange(length), len(order))\n    back, later = returns(order)[seg], seg >= 0")),
    # ---- jump sample
    ("weights without the uniform part of the proposal", "t_jump", (JU, "np.logaddexp(math.log1p(-k / n) + inner.log_density(x), math.log(k / n) - like.log_volume)", "math.log1p(-k / n) + inner.log_density(x)")),
    ("weights without the prior's density", "t_jump", (JU, "like.log(t, x) - like.log_volume - log_q", "like.log(t, x) - log_q")),
    ("the profile mixture's density without the width of its cells", "t_jump", (JU, "return out - np.log(self.width).sum()", "return out")),
    ("the profile mixture's density with equal weights", "t_jump", (JU, "logsumexp(s + np.log(self.w)[:, None], axis=0)", "logsumexp(s - math.log(len(self.w)), axis=0)")),
    ("the Student mixture's density without its determinant", "t_jump", (JU, " - np.log(np.diagonal(self.chol, axis1=1, axis2=2)).sum(1)", "")),
    ("the density leaves the stored clouds out", "t_jump", (JU, "        c = np.concatenate([c, [x.mean(0) for x in clouds]])\n", "        n0 = len(c)\n        c = np.concatenate([c, [x.mean(0) for x in clouds]])\n"),
     (JU, "    return weighted_draws(like, t, Profile(like, t, c, w), UNIFORM[kind], n, rng)\n", "    q = Profile(like, t, c, w)\n    if clouds:\n        short = Profile(like, t, c[:n0], w[:n0] / w[:n0].sum())\n"
      "        q.log_density = short.log_density\n    return weighted_draws(like, t, q, UNIFORM[kind], n, rng)\n")),
    ("blind draws are not averaged", "t_jump", (JU, "return Sample(th, like.log(t, th) - math.log(n))", "return Sample(th, like.log(t, th))")),
    ("no search: the proposal starts from the screen", "t_jump", (JU, "STEPS = 12 ", "STEPS = 0 ")),
    ("the proposal looks at the next batch", "t_look", (JU, "explore(like, t, rng, *SEARCH[kind])", "explore(like, min(t + 1, len(like.st.X) - 1), rng, *SEARCH[kind])")),
    # ---- filter
    ("stay weights without 1 - h", "t_evidence", (FI, "math.log((1.0 - H) / a.stay)", "math.log(1.0 / a.stay)")),
    ("jump weights without h", "t_evidence", (FI, "s.logv + math.log(H * (1.0 - m))", "s.logv + math.log(1.0 - m)")),
    ("the uniform part keeps its whole share beside the memory", "t_evidence", (FI, "s.logv + math.log(H * (1.0 - m))", "s.logv + math.log(H)")),
    ("memory weights without m", "t_evidence", (FI, "math.log(H * m / len(old))", "math.log(H / len(old))")),
    ("G0 is given the change points", "t_evidence", (FI, "if t == 0 or (a.restart and change[t]):", "if t == 0 or change[t]:")),
    ("the stay part does not move", "t_evidence", (FI, "th = move(th[systematic(w, a.stay, g)], lo, hi, g)\n            parts", "th = th[systematic(w, a.stay, g)]\n            parts")),
    ("sixteen times the particles are the same number", "t_halved", (FI, "stay=stay * self.stay, jump=points * self.jump, start=points * self.start", "stay=self.stay, jump=self.jump, start=self.start")),
    ("memory as proposal is a prior too", "t_cost", (FI, 'if a.memory == "prior" and clouds else 0.0', "if a.memory and clouds else 0.0")),
    ("a cloud is the posterior after the batch", "t_memory", (FI, "store(own, before[0][systematic(before[1], ATOMS, gen(t, STORE))])", "store(own, th[systematic(w, ATOMS, gen(t, STORE))])")),
    ("a cloud is stored in every batch", "t_memory", (FI, "if a.memory and archives is None and taken[t] > TAKES:", "if a.memory and archives is None:")),
    ("clouds are stored into a given archive's place", "t_memory", (FI, "if a.memory and archives is None and taken[t] > TAKES:", "if a.memory and taken[t] > TAKES:")),
    ("the stored mass counts the memory out", "t_memory", (FI, "taken[t] = w[a.stay:].sum()", "taken[t] = w[a.stay:a.stay + a.jump].sum()"), (FI, "taken[t] > TAKES", "w[a.stay:].sum() > 0.999999")),
    ("nothing is replaced", "t_memory", (FI, "[c for c in archive if np.abs(c.mean(0) - m).max() > SAME_REGIME]", "list(archive)")),
    ("the newest clouds go", "t_memory", (FI, "[-CLOUDS:]", "[:CLOUDS]")),
    ("a given archive is read at the last batch", "t_look", (FI, "own if archives is None else archives[t]", "own if archives is None else archives[-1]")),
    ("R3 starts from another regime's posterior", "t_restarts", (FI, "ends[regime] = th[", "ends[(regime + 1) % 5] = th[")),
    ("R3's atoms are not moved", "t_restarts", (FI, "th = move(ends[regime][systematic(np.full(ATOMS, 1.0 / ATOMS), a.start, g)], lo, hi, g)", "th = ends[regime][systematic(np.full(ATOMS, 1.0 / ATOMS), a.start, g)]")),
    ("the repetitions are the same", "t_shared", (FI, "st.seed, rep, size, t, purpose", "st.seed, 0, size, t, purpose")),
    ("all purposes share a generator", "t_shared", (FI, "rep, size, t, purpose])", "rep, size, t, 0])")),
    ("memory as prior draws a jump sample of its own", "t_shared", (FI, "START if start else JUMP_STUDENT", 'START if start else JUMP_MEMORY if a.memory == "prior" else JUMP_STUDENT')),
    # ---- exact filters
    ("the grid's end points count whole", "t_exact", (EX, "    c[[0, -1]] = 0.5\n", "")),
    ("the grid ignores restarts", "t_exact", (EX, "if p is None or (restart is not None and restart[t]):", "if p is None:")),
    ("the grid's jump mass is missing", "t_exact", (EX, "self.h * (self.u if jump is None else jump(t))", "0.0 * (self.u if jump is None else jump(t))")),
    ("the factorised filter forgets 1 - h", "t_exact", (EX, "m + math.log(1.0 - self.h)", "m")),
    ("the grid without its pairwise terms", "t_exact", (EX, "shape(2.0 * P[j] @ P[k].T, j, k)", "shape(P[j] @ P[k].T, j, k)")),
    # ---- arms
    ("the review's code is edited", "t_others", (RV, "def tempered(ll, M, lo, hi, rng, n_mcmc=3):", "def tempered(ll, M, lo, hi, rng, n_mcmc=2):")),
    ("GS has its own stream's archive", "t_memory", (AR, 'filters.run(donor, settings("GM" + budget, donor), rep)', 'filters.run(st, settings("GM" + budget, st), rep)')),
    ("B is guided", "t_others", (AR, 'start=n, proposal="blind")', "start=n)")),
    ("X has half of its particles", "t_others", (AR, "M=blind_particles(st, budget), seed=", "M=blind_particles(st, budget) // 2, seed=")),
    ("G0+ has the particles of one regime more", "t_cost", (AR, "g.stay + ATOMS * regimes(st)", "g.stay + ATOMS")),
    ("R2 is not restarted", "t_restarts", (AR, '"R2": replace(g, restart="prior")', '"R2": g')),
    ("the first segment's cost is in the mean", "t_cost", (AR, '[:, windows_of(st)["W5"]].mean(1)', ".mean(1)")),
    ("the noise rule's time is left out", "t_cost", (AR, "seconds=[r.seconds + st.search_seconds for r in runs]", "seconds=[r.seconds for r in runs]")),
    ("the paper's code gets noise 0.2 where ours was asked for", "t_paper", (AR, 'np.sqrt(st.s2) if noise == "matched" else FIXED_NOISE', "FIXED_NOISE")),
    ("the paper's code gets a variance for a standard deviation", "t_paper", (AR, 'np.sqrt(st.s2) if noise == "matched"', 'st.s2 if noise == "matched"')),
    ("the sensitivity's hazard is not passed on", "t_paper", (AR, "hazard=hazard, particles=particles), paper_stream(st)", "hazard=None, particles=particles), paper_stream(st)")),
    ("the paper's normalised mean stands for its runner's number", "t_paper", (AR, 'dict(mean=r["theta"][None]', 'dict(mean=r["theta_norm"][None]')),
    ("plain BRPC-E is run", "t_paper", (AR, "'BRPC-F' if k in ('P1-BRPC-E', 'P2-BRPC-E') else method", "method")),
    ("configuration 2 is configuration 1 in D too", "t_paper", (AR, "'P1' if cell[0] == 'S' and kind == 'P2' else kind", "'P1' if kind == 'P2' else kind")),
    # ---- scores
    ("the mean of the streams' ratios stands for the ratio of the pooled errors", "t_scores", (SC, "ratio=rmse(a) / rmse(b)", "ratio=float(np.mean(np.sqrt(a / b)))")),
    ("an unpaired bootstrap", "t_scores", (SC, "b[i].mean(1)))\n    w = ", "b[i[::-1]].mean(1)))\n    w = ")),
    ("a 90 % interval", "t_scores", (SC, "[2.5, 97.5]", "[5.0, 95.0]")),
    ("one repetition is scored", "t_scores", (SC, "(self.runs(arm, s, what) - to)", "(self.runs(arm, s, what)[:1] - to)")),
    ("W1 + W2 is W1", "t_scores", (SC, 'w["W1"] | w["W2"]', 'w["W1"]')),
    ("a missing number passes", "t_scores", (SC, " or not np.isfinite(a).all()", "")),
    ("the worst stream is the best", "t_scores", (SC, "int(np.argmax(each))", "int(np.argmin(each))")),
    # ---- readings
    ("the gate leaves the early windows out", "t_gate", (RE, '        for w in ("W5", EARLY):\n            own, exact', '        for w in ("W5",):\n            own, exact')),
    ("the gate judges the pseudo-evidence of D", "t_gate", (RE, 'f != "D"', "True")),
    ("the gate forgets the evidence", "t_gate", (RE, 'f != "D"', "False")),
    ("the gate forgets the factorised family", "t_gate", (RE, '    con += against_exact(cells["F5"], ("G0",), True)[0]\n', "")),
    ("the evidence's sign cancels across streams' sizes", "t_gate", (RE, "abs(mean), LIMITS", "mean, LIMITS")),
    ("the other readings are read although the gate fails", "t_readings", (RE, '    if not g["holds"]:\n', "    if False:\n")),
    ("S compares GM with G0", "t_readings", (RE, 'first = {k: versus(c, "GM", "R2", "W1", k)', 'first = {k: versus(c, "GM", "G0", "W1", k)')),
    ("S says \"not worse\" from the point estimate", "t_readings", (RE, 'all(r["hi"] < LIMITS["first"] for r in ratios)', 'all(r["hi"] <= LIMITS["first"] for r in ratios)')),
    ("M without the arm with more particles", "t_readings", (RE, '            for b in ("G0", "G0+", "R2"):\n                r = ', '            for b in ("G0", "R2"):\n                r = ')),
    ("M without the interval", "t_readings", (RE, 'upper end of the interval", r["hi"], 1.0)', 'upper end of the interval", r["ratio"], 1.0)')),
    ("M wants seven tenths of the streams", "t_readings", (RE, "share=0.75", "share=0.70")),
    ("M is read on all later batches", "t_readings", (RE, 'r = versus(c, "GM", b, "W2", k)', 'r = versus(c, "GM", b, "W4", k)')),
    ("N's later batches have the early limit", "t_readings", (RE, '("W4", "near_late")', '("W4", "near_early")')),
    ("U has the limit of N", "t_readings", (RE, 'r["ratio"], LIMITS["unseen"]', 'r["ratio"], LIMITS["near_late"]')),
    ("P* may have been given the change points", "t_readings", (RE, "star, published, n = best(A.CONTEST)", "star, published, n = best(A.PAPER)")),
    ("P is read on the normalised mean", "t_readings", (RE, "star, published, n = best(A.CONTEST)", 'star, published, n = best(A.CONTEST, ("normalised",))')),
    ("P on streams that the paper's code did not run", "t_readings", (RE, "seeds = c.seeds[:A.PAPER_STREAMS]", "seeds = c.seeds"), CRASH),
    ("the shuffled archive's gain is not said", "t_readings", (RE, "    if like:\n", "    if False:\n")),
    ("a failed S does not stop the study", "t_readings", (RE, '    if not s:\n', "    if False:\n")),
    # ---- report
    ("every condition is shown as holding", "t_report", (RP, 'yn = lambda b: "yes" if b else "NO"', 'yn = lambda b: "yes"')),
    ("the report is silent about plain BRPC-E", "t_report", (RP, "Plain BRPC-E was not run: without", "Without")),
    ("the support in use is not shown", "t_report", (RP, "np.median(np.concatenate([x['support'] for x in r]))", "128")),
    # ---- runner, specification, launcher
    ("the study starts from uncommitted files", "t_runner", (RU, "    if bad:\n", "    if False:\n")),
    ("a development run writes below the study's folder", "t_runner", (RU, "if here == home or here.startswith(home + os.sep):", "if here == home:")),
    ("a development run may begin outside its seeds", "t_runner", (RU, "seeds[0] not in DEVELOPMENT or ", "")),
    ("a development run may end outside its seeds", "t_runner", (RU, " or seeds[-1] not in DEVELOPMENT", "")),
    ("another launch's folder is taken over", "t_runner", (RU, "    if diff:\n", "    if False:\n")),
    ("library versions are not in the manifest", "t_runner", (RU, "code=code(), versions=versions()))", "code=code(), versions=dict(python='')))")),
    ("resuming runs every arm again", "t_runner", (RU, '    missing = [a for a in arms_of(job) if not (Path(out) / f"{cell}_{seed}_{a}.json").is_file()]\n', "    missing = arms_of(job)\n")),
    ("arms on different streams are compared", "t_runner", (RU, '            if len({r["stream"] for r in arms.values()}) != 1:\n', "            if False:\n")),
    ("a foreign record is read", "t_runner", (RU, 'r.get("name") != f or r.get("manifest") != m["key"] or', 'r.get("name") != f or')),
    ("GS is its own donor", "t_runner", (RU, "(seeds.index(st.seed) + 1) % len(seeds)", "seeds.index(st.seed)")),
    ("a module outside the manifest is not noticed", "t_runner", (RU, "        r = compute(st, a, m)\n        if unlisted():\n", "        r = compute(st, a, m)\n        if False:\n")),
    ("the specification has another jump probability", "t_spec", (SP, "h = 0.02, a JOINT jump", "h = 0.03, a JOINT jump"), CRASH),
    ("the code has other stay particles", "t_spec", (FI, "    stay: int = 4096\n", "    stay: int = 2048\n"), CRASH),
    ("the code has another headline limit", "t_spec", (RE, "headline=0.85", "headline=0.90"), CRASH),
    ("a refused manifest does not stop the launcher", "t_launcher", (LA, '  stop "the settings, the folder,', '  echo "the settings, the folder,')),
    ("the launcher leaves the threads open", "t_launcher", (LA, "OPENBLAS_NUM_THREADS=1", "OPENBLAS_NUM_THREADS=4")),
    ("the gate measures against the exact filter with restarts", "t_path", (RE, 'rmse(c.mse(a, w, c.seeds, ref=("E", "mean"))), rmse(c.mse("E", w, c.seeds))', 'rmse(c.mse(a, w, c.seeds, ref=("E", "restarts"))), rmse(c.mse("E", w, c.seeds))')),
    ("... seen in the made records", "t_gate", (RE, 'rmse(c.mse(a, w, c.seeds, ref=("E", "mean"))), rmse(c.mse("E", w, c.seeds))', 'rmse(c.mse(a, w, c.seeds, ref=("E", "restarts"))), rmse(c.mse("E", w, c.seeds))')),
    ("the exact runs are swapped", "t_path", (AR, "(free, lz), (restarts, lr) = ref.run(), ref.run(restart=st.change)", "(restarts, lr), (free, lz) = ref.run(), ref.run(restart=st.change)")),
    ("a record's evidence is the mean over the batches", "t_path", (AR, "np.array([r.lz.sum() for r in runs])", "np.array([r.lz.mean() for r in runs])")),
    ("the larger run is an ordinary one", "t_path", (AR, "settings(name, st).larger(), 0)", "settings(name, st), 0)")),
    ("the stop rule reads the median of the streams' ratios", "t_readings", (RE, 'r["ratio"], LIMITS["first"]))', 'r["median"], LIMITS["first"]))')),
    ("... seen on real records", "t_path", (RE, 'r["ratio"], LIMITS["first"]))', 'r["median"], LIMITS["first"]))')),
    ("the headline is claimed although S fails", "t_readings", (RE, "    elif not s:\n        out.append(\"P:", "    elif False:\n        out.append(\"P:")),
    ("GS gains like a GM that does not gain", "t_readings", (RE, 'like = any(v["gains"] and v["memory_gains"] for v in rows)', 'like = any(v["gains"] for v in rows)')),
    ("the guided part of the proposal counts whole beside the uniform part, at five parameters", "t_integrals", (JU, "math.log1p(-k / n) + inner.log_density(x)", "inner.log_density(x)")),
    ("the density leaves the stored clouds out, at five parameters", "t_integrals", (JU, "np.full(len(clouds), MEMORY_SHARE / len(clouds))])\n", "np.full(len(clouds), MEMORY_SHARE / len(clouds))])\n        w = w / 1.05\n")),
    ("configuration 3 has the published particles", "t_paper", (AR, "hazard=hazard, particles=particles)", "hazard=hazard)")),
    ("configuration 3 has noise 0.2", "t_paper", (AR, '(m, "matched", None, MORE_PARTICLES)', '(m, "fixed", None, MORE_PARTICLES)')),
    ("the clipped reading is not clipped", "t_paper", (AR, 'np.clip(r["theta"], st.fam.lo, st.fam.hi)[None]', 'r["theta"][None]')),
    ("the runner's number is clipped too", "t_paper", (AR, 'dict(mean=r["theta"][None]', 'dict(mean=np.clip(r["theta"], 0, 3)[None]')),
    ("P* without configuration 3", "t_readings", (RE, "star, published, n = best(A.CONTEST)", "star, published, n = best(A.PUBLISHED)")),
    ("P* without the clipped reading", "t_readings", (RE, "star, published, n = best(A.CONTEST)", 'star, published, n = best(A.CONTEST, ("mean",))')),
    ("the best of all stands for the best with 1,024 particles", "t_readings", (RE, "best(A.CONTEST), best(A.SMALL),", "best(A.CONTEST), best(A.CONTEST),")),
    ("the headline is read against the best with 1,024 particles", "t_readings", (RE, 'r = against("GM", star, "W5", k)', 'r = against("GM", published, "W5", k)')),
    ("the report quotes the ratio against 1,024 particles alone", "t_report", (RP, "GM / P* {say(b['against_star'])}; beside it, GM", "GM")),
    ("the report calls the oracle an upper bound", "t_report", (RP, "are NOT an upper bound", "are an upper bound")),
    ("the specification's configuration 3 has other particles", "t_spec", (SP, "added: 8,192 particles", "added: 4,096 particles"), CRASH),
    ("the counted evaluations are not in the rows", "t_report", (RP, "for x in r]):.1f}\", calls(k)])", "for x in r]):.1f}\", \"-\"])")),
    ("the evaluations stated for 8,192 particles are others", "t_spec", (SP, "asks for 24,576 parameter", "asks for 8,192 parameter"), CRASH),
    ("Student draws outside the box count", "t_jump", (JU, "((th >= like.lo) & (th <= like.hi)).all(1), np.full(n, -np.inf)", "np.ones(n, bool), np.full(n, -np.inf)")),
    # ---- Amendment 2: the gate
    ("the distance to the larger run decides again", "t_gate", (RE, '            beside += against_larger(cells[f + d], ("G0", "GP", "GM"))\n',
      '            con += [at_most(v["what"], float(v["what"].split("RMSE ")[1].split(" ")[0]), LIMITS["distance"]) for v in against_larger(cells[f + d], ("G0", "GP", "GM"))]\n')),
    ("the distance to the larger run is not printed for GP", "t_gate", (RE, 'against_larger(cells[f + d], ("G0", "GP", "GM"))', 'against_larger(cells[f + d], ("G0", "GM"))')),
    ("the gate forgets the jump integrals", "t_gate", (RE, "    con += jump_integrals(records)\n", "")),
    ("the jump integrals are judged by int U L_t alone", "t_gate", (RE, 'r["reference"]["relative_se"], strict=True):', 'r["reference"]["relative_se"][:1]):')),
    ("only one number of points is judged", "t_gate", (RE, "for i, n in enumerate(integrals.POINTS):", "for i, n in enumerate(integrals.POINTS[:1]):")),
    ("an integral that is too small passes", "t_gate", (RE, "z.append((abs(ratio - 1.0) / float", "z.append(((ratio - 1.0) / float")),
    ("the reference's own error is not in the combined one", "t_path", (RE, "float(np.hypot(se, se0))", "float(se)")),
    ("the 5 % limit is not asked for", "t_gate", (RE, 'integral_share=0.05', 'integral_share=0.5')),
    ("a poor reference passes", "t_gate", (RE, 'max(errors)[0], LIMITS["reference"]', 'min(errors)[0], LIMITS["reference"]')),
    ("a missing batch of jump integrals passes", "t_gate", (RE, "sorted((s, int(r[\"batch\"])) for s, r in own.items()) != sorted(integrals.BATCHES)", "not own")),
    ("the standard error of the repeated samples is their spread", "t_path", (IN, "se=x.std(0, ddof=1) / math.sqrt(repeats)", "se=x.std(0, ddof=1)")),
    ("the reference's proposal density leaves its uniform part out", "t_integrals", (IN, "np.logaddexp(math.log(1 - UNIFORM) + logsumexp(each, 0), math.log(UNIFORM) + log_u)", "(math.log(1 - UNIFORM) + logsumexp(each, 0))")),
    ("the reference divides by the draws inside the box", "t_integrals", (IN, "one + x.sum(0), two + (x * x).sum(0), done + n", "one + x.sum(0) * n / len(th), two + (x * x).sum(0), done + n")),
    ("the reference's Student density has the normal's tail", "t_integrals", (IN, "z = rng.standard_normal((n, self.m.shape[1])) / np.sqrt(rng.chisquare(FREEDOM, n) / FREEDOM)[:, None]", "z = rng.standard_normal((n, self.m.shape[1]))")),
    ("the jump integrals are those of the launch's streams", "t_runner", (RU, 'return [f"{c}_{s}_J" for c in A.PAPER_CELLS for s, _ in integrals.BATCHES]', 'return [f"{c}_{s}_J" for c in A.PAPER_CELLS for s in cells.get(c, [])[:4]]')),
    ("jump integrals of another launch are read", "t_runner", (RU, 'if r.get("name") != f or r.get("manifest") != m["key"] or', 'if r.get("name") != f or (arm != "J" and r.get("manifest") != m["key"]) or')),
    ("the gate's sentence claims the posterior at five parameters", "t_readings", (RE, "was not checked and is not claimed", "follows")),
    # ---- Amendment 2: two budgets
    ("the larger budget has the smaller one's jump points", "t_budgets", (AR, "stay=16384, jump=2048, start=16384, size=4", "stay=16384, jump=512, start=16384, size=4")),
    ("both budgets have the same random numbers", "t_budgets", (AR, "start=16384, size=4)", "start=16384)")),
    ("G0+ is not matched at the larger budget", "t_budgets", (AR, "stay=g.stay + ATOMS", "stay=G0.stay + ATOMS")),
    ("X and B keep their particles at the larger budget", "t_cost", (AR, "return BLIND_LARGER if budget else BLIND_UNSEEN", "return BLIND_UNSEEN")),
    ("X at the larger budget repeats the smaller one's random numbers", "t_cost", (AR, "*([4] if budget else [])", "*([] if budget else [])"), (AR, "M=blind_particles(st, budget), seed=", "M=blind_particles(st), seed=")),
    ("GS at the larger budget has the archive of the smaller one", "t_memory", (AR, 'settings("GM" + budget, donor)', 'settings("GM", donor)')),
    ("the control GS has one budget", "t_budgets", (AR, 'TWO = (*EVERY, "GS")', "TWO = EVERY")),
    ("the runner gives GS at the larger budget no other stream", "t_runner", (RU, 'if A.split(arm)[0] == "GS":', 'if arm == "GS":'), CRASH),
    ("S, M, N, U and P are read at the larger budget alone", "t_readings", (RE, '    return (A.LARGER, "") if cell[1] == "5" else ("",)', '    return (A.LARGER,) if cell[1] == "5" else ("",)')),
    ("... at the smaller budget alone", "t_readings", (RE, '    return (A.LARGER, "") if cell[1] == "5" else ("",)', '    return ("",)')),
    ("the budgets are named the wrong way round", "t_readings", (RE, 'POINTS = {"": "4,096/512", A.LARGER: "16,384/2,048"}', 'POINTS = {A.LARGER: "4,096/512", "": "16,384/2,048"}')),
    ("the smaller budget is judged on the larger one's records", "t_path", (RE, "return arm + budget if arm in A.TWO else arm", 'return arm + "x4" * (A.LARGER in budget or arm + budget == "GM") if arm in A.TWO else arm'), CRASH),
    ("the changes are smaller minus larger", "t_readings", (RE, "dict(change(new, old), cell=c.name", "dict(change(old, new), cell=c.name")),
    ("the changes' interval is not paired", "t_scores", (SC, "interval(f(*new, i) - f(*old, i))", "interval(f(*new, i) - f(*old, i[::-1]))")),
    ("\"not worse\" from one budget", "t_readings", (RE, 'if all(r["hi"] < LIMITS["first"] for r in ratios):', 'if any(r["hi"] < LIMITS["first"] for r in ratios):')),
    # ---- Amendment 2: Monte Carlo share
    ("the share is that of the difference, not of one run", "t_scores", (SC, "x.var(0, ddof=1).mean()", "2 * x.var(0, ddof=1).mean()")),
    ("the share is the squared one", "t_scores", (SC, "return math.sqrt(float(np.mean(v)) / float(np.mean(self.mse(arm, window, seeds))))", "return float(np.mean(v)) / float(np.mean(self.mse(arm, window, seeds)))")),
    ("the ratio without the noise is corrected the wrong way round", "t_scores", (SC, "(1.0 - share_a ** 2) / (1.0 - share_b ** 2)", "(1.0 - share_b ** 2) / (1.0 - share_a ** 2)")),
    ("the share is that of all batches in every window", "t_readings", (RE, "c.noise(of(a, k), w) for a in", 'c.noise(of(a, k), "W5") for a in')),
    ("GM's share is taken for G0's", "t_readings", (RE, 'without_noise(q, r["GM"], r["G0"])', 'without_noise(q, r["G0"], r["GM"])')),
    ("the report leaves the share out", "t_report", (RP, 'out += noise(r["noise"]) + errors(cells)', "out += errors(cells)")),
    # ---- Amendment 2: the paper's methods
    ("configuration 4 has 8,192 particles", "t_paper", (AR, '{f"P4-{m}": (m, "matched", None, MOST_PARTICLES)', '{f"P4-{m}": (m, "matched", None, MORE_PARTICLES)')),
    ("configuration 4 is not in the contest", "t_paper", (AR, 'k[:2] in ("P3", "P4", "PH"))   #', 'k[:2] in ("P3", "PH"))   #')),
    ("the interval is asked for against P* alone", "t_readings", (RE, 'top = max((against("GM", p, "W5", k) for p in eligible), key=lambda v: v["hi"])', 'top = max((against("GM", p, "W5", k) for p in [star]), key=lambda v: v["hi"])')),
    ("... against the configuration with the largest ratio", "t_readings", (RE, 'for p in eligible), key=lambda v: v["hi"])', 'for p in eligible), key=lambda v: v["ratio"])')),
    ("the headline forgets the condition against all", "t_readings", (RE, 'configurations and readings ({top[\'b\']})", top["hi"], 1.0))', 'configurations and readings ({top[\'b\']})", top["hi"], 9.0))')),
    # ---- Amendment 2: family D
    ("the headline in D does not ask for the prior mean", "t_readings", (RE, '            if name[0] == "D":\n                con += ', '            if False:\n                con += ')),
    ("... asks for it on W5 alone", "t_readings", (RE, '["ratio"], 1.0) for w in ("W2", "W5")]', '["ratio"], 1.0) for w in ("W5",)]')),
    ("family S has the constants too", "t_report", (SC, 'if name[0] == "D" else {}', "if name[0] in \"DS\" else {}")),
    ("the family's mean stands for the prior's", "t_scores", (SC, "PRIOR_MEAN: np.full(d, 1.5), FAMILY_MEAN: np.array(S.FAMILY_MEAN[d])", "FAMILY_MEAN: np.full(d, 1.5), PRIOR_MEAN: np.array(S.FAMILY_MEAN[d])")),
    ("the family's mean is another number", "t_streams", (ST, "5: (1.8651, 1.8142", "5: (1.8151, 1.8142")),
    ("the raw errors of D leave the constants out", "t_report", (RP, '(*c.constants, "E", *A.EVERY, *A.EXTRA)', '("E", *A.EVERY, *A.EXTRA)')),
    ("the table of the paper's configurations leaves the constants out", "t_report", (RP, 'for k, e in v["constants"].items()]', "for k, e in {}.items()]")),
    ("S leaves the constants out", "t_readings", (RE, '            beside += constants(c, ("GM", "G0", "R2"), ("W1",), k)\n', "")),
    ("the text is silent where the constant wins", "t_readings", (RE, 'if v["ratio"] > 1.0]\n    out.append("S in family D', 'if v["ratio"] > 99.0]\n    out.append("S in family D')),
    # ---- Amendment 2: GS
    ("GS has to gain at both budgets to count", "t_readings", (RE, 'like = any(v["gains"] and v["memory_gains"] for v in rows)', 'like = all(v["gains"] and v["memory_gains"] for v in rows)')),
    ("a foreign archive that does harm counts as GM's recurrence", "t_readings", (RE, 'all(v["memory_gains"] and v["own"]["hi"] < 1.0 for v in rows)', 'all(v["own"]["hi"] < 1.0 for v in rows)')),
    ("a missing control is passed over", "t_readings", (RE, "            if not c.has(of(\"GS\", k)):\n                raise ValueError(f\"{name}: the control {of('GS', k)} is required\")\n",
      '            if not c.has(of("GS", k)):\n                continue\n'), (RE, 'changes=changed(c, "GM", "GS", "W2"))', "changes=[])")),
    ("GM / GS is not said", "t_readings", (RE, "    if separated:\n", "    if False:\n")),
    ("the same decision at both budgets is called stable", "t_readings", (RE, "is not a stable effect size", "is a stable effect size")),
    # ---- Amendment 2: specification
    ("the specification has other repetitions of the jump samples", "t_spec", (SP, "400 repeated jump samples", "200 repeated jump samples"), CRASH),
    ("the specification's configuration 4 has other particles", "t_spec", (SP, "as 3 with 16,384 particles", "as 3 with 32,768 particles"), CRASH),
    ("the launcher has no part with the jump integrals", "t_launcher", (LA, "for part in filters exact large integrals paper report", "for part in filters exact large paper report")),
    ("the launcher makes the report before the paper's arms", "t_launcher", (LA, "for part in filters exact large integrals paper report", "for part in filters exact large integrals report paper")),
    # ---- before the run: the constant hazard takes part, the known result of the jump integrals, GM / GS at both budgets, three workers
    ("the constant hazard is not eligible", "t_readings", (AR, 'k[:2] in ("P3", "P4", "PH"))   #', 'k[:2] in ("P3", "P4"))   #')),
    ("the constant hazard can be P*, but GM need not be better than it", "t_readings", (RE, "for k in A.CONTEST if runs[k] == k for f", 'for k in A.CONTEST if runs[k] == k and k[:2] != "PH" for f')),
    ("the best with 1,024 particles leaves the constant hazard out", "t_readings", (RE, "best(A.CONTEST), best(A.SMALL),", "best(A.CONTEST), best(A.PUBLISHED),")),
    ("the arms with the change points are eligible", "t_paper", (AR, 'k[:2] in ("P3", "P4", "PH"))   #', 'k[:2] in ("P3", "P4", "PH", "PT"))   #')),
    ("the report leaves the constant hazard out of P*", "t_report", (RP, "configurations 1 to 4, the constant hazard (PH) and both", "configurations 1 to 4 and both")),
    ("GM / GS below 1 at one budget is enough", "t_readings", (RE, 'not like and all(v["memory_gains"]', 'not like and any(v["memory_gains"]')),
    ("the outcome is silent about the fixed batches", "t_readings", (RE, 'The jump integrals come from "\n           f"{FIXED}: they repeat', 'The jump integrals: "\n           f"they repeat')),
    ("the gate's rows are silent about the fixed batches", "t_gate", (RE, 'where = f"{cell}, jump integrals on {FIXED}"', 'where = f"{cell}, jump integrals"')),
    ("the launcher refuses three workers", "t_launcher", (LA, "''|*[!0-9]*|0) stop", "''|*[!0-9]*|0|3) stop")),
]


def copy(to: Path) -> None:
    """A copy with the files of this version as files of its own and links to everything else it needs."""
    (to / P).mkdir(parents=True)
    for f in (ROOT / P).glob("*.py"):
        shutil.copy(f, to / P / f.name)
    for f in (SP, LA):
        (to / f).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(ROOT / f, to / f)
    for f in LINKS:
        (to / f).symlink_to(ROOT / f)


def look(root: Path, edits) -> list:
    """The edits whose text is not there exactly once, or whose file is not the copy's own."""
    return [f"{f}: {(root / f).read_text(encoding='utf-8').count(old)} times: {old[:90]!r}" for f, old, new in edits
            if old == new or (root / f).read_text(encoding="utf-8").count(old) != 1 or not (root / f).resolve().is_relative_to(root) or f.startswith(LINKS)]


def check(root: Path, tests: str) -> tuple:
    """(kind: passed, failed, crashed or hangs; the words) of the checks on a copy, which comes first on the path."""
    env = {k: v for k, v in os.environ.items() if not k.startswith(("BRPC_", "PYTHONPATH"))}
    try:
        r = subprocess.run([sys.executable, "-W", "ignore", "-m", "tools.recall_multi.test_v524", *tests.split()], cwd=root, capture_output=True, text=True,
                           timeout=600 + 200 * len(tests.split()), env=dict(env, OMP_NUM_THREADS="1", PYTHONDONTWRITEBYTECODE="1", PYTHONPATH=str(root)))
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
        every = sorted({t for _, _, tests, *_ in todo for t in tests.split()})
        kind, words = check(home / "clean", " ".join(every))
        print(f"the unchanged copy, {' '.join(every)}: {kind} {words}", flush=True)
        if kind != "passed":
            return 1
        for k, what, tests, *edits in todo:
            root, stops = home / f"f{k}", edits[-1] == CRASH
            copy(root)
            for f, old, new in (e for e in edits if e != CRASH):
                (root / f).write_text((root / f).read_text(encoding="utf-8").replace(old, new), encoding="utf-8")
            kind, words = check(root, tests)
            caught = kind == "failed" or (stops and kind == "crashed")
            bad += [k] * (not caught)
            print(f"{'caught' if caught else 'NOT CAUGHT':10s} {k:3d} {what}  [{tests}: {kind}] {words[:170]}", flush=True)
            shutil.rmtree(root)
    print(f"{len(todo) - len(bad)} of {len(todo)} faults caught ({time.perf_counter() - t0:.0f} s)" + f"; NOT caught: {bad}" * bool(bad))
    return int(bool(bad))


if __name__ == "__main__":
    sys.exit(main())
