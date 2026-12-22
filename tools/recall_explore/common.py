"""What the two summaries share: loading a folder against its manifest, the veto composition (calib/recall/summarize_v58.compose, not
copied), intervals over paired units (redraws in v5.13, seeds in v5.14), conditions with v5.8's tolerance, output files."""
from __future__ import annotations

import json
import math
import os
from pathlib import Path
from types import SimpleNamespace
from typing import Callable, Dict, Sequence

import numpy as np

from calib.recall import dim_screen as D
from calib.recall import summarize_v56 as S6
from calib.recall import summarize_v58 as S8
from calib.recall.summarize_v52 import _tq, f4, table, untie                       # noqa: F401 (used by the summaries)

from . import core as C

VETO, REF = S8.VETO, S8.REF                      # "veto", "(0.45, 0.25)": the cell names of summarize_v58.compose
ERR_TOL = S8.ERR_TOL                             # minutes
TOL = S8.TOL                                     # 1e-9
N_BOOT = 2000
NAN = float("nan")
cond = S6.cond                                   # one condition with the tolerance TOL; nan fails


def in_folder(folder, study_dir: str) -> bool:
    """folder is the study folder or inside it: real paths without case, and by identity where the study folder exists (the
    rule of summarize_v511.in_study)."""
    study = C.ROOT / study_dir
    f, s = os.path.realpath(folder), os.path.realpath(study)
    if (f.lower() + os.sep).startswith(s.lower().rstrip(os.sep) + os.sep):
        return True
    return study.is_dir() and any(q.exists() and os.path.samefile(q, study) for q in (Path(f), *Path(f).parents))


def load(folder, study: str, gen, is_study: bool, check: Callable[[dict, tuple], list]) -> tuple:
    """(manifest, {run key: record}) of a folder: the manifest is this study's and of the asked kind, its runs are all there, and
    every record carries the manifest's key and passes check(record, run key).  Stops, naming the run."""
    m = C.read_manifest(folder)
    if m.get("study") != study or m.get("development") is not (not is_study):
        C.fail(f"{folder}/manifest.json: a {'development' if m.get('development') else 'study'} manifest of {m.get('study')}; "
               f"asked: the {'study' if is_study else 'development'} set of {study}")
    if m.get("design") != json.loads(json.dumps(gen.design())):
        C.fail(f"{folder}/manifest.json: the design is not this code's")
    if is_study and m["runs"] != sorted(gen.runs().values()):
        C.fail(f"{folder}/manifest.json does not list the study's runs")
    miss = [n for n in m["runs"] if not (Path(folder) / f"{n}.json").is_file()]
    if miss:
        C.fail(f"{len(miss)} of {len(m['runs'])} runs missing in {folder}: {' '.join(miss[:12])}" + " ..." * (len(miss) > 12))
    out = {}
    for n in m["runs"]:
        try:
            rec = json.loads((Path(folder) / f"{n}.json").read_text(encoding="utf-8"))
        except ValueError as e:
            C.fail(f"{n}.json is not readable JSON: {e}")
        key = (rec.get("seed"),) + ((rec.get("redraw"),) if study == "v513" else ())
        bad = [] if None not in key and gen.runs(key[:1], *([key[1] + 1] if len(key) > 1 else [])).get(key) == n else ["seed or redraw"]
        bad += [k for k, v in (("study", study), ("version", gen.VERSION), ("manifest", m["key"]), ("development", not is_study),
                               ("M", C.M_PART)) if rec.get(k) != v]
        bad = [f"{b} not of this run" for b in bad] or check(rec, key)
        if bad:
            C.fail(f"{n}.json is not that run: " + "; ".join(bad))
        out[key] = rec
    return m, out


def compose(n, err_flat, err, fired, lam, cal_flat=None, cal=None) -> SimpleNamespace:
    """v5.8's veto on one retrieval rule (summarize_v58.compose): q.borrow (the veto borrows), q.H (the rule fires), q.err[VETO],
    q.cal[VETO].  Every query of the studies has n <= 6: no frozen choice, so every query is its own segment here."""
    n = np.asarray(n, int)
    if n.size and n.max() > S8.HORIZON:
        C.fail("a query after n = 6")
    q = SimpleNamespace(n=n, seg=range(len(n)), err={"flat": np.asarray(err_flat, float), REF: np.asarray(err, float)},
                        fired={REF: np.asarray(fired, bool)}, lam={S8.LAM: np.asarray(lam, float)},
                        cal={} if cal is None else {"flat": cal_flat, REF: cal})
    S8.compose(q)
    return q


