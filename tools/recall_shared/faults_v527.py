"""Faults injected on purpose into v5.27: every one of them must make a check of test_v527.py fail.  Run from the repository root:

    python -m tools.recall_shared.faults_v527 [number ... | from-to]

As tools/recall_multi/faults_v524.py: a fault is one or more edits of a temporary copy of this package, of the launcher and of the specification; before an edit its text must occur exactly once in
its file (all of them are looked up first).  calib/ and tools/recall_multi/ are links to the repository's, and no edited file may be one.  The named checks then run on the copy, one process at a
time, and one of them has to fail with its own words, not by a crash (a crash counts as not caught unless the fault says so).  Before the faults the unchanged copy has to pass every check that is
named.  Development seeds only, as in the checks."""
from __future__ import annotations

import os
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
P, SP, LA = "tools/recall_shared/", "docs/notes/v527_spec.md", "figs/recall/logs/s27_v527_run.sh"
LINKS = ("calib", ".venv", "tools/recall_multi", "figs/recall/s24")
SH, ST, FI, PA, AR, SC, RE, RP, RU, SU, PC = (f"{P}{f}.py" for f in ("shared", "streams", "filters", "paper", "arms", "scores", "readings", "report", "run_v527", "summary", "precheck"))
CRASH = "stops by itself"                                # the code notices the fault before a check does

