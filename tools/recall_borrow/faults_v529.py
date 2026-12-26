"""Faults injected on purpose into v5.29: every one of them must make a check of test_v529.py fail.  Run from the repository root:

    python -m tools.recall_borrow.faults_v529 [--workers N] [number ... | from-to]

As tools/recall_static/faults_v528.py: a fault is one or more edits of a temporary copy of this package, of the launcher and of the specification; before an edit its text must occur exactly once in its file.
Everything else is a link to the repository's.  The named checks run on the copy, one process per fault, N faults at a time (default 1), and one of them has to fail with its own words (a crash counts only where the
fault says so).  Before the faults the unchanged copy has to pass every check that is named.  THE NEW REDRAWS ARE NEVER BUILT, whatever a fault does: test_v529.py, which no fault may edit (look), replaces the builder
below streams.py by one that refuses their numbers, written out there, before any check runs."""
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
P, SP, LA = "tools/recall_borrow/", "docs/notes/v529_spec.md", "figs/recall/logs/s29_v529_run.sh"
LW, DI, ST, AR, CH, RE, RP, RU = (f"{P}{f}.py" for f in ("laws", "discrepancy", "streams", "arms", "choice", "readings", "report", "run_v529"))
CRASH = "stops by itself"

# (what, checks, edits (file, old, new) ..[, CRASH])
FAULTS = [
    # ---- what the filter leaves
    ("the laws are kept without their weights", "t_laws", (LW, "KEEP.append((th[:, 0], w, born, clouds))", "KEEP.append((th[:, 0], np.full(len(w), 1 / len(w)), born, clouds))")),
    ("a law sits on the lower point alone", "t_laws", (LW, "np.bincount(low, w * (1 - (at - low)), n) + np.bincount(low + 1, w * (at - low), n)", "np.bincount(low, w, n)")),
    ("a store holds the first batch of the regime after it", "t_stores", (LW, "(a, b - 1) for t, a, b in closed", "(a, b) for t, a, b in closed")),
    ("a cloud that takes the place of others does not bring their rows", "t_stores", (LW, "(*(r for k in near for r in out[k].regimes), events[t - 1])", "(events[t - 1],)")),
    ("... brings those of every cloud", "t_stores", (LW, "if np.abs(q.mean(0) - c.mean(0)).max() <= F.SAME_REGIME]", "if True]")),
    ("the density of a store has the uniform part in it", "t_stores", (LW, "[c], 1.0))", "[c], 0.5))")),
    ("the returning regime without the chance of a new one", "t_returned t_mixture", (LW, "post = (part / ((1.0 - k.memory) / F.BOX + part.sum(0)))", "post = (part / part.sum(0))")),
    ("every store counts as if it were alone", "t_returned", (LW, "part = k.memory / len(k.served[b]) *", "part = k.memory *")),
    ("the stores of today, not those that served the birth batch", "t_mixture", (DI, "back = {i: p for i, p in laws.returned(kept, b, law).items()", "back = {i: p for i, p in laws.returned(kept._replace(served=[kept.served[t]] * len(kept.served)), b, law).items()"),
     (DI, "        served = kept.served[b]\n", "        served = kept.served[t]\n"), CRASH),
    # ---- the forecasts
    ("the emulator is not taken off the responses", "t_mixture", (DI, "own, r, memo = np.concatenate(rows[b:t + 1]), y - f, {}", "own, r, memo = np.concatenate(rows[b:t + 1]), y - 0 * f, {}")),
    ("no nugget", "t_mixture", (DI, "C[np.diag_indices(len(D))] += k.rho", "C[np.diag_indices(len(D))] += 1e-6")),
    ("the own rows without today's batch", "t_mixture t_rows", (DI, "own, r, memo = np.concatenate(rows[b:t + 1])", "own, r, memo = np.concatenate(rows[b:t + 1] if t == b else rows[b:t])")),
    ("the own rows begin before the regime", "t_mixture t_rows", (DI, "own, r, memo = np.concatenate(rows[b:t + 1])", "own, r, memo = np.concatenate(rows[max(b - 1, 0):t + 1])"), (DI, "np.concatenate([history(held, own, new), own])", "np.concatenate([held[~np.isin(held, own)], own])")),
    ("the forecast knows the batch that it forecasts", "t_look", (DI, "own, r, memo = np.concatenate(rows[b:t + 1]), y - f, {}", "own, r, memo = np.concatenate(rows[b:t + 1]), y - f + 1e-3 * y[new].mean(), {}")),
    ("the laws of the batch to come", "t_look t_mixture", (DI, "mixture(kept, table, x, y, rows, t, rows[t + 1], k)", "mixture(kept._replace(births=[{b: v for b, v in n.items() if b <= s} if sum(v.sum() for b, v in n.items() if b <= s) > 0.5 else kept.births[s] for s, n in enumerate([*kept.births[1:], kept.births[-1]])]), table, x, y, rows, t, rows[t + 1], k)")),
    ("a borrowed copy stays", "t_rows", (DI, "    held = MS.without_copies(held, own, new)\n", "")),
    ("both copies in the borrowed history stay", "t_rows", (DI, "return np.delete(held, twice[1:])", "return held")),
    ("... both go", "t_rows", (DI, "return np.delete(held, twice[1:])", "return np.delete(held, twice)")),
    ("... in the reference alone they stay", "t_rows", (DI, "D = np.concatenate([history(np.concatenate(before), own, new), own])", "D = np.concatenate([MS.without_copies(np.concatenate(before), own, new), own])")),
    ("no birth batch of weight: a forecast of zero", "t_rows", (DI, "    if not births:\n", "    if False:\n")),
    ("rows of the running regime count as history", "t_rows", (DI, "if any(last >= b for _, last in kept.stores[store].regimes):", "if False:")),
    ("a row may be used twice", "t_rows", (DI, "if len({*D.tolist(), *new.tolist()}) != len(D) + len(new):", "if False:")),
    ("the control has its own rows", "t_mixture", (DI, "follows = dict(zip(served, served[1:] + served[:1]))", "follows = dict(zip(served, served))")),
    ("recall takes the wrong store", "t_mixture", (DI, '(("recall", lambda i: i), ("shifted", follows.get))', '(("recall", follows.get), ("shifted", follows.get))')),
    ("borrowing all the time, whatever the chance of a new regime", "t_mixture", (DI, "rest = 1.0 - sum(back.values())", "rest = 0.0 if back else 1.0"), (DI, "out[arm] += W * p * mu(of(i))", "out[arm] += W * p / sum(back.values()) * mu(of(i))")),
    ("the births are not rescaled", "t_mixture", (DI, "W, law = mass[b] / total, kept.births[t][b]", "W, law = mass[b], kept.births[t][b]")),
    ("own is given the store too", "t_mixture", (DI, 'out["own"] += W * mu(None)', 'out["own"] += W * mu(next(iter(back), None))')),
    ("told reads the level of the segment to come", "t_rows", (DI, "for i, s in enumerate(segments):\n        before", "for i, s in enumerate(segments):\n        s = dict(s, reg=segments[min(i + 1, len(segments) - 1)][\"reg\"])\n        before")),
    # ---- the arms
    ("a boundary reaches the arms", "t_look", (AR, "got = D.forecasts(kept, table, p.x, p.y, rows, k)", "got = {a: v * (1 + 1e-6 * len(segments)) for a, v in D.forecasts(kept, table, p.x, p.y, rows, k).items()}")),
    ("static own comes from the filter with memory", "t_arms", (AR, 'forecasts["static own"] = got["own"]', 'forecasts["static own"] = forecasts["own"]')),
    ("the grid of the arm without memory is the other's", "t_arms", (AR, "F.grid(o.sh, name, T, a)", "F.grid(o.sh, name, T)")),
    ("a batch with other rows is taken", "t_arms", (AR, 'if not all(np.array_equal(b["y"], p.y[r]) and np.array_equal(b["x"], p.x[r]) for b, r in zip(v.batches, rows)):', "if False:")),
    ("the forecasts stay standardised", "t_arms", (AR, "forecasts={a: MS.to_raw(forecasts[a]).tolist() for a in FORECASTS}", "forecasts={a: forecasts[a].tolist() for a in FORECASTS}")),
    ("the table of the emulator is always the first ensemble's", "t_two", (AR, "[name] for i in range(0, len(p.x), 100)]", "[emu.names[-1] if len(sets) < 2 else [*sets][0]] for i in range(0, len(p.x), 100)]")),
    ("the paper's runs of a job share the first one's forecasts", "t_two t_rivals", (AR, "dict(r, forecast=f) for r, (f, _) in zip(runs, got)", "dict(r, forecast=got[0][0]) for r, (f, _) in zip(runs, got)")),
    ("... their forecasts are shifted by one run", "t_rivals", (AR, "for r, (f, _) in zip(runs, got)]", "for r, (f, _) in zip(runs, got[1:] + got[:1])]")),
    ("the number of forecasts is not looked at", "t_rivals", (AR, "if len(got) != len(runs) or any(", "if any(")),
    ("the responses are taken for the forecasts", "t_rivals", (AR, 'np.asarray(r["y_pred_hist"], float).tolist()', 'np.asarray(r["y_true_hist"], float).tolist()')),
    ("the harness stays changed", "t_rivals", (AR, "        C.run_brpc, R.run_plantSim = run, keep\n", "        pass\n")),
    ("a fit that did not converge is taken", "t_kernel", (AR, "or not got[best].success:", "or False:")),
    ("the words of another start are looked at", "t_kernel", (AR, "best = min(range(len(got)), key=lambda i: got[i].fun)", "best = max(range(len(got)), key=lambda i: got[i].fun)"), CRASH),
    ("the paper's code gets the noise of the batch to come", "t_look_rivals", (AR, "runs = A28.rivals(st, method, names, noise, sets, freeze, only)", "runs = A28.rivals(st, method, names, {e: [*v[1:], v[-1]] for e, v in noise.items()}, sets, freeze, only)")),
    # ---- streams
    ("development may build a new redraw", "t_streams", (ST, "if not real and new & {u.seed, u.split, u.particle}:", "if False:")),
    ("the checks may build a new redraw", "t_streams", (ST, "if os.environ.get(CHECKS) and new & {u.seed, u.split, u.particle}:", "if False:")),
    ("the study takes any stream", "t_streams", (ST, "if real and u not in units(True):", "if False:")),
    ("artificial responses", "t_streams", (ST, "return S.make(u, True)", "return S.make(u, False)")),
    ("a redraw of v5.28 among the new ones", "t_streams", (ST, '"R4": tuple(range(4300, 4324))', '"R4": tuple(range(4100, 4124))')),
    ("the choice on one more stream than announced", "t_spec t_streams", (ST, 'FULL = {"R4": 12, "R20": 6}', 'FULL = {"R4": 13, "R20": 6}')),
    # ---- scores and choice
    ("the first batch after a change counts in PRED", "t_scores", (CH, "PRED=n >= 2,", "PRED=n >= 1,")),
    ("returns and first visits are exchanged", "t_scores", (CH, "REV=(n >= 2) & back, FIRST=(n >= 2) & ~back", "REV=(n >= 2) & ~back, FIRST=(n >= 2) & back")),
    ("the copies are scored", "t_scores", (CH, "~np.isin(np.concatenate(rows[1:]), COPIES)", "np.ones(sum(size), bool)")),
    ("the share is of the number of rows", "t_scores t_report", (CH, 'float(e2[on["N1"]].sum() / e2[on["ALL"]].sum())', 'float(on["N1"].sum() / on["ALL"].sum())')),
    ("rival T is chosen by the response too", "t_report t_choice", (CH, 'BY = {"Y": "PRED", "T": "theta"}', 'BY = {"Y": "PRED", "T": "PRED"}')),
    ("rival Y is chosen on the whole stream", "t_report", (CH, 'BY = {"Y": "PRED", "T": "theta"}', 'BY = {"Y": "ALL", "T": "theta"}')),
    ("the secondary endpoint is the RMSE over the rows", "t_scores t_rivals", (CH, "float(np.mean([math.sqrt(v.mean()) for v in np.split(e2, ends)]))", "float(np.sqrt(e2.mean()))")),
    ("the batches begin one row late", "t_scores", (CH, "np.cumsum([len(r) for r in rows[1:]])[:-1]", "np.cumsum([len(r) for r in rows[1:]])[:-1] + 1")),
    # ---- readings
    ("Y reads the whole stream", "t_readings", (RE, 'pred, late = ratio(t, "recall", y, "PRED")', 'pred, late = ratio(t, "recall", y, "ALL")')),
    ("the later half is all streams", "t_readings t_report", (RE, "end = part(t, [s for s in t if s not in first])", "end = t")),
    ("Y is held against rival T", "t_readings", (RE, 'y, z, n, k = winners["Y"], winners["T"]', 'y, z, n, k = winners["T"], winners["T"]')),
    ("T is held against rival Y", "t_readings", (RE, 'y, z, n, k = winners["Y"], winners["T"]', 'y, z, n, k = winners["Y"], winners["Y"]')),
    ("a loss is a gain", "t_readings", (RE, 'column(table, ours, "theta") - column(table, theirs, "theta")', 'column(table, theirs, "theta") - column(table, ours, "theta")')),
    ("a lead stands without the later half", "t_readings t_report", (RE, 'agrees = later_y == ("BETTER" if all_y in LEAD else all_y)', "agrees = True")),
    ("no loss stands without the later half", "t_readings", (RE, "together(all_t, later_t, all_t == later_t, n, k)", "together(all_t, later_t, True, n, k)")),
    ("three ensembles are enough", "t_readings t_spec", (RE, "ENSEMBLES = 4 ", "ENSEMBLES = 3 ")),
    ("the limit of the history at returns", "t_spec", (RE, "HISTORY, FIRST, THETA, CONTROL = 0.80,", "HISTORY, FIRST, THETA, CONTROL = 0.85,")),
    ("B reads returns from all batches", "t_readings", (RE, 'revisits=word_b(b["REV"], HISTORY)', 'revisits=word_b(b["ALL"], HISTORY)')),
    ("F reads the returns", "t_readings", (RE, 'firsts=word_f(b["FIRST"])', 'firsts=word_f(b["REV"])')),
    ("a failed control takes no word away", "t_report", (RP, 'v = v if v["c"]["agree"] else X.withheld(v)', "v = v")),
    ("the grid is not a control", "t_readings t_report", (RE, "agree=shifted > CONTROL and all(abs(v) <= GRID for v in d.values())", "agree=shifted > CONTROL")),
    ("YES without a look at theta", "t_readings", (RE, 'and v["t"]["verdict"] == NO_LOSS:\n        return "YES"', 'and True:\n        return "YES"')),
    ("a YES is silent on what borrowing harms", "t_readings", (RE, 'return "YES" + but(v["h"])', 'return "YES"')),
    ("... on first visits", "t_readings", (RE, '* (h["firsts"] == "PRICE" or (f["low"] > 1 and h["firsts"] != NO_PRICE))', "* 0")),
    ("a later loss is hidden behind an open word", "t_readings", (RE, 'and later in ("NOT DECIDED", "LOSS NOT EXCLUDED", "no reading")):', "):")),
    ("the secondary endpoint is held against rival T", "t_readings", (RE, 'for a, b in (("rival", y), ("own", "own"))', 'for a, b in (("rival", z), ("own", "own"))')),
    ("... its later half is all streams", "t_readings", (RE, 'for w, s in (("", t), (" later", end))}', 'for w, s in (("", t), (" later", t))}')),
    # ---- report
    ("every cell answers the question", "t_report", (RP, "X.answer(v) if c == X.ANSWER else None", "X.answer(v)")),
    ("the whole stream always hardly moves", "t_report", (RP, "if 1 - whole < 0.5 * (1 - behind) else", "if True else")),
    ("a ratio above 1 leaves less than half", "t_left", (RP, "    if whole >= 1:\n", "    if whole >= 9:\n")),
    ("the reason stands whatever the shares", "t_left", (RP, "min(shares) > 0.5", "min(shares) > 0.0")),
    ("... with one method's share", "t_left", (RP, "min(shares) > 0.5", "max(shares) > 0.5")),
    ("worse within the tolerance is called harm", "t_readings", (RE, '(f["low"] > 1 and h["firsts"] != NO_PRICE)', 'f["low"] > 1')),
    ("... is not said", "t_readings", (RE, '* (f["low"] > 1 and h["firsts"] == NO_PRICE)', "* 0")),
    ("the secondary endpoint is missing", "t_report", (RP, '[f"ours / BRPC (the same), MEAN OF THE BATCH RMSEs, every forecast batch"', '["ours"')),
    ("the whole stream is missing from the outcome", "t_report", (RP, '[f"ours / BRPC ({who}, chosen on the score from the second batch on), WHOLE STREAM", ci(v["whole"])', '[f"ours / best BRPC ({who}), second batch on", ci(v["y"]["all"])')),
    ("static own has the theta of the filter with memory", "t_report t_launch", (RP, '"static own": "static"}', '"static own": "memory"}')),
    ("the share printed is that of own", "t_report", (RP, "change carries {100 * mean['recall']['share']:.1f}", "change carries {100 * mean['own']['share']:.1f}")),
    ("a job with another kernel is read", "t_choice", (RP, '(r["emulator"], r["kernel"]) != (e, facts["kernels"][e])', '(r["emulator"], 0) != (e, 0)')),
    ("a winner of another choice is read", "t_choice", (RP, ' or (part == "winner" and r["selection"] != digest)', "")),
    # ---- the runner
    ("rows, segments and truth of the records are not compared", "t_choice", (RU, "or seen.setdefault(u.name, mine) != mine:", "or not seen.setdefault(u.name, mine):")),
    ("... the truth is not", "t_choice", (RU, 'for k in ("rows", "segments", "truth", "digest", "unit")}', 'for k in ("rows", "segments", "digest", "unit")}')),
    ("... not before the choice", "t_choice", (RU, 'files, same = m["plan"], {}, {}, paired(out, m)', 'files, same = m["plan"], {}, {}, paired(out, m, ("rivals",))')),
    ("... not those of the winners", "t_choice", (RP, 'V.paired(out, m, ("ours", "rivals", "winner"))', 'V.paired(out, m)')),
    ("the winners do not look at the choice again", "t_choice", (RU, "if any(made.get(k) != v for k, v in again.items()):", "if False:")),
    ("a winner that is no configuration runs", "t_choice", (RU, "    if odd:\n", "    if False:\n")),
    ("only rival Y runs on the later streams", "t_choice", (RU, "list(dict.fromkeys(group[r][\"winner\"] for r in choice.BY))", "[group[\"Y\"][\"winner\"]]")),
    ("the winners of R4 run on R20", "t_choice", (RU, "cell_of = lambda u, e: f\"{u.arm} {'A' if e == 'A' else 'E'}\"", "cell_of = lambda u, e: f\"R4 {'A' if e == 'A' else 'E'}\""), CRASH),
    ("the choice is made again", "t_choice", (RU, 'if part in ("rivals", "selection") and ended(out, "selection"):', "if False:")),
    ("... with winners there", "t_choice", (RU, "    if late:\n", "    if False:\n")),
    ("two redraws may be one stream", "t_choice", (RU, "or len({*every}) != len(every):", "or False:")),
    ("a stream of v5.22 may come again", "t_choice", (RU, 'if not m["development"] and {*every} & {*m["digests"]}:', "if False:")),
    ("the study does not wait for v5.28", "t_waits", (RU, "read = waits() if real else {}", "read = {}")),
    ("... reads R of R4 alone", "t_waits", (RU, 'for k in ("R4", "P20") for g in ("E", "A"))', 'for k in ("R4",) for g in ("E", "A"))')),
    ("... takes a missing cell for agreement", "t_waits", (RU, "if agree.get(c) is not True]", "if agree.get(c) is False]")),
    ("... takes a report that is older than a record", "t_waits", (RU, "if not ended(d, j) and not V28.optional(j)]", 'if not (d / f"{j}.json").is_file() and not V28.optional(j)]')),
    ("... takes the verdict on another filter", "t_waits", (RU, 'if m["code"].get(p) != sha256(ROOT / p)]', "if False]")),
    ("the study runs from files that are not committed", "t_runner", (RU, "    if bad:\n        fail(\"the study runs", "    if False:\n        fail(\"the study runs")),
    ("development writes into v5.28's folder", "t_runner", (RU, "for d in (DIR, V28.DIR, *V.FOLDERS)", "for d in (DIR, *V.FOLDERS)")),
    ("the kernel's code is not in the key", "t_runner", (RU, "CODE = tuple(dict.fromkeys((*RUNS, *USED, *V28.CODE)))", "CODE = tuple(dict.fromkeys((*RUNS, *V28.CODE)))")),
    ("a job goes on with other code", "t_launch", (RU, "    if diff:\n        fail(f\"{out}/manifest.json: changed", "    if False:\n        fail(f\"{out}/manifest.json: changed")),
    # ---- specification and launcher
    ("another limit in the specification", "t_spec", (SP, "mean ratio <= 0.85 on R4", "mean ratio <= 0.90 on R4")),
    ("other streams in the specification", "t_spec", (SP, "stream seeds = split ids 4300-4323;", "stream seeds = split ids 4300-4322;")),
    ("the launcher announces other numbers", "t_spec", (LA, "#   rivals     216", "#   rivals     144")),
    ("the launcher goes on without a job", "t_launch", (LA, "    break\n", "    :\n")),
    ("the launcher runs everything again", "t_launch", (LA, "JOBS=$($PY jobs $part --missing", "JOBS=$($PY jobs $part")),
]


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
            if old == new or f == f"{P}test_v529.py" or (root / f).read_text(encoding="utf-8").count(old) != 1 or not (root / f).resolve().is_relative_to(root)]


def check(root: Path, tests: str) -> tuple:
    """(kind: passed, failed, crashed or hangs; the words) of the checks on a copy, which comes first on the path."""
    env = {k: v for k, v in os.environ.items() if not k.startswith(("BRPC_", "PYTHONPATH"))}
    try:
        r = subprocess.run([sys.executable, "-W", "ignore", "-m", "tools.recall_borrow.test_v529", *tests.split()], cwd=root, capture_output=True, text=True, timeout=1500,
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
