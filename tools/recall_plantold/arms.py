"""The arms of v5.54 (docs/notes/v554_spec.md).  Entrance here is a THETA-ONLY ADAPTATION of v5.52's method: no discrepancy is borrowed.  No estimator is written here; each is called in finished code:

    BRPC C-E, B-E    tools/compare_brpc_plantsim.py: run_brpc, the paper's own code
    the recall arms  calib/recall/dim_screen.py: screen_stream, with its hook for borrow rules; what a rule borrows is v5.52's definition of the arm, the filter is dim_borrow.Borrow.run
    POP              tools/recall_matched/filters.py, as in v5.52
Readings: `given`, the true changes; `detected`, every method finds them: BRPC by its own detector, POP by its filter, the recall arms restart where B-E's BOCPD made a `full` restart, which starts theta again.
A `delta_only` restart of B-E keeps its theta and resets the discrepancy; it restarts no recall arm."""
from __future__ import annotations

from types import SimpleNamespace

import numpy as np

from calib.recall import borrow_rules as BR
from calib.recall import dim_borrow as B
from calib.recall import dim_screen as D
from calib.recall import oracle as O
from tools import compare_brpc_plantsim as P
from tools.recall_matched import arms as A52
from tools.recall_matched import filters as F52

from . import streams as S

GIVEN, DETECTED = A52.GIVEN, A52.DETECTED
EPS, BETA, M = A52.SETTING                                # 1.3, 10, 3: frozen in v5.52, nothing chosen here
RECALL = ("Flat", "Pooled", "Entrance", "Oracle")
HARD = {a: f"{a}, hard" for a in RECALL[1:]}
BRPC = ("BRPC C-E", "BRPC B-E")
PAPERS = tuple(f"{a}, as published" for a in BRPC)
ARMS = (*BRPC, *RECALL, *HARD.values(), F52.POP, F52.FORGETS)


class Rules(B.Borrow):
    """After every batch of every segment the estimate of every recall arm.  n = 1 .. m: a search; afterwards the entrances and weights of the last search stay.

    Flat       uniform prior
    Entrance   the entrances within eps, softmax(-beta n D^2); Flat where there are none
    Pooled     all entrances, equal weights, in the order of time, at every search: no distance is read (v5.52's :hallA)
    Oracle     as many as Entrance and with its weights, those nearest in the true theta, mean square over the window, by v5.52's own function; Flat where Entrance is
    hard: the recalled filter alone.  Without the word: the mixture of it and Flat, each weighted by its evidence since the restart (rule mix:log:0), the nearest to v5.52's form `mixed`"""

    def __init__(self):
        super().__init__(["original", "flat"])

    def setup(self, **k):
        super().setup(**k)
        self.estimates = {a: np.full(len(self.st.batches), np.nan) for a in (*RECALL, *HARD.values())}
        self.searches = []

    def write(self, pf, tau: int, t: int, priors: dict) -> None:
        cache: dict = {}
        flat = self.run(cache, pf, [], [], True, tau, t)
        self.estimates["Flat"][t] = flat["est"][0]
        for a in RECALL[1:]:
            got, mixed = flat, flat["est"]
            if a in priors:
                got = self.run(cache, pf, *priors[a], False, tau, t)
                mixed = BR.mix_estimate(flat["est"], got["est"], B.lam_after(got["steps"], flat["steps"], "log", 0.0, log_odds=True))
            self.estimates[HARD[a]][t], self.estimates[a][t] = got["est"][0], mixed[0]

    def query(self, fusers, ents, n, tau, t, D2, g, same, th_star_t) -> None:
        (pf, _), = fusers.values()
        priors = dict(Pooled=(lambda pos, w: (ents[pos], w))(*O.select_all(len(ents), O.canonical_rank(ents))))
        if g:
            away = ((self._th[ents[:, None] + np.arange(n), 0] - self._th[tau + np.arange(n), 0]) ** 2).mean(1)
            pos, w = O.select_oracle(np.round(away, 12), D.rule(D2, n, self.S)[1], g["w"], "match")          # rounded: the batch means of one level differ in the last bit
            priors.update(Entrance=(ents[g["pos"]], g["w"]), Oracle=(ents[pos], w))
        kept, w = priors.get("Entrance", ([], []))
        self.searches.append(dict(t=int(t), tau=int(tau), n=int(n), looked=len(ents), near=int((D2 <= self.S["eps"] ** 2).sum()), kept=[int(a) for a in kept], weights=[round(float(v), 6) for v in w]))
        for u in range(t, (self._end[int(tau)] if n == self.S["m"] else t) + 1):
            self.write(pf, tau, u, priors)

    def no_history(self, fusers, tau, n_max, visit) -> None:
        (pf, _), = fusers.values()
        for t in range(tau, self._end[int(tau)] + 1):
            self.write(pf, tau, t, {})

    def result(self, variants, alias) -> dict:
        return {}


