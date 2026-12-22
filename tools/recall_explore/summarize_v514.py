"""Summary of v5.14, the unchanged v5.8 veto on a PlantSim-like synthetic (specification docs/notes/v514_spec.md, binding; generator
gen_v514.py).  Run from the repository root:

    python -m tools.recall_explore.summarize_v514 [--dir figs/recall/s14/v5.14] [--out FOLDER, default --dir]
    python -m tools.recall_explore.summarize_v514 --dir <runs> --dev        (a development set; never written to the study folder)

Exploratory, SYNTHETIC RESPONSES of our own emulator: nothing here validates the method on the physical system or changes v5.12.
Input: the folder's manifest.json and one JSON per seed.  Stops, naming the run, if one is missing, carries another manifest key, or:
its queries are not the design's; theta* is not the level; candidates are not 7 (first visit, control) or 14 (revisit); a rule fires
elsewhere than where a window is within eps; the numbers of a rule that does not fire are not flat's (errors, estimates, posteriors);
an error is not |estimate - theta*| or a saved mean not the estimate (2e-6 min); a coverage flag contradicts its interval; the
control's flat filter is not the main stream's.
Cells: flat; original = (eps, W) (0.45, 0.25); veto = v5.8's, composed by summarize_v58.compose from original and its evidence
(errors and saved posteriors); reference = (0.45, 0.02).  A setting = midpoint x gap x b; both orders pooled (each setting's queries
equally weighted); early = n <= 3; first = B, rev = A' of the main stream, control = A' without B.
Readings per setting (arm "none"), tolerance 1e-9:
  1  first-visit MAE ratio of the veto to flat <= 1.02;
  2  revisit gain of the veto over flat >= (2/3) of the reference's gain where that is positive, else >= 0;
  3  coverage of the 95 % interval (first visits and revisits together, early) of the original rule minus the veto's <= 0.02.
Reading 3 rarely binds: the intervals cover almost always, whatever the rule, so "all three hold" is in practice readings 1 and 2;
the summary counts the settings where 3 fails and where it alone decides, and gives the coverages (weak_reading3).
Mitigation, claimed separately: the veto's first ratio at least 0.01 below the original's.
Unit of uncertainty = the seed (paired: inputs, noise and filter randomness shared by every condition): 95 % t intervals of the
per-seed differences, 95 % percentile intervals (2000 resamples of the seeds) of ratios.  The readings use the point values.
  wrong borrowing   first visits where the original rule fires (every window is of the other level): admitted = the veto borrows,
                    avoided = the veto blocks; by error: blocked harmful / beneficial / tie (tie = |difference| < 1e-9).
  right borrowing   revisits where the original rule fires with a window of the right level within eps: lost = the veto blocks, by error
                    harmful / beneficial / tie of these lost ones only.  Other revisits blocked (the rule fired on the wrong level's
                    windows alone) are counted apart.
  weight on wrong   (revisits) mean of 1 - the selection's weight on the right level.
Arm "discrepancy" (+ 0.025 h(theta*)): the same numbers, diagnostic, no role."""
from __future__ import annotations

import argparse
import sys
from pathlib import Path
from types import SimpleNamespace
from typing import Dict

import numpy as np

from calib.recall import dim_borrow as B
from calib.recall import summarize_v58 as S8

from . import common as M
from . import core as C
from . import gen_v514 as G
from .common import f4, sg, table, ti, yn

VERSION = "v5.14 summary"
LIMITS = dict(first=1.02, gain=2.0 / 3.0, cov=0.02, mitigation=0.01)
CELLS = ("flat", "original", "veto", "reference")
SETTINGS = tuple((m, g, b) for m in G.MIDS for g in G.GAPS for b in G.SIZES)
PARTS = {"first": ("main", "first"), "rev": ("main", "rev"), "control": ("control", "rev")}
EARLY = 3
NOTE_1 = ("Expected in advance (consultation 25), for 22 against 23 min (midpoint 22.5, gap 1) at b = 4 only: twelve rows carry about 1.65 nats, "
          "below the 2.376 needed to accept the right level 90 % of the time and the wrong one at most 5 %, even with a known shared history. "
          "No rule can reach both rates at once there. The bound says nothing about the other settings, and by itself it does not mean that "
          "the MAE, gain or coverage readings must fail there.")
