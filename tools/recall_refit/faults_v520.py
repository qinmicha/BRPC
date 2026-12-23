"""Faults injected on purpose into v5.20: every one of them must make a check of test_v520.py fail.  Run from the repository root:

    python -m tools.recall_refit.faults_v520 [number ... | from-to]

A fault is one or more edits of a temporary copy of the package, the launcher and the specification; before an edit its text must occur exactly once in its
file (all of them are looked up first, before any check runs).  calib/, the other packages and the data files are links to the repository's, and no edited file
may be one.  The named checks then run on the copy, one process at a time, and one of them has to fail with its own words, not by a crash (a crash is shown as
one and counts as not caught unless the fault says so).  Before the faults the unchanged copy has to pass every check that is named.  Development seeds and
artificial responses only, as in the checks."""
from __future__ import annotations

import os
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SPEC, LAUNCHER = "docs/notes/v520_spec.md", "figs/recall/logs/s20_v520_run.sh"
P = "tools/recall_refit/"
LINKS = ("calib", *(f"tools/{d}" for d in ("recall_emulator", "recall_grid", "recall_const", "recall_explore")), "physical_data.csv", "factory_aggregated.npz",
         "nn_std.bundle.joblib", "figs/recall/s06")
NE, ST, FI, SC, RE, RU = (f"{P}{f}.py" for f in ("networks", "streams", "filters", "scores", "report", "run_v520"))
CRASH = "stops by itself"                                # the code notices the fault before a check does

