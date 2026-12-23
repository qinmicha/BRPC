"""Faults injected on purpose into v5.18, stage 1: every one of them must make a check of test_v518.py fail.  Run from the repository root:

    python -m tools.factory_des.faults_v518 [number ...]

A fault is one or more edits of a temporary copy of the package, the launcher and the specification; nothing in the repository is touched.  The
named checks then run on the copy, one process at a time, and one of them has to fail with its own words, not by a crash (a crash is shown as
one and counts as not caught unless the fault says so).  Before the faults the unchanged copy has to pass every check that is named."""
from __future__ import annotations

import os
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SPEC, LAUNCHER = "docs/notes/v518_spec.md", "figs/recall/logs/s18_v518_gate.sh"
P = "tools/factory_des/"
FA, DE, EM, GA, RU, RE = (f"{P}{f}.py" for f in ("factory", "designs", "emulator", "gate", "run_v518", "reference"))
CRASH = "stops by itself"                                # the code notices the fault before a check does

# (what, checks, edits (file, old, new) ..[, CRASH])
FAULTS = [
    # ---- the event loop
    ("an arrival is examined before the line has moved at that instant", "t_hand",
     (FA, "        dispatch()\n        while i < N and", "        if not (i < N and arrivals[i] == t):\n            dispatch()\n        while i < N "
                                                         "and")),
    ("customers who arrive together are all examined before the line moves", "t_hand",
     (FA, 'log.append((t, "accepted", i, None))\n                dispatch()\n            i += 1\n',
      'log.append((t, "accepted", i, None))\n            i += 1\n        dispatch()\n')),
    ("the bicycle in assembly takes one of the six places", "t_hand", (FA, "if len(waiting) == places:", "if len(waiting) + (not idle) >= places:")),
    ("seven places", "t_hand", (FA, "if len(waiting) == places:", "if len(waiting) == places + 1:")),
    ("the last customer in line goes first", "t_hand", (FA, "n = waiting.popleft()", "n = waiting.pop()")),
    ("of the finished cleanings the last one goes first", "t_hand",
     (FA, "done, m, n = heappop(cleaned)", "done, m, n = cleaned.pop(cleaned.index(max(cleaned)))")),
    ("of the finished cleanings the first customer goes first", "t_hand",
     (FA, "done, m, n = heappop(cleaned)", "done, m, n = cleaned.pop(cleaned.index(min(cleaned, key=lambda v: v[2])))")),
    ("cleanings that end together: the highest cleaner first", "t_hand",
     (FA, "done, m, n = heappop(cleaned)", "done, m, n = cleaned.pop(cleaned.index(min(cleaned, key=lambda v: (v[0], -v[1]))))")),
    ("the highest free cleaner", "t_hand", (FA, "m = heappop(cleaners)", "m = cleaners.pop(cleaners.index(max(cleaners)))")),
    ("the highest free inspector", "t_hand", (FA, "k = heappop(inspectors)", "k = inspectors.pop(inspectors.index(max(inspectors)))")),
    ("upstream first: a cleaner that is emptied gets its next bicycle one event later", "t_hand",
     (FA, "        if bench is not None and cleaners:", "        if bench is not None and cleaners and not (busy and busy[-1][1:2] == (2,) and "
                                                        "busy[-1][4] == t):")),
    ("the assembler starts the next bicycle while it holds a finished one", "t_hand",
     (FA, "                bench = (t, n)\n", "                bench, idle = (t, n), True\n")),
    ("an order at on hand + outstanding < R", "t_hand", (FA, "if stock + Q * len(due) <= R:", "if stock + Q * len(due) < R:")),
    ("one outstanding order at most", "t_hand", (FA, "if stock + Q * len(due) <= R:", "if stock <= R and not due:")),
    ("outstanding orders are forgotten", "t_hand", (FA, "if stock + Q * len(due) <= R:", "if stock <= R:")),
    ("the order is decided before the kit is taken", "t_hand", (FA, "if stock + Q * len(due) <= R:", "if stock + 1 + Q * len(due) <= R:")),
    ("both simulators order at < R", "t_hand", (FA, "if stock + Q * len(due) <= R:", "if stock + Q * len(due) < R:"),
     (RE, "if on_hand + Q * len(outstanding) <= R:", "if on_hand + Q * len(outstanding) < R:")),
    ("both simulators send the first customer first", "t_hand", (RE, "key=lambda m: (m.done, m.number))", "key=lambda m: m.bicycle)"),
     (FA, "done, m, n = heappop(cleaned)", "done, m, n = cleaned.pop(cleaned.index(min(cleaned, key=lambda v: v[2])))")),
    ("holding cost with the stock after the delivery", "t_hand",
     (FA, "        held += stock * (now - t)", "        held += (stock + Q * (bool(due) and due[0] == now)) * (now - t)")),
    ("no holding cost after the last event", "t_hand", (FA, "    held += stock * (end - t)", "    held += 0.0")),
    ("events at exactly the end still happen", "t_hand", (FA, "        if now >= end:", "        if now > end:")),
    ("the blocked assembler is not timed", "t_hand", (FA, "blocked[0] += t - done", "blocked[0] += 0.0")),
    ("the blocked cleaner is not timed", "t_hand", (FA, "blocked[1] += t - done", "blocked[1] += 0.0")),
    ("a cleaner blocked at the end is not timed", "t_accounts", (FA, "blocked[1] += end - done", "blocked[1] += 0.0")),
    ("services under way at the end are not timed", "t_hand", (FA, "work[stage] += end - start", "work[stage] += 0.0")),
    ("shocks belong to the served customers, not to the potential ones", "t_shocks",
     (FA, "heappush(busy, (t + assembly[n], 0, 1, n, t))", "heappush(busy, (t + assembly[starts - 1], 0, 1, n, t))")),
    ("two simulators, one stage: cleaning times used for the inspection", "t_hand",
     (FA, "heappush(busy, (t + inspection[n], 2, k, n, t))", "heappush(busy, (t + cleaning[n], 2, k, n, t))")),
    # ---- the ledger and the conservation laws
    ("the assembler is not paid", "t_hand", (FA, "MACHINE * (1 + M1 + M2)", "MACHINE * (M1 + M2)")),
    ("orders are paid on delivery", "t_hand", (FA, 'ORDER * r["O"]', 'ORDER * r["received"]')),
    ("material is paid at shipment", "t_hand", (FA, 'MATERIAL * r["A"]', 'MATERIAL * r["S"]')),
    ("holding cost per hour", "t_hand", (FA, "HOLDING / 1440.0", "HOLDING / 60.0")),
    ("the law of the orders is not looked at", "t_accounts", (FA, 'orders=r["O"] == r["A"] // x.Q,', "orders=True,")),
    ("the law of the kits is not looked at", "t_accounts", (FA, 'kits=r["stock"] == kits + x.Q * r["received"] - r["A"],', "kits=True,")),
    ("a run that breaks a law goes on", "t_accounts", (FA, "    if bad:\n        raise", "    if False:\n        raise")),
    # ---- random numbers, service times, failures
    ("the tags of cleaning and inspection are exchanged", "t_shocks", (FA, "cleaning=3, inspection=4", "cleaning=4, inspection=3")),
    ("coarse and fine runs have their own arrivals", "t_shocks",
     (FA, "t = arrival_times(x.theta, seed, design, rep)", 't = arrival_times(x.theta, seed, design, rep + 1000 * (kind == "fine"))')),
    ("the first customer comes at 0", "t_shocks", (FA, "        t = np.cumsum(gaps)", "        t = np.cumsum(gaps) - gaps[0]")),
    ("an arrival late by one gap is kept beyond the end", "t_shocks",
     (FA, "return t[:np.searchsorted(t, end)]", "return t[:np.searchsorted(t, end) + 1]")),
    ("the lognormal's mean is not W", "t_shocks", (FA, "s * v - s * s / 2.0", "s * v")),
    ("log variance 0.09, not log 1.09", "t_shocks", (FA, "math.sqrt(math.log(1.0 + cv * cv))", "cv")),
    ("the downtime allowance also in the assembly", "t_shocks", (FA, "np.full(n, W / 2.0),", "np.full(n, W / 2.0 * (1.0 + allowance)),")),
    ("no downtime allowance", "t_shocks", (FA, "np.full(n, W * (1.0 + allowance))", "np.full(n, W * 1.0)")),
    ("K depends on W, not on the cleaning's own D", "t_shocks",
     (FA, "failure_count(z[3], d / mtbf)", "failure_count(z[3], np.full_like(d, W / mtbf))")),
    ("repairs count as productive time", "t_shocks", (FA, "failure_count(z[3], d / mtbf)", "failure_count(z[3], (d + repair) / mtbf)")),
    ("one failure at most", "t_failures", (FA, "        if not more.any():", "        if j == 1 or not more.any():")),
    ("one uniform decides P(K = 0) the wrong way round", "t_failures", (FA, "more = (u >= F) &", "more = (1.0 - u >= F) &")),
    ("R and Q exchanged", "t_shocks", (FA, "simulate(x.R, x.Q, x.M1, x.M2, t,", "simulate(x.Q, x.R, x.M1, x.M2, t,"), CRASH),
    ("M1 and M2 exchanged", "t_shocks", (FA, "simulate(x.R, x.Q, x.M1, x.M2, t,", "simulate(x.R, x.Q, x.M2, x.M1, t,")),
    ("the allowance is left in when the mechanisms are switched off", "t_same", (FA, "W * (1.0 + allowance)", "W * (1.0 + max(allowance, 1e-9))")),
    # ---- designs
    ("repeated rows in the hypercube", "t_designs", (DE, "if len(np.unique(X, axis=0)) == n:", "if True:")),
    ("independent uniform rows, no hypercube", "t_designs",
     (DE, "g.permutation(np.arange(n) * (hi - lo + 1) // n)", "g.integers(0, hi - lo + 1, n)")),
    ("as many inspectors as cleaners in every training design", "t_designs",
     (DE, "        if len(np.unique(X", "        X[:, 3] = X[:, 2]\n        if len(np.unique(X")),
    ("the gate's designs reach no upper end", "t_designs", (DE, "g.integers(lo, hi + 1)", "g.integers(lo, hi)")),
    ("a gate design may be a training combination", "t_designs", (DE, "if x not in used:", "if True:")),
    ("levels in blocks, not in turn", "t_designs", (DE, "LEVELS[i % len(LEVELS)]", "LEVELS[i * len(LEVELS) // n]")),
    ("all gate designs from one generator", "t_designs", (DE, 'g = generator(seed, i, 0, "design")\n        while',
                                                          'g = g if i else generator(seed, i, 0, "design")\n        while')),
    # ---- emulator
    ("transform and scales from all designs, not only the training split", "t_emulator",
     (EM, "scales(np.asarray(X)[a], np.asarray(Y)[a])", "scales(np.asarray(X), np.asarray(Y))")),
    ("the sample SD, not the population's", "t_emulator", (EM, "float(T.std())", "float(T.std(ddof=1))")),
    ("the median of all |Y|, zeros included", "t_emulator", (EM, "np.abs(Y[Y != 0])", "np.abs(Y)")),
    ("the sign of a loss is lost", "t_emulator", (EM, "np.sign(Y) * np.log1p", "np.log1p")),
    ("trained on the transform of the mean, not the mean of the transforms", "t_emulator",
     (EM, "probe.transform(Y).mean(1)", "probe.transform(np.asarray(Y, float).mean(1))")),
    ("the last weights, not the best ones", "t_emulator",
     (EM, "    em = Emulator(tuple(zip(kept", "    kept = [p.detach().numpy().copy() for p in net.parameters()]\n    em = Emulator(tuple(zip(kept")),
    ("the weights of the best epoch are overwritten by later ones", "t_emulator",
     (EM, "[p.detach().numpy().copy() for p", "[p.detach().numpy() for p")),
    ("the latest of equal minima", "t_emulator", (EM, "        if v < best:", "        if v < best or epoch == best_epoch + 1:")),
    ("patience 31", "t_emulator", (EM, "epoch - best_epoch >= PATIENCE", "epoch - best_epoch > PATIENCE")),
    ("the last, smaller batch is dropped", "t_emulator", (EM, "generator=order).split(BATCH):", "generator=order).split(BATCH)[:-1]:")),
    ("one order of the batches for all epochs", "t_emulator",
     (EM, "torch.randperm(len(a), generator=order)", "torch.randperm(len(a), generator=torch.Generator().manual_seed(seed))")),
    ("AdamW's own weight decay", "t_emulator", (EM, ", weight_decay=DECAY)", ")")),
    ("one ReLU too few in the numpy forward pass", "t_emulator", (EM, "if k < len(self.weights) - 1:", "if k < len(self.weights) - 2:")),
    ("validation designs are trained on", "t_emulator", (EM, "xa, ya, xb, yb = x[a], y[a],", "xa, ya, xb, yb = x[b.repeat(9)], y[b.repeat(9)],")),
    # ---- the gate
    ("variances with divisor n", "t_gate", (GA, "a.var(1, ddof=1)", "a.var(1)")),
    ("the pairing of coarse and fine runs is ignored", "t_gate", (GA, "v(F - C) / n", "(v(F) + v(C)) / n")),
    ("no correction for the noise of the means", "t_gate", (GA, "d ** 2 - v(F - C) / n", "d ** 2")),
    ("the emulator's error against the fine runs", "t_gate", (GA, "(C.mean(1) - f) ** 2", "(F.mean(1) - f) ** 2")),
    ("item 1: SD of the two levels together, the fall included", "t_gate", (GA, "pooled_sd(ya, yb)", "float(np.concatenate([ya, yb]).std(ddof=1))")),
    ("item 1: SD of the first level only", "t_gate", (GA, "pooled_sd(ya, yb)", "float(ya.std(ddof=1))")),
    ("item 1: SD of a design mean, not of single responses", "t_gate", (GA, "pooled_sd(ya, yb)", "pooled_sd(ya.mean(1), yb.mean(1))")),
    ("item 1 for the coarse simulator only", "t_gate", (GA, "    for sim in SIMS:\n        for a, b in STEPS:",
                                                        "    for sim in SIMS[:1]:\n        for a, b in STEPS:")),
    ("item 1: a rise counts as a fall", "t_gate", (GA, "float(ya.mean() - yb.mean())", "abs(float(ya.mean() - yb.mean()))")),
    ("item 2 without D^2 > 0", "t_gate", (GA, "ok=D2 > 0 and D2 >= limit", "ok=D2 >= limit")),
    ("item 2: a negative E^2 lowers the limit below 0", "t_gate",
     (GA, 'mean("structural", on), RATIO * larger(0.0, mean("error", on))', 'mean("structural", on), RATIO * mean("error", on)')),
    ("item 2 over all levels only", "t_gate",
     (GA, "    for name, on in sets.items():\n        D2, limit", "    for name, on in list(sets.items())[:1]:\n        D2, limit")),
    ("item 3 with the coarse runs' variance", "t_gate", (GA, 'D2, V = mean("structural", on), mean("noise", on)',
                                                         'D2, V = mean("structural", on), mean("noise_C", on)')),
    ("the upper levels without 15 min", "t_gate", (GA, "np.isin(theta, UPPER)", "theta > UPPER[0]")),
    ("item 4: the mean of the squares, not the square of the mean", "t_gate", (GA, "float(d.mean() ** 2 - ", "float((d ** 2).mean() - ")),
    ("item 4 without its correction", "t_gate", (GA, "float(d.mean() ** 2 - d.var(ddof=1) / len(d))", "float(d.mean() ** 2)")),
    ("item 4: the smaller of the two limits", "t_gate", (GA, "larger(mean(\"noise\", on) / BATCH,", "min(mean(\"noise\", on) / BATCH,")),
    ("item 4 at all three levels", "t_gate", (GA, ">= NEED", "> NEED")),
    ("item 4 at one level", "t_gate", (GA, ">= NEED", ">= NEED - 1")),
    ("a nan emulator error counts as 0", "t_gate", (GA, "float(np.maximum(a, b))", "max(a, b)")),
    ("three items are enough", "t_gate", (GA, "passed=all(items.values())", "passed=sum(items.values()) >= 3")),
    ("utilisation: cleaners and inspectors exchanged", "t_gate", (GA, "x[:, 2], x[:, 3]", "x[:, 3], x[:, 2]")),
    ("the report always says passed", "t_gate", (GA, 'word = "passed: all four items hold" if g["passed"]',
                                                 'word = "passed: all four items hold" if True')),
    ("a development report reads like a verdict", "t_gate", (GA, "if artificial else\n               f\"**Gate",
                                                             "if False else\n               f\"**Gate")),
    # ---- the estimates' own noise beside the limits, and the heading
    ("jackknife: the factor (n - 1) / n is left out", "t_margins", (GA, "(len(v) - 1) / len(v) * ((v", "((v")),
    ("jackknife: the variance of a mean, sum of squares / n / (n - 1)", "t_margins",
     (GA, "(len(v) - 1) / len(v) * ((v", "1 / len(v) / (len(v) - 1) * ((v")),
    ("jackknife around the mean of the set: differences between levels count as noise", "t_margins",
     (GA, "[left[theta == a, k] for a in levels]", "[left[np.isin(theta, levels), k]]")),
    ("jackknife: the sets of items 2 and 3 exchanged", "t_margins", (GA, "((LEVELS, UPPER) * 2)", "((UPPER, LEVELS) * 2)")),
    ("jackknife around the value with all designs", "t_margins", (GA, "((v - v.mean()) ** 2).sum()", "((v - gap) ** 2).sum()")),
    ("jackknife of the value without its limit", "t_margins", (GA, 'return [r["value"] - r["limit"] for r', 'return [r["value"] for r')),
    ("beside the limits: limit - value", "t_margins", (GA, 'c["value"] - c["limit"]\n', 'c["limit"] - c["value"]\n')),
    ("the ratio upside down", "t_margins", (GA, "finite(gap / se)", "finite(se / gap)")),
    ("the report does not say that the noise has no role", "t_margins", (GA, "The last three columns have NO ROLE in the decision; a", "A")),
    ("the heading does not say that item 2 needs D^2 > 0", "t_margins", (GA, "; item 2 also needs its value D^2 > 0 strictly)", ")")),
    # ---- the runner
    ("a difference within two standard errors of its limit fails the gate", "t_runner",
     (RU, "    own = G.margins(theta, dollars, *units) ",
      '    own = G.margins(theta, dollars, *units)\n    g["passed"] = g["passed"] and all(r["ratio"] >= 2 for r in own) ')),
    ("gate.json holds the noise of item 1 only", "t_runner", (RU, "rows=own)", "rows=own[:4])")),
    ("a development run writes the real factory's numbers", "t_runner",
     (RU, "        if not study:\n            rows =", "        if False:\n            rows =")),
    ("a job starts before the parts before it", "t_runner", (RU, "    if miss:", "    if False:")),
    ("fine gate runs with a seed of their own", "t_runner", (RU, '(part, m["seeds"][2], D.REPS_GATE)',
                                                             '(part, m["seeds"][2] + (part == "fine"), D.REPS_GATE)'), CRASH),
    ("sigma^2 around the design means, not the emulator", "t_runner",
     (RU, "em.predict(X)[:, None]) ** 2", "em.transform(Y).mean(1, keepdims=True)) ** 2")),
    ("the network's seed trains on the gate's stream", "t_runner", (RU, 'E.fit(X, runs["Y"], m["seeds"][1])', 'E.fit(X, runs["Y"], m["seeds"][2])')),
    ("the gate does not compare the digests", "t_runner", (RU, '        if rec["frozen"] != {', '        if False and rec["frozen"] != {')),
    ("the gate does not recompute sigma^2", "t_runner", (RU, "    if s2 != coarse_noise(", "    if False and s2 != coarse_noise("), (
        RU, '        if rec["frozen"] != {', '        if part_of(name) != "fine" and rec["frozen"] != {')),
    ("a changed artefact is not noticed", "t_runner", (RU, '["sha256"] != sha256(f):', '["sha256"] == "":')),
    ("revenues are not checked against the ledger", "t_runner", (RU, '(run["Y"] != F.revenue(run, x.M1, x.M2))', "False")),
    ("conservation laws of the records are not checked", "t_runner", (RU, "broken = F.violations(run, x) + ", "broken = ")),
    ("designs of the records are not checked", "t_runner", (RU, '("x", X[ids].tolist()), ', "")),
    ("the manifest does not hold the code", "t_imports", (RU, "code={p: sha256(ROOT / p) for p in CODE})", "code={p: '' for p in CODE})")),
    ("the emulator module is not digested", "t_imports", (RU, '("factory", "designs", "emulator", "gate", "run_v518")',
                                                          '("factory", "designs", "gate", "run_v518")')),
    ("an edited specification is not noticed", "t_runner",
     (RU, "study), spec=dict(file=SPEC, sha256=sha256(ROOT / SPEC)))\n    diff", "study))\n    diff")),
    ("a manifest with another key is not noticed", "t_runner", (RU, ' or ["key"] * (m["key"] != now["key"])', "")),
    ("the manifest does not hold the versions", "t_runner", (RU, "versions=versions(), ", "versions={}, ")),
    ("torch's version is not recorded", "t_runner", (RU, ', torch=metadata.version("torch"))', ")")),
    ("another version is not compared by name", "t_runner", (RU, 'for a in ("design", "versions", "code")', 'for a in ("design", "code")')),
    ("the key does not depend on the versions", "t_imports",
     (RU, "json.dumps(b, sort_keys=True)", "json.dumps(dict(b, versions=0), sort_keys=True)")),
    ("a run imports torch to read its version", "t_imports", (RU, 'metadata.version("torch")', '__import__("torch").__version__')),
    ("the committed code is not checked", "t_runner", (RU, "    bad = uncommitted()\n", "    bad = []\n")),
    ("Finder's .DS_Store counts as uncommitted code", "t_committed", (RU, '[-1] != ".DS_Store"]', "]")),
    ("any name that ends in .DS_Store is left out", "t_committed",
     (RU, """if v[3:].strip('"').split("/")[-1] != ".DS_Store"]""", """if not v.strip('"').endswith(".DS_Store")]""")),
    ("any path with .DS_Store in it is left out", "t_committed",
     (RU, """if v[3:].strip('"').split("/")[-1] != ".DS_Store"]""", 'if ".DS_Store" not in v]')),
    ("a module renamed to .DS_Store is not noticed", "t_committed", (RU, '"--porcelain", "--no-renames", ', '"--porcelain", ')),
    ("an unadded launcher is not noticed", "t_committed", (RU, 'if not git("ls-tree", "HEAD", "--", p).stdout.strip()]', "if False]")),
    ("development seeds below 9100", "t_runner", (RU, "DEV_FROM = 9100", "DEV_FROM = 3000")),
    ("a development run may write next to the study's folder", "t_runner", (RU, "if in_folder(out, HOME):", "if in_folder(out, DIR):")),
    ("upper case in the folder's name gets past the guard", "t_runner",
     (RU, "(f.lower() + os.sep).startswith(s.lower()", "(f + os.sep).startswith(s")),
    ("a constant of the specification is not compared", "t_spec", (RU, "bad = [k for k in want if", 'bad = [k for k in want if k != "adam" and')),
    # ---- the launcher
    ("fine runs before sigma^2 is frozen", "t_launcher", (LAUNCHER, "for part in train emulator coarse noise fine gate",
                                                          "for part in train emulator coarse fine noise gate")),
    ("fine runs at the same time as the coarse ones", "t_launcher",
     (LAUNCHER, '-I{} /bin/bash "$SELF" --one {}\n', '-I{} /bin/bash "$SELF" --one {} &\n  [ $part = fine ] && wait\n')),
    ("the launcher goes on after a failed job", "t_launcher", (LAUNCHER, '  [ $missing -eq 0 ] || { echo "ALLDONE $(date)" >> "$LOG"; exit 1; }\n',
                                                               "")),
    ("the launcher forgets --study", "t_launcher", (LAUNCHER, "then KIND=--study; LOG=figs", 'then KIND=""; LOG=figs')),
    ("the launcher counts Finder's files as uncommitted", "t_launcher", (LAUNCHER, """grep -Evc '/\\.DS_Store"?$'""", "grep -c .")),
    ("finished jobs run again", "t_launcher", (LAUNCHER, '  [ -s "$O/$2.json" ] && exit 0\n', "")),
    ("the launcher starts although the manifest was refused", "t_launcher",
     (LAUNCHER, '  stop "the seeds, the folder, the committed code', '  echo "the seeds, the folder, the committed code')),
    ("a development launch without its folder starts the study", "t_launcher", (LAUNCHER, "[ $nset -eq 1 ] && stop", "[ $nset -eq 9 ] && stop")),
]