skey = lambda m, g, b: f"{m:g} min, gap {g:g}, b {b}"


# ------------------------------------------------------------------------------------------------------------ records
def expected() -> list:
    """The labels of a record's queries, in its order."""
    out = []
    for arm in G.ARMS:
        for m in G.MIDS:
            for g in G.GAPS:
                for b in G.SIZES:
                    for o in G.ORDERS:
                        out += [(arm, m, g, b, o, "main", "first", n) for n in range(1, G.HORIZON + 1)]
                        out += [(arm, m, g, b, o, s, "rev", n) for n in range(1, G.HORIZON + 1) for s in G.STREAMS]
    return out


_EXP = expected()


def check(rec: dict, key: tuple) -> list:
    """What is wrong with a record (module text)."""
    q, cal = rec["queries"], rec["calib"]
    lab = list(zip(*(q[k] for k in ("arm", "mid", "gap", "b", "order", "stream", "visit", "n"))))
    if lab != _EXP or any(len(q[c]) != len(lab) for c in G.COLS) or any(len(cal[r][k]) != len(lab) for r in cal for k in B.CALIB_KEYS):
        return ["queries not those of the design"]
    if rec.get("sid") != C.sid_of(G.STUDY, key[0]) or rec.get("synthetic_response") is not True:
        return ["stream number not its seed's, or not marked synthetic"]
    a, bad = M.arrays(q), []
    lev = np.array([G.levels(m, g, o)[v == "first"] for _, m, g, _, o, _, v, _ in lab])
    if not np.array_equal(a["theta"], lev):
        bad.append("theta* is not the level")
    fired, first, main = a["fired"].astype(bool), a["visit"] == "first", a["stream"] == "main"
    if (a["n_cand"] != np.where(~first & main, 14, 7)).any():
        bad.append("candidates are not seven entrances per closed segment")
    if (fired != (a["win"] > 0)).any() or a["same"][first].any() or np.isfinite(a["d2_same_min"].astype(float)[first]).any():
        bad.append("original does not fire exactly where a window is within eps, or a first visit has a right level")
    d = np.fmin(a["d2_same_min"].astype(float), a["d2_diff_min"].astype(float))
    if (fired != (d <= C.EPS ** 2)).any():
        bad.append("original's firing does not follow its distances")
    for r in ("original", "reference"):
        bad += M.rule_checks(r, a["flat_est"], a["flat_err"], a["theta"], a[f"{r}_est"], a[f"{r}_err"], fired, a["lam"])
    p = C.context().prob
    for r in cal:
        c = {k: np.array(v, float) for k, v in cal[r].items()}
        if not all(np.isfinite(v).all() for v in c.values()):
            bad.append(f"posteriors of {r}: missing values")
            continue
        if (np.abs(c["mean"] - (p.err_zero + p.err_scale * a[f"{r}_est"])) > M.ERR_TOL).any():
            bad.append(f"saved posterior means of {r} are not its estimates")
        inside = np.minimum(a["theta"] - c["q025"], c["q975"] - a["theta"])
        if (np.where(np.abs(inside) > 1e-6, inside > 0, c["cov"] > 0) != (c["cov"] > 0)).any():
            bad.append(f"coverage flags of {r} contradict its intervals")
        if r == "original" and any((c[k][~fired] != np.array(cal["flat"][k], float)[~fired]).any() for k in c):
            bad.append("original's posterior where it does not fire is not flat's")
    rev = np.flatnonzero(~first)
    if (a["flat_err"][rev[::2]] != a["flat_err"][rev[1::2]]).any():
        bad.append("the control's flat filter is not the main stream's")
    return bad


