"""Faults injected on purpose into v5.21 and into v5.12's companion: every one of them must make a check of test_v521.py fail.  Run from the repository root:

    python -m tools.recall_nine.faults_v521 [number ... | from-to]

As faults_v520.py: a fault is one or more edits of a temporary copy of this package, of the two launchers, of the two specifications and of .gitignore; before an edit its text must occur
exactly once in its file (all of them are looked up first, before any check runs).  calib/, the other packages and the data files are links to the repository's, and no edited
file may be one.  The named checks then run on the copy, one process at a time, and one of them has to fail with its own words, not by a crash (a crash is shown as one and
counts as not caught unless the fault says so).  Before the faults the unchanged copy has to pass every check that is named.  Development seeds and artificial responses
only, as in the checks."""
from __future__ import annotations

import os
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SP, SQ = "docs/notes/v521_spec.md", "docs/notes/v521_companion_spec.md"
LV, LC = "figs/recall/logs/s21_v521_run.sh", "figs/recall/logs/s21_companion_run.sh"
P, GI = "tools/recall_nine/", ".gitignore"
LINKS = ("calib", *(f"tools/{d}" for d in ("recall_refit", "recall_emulator", "recall_grid", "recall_const", "recall_explore")), "physical_data.csv", "factory_aggregated.npz",
         "nn_std.bundle.joblib", "figs/recall/s06", "figs/recall/logs/s12_v512_run.sh")
NE, ST, SC, RE, RU, VR, CR = (f"{P}{f}.py" for f in ("networks", "streams", "scores", "report", "runner", "run_v521", "run_companion"))
CRASH = "stops by itself"                                # the code notices the fault before a check does

