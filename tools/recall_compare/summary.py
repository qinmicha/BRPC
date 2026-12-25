"""The summary of a stage of v5.22 (docs/notes/v522_spec.md, binding): from the records of its jobs to summary.json and tables.md.  run_v522 calls make as the last job.

ITS CODE IS NOT IN THE KEY OF THE RUNS (run_v522.SUMMARY: scores.py, report.py and this file).  Nothing of it is used by another job, so after a correction the runs stay and the
summary is made again: delete summary.json and tables.md of the stage and give the same command.  made_by in the record, and the last table of the text, name the digests of the three
files, the commit and the constants the summary rests on.

STAGE 2 READS STAGE 1.  The rule of the fourth amendment asks for A and for E.  A's verdicts are stage 1's: ten particle seeds and all configurations.  They are made here from the
records of stage 1's jobs, with the code of today, not taken from its summary; stage 2's text says if stage 1's own text was made by other code.  A and Ac ran in both stages: every
number that both have must be the same (agree)."""
from __future__ import annotations

import hashlib
import math
from pathlib import Path
from types import SimpleNamespace
from typing import Optional

import numpy as np

import tools.compare_brpc_plantsim as C
from tools.recall_emulator.run_v519 import read_json, sha256
from tools.recall_explore import core
from tools.recall_nine import runner as R
from tools.recall_refit import scores as SC

from . import methods as M
from . import report as P
from . import scores as X
from . import stages as G
from . import streams as S
from .emulators import A, AC, fail
from .stages import PARTS, SPEC, VERSION, cells, job_of, jobs, own_record, units

ROOT = Path(__file__).resolve().parents[2]
FILES = ("scores", "report", "summary")


# ------------------------------------------------------------------------------------------------------------ what it rests on
def design() -> dict:
    return dict(limit=X.LIMIT, direct=X.DIRECT, keys=X.KEYS, drift_keys=X.DRIFT_KEYS, middle=X.MIDDLE, rule=X.RULE, agree=SC.LIMITS["networks"])


def made_by() -> dict:
    return dict(code={f"{f}.py": sha256(Path(__file__).with_name(f"{f}.py")) for f in FILES}, design=design(), commit=core.git("rev-parse", "HEAD"))


def precheck() -> None:
    """The constants of the summary's code are the specification's."""
    me, rule = SimpleNamespace(SPEC=str(ROOT / SPEC)), X.RULE
    want = dict(agree=[X.LIMIT], limit=[X.LIMIT], early=[C.EARLY], middle=list(X.MIDDLE), clear=[rule["least"], rule["errors"]], level=[rule["level"], rule["errors"], rule["narrow"]],
                grid=[X.LIMIT])
    got = R.numbers_in(me, dict(
        agree=r"must agree within (0\.\d+) min on the mean over the runs of a stream", limit=r"mean RMSE \(limit (0\.\d+) min\), and besides the RMS difference",
        early=r"early MAE \(n <= (\d)\)", middle=r"by level, (\d+)-(\d+) min separately",
        clear=r"Clear for one side on a stream: \|D\| >= (0\.\d+) min, every run has that sign, and \|D\| >= (\d) standard errors over runs\.",
        level=r"Level: \|D\| <= (0\.\d+) min and (\d) standard errors <= (0\.\d+) min\. Otherwise unclear\.",
        grid=r"free is within (0\.\d+) min of the grid\."))
    R.compare(me, want, got)
    one, two, three = S.HEADLINE
    said = (f"Clear overall: {one}, {two} and {three} give the same verdict under A;", f"with at least {('one', 'two', 'three', 'four', 'five')[SC.needed(5) - 1]} of the five on that side;")
    if X.DIRECT != ("PAPER", "P20") or any(v not in R.spec_text(me) for v in said):
        fail(f"the constants are not those of {SPEC}: the streams of the paper's own design, those of the verdict or the share of the ensembles")