def flatten(X: Dict[tuple, dict]) -> SimpleNamespace:
    """All queries of all seeds with the veto composed; at[arm, setting, part] = row indices [orders, n, seeds]."""
    keys = sorted(X)
    col = lambda c: np.concatenate([np.array(X[k]["queries"][c]) for k in keys])
    num = lambda c: np.concatenate([np.array([M.NAN if v is None else v for v in X[k]["queries"][c]], float) for k in keys])
    cal = {r: {k: np.concatenate([np.array(X[s]["calib"][r][k], float) for s in keys]) for k in B.CALIB_KEYS} for r in ("flat", "original")}
    n, fired = col("n"), col("fired").astype(bool)
    z = M.compose(n, num("flat_err"), num("original_err"), fired, num("lam"), cal["flat"], cal["original"])
    R = SimpleNamespace(keys=keys, n=n, lam=num("lam"), H=z.H, borrow=z.borrow, same=num("same"), wtrue=num("wtrue"), at={},
                        err=dict(flat=z.err["flat"], original=z.err[M.REF], veto=z.err[M.VETO], reference=num("reference_err")),
                        cal=dict(flat=z.cal["flat"], original=z.cal[M.REF], veto=z.cal[M.VETO]), z=z)
    L, Q = len(_EXP), {}
    for j, x in enumerate(_EXP):
        Q.setdefault((x[0], x[1:4], x[5], x[6]), {})[x[4], x[7]] = j
    off = L * np.arange(len(keys))
    for (arm, s, st, v), d in Q.items():
        part = next(p for p, w in PARTS.items() if w == (st, v))
        R.at[arm, s, part] = np.array([[d[o, k] + off for k in range(1, G.HORIZON + 1)] for o in G.ORDERS])
    return R


# ------------------------------------------------------------------------------------------------------------ measures
def counts(R, i: np.ndarray) -> dict:
    """Of the queries i: v5.8's veto counts (summarize_v58.counts) and the right-level ones of the module text."""
    i = i.ravel()
    q = SimpleNamespace(n=R.n[i], H=R.H[i], borrow=R.borrow[i], lam={S8.LAM: R.lam[i]}, err={k: v[i] for k, v in R.z.err.items()})
    out = S8.counts([q], lambda x: np.ones(len(x.n), bool))
    r = R.H[i] & (R.same[i] > 0)
    z = S8.counts([q], lambda x: r)              # the right-level matches only: blocked = lost + avoided + tie by error
    return dict(out, right=int(r.sum()), right_lost=z["blocked"], right_lost_by_error=dict(harmful=z["avoided"], beneficial=z["lost"], tie=z["tie"]),
                other_blocked=out["blocked"] - z["blocked"])


def measure(R, arm: str, s: tuple, W: np.ndarray) -> dict:
    """The numbers of one setting (module text)."""
    I = {p: R.at[arm, s, p] for p in PARTS}
    early = {p: i[:, :EARLY] for p, i in I.items()}
    u = {p: {c: R.err[c][i].mean((0, 1)) for c in CELLS} for p, i in early.items()}        # per seed
    f, r = u["first"], u["rev"]
    cv = {c: {p: R.cal[c]["cov"][i].mean((0, 1)) for p, i in early.items()} for c in R.cal}
    both = {c: 0.5 * (v["first"] + v["rev"]) for c, v in cv.items()}
    wd = {c: {p: float((R.cal[c]["q975"] - R.cal[c]["q025"])[i].mean()) for p, i in early.items()} for c in R.cal}
    gain = {p: {c: u[p]["flat"] - u[p][c] for c in CELLS[1:]} for p in ("rev", "control")}
    lim = M.gain_limit(float(gain["rev"]["reference"].mean()), LIMITS["gain"])
    rt = {c: M.ratio(f[c], f["flat"]) for c in CELLS[1:]}
    out = dict(
        first=dict(mae={c: float(v.mean()) for c, v in f.items()}, ratio=rt,
                   ci={c: M.boot(lambda w, c=c: (w @ f[c]) / (w @ f["flat"]), W) for c in CELLS[1:]},
                   improvement=rt["original"] - rt["veto"],
                   improvement_ci=M.boot(lambda w: (w @ (f["original"] - f["veto"])) / (w @ f["flat"]), W),
                   veto_flat=M.tint(f["veto"] - f["flat"]), veto_original=M.tint(f["veto"] - f["original"])),
        rev=dict(mae={c: float(v.mean()) for c, v in r.items()}, gain={c: M.tint(v) for c, v in gain["rev"].items()}, limit=lim,
                 veto_original=M.tint(r["veto"] - r["original"]),
                 margin_ci=M.boot(lambda w: (w @ gain["rev"]["veto"]
                                             - LIMITS["gain"] * np.maximum(w @ gain["rev"]["reference"], 0.0)) / len(R.keys), W)),
        control=dict(mae={c: float(v.mean()) for c, v in u["control"].items()}, gain={c: M.tint(v) for c, v in gain["control"].items()},
                     main_minus_control={c: M.tint(r[c] - u["control"][c]) for c in CELLS[1:]}),
        cov=dict({c: dict(both=float(both[c].mean()), **{p: float(x.mean()) for p, x in v.items()}) for c, v in cv.items()},
                 loss=M.tint(both["original"] - both["veto"]), width=wd),
        firing={p: dict(original=[float(R.H[i[:, k]].mean()) for k in range(G.HORIZON)],
                        veto=[float(R.borrow[i[:, k]].mean()) for k in range(G.HORIZON)]) for p, i in I.items()},
        counts={p: counts(R, i) for p, i in early.items()},
        by_n={p: {c: [float(R.err[c][i[:, k]].mean()) for k in range(G.HORIZON)] for c in CELLS} for p, i in I.items()},
        wrong_weight={p: float(np.nanmean(1.0 - R.wtrue[i])) if R.H[i].any() else M.NAN for p, i in early.items()})
    out["conditions"] = conditions(skey(*s), rt["veto"], float(gain["rev"]["veto"].mean()), lim, out["cov"]["loss"]["mean"])
    out["holds"] = {c["reading"]: c["met"] for c in out["conditions"]}
    out["all"] = all(out["holds"].values())
    out["mitigation"] = M.cond("mitigation", skey(*s), "first ratio of the original rule minus the veto's", out["first"]["improvement"], ">=",
                               LIMITS["mitigation"])
    return out


