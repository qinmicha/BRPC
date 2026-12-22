"""Shared core of the exploratory studies v5.13 (docs/notes/v513_spec.md) and v5.14 (docs/notes/v514_spec.md): custom histories for
the PlantSim screen of calib/recall/dim_screen.py.  Nothing of the method is written here: the mean curves (dim_screen.MeanCurves),
min SSE, the likelihood scale, the particle filter and smoother (dim_screen.ThetaPF: add_batch, close_segment), the selection
(dim_screen.rule), the prior, the query filter with its predictive values (dim_borrow.Borrow.run) and the evidence
(dim_borrow.lam_after) are the screen's functions, called with the screen's arguments and generators.  The veto itself is composed in
the summaries by calib/recall/summarize_v58.compose.

Why a wrapper: dim_screen.screen_stream takes every entrance of every closed segment as a candidate and one eps per run.  The studies
need (a) a query against ONE closed segment, (b) only some of its entrances (K = 1 against 7 on the identical smoothed history),
(c) an eps that depends on n, with the evidence of each selection, (d) the same query generators in streams of different shape.
Bank does that and nothing else.  Its only own arithmetic is the line of screen_stream that averages the squared curve differences
(dist2).  test_recall_explore proves the equivalence: on rebuilt v5.8 R4 and R20 runs Bank gives the saved distances, estimates,
evidence and intervals of figs/recall/s08/v5.8 bit for bit, and screen_stream's own record on streams of the two studies.

A Bank = one stream position by position.  Batches sit at fixed positions 0..T-1 (None = no batch there); the fuser is the screen's
(seed components (seed, TAG, sid, M)), closed segments are smoothed in the order of close(); the query after batch t = tau + n - 1
uses the generator (seed, sid, t, 712) of the screen.  Two banks with the same seed and sid therefore share every random number that
belongs to a position: that is how the studies pair their conditions.
Settings: v5.8's configuration (summarize_v56.settings_of("w25"): eps 0.45, beta 1, m 6, q 0.05, h 0.02, W 0.25), s2 = floor, no
input window (alpha = 1), scaled mean curves, prior box [1, 30] min, no correction."""
from __future__ import annotations

import hashlib
import json
import math
import re
import subprocess
from pathlib import Path
from types import SimpleNamespace
from typing import Dict, Optional, Sequence

import numpy as np

from calib.recall import dim_borrow as B
from calib.recall import dim_real as R
from calib.recall import dim_screen as D
from calib.recall import summarize_v56 as S6
from calib.recall import summarize_v58 as S8

ROOT = D.ROOT
M_PART = 1024                                    # history particles = query particles (v5.8's)
M_WIN = 6                                        # the window length m of the search
W25, W02 = 0.25, 0.02                            # flat weights: the rules', the reference's
EPS = 0.45
LEVELS = S6.LEVELS                               # 5, 10, ..., 30 min
RULES = ("flat", "wflat:0.02", S8.LAM)           # what switches dim_borrow to the v5.8 record arithmetic (log-odds evidence)
RESERVED = (1090, 1091, 1092)                    # seeds of the frozen v5.12: refused everywhere
STUDY_SEEDS = {"v513": (2300, 2301, 2302), "v514": tuple(range(2400, 2500))}      # a development run of either study refuses both
SCHEDULE = {(4, 1): (0.32, 0.33, 0.33), (4, 7): (0.22, 0.26, 0.27), (10, 1): (0.32, 0.33, 0.33),
            (10, 7): (0.26, 0.28, 0.29), (20, 1): (0.35, 0.35, 0.35)}    # (b, K): eps at n = 1, 2, 3 (docs/notes/v513_spec.md)
CODE = ("tools/recall_explore/core.py", "tools/recall_explore/run.py", "calib/recall/dim_screen.py", "calib/recall/dim_real.py",
        "calib/recall/dim_borrow.py", "calib/recall/borrow_rules.py", "calib/recall/summarize_v58.py")