# ------------------------------------------------------------------------------------------------------------ records
def rule_checks(name: str, flat_est, flat_err, theta, est, err, fired, lam) -> list:
    """A rule's columns: finite; lam in [0, 1]; where it does not fire flat's numbers and lam 0; errors |estimate - theta*| in minutes
    (standardised estimate mapped by the emulator's transform) within ERR_TOL."""
    c, bad = C.context().prob, []
    flat_est, flat_err, theta, est, err, lam = (np.asarray(v, float) for v in (flat_est, flat_err, theta, est, err, lam))
    fired = np.asarray(fired, bool)
    if not all(np.isfinite(v).all() for v in (flat_est, flat_err, est, err, lam)):
        return [f"{name}: missing or non-finite values"]
    if (est[~fired] != flat_est[~fired]).any() or (err[~fired] != flat_err[~fired]).any() or lam[~fired].any():
        bad.append(f"{name}: does not fire and is not flat")
    if ((lam < 0) | (lam > 1)).any():
        bad.append(f"{name}: lam outside [0, 1]")
    if not all(np.all(np.abs(np.abs(c.err_zero + c.err_scale * a - theta) - b) <= ERR_TOL) for a, b in ((est, err), (flat_est, flat_err))):
        bad.append(f"{name}: errors are not |estimate - theta*|")
    return bad


def arrays(cols: dict) -> Dict[str, np.ndarray]:
    """Columns as arrays (None -> nan in numeric columns)."""
    out = {}
    for k, v in cols.items():
        a = np.array([NAN if x is None else x for x in v]) if any(x is None for x in v) else np.array(v)
        out[k] = a
    return out


# ------------------------------------------------------------------------------------------------------------ intervals
def tint(x) -> dict:
    """Mean over the paired units with the 95 % t interval (nan without two finite units); lo_share = units below 0."""
    x = np.asarray(x, float)
    x = x[np.isfinite(x)]
    m = float(x.mean()) if x.size else NAN
    h = _tq(x.size - 1) * float(x.std(ddof=1)) / math.sqrt(x.size) if x.size > 1 else NAN
    return dict(mean=m, lo=m - h, hi=m + h, n=int(x.size), below=int((x < -TOL).sum()), above=int((x > TOL).sum()))


def boot_weights(units: int, seed: int) -> np.ndarray:
    """[N_BOOT, units] resampling counts of the units (fixed generator: every quantity of a study uses the same resamples)."""
    return np.random.default_rng([seed, 999]).multinomial(units, np.full(units, 1.0 / units), size=N_BOOT).astype(float)


def boot(f: Callable[[np.ndarray], np.ndarray], W: np.ndarray) -> list:
    """The 95 % percentile interval of f(W) [N_BOOT] (f: weights -> statistic; nan resamples left out)."""
    v = np.asarray(f(W), float)
    v = v[np.isfinite(v)]
    return [float(q) for q in np.quantile(v, (0.025, 0.975))] if v.size else [NAN, NAN]


def gain_limit(ref: float, share: float) -> float:
    """share x the reference gain where that is positive, else 0; nan (so not met) without a reference gain."""
    return share * max(0.0, ref) if math.isfinite(ref) else NAN


def ratio(a, b) -> float:
    a, b = float(np.mean(a)), float(np.mean(b))
    return a / b if b else NAN


# ------------------------------------------------------------------------------------------------------------ output
def sg(v) -> str:
    return S6.sg(v)


def ti(x: dict) -> str:
    """mean [lo, hi] with signs."""
    return f"{sg(x['mean'])} [{sg(x['lo'])}, {sg(x['hi'])}]"


def yn(b) -> str:
    return "yes" if b else "no"


def write(out, md: str, summary: dict) -> None:
    out = Path(out)
    D.write_json_atomic(str(out / "summary.json"), summary)
    tmp = out / f"tables.md.tmp{os.getpid()}"
    tmp.write_text(md, encoding="utf-8")
    os.replace(tmp, out / "tables.md")
    print(md + f"\nwrote {out / 'tables.md'}, {out / 'summary.json'}")


def dev_note(m: dict, seeds: Sequence[int]) -> str:
    return (f"DEVELOPMENT SET (seeds {' '.join(map(str, seeds))}): not the study's runs." if m["development"] else "")