# (what, checks, edits (file, old, new) ..[, CRASH])
FAULTS = [
    # ---- the correction in the filter
    ("b^ comes one batch early: the archive also gets the batch after the segment", "t_correction", (FI, "archive.close(st.X[start:end].reshape(-1, fam.dx), st.Y[start:end].reshape(-1),",
                                                                                                      "archive.close(st.X[start:end + 1].reshape(-1, fam.dx), st.Y[start:end + 1].reshape(-1),")),
    ("v is left out of s_t", "t_correction", (FI, "y, floor = st.Y[t] - b, noise ** 2 + v", "y, floor = st.Y[t] - b, noise ** 2")),
    ("b^ is added, not taken out", "t_correction", (FI, "y, floor = st.Y[t] - b, noise ** 2 + v", "y, floor = st.Y[t] + b, noise ** 2 + v")),
    ("the archive gets corrected responses", "t_correction", (FI, "archive.close(st.X[start:end].reshape(-1, fam.dx), st.Y[start:end].reshape(-1),", "archive.close(st.X[start:end].reshape(-1, fam.dx), view.Y[start:end].reshape(-1),")),
    ("a told change closes the segment one batch early", "t_correction", (FI, "        if told:\n            close(t)\n", "        if told:\n            close(t - 1)\n")),
    ("a found change is placed one batch early", "t_correction", (FI, "            close(end)\n", "            close(max(start + 1, end - 1))\n")),
    ("a found change is snapped to the true border", "t_look", (FI, "            close(end)\n", "            close(t - t % st.length)\n")),
    ("a change is looked for at the true borders only", "t_look", (FI, "end = None if a.restart else segment_end(born, w, start)", "end = None if a.restart or t % st.length > 1 else segment_end(born, w, start)")),
    ("a change counts only where the regime's name changes", "t_look", (FI, "        if end is not None:\n", "        k = min(t // st.length, len(st.order) - 1)\n        if end is not None and st.order[k] != st.order[k - 1]:\n")),
    ("the archive's search starts at the target", "t_look", (FI, "out.mean[end - 1], (start, end))", "np.nan_to_num(st.theta[end - 1], nan=1.5), (start, end))")),
    ("a segment ends at 0.3 of the mass", "t_correction", (FI, "if w[later].sum() > 0.5 else None", "if w[later].sum() > 0.3 else None")),
    ("a segment ends at half of the mass", "t_correction", (FI, "if w[later].sum() > 0.5 else None", "if w[later].sum() >= 0.5 else None")),
    ("the noise scale stays that of the raw rows", "t_correction", (FI, "view.Y[t], view.s2[t] = corrected(st, t, out.shown[t], out.v[t], noise)", "view.Y[t], _ = corrected(st, t, out.shown[t], out.v[t], noise)")),
    ("the forecast knows its batch", "t_look", (FI, "forecast_of(basis, st, t, start, out.mean[t - 1],", "forecast_of(basis, st, t, start, st.theta[t],")),
    ("the forecast without b^", "t_forecast", (FI, "st.fam.ysim(st.X[t], cloud).mean(0) + b(st.X[t]) + basis", "st.fam.ysim(st.X[t], cloud).mean(0) + basis")),
    ("the open segment's fit forgets b^", "t_forecast", (FI, "- st.fam.ysim(X, th)[0] - b(X), basis(X, OWN)", "- st.fam.ysim(X, th)[0], basis(X, OWN)")),
    ("another jump share than v5.24", "t_same", (FI, "s.logv + math.log(H * (1.0 - m))", "s.logv + math.log(H)")),
    ("the memory is never used", "t_same", (FI, "m = M_PRIOR if a.memory and clouds else 0.0", "m = 0.0")),
    # ---- archive
    ("a revisit is a second witness", "t_groups", (SH, "        if gain <= 0.0:\n", "        if False:\n")),
    ("two regimes are one group", "t_groups", (SH, "- len(th) * math.log(n), th, sse", "- 1e9, th, sse")),
    ("the price of a second theta without the logarithm", "t_groups", (SH, "- len(th) * math.log(n), th, sse", "- len(th), th, sse")),
    ("the group keeps its first theta", "t_groups", (SH, "np.concatenate([g.y, new.y]), th, sse, g.spans + new.spans)", "np.concatenate([g.y, new.y]), g.th, sse, g.spans + new.spans)")),
    ("the joint fit starts from one group's theta only", "t_groups", (SH, "for g in (a, b)), key=lambda v: v[1])", "for g in (a,)), key=lambda v: v[1])")),
    ("the segment joins the first group that passes", "t_groups", (SH, "gain, th, sse, i = min(fits, key=lambda v: v[0]) if fits", "gain, th, sse, i = next((f for f in fits if f[0] <= 0.0), min(fits, key=lambda v: v[0])) if fits")),
    ("the curves are fitted with the told noise, not with the chosen variance", "t_solve", (SH, "size_of(g.e / g.n, self.variance), self.variance) for g in self.groups])", "size_of(g.e / g.n, self.s2), self.s2) for g in self.groups])")),
    ("segments of three batches enter", "t_groups t_spec", (SH, "SHORTEST = 4 ", "SHORTEST = 3 ")),
    ("one group is enough for a correction", "t_groups", (SH, "        if len(self.groups) < 2:", "        if len(self.groups) < 1:"), CRASH),
    ("rho without its positive part", "t_solve", (SH, "max(0.0, 1.0 - T / (G * max(square(mean), 1e-300)))", "1.0 - T / (G * max(square(mean), 1e-300))")),
    ("rho without the number of groups", "t_solve t_shrink", (SH, "1.0 - T / (G * max(square(mean), 1e-300))", "1.0 - T / max(square(mean), 1e-300)")),
    ("the spread divided by G", "t_solve t_shrink", (SH, "for u in U) / (G - 1)", "for u in U) / G")),
    ("v without the number of groups", "t_solve", (SH, "self.rho * mean, self.rho * T / G", "self.rho * mean, self.rho * T")),
    ("the correction is not shrunk", "t_solve", (SH, "self.rho * mean, self.rho * T / G", "mean, self.rho * T / G")),
    ("always ten cosines", "t_solve", (SH, "for M in SIZES for k in NOISES)", "for M in (10,) for k in NOISES)")),
    ("the marginal likelihood without its determinant", "t_solve", (SH, " + float(np.log1p(a * l).sum()) + ", " + ")),
    ("SH's own parts are shared", "t_solve", (SH, "- 0.5 * float(np.log1p(tb * l).sum())", "- 0.0 * float(np.log1p(tb * l).sum())")),
    ("SH without the uncertainty of b^", "t_solve", (SH, "(f[2] + square(f[1])) for a, f", "square(f[1]) for a, f")),
    ("SH and SJ are the same rule", "t_solve", (SH, '        if self.kind == "SH":\n', "        if False:\n")),
    ("the local search stops after two steps", "t_search t_groups", (SH, "STEPS, STILL = 200, 1e-5", "STEPS, STILL = 2, 1e-5")),
    ("the global search does not descend", "t_search", (SH, "for _ in range(100):", "for _ in range(0):")),
    ("the search is not counted", "t_search", (SH, "        self.points += (GRID + STARTS) * len(X)\n", "")),
    # ---- streams
    ("the shared part is the own part", "t_streams", (ST, "coefficients(r_c, r_more, (1.0 - share) * TOTAL)", "coefficients(r_c, r_more, share * TOTAL)")),
    ("the rough error sits in the smooth cosines", "t_streams", (ST, "ROUGH = (11, 13, 16, 19, 23)", "ROUGH = (11, 11, 16, 19, 23)")),
    ("products of a cosine with itself", "t_streams", (ST, "np.cos(k * np.pi * X[:, b])", "np.cos(j * np.pi * X[:, a])")),
    ("b does not turn", "t_streams", (ST, "a = TURN * s / (segments - 1)", "a = 0.0 * s / (segments - 1)")),
    ("the second group of regimes begins one regime late", "t_streams", (ST, 'variant == "M" and r >= 3', 'variant == "M" and r >= 4')),
    ("the guard holds without a guard", "t_streams", (ST, 'sound = variant == "W" or (', 'sound = variant == "none" or (')),
    ("the noiseless responses are the noisy ones", "t_streams", (ST, "dict(cell=cell, clean=clean, b=b,", "dict(cell=cell, clean=Y, b=b,")),
    # ---- the paper's code
    ("P+SJ own closes its segments where nothing restarted", "t_paper", (PA, "if archive is not None and word in P.THETA_RESTARTS and t:", "if archive is not None and t % 5 == 0 and t:")),
    ("P+SJ own uses b^ already in the batch of the restart", "t_paper", (PA, "                start = t\n", "                start = t\n                b[t] = archive.b(st.X[t])\n")),
    ("P+SJ own without its v", "t_paper", (PA, "corrected(st, t, b[t], archive.v, noise)[1]", "corrected(st, t, b[t], 0.0, noise)[1]")),
    ("the paper's forecast without b^", "t_paper", (PA, 'r["forecast_mean"] = r["forecast_mean"] + b[t]', 'r["forecast_mean"] = r["forecast_mean"] + 0.0')),
    ("the paper's archive gets corrected rows", "t_paper", (PA, "st.Y[start:t].reshape(-1), np.clip", "(st.Y - b)[start:t].reshape(-1), np.clip")),
    # ---- arms and records
    ("SH is run as SJ", "t_arms", (AR, "archive=Archive(st.fam, NOISE, rule) if rule else None)", 'archive=Archive(st.fam, NOISE, "SJ") if rule else None)')),
    ("the larger budget is the smaller one", "t_arms", (AR, "g = G0_LARGER if budget else G0\n", "g = G0\n")),
    ("ours is run as own", "t_arms", (AR, 'if how == "own" else None, None', 'if how else None, None')),
    ("the paper's code gets the smaller budget's b^", "t_arms", (AR, 'particle(st, "G0+SJ" + LARGER, 0)', 'particle(st, "G0+SJ", 0)')),
    ("the exact filter sees the raw responses", "t_arms", (AR, "replace(st, Y=st.Y - r.shown, s2=r.s2)", "replace(st, Y=st.Y, s2=r.s2)")),
    ("the response is scored against the noisy rows", "t_arms", (AR, 'forecast - st.info["clean"]', "forecast - st.Y")),
    ("the clipped reading is not clipped", "t_arms", (AR, 'clipped=np.clip(r["theta"], st.fam.lo, st.fam.hi)[None]', 'clipped=r["theta"][None]')),
    ("GM+SJ is not run beside the candidate", "t_arms", (AR, 'BASIC = ("G0", "GM", "G0+SJ", "GM+SJ")', 'BASIC = ("G0", "GM", "G0+SJ")')),
    ("v5.24's configuration does not join the paper's", "t_arms", (AR, 'for e in d["EXTRA_PAPER"] if len(e) == 3 or', 'for e in d["EXTRA_PAPER"] if')),
    ("BRPC-F runs with the smaller size only", "t_arms", (AR, "for m in METHODS for n in PARTICLES] +", 'for m in METHODS for n in PARTICLES if (m, n) != ("BRPC-F", 16384)] +')),
    ("a split regime is not seen", "t_arms", (AR, "for g in groups) > 1 for r in seen)", "for g in groups) > 2 for r in seen)")),
    # ---- scores and readings
    ("the response's window has the first batches", "t_scores", (SC, "(t >= n) & (t % n > 0)", "t >= n")),
    ("the generating theta is the target", "t_scores", (SC, "self.runs(name, s, field) - self.generating[s]", "self.runs(name, s, field) - self.target[s]")),
    ("SH is read as SJ", "t_readings1", (RE, 'def sj(x: str, rule: str = "SJ") -> str:\n    return f"{x}+{rule}"', 'def sj(x: str, rule: str = "SJ") -> str:\n    return f"{x}+SJ"')),
    ("only the larger budget is read", "t_readings1", (RE, "from tools.recall_multi.readings import POINTS, at_most, below, budgets, reading, share_of, title",
                                                        "from tools.recall_multi.readings import POINTS, at_most, below, reading, share_of, title\nbudgets = lambda c: ('x4',) if c[1] == '5' else ('',)")),
    ("the upper end has no limit", "t_readings1", (RE, """upper end of the interval ({r['ratio']:.3f})", r["hi"], 1.0)] + (""", """upper end of the interval ({r['ratio']:.3f})", r["lo"], 1.0)] + (""")),
    ("N forgets the first visits", "t_readings1", (RE, '                for w in ("W1", "W3"):\n                    asked.append((f, pair(c, sj(f, rule), f, k, w), LIMITS["known_early"', '                for w in ():\n                    asked.append((f, pair(c, sj(f, rule), f, k, w), LIMITS["known_early"')),
    ("P* is the worst configuration", "t_words", (RE, 'best, second = order[0]["arm"]', 'best, second = order[-1]["arm"]')),
    ("P looks at one configuration only", "t_readings1", (RE, 'worst = max(every, key=lambda r: r["hi"])', "worst = every[0]"), (RE, "con += lower(pair(c, own, best, k, seeds=seeds), k)\n        every", "every")),
    ("the stop rule ignores N", "t_readings1", (RE, '    if not r["N"]["met"][cand]:\n', "    if False:\n")),
    ("a miss of N by either filter ends the study", "t_readings1", (RE, '    if not r["N"]["met"][cand]:\n', '    if not r["N"]["holds"]:\n')),
    ("the stop rule asks the other filter's N", "t_readings1", (RE, '    if not r["N"]["met"][cand]:\n', '    if not r["N"]["met"][other(cand)]:\n')),
    ("the stop rule asks G0's N whoever the candidate is", "t_words", (RE, '    if not r["N"]["met"][cand]:\n', '    if not r["N"]["met"]["G0"]:\n')),
    ("a filter's verdict on N counts the other's conditions", "t_readings1", (RE, 'met[f] = met.get(f, True) and all(q["holds"] for q in own)', 'met[f] = all(q["holds"] for q in con)')),
    ("a filter's verdict on N rests on the last cell and budget only", "t_readings1", (RE, 'met[f] = met.get(f, True) and all(q["holds"] for q in own)', 'met[f] = all(q["holds"] for q in own)')),
    ("GM misses N and no harm is said of both", "t_words", (RE, "    if all(met.values()):\n", "    if met[cand]:\n")),
    ("GM misses N and its size is not named apart", "t_words", (RE, "if len(set(v.values())) == 1 and not missed else", "if len(set(v.values())) == 1 else")),
    ("the outcome's numbers of GM+SJ are not marked", "t_words", (RE, 'return first + [marked(v, r["missed"]) for v in out]', "return first + out")),
    ("GM+SJ at the larger budget is not marked", "t_report", (RE, "\\+SJ(?:x4)?(?![\\w+])", "\\+SJ(?![\\w+])")),
    ("the report's tables are not marked", "t_report", (RP, 'head + [marked(v, r["missed"]) for v in out])', "head + out)")),
    ("the split through GM+SJ is not marked", "t_report", (RP, 'head + [marked(v, r["missed"]) for v in out])', 'head + [v if "| memory |" in v else marked(v, r["missed"]) for v in out])')),
    ("stage 2 forgets that GM missed N in stage 1", "t_readings2 t_report", (RE, "missed=missing(met), met=met, candidate", 'missed=missing({k: v for k, v in met.items() if k == "3"}), met=met, candidate')),
    ("stage 2 gives the no-harm sentence back to a filter that missed N in stage 1", "t_readings2", (RE, "for f in FILTERS if five[f]]", "for f in FILTERS if five[f] or three[f]]")),
    ("the gate fails at d = 3 and N is still read there", "t_readings2 t_corrected", (RE, 'three = dict(N=harmless(cells, ["S3", "V3_00"])) if g["holds"] else {}', 'three = dict(N=harmless({c: v for c, v in all_.items()}, ["S3", "V3_00"]))'), (RE, '    cells = {c: v for c, v in cells.items() if g["holds"] or c[1] != "3"}', '    all_, cells = cells, {c: v for c, v in cells.items() if g["holds"] or c[1] != "3"}')),
    ("the report does not say that STOP was changed", "t_report", (RP, 'for s in CHANGED] + [""]', 'for s in CHANGED[:1]] + [""]')),
    ("the report does not say that C was changed", "t_report", (RP, 'for s in CHANGED] + [""]', 'for s in CHANGED[1:]] + [""]')),
    ("another number behind the change of STOP than in the specification", "t_spec", (RP, "GM=0.46", "GM=0.64")),
    ("the specification does not mark STOP as changed", "t_spec", (SP, "until then a miss of N by either", "a miss of N by either")),
    ("the stop rule ignores the smaller budget", "t_readings1", (RE, "    for k in budgets(A.MAIN):\n        q = pair(", "    for k in budgets(A.MAIN)[:1]:\n        q = pair(")),
    ("the stop rule asks GM whoever the candidate is", "t_readings1", (RE, "        q = pair(cells[A.MAIN], sj(cand), cand, k)", '        q = pair(cells[A.MAIN], sj("GM"), "GM", k)')),
    ("the stop rule needs a ratio above 0.95 and an upper end above 1", "t_readings1", (RE, 'if q["ratio"] > LIMITS["stop"] or not q["hi"] < 1.0:', 'if q["ratio"] > LIMITS["stop"] and not q["hi"] < 1.0:')),
    ("the gate's ratio is one-sided", "t_readings1", (RE, 'abs(own["ratio"] / exact["ratio"] - 1.0), LIMITS["correction"]))', 'own["ratio"] / exact["ratio"] - 1.0, LIMITS["correction"]))')),
    ("the gate does not look at G0+SJ", "t_readings1", (RE, 'for own, exact in (("G0", "E"), ("G0+SJ", "E+SJ")):', 'for own, exact in (("G0", "E"),):')),
    ("N reads GM's errors for both filters", "t_readings1", (RE, "asked.append((f, pair(c, sj(f, rule), f, k, measure=m),", "asked.append((f, pair(c, sj(filters[0], rule), filters[0], k, measure=m),")),
    ("N: no upper ends on W1 and W3", "t_readings1", (RE, 'k, w), LIMITS["known_early" if known else "nothing_early"], k))', 'k, w), (LIMITS["known_early" if known else "nothing_early"][0], 9.0), k))')),
    ("C reads GM only", "t_readings1", (RE, "        for f in FILTERS:\n            r = pair(c, sj(f), f, k)\n", "        for f in FILTERS[:1]:\n            r = pair(c, sj(f), f, k)\n")),
    ("C does not ask for three quarters of the streams", "t_readings1", (RE, "            asked = lowered(r, k)\n", "            asked = lowered(r, k, share=False)\n")),
    ("C has the old limit on the ratio", "t_readings1", (RE, "            asked = lowered(r, k)\n", "            asked = lower(r, k)\n")),
    ("T reads GM only", "t_readings1", (RE, '        for f in FILTERS:\n            r = pair(c, sj(f), f, k, measure="generating")\n            con', '        for f in FILTERS[:1]:\n            r = pair(c, sj(f), f, k, measure="generating")\n            con')),
    ("Y does not ask for three quarters of the streams", "t_readings1", (RE, 'measure="response"), k, LIMITS["response"])]', 'measure="response"), k, LIMITS["response"], share=False)]')),
    ("F reads GM only", "t_readings1", (RE, '        for f in FILTERS:\n            con += no_harm(pair(c, sj(f), f, k, "W1")', '        for f in FILTERS[:1]:\n            con += no_harm(pair(c, sj(f), f, k, "W1")')),
    ("F reads returns, W4 in the place of W3", "t_readings1", (RE, 'pair(c, sj(f), f, k, "W3"), k, LIMITS["first_late"]', 'pair(c, sj(f), f, k, "W4"), k, LIMITS["first_late"]'), CRASH),
    ("F has no limit on the first two batches", "t_readings1", (RE, 'con += no_harm(pair(c, sj(f), f, k, "W1"), LIMITS["first_early"], k) + lower(', "con += lower(")),
    ("H needs no upper end below 1", "t_readings1", (RE, 'k, LIMITS["choice"], share=False)\n', 'k, LIMITS["choice"], share=False)[:1]\n')),
    ("H: SJ's no-harm conditions are put in the place of SH's", "t_readings1", (RE, '(cand,), "SH"))', '(cand,), "SJ"))')),
    ("A: own at one size against the plain code at the other", "t_readings1", (RE, 'zip(size[""], size["own"], size["ours"], strict=True)', 'zip(size[""], size["own"][::-1], size["ours"], strict=True)')),
    ("P does not ask the prior mean", "t_readings1", (RE, "        for g, w in constants:\n            r = pair(c, own, g, k, w)", "        for g, w in ():\n            r = pair(c, own, g, k, w)")),
    ("the size in words goes by the ratio", "t_words", (RE, 'if all(r["hi"] <= LIMITS["size"] for r in rs):', 'if all(r["ratio"] <= LIMITS["size"] for r in rs):')),
    ("the size in words goes by one budget", "t_words", (RE, 'if all(r["lo"] > LIMITS["size"] for r in rs):', 'if any(r["lo"] > LIMITS["size"] for r in rs):')),
    ("C fails and nothing says who missed it", "t_words", (RE, "f\"C fails, {unmet(q['C'])}. No statement", 'f"C fails. No statement')),
    ("C fails and the numbers are not the candidate's", "t_words", (RE, "ours=sizes[cand])", "ours=sizes[other(cand)])")),
    ("C fails and the larger budget's miss is not named", "t_words", (RE, "                by.setdefault(f, []).append(POINTS[k])\n", "                by[f] = [POINTS[k]]\n")),
    ("C fails and a miss of the three quarters alone is nobody's", "t_words", (RE, 'if not all(q["holds"] for q in asked):', 'if not r["hi"] < 1.0:')),
    ("the kind version of why GM missed N", "t_report t_spec", (RP, "with_=(0.227, 0.224)", "with_=(0.187, 0.116)")),
    ("without U and F the gain is still called the shared error's", "t_words", (RE, '    (False, False): "C holds, U and F fail: the gain may be recall of the returning regimes\' own part through b^; it is not called the shared error\'s."}', '    (False, False): "C holds."}')),
    ("U and F are exchanged in what the gain may be called", "t_words", (RE, 'BORROWED[kept["U"], kept["F"]]', 'BORROWED[kept["F"], kept["U"]]')),
    ("with G0 as candidate the split forgets the memory", "t_words", (RE, 'dict.fromkeys((cand, "GM"))', "dict.fromkeys((cand,))")),
    ("the split exchanges its two orders for the correction", "t_words", (RE, "correction=(one[-1], two[0]))", "correction=(two[0], one[-1]))")),
    ("BRPC-F without a detector is not named beside P*", "t_words", (RE, "; best {q['best']}; {named(q)}\"", "; best {q['best']}.\"")),
    ("break cells: the gain is read at the larger budget only", "t_readings2", (RE, "rs = {k: pair(c, sj(cand), cand, k) for k in budgets(name)}", "rs = {k: pair(c, sj(cand), cand, k) for k in budgets(name)[:1]}")),
    ("break cells: harm is read for GM only", "t_readings2", (RE, '        for f in FILTERS:\n            for w in ("W5", *BREAK', '        for f in FILTERS[:1]:\n            for w in ("W5", *BREAK')),
    ("a quarter shared: read for GM", "t_readings2", (RE, "asked.append((cand, pair(c, sj(cand), cand, k, w), LIMITS[limits], k))", "asked.append((other(cand), pair(c, sj(other(cand)), other(cand), k, w), LIMITS[limits], k))")),
    ("a quarter shared: the other filter can veto", "t_readings2 t_corrected", (RE, "            asked.append((cand, pair(c, sj(cand), cand, k, w), LIMITS[limits], k))\n", "            asked += [(f, pair(c, sj(f), f, k, w), LIMITS[limits], k) for f in FILTERS]\n")),
    ("a quarter shared: the other filter is not beside it", "t_corrected", (RE, "            beside.append(pair(c, sj(other(cand)), other(cand), k, w))\n", "")),
    ("the drift's last segments are not read", "t_readings2", (RE, '"V5T": (LAST,)', '"V5T": ()')),
    ("a quarter shared: first visits are not read", "t_readings2", (RE, '(("W5", "harm"), ("W1", "little"), ("W3", "little")):', '(("W5", "harm"),):')),
    # ---- the corrections after the start of stage 1
    ("G fails and the other readings of stage 1 are still made", "t_corrected t_readings1 t_runner", (RE, '    if not g["holds"]:                                    # nothing', '    if False:                                    # nothing')),
    ("G fails at d = 3 and the raw errors there are printed", "t_corrected", (RE, "missed=missing(met), met=met, candidate=cand, shown=list(cells),", "missed=missing(met), met=met, candidate=cand, shown=[*cells, 'S3', 'V3_00', 'V3_90', 'D3'],")),
    ("G fails at d = 3 and the groups there are printed", "t_corrected", (RE, '    cells = {c: v for c, v in cells.items() if g["holds"] or c[1] != "3"}\n    three', '    all_, cells = cells, {c: v for c, v in cells.items() if g["holds"] or c[1] != "3"}\n    three'), (RE, 'for s in cells["V5T"].seeds], beside=common(cells, d))', 'for s in cells["V5T"].seeds], beside=common(all_, d))')),
    ("behind a failed gate at d = 3 a filter does no harm there", "t_readings2 t_corrected", (RE, "'5 and 3' if three and three[f] else '5 only'", "'5 and 3' if not three or three[f] else '5 only'")),
    ("PB is the size with the better of both readings", "t_corrected", (RE, 'pb = min(size[""], key=lambda n: rmse(c.error(n, "W5", seeds)))', 'pb = ranking(c, size[""])[0]["arm"].removesuffix(CLIPPED)')),
    ("PB is always the larger size", "t_corrected", (RE, 'pb = min(size[""], key=lambda n: rmse(c.error(n, "W5", seeds)))', 'pb = size[""][-1]')),
    ("P claims every configuration again", "t_corrected", (RE, "clearly better than the best configuration and reading of the paper's code; against each", "clearly better than every configuration of the paper's code; against each")),
    ("P fails and does not say by how many conditions", "t_corrected", (RE, 'f"fails, {missed} of', 'f"fails, {0 * missed} of')),
    ("own rows: an end on a true border counts", "t_corrected", (SC, "(e[None] > start[:, None])", "(e[None] >= start[:, None])")),
    ("own rows: only the batch behind the closing", "t_corrected t_own_rows", (SC, "(e[None] < t[:, None])", "(e[None] == t[:, None] - 1)")),
    ("own rows: an early closing is known before it happens", "t_corrected", (SC, "((e[None] > start[:, None]) & (e[None] < t[:, None]))", "((e[None] > start[:, None]) & (e[None] < start[:, None] + int(c.info[seed]['length'])))")),
    ("own rows are missed in the rest of the visit", "t_own_rows", (SC, "start = t - t % int(", "start = t - 2 + 0 * int(")),
    ("the ratio without own rows is that of the batches with them", "t_corrected", (SC, "clean = inside & ~own_rows(c, a, s)", "clean = inside & (own_rows(c, a, s) | ~own_rows(c, a, s).any())")),
    ("the other arm keeps all batches", "t_corrected", (SC, "errors.append([square(arm, s)[clean].mean() for arm in (a, b)])", "errors.append([square(a, s)[clean].mean(), square(b, s)[inside].mean()])")),
    ("the shared error is named whatever the ratios without own rows are", "t_corrected", (RE, 'kept = {k: ok(k) and all(v["hi"] < 1.0 for v in clean[k]) for k in clean}', "kept = {k: ok(k) for k in clean}")),
    ("one good ratio without own rows is enough for the name", "t_corrected", (RE, 'kept = {k: ok(k) and all(v["hi"] < 1.0 for v in clean[k]) for k in clean}', 'kept = {k: ok(k) and any(v["hi"] < 1.0 for v in clean[k]) for k in clean}')),
    ("the ratios without own rows are not printed", "t_report", (RP, '    out += without_own(r["without_own"]) if "without_own" in r else []\n', "")),
    ("every missed limit is harm", "t_corrected", (RE, 'if missed and r["lo"] > 1.0 else []', "if missed else []")),
    ("an interval above 1 is harm also within the limits", "t_corrected", (RE, 'if missed and r["lo"] > 1.0 else []', 'if r["lo"] > 1.0 else []'), (RE, 'return "no harm" if r["met"][f] else f"harm in', 'return "no harm" if r["met"][f] and not n else f"harm in')),
    ("a missed limit without harm is called harm in words", "t_corrected", (RE, 'if n else "no harm not shown"', 'if n else "harm"')),
    ("the ratios that show harm are not named", "t_corrected", (RP, 'sized + harmed + conditions(r)', 'sized + conditions(r)')),
    ("the drift is made with another generator", "t_streams", (SC, "for k in (4, 7))", "for k in (4, 5))")),
    ("the drift's size is that of the coefficients", "t_corrected", (SC, 'inner = np.einsum("sjk,kl,tjl->st", u, F.T @ F / len(F), u)', 'inner = np.einsum("sjk,tjk->st", u, u)')),
    ("the realised drift is not printed", "t_report", (RP, '    out += turns(r["turned"]) if "turned" in r else []\n', "")),
    ("the factory's finding is not in the report", "t_report", (RP, "On the factory's rows the correction is NEGATIVE", "On the factory's rows the correction was tried")),
    ("the report does not list the corrections", "t_report", (RP, 'for s in CORRECTED] + [""]', 'for s in CORRECTED[:7]] + [""]')),
    ("a correction is missing in the specification", "t_spec", (SP, "(8) the report has the", "the report has the")),
    ("the specification asks V5_25 of both filters", "t_spec", (SP, "V5_25 has limits for C+SJ / C,", "V5_25 has limits for both filters,")),
    # ---- the report
    ("a failed condition is printed as met", "t_report", (RP, "head + ([f\"W5 RMSE", "head[:1] + ([f\"W5 RMSE"), (RP, "+ conditions(r) +", "+ conditions(dict(r, conditions=r['conditions'][1:])) +")),
    # ---- specification, runner
    ("a limit in the specification only", "t_spec", (SP, "is above 0.95 or its upper end", "is above 0.90 or its upper end")),
    ("a constant in the code only", "t_spec", (RE, "clearly=0.85", "clearly=0.90")),
    ("another candidate in the specification", "t_spec", (SP, "candidate C = G0", "candidate C = GM")),
    ("another hazard in the code than written", "t_spec", (P + "decisions.py", '(("B-BRPC-F", 16384, 0.02),) ', '(("B-BRPC-F", 16384, 0.05),) ')),
    ("the candidate is not the one v5.24 decided", "t_runner", (P + "decisions.py", 'CANDIDATE = "G0" ', 'CANDIDATE = "GM" ')),
    ("the study starts without v5.24's report being checked", "t_runner", (RU, "why = decisions.fault(d) or behind_v524(d)", "why = decisions.fault(d)")),
    ("a job does not check the launch again", "t_runner", (RU, "    else:\n        check_launch(out, a.study)\n        t0", "    else:\n        t0")),
    ("development may use the study's seeds", "t_runner", (RU, "(*range(9530, 9544), *range(9700, 9800))", "(*range(9530, 9544), *range(9700, 9800), *range(7900, 7920))")),
    ("the study's seeds begin at 6000", "t_runner", (RU, "FIRST, DEVELOPMENT = 7000,", "FIRST, DEVELOPMENT = 6000,")),
    ("stage 2 runs behind a stage 1 that ends the study", "t_runner", (RU, 'if r["readings"]["stop"]["ends"] and not m["development"]:', "if False:")),
    ("stage 2 may have other code", "t_runner", (RU, '"constants", "code", "versions") if old[k] != m[k]]', '"constants", "versions") if old[k] != m[k]]')),
    ("the readings are in the key", "t_runner", (RU, "return {**digests((*RUNS, *USED)),", "return {**digests((*RUNS, *USED, *SUMMARY)),")),
    ("stage 2 is told that both filters met N in stage 1", "t_runner", (SU, 'met = read["N"]["met"] if "N" in read else', 'met = dict(GM=True, G0=True) if "N" in read else')),
    ("stage 2 is told that GM missed N, whatever stage 1 said", "t_runner", (SU, 'met = read["N"]["met"] if "N" in read else', 'met = dict(GM=False, G0=True) if "N" in read else')),
    ("stage 1's verdicts on N are swapped between the filters", "t_runner", (SU, 'met = read["N"]["met"] if "N" in read else', 'met = dict(zip(readings.FILTERS, [read["N"]["met"][f] for f in readings.FILTERS[::-1]])) if "N" in read else')),
    ("behind a failed gate stage 2 says that both filters met N", "t_runner", (SU, "{f: False for f in readings.FILTERS}", "{f: True for f in readings.FILTERS}")),
    ("report.json does not have the corrections", "t_runner", (SU, "corrected=list(report.CORRECTED), ", "corrected=[], ")),
    ("report.json does not have the changed rules", "t_runner", (SU, "rules_changed=list(report.CHANGED), ", "rules_changed=[], ")),
    ("report.json has one of the two changed rules", "t_runner", (SU, "rules_changed=list(report.CHANGED), ", "rules_changed=list(report.CHANGED[:1]), ")),
    ("a changed reading file is not named", "t_runner", (SU, "if now[p] != v]", "if False]")),
    ("open decisions start the study", "t_runner", (P + "decisions.py", "    if any(x is None for x in v.values()):", "    if False:"), CRASH),
    ("records of another launch are read", "t_runner", (SU, 'r.get("manifest") != m["key"] or ', "")),
    ("arms on two streams are compared", "t_runner", (SU, 'if len({r["stream"] for r in arms.values()}) != 1:', "if False:")),
    ("the launcher forgets the exact filter", "t_launcher", (LA, "for part in filters exact paper report; do", "for part in filters paper report; do")),
    ("missing files of a part do not stop the later parts", "t_launcher", (LA, '      echo "ALLDONE $(date)" >> "$LOG"\n      exit 1\n    fi\n  done', "    fi\n  done")),
    ("missing files are named, but the launcher goes on to stage 2 and ends well", "t_launcher", (LA, '      echo "ALLDONE $(date)" >> "$LOG"\n      exit 1\n    fi\n  done', "      break\n    fi\n  done")),
    ("the study is launched as a development run", "t_launcher", (LA, "then KIND=--study; LOG=", 'then KIND=""; LOG='))]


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
        r = subprocess.run([sys.executable, "-W", "ignore", "-m", "tools.recall_shared.test_v527", *tests.split()], cwd=root, capture_output=True, text=True,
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
