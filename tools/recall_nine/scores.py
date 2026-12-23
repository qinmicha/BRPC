"""From the filters' records to the readings of v5.21 and of v5.12's companion (docs/notes/v521_spec.md, docs/notes/v521_companion_spec.md, both binding):
functions of arrays, no files.

IMPORTED from v5.20 (tools/recall_refit/scores.py) as they are: the laws (flat, veto; B put together level by level), the scores of a run, the table
{(emulator, part, law, score): [stream seeds, splits]}, the average over the splits of a stream seed and then over the stream seeds, the limits, "at least 16 of
the 20" (the smallest whole number that is at least 80 %: 16 of 19 with one left out) and the verdict.  WRITTEN AGAIN here, because v5.20 has its arm C in keys and
texts: value, better, conditions, readings and spread.  They are v5.20's word for word with E for C and "ensembles" for "networks"; the companion has no mode 0.

E is a list of ensembles, "E 52100", ..: each is one emulator, whose runs are scored; averages over ensembles are averages of SCORES, never of predictions.  Order:
splits, stream seeds (in the companion: panels), ensembles, equal weights; ratios, differences and gains last.

A VERDICT NEEDS EXACTLY THE CONDITIONS OF THE SPECIFICATION: required writes them out, setting and text, from the specification's words and not from conditions;
defects compares the two lists entry by entry and looks for values or limits that are no numbers.  Whether mode 0 is asked for, and of how many ensembles, is told by the
study (runner.report_record), not by the results.

E AGAINST F AND E AGAINST B (against; no part in the verdict).  This rule was written before any number of either comparison was seen.
    compared     the RMSE of theta over all batches, averaged over the splits, the stream seeds and then the stream-rule combinations in which both are defined:
                 for F the eight; for B in v5.21 the six of R4, R20 and P4, in the companion the eight.  One number per ensemble.  Pairs: E's and F's ensemble
                 of the same five training seeds; B is one emulator, the partner of every ensemble
    better       E is better if its mean over the ensembles is at most 0.95 times the other's (the yardstick of reading 1) AND at least 16 of the 20 ensembles (80 %)
                 have a lower number than their partner; worse if this holds with the two exchanged; otherwise the two are not separated
    worded       with the fixed sentence of the case (WORDS).  Beside it always: in how many combinations the ratio is at most 0.95 by itself, and the largest
                 one, because the rule speaks of the average and not of every stream; for F also the ratio in mode 0"""
from __future__ import annotations

import math
from typing import Dict, List, Sequence, Union

import numpy as np

from tools.recall_explore import common as M
from tools.recall_refit import scores as SC
from tools.recall_refit import streams as S
from tools.recall_refit.filters import STATS

Arm = Union[str, Sequence[str]]                          # an emulator's name, or the names of the ensembles that are averaged
CELLS = tuple((p, law) for p in S.STREAMS for law in SC.LAWS)          # the eight stream-rule combinations
LOW = "below 5 min"
WORDS = {
    ("F", "better"): "the nine features do better than the six inputs with the same training seeds, validation rows and batches, so E's gain is more than what "
                     "averaging five networks gives",
    ("F", "worse"): "the six inputs do better than the nine features with the same training seeds, validation rows and batches",
    ("F", "not separated"): "this rule does not separate the features from the averaging of five networks, which does not show that six inputs do as well",
    ("B", "better"): "E does better than the file with v5.7's correction, although the correction has seen labelled rows of the plant and E has not",
    ("B", "worse"): "the file with v5.7's correction does better than E; the correction has seen labelled rows of the plant, E has not",
    ("B", "not separated"): "this rule does not separate E from the file with v5.7's correction, which does not show that they do equally well"}


# ------------------------------------------------------------------------------------------------------------ aggregation
def value(T: dict, arm: Arm, part: str, law: str, what: str) -> float:
    """An emulator's average, or the mean of the ensembles' averages; nan where the emulator is not defined."""
    return SC.value(T, arm, part, law, what) if isinstance(arm, str) else float(np.mean([SC.value(T, a, part, law, what) for a in arm]))


def over(T: dict, arm: Arm, cells: Sequence[tuple] = CELLS) -> float:
    """RMSE averaged over stream-rule combinations."""
    return float(np.mean([value(T, arm, *c, "rmse") for c in cells]))


def gain(T: dict, arm: Arm, part: str) -> float:
    """Early revisit gain: flat minus veto MAE."""
    return value(T, arm, part, "flat", "rev") - value(T, arm, part, "veto", "rev")