LAUNCHERS = ("figs/recall/logs/s13_v513_run.sh", "figs/recall/logs/s14_v514_run.sh")
COMMITTED = ("calib", "tools/recall_explore", *LAUNCHERS)     # what a study run needs equal to HEAD (uncommitted)
DATA = ("physical_data.csv", "factory_aggregated.npz", "nn_std.bundle.joblib", S6.TUNED_W25)


def fail(msg: str) -> None:
    raise SystemExit(f"recall_explore: {msg}")


# ------------------------------------------------------------------------------------------------------------ problem
_CTX = None


def context() -> SimpleNamespace:
    """The PlantSim problem of the recall streams (prior box [1, 30] min, no correction), v5.8's settings and the mean curves on the
    screen's 64 points with the screen's response scale; once per process."""
    global _CTX
    if _CTX is None:
        prob = R.PlantProblem((1.0, 30.0), R._box())
        S = D.load_settings(S6.TUNED_W25)
        if S != S6.settings_of("w25") or S["m"] != M_WIN or S["eps"] != EPS or S["wflat"] != W25:
            fail(f"{S6.TUNED_W25} does not hold v5.8's settings")
        P = D.eval_points(prob, "sobol", 64)
        c = D.mc_scale_for(prob, P, "auto")[0]
        _CTX = SimpleNamespace(prob=prob, S=S, mc=D.MeanCurves(prob, P, scale=c), c=c)
    return _CTX


def curves(batches: Sequence[Optional[dict]]) -> tuple:
    """(mean curves [T, 64], min SSE [T]) of the batches, nan at an empty position."""
    c = context()
    mu, mse = np.full((len(batches), len(c.mc.P)), np.nan), np.full(len(batches), np.nan)
    for i, b in enumerate(batches):
        if b is not None:
            mu[i], mse[i] = c.mc.mean(b["x"], b["y"]), D.min_sse(c.prob, b["x"], b["y"])
    return mu, mse


def level_batches(rows: np.ndarray, X_s, Y_s, TH_s, reg: int) -> list:
    """One batch per line of rows [batches, b] (row indices into the arrays): dim_real._batches (theta* = the mean of its rows')."""
    rows = np.asarray(rows, int)
    return R._batches(rows.reshape(-1), X_s, Y_s, TH_s, rows.shape[1], 0, int(reg), 0)