# ------------------------------------------------------------------------------------------------------------ from the records
def gather(out, m: dict) -> tuple:
    """(book, runs of the paper's methods {(arm, law, emulator): records}, facts) from all records, each checked against the design and against its stream, made again: the same
    batches for every method and emulator, for every run with adaptive noise the noise that our filters' job of its run has for its emulator, for the runs of one stream the same
    noise, targets, grid and constant theta, and for two particle seeds of one stream never the same estimates (nothing random was drawn twice).  facts: same, cost; true {arm: true changes}; alarms, answers {(arm, law, emulator): per run, alarms after batch 0 | methods.answers};
    apart {(arm, law, emulator): {run: distance of our particle filter from the grid}}; shares {(arm, emulator): mean weights of free-q}; targets {(arm, emulator): ..}."""
    plan, plant, book, by, same = m["seeds"], m["seeds"]["plant"], {}, {}, 0
    streams, mine, drawn = {}, {}, {}
    cost, alarms, answers, apart, shares, targets = ({} for _ in range(6))

    def check(name: str, u: S.Unit) -> dict:
        r = own_record(out, name, m)
        if u.stream not in streams:
            streams[u.stream] = S.about(S.make(u, plant))
        bad = [k for k, v in dict(streams[u.stream], unit=list(u)).items() if r.get(k) != v]
        if bad:
            fail(f"{name} is not on its stream ({', '.join(bad)})")
        return r

    def put(u: S.Unit, law: str, e: str, theta, r: dict, run: Optional[tuple] = None) -> None:
        run, at = run or X.run_of(u), book.setdefault(u.arm, {}).setdefault(law, {}).setdefault(e, {})
        if run in at or len(theta) != len(r["truth"]):
            fail(f"{u.arm}, {law} under {e}, run {run}: twice, or not one estimate per batch")
        if run != X.ONE and "grid" not in law and drawn.setdefault((u.stream, law, e, tuple(theta)), run) != run:
            fail(f"{u.stream}, {law} under {e}: particle seeds {drawn[u.stream, law, e, tuple(theta)][-1]} and {run[-1]} gave the same estimates")
        goal = mine[u.stream]["targets"].get(A if e == AC else e, {})
        at[run] = X.score(theta, r["truth"], r["segments"], [goal[str(int(round(v)))] for v in r["truth"]] if r["segments"] else None)

    def both(u: S.Unit, law: str, e: str, got: dict, tail: str, r: dict) -> None:
        """A law of our particle filter, for Ac too if it is A's, and how far it is from the grid's."""
        for who in (e, *([AC] if e == A and not tail else [])):
            put(u, law + tail, who, got[law], r)
            apart.setdefault((u.arm, law + tail, who), {})[X.run_of(u)] = float(np.sqrt(np.mean(np.square(np.subtract(got[law], got[X.on_grid(law)])))))

    for u in units(plan):
        r = check(f"ours_{u.name}", u)
        fixed = {w: {e: got[w] for e, got in part.items()} for part, ws in ((r["free"], X.FREE_GRID), (r["laws"], (*X.GRID, "constant"))) for w in ws if part}
        one, new = dict(s2=r["s2"], targets=r["targets"], fixed=fixed), u.stream not in mine
        if mine.setdefault(u.stream, one) != one:
            fail(f"ours_{u.name}: another noise, target, grid or constant theta than an earlier run on {u.stream}")
        for e, what, s in r["seconds"]:
            cost.setdefault(("ours", u.arm, what, e[:1]), []).append(s)
        for e, got in [*r["laws"].items(), *r["free"].items()]:
            for w in (w for w in (*X.FREE, *X.OURS[:2]) if w in got):
                both(u, w, e, got, "", r)
        for e, got in r["free"].items():
            for w in ("weights", "weights grid"):
                shares.setdefault((u.arm, e, w), []).append(np.mean(got[w], 1).tolist())
        if new:
            for w, es in fixed.items():
                for e, who in ((e, who) for e in es for who in (e, *([AC] if e == A else []))):
                    put(u, w, who, es[e], r, X.ONE if u.arm in S.ONCE else None)
            for e, goal in r["targets"].items():
                targets.setdefault((u.arm, e), []).append(goal)
    for part in PARTS[1:-1]:
        for name in jobs(part, plan):
            _, method, u, emus = job_of(name, plan)
            r = check(name, u)
            if [(q["emulator"], q["cell"], q["method"]) for q in r["runs"]] != [(e, c, method) for e in emus for c in cells(part, method, plan["stage"])]:
                fail(f"{name}: not the runs of the design")
            same += r["same_as_s13"]
            for q in r["runs"]:
                law, (_, restart, noise, _) = f"{method} {q['cell']}", M.configuration(method, q["cell"])
                if noise == M.ADAPTIVE and q["noise"] != [math.sqrt(v) for v in mine[u.stream]["s2"][A if q["emulator"] == AC else q["emulator"]]]:
                    fail(f"{name}: the noise of {q['emulator']} is not that of our filter")
                put(u, law, q["emulator"], q["theta"], r)
                by.setdefault((u.arm, law, q["emulator"]), []).append(dict(q, level=[int(round(v)) for v in r["truth"]] if r["segments"] else None))
                cost.setdefault((method, u.arm, q["cell"], q["emulator"][:1] if q["emulator"] != AC else AC), []).append(q["seconds"])
                if restart == "detect":
                    alarms.setdefault((u.arm, law, q["emulator"]), []).append(len([t for t in M.alarms(q) if t > 0]))
                    answers.setdefault((u.arm, law, q["emulator"]), []).append(M.answers(q, r["segments"], r["truth"]))
            for q in r.get("replays", []):
                for w in X.OURS[:2]:
                    both(u, w, q["emulator"], q, f" @{method}", r)
                    put(u, X.on_grid(f"{w} @{method}"), q["emulator"], q[X.on_grid(w)], r)
    return book, by, dict(same=same, cost=cost, alarms=alarms, answers=answers, apart=apart, shares=shares, targets=targets,
                          true={u.arm: max(len(streams[u.stream]["segments"]) - 1, 0) for u in units(plan)})