def better(T: dict, E: Sequence[str]) -> Dict[str, dict]:
    """Per ensemble: is its RMSE lower than A's averaged over the eight combinations, and in how many of the eight separately."""
    a, mean = {c: value(T, "A", *c, "rmse") for c in CELLS}, over(T, "A")
    return {e: dict(average=over(T, e) < mean, separately=sum(value(T, e, *c, "rmse") < v for c, v in a.items())) for e in E}


def share(k: int, n: int) -> float:
    """One-sided 95 % lower bound (Clopper-Pearson) for the share of training draws, when k of n ensembles are better."""
    from scipy.stats import beta
    return float(beta.ppf(0.05, k, n - k + 1)) if k else 0.0


# ------------------------------------------------------------------------------------------------------------ readings
def conditions(T: dict, E: Sequence[str], mode0: bool) -> List[dict]:
    """Every condition of the four readings for these ensembles against A, in order; mode0: v5.21's, which the companion does not have."""
    out, L, E = [], SC.LIMITS, list(E)
    add = lambda r, setting, what, v, op, limit: out.append(M.cond(r, setting, what, v, op, limit))
    pair = lambda part, law, what: (value(T, E, part, law, what), value(T, "A", part, law, what))
    for part, law in CELLS:
        e, a = pair(part, law, "rmse")
        add("1", f"{part} {law}", "RMSE, E / A", e / a, "<=", L["rmse"])
        for v in SC.LOW:
            e, a = pair(part, law, f"rmse {v}")
            add("1", f"{part} {law}", f"RMSE at {v} min, E - A", e - a, "<=", L["low"])
    if mode0:
        e, a = pair(S.MODE0, "flat", "rmse")
        add("1", "mode 0", "RMSE, E / A", e / a, "<=", L["mode0"])
    add("1", "all eight", f"ensembles (of {len(E)}) with a lower RMSE than A, averaged over the eight", sum(v["average"] for v in better(T, E).values()),
        ">=", SC.needed(len(E)))
    for part, law in CELLS:
        e, a = pair(part, law, "coverage")
        add("2", f"{part} {law}", "coverage at 5-25 min, E", e, ">=", L["coverage"])
        add("2", f"{part} {law}", "coverage at 5-25 min, A - E", a - e, "<=", L["lost"])
        for v in SC.LEVELS_IN:
            e, a = pair(part, law, f"coverage {v}")
            add("2", f"{part} {law}", f"coverage at {v} min, A - E", a - e, "<=", L["lost_level"])
        e, a = pair(part, law, "score")
        add("2", f"{part} {law}", "interval score at 5-25 min, E - A", e - a, "<=", L["score"])
    for part in S.STREAMS:
        add("3", part, "early first-visit MAE of E, veto / flat", value(T, E, part, "veto", "first") / value(T, E, part, "flat", "first"), "<=", L["first"])
    for part in SC.REPLAY:
        add("4", part, "early revisit gain of E, flat - veto MAE", gain(T, E, part), ">=", M.gain_limit(gain(T, "A", part), L["gain"]))
    return out


def required(ensembles: int, mode0: bool) -> List[tuple]:
    """(reading, setting, text, <= or >=) of every condition the specification asks for: 96 in v5.21, 95 in the companion (module text)."""
    out = [("1", "all eight", f"ensembles (of {ensembles}) with a lower RMSE than A, averaged over the eight", ">=")]
    out += [("1", "mode 0", "RMSE, E / A", "<=")] * bool(mode0)
    for setting in ("R4 flat", "R4 veto", "R20 flat", "R20 veto", "P4 flat", "P4 veto", "P20 flat", "P20 veto"):
        out += [("1", setting, "RMSE, E / A", "<="), ("1", setting, "RMSE at 5 min, E - A", "<="), ("1", setting, "RMSE at 10 min, E - A", "<="),
                ("2", setting, "coverage at 5-25 min, E", ">="), ("2", setting, "coverage at 5-25 min, A - E", "<="),
                ("2", setting, "coverage at 5 min, A - E", "<="), ("2", setting, "coverage at 10 min, A - E", "<="), ("2", setting, "coverage at 15 min, A - E", "<="),
                ("2", setting, "coverage at 20 min, A - E", "<="), ("2", setting, "coverage at 25 min, A - E", "<="),
                ("2", setting, "interval score at 5-25 min, E - A", "<=")]
    out += [("3", setting, "early first-visit MAE of E, veto / flat", "<=") for setting in ("R4", "R20", "P4", "P20")]
    return out + [("4", setting, "early revisit gain of E, flat - veto MAE", ">=") for setting in ("R4", "R20")]