# (what, checks, edits (file, old, new) ..[, CRASH])
FAULTS = [
    # ---- rows and networks
    ("artificial responses from another theta", "t_rows", (NE, "[at, np.arange(len(at))]", "[at * 0, np.arange(len(at))]")),
    ("development networks learn the simulator's responses", "t_rows", (NE, "        u = own(R.emulator(), r.X, r.theta) + NOISE", "        u = u + NOISE")),
    ("the same noise for every development run", "t_rows", (NE, "[TAG, 1, int(artificial)]", "[TAG, 1, 0]")),
    ("A's constants compared roughly", "t_rows", (NE, "if not np.array_equal(t[k], v)]", "if not np.allclose(t[k], v)]")),
    ("the nine features' first six not compared", "t_rows", (NE, "if bad or not all(np.allclose(v[:6], w, rtol=1e-12, atol=0) for v, w in zip((F.mean(0), F.std(0)), six)):", "if bad:")),
    ("the training seed has no effect: twenty times one network", "t_recipe", (NE, "        with torch_seed(seed):\n", "        with contextlib.nullcontext():\n")),
    ("C with its training seed for the validation rows too", "t_recipe", (NE, "        with torch_seed(seed):\n", "        with contextlib.nullcontext():\n"),
     (NE, "e.theta_s(r.theta)]), u, SPLIT, EPOCHS)", "e.theta_s(r.theta)]), u, int(seed), EPOCHS)")),
    ("the validation rows of another random state", "t_recipe", (NE, "SPLIT = 0  ", "SPLIT = 1  ")),
    ("another random state of the validation rows, seen by the precheck", "t_spec", (NE, "SPLIT = 0  ", "SPLIT = 1  ")),
    ("fewer epochs", "t_spec", (NE, 'L.BUDGETS["full"]["epochs"]', 'L.BUDGETS["small"]["epochs"]')),
    ("C trained on inputs that are not standardised", "t_recipe", (NE, "np.column_stack([e.x_s(r.X), e.theta_s(r.theta)])", "np.column_stack([r.X, r.theta])")),
    ("E's features not standardised", "t_recipe", (NE, "L.train_network((F - mean) / sd, u,", "L.train_network(F - mean, u,")),
    ("E's validation rows not by its own seed", "t_recipe", (NE, "L.train_network((F - mean) / sd, u, int(seed), EPOCHS)", "L.train_network((F - mean) / sd, u, 0, EPOCHS)")),
    ("PyTorch's seed function stays exchanged", "t_recipe", (NE, "        torch.manual_seed = real\n", "        pass\n")),
    ("a training that seeds PyTorch otherwise goes unnoticed", "t_recipe", (NE, "    if calls != [SPLIT]:", "    if False:")),
    ("a network file is loaded whatever its digest", "t_files", (NE, "    if hashlib.sha256(content).hexdigest() != sha256:", "    if False:")),
    ("the layers read back in another order", "t_files", (NE, "for k in range(n)), *((z", "for k in reversed(range(n))), *((z")),
    # ---- emulators
    ("the refits are put into A's own network", "t_emulators", (NE, "    e.net = copy.deepcopy(e.net)\n", "")),
    ("E gets the standardised theta", "t_emulators", (NE, "np.repeat(t, len(X))", "np.repeat(np.asarray(theta_s, float).reshape(-1), len(X))")),
    ("E gets the standardised inputs", "t_emulators", (NE, " * e.xs.scale_ + e.xs.mean_", "")),
    ("E is its first network", "t_emulators", (NE, "tuple(n.weights for n in nets)", "tuple(n.weights for n in nets[:1])")),
    ("E on two different scalings", "t_emulators", (NE, "        if any(n.kind != NINE or not", "        if False and any(n.kind != NINE or not")),
    ("D is the median", "t_emulators", (NE, 'np.mean([out[f"C {s}"] for s in self.c], axis=0)', 'np.median([out[f"C {s}"] for s in self.c], axis=0)')),
    ("D without the first network", "t_emulators", (NE, 'np.mean([out[f"C {s}"] for s in self.c], axis=0)', 'np.mean([out[f"C {s}"] for s in list(self.c)[1:]], axis=0)')),
    ("B without its correction", "t_emulators", (NE, "p.corr(theta_s)[:, None]", "0 * p.corr(theta_s)[:, None]")),
    ("a network of C under another seed", "t_emulators", (NE, "        if any(n.kind != REFIT or n.seed != int(s)", "        if False and any(n.kind != REFIT or n.seed != int(s)")),
    ("diagnostics: residuals at another theta", "t_diagnostics", (NE, "d[level[i] * CH.STEPS, np.arange(len(i))]", "d[level[i], np.arange(len(i))]")),
    ("diagnostics: displacement without the box's weight", "t_diagnostics", (NE, "w = np.where(DA.in_box(r.X), L.IN_BOX_WEIGHT, 1.0)", "w = np.ones(len(u))")),
    # ---- streams
    ("R4 on all 200 rows of a level", "t_streams", (ST, '"R4": ("plant1-replay", 4, "v55")', '"R4": ("plant1-replay", 4, "both")')),
    ("P20 on the 180 rows, which v5.7 does not have", "t_streams", (ST, '"P20": ("plant1", 20, "both")', '"P20": ("plant1", 20, "v55")'), CRASH),
    ("development streams with the plant's responses", "t_streams", (ST, 'response="real" if real else "emu")', 'response="real")')),
    ("the study's streams with artificial responses", "t_streams", (ST, 'response="real" if real else "emu")', 'response="emu")')),
    ("the first segment counts as a first visit", "t_streams", (ST, "visits=[START] + [REVISIT", "visits=[FIRST] + [REVISIT")),
    ("first visits and revisits exchanged", "t_streams", (ST, '[REVISIT if s["revisit"] else FIRST', '[FIRST if s["revisit"] else REVISIT')),
    ("mode 0 in development with the plant's responses", "t_streams", (ST, "st.batches if real else artificial_mode0(st.batches)", "st.batches")),
    ("mode 0's artificial responses at the batch's mean theta", "t_streams", (ST, 'np.diag(emu.y_sim(b["x"], th[on]))', 'emu.y_sim(b["x"], [th[on].mean()])[0]')),
    ("v5.12's stream seeds accepted", "t_streams", (ST, 'if int(seed) in NEVER["seeds"] or (split', "if (split")),
    ("v5.12's splits accepted", "t_streams", (ST, 'int(split) in NEVER["splits"])', "False)")),
    ("B's amplitude always from the plant's residuals", "t_streams", (ST, '"real" if st.real else "emu", form="v57")', '"real", form="v57")')),
    ("B in v5.5's shape", "t_emulators t_streams", (ST, 'p.corr_form, p.corr_a = "v57", a', "p.corr_a = a")),
    ("B's correction written into the common problem", "t_emulators t_streams", (ST, "p = copy.copy(C.context().prob)", "p = C.context().prob")),
    ("calibration rows of B inside the stream", "t_streams", (ST, 'if not r["rows"] or used & set(r["rows"]):', 'if not r["rows"]:')),
    ("batches counted from zero", "t_streams", (ST, "tau + i, i + 1)", "tau + i, i)")),
    # ---- the filter
    ("every arm with A's likelihood", "t_arms", (FI, "super().__init__(sh, POINTS, sh.L[name])", 'super().__init__(sh, POINTS, sh.L["A"])')),
    ("every arm with A's noise variance", "t_arms", (FI, "self.L[k][i] = -0.5 * sse / self.s2[k][i]", 'self.L[k][i] = -0.5 * sse / self.s2["A"][i]')),
    ("the noise variance without its floor", "t_arms", (FI, 'D.s2_value("floor"', 'D.s2_value("nofloor"')),
    ("the noise variance divided by N - 1", "t_arms", (FI, "sse.min(), len(y), 1,", "sse.min(), len(y) - 1, 1,")),
    ("the retrieval with a refit's mean curves", "t_blind", (FI, "        self.emu, self.points = emu,", (
        "        from tools.recall_explore import core\n        if emu.c:\n            p = type(self.prob).__new__(type(self.prob))\n            p.__dict__.update(self.prob.__dict__)\n"
        "            p.emu = next(iter(emu.c.values()))\n            self.mc = D.MeanCurves(p, core.context().mc.P, scale=core.context().c)\n        self.emu, self.points = emu,"))),
    ("a truth enters the filter", "t_blind", (FI, "        pit = below(self.g, self.U, x)\n", "        pit = below(self.g, self.U, x)\n        self.U = self.U - 0.5 * (self.g.x - x) ** 2\n")),
    ("the PIT at the segment's first theta", "t_arms", (FI, "self.truth[int(tau) + n - 1]", "self.truth[int(tau)]")),
    ("the borrowing law's PIT is flat's", "t_arms", (FI, "below(self.g, A.G.mix(self.U, self.H, A.W), x) if sel else pit", "pit")),
    ("the PIT without the end masses", "t_pit", (FI, "np.exp(a - a.max()) / g.w, ", "np.exp(a - a.max()), ")),
    ("the borrowing law is flat's", "t_v517", (FI, '(*(o["borrow"] or o["flat"]), o["pit"][1])', '(*o["flat"], o["pit"][1])')),
    ("the evidence with the other sign", "t_v517", (FI, 'is None else r["out"][k]["ev"] for r in out]', 'is None else -r["out"][k]["ev"] for r in out]')),
    ("evidence 0 where there is no history", "t_v517", (FI, '-math.inf if r["out"][k]["ev"] is None', '0.0 if r["out"][k]["ev"] is None')),
    ("fewer points", "t_v517", (FI, "POINTS = E.POINTS[0]", "POINTS = 601"), CRASH),
    ("fewer points, seen by the precheck", "t_spec", (FI, "POINTS = E.POINTS[0]", "POINTS = 601")),
    ("refits meet the plant's responses at any time", "t_real", (FI, "    if st.real and emu.refitted and", "    if False and st.real and emu.refitted and")),
    ("a freeze record of other networks opens the responses", "t_real", (FI, " and named == emu.digests", "")),
    ("a study's manifest opens the responses", "t_real", (FI, ' and f.get("name") == "freeze"', "")),
    ("a missing condition goes unnoticed", "t_report", (RU, "if n != SC.ASKED or len(main", "if False and len(main")),
    ("the turn of the number of networks is not told", "t_report", (RE, 'if full[key(c)] != c["met"]]', 'if "networks" not in c["what"] and full[key(c)] != c["met"]]')),
    ("... with a development run's freeze record", "t_real", (FI, 'f.get("development") is False and ', "")),
    ("numbers that are none are recorded", "t_real", (FI, '    if not (np.isfinite(a["stat"]).all()', '    if False and not (np.isfinite(a["stat"]).all()')),
    # ---- laws and scores
    ("the veto decided by A's evidence for every emulator", "t_scores", (SC, 'A16.borrows(a["n"], a["fired"], ev, seg)', 'A16.borrows(a["n"], a["fired"], a["ev"][0], seg)')),
    ("the veto decided at every batch", "t_scores", (SC, 'A16.borrows(a["n"], a["fired"], ev, seg)', 'a["fired"] & (ev > A16.CUT)')),
    ("B with a version that has seen the level", "t_scores", (SC, "for L, v in S.PLAN.items():", 'for L, v in {L: "Vall" for L in S.PLAN}.items():')),
    ("30 min counts in the coverage", "t_scores", (SC, "& (th <= INSIDE[1] + TOL), n <= EARLY", ", n <= EARLY")),
    ("early means two batches", "t_scores", (SC, "EARLY = 3\n", "EARLY = 2\n")),
    ("early means two batches, seen by the precheck", "t_spec", (SC, "EARLY = 3\n", "EARLY = 2\n")),
    ("the interval score of a 90 % interval", "t_scores", (SC, "PENALTY = 2.0 / 0.05", "PENALTY = 2.0 / 0.10")),
    ("misses above the interval cost nothing", "t_scores", (SC, " + np.maximum(th - hi, 0.0)", "")),
    ("the stream's first segment among the first visits", "t_scores", (SC, "(visit == S.FIRST)", "(visit != S.REVISIT)")),
    ("the third batch is early and late", "t_scores", (SC, "mean(hit, inside & ~early)", "mean(hit, inside & (n >= EARLY))")),
    ("the RMSE is a mean absolute error", "t_scores", (SC, "rmse=math.sqrt(mean(e ** 2, keep))", "rmse=mean(np.abs(e), keep)")),
    ("no tolerance at the interval ends", "t_scores", (SC, "(lo - TOL <= th) & (th <= hi + TOL)", "(lo <= th) & (th <= hi)")),
    # ---- aggregation and readings
    ("the runs without 30 min are the runs with it", "t_aggregate", (SC, 'keep = ~np.isin(a["level"], without)', 'keep = a["level"] >= 0')),
    ("a stream seed with fewer splits goes unnoticed", "t_aggregate", (SC, "        if len({len(r) for r in rows}) != 1:", "        if False:")),
    ("only the first stream seed", "t_aggregate", (SC, "return float(np.mean([np.mean(v) for v in x]))", "return float(np.mean(x[0]))")),
    ("C without its last network", "t_aggregate", (SC, 'for s in arm]))', 'for s in list(arm)[:-1] or arm]))')),
    ("the first-visit ratio averaged over the networks", "t_readings", (SC, 'value(T, seeds, part, "veto", "first") / value(T, seeds, part, "flat", "first")',
                                                                       'float(np.mean([value(T, [s], part, "veto", "first") / value(T, [s], part, "flat", "first") for s in seeds]))')),
    ("5 and 10 min: better instead of worse", "t_readings", (SC, 'min, C - A", c - a, "<=", L["low"]', 'min, C - A", a - c, "<=", L["low"]')),
    ("mode 0 held to the streams' limit", "t_readings", (SC, 'c / a, "<=", L["mode0"])', 'c / a, "<=", L["rmse"])')),
    ("the overall loss of coverage with the other sign", "t_readings", (SC, 'A - C", a - c, "<=", L["lost"])', 'A - C", c - a, "<=", L["lost"])')),
    ("the loss of coverage at a level held to the overall limit", "t_readings", (SC, 'L["lost_level"])', 'L["lost"])')),
    ("one level less in the coverage", "t_readings", (SC, "LEVELS_IN = tuple(L for L in S.LEVELS if INSIDE[0] <= L", "LEVELS_IN = tuple(L for L in S.LEVELS if INSIDE[0] < L")),
    ("the interval score may only be worse", "t_readings", (SC, 'c - a, "<=", L["score"])', 'a - c, "<=", L["score"])')),
    ("the networks needed rounded down", "t_readings", (SC, "math.ceil(", "math.floor(")),
    ("networks counted that are better in each of the eight", "t_readings", (SC, 'sum(v["average"] for v in better(T, seeds).values())', 'sum(v["separately"] == 8 for v in better(T, seeds).values())')),
    ("the eight combinations without the veto", "t_readings", (SC, 'return float(np.mean([value(T, arm, p, law, "rmse") for p in S.STREAMS for law in LAWS]))',
                                                              'return float(np.mean([value(T, arm, p, law, "rmse") for p in S.STREAMS for law in LAWS[:1]]))')),
    ("no first-visit condition for P20", "t_readings", (SC, "    for part in S.STREAMS:\n        add(\"3\"", "    for part in S.STREAMS[:3]:\n        add(\"3\"")),
    ("a negative reference gain lowers the limit below 0", "t_readings", (SC, 'M.gain_limit(gain(T, "A", part), L["gain"])', 'gain(T, "A", part) * L["gain"]')),
    ("the gain is veto minus flat", "t_readings", (SC, 'return value(T, arm, part, "flat", "rev") - value(T, arm, part, "veto", "rev")', 'return value(T, arm, part, "veto", "rev") - value(T, arm, part, "flat", "rev")')),
    ("one reading that holds is a pass", "t_readings", (SC, "passed=all(met.values())", "passed=any(met.values())")),
    ("the sd over n networks", "t_readings", (SC, "ddof=1", "ddof=0")),
    ("no network is left out", "t_readings", (SC, "[x for x in seeds if x != s]", "list(seeds)")),
    ("another limit for the RMSE", "t_spec", (SC, "LIMITS = dict(rmse=0.95", "LIMITS = dict(rmse=0.97")),
    ("another limit for the first visits", "t_spec", (SC, "first=1.02", "first=1.05")),
    # ---- the report
    ("the verdict is not the first sentence", "t_report", (RE, 'lines = ["# v5.20 ordinary refits', 'lines = ["Emulators below.", "", "# v5.20 ordinary refits')),
    ("a fail told as a pass", "t_report", (RE, '    if main["passed"]:\n', '    if main["met"]["1"]:\n')),
    ("a development run is not marked", "t_report", (RE, "    if development:\n", "    if False:\n")),
    ("a missed condition shown as met when one network meets it", "t_report", (RE, 'yn(c["met"]), f4(e["sd"])', 'yn(e["met"] > 0), f4(e["sd"])')),
    ("the largest value is the smallest", "t_report", (RE, 'num(c, e["high"])', 'num(c, e["low"])')),
    ("the values without 30 min are those with it", "t_report", (RE, 'num(c, x["value"])])\n    return table(["reading", "setting", "what", "value", "limit"', 'num(c, c["value"])])\n    return table(["reading", "setting", "what", "value", "limit"')),
    ("the RMSE without 30 min is the one with it", "t_report", (RE, '*grid(r, "rmse", f4, "no30", over=True)', '*grid(r, "rmse", f4, "all", over=True)')),
    ("the conditions that do not turn", "t_report", (RE, 'if full[key(c)] != c["met"]]', 'if full[key(c)] == c["met"]]')),
    ("the excess of the first visits with the other sign", "t_report", (RE, 'sg(b["first"] - f["first"])', 'sg(f["first"] - b["first"])')),
    # ---- seeds, specification, manifest
    ("other training seeds", "t_spec", (RU, "refits=tuple(range(52000, 52020))", "refits=tuple(range(52001, 52021))")),
    ("the same splits for every stream seed", "t_seeds", (RU, "[[first + SPLITS * i + j", "[[first + j")),
    ("development networks with the study's training seeds", "t_seeds", (RU, "DEV = dict(refits=range(9400, 9500)", "DEV = dict(refits=range(9400, 60000)")),
    ("development streams with v5.12's and the study's seeds", "t_seeds", (RU, "streams=range(9500, 9600))", "streams=range(1000, 9600))")),
    ("development splits of any number", "t_seeds", (RU, 'seeds["splits"] != split_ids(DEV_SPLIT_FROM, seeds["streams"], len(seeds["splits"][0])) or', "False or")),
    ("a training seed twice", "t_seeds", (RU, "    if len(set(nets)) != len(nets) or", "    if")),
    ("another file than the one in use", "t_spec", (RU, "    if not b[\"data\"][BUNDLE].startswith(BUNDLE_SHA):", "    if False:")),
    ("another limit in the specification", "t_spec", (SPEC, "veto / flat <= 1.02", "veto / flat <= 1.05")),
    ("another number of networks in the specification", "t_spec", (SPEC, "at least 16 of the 20 networks", "at least 15 of the 20 networks")),
    ("the constants are not checked at the launch", "t_runner", (RU, "        precheck()\n        m = make_manifest(", "        m = make_manifest(")),
    ("another library goes unnoticed at a later launch", "t_runner", (RU, 'for a in ("design", "versions", "code", "data")', 'for a in ("design", "code", "data")')),
    ("an edit of the code during the study goes unnoticed", "t_runner", (RU, 'diff = changed(m, now) or ["key"] * (m["key"] != now["key"])', "diff = []")),
    # ---- order, freeze, digests
    ("no order of the parts", "t_runner", (RU, '    check_order(out, part, m["seeds"])\n', "")),
    ("the freeze waits for no network", "t_runner", (RU, "before = PARTS[:PARTS.index(part)]", "before = PARTS[1:PARTS.index(part)]")),
    ("the freeze takes any network file", "t_runner", (RU, 'frozen["networks"][f"net_{s}"]["sha256"]', 'sha256(Path(out) / f"net_{s}.npz")')),
    ("a freeze after a filter job", "t_runner", (RU, "    if late:\n", "    if False:\n")),
    ("a network fitted after the freeze", "t_runner", (RU, '    if (Path(out) / "freeze.json").exists():', "    if False:")),
    ("a filter job does not check the digests", "t_runner", (RU, "    frozen, digest = check_freeze(out, m)\n    st = S.make(",
                                                            '    frozen, digest = read_json(Path(out) / "freeze.json"), sha256(Path(out) / "freeze.json")\n    st = S.make(')),
    ("the report does not check the digests", "t_runner", (RU, "    frozen, digest = check_freeze(out, m)\n    runs = dict(",
                                                          '    frozen, digest = read_json(Path(out) / "freeze.json"), sha256(Path(out) / "freeze.json")\n    runs = dict(')),
    ("the networks' digests are not compared", "t_runner", (RU, 'not f.is_file() or sha256(f) != v["sha256"] or', "not f.is_file() or")),
    ("the networks' records are not compared", "t_runner", (RU, ' or sha256(Path(out) / f"{n}.json") != v["record"]', "")),
    ("the file in use is not compared again", "t_runner", (RU, 'if sha256(ROOT / p) != rec["files"][p]]', "if False]")),
    ("a frozen network under another seed", "t_runner", (RU, 'v["seed"] != int(n.split("_")[1]) or ', "")),
    ("kinds of networks exchanged", "t_runner", (RU, 'return N.REFIT if seed in m["seeds"]["refits"] else N.NINE', 'return N.NINE if seed in m["seeds"]["refits"] else N.REFIT'), CRASH),
    # ---- blindness and the plant's file
    ("a fit job can open the plant's file", "t_physical", (RU, "    no_physical()                                        # from here on", "    # from here on")),
    ("... until the training has ended", "t_runner", (RU, "    no_physical()                                        # from here on", "    # from here on"),
     (RU, "    net, rec = N.fit(kind_of(seed, m), seed, r, u)\n", "    net, rec = N.fit(kind_of(seed, m), seed, r, u)\n    no_physical()\n")),
    ("development networks on the simulator's rows", "t_runner", (RU, 'N.rows(m["seeds"]["refits"][0] if m["development"] else None)', "N.rows(None)")),
    ("the study's networks on artificial rows", "t_runner", (RU, 'N.rows(m["seeds"]["refits"][0] if m["development"] else None)', 'N.rows(m["seeds"]["refits"][0])')),
    ("development filters on the plant's responses", "t_runner", (RU, 'st = S.make(*stream_of(name, m["seeds"]), real=not m["development"])', 'st = S.make(*stream_of(name, m["seeds"]), real=True)'), CRASH),
    ("the study's filters on artificial responses", "t_runner", (RU, 'st = S.make(*stream_of(name, m["seeds"]), real=not m["development"])', 'st = S.make(*stream_of(name, m["seeds"]), real=False)')),
    # ---- records and the report
    ("records of another launch", "t_runner", (RU, 'dict(name=name, manifest=m["key"], development=', "dict(name=name, development=")),
    ("records of another freeze", "t_runner", (RU, "names=names_of(key[0], m), freeze=digest)", "names=names_of(key[0], m))")),
    ("arrays that are not the ones written", "t_runner", (RU, '["arrays"] * (not f.is_file() or sha256(f) != rec.get("arrays"))', '["arrays"] * (not f.is_file())')),
    ("arrays of another design", "t_runner", (RU, "bad = [k for k, v in q.items() if not np.array_equal(a[k], v)] + ", "bad = [] + ")),
    ("borrowed laws where the rule does not fire", "t_runner", (RU, '        bad += ["flat"] * (', '        bad += ["flat"] * 0 * (')),
    ("intervals out of order", "t_runner", (RU, "and (lo <= hi).all() and", "and")),
    ("intervals that leave the box", "t_runner", (RU, " and lo.min() > 1 - 1e-6 and hi.max() < 30 + 1e-6))", "))")),
    ("a PIT that is none", "t_runner", (RU, '["pit"] * (not ((pit >= 0) & (pit <= 1 + 1e-12)).all())', "[]")),
    ("evidence that is no number", "t_runner", (RU, ' + ["evidence"] * (not np.isfinite(a["ev"][:, a["fired"]]).all())', "")),
    ("the report on all networks but one", "t_runner", (RU, 'without=(30,))}, m["seeds"]["refits"])', 'without=(30,))}, m["seeds"]["refits"][:-1])')),
    ("the tables without 30 min are those with it", "t_runner", (RU, "SC.table(runs, without=(30,))", "SC.table(runs)")),
    ("a condition without a number gives a verdict", "t_runner", (RU, '    numbers(r["main"])\n', "")),
    ("... and is not looked for among the limits", "t_report", (RU, 'if not (math.isfinite(c["value"]) and math.isfinite(c["limit"]))]', 'if not math.isfinite(c["limit"])]')),
    ("a job prints a result", "t_runner", (RU, "print(f\"{VERSION}: {a.name}, {rec['seconds']:.1f} s\")", "print(f\"{VERSION}: {a.name}, {rec['seconds']:.1f} s\", rec.get('passed', ''))")),
    # ---- committed files, folders, launcher
    ("the study from uncommitted files", "t_runner", (RU, "    bad = uncommitted()\n    if bad:\n", "    bad = uncommitted()\n    if False:\n")),
    ("committed files checked at the launch only", "t_runner", (RU, "        check_launch(a.out, a.study)\n        rec = job(", "        rec = job(")),
    ("the study in any folder", "t_runner", (RU, "    if os.path.realpath(out) != os.path.realpath(ROOT / DIR):", "    if False:")),
    ("development in the study's folder", "t_runner", (RU, "        if M.in_folder(out, str(ROOT / DIR)):", "        if False:")),
    ("calib need not be committed", "t_committed", (RU, 'COMMITTED = ("calib", *(', "COMMITTED = (*(")),
    ("a launcher that was never added", "t_committed", (RU, ' + [f"not in HEAD: {p}" for p in COMMITTED if not git("ls-tree", "HEAD", "--", p).stdout.strip()]', "")),
    ("the launcher counts another list of files", "t_committed", (LAUNCHER, "tools/recall_const tools/recall_explore docs", "tools/recall_explore docs")),
    ("the next part starts although a job is missing", "t_launcher", (LAUNCHER, '  [ $missing -eq 0 ] || { echo "ALLDONE $(date)" >> "$LOG"; exit 1; }\n', "")),
    ("the filters before the freeze", "t_launcher", (LAUNCHER, "for part in fit freeze filter report; do", "for part in fit filter freeze report; do")),
    ("the study's jobs without --study", "t_launcher", (LAUNCHER, "KIND=--study;", 'KIND="";')),
    ("finished jobs run again", "t_launcher", (LAUNCHER, '  [ -s "$O/$2.json" ] && exit 0\n', "")),
    ("half a development launch", "t_launcher", (LAUNCHER, "[ $nset -ne 0 ] && [ $nset -ne 5 ] && stop", "false && stop")),
    ("eight workers", "t_launcher", (LAUNCHER, "WORKERS=${BRPC_V520_WORKERS:-6}", "WORKERS=${BRPC_V520_WORKERS:-8}")),
    ("a refused manifest does not stop the launch", "t_launcher", (LAUNCHER, '  stop "the seeds, the folder,', '  echo "the seeds, the folder,')),
]


