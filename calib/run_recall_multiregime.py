"""Runner for the soft-historical-recall (SR-*) experiments on MultiRegime.

Usage (see rolled_cusum_modeling_workdoc.md, section "Soft historical recall"):

    python -m calib.run_recall_multiregime --profile pilot --workers 8
    python -m calib.run_recall_multiregime --profile tune  --workers 10
    python -m calib.run_recall_multiregime --profile p1    --workers 10 --tuned figs/recall/tune/tuned.json

P2 step 1 (the whole pipeline at sigma_eps = 0.2; the tuned file carries sigma_eps):

    python -m calib.run_recall_multiregime --profile tune_eb --workers 9 --tuned figs/recall/s02/tuned_in.json --out_dir figs/recall/s02/tune
    python -m calib.run_recall_multiregime --profile tune_eb2 --workers 9 --tuned figs/recall/s02/tuned_in.json --out_dir figs/recall/s02/tune_ext
    python -m calib.run_recall_multiregime --profile p2s1    --workers 9 --tuned figs/recall/s02/tuned.json    --out_dir figs/recall/s02/step1
    python -m calib.run_recall_multiregime --profile p2s1b   --workers 9 --tuned figs/recall/s02/tuned.json    --out_dir figs/recall/s02/step1b

P2 step 2 (sigma_eps = 0.2, one factor at a time against step 1: reflected theta random walk, pool
weighted by all batches of the current segment; both at the tuned and at the strict threshold):

    python -m calib.run_recall_multiregime --profile p2s2    --workers 9 --tuned figs/recall/s02/tuned.json    --out_dir figs/recall/s02/step2
    python -m calib.run_recall_multiregime --profile p2s2b   --workers 8 --tuned figs/recall/s02/tuned.json    --out_dir figs/recall/s02/step2b

    python -m calib.run_recall_multiregime --profile p2s2d   --workers 8 --tuned figs/recall/s02/tuned.json    --out_dir figs/recall/s02/drift

(p2s2b: the main-table heads again in one pass, with the "random history" control heads and interval diagnostics.
 p2s2d: the p2s2b passes on the slow-drift version of the same streams, see MRConfig.drift.)

Particle side experiment (opt-in through the tuned file, default off): with tuned["tf"]["particle"] the fused-theta
profiles p2tf* add the heads ":e0.45:tfp[:M1]" and ":e0.45:tfpflat[:M1]" (HeadSpec.tf_rep = "particle", see
calib/recall/theta_fuse_pf.py) after the official ones, and the job writes pfdiag/<job>.csv.gz (diagnostics rows);
tuned["tf"]["tags"] keeps only the listed official head pairs ("", ":tf", ":tfflat").

Each job = one stream (seed, phase mode, design) x one local learner (repository method) x
one tau source, with a list of SR heads sharing that local learner and its archive.
Raw per-forecast rows go to figs/recall/<profile>/raw/<job>.csv.gz, retrieval diagnostics
to .../retr/<job>.csv.gz, labels to .../labels/<job>.csv.gz, run metadata to .../meta/<job>.json.
Resume after an interruption: rerun the same command.  Every job writes its files atomically and its
meta file last; a job with a meta file whose stored configuration matches is skipped, anything else is
rerun.  Jobs are seeded by (seed, head index), so a rerun reproduces the same numbers.  profile.json is
the run manifest (configuration, job list, git commit, every launch); a resume with a different
configuration is refused unless --allow_config_change is given.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import time
import traceback
from dataclasses import asdict, replace
from pathlib import Path
from typing import Dict, List

VAL_SEEDS = list(range(1000, 1010))
TEST_SEEDS = list(range(30))
PS_LOCAL = {"oracle": "PS-Oracle-BRPC-F", "wcusum": "PS-C-BRPC-F", "bocpd": "PS-B-BRPC-F"}
REFL = "-Refl"      # method-name suffix of the reflected-random-walk variant (calib/recall/local.py)
GATE = "-Gate"      # method-name suffix of the variant with the gated theta step (calib/recall/local.py)
SHARED_LOCAL = {"oracle": "Oracle-BRPC-F", "wcusum": "C-BRPC-F", "bocpd": "B-BRPC-F", "none": "BRPC-F"}


def _sr_name(tau_src: str) -> str:
    return {"oracle": "SR-Oracle-BRPC-F", "wcusum": "SR-C-BRPC-F", "bocpd": "SR-B-BRPC-F"}[tau_src]


def heads_for(profile: str, tau_src: str, tuned: Dict, local: str = ""):
    from calib.recall.driver import HeadSpec
    base = _sr_name(tau_src)
    H = []
    if profile in ("p2s2b", "p2s2d"):
        # P2 step 2, main table and "random history" control (p2s2d: the same heads on the slow-drift streams).  One pass per stream with the plain local learner:
        #   the step 1 heads of the main table (tuned and strict threshold, hard decision and M1 mixture, and the
        #   history pool without matching), each on the random stream it had in step 1 (rng_index), so their
        #   forecasts are those of the step 1 folders;
        #   ":rand" heads: at every batch where the head of the same threshold pools k entrances with weights q, the
        #   control pools k entrances with the same weights, drawn at random from all entrances available then.
        # The pass runs with interval diagnostics (PassConfig.intervals).
        mk = dict(mix="M1", alpha=tuned.get("alpha", 0.05), pi_start=tuned.get("pi_start", "half"))
        kn = dict(eps=1e6, beta=0.0, m=tuned["m"], max_ent=10 ** 6)
        sets = [("", dict(eps=tuned["eps"], beta=tuned["beta"], m=tuned["m"]), 1)]
        # position of each side setting's hard-decision head in the p2s1 list (10, then 5 heads per setting)
        sets += [(":" + alt["name"], dict(eps=alt["eps"], beta=alt["beta"], m=alt["m"]), 10 + 5 * a)
                 for a, alt in enumerate(tuned.get("alt", []))]
        H.append(HeadSpec(f"{base}:off", disabled=True))
        for tag, k, pos in sets:
            H.append(HeadSpec(f"{base}{tag}", rng_index=pos, **k))
            H.append(HeadSpec(f"{base}{tag}:M1", rng_index=pos + 1, **mk, **k))
        H.append(HeadSpec(f"{base}:nomatch", rng_index=1, **kn))                 # its position in the p2s1b list
        H.append(HeadSpec(f"{base}:nomatch:M1", rng_index=2, **mk, **kn))
        for tag, k, pos in sets:
            H.append(HeadSpec(f"{base}{tag}:rand", pick="random", **k))
            H.append(HeadSpec(f"{base}{tag}:rand:M1", pick="random", **mk, **k))
        return H
    if profile == "yx":
        # The repository's own environments (calib/recall/yx_streams.py), no gate.  Tuned and strict threshold (hard
        # decision and M1 mixture), the history pool without matching, and the theta x delta split at the strict
        # threshold; random streams as in p2s2b / p2w.
        mk = dict(mix="M1", alpha=tuned.get("alpha", 0.05), pi_start=tuned.get("pi_start", "half"))
        kt = dict(eps=tuned["eps"], beta=tuned["beta"], m=tuned["m"])
        kn = dict(eps=1e6, beta=0.0, m=tuned["m"], max_ent=10 ** 6)
        alt = [a for a in tuned.get("alt", []) if a["name"] == "e0.45"][0]
        pos = 10 + 5 * [a["name"] for a in tuned["alt"]].index("e0.45")
        ks = dict(eps=alt["eps"], beta=alt["beta"], m=alt["m"])
        H.append(HeadSpec(f"{base}:off", disabled=True))
        H.append(HeadSpec(base, rng_index=1, **kt))
        H.append(HeadSpec(f"{base}:M1", rng_index=2, **mk, **kt))
        H.append(HeadSpec(f"{base}:e0.45", rng_index=pos, **ks))
        H.append(HeadSpec(f"{base}:e0.45:M1", rng_index=pos + 1, **mk, **ks))
        H.append(HeadSpec(f"{base}:nomatch:M1", rng_index=2, **mk, **kn))
        H.append(HeadSpec(f"{base}:e0.45:thonly:M1", rng_index=P2W_THONLY_POS + 1, borrow="theta", **mk, **ks))
        H.append(HeadSpec(f"{base}:e0.45:donly:M1", rng_index=P2W_THONLY_POS + 3, borrow="delta", **mk, **ks))
        return H
    if profile == "p2tv":
        return [HeadSpec(f"{base}{GATE if local.endswith(GATE) else ''}:off", disabled=True)]
    if profile in ("p2tfS", "p2tfH", "p2tfS6", "p2tfS10", "p2tfHn", "yxc"):
        # official fused-theta runs: baseline, the method before (theta + delta pooled), fused theta with the settings
        # tuned on validation seeds (tuned["tf"]: q, h, wflat) and its flat-prior control; hard decision and M1
        if local.endswith(GATE):
            base = base + GATE
        mk = dict(mix="M1", alpha=tuned.get("alpha", 0.05), pi_start=tuned.get("pi_start", "half"))
        alt = [a for a in tuned.get("alt", []) if a["name"] == "e0.45"][0]
        pos = 10 + 5 * [a["name"] for a in tuned["alt"]].index("e0.45")
        ks = dict(eps=alt["eps"], beta=alt["beta"], m=alt["m"])
        tf = tuned["tf"]
        tk = dict(tf_q=float(tf["q"]), tf_h=float(tf["h"]), tf_wflat=float(tf["wflat"]), tf_fc=str(tf.get("fc", "post")))
        H.append(HeadSpec(f"{base}:off", disabled=True))
        for tag, extra, ri in (("", {}, pos), (":tf", dict(th_fuse="hist", **tk), 40), (":tfflat", dict(th_fuse="flat", **tk), 42)):
            if tag not in tf.get("tags", ("", ":tf", ":tfflat")):       # opt-in (tuned["tf"]["tags"]): only these head pairs
                continue
            H.append(HeadSpec(f"{base}:e0.45{tag}", rng_index=ri, **extra, **ks))
            H.append(HeadSpec(f"{base}:e0.45{tag}:M1", rng_index=ri + 1, **extra, **mk, **ks))
        if tf.get("fc_both"):
            if tk["tf_fc"] != "post":
                raise ValueError("fc_both adds the tf_fc='pred' heads next to the 'post' heads: tuned['tf']['fc'] must be 'post'")
            # the same two fused heads with the forecast taken from the propagated posterior (tf_fc="pred")
            tp = dict(tk, tf_fc="pred")
            for tag, extra, ri in ((":tfp", dict(th_fuse="hist", **tp), 44), (":tfflatp", dict(th_fuse="flat", **tp), 46)):
                H.append(HeadSpec(f"{base}:e0.45{tag}", rng_index=ri, **extra, **ks))
                H.append(HeadSpec(f"{base}:e0.45{tag}:M1", rng_index=ri + 1, **extra, **mk, **ks))
        pf = tf.get("particle")
        if pf:
            # opt-in (tuned["tf"]["particle"], side experiment): the fused-theta heads with the theta posterior held by
            # weighted particles (HeadSpec.tf_rep = "particle"), settings as ":tf" / ":tfflat": ":e0.45:tfp[:M1]" (history
            # prior) and ":e0.45:tfpflat[:M1]" (flat control), after every other head, on random streams of their own:
            # positions r, r + 1, r + 2, r + 3 (r = pf["rng_index"], default 60).  pf["M"]: particles (0 = the learner's
            # particle count); pf["flat"], pf["m1"] (default true): add the flat control / the M1 heads; pf["reps"]:
            # replicate indices k > 0 of extra hard-decision heads ":e0.45:tfp:r<k>" (tf_pseed = k, independent draws
            # everywhere, history included) on the positions r + 4, r + 5, ...
            if tf.get("fc_both") or tk["tf_fc"] != "pred":
                raise ValueError("tuned['tf']['particle'] needs tuned['tf']['fc'] = 'pred' and no fc_both (which names its heads ':tfp')")
            kp = dict(tk, tf_rep="particle", tf_M=int(pf.get("M", 0)))
            r0 = int(pf.get("rng_index", 60))
            for j, (tag, extra) in enumerate(((":tfp", dict(th_fuse="hist")), (":tfpflat", dict(th_fuse="flat")))):
                if tag == ":tfpflat" and not pf.get("flat", True):
                    continue
                H.append(HeadSpec(f"{base}:e0.45{tag}", rng_index=r0 + 2 * j, **extra, **kp, **ks))
                if pf.get("m1", True):
                    H.append(HeadSpec(f"{base}:e0.45{tag}:M1", rng_index=r0 + 2 * j + 1, **extra, **kp, **mk, **ks))
            for i, k in enumerate(pf.get("reps", [])):
                if int(k) <= 0:
                    raise ValueError("tuned['tf']['particle']['reps']: replicate indices must be > 0 (0 is ':tfp')")
                H.append(HeadSpec(f"{base}:e0.45:tfp:r{int(k)}", rng_index=r0 + 4 + i, th_fuse="hist", **dict(kp, tf_pseed=int(k)), **ks))
        return H
    if profile == "p2t":
        # theta pilot: strict threshold; borrow both (the method so far), delta only (theta = local particle filter),
        # fused theta with history (":tf") and its control with a flat prior (":tfflat"); hard decision and M1
        if local.endswith(GATE):
            base = base + GATE
        mk = dict(mix="M1", alpha=tuned.get("alpha", 0.05), pi_start=tuned.get("pi_start", "half"))
        alt = [a for a in tuned.get("alt", []) if a["name"] == "e0.45"][0]
        pos = 10 + 5 * [a["name"] for a in tuned["alt"]].index("e0.45")
        ks = dict(eps=alt["eps"], beta=alt["beta"], m=alt["m"])
        H.append(HeadSpec(f"{base}:off", disabled=True))
        for i, (tag, extra, ri) in enumerate((("", {}, pos), (":donly", dict(borrow="delta"), P2W_THONLY_POS + 2),
                                              (":tf", dict(th_fuse="hist"), 40), (":tfflat", dict(th_fuse="flat"), 42))):
            H.append(HeadSpec(f"{base}:e0.45{tag}", rng_index=ri, **extra, **ks))
            H.append(HeadSpec(f"{base}:e0.45{tag}:M1", rng_index=ri + 1, **extra, **mk, **ks))
        return H
    if profile in ("p2gb", "p2x"):
        # p2x: the same heads for the coverage x gate comparison (design H / S, local method with or without "-Gate").
        # Control for p2g: the gate is part of the particle filter of EVERY learner of the pass (local method name
        # with the suffix "-Gate", PFConfig.theta_gate_x), so the baseline of this pass is a gated restart learner.
        # Heads: the 2 x 2 of p2w at the strict threshold, with the random streams of p2w.
        if profile == "p2gb" or local.endswith(GATE):
            base = base + GATE
        mk = dict(mix="M1", alpha=tuned.get("alpha", 0.05), pi_start=tuned.get("pi_start", "half"))
        alt = [a for a in tuned.get("alt", []) if a["name"] == "e0.45"][0]
        pos = 10 + 5 * [a["name"] for a in tuned["alt"]].index("e0.45")
        ks = dict(eps=alt["eps"], beta=alt["beta"], m=alt["m"])
        H.append(HeadSpec(f"{base}:off", disabled=True))
        for tag, extra, ri in (("", {}, pos), (":thonly", dict(borrow="theta"), P2W_THONLY_POS),
                               (":donly", dict(borrow="delta"), P2W_THONLY_POS + 2)):
            H.append(HeadSpec(f"{base}:e0.45{tag}", rng_index=ri, **extra, **ks))
            H.append(HeadSpec(f"{base}:e0.45{tag}:M1", rng_index=ri + 1, **extra, **mk, **ks))
        return H
    if profile == "p2g":
        # Pilot: recalled theta protected from the particle-filter step on batches that do not cover [0, 1]
        # (HeadSpec.pf_gate).  ":e0.45[:M1]" and ":e0.45:thonly[:M1]" are the ungated heads of p2w with the same
        # random streams (they reproduce that folder); ":gc" = pf_gate "cover", ":gb" = pf_gate "batch".
        mk = dict(mix="M1", alpha=tuned.get("alpha", 0.05), pi_start=tuned.get("pi_start", "half"))
        alt = [a for a in tuned.get("alt", []) if a["name"] == "e0.45"][0]
        pos = 10 + 5 * [a["name"] for a in tuned["alt"]].index("e0.45")
        ks = dict(eps=alt["eps"], beta=alt["beta"], m=alt["m"])
        H.append(HeadSpec(f"{base}:off", disabled=True))
        for tag, extra, ri in (("", {}, pos), (":thonly", dict(borrow="theta"), P2W_THONLY_POS)):
            for gtag, g in (("", "none"), (":gc", "cover"), (":gb", "batch")):
                H.append(HeadSpec(f"{base}:e0.45{tag}{gtag}", rng_index=ri, pf_gate=g, **extra, **ks))
                H.append(HeadSpec(f"{base}:e0.45{tag}{gtag}:M1", rng_index=ri + 1, pf_gate=g, **extra, **mk, **ks))
        return H
    if profile == "p2w":
        # Pilot: widened baseline and mixtures with a vague component (one pass per stream, plain local learner,
        # interval diagnostics on).  Heads:
        #   ":wide<c>"          widened baseline: the local forecast with covariance times c^2
        #   ":LW<c>"            mixture of the local forecast and its widened version (no history)
        #   ":e0.45[:M1]", ":nomatch[:M1]"   as in p2s2b, on the same random streams (they reproduce those folders)
        #   ":e0.45:M3w<c>"     local + strictly matched recall + widened local
        #   ":e0.45:M3p"        local + strictly matched recall + equal-weight history pool
        #   ":e0.45:thonly[:M1]", ":e0.45:donly[:M1]"   2 x 2 ablation of what is borrowed at the strict threshold:
        #                       only the theta particles / only the discrepancy (HeadSpec.borrow)
        mk = dict(mix="M1", alpha=tuned.get("alpha", 0.05), pi_start=tuned.get("pi_start", "half"))
        kn = dict(eps=1e6, beta=0.0, m=tuned["m"], max_ent=10 ** 6)
        alt = [a for a in tuned.get("alt", []) if a["name"] == "e0.45"][0]
        pos = 10 + 5 * [a["name"] for a in tuned["alt"]].index("e0.45")
        ks = dict(eps=alt["eps"], beta=alt["beta"], m=alt["m"])
        H.append(HeadSpec(f"{base}:off", disabled=True))
        for c in WIDE_GRID:
            H.append(HeadSpec(f"{base}:wide{c:g}", disabled=True, widen=c))
        for c in VAGUE_GRID:
            H.append(HeadSpec(f"{base}:LW{c:g}", disabled=True, vague="wide", widen=c, **mk))
        H.append(HeadSpec(f"{base}:e0.45", rng_index=pos, **ks))
        H.append(HeadSpec(f"{base}:e0.45:M1", rng_index=pos + 1, **mk, **ks))
        H.append(HeadSpec(f"{base}:nomatch", rng_index=1, **kn))
        H.append(HeadSpec(f"{base}:nomatch:M1", rng_index=2, **mk, **kn))
        for c in VAGUE_GRID:
            H.append(HeadSpec(f"{base}:e0.45:M3w{c:g}", vague="wide", widen=c, **mk, **ks))
        H.append(HeadSpec(f"{base}:e0.45:M3p", vague="pool", vague_head=f"{base}:nomatch", **mk, **ks))
        for tag, b in (("thonly", "theta"), ("donly", "delta")):
            H.append(HeadSpec(f"{base}:e0.45:{tag}", borrow=b, **ks))
            H.append(HeadSpec(f"{base}:e0.45:{tag}:M1", borrow=b, **mk, **ks))
        return H
    if profile == "p2s2":
        # P2 step 2.  Two kinds of pass per stream, told apart by the local method name:
        #   plain local learner      only the new heads with the pool weighted by all current-segment batches
        #                            (":wseg"); the step 1 heads they are compared with are in the step 1 folders;
        #   "-Refl" local learner    theta random walk reflected into [0, 3] for every learner of the pass; the
        #                            step 1 heads are run again under it, and the ":wseg" heads ride along.
        refl = local.endswith(REFL)
        base = base + (REFL if refl else "")
        mk = dict(mix="M1", alpha=tuned.get("alpha", 0.05), pi_start=tuned.get("pi_start", "half"))
        kn = dict(eps=1e6, beta=0.0, m=tuned["m"], max_ent=10 ** 6)      # history pool without matching (as in p2s1b)
        sets = [("", dict(eps=tuned["eps"], beta=tuned["beta"], m=tuned["m"]))]
        sets += [(":" + alt["name"], dict(eps=alt["eps"], beta=alt["beta"], m=alt["m"])) for alt in tuned.get("alt", [])]
        H.append(HeadSpec(f"{base}:off", disabled=True))
        for tag, k in sets:
            if refl:
                H.append(HeadSpec(f"{base}{tag}", **k))                           # R1, hard decision
                H.append(HeadSpec(f"{base}{tag}:M1", **mk, **k))                  # R1, M1 mixture
                if tag:
                    H.append(HeadSpec(f"{base}{tag}:R2lab", cont="R2", spawn="label", **mk, **k))
                H.append(HeadSpec(f"{base}{tag}:R2each", cont="R2", spawn="each", **mk, **k))
                if not tag:
                    H.append(HeadSpec(f"{base}:ctrl", ctrl="matched", **mk, **k))
            H.append(HeadSpec(f"{base}{tag}:wseg", pool_w="seg", **k))
            H.append(HeadSpec(f"{base}{tag}:wseg:M1", pool_w="seg", **mk, **k))
        if refl:
            H.append(HeadSpec(f"{base}:nomatch", **kn))
            H.append(HeadSpec(f"{base}:nomatch:M1", **mk, **kn))
        else:
            # the unmatched pool with the same weighting: selection by the likelihood of theta alone
            H.append(HeadSpec(f"{base}:nomatch:wseg", pool_w="seg", **kn))
            H.append(HeadSpec(f"{base}:nomatch:wseg:M1", pool_w="seg", **mk, **kn))
        return H
    if profile == "pilot":
        H.append(HeadSpec(f"{base}:off", disabled=True))
        for eps, beta in [(0.45, 10.0), (0.6, 10.0), (0.8, 3.0)]:
            H.append(HeadSpec(f"{base}:W0:e{eps}:b{beta}", eps=eps, beta=beta, m=4))
        H.append(HeadSpec(f"{base}:M1:e0.6:b10", eps=0.6, beta=10.0, m=4, mix="M1", alpha=0.05))
        return H
    if profile == "tune":
        H.append(HeadSpec(f"{base}:off", disabled=True))
        for m in (2, 4, 6):
            for eps in (0.3, 0.45, 0.6, 0.8, 1.0):
                for beta in (1.0, 3.0, 10.0, 30.0):
                    H.append(HeadSpec(f"{base}:W0:m{m}:e{eps}:b{beta}", eps=eps, beta=beta, m=m))
        return H
    if profile == "tune2":
        # Exp 2 mixing flags only.  (2026-12-08 scope change after the numpy toy Exp 0/1: W3 is run at the
        # fixed kappa=1, gamma=0.5 without tuning; W1 has no tuning grid; W2 is not run.)
        k = dict(eps=tuned["eps"], beta=tuned["beta"], m=tuned["m"])
        H.append(HeadSpec(f"{base}:off", disabled=True))
        H.append(HeadSpec(f"{base}:M0", **k))
        for a in (0.01, 0.05, 0.2):
            for ps in ("half", "dist"):
                H.append(HeadSpec(f"{base}:M1:a{a}:{ps}", mix="M1", alpha=a, pi_start=ps, **k))
                for eta in (0.1, 0.3):
                    H.append(HeadSpec(f"{base}:M1T:a{a}:{ps}:eta{eta}", mix="M1T", alpha=a, pi_start=ps, eta=eta, **k))
        return H
    if profile in ("tune_eb", "tune_eb2"):
        # retune eps and beta only (m and the mixture flags stay as in the tuned file); every grid point is
        # run as the hard decision (leader) and as the M1 mixture (follower on the same recalled learner).
        # tune_eb2 extends the grid outward (looser eps, flatter beta) and repeats the corner (1.0, 1.0).
        mk = dict(alpha=tuned.get("alpha", 0.05), pi_start=tuned.get("pi_start", "half"))
        m = int(tuned["m"])
        H.append(HeadSpec(f"{base}:off", disabled=True))
        grid_e, grid_b = ((0.3, 0.45, 0.6, 0.8, 1.0), (1.0, 3.0, 10.0, 30.0)) if profile == "tune_eb" else ((1.0, 1.5, 2.5), (0.1, 0.3, 1.0))
        for eps in grid_e:
            for beta in grid_b:
                H.append(HeadSpec(f"{base}:W0:m{m}:e{eps}:b{beta}", eps=eps, beta=beta, m=m))
                H.append(HeadSpec(f"{base}:M1:m{m}:e{eps}:b{beta}", eps=eps, beta=beta, m=m, mix="M1", **mk))
        return H
    if profile == "p2s1":
        # P2 step 1: (1) restart baseline = :off, (2) recall for n <= m = R1 (hard decision and M1 mixture),
        # (3) recall continued after n = m = R2 in the M1 mixture, plus two control heads without recall.
        k = dict(eps=tuned["eps"], beta=tuned["beta"], m=tuned["m"])
        mk = dict(mix="M1", alpha=tuned.get("alpha", 0.05), pi_start=tuned.get("pi_start", "half"))
        H.append(HeadSpec(f"{base}:off", disabled=True))
        H.append(HeadSpec(f"{base}", **k))                                    # R1, hard decision
        H.append(HeadSpec(f"{base}:M1", **mk, **k))                           # R1, M1 mixture
        H.append(HeadSpec(f"{base}:R2lab", cont="R2", spawn="label", **mk, **k))
        H.append(HeadSpec(f"{base}:R2each", cont="R2", spawn="each", **mk, **k))
        H.append(HeadSpec(f"{base}:R2orc", cont="R2", spawn="oracle", **mk, **k))
        H.append(HeadSpec(f"{base}:ctrl", ctrl="matched", **mk, **k))
        H.append(HeadSpec(f"{base}:ctrlA", ctrl="always", **dict(mk, pi_start="half"), **k))
        H.append(HeadSpec(f"{base}:W1", window="W1", **k))                    # for W1 against W0 after false alarms
        H.append(HeadSpec(f"{base}:W1:M1", window="W1", **mk, **k))
        for alt in tuned.get("alt", []):
            # the side setting fixed on validation seeds, with its own continued-recall and control heads
            ka = dict(eps=alt["eps"], beta=alt["beta"], m=alt["m"])
            H.append(HeadSpec(f"{base}:{alt['name']}", **ka))
            H.append(HeadSpec(f"{base}:{alt['name']}:M1", **mk, **ka))
            H.append(HeadSpec(f"{base}:{alt['name']}:R2lab", cont="R2", spawn="label", **mk, **ka))
            H.append(HeadSpec(f"{base}:{alt['name']}:R2each", cont="R2", spawn="each", **mk, **ka))
            H.append(HeadSpec(f"{base}:{alt['name']}:ctrl", ctrl="matched", **mk, **ka))
        return H
    if profile == "p2s1b":
        # P2 step 1, added control: the recalled learner is built from every past entrance with equal weight
        # (no distance threshold, no distance weighting, no cap on the pool), then used exactly as in R1.
        # M1 minus this head is what matching adds over starting from the pooled history.
        mk = dict(mix="M1", alpha=tuned.get("alpha", 0.05), pi_start=tuned.get("pi_start", "half"))
        kn = dict(eps=1e6, beta=0.0, m=tuned["m"], max_ent=10 ** 6)
        H.append(HeadSpec(f"{base}:off", disabled=True))
        H.append(HeadSpec(f"{base}:nomatch", **kn))
        H.append(HeadSpec(f"{base}:nomatch:M1", **mk, **kn))
        return H
    if profile in ("p1", "p2rho", "p2delay", "p2S", "p2sigma"):
        k = dict(eps=tuned["eps"], beta=tuned["beta"], m=tuned["m"])
        g = tuned.get("gamma", 0.5)
        mk = dict(alpha=tuned.get("alpha", 0.05), pi_start=tuned.get("pi_start", "half"))
        H.append(HeadSpec(f"{base}:off", disabled=True))
        H.append(HeadSpec(f"{base}", **k))                                   # default = W0, M0, PART, ride
        # Exp 2 (priority): soft local/recall mixture
        H.append(HeadSpec(f"{base}:M1", mix="M1", **mk, **k))
        if profile == "p1":
            mkT = dict(alpha=tuned.get("alpha_T", mk["alpha"]), pi_start=tuned.get("pi_start_T", mk["pi_start"]))
            H.append(HeadSpec(f"{base}:M1T", mix="M1T", eta=tuned.get("eta", 0.3), **mkT, **k))
            H.append(HeadSpec(f"{base}:M2", mix="M2", **k))
        if profile in ("p1", "p2S", "p2sigma"):
            # stricter side settings fixed on validation seeds (select.py); each shares one learner between M0 and M1
            for alt in tuned.get("alt", []):
                ka = dict(eps=alt["eps"], beta=alt["beta"], m=alt["m"])
                H.append(HeadSpec(f"{base}:{alt['name']}", **ka))
                H.append(HeadSpec(f"{base}:{alt['name']}:M1", mix="M1", **mk, **ka))
        if profile in ("p1", "p2rho", "p2delay"):
            # Exp 1, reduced: one W1 configuration at W0's tuned (eps, beta) as a negative-result check;
            # W3 with estimated labels (kappa=1, gamma=0.5); oracle-label W3 rides along in the same pass.
            H.append(HeadSpec(f"{base}:W1", window="W1", **k))
            H.append(HeadSpec(f"{base}:W3est", prior="est", gamma=g, kappa=1.0, **k))
            H.append(HeadSpec(f"{base}:W3oracle", prior="oracle", gamma=g, kappa=1.0, **k))
        return H
    raise ValueError(profile)


def build_jobs(profile: str, tuned: Dict, seeds_override=None) -> List[Dict]:
    jobs = []
    def add(seed, phase, design, sig, tau_src, local, heads, delay=0, rho_s=0.25, K=10, nseg=80, **extra):
        # extra: job options added later (for example intervals=True); a key is stored only when it is given, so the
        # job signatures of folders written before the option existed do not change
        jobs.append(dict(profile=profile, seed=seed, phase=phase, design=design, sigma_eps=sig, tau_source=tau_src,
                         local=local, heads=heads, delay=delay, rho_s=rho_s, K=K, n_segments=nseg, fast_fit=True, **extra))
    if profile == "pilot":
        for seed in (seeds_override or VAL_SEEDS[:2]):
            for phase in ("reset", "random"):
                for sig in (0.05, 0.2):
                    for ts in ("oracle", "wcusum", "bocpd"):
                        add(seed, phase, "H", sig, ts, PS_LOCAL[ts], True)
                        add(seed, phase, "H", sig, ts, SHARED_LOCAL[ts], False)
                    add(seed, phase, "H", sig, "none", "BRPC-F", False)
    elif profile in ("tune", "tune2", "tune_eb", "tune_eb2"):
        sig = tuned.get("sigma_eps", 0.05)
        for seed in (seeds_override or VAL_SEEDS):
            for phase in ("reset", "random"):
                add(seed, phase, "H", sig, "oracle", PS_LOCAL["oracle"], True)
                if profile in ("tune2", "tune_eb", "tune_eb2"):
                    add(seed, phase, "H", sig, "wcusum", PS_LOCAL["wcusum"], True)
    elif profile in ("p1", "p2s1"):
        sig = tuned.get("sigma_eps", 0.05)
        for seed in (seeds_override or TEST_SEEDS):
            for phase in ("reset", "random"):
                for ts in ("oracle", "wcusum", "bocpd"):
                    add(seed, phase, "H", sig, ts, PS_LOCAL[ts], True)
                    add(seed, phase, "H", sig, ts, SHARED_LOCAL[ts], False)
                add(seed, phase, "H", sig, "none", "BRPC-F", False)
    elif profile == "p2s1b":
        sig = tuned.get("sigma_eps", 0.05)
        for seed in (seeds_override or TEST_SEEDS):
            for phase in ("reset", "random"):
                for ts in ("oracle", "wcusum", "bocpd"):
                    add(seed, phase, "H", sig, ts, PS_LOCAL[ts], True)
    elif profile == "p2s2b":
        sig = tuned.get("sigma_eps", 0.05)
        for seed in (seeds_override or TEST_SEEDS):
            for phase in ("reset", "random"):
                for ts in ("oracle", "wcusum", "bocpd"):
                    add(seed, phase, "H", sig, ts, PS_LOCAL[ts], True, intervals=True)
    elif profile == "yx":
        # the repository's sudden grid (batch size 20) and mixed setting, 5 seeds each, sigma_eps 0.2, no gate
        for ts in ("oracle", "wcusum", "bocpd"):
            for seed in (seeds_override or TEST_SEEDS[:5]):
                for L in YX_L:
                    for mag in YX_MAG:
                        add(seed, "na", "YX", 0.2, ts, PS_LOCAL[ts], True, K=4, nseg=4, intervals=True,
                            env="sudden", bs=20, L=L, mag=mag)
            for seed in (seeds_override or YX_MIXED_SEEDS):
                for jump in YX_JUMP:
                    add(seed, "na", "YX", 0.2, ts, PS_LOCAL[ts], True, K=3, nseg=3, intervals=True,
                        env="mixed", bs=20, total_T=600, drift=0.009, jump=jump)
    elif profile in ("p2tfS6", "p2tfS10", "p2tfHn"):
        # further official cells on the 30 test seeds: design S with batch size 6 / 10, design H without the gate
        sig = tuned.get("sigma_eps", 0.05)
        design, ex = dict(p2tfS6=("S", dict(sbs=6)), p2tfS10=("S", dict(sbs=10)), p2tfHn=("H", {}))[profile]
        for seed in (seeds_override or TEST_SEEDS):
            for phase in ("reset", "random"):
                for ts in ("oracle", "wcusum", "bocpd"):
                    add(seed, phase, design, sig, ts, PS_LOCAL[ts], True, intervals=True, **ex)
    elif profile in ("p2tv", "p2tfS", "p2tfH"):
        # p2tv: baseline only on the validation seeds, full coverage (S, batch 20) and mixed coverage with the gate
        #       (input of calib.recall.tune_theta_fuse);  p2tfS / p2tfH: the official runs on the 30 test seeds
        sig = tuned.get("sigma_eps", 0.05)
        cells = dict(p2tv=(("S", ""), ("H", GATE)), p2tfS=(("S", ""),), p2tfH=(("H", GATE),))[profile]
        for seed in (seeds_override or (VAL_SEEDS if profile == "p2tv" else TEST_SEEDS)):
            for design, g in cells:
                for phase in ("reset", "random"):
                    for ts in ("oracle", "wcusum", "bocpd"):
                        add(seed, phase, design, sig, ts, PS_LOCAL[ts] + g, True, intervals=True)
    elif profile == "yxc":
        # cyclic version of the repository's sudden environment: the four a2 values of the sudden grid recur in the
        # order 1, 2, 3, 4, 1, ... for YXC_CYCLES cycles; batches as in the original (size 20, whole of [0, 1])
        for ts in ("oracle", "wcusum", "bocpd"):
            for seed in (seeds_override or TEST_SEEDS[:5]):
                for L in (120, 200):
                    for mag in (1.0, 2.0, 3.0):
                        add(seed, "na", "YX", 0.2, ts, PS_LOCAL[ts], True, K=4, nseg=4 * YXC_CYCLES, intervals=True,
                            env="sudden_cyc", bs=20, L=L, mag=mag, cycles=YXC_CYCLES)
    elif profile == "p2t":
        # theta pilot: full coverage with batch size 20 and 6 (design S), mixed coverage (design H) without and
        # with the gate; 5 test seeds
        sig = tuned.get("sigma_eps", 0.05)
        for seed in (seeds_override or TEST_SEEDS[:5]):
            for design, g, bs in (("S", "", 20), ("S", "", 6), ("H", "", None), ("H", GATE, None)):
                for phase in ("reset", "random"):
                    for ts in ("oracle", "wcusum", "bocpd"):
                        ex = dict(sbs=bs) if bs not in (None, 20) else {}
                        add(seed, phase, design, sig, ts, PS_LOCAL[ts] + g, True, intervals=True, **ex)
    elif profile == "p2x":
        # coverage x gate: design H (full / half-interval batches) and S (every batch on [0, 1], size 20), each with
        # the plain and the gated local learner; 5 test seeds
        sig = tuned.get("sigma_eps", 0.05)
        for seed in (seeds_override or TEST_SEEDS[:5]):
            for design in ("H", "S"):
                for g in ("", GATE):
                    for phase in ("reset", "random"):
                        for ts in ("oracle", "wcusum", "bocpd"):
                            add(seed, phase, design, sig, ts, PS_LOCAL[ts] + g, True, intervals=True)
    elif profile == "p2gb":
        sig = tuned.get("sigma_eps", 0.05)
        for seed in (seeds_override or TEST_SEEDS[:5]):
            for phase in ("reset", "random"):
                for ts in ("oracle", "wcusum", "bocpd"):
                    add(seed, phase, "H", sig, ts, PS_LOCAL[ts] + GATE, True, intervals=True)
    elif profile == "p2g":
        sig = tuned.get("sigma_eps", 0.05)
        for seed in (seeds_override or TEST_SEEDS[:5]):
            for phase in ("reset", "random"):
                for ts in ("oracle", "wcusum", "bocpd"):
                    add(seed, phase, "H", sig, ts, PS_LOCAL[ts], True, intervals=True)
    elif profile == "p2w":
        # pilot on 5 test seeds; run it with --seeds 1000 1001 1002 1003 1004 into another folder to choose c
        sig = tuned.get("sigma_eps", 0.05)
        for seed in (seeds_override or TEST_SEEDS[:5]):
            for phase in ("reset", "random"):
                for ts in ("oracle", "wcusum", "bocpd"):
                    add(seed, phase, "H", sig, ts, PS_LOCAL[ts], True, intervals=True)
    elif profile == "p2s2d":
        # slow-drift scenario: the p2s2b jobs on streams with the same segment order, lengths, designs and noise
        # draws, in which every regime's a2 moves with global time (DRIFT_RATE per 1000 batches)
        sig = tuned.get("sigma_eps", 0.05)
        for seed in (seeds_override or TEST_SEEDS):
            for phase in ("reset", "random"):
                for ts in ("oracle", "wcusum", "bocpd"):
                    add(seed, phase, "H", sig, ts, PS_LOCAL[ts], True, intervals=True, drift=DRIFT_RATE)
    elif profile == "p2s2":
        sig = tuned.get("sigma_eps", 0.05)
        for seed in (seeds_override or TEST_SEEDS):
            for phase in ("reset", "random"):
                for ts in ("oracle", "wcusum", "bocpd"):
                    add(seed, phase, "H", sig, ts, PS_LOCAL[ts] + REFL, True)
                    add(seed, phase, "H", sig, ts, PS_LOCAL[ts], True)
    elif profile == "p2rho":
        sig = tuned.get("sigma_eps", 0.05)
        for seed in (seeds_override or TEST_SEEDS):
            for phase in ("reset", "random"):
                for rho in (0.0, 0.5, 1.0):
                    add(seed, phase, "H", sig, "oracle", PS_LOCAL["oracle"], True, rho_s=rho)
    elif profile == "p2delay":
        sig = tuned.get("sigma_eps", 0.05)
        for seed in (seeds_override or TEST_SEEDS):
            for phase in ("reset", "random"):
                for d in (1, 2):
                    add(seed, phase, "H", sig, "oracle", PS_LOCAL["oracle"], True, delay=d)
    elif profile == "p2S":
        sig = tuned.get("sigma_eps", 0.05)
        for seed in (seeds_override or TEST_SEEDS):
            for phase in ("reset", "random"):
                for ts in ("oracle", "wcusum", "bocpd"):
                    add(seed, phase, "S", sig, ts, PS_LOCAL[ts], True)
                    add(seed, phase, "S", sig, ts, SHARED_LOCAL[ts], False)
    elif profile == "p2sigma":
        for seed in (seeds_override or TEST_SEEDS):
            for phase in ("reset", "random"):
                for ts in ("oracle", "wcusum"):
                    add(seed, phase, "H", 0.2, ts, PS_LOCAL[ts], True)
                    add(seed, phase, "H", 0.2, ts, SHARED_LOCAL[ts], False)
    else:
        raise ValueError(profile)
    return jobs


WIDE_GRID = (1.1, 1.2, 1.3, 1.4, 1.5, 1.75, 2.0, 2.5)    # profile p2w: factors of the widened baseline
VAGUE_GRID = (1.5, 2.0, 3.0)                            # profile p2w: factors of the wide mixture component
P2W_THONLY_POS = 1 + len(WIDE_GRID) + len(VAGUE_GRID) + 4 + len(VAGUE_GRID) + 1   # list position of ":e0.45:thonly" in p2w (20)
YX_L = (80, 120, 200)                    # profile yx: segment lengths of the repository's sudden grid (observations)
YX_MAG = (0.5, 1.0, 2.0, 3.0, 5.0)       # profile yx: a2 jump sizes of the sudden grid
YX_JUMP = (0.28, 0.38)                   # profile yx: jump scales of the mixed setting
YX_MIXED_SEEDS = (101, 202, 303, 404, 505)   # the seeds of run_synthetic_mixed_thetaCmp
YXC_CYCLES = 5                           # profile yxc: number of cycles through the four regimes
DRIFT_RATE = 2.5      # profile p2s2d: a2 shift of every regime per 1000 batches of global time


def job_key(j: Dict) -> str:
    drift = f"_drift{j['drift']}" if j.get("drift") else ""      # only streams with drift carry it in the name
    if j.get("lam") is not None:                                  # only jobs run with --lam carry it in the name
        drift += f"_lam{j['lam']:g}"
    if j.get("sbs"):                                              # design S with another batch size
        drift += f"_bs{j['sbs']}"
    if j.get("env") == "sudden_cyc":
        drift += f"_suddencyc{j['cycles']}_bs{j['bs']}_L{j['L']}_mag{j['mag']:g}"
    if j.get("env") == "sudden":
        drift += f"_sudden_bs{j['bs']}_L{j['L']}_mag{j['mag']:g}"
    elif j.get("env") == "mixed":
        drift += f"_mixed_bs{j['bs']}_T{j['total_T']}_dr{j['drift']:g}_jump{j['jump']:g}"
    return (f"s{j['seed']}_{j['phase']}_{j['design']}_sig{j['sigma_eps']}_K{j['K']}_rho{j['rho_s']}_"
            f"{j['tau_source']}_d{j['delay']}{drift}_{j['local']}")


def _peak_rss_mb() -> float:
    """Peak resident memory of this worker process (MB); nan if it cannot be read."""
    try:
        if os.name == "nt":
            import ctypes
            from ctypes import wintypes

            class PMC(ctypes.Structure):
                _fields_ = [("cb", wintypes.DWORD), ("PageFaultCount", wintypes.DWORD),
                            ("PeakWorkingSetSize", ctypes.c_size_t), ("WorkingSetSize", ctypes.c_size_t),
                            ("QuotaPeakPagedPoolUsage", ctypes.c_size_t), ("QuotaPagedPoolUsage", ctypes.c_size_t),
                            ("QuotaPeakNonPagedPoolUsage", ctypes.c_size_t), ("QuotaNonPagedPoolUsage", ctypes.c_size_t),
                            ("PagefileUsage", ctypes.c_size_t), ("PeakPagefileUsage", ctypes.c_size_t)]

            pmc = PMC()
            pmc.cb = ctypes.sizeof(PMC)
            k32 = ctypes.WinDLL("kernel32", use_last_error=True)
            k32.GetCurrentProcess.restype = wintypes.HANDLE
            psapi = ctypes.WinDLL("psapi", use_last_error=True)
            psapi.GetProcessMemoryInfo.argtypes = [wintypes.HANDLE, ctypes.POINTER(PMC), wintypes.DWORD]
            if not psapi.GetProcessMemoryInfo(k32.GetCurrentProcess(), ctypes.byref(pmc), pmc.cb):
                return float("nan")
            return float(pmc.PeakWorkingSetSize) / 2 ** 20
        import resource
        return float(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss) / 1024.0
    except Exception:
        return float("nan")


def run_job(j: Dict, out_dir: str, tuned: Dict) -> str:
    import torch
    torch.set_num_threads(1)
    import pandas as pd
    from calib.recall.driver import PassConfig, run_pass
    from calib.recall.multiregime import MRConfig, make_stream, stream_summary
    from calib.recall import fastfit
    if j.get("fast_fit", True):
        fastfit.install()          # numerically equivalent hyperparameter fit (see calib/recall/fastfit.py)
    else:
        fastfit.uninstall()
    fastfit.STATS.update(calls=0, fallbacks=0)
    key = job_key(j)
    od = Path(out_dir)
    heads = heads_for(j["profile"], j["tau_source"], tuned, j["local"]) if j["heads"] and j["tau_source"] != "none" else []
    sig = _job_signature(j, heads)
    meta_path = od / "meta" / f"{key}.json"
    redo = ""
    if meta_path.exists():
        # resume: a finished job is skipped only if it was run with exactly this configuration
        try:
            done = json.loads(meta_path.read_text())
            same = done.get("signature") == sig and all((od / sub / f"{key}.csv.gz").exists() for sub in ("raw", "retr", "labels"))
        except Exception:
            same = False
        if same:
            return f"skip {key}"
        redo = " (redone: stored configuration differs or files incomplete)"
    t0 = time.time()
    try:
        devnull = open(os.devnull, "w")
        old = sys.stdout
        sys.stdout = devnull      # repository code prints a lot
        try:
            if j.get("env"):
                from calib.recall.yx_streams import make_yx_stream
                st = make_yx_stream(j["env"], j["seed"], **{k: j[k] for k in ("bs", "L", "mag", "total_T", "drift", "jump", "cycles") if k in j})
            else:
              st = make_stream(j["seed"], MRConfig(K=j["K"], rho_s=j["rho_s"], phase_mode=j["phase"], design=j["design"],
                                                   n_segments=j["n_segments"], drift=float(j.get("drift", 0.0)),
                                                   **({"batch_size": int(j["sbs"])} if j.get("sbs") else {}),
                                                   lam=float(j["lam"]) if j.get("lam") is not None else 1.0))
            tau_src = j["tau_source"] if j["delay"] == 0 else f"delayed{j['delay']}"
            pc = PassConfig(local_method=j["local"], sigma_eps=j["sigma_eps"], tau_source=tau_src, delay=j["delay"],
                            share_learners=bool(j.get("share_learners", True)), intervals=bool(j.get("intervals", False)))
            rows, retr, labs, meta = run_pass(st, pc, heads, seed=j["seed"])
        finally:
            sys.stdout = old
            devnull.close()
        fac = dict(phase=j["phase"], design=j["design"], rho_s=j["rho_s"], K=j["K"], delay=j["delay"])
        if j.get("sbs"):
            fac["sbs"] = j["sbs"]
        if j.get("env"):
            fac.update({k: j[k] for k in ("env", "bs", "L", "mag", "total_T", "jump", "cycles") if k in j})
        if j.get("drift"):
            fac["drift"] = j["drift"]
        if j.get("lam") is not None:
            fac["lam"] = j["lam"]
        pfdiag = meta.pop("pfdiag", None)          # particle heads only (opt-in): diagnostics rows, a file of their own
        for sub, data in (("raw", rows), ("retr", retr), ("labels", labs)) + ((("pfdiag", pfdiag),) if pfdiag is not None else ()):
            (od / sub).mkdir(parents=True, exist_ok=True)
            df = pd.DataFrame(data)
            for k, v in fac.items():
                df[k] = v
            df["seed"] = j["seed"]; df["sigma_eps"] = j["sigma_eps"]; df["tau_source"] = tau_src; df["local"] = j["local"]
            tmp = od / sub / f"{key}.tmp.csv.gz"          # write, then rename: a crash never leaves a half file
            df.to_csv(tmp, index=False)
            os.replace(tmp, od / sub / f"{key}.csv.gz")
        meta.update(job=j, key=key, wall=time.time() - t0, stream=stream_summary(st),
                    heads=[asdict(h) for h in heads], fast_fit=dict(fastfit.STATS, on=bool(j.get("fast_fit", True))),
                    peak_rss_mb=_peak_rss_mb(), signature=sig, finished=time.strftime("%Y-%m-%d %H:%M:%S"))
        (od / "meta").mkdir(parents=True, exist_ok=True)
        tmp = od / "meta" / f"{key}.json.tmp"             # the meta file is written last and marks the job as finished
        tmp.write_text(json.dumps(meta, default=str, indent=1))
        os.replace(tmp, meta_path)
        err = od / "errors" / f"{key}.txt"
        if err.exists():
            err.unlink()
        return f"done {key} {time.time() - t0:.0f}s{redo}"
    except Exception:
        (od / "errors").mkdir(parents=True, exist_ok=True)
        (od / "errors" / f"{key}.txt").write_text(traceback.format_exc())
        return f"ERROR {key}"


# options added after P1, with their defaults: one group per round of additions
_LATER_HEAD_FIELDS = [dict(cont="R1", spawn="label", k_e=3, ctrl="none"),      # P2 step 1
                      dict(pool_w="last"),                                      # P2 step 2
                      dict(pick="dist", rng_index=None),                        # P2 step 2, random-history control
                      dict(widen=1.0, vague="none", vague_head="", pi_vague=0.5),   # pilot: widened / vague component
                      dict(borrow="both"),                                      # pilot: theta x delta ablation
                      dict(pf_gate="none"),                                     # follow-up: gated theta reweighting
                      dict(th_fuse="none", tf_q=0.02, tf_wflat=0.1),
                      dict(tf_h=0.1), dict(tf_fc="post"),          # theta pilot: fused theta
                      dict(tf_rep="grid", tf_M=0, tf_pseed=0)]     # particle side experiment


def _head_sig(h) -> Dict:
    """A head's settings for the job signature.  A group of options added after P1 is left out while all
    of them have their default values, so folders written before those options existed still count as
    finished."""
    d = asdict(h)
    for grp in _LATER_HEAD_FIELDS:
        if all(d.get(k) == v for k, v in grp.items()):
            for k in grp:
                d.pop(k, None)
    return d


def _job_signature(j: Dict, heads) -> Dict:
    """What determines a job's numbers: its factors, its heads and the code switches (JSON round-tripped)."""
    return json.loads(json.dumps(dict(job=j, heads=[_head_sig(h) for h in heads]), default=str, sort_keys=True))