def conditions(name: str, ratio: float, gain: float, limit: float, loss: float) -> list:
    """The three readings of a setting (limit = (2/3) max(0, the reference's gain))."""
    return [M.cond("1", name, "first-visit MAE ratio of the veto to flat", ratio, "<=", LIMITS["first"]),
            M.cond("2", name, "revisit gain of the veto against 2/3 of the positive gain of (0.45, 0.02)", gain, ">=", limit),
            M.cond("3", name, "coverage of the original rule minus the veto's", loss, "<=", LIMITS["cov"])]


def measures(R) -> dict:
    W = M.boot_weights(len(R.keys), G.TAG)
    return {arm: {skey(*s): measure(R, arm, s, W) for s in SETTINGS} for arm in G.ARMS}


def weak_reading3(Y: dict) -> dict:
    """How much reading 3 decides in an arm: the settings where it fails, where it alone fails (1 and 2 hold), where the coverage loss is
    0, and the early coverage (first visits and revisits together) over the settings, mean and range per cell."""
    h = [Y[skey(*s)]["holds"] for s in SETTINGS]
    cov = {c: [Y[skey(*s)]["cov"][c]["both"] for s in SETTINGS] for c in ("flat", "original", "veto")}
    return dict(settings=len(h), fails=sum(not x["3"] for x in h), decides=sum(x["1"] and x["2"] and not x["3"] for x in h),
                one_and_two=sum(x["1"] and x["2"] for x in h), no_loss=sum(abs(Y[skey(*s)]["cov"]["loss"]["mean"]) <= M.TOL for s in SETTINGS),
                coverage={c: dict(mean=float(np.mean(v)), low=float(min(v)), high=float(max(v))) for c, v in cov.items()})


def reading3_text(w: dict) -> str:
    """The sentence of weak_reading3."""
    c = "; ".join(f"{k} {v['mean']:.3f} ({v['low']:.3f}-{v['high']:.3f})" for k, v in w["coverage"].items())
    head = ("**Reading 3 rarely binds**, so \"all three hold\" is in practice readings 1 and 2: " if w["decides"] <= 0.1 * w["settings"] else
            "**Reading 3 decides more settings than expected**: ")
    return (f"{head}it fails in {w['fails']} of {w['settings']} settings and alone decides {w['decides']} (readings 1 and 2 hold in {w['one_and_two']}); "
            f"the coverage loss is exactly 0 in {w['no_loss']}. Early coverage of the 95 % interval, mean over the settings (range): {c}.")