def wanted(plan: dict) -> dict:
    """{arm: {law: {emulator: the runs it must have}}} of the design."""
    out, stage, ens, five = {}, plan["stage"], [A, AC, *plan["ensembles"]], [A, AC, *plan["all_cells"]]
    for arm in plan["arms"]:
        runs = {X.run_of(u) for u in units(plan) if u.arm == arm}
        one = {X.ONE} if arm in S.ONCE else runs
        out[arm] = {w: {e: runs if w in X.FREE else one for e in five} for w in (*X.FREE, *X.FREE_GRID)}
        if arm == S.DRIFT:
            out[arm].update({f"{method} {c}": {e: runs for e in five} for method in plan["methods"] for c in M.DRIFTING})
            continue
        if stage == 3:
            out[arm].update({w: {e: runs if w in X.OURS[:2] else one for e in ens} for w in (*X.OURS, *X.GRID)})
        for method in plan["methods"]:
            out[arm].update({f"{method} {c}": {e: runs for e in (ens if c in M.ENDPOINTS else five)} for c in (M.CELLS if stage == 3 else M.OWN)})
            out[arm].update({f"{method} {c}": {e: runs for e in ((A, AC) if stage == 1 else (A,))} for c in M.SETTINGS[method] if stage != 2})
            if stage == 3:
                out[arm].update({f"{w} @{method}": {e: runs for e in five} for w in X.REPLAYED})
    return out


def agree(first: dict, book: dict) -> int:
    """How many scores of this stage's runs under A and Ac stage 1's book holds too; stops unless they are the same."""
    n = 0
    for arm, laws in book.items():
        for law, emus in laws.items():
            for e in (e for e in (A, AC) if e in emus):
                for run, v in emus[e].items():
                    old = first[arm][law][e].get(run)
                    if old is None or any(v[k] != old[k] and not (math.isnan(v[k]) and math.isnan(old[k])) for k in v):
                        fail(f"{arm}, {law} under {e}, run {run}: stage 1 has other numbers for the same run")
                    n += len(v)
    return n