# ------------------------------------------------------------------------------------------------------------ bank
class Bank:
    """One stream (module text).  segments: (tau, length) of every segment that is closed or queried."""

    def __init__(self, batches, segments, seed: int, sid: int, M: int = M_PART, mu=None, mse=None):
        c = context()
        self.prob, self.S, self.batches = c.prob, c.S, list(batches)
        if mu is None:
            mu, mse = curves(self.batches)
        self.mu, self.mse = mu, mse
        self.pf = D.ThetaPF(c.prob, c.prob.sigma_floor, "floor", q=c.S["q"], hazard=c.S["h"], M=M, seed=(int(seed), D.TAG, int(sid), M))
        empty = dict(x=np.zeros((0, 5)), y=np.zeros(0), th=np.array([0.0]), reg=-1)
        for b, e in zip(self.batches, self.mse):
            self.pf.add_batch(*((b["x"], b["y"], e, 1.0) if b is not None else (empty["x"], empty["y"], 0.0, 0.0)))   # 0: no data
        st = SimpleNamespace(fam=c.prob, batches=[empty if b is None else b for b in self.batches],
                             segments=[dict(tau=int(t), len=int(n)) for t, n in segments])
        self.reg = np.array([int(b["reg"]) for b in st.batches])
        self.th = np.array([float(np.asarray(b["th"], float).reshape(-1)[0]) for b in st.batches])
        self.bo = B.Borrow(RULES, calib=True)
        self.bo.setup(st=st, S=c.S, mc=c.mc, mse=self.mse, seed=int(seed), sid=int(sid), Mq=M, fusers={S8.V: self.pf})

    def close(self, tau: int, end: int) -> list:
        """Filters and smooths the closed segment tau..end; returns its entrances (dim_screen.screen_stream's)."""
        if any(b is None for b in self.batches[tau:end + 1]):
            fail(f"the closed segment {tau}..{end} has an empty position")
        self.pf.close_segment(int(tau), int(end))
        return list(range(int(tau), int(end) - self.S["m"] + 2))

    def dist2(self, ents, tau: int, n: int) -> np.ndarray:
        """D_n(a)^2 of every entrance a (the line of dim_screen.screen_stream)."""
        ents, r = np.asarray(ents, int), np.arange(n)
        return ((self.mu[ents[:, None] + r[None, :]] - self.mu[tau + r][None, :, :]) ** 2).mean(2).mean(1)

    def flat(self, tau: int, n: int) -> dict:
        """The local filter at the query after batch tau + n - 1 (it reads no history: the same in every bank of the same seed and
        sid with the same current batches)."""
        return self.bo.run({}, self.pf, [], [], True, int(tau), int(tau) + int(n) - 1)

    def err(self, est, t: int) -> float:
        """|estimate - theta*| of batch t in minutes."""
        return float(self.bo._abs_err(est, self.th[t]).mean())

    def law(self, run: dict, t: int) -> dict:
        """The saved numbers of a posterior against theta* of batch t (dim_borrow.law_stats, minutes)."""
        return B.law_stats(*run["law"], float(self.th[t]), self.prob.err_scale, self.prob.err_zero)

    def query(self, tau: int, n: int, ents, rules: Dict[str, tuple], loc: Optional[dict] = None, cache: Optional[dict] = None) -> dict:
        """The query after batch t = tau + n - 1 with the candidates ents (entrances of closed segments, any subset): D2 [candidates],
        loc (the flat filter's run) and per rule {name: (eps, W)}: fired, k, win (candidates within eps), same (their number on the
        current level), wtrue (weight of the selection on it; evaluation only), run (the filter from (1 - W) selection + W flat, or
        loc), lam = Z(R_n) / (Z(R_n) + Z(flat)) of that very prior (0 where the rule does not fire).  cache: the runs of this query
        and bank (equal selections and W are run once)."""
        ents, t = np.asarray(ents, int), int(tau) + int(n) - 1
        cache = {} if cache is None else cache
        loc = self.flat(tau, n) if loc is None else loc
        D2 = self.dist2(ents, tau, n)
        same = self.reg[ents] == self.reg[t]
        out = dict(D2=D2, loc=loc, rules={})
        for name, (eps, W) in rules.items():
            g, _, inQ = D.rule(D2, n, dict(self.S, eps=float(eps)))
            r = dict(fired=bool(g), k=int(g["k"]) if g else 0, win=int(inQ.sum()), same=int((inQ & same).sum()), run=loc, lam=0.0,
                     wtrue=float(g["w"] @ same[g["pos"]]) if g else float("nan"))
            if g:
                r["run"] = self.bo.run(cache, self.pf, ents[g["pos"]], g["w"], False, int(tau), t, wf=float(W))
                r["lam"] = B.lam_after(r["run"]["steps"], loc["steps"], "log", 0.0, log_odds=True)
            out["rules"][name] = r
        return out


def sid_of(study: str, seed: int, extra: str = "") -> int:
    """The stream number of a study's random numbers: a function of the study, the seed and the redraw only (never of b, the
    levels, the history or the rule)."""
    return D.stream_number(f"{study}[EXPLORATORY]", int(seed), "real", extra)


# ------------------------------------------------------------------------------------------------------------ manifests
def sha256(path) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def git(*a: str) -> str:
    p = subprocess.run(["git", "-C", str(ROOT), *a], capture_output=True, text=True)
    return p.stdout.strip() if p.returncode == 0 else ""


def make_manifest(study: str, design: dict, gen: str, spec: str, runs: Dict[tuple, str], dev: bool) -> dict:
    """The manifest of a study's folder: its design, its runs, the code and data its records come from.  key = the digest of what a
    record depends on (design, code of the runner and generator, data); spec, commit and runs are recorded beside it."""
    core = dict(study=study, design=design, code={p: sha256(ROOT / p) for p in (*CODE, gen)}, data={p: sha256(ROOT / p) for p in DATA})
    key = hashlib.sha256(json.dumps(core, sort_keys=True).encode()).hexdigest()
    return dict(core, key=key, spec=dict(file=spec, sha256=sha256(ROOT / spec)), commit=git("rev-parse", "HEAD"),
                development=bool(dev), runs=sorted(runs.values()))