# (what, checks, edits (file, old, new) ..[, CRASH])
FAULTS = [
    # ---- the networks and F's match with E
    ("F with nothing but E's number: other batches", "t_match", (NE, "        if kind == SIX and not seen:\n", "        if False:\n")),
    ("... seen in the networks themselves", "t_recipe", (NE, "        if kind == SIX and not seen:\n", "        if False:\n")),
    ("F with E's first order in every epoch", "t_match", (NE, "        if kind == SIX and not seen:\n", "        if kind == SIX:\n")),
    ("F's generator as after a six-input network", "t_match", (NE, "zip((WIDTH[NINE], *L.HIDDEN)", "zip((WIDTH[kind], *L.HIDDEN)")),
    ("the exchange of the generator is not undone", "t_match", (NE, "    finally:\n        L.epoch_order = real\n", "    finally:\n        pass\n")),
    ("E with another training seed", "t_recipe", (NE, "net, rec = N.fit(NINE, seed, r, u)", "net, rec = N.fit(NINE, seed + 1, r, u)")),
    ("F on the last six features", "t_match", (NE, "((F - mean) / sd)[:, :k]", "((F - mean) / sd)[:, -k:]")),
    ("... seen in the networks themselves", "t_recipe", (NE, "((F - mean) / sd)[:, :k]", "((F - mean) / sd)[:, -k:]")),
    ("F's inputs not standardised", "t_match", (NE, "((F - mean) / sd)[:, :k]", "F[:, :k]")),
    ("F with half of E's budget", "t_match", (NE, "u, int(seed), N.EPOCHS)", "u, int(seed), N.EPOCHS // 2)")),
    ("F with other validation rows", "t_match", (NE, "u, int(seed), N.EPOCHS)", "u, int(seed) + 1, N.EPOCHS)")),
    ("F saved with another mean", "t_emulators", (NE, "w, mean[:k], sd[:k])", "w, mean[:k] * 0, sd[:k])"), CRASH),
    ("another order of the batches goes unnoticed", "t_match t_runner", (NE, 'e["orders"][:n] != f["orders"][:n])', "False)")),
    ("only the first epoch's order is compared", "t_match", (NE, 'n = min(len(e["orders"]), len(f["orders"]))', 'n = min(1, len(e["orders"]), len(f["orders"]))')),
    ("a training without any order counts as matched", "t_match", (NE, "* (not n or e", "* (e")),
    ("a training seed twice", "t_emulators t_seeds", (NE, "    if len(set(seeds)) != len(seeds):\n", "    if False:\n")),
    ("ensembles that are not five in a row", "t_emulators", (NE, "    if bad:\n        fail(f\"no ensemble", "    if False:\n        fail(f\"no ensemble")),
    ("two networks under one digest", "t_emulators", (NE, "        if twice:\n", "        if False:\n")),
    ("... seen by the freeze", "t_runner", (NE, "        if twice:\n", "        if False:\n")),
    # ---- a network's digest is that of its file
    ("the digest of a network that is written once more", "t_emulators", (NE, "return {k: n.digest for k, n in self.networks.items()}",
                                                                          "return {k: hashlib.sha256(n.content()).hexdigest() for k, n in self.networks.items()}")),
    ("... seen by the filter's guard", "t_real", (NE, "return {k: n.digest for k, n in self.networks.items()}", "return {k: hashlib.sha256(n.content()).hexdigest() for k, n in self.networks.items()}"), CRASH),
    ("... seen by the companion's `ready`", "t_companion", (NE, "return {k: n.digest for k, n in self.networks.items()}",
                                                            "return {k: hashlib.sha256(n.content()).hexdigest() for k, n in self.networks.items()}")),
    ("networks built in memory pass with a record that names no digest", "t_real", (NE, "        if none:\n", "        if False:\n"), (NE, "return {k: n.digest for", 'return {k: getattr(n, "digest", None) for')),
    ("... with a record of their contents", "t_real", (NE, "        if none:\n", "        if False:\n"),
     (NE, "return {k: n.digest for k, n in self.networks.items()}", 'return {k: getattr(n, "digest", None) or hashlib.sha256(n.content()).hexdigest() for k, n in self.networks.items()}')),
    ("a loaded network does not keep its digest", "t_emulators", (NE, "    n.digest = sha256\n", ""), CRASH),
    ("a loaded network can be changed", "t_emulators", (NE, "v.setflags(write=False)", "v.setflags(write=True)")),
    ("the companion's launch and `ready` do not ask the filter jobs' guard", "t_companion", (CR, "        R.admitted(emulators(folder, frozen), frozen)\n", "")),
    ("... or ask another one", "t_real t_companion", (RU, "    if not F.frozen_in(freeze, emu):\n", "    if not freeze:\n")),
    # ---- the emulators
    ("an ensemble is its first network", "t_emulators", (NE, "for n in five], axis=0).reshape", "for n in five[:1]], axis=0).reshape")),
    ("an ensemble is the median of its networks", "t_emulators", (NE, "out[name] = np.mean([", "out[name] = np.median([")),
    ("... seen against v5.20's arm E", "t_recipe", (NE, "out[name] = np.mean([", "out[name] = np.median([")),
    ("all ensembles are the first", "t_emulators", (NE, "for n in five], axis=0).reshape", "for n in next(iter(self.sets.values()))], axis=0).reshape")),
    ("networks on different scalings", "t_emulators", (NE, "            if any(len(n.mean) != WIDTH", "            if False and any(len(n.mean) != WIDTH")),
    ("F evaluated on the last six features", "t_emulators", (NE, "Z = {k: Z[:, :k].copy()", "Z = {k: Z[:, -k:].copy()")),
    ("the ensembles get the standardised theta", "t_emulators", (NE, "np.asarray(theta_s, float).reshape(-1) * e.theta_sd + e.theta_mu", "np.asarray(theta_s, float).reshape(-1)")),
    ("the ensembles get the standardised inputs", "t_emulators", (NE, " * e.xs.scale_ + e.xs.mean_", "")),
    ("B without its correction", "t_emulators", (NE, 'out["A"] + p.corr(theta_s)[:, None]', 'out["A"]')),
    ("the restricted freeze record keeps every kind", "t_emulators", (NE, ' if v.get("kind") in kinds}', "}")),
    ("... seen by the filter's guard", "t_real", (NE, ' if v.get("kind") in kinds}', "}"), CRASH),
    ("emulators that hide that they hold new networks", "t_real", (NE, "        return bool(self.sets)", "        return False")),
    # ---- the companion's streams
    ("the panels' streams with the emulator's responses", "t_panels", (ST, 'response="real", panels=', 'response="emu", panels=')),
    ("the panels' streams in v5.5's geometry", "t_panels", (ST, "row_split=R.V512", 'row_split="v55"'), CRASH),
    ("the panels' streams on another split", "t_panels", (ST, "split_id=int(split), response", "split_id=int(split) + 1, response")),
    ("the panels' streams on another panel", "t_panels", (ST, "R.make_real_stream(name, int(seed), batch", "R.make_real_stream(name, max(P.seeds), batch")),
    ("B's amplitude from the emulator's responses", "t_panels", (ST, 'st.seed, st.split, "real")', 'st.seed, st.split, "emu")')),
    ("B's calibration rows of another block", "t_panels", (ST, 'st.seed, st.split, "real")', 'st.seed, st.split + 1, "real")'), CRASH),
    ("B's calibration rows of another panel", "t_panels", (ST, 'st.seed, st.split, "real")', 'min(st.panels.seeds), st.split, "real")'), CRASH),
    ("calibration rows of B inside the stream", "t_panels", (ST, 'if not r["rows"] or used & set(r["rows"]):', 'if not r["rows"]:')),
    ("B in v5.5's shape", "t_panels", (ST, 'p.corr_form, p.corr_a = "v57", a', "p.corr_a = a")),
    ("B's correction written into the common problem", "t_panels", (ST, "p = copy.copy(C.context().prob)", "p = C.context().prob")),
    ("a panel file of any origin in development", "t_panels", (ST, '    if P.kind != "delivered" and not P.manifest.get("generator"):', "    if False:")),
    ("the stream's first segment counts as a first visit", "t_panels", (ST, "visits=[S.START] + ", "visits=[S.FIRST] + ")),
    ("first visits and revisits exchanged", "t_panels", (ST, '[S.REVISIT if s["revisit"] else S.FIRST', '[S.FIRST if s["revisit"] else S.REVISIT')),
    ("development panels pass for the delivered ones", "t_panels", (ST, 'real=P.kind == "delivered"', "real=True")),
    ("the delivered panels pass for artificial ones", "t_companion", (ST, 'real=P.kind == "delivered"', "real=False")),
    ("the companion's streams with the other studies' guard on v5.12's seeds", "t_companion", (ST, "    P, (name, rows, _) = panels(csv), S.GEOMETRY[part]\n",
                                                                                             "    P, (name, rows, _) = panels(csv), S.GEOMETRY[part]\n    C.check_seed('v514', int(seed), False)\n")),
    # ---- the exact set of the conditions
    ("conditions compared by their number alone", "t_required", (SC, 'for k in want if k not in got]', "for k in want[len(got):]]"),
     (SC, 'for k in dict.fromkeys(got) if k not in want]', "for k in ()]"), (SC, "for k in dict.fromkeys(got) if got.count(k) > 1]", "for k in ()]")),
    ("a condition that is missing goes unnoticed", "t_required", (SC, 'for k in want if k not in got]', "for k in ()]")),
    ("a condition the specification does not have goes unnoticed", "t_required", (SC, 'for k in dict.fromkeys(got) if k not in want]', "for k in ()]")),
    ("a condition twice goes unnoticed", "t_required", (SC, "for k in dict.fromkeys(got) if got.count(k) > 1]", "for k in ()]")),
    ("a value that is no number goes unnoticed", "t_required", (SC, 'if not (math.isfinite(c["value"]) and math.isfinite(c["limit"]))]', 'if not math.isfinite(c["limit"])]')),
    ("a limit that is no number goes unnoticed", "t_required", (SC, 'if not (math.isfinite(c["value"]) and math.isfinite(c["limit"]))]', 'if not math.isfinite(c["value"])]')),
    ("the settings are not compared", "t_required", (SC, 'want, got = required(ensembles, mode0), [(c["reading"], c["setting"], c["what"], c["op"]) for c in rows]',
                                                    'want, got = required(ensembles, mode0), [(c["reading"], w[1], c["what"], c["op"]) for c, w in zip(rows, sorted(required(ensembles, mode0)))]')),
    ("mode 0 is not required", "t_required", (SC, '("1", "mode 0", "RMSE, E / A", "<=")] * bool(mode0)', '("1", "mode 0", "RMSE, E / A", "<=")] * 0')),
    ("one level is not required", "t_required", (SC, '("2", setting, "coverage at 25 min, A - E", "<="),', "")),
    ("a verdict whatever is missing", "t_required", (RU, "    if bad:\n        fail(f\"not the conditions of the specification", "    if False:\n        fail(f\"not the conditions of the specification")),
    ("the conditions of twenty ensembles asked of any number", "t_runner", (RU, 'X.defects(r["main"]["conditions"], len(m["seeds"]["ensembles"]),', 'X.defects(r["main"]["conditions"], 20,'), CRASH),
    ("mode 0 asked of the companion's report", "t_companion", (RU, 'len(m["seeds"]["ensembles"]), me.MODE0)', 'len(m["seeds"]["ensembles"]), True)'), CRASH),
    ("mode 0 asked only of results that have it", "t_required", (RU, 'len(m["seeds"]["ensembles"]), me.MODE0)', 'len(m["seeds"]["ensembles"]), S.MODE0 in r["parts"])')),
    ("the number of ensembles asked is that of the results", "t_required", (RU, 'len(m["seeds"]["ensembles"]), me.MODE0)', 'len(r["ensembles"]), me.MODE0)')),
    ("v5.21 does not ask for mode 0", "t_spec", (VR, "MODE0 = True  ", "MODE0 = False  ")),
    ("the companion asks for mode 0", "t_spec", (CR, "MODE0 = False  ", "MODE0 = True  ")),
    ("whether v5.21 asks for mode 0 is not compared with its specification", "t_spec", (VR, " or MODE0 is not True:\n", ":\n")),
    ("whether the companion does is not", "t_spec", (CR, "    if MODE0 is not False or ", "    if ")),
    # ---- aggregation and readings
    ("E without its last ensemble", "t_aggregate", (SC, "for a in arm]))", "for a in list(arm)[:-1] or arm]))")),
    ("the first-visit ratio averaged over the ensembles", "t_aggregate", (SC, 'value(T, E, part, "veto", "first") / value(T, E, part, "flat", "first")',
                                                                           'float(np.mean([value(T, [q], part, "veto", "first") / value(T, [q], part, "flat", "first") for q in E]))')),
    ("5 and 10 min: better instead of worse", "t_conditions", (SC, 'min, E - A", e - a, "<=", L["low"]', 'min, E - A", a - e, "<=", L["low"]')),
    ("mode 0 held to the streams' limit", "t_conditions", (SC, 'e / a, "<=", L["mode0"])', 'e / a, "<=", L["rmse"])')),
    ("mode 0 asked of the companion", "t_conditions", (SC, '    if mode0:\n        e, a = pair(S.MODE0, "flat", "rmse")', '    if True:\n        e, a = pair(S.MODE0, "flat", "rmse") if mode0 else (1.0, 1.0)')),
    ("the overall loss of coverage with the other sign", "t_conditions", (SC, 'A - E", a - e, "<=", L["lost"])', 'A - E", e - a, "<=", L["lost"])')),
    ("the loss of coverage at a level held to the overall limit", "t_conditions", (SC, 'L["lost_level"])', 'L["lost"])')),
    ("the interval score may only be worse", "t_conditions", (SC, 'e - a, "<=", L["score"])', 'a - e, "<=", L["score"])')),
    ("coverage asked of A", "t_conditions", (SC, 'E", e, ">=", L["coverage"])', 'E", a, ">=", L["coverage"])')),
    ("ensembles counted that are better in each of the eight", "t_conditions", (SC, 'sum(v["average"] for v in better(T, E).values())', 'sum(v["separately"] == 8 for v in better(T, E).values())')),
    ("an ensemble better on average without the veto", "t_conditions", (SC, "cells: Sequence[tuple] = CELLS)", "cells: Sequence[tuple] = CELLS[::2])")),
    ("no first-visit condition for P20", "t_conditions", (SC, "    for part in S.STREAMS:\n        add(\"3\"", "    for part in S.STREAMS[:3]:\n        add(\"3\"")),
    ("a negative reference gain lowers the limit below 0", "t_conditions", (SC, 'M.gain_limit(gain(T, "A", part), L["gain"])', 'gain(T, "A", part) * L["gain"]')),
    ("the gain is veto minus flat", "t_conditions", (SC, 'return value(T, arm, part, "flat", "rev") - value(T, arm, part, "veto", "rev")', 'return value(T, arm, part, "veto", "rev") - value(T, arm, part, "flat", "rev")')),
    ("the sd over n ensembles", "t_conditions", (SC, "sd = v.std(0, ddof=1)", "sd = v.std(0, ddof=0)")),
    ("no ensemble is left out", "t_conditions", (SC, "[x for x in E if x != e]", "list(E)")),
    ("a two-sided bound for the share of draws", "t_conditions", (SC, "beta.ppf(0.05,", "beta.ppf(0.025,")),
    ("the tables without 30 min are those with it", "t_aggregate", (SC, "no30=SC.table(runs, without=(30,))", "no30=SC.table(runs)")),
    ("every panel is the first one", "t_aggregate", (SC, "v[i:i + 1]", "v[:1]")),
    ("the panels in the order they were given", "t_aggregate", (SC, "enumerate(sorted(panels))", "enumerate(panels)")),
    ("mode 0 below 5 min with the batches at 5 min", "t_mode0", (SC, 'a["theta"] < SC.INSIDE[0] - SC.TOL', 'a["theta"] <= SC.INSIDE[0]')),
    ("mode 0: smallest and largest exchanged", "t_mode0", (SC, "low=float(min(r[0] for r in rows))", "low=float(max(r[0] for r in rows))")),
    ("mode 0: the predictions' error of all ensembles together", "t_mode0", (SC, "one[arm] = dict(rmse=float(m[0])", "one[arm] = dict(rmse=float(np.sqrt(np.mean([r[0] ** 2 for r in rows])))")),
    # ---- E against F and against B
    ("every ensemble against F's first", "t_against", (SC, "[(e, partner(e, other)) for e in E]", "[(e, partner(E[0], other)) for e in E]")),
    ("better by the ratio alone", "t_against", (SC, '"better" if ratio <= L and lower >= asked', '"better" if ratio <= L')),
    ("better by the number of pairs alone", "t_against", (SC, '"better" if ratio <= L and lower >= asked', '"better" if lower >= asked')),
    ("worse as soon as the ratio is above 1", "t_against", (SC, "1.0 / ratio <= L and higher >= asked", "ratio > 1.0 and higher >= asked")),
    ("an equal number counts as lower", "t_against", (SC, "int((mine < theirs).sum())", "int((mine <= theirs).sum())")),
    ("F compared where B is defined", "t_against", (SC, '(partner(E[0], other), *c, "rmse") in T]', '("B", *c, "rmse") in T]')),
    ("another limit for the comparison", "t_against", (SC, 'SC.LIMITS["rmse"] + SC.TOL', "1.0 + SC.TOL")),
    ("a conclusion without a number", "t_against", (SC, "    if not math.isfinite(ratio):\n", "    if False:\n")),
    ("the sd of the differences over n", "t_against", (SC, "float(d.std(ddof=1))", "float(d.std(ddof=0))")),
    ("the words of better and worse exchanged", "t_against", (SC, '("B", "better"): "E does', '("B", "worse"): "E does'), (SC, '("B", "worse"): "the file', '("B", "better"): "the file')),
    ("coverage of the comparison with the other sign", "t_against", (SC, "diff = lambda what: value(T, E, *c, what) - value(T, rest, *c, what)", "diff = lambda what: value(T, rest, *c, what) - value(T, E, *c, what)")),
    ("the largest ratio is the smallest", "t_against", (SC, 'largest=max(each,', 'largest=min(each,')),
    # ---- the report
    ("the verdict is not the first sentence", "t_report", (RE, 'verdict(r, m), "",\n             "Emulators: "', '"Emulators below.", "", verdict(r, m), "",\n             "Emulators: "')),
    ("a fail told as a pass", "t_report", (RE, '    if main["passed"]:\n', '    if main["met"]["1"]:\n')),
    ("a development run is not marked", "t_report", (RE, '    if m["development"]:\n', "    if False:\n")),
    ("reading 1's sentence whatever reading 1 says", "t_report", (RE, 't["one"] * main["met"]["1"]', 't["one"]')),
    ("no word that v5.12 stays", "t_report", (RE, " Neither changes v5.12. No rescue", " No rescue")),
    ("the companion's pass told as more", "t_report", (RE, "of the same simulator in that sense, no more.", "of the same simulator.")),
    ("an improvement in every panel, whatever the panels say", "t_report", (RE, "in {k or 'none'} of the {n} panels", "in {n} of the {n} panels")),
    ("no word that the improvement is not unanimous", "t_report", (RE, "{', so the improvement is not unanimous' * (0 < k < n)}", "")),
    ("a panel's improvement is that of the average", "t_report", (SC, 'lower=over(t, E) < over(t, "A")', 'lower=over(T["all"], E) < over(T["all"], "A")')),
    ("a reading 1 that holds told without the three panels", "t_report", (RE, "Reading 1 holds: averaged over the three panels the gain", "Reading 1 holds: the gain")),
    ("the training of a development run told as the simulator's", "t_report t_runner", (RE, "\"artificial responses at the inputs of the simulator's rows\" if m[\"development\"] else", '"" if False else')),
    ("v5.21's artificial responses told as the plant's", "t_runner", (VR, 'those of the streams" if m["development"] else', 'those of the streams" if False else')),
    ("the companion's artificial responses told as the panels'", "t_companion", (CR, "\"learned A's curve + noise\" if g else", "\"learned A's curve + noise\" if False else")),
    ("the misses are not listed", "t_report", (RE, '*conditions(r), misses(r["main"]), ""', '*conditions(r), ""')),
    ("a missed condition shown as met when one ensemble meets it", "t_report", (RE, 'yn(c["met"]), f4(e["sd"])', 'yn(e["met"] > 0), f4(e["sd"])')),
    ("the largest value is the smallest", "t_report", (RE, 'num(c, e["high"])', 'num(c, e["low"])')),
    ("the values without 30 min are those with it", "t_report", (RE, 'num(c, x["value"])] for c, e, x in zip(', 'num(c, c["value"])] for c, e, x in zip(')),
    ("the RMSE without 30 min is the one with it", "t_report", (RE, '*grid(r, "rmse", "no30")', '*grid(r, "rmse")')),
    ("the early batches without 30 min are those with it", "t_report", (RE, '*memory(r, "no30")', '*memory(r, "all")')),
    ("every ensemble without 30 min is the one with it", "t_report", (RE, '*by_ensemble(r, "_no30")', "*by_ensemble(r)")),
    ("the conditions that do not turn", "t_report", (RE, 'if full[key(c)] != c["met"]]', 'if full[key(c)] == c["met"]]')),
    ("the turn of the number of ensembles is not told", "t_report", (RE, 'if full[key(c)] != c["met"]]', 'if not words(c) and full[key(c)] != c["met"]]')),
    ("the excess of the first visits with the other sign", "t_report", (RE, 'sg(b["first"] - f["first"])', 'sg(f["first"] - b["first"])')),
    ("a panel's missed conditions without a mark", "t_report", (RE, '" !" * (not x["conditions"][i]["met"]) for x in ps.values())', '"" for x in ps.values())')),
    ("an ensemble's missed conditions without a mark", "t_report", (RE, '" !" * (not x["conditions"][i]["met"]) for x in alone.values())', '"" for x in alone.values())')),
    ("E against F tells E against B", "t_report", (RE, 'lines += [f"### E against {o}", *compared(c)]', 'lines += [f"### E against {o}", *compared(r["against"]["B"])]')),
    ("the comparison without 30 min is the one with it", "t_report", (RE, 'for o, c in r["against_no30"].items())', 'for o, c in r["against"].items())')),
    ("ensembles lower in most combinations counted as lower in each", "t_report", (RE, "sum(x['separately'] == 8 for x", "sum(x['separately'] >= 1 for x")),
    ("the coverage by level is the RMSE", "t_report", (RE, '*levels(r, "coverage", f4)', '*levels(r, "rmse", f4) ')),
    ("the ensembles' training is not told", "t_report", (RE, "    if fits:\n", "    if False:\n")),
    # ---- the manifest and the guards
    ("a module that is not in the manifest goes unnoticed", "t_runner", (RU, "    if more:\n        fail(f\"imported", "    if False:\n        fail(f\"imported")),
    ("... or stops every job: PyTorch's files that do not exist", "t_code", (RU, "if f and os.path.isfile(f)}", "if f}")),
    ("scores.py is not in the manifest", "t_code", (RU, 'recall_nine=("networks", "streams", "scores", "report",', 'recall_nine=("networks", "streams", "report",')),
    ("v5.20's scores are not in the manifest", "t_code", (RU, '"streams", "filters", "scores", "report", "run_v520")', '"streams", "filters", "report", "run_v520")')),
    ("calib's digest from the names alone", "t_code", (RU, 'f"{p.relative_to(ROOT)} {sha256(p)}\\n"', 'f"{p.relative_to(ROOT)}\\n"')),
    ("the companion's specification is not in the manifest", "t_code", (RU, "    return {p: sha256(ROOT / p) for p in SPECS}", "    return {p: sha256(ROOT / p) for p in SPECS[:1]}")),
    ("another file than the one in use", "t_spec", (RU, "    if not d[BUNDLE].startswith(BUNDLE_SHA):", "    if False:")),
    ("the study from uncommitted files", "t_runner", (RU, "    bad = uncommitted()\n    if bad:\n", "    bad = uncommitted()\n    if False:\n")),
    ("committed files checked at the launch only", "t_runner", (RU, "        check_launch(me, a.out, a.study)\n        rec = job(", "        rec = job(")),
    ("the study in any folder", "t_runner", (RU, "    if os.path.realpath(out) != os.path.realpath(ROOT / me.DIR):", "    if False:")),
    ("development in the studies' folders", "t_runner", (RU, "        if inside:\n", "        if False:\n")),
    ("... in the companion's", "t_runner", (RU, "inside = [d for d in FOLDERS if", "inside = [d for d in FOLDERS[:1] if")),
    ("calib need not be committed", "t_committed", (RU, 'COMMITTED = ("calib", *(', "COMMITTED = (*(")),
    ("the companion's specification need not be committed", "t_committed", (RU, "*LAUNCHERS, *SPECS, *C.DATA)", "*LAUNCHERS, SPECS[0], *C.DATA)")),
    ("a launcher that was never added", "t_committed", (RU, ' + [f"not in HEAD: {p}" for p in paths if p not in held]', "")),
    ("the paths asked for are not the ones looked at", "t_committed", (RU, '"--untracked-files=all", "--", *paths)', '"--untracked-files=all", "--", *COMMITTED)')),
    ("the question takes git's lock", "t_committed", (RU, '"--no-optional-locks", *a]', "*a]")),
    ("no word on a launcher that was made executable", "t_runner", (RU, "* any(f in v for v in bad for f in LAUNCHERS)", "* 0")),
    ("Finder's files stop v5.12's comparison with its tag", "t_committed", (GI, ".DS_Store\n", "")),
    ("no word on a library that was updated", "t_runner", (RU, '* any(v.startswith("versions ") for v in diff)', "* 0")),
    ("other files are left out like Finder's", "t_committed", (RU, '.split("/")[-1] != ".DS_Store"]', '.split("/")[-1].endswith(".DS_Store") is False]')),
    ("another library goes unnoticed at a later launch", "t_runner", (RU, '("source", "design", "versions", "code", "data", "specs") for k in sorted({*now[a], *old', '("source", "design", "code", "data", "specs") for k in sorted({*now[a], *old')),
    ("other sources go unnoticed at a later launch", "t_companion", (RU, '("source", "design", "versions", "code", "data", "specs") for k in sorted({*now[a], *old', '("design", "versions", "code", "data", "specs") for k in sorted({*now[a], *old')),
    ("an edit during the study goes unnoticed", "t_runner", (RU, 'diff = changed(m, now) or ["key"] * (m["key"] != now["key"])', "diff = []")),
    ("the constants are not checked at the launch", "t_runner", (RU, "        me.precheck()\n        m = make_manifest(", "        m = make_manifest(")),
    ("no order of the parts", "t_runner", (RU, '    check_order(me, out, part, m["seeds"])\n', "")),
    ("the freeze waits for no network", "t_runner", (RU, "before = me.PARTS[:me.PARTS.index(part)]", "before = me.PARTS[1:me.PARTS.index(part)]")),
    ("a study's folder taken for a development run's", "t_runner", (RU, ' or m.get("development") is not (not real):', ":")),
    ("records of another launch", "t_runner", (RU, 'dict(name=name, manifest=m["key"], development=', "dict(name=name, development=")),
    ("records of another freeze", "t_runner", (RU, "names=list(names), freeze=digest)", "names=list(names))")),
    ("records of another list of emulators", "t_runner", (RU, 'real=not m["development"], names=list(names), freeze', 'real=not m["development"], freeze')),
    ("arrays that are not the ones written", "t_runner", (RU, '["arrays"] * (not f.is_file() or sha256(f) != rec.get("arrays"))', '["arrays"] * (not f.is_file())')),
    ("arrays of another design", "t_runner", (RU, "bad = [k for k, v in q.items() if not np.array_equal(a[k], v)] + ", "bad = [] + ")),
    ("borrowed laws where the rule does not fire", "t_runner", (RU, '        bad += ["flat"] * (', '        bad += ["flat"] * 0 * (')),
    ("intervals out of order", "t_runner", (RU, "and (lo <= hi).all() and", "and")),
    ("intervals that leave the box", "t_runner", (RU, " and lo.min() > 1 - 1e-6 and hi.max() < 30 + 1e-6))", "))")),
    ("a PIT that is none", "t_runner", (RU, '["pit"] * (not ((pit >= 0) & (pit <= 1 + 1e-12)).all())', "[]")),
    ("evidence that is no number", "t_runner", (RU, ' + ["evidence"] * (not np.isfinite(a["ev"][:, a["fired"]]).all())', "")),
    ("the networks are loaded whatever their digest", "t_runner", (RU, 'load(Path(folder) / f"{k}.npz", v["sha256"])', 'load(Path(folder) / f"{k}.npz", sha256(Path(folder) / f"{k}.npz"))')),
    ("the filter's guard does not get the freeze record", "t_runner", (RU, "F.record(st, emu, freeze)", "F.record(st, emu)"), CRASH),
    ("the report's text before its record", "t_runner", (RU, '    write_json(Path(out) / f"{name}.json", rec)          # last', '    text is None or write_bytes(Path(out) / "report.md", text.encode())\n    write_json(Path(out) / f"{name}.json", rec)          # last')),
    ("an earlier report stays while a new one is made", "t_runner", (RU, '    if part == "report":  ', "    if False:  ")),
    ("... its text alone", "t_companion", (RU, 'for f in ("report.md", "report.json"):', 'for f in ("report.json",):')),
    ("a job prints a result", "t_runner", (RU, "print(f\"{me.VERSION}: {a.name}, {rec['seconds']:.1f} s\")", "print(f\"{me.VERSION}: {a.name}, {rec['seconds']:.1f} s\", rec.get('passed', ''))")),
    ("the same splits for every stream seed", "t_seeds", (RU, "[first + 10 * i + j for j", "[first + j for j")),
    # ---- v5.21's runner
    ("other training seeds", "t_spec", (VR, "range(52100, 52200, N.MEMBERS)", "range(52105, 52205, N.MEMBERS)")),
    ("other stream seeds", "t_spec", (VR, "streams=(3700, 3701, 3702))", "streams=(3710, 3711, 3712))")),
    ("the first year's splits", "t_spec", (VR, "SPLITS, SPLIT_FROM = 10, 830", "SPLITS, SPLIT_FROM = 10, 800")),
    ("development ensembles with the study's training seeds", "t_seeds", (VR, "DEV = dict(ensembles=range(9400, 9500)", "DEV = dict(ensembles=range(9400, 60000)")),
    ("development streams with v5.12's and the study's seeds", "t_seeds", (VR, "streams=range(9500, 9600))", "streams=range(1000, 9600))")),
    ("a development ensemble that ends outside its seeds", "t_seeds", (VR, 'for s in (five(v) if k == "ensembles" else [v])]', "for s in [v]]")),
    ("ensembles that share a training seed", "t_seeds", (VR, '    N.groups([s for v in seeds["ensembles"] for s in five(v)])\n', "")),
    ("a stream seed twice", "t_seeds", (VR, '    if len(set(seeds["streams"])) != len(seeds["streams"]):', "    if False:")),
    ("development splits of any number", "t_seeds", (VR, 'if not 1 <= int(given.get("splits") or 0) <= SPLITS or 10', "if 10")),
    ("the study with other seeds than its own", "t_seeds", (VR, "        if given:\n", "        if False:\n")),
    ("B on P20's stream", "t_seeds", (VR, '*(f"B {v}" for v in S.VERSIONS if part in S.CORRECTED)', '*(f"B {v}" for v in S.VERSIONS)')),
    ("a fit job can open the plant's file", "t_physical", (VR, "    no_physical()                                        # from here on", "    # from here on")),
    ("... until its rows are read", "t_runner", (VR, "    no_physical()                                        # from here on", "    # from here on"),
     (VR, "int(name.split(\"_\")[1]), training_rows(m), {}\n", "int(name.split(\"_\")[1]), training_rows(m), {}\n    no_physical()\n")),
    ("the freeze can open the plant's file", "t_physical", (VR, "    no_physical()\n    emu = N.Emulators(", "    emu = N.Emulators(")),
    ("development networks on the simulator's responses", "t_runner", (VR, 'N20.rows(m["seeds"]["ensembles"][0] if m["development"] else None)', "N20.rows(None)")),
    ("the study's networks on artificial responses", "t_runner", (VR, 'N20.rows(m["seeds"]["ensembles"][0] if m["development"] else None)', 'N20.rows(m["seeds"]["ensembles"][0])')),
    ("A's transforms are not verified before the training", "t_runner", (VR, "    N20.same_transforms(r)\n", "")),
    ("a network of F that is not matched is saved", "t_runner", (VR, "        if bad:\n            fail(f\"training seed", "        if False:\n            fail(f\"training seed")),
    ("a network fitted after the freeze", "t_runner", (VR, '    if (Path(out) / "freeze.json").exists():', "    if False:")),
    ("a freeze after a filter job", "t_runner", (VR, "    if late:\n", "    if False:\n")),
    ("a filter job does not check the digests", "t_runner", (VR, "    frozen, digest = check_freeze(out, m)\n    st = S.make(",
                                                            '    frozen, digest = read_json(Path(out) / "freeze.json"), sha256(Path(out) / "freeze.json")\n    st = S.make(')),
    ("the networks' files are not compared", "t_runner", (VR, ' or sha256(f) != nets[k]["sha256"]]', "]")),
    ("... only E's are", "t_runner", (VR, "now: dict, kinds=(NINE, SIX)) -> list:", "now: dict, kinds=(NINE,)) -> list:")),
    ("the records of the training are not compared", "t_runner", (VR, ' or sha256(Path(out) / f"{n}.json") != rec["records"].get(n)]', "]")),
    ("the frozen ensembles are not compared", "t_runner", (VR, '    bad += ["ensembles"] * (', '    bad += ["ensembles"] * 0 * (')),
    ("the frozen networks' seeds and kinds are not compared", "t_runner", (VR, '    bad += ["networks"] * (', '    bad += ["networks"] * 0 * (')),
    ("the frozen code is not compared", "t_runner", (VR, 'for a in ("code", "specs", "data") for k in sorted(', 'for a in ("specs", "data") for k in sorted(')),
    ("the frozen specifications are not compared", "t_runner", (VR, 'for a in ("code", "specs", "data") for k in sorted(', 'for a in ("code", "data") for k in sorted(')),
    ("the freeze record of other versions", "t_runner", (VR, 'for k in ("commit", "versions", "given", "seeds") if rec', 'for k in ("commit", "given", "seeds") if rec')),
    ("development filters on the plant's responses", "t_runner", (VR, 'st = S.make(*stream_of(name, m["seeds"]), real=not m["development"])', 'st = S.make(*stream_of(name, m["seeds"]), real=True)'), CRASH),
    ("the study's filters on artificial responses", "t_runner", (VR, 'st = S.make(*stream_of(name, m["seeds"]), real=not m["development"])', 'st = S.make(*stream_of(name, m["seeds"]), real=False)')),
    ("the report on all ensembles but one", "t_runner", (VR, '[f"E {v}" for v in m["seeds"]["ensembles"]], ("F", "B")', '[f"E {v}" for v in m["seeds"]["ensembles"][:-1]], ("F", "B")'), CRASH),
    ("mode 0 by theta from another run", "t_runner", (VR, "for k, v in runs.items() if k[0] == S.MODE0)", 'for k, v in runs.items() if k[0] == "P20")')),
    # ---- the companion's runner
    ("the companion before v5.12", "t_companion", (CR, 'dict(v512=started(m["source"]["panels"]["sha256"], m["source"]["v512"]))', 'dict(v512="")')),
    ("v5.12 started on any file", "t_companion", (CR, "== (PV.DELIVERED, panels, V512_FULL,", "== (v[1], v[2], V512_FULL,")),
    ("v5.12 started with any code", "t_companion", (CR, 'V512_FULL, frozen["tag"], frozen["commit"]):', "V512_FULL, v[6], v[7]):")),
    ("a development launch of v5.12 is a start", "t_companion", (CR, r"workers \d+ frozen (\S+) (\S+)", r"workers \d+ .*frozen (\S+) (\S+)")),
    ("a launch of some of v5.12's arms or versions is a start", "t_companion", (CR, "(int(v[3]), set(v[4].split()), set(v[5].split()))", "V512_FULL")),
    ("... if only it has 1,080 runs", "t_companion", (CR, "(int(v[3]), set(v[4].split()), set(v[5].split()))", "(int(v[3]), *V512_FULL[1:])")),
    ("... if only it names every arm and version", "t_companion", (CR, "(int(v[3]), set(v[4].split()), set(v[5].split()))", "(V512_FULL[0], set(v[4].split()), set(v[5].split()))")),
    ("v5.12's START line is part of what every job compares", "t_companion", (CR, "    rec, digest = ensembles(R.ROOT / folder, real)\n", "    rec, digest = ensembles(R.ROOT / folder, real)\n    v512 = dict(v512, start=started(P.key, v512)) if real else v512\n")),
    ("every job looks for v5.12's start again", "t_companion", (CR, "    rec, digest = ensembles(R.ROOT / folder, real)\n", "    rec, digest = ensembles(R.ROOT / folder, real)\n    real and started(P.key, v512)\n")),
    ("v5.21's freeze record need not be in git", "t_companion", (CR, "        if bad:\n            fail(f\"v5.21's freeze record and E's", "        if False:\n            fail(f\"v5.21's freeze record and E's")),
    ("... only the record, not E's files", "t_companion t_committed", (CR, "if v[0] == NINE)]", "if False)]")),
    ("... F's files too", "t_companion t_committed", (CR, " if v[0] == NINE)]", ")]")),
    ("v5.12's code is not compared with its tag", "t_companion", (CR, 'v512 = PV.frozen_check(PV.verify(PV.DELIVERED, "delivered"))', 'v512 = dict(PV.verify(PV.DELIVERED, "delivered").get("frozen_code") or dict(tag="recall-v5.12-frozen", commit="a" * 40))')),
    ("a panel file of any kind", "t_companion", (CR, 'PV.verify(PV.DELIVERED, "delivered")', "PV.verify(PV.DELIVERED)")),
    ("the networks of a development run", "t_companion", (CR, "version=V21.VERSION, development=not real)", "version=V21.VERSION)")),
    ("E's files are not compared", "t_companion", (CR, "data=R.data()), (NINE,))", "data=R.data()), ())")),
    ("F's files are asked for", "t_companion", (CR, "data=R.data()), (NINE,))", 'data=R.data()), (NINE, "six"))'), CRASH),
    ("the code need not be that of the freeze", "t_companion", (CR, "dict(code=R.code(), specs=R.specs(), data=R.data())", 'dict(code=rec["code"], specs=R.specs(), data=R.data())')),
    ("the specification need not be that of the freeze", "t_companion", (CR, "dict(code=R.code(), specs=R.specs(), data=R.data())", 'dict(code=R.code(), specs=rec["specs"], data=R.data())')),
    ("the study takes settings", "t_companion", (CR, "    if real and given:\n", "    if False:\n")),
    ("development on the study's networks", "t_companion", (CR, "        if any(R.M.in_folder(folder, str(R.ROOT / d)) for d in R.FOLDERS):", "        if False:")),
    ("development panels of any seeds", "t_companion", (CR, "    if not real and not set(streams) <= set(DEV_PANELS):", "    if False:")),
    ("development on the delivered panels", "t_companion", (CR, 'PV.verify(given["panels"], "development")', 'PV.verify(given["panels"])')),
    ("other splits than v5.12's", "t_companion", (CR, "[PV.study_ids(s) for s in streams] if real else", "R.split_ids(DEV_SPLIT_FROM, streams, SPLITS) if real else")),
    ("a panel's record without its id", "t_companion", (CR, "panel=st.panels.panel(st.seed))", "panel=str(st.seed))")),
    ("the panels are not reported alone", "t_companion", (CR, '("B",), False, m["seeds"]["streams"])', '("B",), False)')),
    ("other library versions are not named", "t_companion", (CR, "for k, v in then.items() if m[\"versions\"].get(k) != v]", "for k, v in ()]")),
    ("`ready` does not compare v5.12's code with its tag", "t_companion", (CR, "v512, (rec, digest), now = PV.frozen_code(),", 'v512, (rec, digest), now = dict(tag="recall-v5.12-frozen", commit="a" * 40),')),
    ("... nor before the delivery", "t_companion", (CR, 'for k, v in rec["versions"].items() if now.get(k) != v]', "for k, v in ()]")),
    ("the companion's precheck without v5.21's", "t_spec", (CR, "    V21.precheck()\n", "")),
    ("the companion on seven splits", "t_spec", (CR, "SPLITS = PV.SPLITS\n", "SPLITS = 7\n")),
    ("F among the companion's emulators", "t_seeds", (CR, '*(f"E {v}" for v in seeds["ensembles"])]', '*(f"{x} {v}" for x in "EF" for v in seeds["ensembles"])]')),
    # ---- the specifications
    ("another limit in v5.21's specification", "t_spec", (SP, "veto / flat <= 1.02", "veto / flat <= 1.05")),
    ("another number of ensembles in v5.21's specification", "t_spec", (SP, "At least 16 of 20 ensembles", "At least 15 of 20 ensembles")),
    ("other splits in the companion's specification", "t_spec", (SQ, "split ids 500-529, ten per panel", "split ids 500-528, ten per panel")),
    ("the companion's specification with mode 0", "t_spec", (SQ, "true boundaries. No mode 0.", "true boundaries. Mode 0 too.")),
    # ---- the launchers
    *((f"{w}: {name}", tests, (f, old, new)) for w, f, var, code in (("v5.21's launcher", LV, "BRPC_V521", "tools/recall_const tools/recall_explore docs"), ("the companion's launcher", LC, "BRPC_V521C", "tools/recall_const tools/recall_explore docs"))
      for name, tests, old, new in (
          ("another list of files counted", "t_committed", code, "tools/recall_explore docs"),
          ("the next part starts although a job is missing", "t_launcher", '  [ $missing -eq 0 ] || { echo "ALLDONE $(date)" >> "$LOG"; exit 1; }\n', ""),
          ("the study's jobs without --study", "t_launcher", "KIND=--study;", 'KIND="";'),
          ("finished jobs run again", "t_launcher", '  there "$2" && exit 0\n', ""),
          ("a report without its text has ended", "t_launcher", '&& { [ "$1" != report ] || [ -s "$O/report.md" ]; }; }', "; }"),
          ("a report without its text is not missing", "t_launcher", '    there "$n" || {', '    [ -s "$O/$n.json" ] || {'),
          ("half a development launch", "t_launcher", "[ $nset -ne 0 ] && [ $nset -ne 4 ] && stop", "false && stop"),
          ("eight workers", "t_launcher", f"WORKERS=${{{var}_WORKERS:-6}}", f"WORKERS=${{{var}_WORKERS:-8}}"))),
    ("v5.21's launcher: the filters before the freeze", "t_launcher", (LV, "for part in fit freeze filter report; do", "for part in fit filter freeze report; do")),
    ("the companion's launcher: the report before the filters", "t_launcher", (LC, "for part in filter report; do", "for part in report filter; do")),
    ("v5.21's launcher: a refused manifest does not stop it", "t_launcher", (LV, '  stop "the seeds, the folder,', '  echo "the seeds, the folder,')),
    ("the companion's launcher: a refused manifest does not stop it", "t_launcher", (LC, '  stop "the panels, the networks,', '  echo "the panels, the networks,')),
    ("the companion's launcher: a path with blanks falls apart", "t_launcher", (LC, '--panels "$BRPC_V521C_PANELS"', "--panels $BRPC_V521C_PANELS")),
]