def times(cost: dict) -> list:
    """[method, stream, cell, emulator, runs, mean seconds]"""
    return [[*k, len(v), float(np.mean(v))] for k, v in sorted(cost.items())]


def clean(x):
    return {(k if isinstance(k, str) else " ".join(map(str, k))): clean(v) for k, v in x.items()} if isinstance(x, dict) else [clean(v) for v in x] if isinstance(x, (list, tuple)) else \
        None if isinstance(x, float) and not math.isfinite(x) else x


# ------------------------------------------------------------------------------------------------------------ the summary
def make(out, m: dict, one: Optional[dict] = None) -> dict:
    """The record of the summary, with the text ("markdown").  one: the manifest of stage 1, for a stage 2 that compares (module text)."""
    plan, by_ = m["seeds"], made_by()
    book, by, facts = gather(out, m)
    X.complete(book, wanted(plan))
    rec = dict(made_by=by_, stage=plan["stage"], same_as_s13=facts["same"], times=times(facts["cost"]), book=clean(book), apart=clean(facts["apart"]), alarms=clean(facts["alarms"]),
               answers=clean(facts["answers"]), targets=clean(facts["targets"]))
    if not plan["tables"]:
        rows = [[a, w, e, len(v), P.f(X.mean({r: q["rmse"] for r, q in v.items()}))] for a, ws in book.items() for w, es in ws.items() for e, v in es.items()]
        return dict(rec, markdown="\n".join([f"# {VERSION}, stage {plan['stage']}: a part of the design, no comparison", "",
                                             f"Values of A's runs compared with s13 one by one, all equal: {facts['same']:,}.", "",
                                             P.table(["stream", "law", "emulator", "runs", "RMSE"], rows), "", P.table(["method", "stream", "cell", "emulator", "runs", "mean seconds"],
                                                                                                                      [[*v[:-1], f"{v[-1]:.1f}"] for v in rec["times"]]), ""]))
    ens, five = plan["ensembles"], plan["all_cells"]
    r, verdict, early = X.results(book, facts["apart"], plan["arms"], ens, five), None, None
    if one:
        d = G.folder(out, 1)
        first, _, facts1 = gather(d, one)
        X.complete(first, wanted(one["seeds"]))
        early = dict(values=agree(first, book), results=X.results(first, facts1["apart"], one["seeds"]["arms"], [], []), key=one["key"],
                     same_code=read_json(d / "summary.json").get("made_by", {}).get("code") == by_["code"])
        verdict = X.overall({a: q["verdicts"][A] for a, q in early["results"].items() if a != S.DRIFT}, {a: q["verdicts"]["E"] for a, q in r.items() if a != S.DRIFT})
    more = X.beside(by, facts, plan["arms"])
    info = {"stage": plan["stage"], "responses": "the plant's" if plan["plant"] else "artificial, A's own curve + noise", "ensembles": ", ".join(ens) or "none",
            "v5.21's freeze record": f"sha256 {m['source']['freeze'][:12]}" if ens else "not used", "manifest": m["key"][:12], "commit of the launch": m["commit"][:12],
            "runs of the paper's methods": sum(map(len, by.values())), "made by": ", ".join(f"{f} {v[:12]}" for f, v in by_["code"].items()) + f"; commit {by_['commit'][:12]}"}
    if early:
        info["stage 1"] = f"manifest {early['key'][:12]}; scores of the same runs under A and Ac that are equal in both stages: {early['values']:,}" + \
            "; its own text was made by other code than this one: make it again" * (not early["same_code"])
    if plan["stage"] in G.RUN:
        text = P.stage_report(book, r, plan["stage"], five, more, facts["same"], info, m["development"], early and early["results"], verdict)
    else:
        text = P.report(book, r, ens, five, more, facts["same"], info, m["development"])
    return dict(rec, results=clean(r), verdict=clean(verdict), outside=clean(more["mass"]), cases=clean(more["cases"]), shares=clean(more["shares"]), text=hashlib.sha256(text.encode()).hexdigest(), markdown=text)