def defects(rows: Sequence[dict], ensembles: int, mode0: bool) -> List[str]:
    """Why these conditions cannot give a verdict: a required one that is not there, one that is not required, one more than once, a value or limit that is no number."""
    want, got = required(ensembles, mode0), [(c["reading"], c["setting"], c["what"], c["op"]) for c in rows]
    show = lambda k: f"{k[1]}, {k[2]} (reading {k[0]}, {k[3]})"
    return [f"missing: {show(k)}" for k in want if k not in got] + [f"not in the specification: {show(k)}" for k in dict.fromkeys(got) if k not in want] + \
        [f"{got.count(k)} times: {show(k)}" for k in dict.fromkeys(got) if got.count(k) > 1] + \
        [f"no number: {c['setting']}, {c['what']}" for c in rows if not (math.isfinite(c["value"]) and math.isfinite(c["limit"]))]


def readings(T: dict, E: Sequence[str], mode0: bool) -> dict:
    rows = conditions(T, E, mode0)
    return dict(SC.verdict(rows), conditions=rows)


def spread(T: dict, E: Sequence[str], mode0: bool) -> dict:
    """The readings of every ensemble alone; per condition their mean, sd (n - 1), smallest and largest value, and how many meet it; the verdict with every
    ensemble left out."""
    alone = {e: readings(T, [e], mode0) for e in E}
    v = np.array([[c["value"] for c in r["conditions"]] for r in alone.values()])
    sd = v.std(0, ddof=1) if len(v) > 1 else np.full(v.shape[1], np.nan)
    each = [dict(mean=float(v[:, i].mean()), sd=float(sd[i]), low=float(v[:, i].min()), high=float(v[:, i].max()),
                 met=sum(r["conditions"][i]["met"] for r in alone.values())) for i in range(v.shape[1])]
    return dict(alone=alone, each=each, left_out={e: readings(T, [x for x in E if x != e], mode0) for e in E} if len(E) > 1 else {})


# ------------------------------------------------------------------------------------------------------------ without a role
def partner(e: str, other: str) -> str:
    """What the ensemble e is compared with: F's ensemble of the same training seeds, or B."""
    return f"F {e.split()[1]}" if other == "F" else other


def against(T: dict, E: Sequence[str], other: str) -> dict:
    """E against F or against B by the rule of the module text."""
    cells = [c for c in CELLS if (partner(E[0], other), *c, "rmse") in T]
    pairs, L = [(e, partner(e, other)) for e in E], SC.LIMITS["rmse"] + SC.TOL
    mine, theirs = np.array([[over(T, a, cells) for a in p] for p in pairs]).T
    lower, higher, asked, d = int((mine < theirs).sum()), int((mine > theirs).sum()), SC.needed(len(E)), mine - theirs
    ratio, rest = float(mine.mean() / theirs.mean()), [b for _, b in pairs]
    if not math.isfinite(ratio):
        raise SystemExit(f"recall_nine: E against {other}: a RMSE is no number, so no conclusion")
    case = "better" if ratio <= L and lower >= asked else "worse" if 1.0 / ratio <= L and higher >= asked else "not separated"
    each = {}
    for c in cells:
        diff = lambda what: value(T, E, *c, what) - value(T, rest, *c, what)
        each[" ".join(c)] = dict(E=value(T, E, *c, "rmse"), other=value(T, rest, *c, "rmse"), ratio=value(T, E, *c, "rmse") / value(T, rest, *c, "rmse"),
                                 lower=sum(value(T, a, *c, "rmse") < value(T, b, *c, "rmse") for a, b in pairs), coverage=diff("coverage"), score=diff("score"))
    return dict(other=other, case=case, words=WORDS[other, case], ratio=ratio, lower=lower, higher=higher, asked=asked, ensembles=len(E), cells=each,
                separately=sum(c["ratio"] <= L for c in each.values()), largest=max(each, key=lambda k: each[k]["ratio"]),
                difference=dict(mean=float(d.mean()), sd=float(d.std(ddof=1)) if len(d) > 1 else math.nan, low=float(d.min()), high=float(d.max())),
                pairs={e: dict(E=float(a), other=float(b)) for e, a, b in zip(E, mine, theirs)},
                mode0=value(T, E, S.MODE0, "flat", "rmse") / value(T, rest, S.MODE0, "flat", "rmse") if other == "F" else math.nan)