def copy(to: Path) -> None:
    (to / P).mkdir(parents=True)
    for f in sorted((ROOT / P).glob("*.py")):
        shutil.copy(f, to / P / f.name)
    for f in (SPEC, LAUNCHER):
        (to / f).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(ROOT / f, to / f)
    for f in LINKS:
        (to / f).parent.mkdir(parents=True, exist_ok=True)
        (to / f).symlink_to(ROOT / f)


def look(root: Path, edits) -> list:
    """The edits whose text is not there exactly once, or whose file is not the copy's own."""
    return [f"{f}: {(root / f).read_text(encoding='utf-8').count(old)} times: {old[:70]!r}" for f, old, new in edits
            if old == new or (root / f).read_text(encoding="utf-8").count(old) != 1 or not (root / f).resolve().is_relative_to(root) or f.startswith(LINKS)]


def check(root: Path, tests: str) -> tuple:
    """(kind: passed, failed, crashed or hangs; the words) of the checks on a copy, which comes first on the path."""
    env = {k: v for k, v in os.environ.items() if not k.startswith(("BRPC_", "PYTHONPATH"))}
    try:
        r = subprocess.run([sys.executable, "-W", "ignore", "-m", "tools.recall_refit.test_v520", *tests.split()], cwd=root, capture_output=True, text=True,
                           timeout=180 + 120 * len(tests.split()), env=dict(env, OMP_NUM_THREADS="1", PYTHONDONTWRITEBYTECODE="1", PYTHONPATH=str(ROOT)))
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
            print(f"{'caught' if caught else 'NOT CAUGHT':10s} {k:3d} {what}  [{tests}: {kind}] {words[:150]}", flush=True)
            shutil.rmtree(root)
    print(f"{len(todo) - len(bad)} of {len(todo)} faults caught ({time.perf_counter() - t0:.0f} s)" + f"; NOT caught: {bad}" * bool(bad))
    return int(bool(bad))


if __name__ == "__main__":
    sys.exit(main())
