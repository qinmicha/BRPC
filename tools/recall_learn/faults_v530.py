"""Faults injected on purpose into v5.30: every one of them must make a check of test_v530.py fail.  Run from the repository root:

    python -m tools.recall_learn.faults_v530 [--workers N] [number ... | from-to]

As v5.28's (tools/recall_static/faults_v528.py): a fault is one or more edits of a temporary copy of this package, of the launcher and of the specification; before an edit its text must occur
exactly once in its file, and the checks themselves are not edited.  Everything else is a link to the repository's.  The named checks run on the copy, one process per fault, N faults at a time
(default 1), and one of them has to fail with its own words (a crash counts only where the fault says so).  Before the faults the unchanged copy has to pass every check that is named.  The new
redraws are never built: see watched in test_v530.py."""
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
P, SP, LA = "tools/recall_learn/", "docs/notes/v530_spec.md", "figs/recall/logs/s30_v530_run.sh"
FI, ST, AR, RE, RP, RU, UN = (f"{P}{f}.py" for f in ("filters", "streams", "arms", "readings", "report", "run_v530", "unused"))
CRASH = "stops by itself"

# (what, checks, edits (file, old, new) ..[, CRASH])
FAULTS = [
    # ---- hazard and counts
    ("the hazard of the draft, 1/21 at the first change", "t_counts", (FI, "(FIRST + t - 1)", "(FIRST + t)")),
    ("the first birth is not certain", "t_counts", (FI, "            return 1.0 ", "            return ONE / FIRST ")),
    ("the hazard does not learn", "t_counts", (FI, "            counts.n += 1\n        if end is not None:\n            counts.c = counts.c + scale[end]\n            if a.memory:\n                x, v", "            counts.n += 0\n        if end is not None:\n            counts.c = counts.c + scale[end]\n            if a.memory:\n                x, v")),
    ("the grid's hazard counts the stored regimes alone", "t_counts", (FI, "            counts.n += 1\n            W[reg.start]", "            counts.n += end is not None\n            W[reg.start]")),
    ("the particles' hazard counts the stored regimes alone", "t_counts", (FI, "            changes.append((t, before, reg.start))\n            counts.n += 1\n", "            changes.append((t, before, reg.start))\n            counts.n += end is not None\n")),
    ("a vote is taken after the batch that recorded the change", "t_counts", (FI, "counts.c = counts.c + scale[end]\n            if a.memory:\n                x, v", "counts.c = counts.c + scale[t]\n            if a.memory:\n                x, v")),
    ("... in the grid", "t_counts", (FI, "counts.c = counts.c + scale[end]\n            if a.memory:\n                at", "counts.c = counts.c + scale[t]\n            if a.memory:\n                at")),
    ("a vote is one scale's, the most probable", "t_counts", (FI, "counts.c = counts.c + scale[end]\n            if a.memory:\n                x, v", "counts.c = counts.c + (scale[end] == scale[end].max())\n            if a.memory:\n                x, v")),
    ("the votes of replaced clouds are forgotten", "t_counts", (FI, "                clouds = store(clouds, x[systematic(v, ATOMS, gen(t, STORED))])\n", "                clouds = store(clouds, x[systematic(v, ATOMS, gen(t, STORED))])\n                counts.c = counts.c * len(clouds) / counts.c.sum()\n")),
    ("the prior of the scales is even", "t_counts", (FI, "np.array([CONSTANT] + [(1.0 - CONSTANT) / (k - 1)] * (k - 1) if k > 1 else [1.0])", "np.full(k, 1.0 / k)")),
    ("one scale alone has prior a half", "t_same", (FI, "if k > 1 else [1.0])", "if k > 1 else [CONSTANT])")),
    ("p_t is not divided by the votes", "t_counts", (FI, "(self.prior + self.c) / (1.0 + self.c.sum())", "(self.prior + self.c) / (1.0 + 0.5 * self.c.sum())")),
    ("the counts serve in the batch that recorded them: h_t knows batch t", "t_look t_counts", (FI, "        hazards.append(h)\n        ps.append(p)\n        end = reg", "        end = reg"), (FI, "            W[reg.start] += W[s:reg.start].sum(0)        # the older births, pooled\n", "            W[reg.start] += W[s:reg.start].sum(0)\n        hazards.append(counts.hazard(t))\n        ps.append(p)\n")),
    # ---- weights and moves
    ("the stay part without 1 - h", "t_weights t_filter", (FI, "lw + math.log(1.0 - h) + l, born", "lw + l, born")),
    ("a class weighs by its mass over all stay particles", "t_weights t_filter", (FI, "math.log(mass[j] / n)", "math.log(mass[j] * len(a.scales) / a.stay)")),
    ("an extra factor of seven for the copies of a new point", "t_weights", (FI, "(lw + np.log(p)[:, None]).ravel()", "(lw + np.log(p)[:, None] - math.log(K)).ravel()")),
    ("new points have the prior of the scales, not p_t", "t_weights", (FI, "(lw + np.log(p)[:, None]).ravel()", "(lw + np.log(counts.prior)[:, None]).ravel()")),
    ("the uniform part keeps the whole hazard beside the memory", "t_weights", (FI, "math.log(h * (1.0 - m))", "math.log(h)")),
    ("the memory part has the weight of one atom per cloud", "t_weights", (FI, "math.log(h * m / len(old))", "math.log(h * m / len(clouds))")),
    ("the clouds are not moved by the kernel", "t_weights", (FI, "old = move(np.concatenate(clouds), like.lo, like.hi, gen(t, MEMORY))", "old = np.concatenate(clouds)")),
    ("a class can lose its last particles", "t_weights", (FI, "    out = np.full(len(mass), floor)\n", "    out = np.full(len(mass), 0)\n")),
    ("half as many as the floor says", "t_spec", (FI, "FLOOR = 64 ", "FLOOR = 32 ")),
    ("the kernel forgets the edge of the box", "t_moves", (FI, "np.clip(th + q * ndtri(a + rng.random(th.shape) * (b - a)), 0.0, BOX)", "np.clip(th + q * ndtri(rng.random(th.shape)), 0.0, BOX)")),
    ("theta moves by twice its scale", "t_filter t_moves", (FI, "walk(th[k == j], a.scales[j] * BOX, g)", "walk(th[k == j], 2.0 * a.scales[j] * BOX, g)")),
    ("the particles of a moving class stand still", "t_filter t_moves", (FI, "        for j in range(1, K):\n                th[k == j]", "        for j in range(1, 1):\n                th[k == j]")),
    ("the constant class moves too", "t_same t_filter", (FI, "            z, g = np.flatnonzero(k == 0), gen(t, METROPOLIS)\n", "            z, g = np.flatnonzero(k == 0), gen(t, METROPOLIS)\n            th[z] = walk(th[z], 0.05, gen(t, 9))\n")),
    ("every proposal is taken", "t_same t_moves", (FI, "ok = u < there - past[z]", "ok = inside")),
    ("no Metropolis step at all", "t_same", (FI, "if len(np.unique(th[z])) < a.distinct * len(z):", "if False:")),
    ("the diversity is that of all particles", "t_same", (FI, "len(np.unique(th[z])) < a.distinct * len(z)", "len(np.unique(th)) < 0.3 * a.distinct * len(z)")),
    ("the Metropolis target already sees the batch to come", "t_same t_moves", (FI, "like.since(b, t - 1, new[of])", "like.since(b, t, new[of])")),
    ("... has the jump law of today, not of the regime's birth", "t_same t_filter", (FI, "log_jump(new[of], served[b], a.memory)", "log_jump(new[of], clouds, a.memory)")),
    ("... is not carried on with the new batch", "t_same", (FI, "born, k, past + l))", "born, k, past))")),
    ("the grid drops births that have little mass", "t_same", (FI, "        laws.append(W[s:t + 1].sum((0, 1)))\n", "        W[s:t + 1] *= (W[s:t + 1].sum((1, 2)) > 1e-2)[:, None, None]\n        laws.append(W[s:t + 1].sum((0, 1)))\n")),
    ("the grid's older births are lost, not pooled", "t_same", (FI, "            W[reg.start] += W[s:reg.start].sum(0) ", "            W[reg.start] += 0.0 ")),
    ("the grid's jump forgets the hazard", "t_grid", (FI, "W[t] = h * p[:, None] * J", "W[t] = p[:, None] * J")),
    ("the grid's scales are shares of another range", "t_grid", (FI, "g.kernel(a.scales[j] * span)", "g.kernel(a.scales[j] * span * 0.9)")),
    ("the ladder ends at a quarter of the range", "t_counts t_spec", (FI, "for j in range(8, 2, -1))", "for j in range(7, 1, -1))")),
    # ---- what it may know
    ("the estimate looks one batch ahead", "t_look", (FI, "        mean.append(float(like.minutes(w @ th[:, 0])))\n", "        mean.append(float(like.minutes((normalised(lw + like.log(t + 1, th))[0] if t + 1 < batches else w) @ th[:, 0])))\n")),
    ("the grid looks one batch ahead", "t_look", (FI, "        mean.append(minutes(laws[-1] @ g.x))\n", "        ahead = laws[-1] * np.exp(np.ravel(sh.L[name][min(t + 1, batches - 1)])[::skip] - np.max(sh.L[name][min(t + 1, batches - 1)]))\n        mean.append(minutes(ahead @ g.x / ahead.sum()))\n")),
    ("the filters are told MIX's stretches", "t_look", (ST, 'return S.seen(st if st.unit.arm != "MIX" else SimpleNamespace(**{**vars(st), "segments": []}))', "return S.seen(SimpleNamespace(**{**vars(st), \"segments\": [dict(v, reg=v[\"reg\"]) for v in st.segments], \"batches\": [dict(b, reg=max(b[\"reg\"], 0)) for b in st.batches]}))")),
    # ---- arms
    ("learn m=0 has a little memory", "t_memory", (AR, "filters.Settings(memory=0.0)", "filters.Settings(memory=0.05)")),
    ("learn m=0 has v5.28's fixed hazard", "t_memory", (AR, "filters.Settings(memory=0.0)", "filters.Settings(memory=0.0, hazard=0.05)")),
    ("learn m=0 does not learn its scales", "t_memory", (FI, "        if end is not None:\n            counts.c = counts.c + scale[end]\n            if a.memory:\n                x, v", "        if end is not None and a.memory:\n            counts.c = counts.c + scale[end]\n            if a.memory:\n                x, v")),
    ("a cloud serves in the batch that stored it, as if known before", "t_memory", (FI, "a.memory if clouds else 0.0, []\n        served", "a.memory if clouds or t == 12 else 0.0, []\n        clouds = clouds or ([np.full((ATOMS, 1), 1.0)] if m else [])\n        served")),
    ("`memory` is learn", "t_arms t_old", (AR, "else F8.run(like, T, key)", 'else filters.run(like, T, key, OURS["learn"])')),
    ("the grid of learn m=0 is learn's", "t_arms", (AR, "filters.grid(o.sh, name, T, OURS[arm]) if", "filters.grid(o.sh, name, T) if")),
    ("the filters work with A whatever the emulator", "t_arms", (AR, "F8.Plant(o.sh, name, sets.get(name))", 'F8.Plant(o.sh, "A", None)')),
    ("free-q is free", "t_old", (AR, '{k: f[k] for k in ("free-q", "free-q grid")}', '{k: f[k.replace("-q", "")] for k in ("free-q", "free-q grid")}'), CRASH),
    ("other numbers than the older records' pass", "t_old", (RU, '            if theta != r["laws"][k]:\n', "            if False:\n")),
    ("v5.28's records are not looked at", "t_old", (RU, "    if old_file(u, e).is_file():\n", "    if False:\n")),
    ("the frozen rival is not the one v5.28 chose", "t_old t_spec", (AR, 'FROZEN = "C-E warm-up 1, adaptive noise"', 'FROZEN = "C-E warm-up 1, noise 0.10"'), CRASH),
    # ---- streams
    ("the paper's runner gets SWING under its own name, that is mode 1's rows", "t_rows", (AR, 'S.as_mode0(st) if st.unit.arm == "SWING" else st', "st"), CRASH),
    ("a rival runs on MIX", "t_rows", (AR, '    if st.unit.arm == "MIX":\n', "    if False:\n"), CRASH),
    ("responses stay where they were while the rows move", "t_swing", (ST, "(lambda r, Y=e.y_s(every(\"NetRevenue\")): Y[r]) if real", "(lambda r, Y=e.y_s(every(\"NetRevenue\")): Y[np.sort(r)]) if real")),
    ("inputs of other rows", "t_swing", (ST, "dict(x=X[r], y=respond(r)", "dict(x=X[r[::-1]], y=respond(r)")),
    ("ties of theta in the order of the file", "t_swing", (ST, "row = np.lexsort((g.random(len(theta)), np.round(theta, 9)))", "row = np.lexsort((np.arange(len(theta)), np.round(theta, 9)))"), (ST, "np.lexsort((g.random(len(path)), np.round(path, 9)))", "np.lexsort((np.arange(len(path)), np.round(path, 9)))")),
    ("ties of the path in the order of the places", "t_swing", (ST, "np.lexsort((g.random(len(path)), np.round(path, 9)))", "np.lexsort((np.arange(len(path)), np.round(path, 9)))")),
    ("theta to the last bit: rows that differ by rounding are no ties", "t_swing", (ST, "row = np.lexsort((g.random(len(theta)), np.round(theta, 9)))", "row = np.lexsort((g.random(len(theta)), theta))")),
    ("periods near mode 0's own stay", "t_swing", (ST, "        if not AGAIN[0] <= P <= AGAIN[1]:\n", "        if True:\n")),
    ("periods uniform, not log-uniform", "t_swing", (ST, "float(np.exp(g.uniform(*np.log(PERIOD))))", "float(g.uniform(*PERIOD))")),
    ("the ranks run the other way in the second half", "t_swing", (ST, "    out[place] = row\n", "    out[place] = row if len(row) < 1200 else np.r_[row[:600], row[600:][::-1]]\n")),
    ("the nearest rows of MIX without random ties", "t_mix", (ST, "np.lexsort((g.random(len(i)), np.round(np.abs(theta[i] - want[t]), 9)))", "np.lexsort((i, np.round(np.abs(theta[i] - want[t]), 9)))")),
    ("rows of MIX are used twice", "t_mix", (ST, "        free[out[t]] = False\n", "        pass\n")),
    ("a level twice running in MIX", "t_mix", (ST, "if left[i] and (not order or order[-1] != i)]", "if left[i]]")),
    ("every stretch of MIX counts as a first visit", "t_mix", (ST, "revisit=back > 0", "revisit=back > 1")),
    ("MIX has walks alone", "t_mix", (ST, '("walk", "swing")[(k + int(seed)) % 2]', '("walk", "swing")[0]')),
    ("development may ask for the new redraws (the barrier of the checks still holds)", "t_streams", (ST, "        if not real:\n", "        if False:\n")),
    ("streams.py refuses nobody (the builders of the checks do)", "t_streams", (ST, "    if {s for v in NEW.values() for s in v} & {*numbers}:\n", "    if False:\n"), (ST, "    if u not in units(real):", "    if False:")),
    ("the study may build its redraws while the checks run", "t_streams", (ST, "        if os.environ.get(CHECKS):\n", "        if False:\n")),
    ("swing asks nobody", "t_streams", (ST, "    guard(real, seed)\n    g = np.random.default_rng([TAG, 1", "    g = np.random.default_rng([TAG, 1")),
    ("mix asks nobody", "t_streams", (ST, "    guard(real, seed)\n    g, left", "    g, left")),
    ("own asks nobody", "t_streams", (ST, "    guard(real, u.seed, u.split, u.particle)\n    e, frames", "    e, frames")),
    ("make asks nobody", "t_streams", (ST, "    guard(real, u.seed, u.split, u.particle)\n    if u not in", "    if u not in")),
    ("the study takes any stream", "t_streams", (ST, "    if u not in units(real):", "    if False:")),
    ("development meets the plant's responses on MODE0", "t_streams", (ST, 'S.make(u, real or u.arm != "MODE0")', "S.make(u, True)")),
    ("... and on SWING and MIX", "t_streams", (ST, "        return own(u, real)\n", "        return own(u, True)\n")),
    ("a redraw of v5.28 among the new ones", "t_streams t_spec", (ST, "tuple(range(4594, 4600))", "(4130, *range(4595, 4600))")),
    ("twenty-three redraws of SWING", "t_streams t_spec", (ST, "range(4530, 4554)", "range(4530, 4553)")),
    ("the choice rests on the first eleven", "t_streams t_spec", (ST, "FULL = 12 ", "FULL = 11 ")),
    ("the rivals run on MODE0 with every particle seed", "t_streams t_spec", (RU, 'if u.arm == "MODE0" and u.particle == 0]', 'if u.arm == "MODE0"]')),
    # ---- readings
    ("K's margin is 0.05", "t_spec t_report", (RE, "KEEP, FOLLOW, FEW = 0.02,", "KEEP, FOLLOW, FEW = 0.05,")),
    ("no loss as soon as the mean is below the margin", "t_readings", (RE, 'if g["high"] < limit else "LOSS', 'if g["mean"] < limit else "LOSS')),
    ("a loss as soon as the mean is above the margin", "t_readings", (RE, 'if g["low"] > limit else "INCONCLUSIVE"', 'if g["mean"] > limit else "INCONCLUSIVE"')),
    ("the upper end may touch the margin", "t_readings", (RE, 'if g["high"] < limit else', 'if g["high"] <= limit else')),
    ("a clear gain needs no 0.05", "t_readings", (RE, 'if g["mean"] >= CLEAR and (side', 'if (side')),
    ("three ensembles are enough", "t_readings t_spec", (RE, "CLEAR, ENSEMBLES, GRID = 0.05, 4,", "CLEAR, ENSEMBLES, GRID = 0.05, 3,")),
    ("the sign of a loss", "t_readings", (RE, 'g, r = gain(t, "learn", against), agreement', 'g, r = gain(t, against, "learn"), agreement')),
    ("the sign of a gain", "t_readings", (RE, 'g, each = gain(t, other, "learn"),', 'g, each = gain(t, "learn", other),')),
    ("R looks at one sign", "t_readings", (RE, "all(abs(v) <= GRID", "all(v <= GRID")),
    ("R does not look at the paired difference", "t_readings", (RE, "    if len(arms) == 2:\n", "    if False:\n")),
    ("R does not look at the other arm", "t_readings", (RE, 'agreement(t, "learn", against)', 'agreement(t, "learn")')),
    ("a failed R changes no word", "t_readings t_report", (RE, 'return said if r["agree"] or said == "no reading" else WITHHELD', "return said")),
    ("YES with an inconclusive F", "t_readings", (RE, 'else ("NO LOSS WITHIN THE TOLERANCE",))]', 'else ("NO LOSS WITHIN THE TOLERANCE", "INCONCLUSIVE"))]')),
    ("G counts only when it is clear", "t_readings", (RE, 'GOOD = ("BETTER", "CLEARLY BETTER")', 'GOOD = ("CLEARLY BETTER",)')),
    ("a withheld word counts as YES", "t_readings t_report", (RE, 'answer="NO" if bad else "NO ANSWER" if silent else "YES"', 'answer="NO" if bad else "YES"')),
    # ---- report
    ("P on SWING is read on all 24", "t_report", (RP, 'X.better(mine, winner, late), X.better(mine, winner)', 'X.better(mine, winner), X.better(mine, winner)')),
    ("H compares with memory", "t_report", (RP, 'X.better(mine, "learn m=0")', 'X.better(mine, "memory")')),
    ("F compares with memory", "t_report", (RP, 'X.loss(mine, "free-q", X.FOLLOW)', 'X.loss(mine, "memory", X.FOLLOW)')),
    ("F has K's margin", "t_report", (RP, 'X.loss(mine, "free-q", X.FOLLOW)', 'X.loss(mine, "free-q", X.KEEP)')),
    ("the answer is A's", "t_report", (RP, '    get = lambda kind, k: r[kind, "E"][k]["word"] if (kind, "E") in r', '    get = lambda kind, k: r[kind, "A"][k]["word"] if (kind, "A") in r')),
    ("the answer without P and H beside it", "t_report", (RP, """ Beside it, {'; '.join(beside)}.\"""", '"')),
    ("nothing is said about wins without clouds", "t_report", (RP, "A win under drift without stored clouds is no evidence for borrowing: there `learn` and `learn m=0` are the same filter.", "")),
    ("a failed MODE0 job is passed over in silence", "t_report", (RP, '        if V.optional(name) and not V.ended(out, name):\n            facts["missing"].append(name)\n            continue\n        r = V.record(out, name, m)\n        if (r', '        if V.optional(name) and not V.ended(out, name):\n            continue\n        r = V.record(out, name, m)\n        if (r')),
    ("E is read from the ensembles that are there", "t_report", (RP, "[e for e in plan[\"emulators\"] if group(e) == g]", "[e for e in plan[\"emulators\"] if group(e) == g and len(tables.get((kind, e), {})) == sum(u.arm == kind for u in V.units(plan))]")),
    ("the report does not look which configuration a winner job ran", "t_choice", (RP, "                want, chose = {(a, es[0], c)}, None", '                want, chose = {(v["method"], v["emulator"], v["cell"]) for v in r["runs"]}, None')),
    ("... nor with which choice", "t_choice", (RP, ' or r.get("selection") != chose:', ":")),
    ("the grid's changes are the particles' in the report", "t_report", (RP, 'q, grid = (r["filters"]["learn"][k] for k in ("particles", "grid"))', 'q, grid = (r["filters"]["learn"][k] for k in ("particles", "particles"))')),
    ("P's sentence hides all 24", "t_report", (RP, "; on all {every['gain']['n']}, the choice among them: {every['word']}, gain {span(every['gain'])}", "")),
    ("R of P on all 24 is not printed", "t_report", (RP, 'for k in ("K", "F", "G", "P", "P all", "H", "N"):', 'for k in ("K", "F", "G", "P", "H", "N"):')),
    ("a table says every configuration ran after a job failed", "t_report", (RP, "full <= max(map(len, some.values()), default=0)", "True")),
    # ---- choice, runner, launcher, specification
    ("the choice can be made again", "t_choice", (RU, 'if part in ("rivals", "selection") and not optional(name) and ended(out, "selection"):', "if False:")),
    ("... while a winner job is there", "t_choice", (RU, "    if late:\n        fail(f\"the choice", "    if False:\n        fail(f\"the choice")),
    ("jobs believe the file of the choice", "t_choice", (RU, "if any(made.get(k) != v for k, v in", "if False and any(made.get(k) != v for k, v in")),
    ("a winner outside the 14 configurations passes", "t_choice", (RU, "    if odd:\n", "    if False:\n")),
    ("the winner jobs under E run A's winner", "t_choice", (RU, 'frozen(out, m)["A" if e == "A" else "E"]["winner"]', 'frozen(out, m)["A"]["winner"]')),
    ("R4 gets SWING's rival", "t_choice", (RU, '    if u.arm == "R4":  ', '    if u.arm == "R5":  ')),
    ("two equal redraws pass", "t_choice", (RU, "or len({*every}) != len(every):", "or False:")),
    ("v5.28's redraws are not among the old ones", "t_choice", (RU, "sorted({*B.old_digests(), *(read_json(f)", "sorted({*B.old_digests(), *(\"0\" if f else read_json(f)")),
    ("the search for used numbers is not looked at", "t_unused", (RU, '        if r["used"]:\n', "        if False:\n")),
    ("the search leaves v5.29's folder out", "t_unused", (UN, '"figs/recall/s30")', '"figs/recall/s30", "figs/recall/s29")')),
    ("the search does not read records", "t_unused", (UN, 'RECORD if kind == ".json" else CODE', "CODE")),
    ("... nor names", "t_unused", (UN, "            if NAME.search(f):\n", "            if False:\n")),
    ("the launcher keeps the checks' mark", "t_spec", (LA, '[ -z "$KIND" ] || unset V530_CHECKS', 'true')),
    ("a constant in the specification alone", "t_spec", (SP, "margin 0.02 min", "margin 0.03 min")),
    ("the hazard's prior in the specification alone", "t_spec", (SP, "h_t = (1 + n_t) / (20 + t - 1)", "h_t = (1 + n_t) / (10 + t - 1)")),
    ("the launcher announces other numbers of jobs", "t_spec", (LA, "#   winner     216   ", "#   winner     144   ")),
    ("the study starts with this package not committed", "t_runner", (RU, '(*B.COMMITTED, "tools/recall_learn", LAUNCHER, SPEC)', "(*B.COMMITTED, LAUNCHER, SPEC)")),
    ("development may write into the study's folder", "t_runner", (RU, 'FOLDERS = (DIR, V528, "figs/recall/s29",', 'FOLDERS = (V528, "figs/recall/s29",')),
    ("the filter's code is not in the key", "t_runner", (RU, 'for m in ("__init__", "filters", "streams", "arms", "unused", "run_v530"))', 'for m in ("__init__", "streams", "arms", "unused", "run_v530"))')),
    ("v5.28's choice is not in the key", "t_runner", (RU, ', f"{V528}/selection.json": frozen_before()}', "}")),
    ("a MODE0 job that fails stops the rivals", "t_launch", (LA, "$PY jobs $part --missing --needed", "$PY jobs $part --missing")),
    ("... and leaves the exit code at 0", "t_launch", (LA, "exit $BAD", "exit 0")),
    ("any job of ours may be missing", "t_launch", (RU, 'return any(f"_{k}_" in job for k in S.KNOWN)', 'return any(f"_{k}_" in job for k in S.KNOWN) or job.startswith("ours_")')),
    ("a job does not look at the manifest", "t_launch", (RU, "    diff = changed(m, basis(m[\"given\"], real))\n", "    diff = []\n")),
    ("a job prints its result", "t_launch", (RU, "print(f\"{VERSION}: {a.name}, {r['job_seconds']:.1f} s\")", "print(f\"{VERSION}: {a.name}, {r['job_seconds']:.1f} s RMSE\")")),
    ("the launcher runs the rivals first", "t_launch", (LA, "for part in ours rivals selection", "for part in rivals ours selection")),
    ("the launcher runs finished jobs again", "t_launch", (RU, "if not (a.missing and ended(a.out, n)) and", "if"))]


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
            if old == new or f == f"{P}test_v530.py" or (root / f).read_text(encoding="utf-8").count(old) != 1 or not (root / f).resolve().is_relative_to(root)]


def check(root: Path, tests: str) -> tuple:
    """(kind: passed, failed, crashed or hangs; the words) of the checks on a copy, which comes first on the path."""
    env = {k: v for k, v in os.environ.items() if not k.startswith(("BRPC_", "PYTHONPATH"))}
    try:
        r = subprocess.run([sys.executable, "-W", "ignore", "-m", "tools.recall_learn.test_v530", *tests.split()], cwd=root, capture_output=True, text=True, timeout=1500,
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