def write_manifest(folder, m: dict) -> None:
    """Writes <folder>/manifest.json, or checks that the one there has the same key, runs and kind (a resumed launch)."""
    p = Path(folder) / "manifest.json"
    if p.is_file():
        old = read_manifest(folder)
        diff = [k for k in ("study", "development", "runs") if old.get(k) != m[k]]
        diff += [f"{a} {k}" for a in ("design", "code", "data") for k in sorted(set(m[a]) | set(old.get(a, {})))
                 if m[a].get(k) != old.get(a, {}).get(k)]
        if diff:
            fail(f"{p} is the manifest of other runs (different: {', '.join(diff)}); records of two versions are not mixed")
        return
    D.write_json_atomic(str(p), m)


def read_manifest(folder) -> dict:
    p = Path(folder) / "manifest.json"
    if not p.is_file():
        fail(f"{p} is missing (the launcher writes it)")
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except ValueError as e:
        fail(f"{p} is not readable JSON: {e}")


def check_seed(study: str, seed: int, is_study: bool) -> None:
    """A study run takes its own study's seeds only; a development run none of either study's; never a seed of the frozen v5.12."""
    if seed in RESERVED or seed < 0:
        fail(f"seed {seed} is not for this study")
    if is_study and seed not in STUDY_SEEDS[study]:
        fail(f"{study}: seed {seed} is not one of the study's")
    if not is_study:
        for s, v in STUDY_SEEDS.items():
            if seed in v:
                fail(f"{study}: seed {seed} is a study seed of {s}: not for a development run")


def uncommitted(root=None) -> list:
    """What of COMMITTED is not as in HEAD: changed, staged, deleted or new files (git status, every untracked file) and paths HEAD
    does not hold at all (the launchers are in a gitignored folder: git status alone would not name an unadded one)."""
    root = str(ROOT if root is None else root)
    run = lambda *a: subprocess.run(["git", "-C", root, *a], capture_output=True, text=True)
    st = run("status", "--porcelain", "--untracked-files=all", "--", *COMMITTED)
    if st.returncode:
        return [f"git status failed: {st.stderr.strip()}"]
    return st.stdout.splitlines() + [f"not in HEAD: {p}" for p in COMMITTED if not run("ls-tree", "HEAD", "--", p).stdout.strip()]


def check_committed() -> None:
    """A study run needs committed code (the rule of s12 for calib): refuses with the list of uncommitted()."""
    bad = uncommitted()
    if bad:
        fail("the study runs only from committed code (calib, tools/recall_explore and both launchers equal to HEAD): "
             + "; ".join(bad[:6]) + " ..." * (len(bad) > 6))


def spec_schedule() -> dict:
    """The schedule as the specification prints it: {(b, K): (eps at n = 1, 2, 3)}."""
    text = " ".join((ROOT / "docs/notes/v513_spec.md").read_text(encoding="utf-8").split())
    return {(int(b), int(k)): tuple(float(v) for v in e.split("/"))
            for b, k, e in re.findall(r"b (\d+) K (\d+) (0\.\d+/0\.\d+/0\.\d+)", text)}


def precheck() -> None:
    """What the launchers check before they start anything: v5.8's own precheck (the W = 0.25 tuned file, lambda_0 = 1/2, the cut
    1/3, mix:log:0 without share), the settings, and the schedule = the specification's."""
    S8.precheck()
    context()
    if spec_schedule() != SCHEDULE:
        fail("the eps schedule is not that of docs/notes/v513_spec.md")
    if not math.isclose(S8.LAM_CUT, 2 * W25 / (1 + 2 * W25)):
        fail("the veto's cut is not 2 W / (1 + 2 W)")
