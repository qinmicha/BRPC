"""Faults injected on purpose into v5.28: every one of them must make a check of test_v528.py fail.  Run from the repository root:

    python -m tools.recall_static.faults_v528 [--workers N] [number ... | from-to]

As tools/recall_shared/faults_v527.py: a fault is one or more edits of a temporary copy of this package, of the launcher and of the specification; before an edit its text must occur exactly
once in its file.  Everything else is a link to the repository's.  The named checks run on the copy, one process per fault, N faults at a time (default 1), and one of them has to fail with its own words (a crash counts only
where the fault says so).  Before the faults the unchanged copy has to pass every check that is named.  The new redraws are never built: see watched in test_v528.py, which no fault edits."""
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
P, SP, LA = "tools/recall_static/", "docs/notes/v528_spec.md", "figs/recall/logs/s28_v528_run.sh"
FI, ST, AR, CH, RE, RP, RU = (f"{P}{f}.py" for f in ("filters", "streams", "arms", "choice", "readings", "report", "run_v528"))
CRASH = "stops by itself"

# (what, checks, edits (file, old, new) ..[, CRASH])
FAULTS = [
    # ---- the filter
    ("theta is moved and nothing pays for it: every proposal is taken", "t_filter t_toy", (FI, "ok = u < there - past", "ok = inside")),
    ("no Metropolis step at all", "t_filter", (FI, "if len(np.unique(th)) < a.distinct * a.stay:", "if False:")),
    ("the Metropolis target forgets the jump law", "t_toy", (FI, "like.since(b, t - 1, new[k]) + log_jump(new[k], served[b], a.memory)", "like.since(b, t - 1, new[k]) - math.log(BOX)")),
    ("... has the jump law of today, not of the regime's birth", "t_toy", (FI, "log_jump(new[k], served[b], a.memory)", "log_jump(new[k], clouds, a.memory)")),
    ("the Metropolis target misses the regime's first batch", "t_toy t_filter", (FI, "there[k] = like.since(b, t - 1, new[k])", "there[k] = like.since(min(b + 1, t - 1), t - 1, new[k])")),
    ("the Metropolis step already sees the batch to come", "t_toy t_filter", (FI, "there[k] = like.since(b, t - 1, new[k])", "there[k] = like.since(b, t, new[k])")),
    ("the target is not carried on with the new batch", "t_toy t_filter", (FI, "np.concatenate([past + like.log(t, th[:n]), fresh])", "np.concatenate([past, fresh])")),
    ("the stay part without 1 - h", "t_filter t_toy", (FI, "math.log((1.0 - a.h) / a.stay)", "math.log(1.0 / a.stay)")),
    ("the uniform part keeps the whole hazard beside the memory", "t_toy", (FI, "v + math.log(a.h * (1.0 - m))", "v + math.log(a.h)")),
    ("the memory part has the weight of one atom per cloud", "t_toy", (FI, "math.log(a.h * m / len(old))", "math.log(a.h * m / len(clouds))")),
    ("the clouds are not moved by the kernel", "t_toy", (FI, "old = move(np.concatenate(clouds), lo, hi, gen(t, MEMORY))", "old = np.concatenate(clouds)")),
    ("the jump density without the edge", "t_jump", (FI, "(1.0 / (ndtr((BOX - atoms) / q) - ndtr(-atoms / q)))", "np.ones(len(atoms))")),
    ("the grid forgets the hazard of the uniform start", "t_grid", (FI, "W[t] = J + (math.log(a.h) if t else 0.0)", "W[t] = J")),
    ("the grid's memory without the kernel", "t_toy", (FI, "g.disperse(laws[end], Q * BOX * unit)", "laws[end]")),
    ("the history begins one batch late in the likelihood", "t_likelihood", (FI, "xy = [self.sh.xy[s] for s in range(b, t + 1)]\n", "xy = [self.sh.xy[max(s, b + 1)] for s in range(b, t + 1)]\n")),
    ("the width of a proposal depends on where the particle is, and nothing corrects it", "t_moves", (FI, "* g.standard_normal(th.shape)", "* (0.4 + 1.2 * th / BOX) * g.standard_normal(th.shape)")),
    ("the grid measures the nearness of clouds in another unit", "t_moves", (FI, "> SAME_REGIME * unit", "> SAME_REGIME * unit * 4.0")),
    ("the filter works with A whatever the emulator", "t_arms", (FI, "self.pf = PF.Filter(sh, name, net, (0,))", 'self.pf = PF.Filter(sh, "A", None, (0,))')),
    ("the grid of the arm without memory is the other's", "t_arms", (AR, "filters.grid(o.sh, name, T, a)", "filters.grid(o.sh, name, T)")),
    # ---- what it may know
    ("the regime ends at the true border", "t_regimes t_look", (FI, "self.start = a + 1 + int(np.argmax(mass[a + 1:]))", "self.start = min(max(a + 1, 12 * ((a + 1 + int(np.argmax(mass[a + 1:])) + 6) // 12)), len(mass) - 1)")),
    ("a regime is closed at the true borders alone", "t_look", (FI, "        if not mass[a + 1:].sum() > TAKES:\n", "        if not mass[a + 1:].sum() > TAKES or t % 12 > 1:\n")),
    ("the estimate looks one batch ahead", "t_look", (FI, "        lz.append(z)\n        laws.append((th, w))\n", "        lz.append(z)\n        if t + 1 < len(like.sh.xy):\n            mean[-1] = float(like.minutes(normalised(lw + like.log(t + 1, th))[0] @ th[:, 0]))\n        laws.append((th, w))\n")),
    ("the grid looks one batch ahead", "t_look", (FI, "        mean.append(minutes(np.exp(laws[-1]) @ g.x))\n", "        ahead = laws[-1] + L.get(t + 1, 0.0)\n        mean.append(minutes(np.exp(ahead - logsumexp(ahead)) @ g.x))\n")),
    # ---- memory and regimes
    ("half of the mass is enough", "t_regimes", (FI, "if not mass[a + 1:].sum() > TAKES:", "if not mass[a + 1:].sum() >= TAKES:")),
    ("regimes of three batches are stored", "t_regimes", (FI, "if self.start - a < self.shortest:", "if self.start - a < self.shortest - 1:")),
    ("... in the code's constant: seen against the specification", "t_spec", (FI, "H, SHORTEST = 0.05, 4 ", "H, SHORTEST = 0.05, 3 ")),
    ("the cloud holds the first batch of the new regime", "t_regimes t_memory", (FI, "        return self.start - 1\n", "        return self.start\n")),
    ("a cloud serves in the batch that stored it", "t_memory", (FI, "    for t in range(batches):\n        m = a.memory if clouds else 0.0\n", "    for t in range(batches):\n        m = a.memory if clouds or t == 14 else 0.0\n        clouds = clouds or ([np.full((ATOMS, 1), 1.5)] if t == 14 and a.memory else [])\n")),
    ("without memory the clouds are kept and used", "t_memory", (FI, "if end is not None and a.memory:\n            x, p", "if end is not None:\n            x, p")),
    ("the arm without memory has a little", "t_memory", (AR, '"static": filters.Settings(memory=0.0)', '"static": filters.Settings(memory=0.05)')),
    ("the memory is never used", "t_memory", (FI, "m = a.memory if clouds else 0.0", "m = 0.0")),
    # ---- v5.22's arms and the paper's code
    ("the rivals get the noise of the batch before", "t_v522", (AR, "sets.get(e, e), st, noise[e], freeze)", "sets.get(e, e), st, [noise[e][0], *noise[e][:-1]], freeze)")),
    ("the rivals run with A whatever is asked", "t_v522", (AR, "M.run(method, c, sets.get(e, e), st,", 'M.run(method, c, "A", st,')),
    ("a configuration of the paper is left out", "t_v522", (AR, 'CELLS = ("published", "prior", "prior fixed", "prior matched")', 'CELLS = ("published", "prior", "prior fixed")')),
    ("the two C-E configurations with a warm-up of one batch are left out", "t_v522", (AR, "return CELLS + EXTRA.get(method, ())", "return CELLS")),
    ("other numbers than v5.22's pass", "t_v522", (RU, 'if old["free"][r["emulator"]][k] != r["laws"][k]:', "if False:")),
    ("all rivals of a job get the noise of its first emulator", "t_arms", (AR, "sets.get(e, e), st, noise[e], freeze)", "sets.get(e, e), st, noise[names[0]], freeze)")),
    ("the added configuration has the warm-up as published", "t_arms", (AR, "(M.CUSUM(warmup_batches=1), M.ADAPTIVE)", "({}, M.ADAPTIVE)")),
    ("the added configuration stays among v5.22's settings", "t_arms", (AR, '        M.SETTINGS["C-E"] = keep\n', "        pass\n")),
    ("the freeze record is not handed to the rivals' guard", "t_v522", (AR, "noise[e], freeze) for e in names", "noise[e], None) for e in names"), CRASH),
    # ---- streams
    ("development may ask for the new redraws (the barrier of the checks still holds)", "t_streams", (ST, "    if not real and new & {u.seed, u.split, u.particle}:", "    if False:")),
    ("streams.py refuses nobody (the builder of the checks does)", "t_streams", (ST, "    if not real and new & {u.seed, u.split, u.particle}:", "    if False:"),
     (ST, "    if os.environ.get(CHECKS) and new & {u.seed, u.split, u.particle}:", "    if False:")),
    ("the study may build its redraws while the checks run", "t_streams", (ST, "    if os.environ.get(CHECKS) and new & {u.seed, u.split, u.particle}:", "    if False:")),
    ("the study takes any stream", "t_streams", (ST, "    if real and u not in units(True):", "    if False:")),
    ("twenty-three redraws", "t_streams t_spec", (ST, "range(4100, 4124)", "range(4100, 4123)")),
    ("the choice rests on the first eleven", "t_streams t_spec", (ST, "FULL = 12 ", "FULL = 11 ")),
    ("every configuration runs on every redraw", "t_streams t_spec", (RU, "for u in halves(plan)[0] for g, es", "for u in sum(halves(plan), []) for g, es")),
    ("the winner runs on one redraw less", "t_streams t_spec", (RU, "for u in halves(plan)[1] for e", "for u in halves(plan)[1][1:] for e")),
    ("a redraw of v5.22 among the new ones", "t_streams", (ST, "tuple(range(4130, 4136))", "(1080, *range(4131, 4136))")),
    # ---- readings
    ("the limit of a clear lead is 0.03", "t_spec t_readings", (RE, "CLEAR, HARM, FIRST, GRID = 0.05,", "CLEAR, HARM, FIRST, GRID = 0.03,")),
    ("a lead is clear without its interval", "t_readings", (RE, '    if not g["low"] > 0:\n        return "UNDECIDED"\n', "")),
    ("three ensembles are enough", "t_readings t_spec", (RE, "ENSEMBLES = 4 ", "ENSEMBLES = 3 ")),
    ("normal quantiles in the interval", "t_readings", (RE, "float(student.ppf(0.975, n - 1))", "1.96")),
    ("the rival is the worst", "t_readings", (CH, "return min(rivals,", "return max(rivals,")),
    ("the rival is chosen under the first ensemble", "t_readings", (CH, "t = part(mean_of(list(tables.values())), first)", "t = part(next(iter(tables.values())), first)")),
    ("the rival is chosen on all streams", "t_readings", (CH, "return dict(winner=best(t, rivals),", "return dict(winner=best(mean_of(list(tables.values())), rivals),")),
    ("the rival is chosen by another score than the verdict's", "t_readings", (CH, "return min(rivals, key=lambda a: float(column(table, a).mean()))", "return min(rivals, key=lambda a: float(column(table, a, 'late').mean()))")),
    ("only a C-E can win", "t_readings", (CH, "return dict(winner=best(t, rivals),", 'return dict(winner=best(t, [r for r in rivals if r.startswith("C-E")] or rivals),')),
    ("P chooses the rival again on all 24", "t_readings", (RE, "    t = mean_of(list(tables.values()))\n    begin,", '    t = mean_of(list(tables.values()))\n    winner = best(t, [a for a in next(iter(t.values())) if a[:3] in ("B-E", "C-E", "RRA") and all(a in v for v in t.values())])\n    begin,')),
    ("a B-E that won is judged on the first 12", "t_readings", (RE, "g, last = gain(t, winner, ours), gain(end, winner, ours)", 'g, last = gain(begin if winner.startswith("B-E") else t, winner, ours), gain(end, winner, ours)')),
    ("the last 12 are all 24", "t_readings", (RE, "gain(end, winner, ours)", "gain(t, winner, ours)")),
    ("the ensembles are counted on the first streams", "t_readings", (RE, "each = {e: gain(v, winner, ours)", "each = {e: gain(part(v, first), winner, ours)")),
    ("a lead needs no last 12", "t_readings t_report", (RE, 'if last == ("BETTER" if "BETTER" in every else every) or', "if True or")),
    ("WORSE needs no last 12", "t_readings", (RE, 'or every not in ("CLEARLY BETTER", "BETTER, NOT CLEARLY", "WORSE"):', 'or every not in ("CLEARLY BETTER", "BETTER, NOT CLEARLY"):')),
    ("N has a word for a gain", "t_readings t_report", (RE, "top, better=False)", "top)")),
    ("M: the word at revisits comes from the late batches", "t_readings", (RE, 'revisits=word(out["revisit"])', 'revisits=word(out["late"])')),
    ("M: the harm at first visits is taken at revisits", "t_readings", (RE, 'h = gain(table, "memory", "static", "first")', 'h = gain(table, "memory", "static", "revisit")')),
    ("R: the arm without memory is not looked at", "t_readings", (RE, 'arms: Sequence[str] = ("memory", "static")', 'arms: Sequence[str] = ("memory",)')),
    ("better at first visits is called harm within a limit", "t_readings", (RE, '        return "MEMORY IS BETTER"\n', '        return "HARM WITHIN THE LIMIT"\n')),
    ("the median is the mean", "t_readings", (RE, "median=float(np.median(d))", "median=float(np.mean(d))")),
    ("the sign of the gain", "t_readings", (RE, "return interval(column(table, theirs, key) - column(table, ours, key))", "return interval(column(table, ours, key) - column(table, theirs, key))")),
    ("the stream's first regime counts as a first visit", "t_readings", (CH, "r((n <= EARLY) & ~back & ~start)", "r((n <= EARLY) & ~back)")),
    ("revisits and first visits exchanged", "t_readings", (CH, '"revisit": r((n <= EARLY) & back)', '"revisit": r((n <= EARLY) & ~back)')),
    ("harm on P20 by the mean alone", "t_readings", (RE, 'startswith("PAPER") for s in table) else g["high"]\n', 'startswith("PAPER") for s in table) else g["mean"]\n')),
    ("particles above the grid pass", "t_readings", (RE, "all(abs(v) <= GRID", "all(-v <= GRID")),
    # ---- the choice's file and the report
    ("the choice can be made again", "t_choice", (RU, 'if part in ("rivals", "selection") and ended(out, "selection"):', "if False:")),
    ("... while a winner job is there", "t_choice", (RU, "    if late:\n        fail(f\"the choice", "    if False:\n        fail(f\"the choice")),
    ("jobs believe the file of the choice", "t_choice", (RU, "if any(made.get(k) != v for k, v in", "if False and any(made.get(k) != v for k, v in")),
    ("a winner job does not check the choice", "t_choice", (RU, 'method, cell = frozen(out, m)["A"', 'method, cell = record(out, "selection", m)["groups"]["A"')),
    ("a winner outside the 14 configurations passes", "t_choice", (RU, "    if odd:\n", "    if False:\n")),
    ("the report does not look which configuration a winner job ran", "t_choice", (RP, "                want = {(a, es[0], c)}\n", '                want = {(v["method"], v["emulator"], v["cell"]) for v in r["runs"]}\n')),
    ("... nor with which choice", "t_choice", (RP, 'or (part == "winner" and r["selection"] != digest)', "")),
    ("the winner jobs under E run A's winner", "t_choice", (RU, 'frozen(out, m)["A" if e == "A" else "E"]["winner"]', 'frozen(out, m)["A"]["winner"]')),
    ("the choice does not wait until the redraws differ", "t_choice", (RU, "return dict(chosen(out, m), redraws=distinct(out, m))", "return dict(chosen(out, m), redraws=30)")),
    ("two equal redraws pass", "t_choice", (RU, "or len({*every}) != len(every):", "or False:")),
    ("a redraw of v5.22 passes", "t_choice", (RU, 'if not m["development"] and {*every} & {*m["digests"]}:', "if False:")),
    ("the report uses P, M and N whatever R says", "t_report", (RP, 'v if v["r"]["agree"] else X.withheld(v)', "v")),
    ("... M and N alone", "t_report", (RE, '(("p", ("verdict", "all_word", "last_word")), ("m", ("all", "revisits", "first")), ("n", ("verdict",)))', '(("p", ("verdict", "all_word", "last_word")),)')),
    ("... the gains per ensemble without a word", "t_report", (RP, '" + f" ({X.UNUSED})" * (p["verdict"] == X.UNUSED) + ": "', ': "')),
    ("M on the first 12 alone", "t_report", (RP, 'v["m"] = X.reading_m(t)', 'v["m"] = X.reading_m(X.part(t, [u.name for u in V.halves(plan)[0]]))')),
    ("MODE0 gets N's word", "t_report", (RP, '                v["loss"] = X.gain(t, "memory", "free")\n', '                v["loss"], v["n"] = X.gain(t, "memory", "free"), X.reading_n(t)\n')),
    ("a failed MODE0 job is passed over in silence", "t_report", (RP, '            facts["missing"].append(name)\n', "")),
    ("a MODE0 job that fails stops the rivals", "t_launch", (LA, "$PY jobs $part --missing --needed", "$PY jobs $part --missing")),
    ("... and leaves the exit code at 0", "t_launch", (LA, "exit $BAD", "exit 0")),
    ("any job of ours may be missing", "t_launch", (RU, 'return job.startswith("ours_MODE0_")', 'return job.startswith("ours_")')),
    ("the report is not made again when a record is newer", "t_launch", (RU, " and not any(p.is_file() and p.stat().st_mtime_ns > made for p in f.parent.glob(\"*.json\"))", "")),
    ("... only when a job that was missing has ended", "t_launch", (RU, "> made for p in f.parent.glob(\"*.json\"))", "> made for p in f.parent.glob(\"ours_*.json\"))")),
    ("E is read from the ensembles that are there", "t_report", (RP, "names = {u.name for u in V.units(plan) if u.arm == kind}, [e for e in plan[\"emulators\"] if ", "names = {u.name for u in V.units(plan) if u.arm == kind}, [e for e in plan[\"emulators\"] if (kind, e) in tables and ")),
    ("M does not say what it compares with", "t_report", (RP, "f\"`static` minus `memory` {span(q['gains']['rmse'])}\"", "f\"{span(q['gains']['rmse'])}\"")),
    # ---- specification, runner, launcher
    ("the Metropolis step in the code alone", "t_spec", (FI, "STEP, LEAST = 2.38,", "STEP, LEAST = 2.0,")),
    ("the first three batches of a regime", "t_spec", (CH, "EARLY = 2 ", "EARLY = 3 ")),
    ("the share of uniform points in the specification alone", "t_spec", (SP, "5 % of the points uniform", "10 % of the points uniform")),
    ("a constant in the specification alone", "t_spec", (SP, "h = 0.05 per batch", "h = 0.10 per batch")),
    ("a limit in the specification alone", "t_spec", (SP, "mean gain at least 0.05 min", "mean gain at least 0.04 min")),
    ("the study starts from files that are not committed", "t_runner", (RU, '*V.COMMITTED, "tools/recall_multi", "tools/recall_static",', '*V.COMMITTED, "tools/recall_multi",')),
    ("development may write into the study's folder", "t_runner", (RU, "for d in (DIR, *V.FOLDERS) if", "for d in V.FOLDERS if")),
    ("the filter's code is not in the key", "t_runner", (RU, 'for m in ("__init__", "filters", "streams", "arms", "choice", "run_v528"))', 'for m in ("__init__", "streams", "arms", "choice", "run_v528"))')),
    ("a job does not look at the manifest", "t_launch", (RU, "    diff = changed(m, basis(m[\"given\"], real))\n    if diff:\n        fail(f\"{out}/manifest.json: changed", "    diff = []\n    if diff:\n        fail(f\"{out}/manifest.json: changed")),
    ("a job prints its result", "t_launch", (RU, "print(f\"{VERSION}: {a.name}, {r['job_seconds']:.1f} s\")", "print(f\"{VERSION}: {a.name}, {r['job_seconds']:.1f} s RMSE\")")),
    ("the launcher runs the rivals first", "t_launch", (LA, "for part in ours rivals selection", "for part in rivals ours selection")),
    ("the launcher runs finished jobs again", "t_launch", (RU, "if not (a.missing and ended(a.out, n)) and", "if")),
    ("the choice is not in the key", "t_runner", (RU, '"arms", "choice", "run_v528"))\nSUMMARY', '"arms", "run_v528"))\nSUMMARY'))]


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
    """The edits whose text is not there exactly once, or whose file is not the copy's own."""
    return [f"{f}: {(root / f).read_text(encoding='utf-8').count(old)} times: {old[:90]!r}" for f, old, new in edits
            if old == new or (root / f).read_text(encoding="utf-8").count(old) != 1 or not (root / f).resolve().is_relative_to(root)]


def check(root: Path, tests: str) -> tuple:
    """(kind: passed, failed, crashed or hangs; the words) of the checks on a copy, which comes first on the path."""
    env = {k: v for k, v in os.environ.items() if not k.startswith(("BRPC_", "PYTHONPATH"))}
    try:
        r = subprocess.run([sys.executable, "-W", "ignore", "-m", "tools.recall_static.test_v528", *tests.split()], cwd=root, capture_output=True, text=True, timeout=1500,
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