def _git_state() -> Dict:
    import subprocess
    try:
        root = Path(__file__).resolve().parent.parent
        head = subprocess.run(["git", "rev-parse", "HEAD"], cwd=root, capture_output=True, text=True, timeout=20).stdout.strip()
        dirty = subprocess.run(["git", "status", "--porcelain", "--untracked-files=no"], cwd=root, capture_output=True, text=True,
                               timeout=20).stdout.strip()
        return dict(commit=head, uncommitted_changes=bool(dirty))
    except Exception:
        return dict(commit=None, uncommitted_changes=None)


def _git_label(g) -> str:
    """A recorded git state in words: the short commit, "+ uncommitted changes" when the tree was not clean."""
    g = g or {}
    return str(g["commit"])[:7] + (" + uncommitted changes" if g.get("uncommitted_changes") else "") if g.get("commit") else "unknown"


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--profile", required=True)
    ap.add_argument("--workers", type=int, default=8)
    ap.add_argument("--out_dir", default=None)
    ap.add_argument("--tuned", default=None, help="json with eps, beta, m, (alpha, pi_start, eta, gamma, sigma_eps)")
    ap.add_argument("--seeds", type=int, nargs="*", default=None)
    ap.add_argument("--limit", type=int, default=None)
    ap.add_argument("--no_fast_fit", action="store_true",
                    help="use the repository's gpytorch hyperparameter fit instead of the equivalent fast fit")
    ap.add_argument("--no_share_learners", action="store_true",
                    help="give every head its own recalled learner even when two heads search identically")
    ap.add_argument("--lam", type=float, default=None,
                    help="discrepancy strength of the streams (MRConfig.lam, 0 <= lam <= 1); default: not set, original streams")
    ap.add_argument("--allow_config_change", action="store_true",
                    help="resume into a folder whose manifest has a different configuration (changed jobs are redone)")
    a = ap.parse_args(argv)
    # one thread per worker: the per-batch matrices are tiny, so parallelism comes from running streams side by side
    for k in ("OMP_NUM_THREADS", "MKL_NUM_THREADS", "OPENBLAS_NUM_THREADS", "NUMEXPR_NUM_THREADS"):
        os.environ.setdefault(k, "1")
    tuned = json.loads(Path(a.tuned).read_text()) if a.tuned else {}
    out_dir = a.out_dir or f"figs/recall/{a.profile}"
    jobs = build_jobs(a.profile, tuned, a.seeds)
    for j in jobs:
        j["fast_fit"] = not a.no_fast_fit
        j["share_learners"] = not a.no_share_learners
        if a.lam is not None:
            j["lam"] = float(a.lam)
    # B- passes are the slowest; start them first
    jobs.sort(key=lambda j: (j["tau_source"] != "bocpd", not j["heads"]))
    if a.limit:
        jobs = jobs[: a.limit]
    Path(out_dir).mkdir(parents=True, exist_ok=True)
    # ---- run manifest: the exact configuration, checked on every resume
    man_path = Path(out_dir) / "profile.json"
    config = json.loads(json.dumps(dict(profile=a.profile, tuned=tuned, seeds=a.seeds, limit=a.limit,
                                        fast_fit=not a.no_fast_fit, share_learners=not a.no_share_learners)))
    if a.lam is not None:
        config["lam"] = float(a.lam)
    launch = dict(time=time.strftime("%Y-%m-%d %H:%M:%S"), argv=sys.argv, workers=a.workers, git=_git_state())
    manifest = dict(config, n_jobs=len(jobs), job_keys=[job_key(j) for j in jobs], launches=[launch])
    if man_path.exists():
        try:
            prev = json.loads(man_path.read_text())
        except Exception:
            prev = {}
        prev_cfg = {k: prev.get(k) for k in config}
        if prev.get("launches") and prev_cfg != config and not a.allow_config_change:
            diff = [k for k in config if prev_cfg.get(k) != config[k]]
            print(f"REFUSING TO RESUME: {man_path} was created with a different configuration (differs in: {diff}).\n"
                  f"Use another --out_dir, or pass --allow_config_change to redo the affected jobs here.", flush=True)
            return 2
        manifest["launches"] = list(prev.get("launches", [])) + [launch]
    tmp = man_path.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(manifest, indent=1))
    os.replace(tmp, man_path)
    n_done = sum((Path(out_dir) / "meta" / f"{job_key(j)}.json").exists() for j in jobs)
    print(f"{len(jobs)} jobs -> {out_dir} ({n_done} already have results; finished jobs are skipped)", flush=True)
    # a finished job is skipped by its configuration alone, never rerun for a change of the code: say so when an earlier
    # launch recorded another git state than this one (another commit, or uncommitted changes then or now)
    cur = launch["git"]
    odd = [g for g in (la.get("git") or {} for la in manifest["launches"][:-1])
           if g.get("commit") != cur.get("commit") or g.get("uncommitted_changes") or cur.get("uncommitted_changes")]
    if n_done and odd:
        print(f"WARNING: finished jobs are skipped ({n_done}); they were written by code version {', '.join(dict.fromkeys(_git_label(g) for g in odd))} "
              f"(earlier launches), the current one is {_git_label(cur)}.  If run-time code changed in between, use a new --out_dir.", flush=True)
    t0 = time.time()
    if a.workers <= 1:
        for i, j in enumerate(jobs):
            print(f"[{i + 1}/{len(jobs)}] {run_job(j, out_dir, tuned)}", flush=True)
    else:
        from concurrent.futures import ProcessPoolExecutor, as_completed
        with ProcessPoolExecutor(max_workers=a.workers) as ex:
            futs = [ex.submit(run_job, j, out_dir, tuned) for j in jobs]
            for i, f in enumerate(as_completed(futs)):
                print(f"[{i + 1}/{len(jobs)}] {f.result()} (elapsed {time.time() - t0:.0f}s)", flush=True)
    print(f"all done in {time.time() - t0:.0f}s", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