def recall(st, restarts) -> tuple:
    """({arm: minutes [batches]}, searches) with the recall arms restarted at `restarts`"""
    starts = [0, *restarts]
    told = SimpleNamespace(**{**vars(st), "segments": [dict(tau=a, len=b - a, reg=-1, s0=0, revisit=False) for a, b in zip(starts, [*starts[1:], len(st.batches)])]})
    rules = Rules()
    D.screen_stream(told, dict(D.load_settings(), eps=EPS, beta=BETA, m=M), M=1024, horizon=M, s2_modes=["floor"], cov_modes=["none"], seed=st.seed, phase="real", sources=["flat"], M_query=1024, mc_scale="auto", borrow=rules)
    return {a: st.fam.err_zero + st.fam.err_scale * v for a, v in rules.estimates.items()}, rules.searches


def brpc(st, arm: str, restart: str, published: bool = False) -> dict:
    """Matched, as in the comparison of 2026-12-21: prior 1 to 30 min and noise sd 0.10, those of the recall arms.  published: the paper's prior 3 to 21 min and its noise."""
    return P.run_brpc(arm.split()[1], st.seed, st, prior="paper" if published else "ours", restart=restart, batch=len(st.batches[0]["y"]), sigma_eps_s=None if published else P.SIG)


def test(st) -> dict:
    """{runs {reading: {arm: minutes}}, restarts {who: [..]}, modes {who: {batch: mode}}, full: where the recall arms restart under `detected`, searches {reading: [..]}, labels, truth, segments}"""
    changes, form = [s["tau"] for s in st.segments][1:], S.filters_form(st)
    runs, restarts, modes, full, searches, labels = {}, {}, {}, [], {}, {}
    for reading in (GIVEN, DETECTED):
        given = reading == GIVEN
        got = {a: brpc(st, a, "oracle" if given else "detect") for a in BRPC}
        if not given:
            got.update({b: brpc(st, a, "detect", True) for a, b in zip(BRPC, PAPERS)})
            modes = {a: {int(i): m for i, m in r["restarts"] if i > 0} for a, r in got.items()}
            restarts = {a: sorted(m) for a, m in modes.items()}
            full = [i for i in restarts[BRPC[1]] if modes[BRPC[1]][i] == "full"]
        runs[reading] = {a: np.array(r["theta"]) for a, r in got.items()}
        recalled, searches[reading] = recall(st, changes if given else full)
        runs[reading].update(recalled)
        for a in (F52.POP, F52.FORGETS):
            r = F52.run(form, a, changes if given else None)
            runs[reading][a] = form.fam.minutes(r["theta"])
            labels.setdefault(reading, {})[a] = r["labels"][-1]
            if not given:
                restarts[a] = [t for t, c in enumerate(r["change"]) if t and c > 0.5]          # batch 0 counts as a change in the filter
    for reading, arms in runs.items():
        if any(len(v) != len(st.batches) or not np.isfinite(v).all() for v in arms.values()):
            raise RuntimeError(f"{reading}: an arm without an estimate for every batch")
    return dict(runs={k: {a: v.tolist() for a, v in q.items()} for k, q in runs.items()}, restarts=restarts, modes=modes, full=full, searches=searches, labels=labels, truth=S.minutes(st).tolist(), segments=P.segments_of(st), digest=P.digest(st))