def readings(X: dict) -> dict:
    """Maps gap x b per midpoint and the counts; the arm "none" only has a role."""
    out = {}
    for arm in G.ARMS:
        Y = X[arm]
        out[arm] = dict(
            holds={f"{m:g}": {f"{g:g}": {str(b): Y[skey(m, g, b)]["all"] for b in G.SIZES} for g in G.GAPS} for m in G.MIDS},
            failing={skey(*s): [r for r, v in Y[skey(*s)]["holds"].items() if not v] for s in SETTINGS if not Y[skey(*s)]["all"]},
            mitigation=[skey(*s) for s in SETTINGS if Y[skey(*s)]["mitigation"]["met"]],
            n_hold=sum(Y[skey(*s)]["all"] for s in SETTINGS), reading3=weak_reading3(Y))
    n = out["none"]
    return dict(out, role="arm none: the readings; arm discrepancy: diagnostic, no role",
                verdict=(f"exploratory, synthetic: all three readings hold in {n['n_hold']} of {len(SETTINGS)} settings (readings 1 and 2 "
                         f"in {n['reading3']['one_and_two']}: reading 3 alone decides {n['reading3']['decides']}); mitigation "
                         f"(first ratio at least {LIMITS['mitigation']:g} below the original rule's) in {len(n['mitigation'])}; "
                         "no validation on the physical system, no change to v5.12"))