def copy(to: Path) -> None:
    (to / P).mkdir(parents=True)
    for f in sorted((ROOT / P).glob("*.py")):
        shutil.copy(f, to / P / f.name)
    for f in (SPEC, LAUNCHER):
        (to / f).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(ROOT / f, to / f)


def check(root: Path, tests: str) -> tuple:
    """(kind: passed, failed, crashed or hangs; the words) of the checks on a copy."""
    env = {k: v for k, v in os.environ.items() if not k.startswith(("BRPC_", "PYTHONPATH"))}
    try:
        r = subprocess.run([sys.executable, "-m", "tools.factory_des.test_v518", *tests.split()], cwd=root, capture_output=True, text=True,
                           timeout=60 + 15 * len(tests.split()), env=dict(env, OMP_NUM_THREADS="1", PYTHONDONTWRITEBYTECODE="1"))
    except subprocess.TimeoutExpired:
        return "hangs", ""
    said = [v[6:] for v in r.stdout.splitlines() if v.startswith("FAIL")]
    if r.returncode == 0:
        return "passed", ""
    return ("failed", said[0]) if said else ("crashed", (r.stderr.strip().splitlines() or ["no words"])[-1])


def main(argv=None) -> int:
    pick, t0, bad = [int(v) for v in (sys.argv[1:] if argv is None else argv)], time.perf_counter(), []
    todo = [(k, *f) for k, f in enumerate(FAULTS, 1) if not pick or k in pick]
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