def copy(to: Path) -> None:
    """A copy with the files of this version as files of its own and links to everything else it needs."""
    (to / P).mkdir(parents=True)
    for f in (ROOT / P).glob("*.py"):
        shutil.copy(f, to / P / f.name)
    for f in (SP, SQ, LV, LC, GI):
        (to / f).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(ROOT / f, to / f)
    for f in LINKS:
        (to / f).parent.mkdir(parents=True, exist_ok=True)
        (to / f).symlink_to(ROOT / f)


def look(root: Path, edits) -> list:
    """The edits whose text is not there exactly once, or whose file is not the copy's own."""
    return [f"{f}: {(root / f).read_text(encoding='utf-8').count(old)} times: {old[:90]!r}" for f, old, new in edits
            if old == new or (root / f).read_text(encoding="utf-8").count(old) != 1 or not (root / f).resolve().is_relative_to(root) or f.startswith(LINKS)]


def check(root: Path, tests: str) -> tuple:
    """(kind: passed, failed, crashed or hangs; the words) of the checks on a copy, which comes first on the path."""
    env = {k: v for k, v in os.environ.items() if not k.startswith(("BRPC_", "PYTHONPATH"))}
    try:
        r = subprocess.run([sys.executable, "-W", "ignore", "-m", "tools.recall_nine.test_v521", *tests.split()], cwd=root, capture_output=True, text=True,
                           timeout=240 + 180 * len(tests.split()), env=dict(env, OMP_NUM_THREADS="1", PYTHONDONTWRITEBYTECODE="1", PYTHONPATH=str(ROOT)))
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