# ------------------------------------------------------------------------------------------------------------ output
def tables(X: dict, V: dict, dev: str, seeds) -> str:
    md = ["# v5.14: when does the v5.8 veto work? A PlantSim-like synthetic (exploratory)", "", (f"**{dev}** " if dev else "")
          + f"{len(seeds)} seeds ({min(seeds)}-{max(seeds)}). Specification docs/notes/v514_spec.md; definitions "
          "tools/recall_explore/summarize_v514.py. SYNTHETIC RESPONSES: our emulator at the true theta plus N(0, 0.10^2) noise on real "
          "input combinations.", "", f"**{V['verdict']}.**", "", reading3_text(V["none"]["reading3"]), "", NOTE_1, "",
          "Streams A(12) B(12) A'(6), control A(12) A'(6); early n <= 3; both orders pooled; minutes. original = (0.45, 0.25), reference = "
          "(0.45, 0.02), veto = v5.8's.", ""]
    for arm in G.ARMS:
        Y, diag = X[arm], arm != "none"
        md += [f"# Arm {arm}" + (" (+ 0.025 h(theta*), DIAGNOSTIC, no role)" if diag else ""), "",
               "## Map: do all three readings hold? (else the failing ones; m = mitigation)"] + (["", reading3_text(V[arm]["reading3"])] if diag else [])
        rows = []
        for g in G.GAPS:
            for b in G.SIZES:
                c = [Y[skey(m, g, b)] for m in G.MIDS]
                rows.append([f"{g:g} min", str(b)] + [("yes" if x["all"] else "fails " + ", ".join(r for r, v in x["holds"].items() if not v))
                                                      + (" (m)" if x["mitigation"]["met"] else "") for x in c]
                            + [f"{sum(x['all'] for x in c)} of {len(c)}"])
        md += table(["gap", "b"] + [f"{m:g} min" for m in G.MIDS] + ["holds"], rows)
        md += ["## Readings by setting", "", "[95 % interval over the seeds: resampled for ratios, t for differences]"]
        md += table(["setting", "1: first ratio veto", "met", "2: revisit gain veto", "limit", "met", "3: coverage loss", "met",
                     "first ratio original", "improvement", "mitigation", "first ratio reference"],
                    [[k, f"{f4(z['first']['ratio']['veto'])} [{f4(z['first']['ci']['veto'][0])}, {f4(z['first']['ci']['veto'][1])}]",
                      yn(z["holds"]["1"]), ti(z["rev"]["gain"]["veto"]), f4(z["rev"]["limit"]), yn(z["holds"]["2"]), ti(z["cov"]["loss"]),
                      yn(z["holds"]["3"]), f4(z["first"]["ratio"]["original"]),
                      f"{sg(z['first']['improvement'])} [{sg(z['first']['improvement_ci'][0])}, {sg(z['first']['improvement_ci'][1])}]",
                      yn(z["mitigation"]["met"]), f4(z["first"]["ratio"]["reference"])] for k, z in Y.items()])
        md += ["## Paired differences, early (minutes)"]
        md += table(["setting", "first: veto - flat", "first: veto - original", "rev: gain original", "rev: gain reference",
                     "rev: veto - original", "control: gain veto", "rev MAE main - control, veto"],
                    [[k, ti(z["first"]["veto_flat"]), ti(z["first"]["veto_original"]), ti(z["rev"]["gain"]["original"]),
                      ti(z["rev"]["gain"]["reference"]), ti(z["rev"]["veto_original"]), ti(z["control"]["gain"]["veto"]),
                      ti(z["control"]["main_minus_control"]["veto"])] for k, z in Y.items()])
        md += ["## Borrowing, early queries", "",
               "Wrong borrowing at first visits: original fires = admitted by the veto + avoided; blocked = harmful / beneficial / tie by "
               "error. Right borrowing at revisits: original fires with a right-level window; lost = blocked by the veto, "
               "with harmful / beneficial / tie of these lost ones only; other revisits blocked = original fired on the wrong level's windows "
               "alone. Weight on the wrong level: mean over the revisits' selections."]
        md += table(["setting", "first: queries", "original fires", "admitted", "avoided", "blocked harmful / beneficial / tie",
                     "rev: right borrowing", "right lost", "right lost: harmful / beneficial / tie", "other revisits blocked", "wrong weight at revisits",
                     "control: right lost"],
                    [[k, str(a["eligible"]), str(a["H"]), str(a["borrow"]), str(a["blocked"]), f"{a['avoided']} / {a['lost']} / {a['tie']}",
                      str(r["right"]), str(r["right_lost"]), " / ".join(str(v) for v in r["right_lost_by_error"].values()), str(r["other_blocked"]),
                      f4(z["wrong_weight"]["rev"]),
                      f"{c['right_lost']} of {c['right']}"]
                     for k, z in Y.items() for a, r, c in ((z["counts"]["first"], z["counts"]["rev"], z["counts"]["control"]),)])
        md += ["## Coverage of the 95 % interval, early: first / rev / both; width (minutes) first / rev"]
        md += table(["setting"] + [f"{c}: coverage" for c in ("flat", "original", "veto")] + [f"{c}: width" for c in ("flat", "original", "veto")],
                    [[k] + [" / ".join(f4(z["cov"][c][p]) for p in ("first", "rev", "both")) for c in ("flat", "original", "veto")]
                     + [" / ".join(f4(z["cov"]["width"][c][p]) for p in ("first", "rev")) for c in ("flat", "original", "veto")]
                     for k, z in Y.items()])
        md += ["## Error and firing by n (n = 1 2 3 4 5 6; minutes, shares)"]
        s = lambda v: " ".join(f"{x:.3f}" for x in v)
        md += table(["setting", "visit"] + [f"{c}" for c in CELLS] + ["fires: original", "fires: veto"],
                    [[k, p] + [s(z["by_n"][p][c]) for c in CELLS] + [s(z["firing"][p][c]) for c in ("original", "veto")]
                     for k, z in Y.items() for p in PARTS])
    return "\n".join(md).rstrip() + "\n"


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--dir", default=G.DIR, help="folder of the runs and their manifest")
    ap.add_argument("--out", default=None, help="output folder (default --dir)")
    ap.add_argument("--dev", action="store_true", help="a development set (marked as such)")
    a = ap.parse_args(argv)
    if a.dev and M.in_folder(a.out or a.dir, G.DIR):
        C.fail(f"a development summary may not write to the study folder {G.DIR} or inside it. Nothing written.")
    C.precheck()
    m, X = M.load(a.dir, G.STUDY, G, not a.dev, check)
    seeds = [k[0] for k in sorted(X)]
    Y = measures(flatten(X))
    V = readings(Y)
    dev = M.dev_note(m, seeds)
    M.write(Path(a.out or a.dir), tables(Y, V, dev, seeds),
            dict(version=VERSION, development=dev or None, manifest=m["key"], commit=m["commit"], seeds=seeds, limits=LIMITS, tol=M.TOL,
                 lam_cut=S8.LAM_CUT, synthetic_response=True, readings=V, measures=Y))
    return 0


if __name__ == "__main__":
    sys.exit(main())