def mode0_parts(run: tuple, arms: Dict[str, Arm]) -> Dict[str, dict]:
    """Mode 0 by theta, the batches below 5 min apart: {region: {batches, arms: {letter: {rmse, bias, coverage, width, pit, low, high}}}} from (names, arrays) of its
    run.  Scores of an arm = means over its ensembles; low, high = the smallest and the largest RMSE among them.  B is not defined there."""
    names, a = run
    arms = {k: [v] if isinstance(v, str) else v for k, v in arms.items() if k != "B"}
    laws, low, out = SC.laws(names, a), a["theta"] < SC.INSIDE[0] - SC.TOL, {}
    for region, on in (("all batches", np.ones(len(low), bool)), (LOW, low), ("from 5 min on", ~low)):
        one = {}
        for arm, members in arms.items():
            rows = []
            for name in members:
                est, lo, hi, pit = (laws[name][0][on, STATS.index(k)] for k in ("mean", "lo", "hi", "pit"))
                th = a["theta"][on]
                rows.append((math.sqrt(np.mean((est - th) ** 2)), np.mean(est - th), np.mean((lo - SC.TOL <= th) & (th <= hi + SC.TOL)), np.mean(hi - lo),
                             np.mean(pit)) if on.any() else (math.nan,) * 5)
            m = np.mean(rows, axis=0)
            one[arm] = dict(rmse=float(m[0]), bias=float(m[1]), coverage=float(m[2]), width=float(m[3]), pit=float(m[4]), low=float(min(r[0] for r in rows)),
                            high=float(max(r[0] for r in rows)))
        out[region] = dict(batches=int(on.sum()), arms=one)
    return out


def one_panel(T: dict, i: int) -> dict:
    """The table of one stream seed (in the companion: one panel) alone."""
    return {k: v[i:i + 1] for k, v in T.items()}


def arms_of(E: Sequence[str], others: Sequence[str]) -> Dict[str, Arm]:
    """{letter: the emulator or the ensembles whose scores are averaged}: A, B, E and, where E is compared with it, F."""
    return {"A": "A", "B": "B", "E": list(E), **({"F": [partner(e, "F") for e in E]} if "F" in others else {})}


def tables(runs: Dict[tuple, tuple]) -> Dict[str, dict]:
    """The tables of all batches and of those not at 30 min.  runs {(part, stream seed, split): (names, arrays)}."""
    return dict(all=SC.table(runs), no30=SC.table(runs, without=(30,)))


def grid(T: dict, arms: Dict[str, Arm], parts: Sequence[str]) -> dict:
    """{letter: {part: {law: {score: average}}}}"""
    whats = sorted({k[3] for k in T})
    return {a: {p: {law: {w: value(T, who, p, law, w) for w in whats} for law in SC.LAWS} for p in parts} for a, who in arms.items()}


def results(T: Dict[str, dict], E: Sequence[str], others: Sequence[str], mode0: bool, panels: Sequence[int] = ()) -> dict:
    """Every number of a report but mode 0's by theta (mode0_parts).  T: tables; E: its ensembles; others: what E is compared with beside A; panels: the
    stream seeds, ascending, if each is to be reported alone; lower: is E's RMSE there, averaged over the eight combinations and the ensembles, lower than A's."""
    E, arms, parts = list(E), arms_of(E, others), [*S.STREAMS, *[S.MODE0] * bool(mode0)]
    out = dict(ensembles=E, arms=list(arms), parts=parts, values={scope: grid(t, arms, parts) for scope, t in T.items()})
    for tail, t in (("", T["all"]), ("_no30", T["no30"])):
        out.update({f"main{tail}": readings(t, E, mode0), f"spread{tail}": spread(t, E, mode0), f"better{tail}": better(t, E),
                    f"against{tail}": {o: against(t, E, o) for o in others}})
    if panels:
        alone = {s: one_panel(T["all"], i) for i, s in enumerate(sorted(panels))}
        out["panels"] = {s: dict(readings(t, E, mode0), better=better(t, E), lower=over(t, E) < over(t, "A"), values=grid(t, arms, parts)) for s, t in alone.items()}
    return out
