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

Version v4o (retrieval diagnostics of the particle fused head; its oracle heads are diagnostic oracles that read the
simulation's true regime quantities, calib/recall/oracle.py; docs/notes/recall_versions.md):

    python -m calib.run_recall_multiregime --profile p4oS6 --workers 6        # also p4oS, p4oH, p4oHn
    python -m calib.recall.summarize_v4o --cells S6=figs/recall/s02/v4o/S6 S=figs/recall/s02/v4o/S \
        H=figs/recall/s02/v4o/H Hn=figs/recall/s02/v4o/Hn --out figs/recall/s02/v4o/summary

Version v4.2 full (the coverage gate set per head, HeadSpec.tf_kappa: the heads under no gate, kappa = 4 and the binary
gate in one pass on one stream; six cells: local learner without the gate (H, P), with the binary gate (Hg, Pg) and with
the tempered gate kappa = 4 (Hk, Pk); P: every batch partial; workdoc section "v4.2 full"):

    conda run -n BRPC python -m calib.run_recall_multiregime --profile p42H --workers 6   # then p42Hg, p42Hk, p42P, p42Pg, p42Pk
    conda run -n BRPC python -m calib.recall.summarize_v42 --cells H=figs/recall/s02/v4.2/full/H \
        Hg=figs/recall/s02/v4.2/full/Hg Hk=figs/recall/s02/v4.2/full/Hk P=figs/recall/s02/v4.2/full/P \
        Pg=figs/recall/s02/v4.2/full/Pg Pk=figs/recall/s02/v4.2/full/Pk --out figs/recall/s02/v4.2/full/summary

  Runner: --profile (required); optional --workers (8), --seeds (P42_SEEDS: 10 11 12), --out_dir
  (figs/recall/s02/v4.2/full/<cell>), --tuned (figs/recall/s02/v4.1/tuned_v41a.json), --limit N (the first N jobs),
  --no_fast_fit, --no_share_learners, --lam (MRConfig.lam; key suffix _lam<lam>), --allow_config_change.  Summary:
  --cells name=folder ... and --out (required); optional --workers (4), --allow_incomplete.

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
    if profile in ("p2tfS", "p2tfH", "p2tfS6", "p2tfS10", "p2tfHn", "yxc", "yxc2"):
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
        if isinstance(pf, dict) or pf is True:
            # (a block, even an empty one {}, or true switches the particle heads on with the defaults below; an empty
            # block was read as off before; absent, null or false: off)
            pf = pf if isinstance(pf, dict) else {}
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
    if profile in P4_PROFILES:
        return heads_v4(profile, base, tuned, local)
    if profile in P4O_PROFILES:
        return heads_v4o(profile, base, tuned, local)
    if profile in P41A_PROFILES:                     # version v4.1a
        return heads_v41a(profile, base, tuned, local)
    if profile in P42_PROFILES:                      # version v4.2 full
        return heads_v42(profile, base, tuned, local)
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


# ---------------------------------------------------------------------------------------------------- version v4
# Version v4 (docs/notes/recall_versions.md): the method of Soft_Recall_BRPC_new.tex with the particle fused theta as
# the base, plus the Phase 1 diagnostics.  Profiles p4<cell>: cell -> (design, gate suffix of the local learner,
# design-S batch size (None = 20), recurrence rate (None = the original streams)).  Default output folder
# figs/recall/s02/v4/<cell>, default tuned file figs/recall/s02/v4/tuned_v4.json, default seeds P4_SEEDS.
P4_CELLS = {"S6": ("S", "", 6, None), "S": ("S", "", None, None), "H": ("H", GATE, None, None), "Hn": ("H", "", None, None),
            "S6r0": ("S", "", 6, 0.0), "S6r25": ("S", "", 6, 0.25), "S6r50": ("S", "", 6, 0.5),
            "Hr0": ("H", GATE, None, 0.0), "Hr25": ("H", GATE, None, 0.25), "Hr50": ("H", GATE, None, 0.5)}
P4_PROFILES = {"p4" + c: c for c in P4_CELLS}
P4_SEEDS = (10, 11, 12, 13, 14)
P4_OUT = "figs/recall/s02/v4"
P4_TUNED = "figs/recall/s02/v4/tuned_v4.json"
# head groups of a v4 job (tuned["tf"]["v4"]["groups"] selects; all by default):
#   base  :off, :e0.45[:M1] (borrowing without fusion), :e0.45:tfp[:M1] (theta and delta from history = the method),
#         :e0.45:tfpflat[:M1] (flat theta prior, delta borrowed)
#   abl   :e0.45:tfp:dfresh[:M1] (theta prior from history, delta not borrowed), :e0.45:tfpflat:dfresh[:M1] (neither,
#         after a match), :tfploc[:M1] (neither, at every batch: the fused estimator without history)
#   qw    :e0.45:tfp:quni[:M1], :e0.45:tfp:qtop1[:M1] (retrieval weights uniform / top-1 on the retained set)
#   obs   :e0.45:tfp:dobs[:M1] (observed-input distance for partial batches; design H only: in design S every batch
#         covers [0, 1] and the head equals :e0.45:tfp)
#   grid  the same 2 x 2 with the grid posterior: :e0.45:tf[:M1], :e0.45:tfflat[:M1], :e0.45:tf:dfresh[:M1],
#         :e0.45:tfflat:dfresh[:M1], :tfloc[:M1] (off by default)
P4_GROUPS = ("base", "abl", "qw", "obs")


def heads_v4(profile: str, base: str, tuned: Dict, local: str):
    """Heads of a v4 job (see P4_GROUPS).  Random streams: the base heads keep the positions of the p2tf* runs
    (:e0.45 at 10/11, :tf 40/41, :tfflat 42/43, :tfp 60/61, :tfpflat 62/63, so they reproduce those runs' numbers on
    the same streams).  Common random numbers: every variant uses the positions of the head it is compared with
    (dfresh, quni, qtop1, dobs of :tfp at 60/61; :tfpflat:dfresh at 62/63; grid: :tf:dfresh at 40/41,
    :tfflat:dfresh at 42/43), so a paired difference holds the effect of the factor without the Monte Carlo noise of
    other draws (the theta of a hard particle head never reads its discrepancy: there thonly and both, neither and
    donly have the same theta in every row; in the grid group the theta draws come from the torch generator after the
    borrowed discrepancy's labels, so there theta is close, not identical).  Each head still has its own generator objects (driver.Head: TorchRNG and pf_rng are created
    per head), so equal positions give equal sequences and no head consumes another's numbers.  The heads without
    history have no reference with the same draws: :tfploc 84/85, :tfloc 104/105."""
    from calib.recall.driver import HeadSpec
    if local.endswith(GATE):
        base = base + GATE
    design = P4_CELLS[P4_PROFILES[profile]][0]
    mk = dict(mix="M1", alpha=tuned.get("alpha", 0.05), pi_start=tuned.get("pi_start", "half"))
    mh = dict(mk, pi_start="half")            # tf_on="always": no search distance, the M1 start weight is 1/2
    alt = [a for a in tuned.get("alt", []) if a["name"] == "e0.45"][0]
    pos = 10 + 5 * [a["name"] for a in tuned["alt"]].index("e0.45")
    ks = dict(eps=alt["eps"], beta=alt["beta"], m=alt["m"])
    tf = tuned["tf"]
    tk = dict(tf_q=float(tf["q"]), tf_h=float(tf["h"]), tf_wflat=float(tf["wflat"]), tf_fc=str(tf.get("fc", "post")))
    if tk["tf_fc"] != "pred":
        raise ValueError("v4 profiles: tuned['tf']['fc'] must be 'pred'")
    pf = tf.get("particle") if isinstance(tf.get("particle"), dict) else {}
    kp = dict(tk, tf_rep="particle", tf_M=int(pf.get("M", 0)))
    r0 = int(pf.get("rng_index", 60))
    groups = tuple((tf.get("v4") or {}).get("groups", P4_GROUPS))
    bad = [g for g in groups if g not in ("base", "abl", "qw", "obs", "grid")]
    if bad:
        raise ValueError(f"tuned['tf']['v4']['groups']: unknown {bad}")
    H = [HeadSpec(f"{base}:off", disabled=True)]

    def pair(name, ri, m1=mk, **kw):
        H.append(HeadSpec(name, rng_index=ri, **kw))
        H.append(HeadSpec(f"{name}:M1", rng_index=ri + 1, **kw, **m1))
    if "base" in groups:
        pair(f"{base}:e0.45", pos, **ks)
        pair(f"{base}:e0.45:tfp", r0, th_fuse="hist", **kp, **ks)
        pair(f"{base}:e0.45:tfpflat", r0 + 2, th_fuse="flat", **kp, **ks)
    if "abl" in groups:
        pair(f"{base}:e0.45:tfp:dfresh", r0, th_fuse="hist", tf_delta="fresh", **kp, **ks)
        pair(f"{base}:e0.45:tfpflat:dfresh", r0 + 2, th_fuse="flat", tf_delta="fresh", **kp, **ks)
        pair(f"{base}:tfploc", 84, m1=mh, th_fuse="flat", tf_delta="fresh", tf_on="always", **kp, **ks)
    if "qw" in groups:
        pair(f"{base}:e0.45:tfp:quni", r0, th_fuse="hist", qw="uniform", **kp, **ks)
        pair(f"{base}:e0.45:tfp:qtop1", r0, th_fuse="hist", qw="top1", **kp, **ks)
    if "obs" in groups and design == "H":
        pair(f"{base}:e0.45:tfp:dobs", r0, th_fuse="hist", dist="obs", **kp, **ks)
    if "grid" in groups:
        pair(f"{base}:e0.45:tf", 40, th_fuse="hist", **tk, **ks)
        pair(f"{base}:e0.45:tfflat", 42, th_fuse="flat", **tk, **ks)
        pair(f"{base}:e0.45:tf:dfresh", 40, th_fuse="hist", tf_delta="fresh", **tk, **ks)
        pair(f"{base}:e0.45:tfflat:dfresh", 42, th_fuse="flat", tf_delta="fresh", **tk, **ks)
        pair(f"{base}:tfloc", 104, m1=mh, th_fuse="flat", tf_delta="fresh", tf_on="always", **tk, **ks)
    return H


# ---------------------------------------------------------------------------------------------------- version v4o
# Version v4o (docs/notes/recall_versions.md): retrieval diagnostics of the particle fused head (calib/recall/oracle.py).
# Profiles p4o<cell>, with the cells of the v4 profiles of the same name (P4_CELLS); every job with the oracle
# diagnostics columns (PassConfig.oracle_diag).  Default output folder figs/recall/s02/v4o/<cell>, default tuned file
# figs/recall/s02/v4o/tuned_v4o.json, default seeds P4_SEEDS.
P4O_CELLS = ("S6", "S", "H", "Hn")
P4O_PROFILES = {"p4o" + c: c for c in P4O_CELLS}
P4O_OUT = "figs/recall/s02/v4o"
P4O_TUNED = "figs/recall/s02/v4o/tuned_v4o.json"
# head groups of a v4o job (tuned["tf"]["v4o"]["groups"] selects; all by default):
#   base    :off, :e0.45:tfp[:M1] (the method: response retrieval; the reference), :e0.45:tfpflat[:M1] (flat theta prior)
#   oracle  DIAGNOSTIC ORACLES (their retrieval reads the true regime quantities):  :e0.45:tfp:oth[:M1] (theta prior from
#           the true-theta retrieval), :e0.45:tfp:odl[:M1] (discrepancy from the true-discrepancy retrieval),
#           :e0.45:tfp:oth:odl[:M1] (both), :e0.45:tfp:oth:top1[:M1], :e0.45:tfp:odl:top1[:M1] (the nearest entrance alone)
#   ctrl    controls without truth: :e0.45:tfp:rnd[:M1] (theta prior from k_t entrances drawn at random), :e0.45:tfp:hall[:M1]
#           (theta prior from all candidate entrances), :e0.45:tfp:wend[:M1] (window-end prior)
P4O_GROUPS = ("base", "oracle", "ctrl")


def heads_v4o(profile: str, base: str, tuned: Dict, local: str):
    """Heads of a v4o job (see P4O_GROUPS).  The base heads are those of the v4 job of the same cell on the same random
    positions (:tfp 60/61, :tfpflat 62/63), so they reproduce its numbers.  Common random numbers: every oracle and
    control head uses the positions of the reference :e0.45:tfp (60/61); its search, decisions and M1 start weight are
    the reference's (response rule), only the entrance sets of the theta prior / discrepancy (or, :wend, the prior's
    batches) differ, and its draws stay in step with the reference's (the random selection of :rnd has a generator of
    its own, driver: Head.sel_rng)."""
    from calib.recall.driver import HeadSpec
    if local.endswith(GATE):
        base = base + GATE
    mk = dict(mix="M1", alpha=tuned.get("alpha", 0.05), pi_start=tuned.get("pi_start", "half"))
    alt = [a for a in tuned.get("alt", []) if a["name"] == "e0.45"][0]
    ks = dict(eps=alt["eps"], beta=alt["beta"], m=alt["m"])
    tf = tuned["tf"]
    tk = dict(tf_q=float(tf["q"]), tf_h=float(tf["h"]), tf_wflat=float(tf["wflat"]), tf_fc=str(tf.get("fc", "post")))
    if tk["tf_fc"] != "pred":
        raise ValueError("v4o profiles: tuned['tf']['fc'] must be 'pred'")
    pf = tf.get("particle") if isinstance(tf.get("particle"), dict) else {}
    kp = dict(tk, tf_rep="particle", tf_M=int(pf.get("M", 0)))
    r0 = int(pf.get("rng_index", 60))
    groups = tuple((tf.get("v4o") or {}).get("groups", P4O_GROUPS))
    bad = [g for g in groups if g not in P4O_GROUPS]
    if bad:
        raise ValueError(f"tuned['tf']['v4o']['groups']: unknown {bad}")
    H = [HeadSpec(f"{base}:off", disabled=True)]

    def pair(name, ri, **kw):
        H.append(HeadSpec(name, rng_index=ri, **kw))
        H.append(HeadSpec(f"{name}:M1", rng_index=ri + 1, **kw, **mk))
    ref = f"{base}:e0.45:tfp"
    hk = dict(th_fuse="hist", **kp, **ks)
    if "base" in groups:
        pair(ref, r0, **hk)
        pair(f"{base}:e0.45:tfpflat", r0 + 2, th_fuse="flat", **kp, **ks)
    if "oracle" in groups:
        pair(f"{ref}:oth", r0, oracle=True, ret_theta="otheta", **hk)
        pair(f"{ref}:odl", r0, oracle=True, ret_delta="odelta", **hk)
        pair(f"{ref}:oth:odl", r0, oracle=True, ret_theta="otheta", ret_delta="odelta", **hk)
        pair(f"{ref}:oth:top1", r0, oracle=True, ret_theta="otheta", ret_sel="top1", **hk)
        pair(f"{ref}:odl:top1", r0, oracle=True, ret_delta="odelta", ret_sel="top1", **hk)
    if "ctrl" in groups:
        pair(f"{ref}:rnd", r0, ret_theta="random", **hk)
        pair(f"{ref}:hall", r0, ret_theta="all", **hk)
        pair(f"{ref}:wend", r0, tf_prior="end", **hk)
    return H


# ---------------------------------------------------------------------------------------------------- version v4.1a
# Version v4.1a (docs/notes/recall_versions.md, workdoc section "v4.1a"): controls of the particle fused head that replace
# more than the theta prior's source (no head reads the truth).  Profiles p41a<cell>, with the cells of the v4o profiles
# of the same name (P4_CELLS); jobs as p4o<cell> (intervals, theta_ci, seg_diag, oracle_diag), version "v4.1a".  Default
# output folder figs/recall/s02/v4.1/a/<cell>, default tuned file figs/recall/s02/v4.1/tuned_v41a.json (no new tuned
# value), default seeds P4_SEEDS.
P41A_CELLS = ("S6", "S", "H", "Hn")
P41A_PROFILES = {"p41a" + c: c for c in P41A_CELLS}
P41A_OUT = "figs/recall/s02/v4.1/a"
P41A_TUNED = "figs/recall/s02/v4.1/tuned_v41a.json"
P41A_DL_CAP = 32        # discrepancy donors of :hall2 / :hallA: at most this many (a uniform random subset of all candidates;
                        # = HeadSpec.max_ent, the method's top-k cap); their theta prior keeps every candidate
P41A_HALLA_RI = 4       # :hallA / :hallA:M1 on the random positions r0 + 4 / r0 + 5 (64/65), their own (no other head of a
                        # p41a job uses them; the other heads keep the positions of the p4o / p4 jobs)


def heads_v41a(profile: str, base: str, tuned: Dict, local: str):
    """Heads of a v4.1a job.  Base heads with the specs and random positions of the p4o job of the same cell (:off,
    :e0.45:tfp[:M1] = ref at 60/61, :e0.45:tfpflat[:M1] at 62/63, the theta-only controls :e0.45:tfp:rnd[:M1] and
    :e0.45:tfp:hall[:M1] at 60/61) and of the p4 job (:tfploc[:M1], improved local, 84/85), so they reproduce those
    jobs' numbers.  New heads (each with its :M1 twin; at 60/61, common random numbers with ref, but hallA):
      :e0.45:tfp:rnd2    theta prior AND discrepancy from the same k_t entrances drawn uniformly without replacement among
                         all candidates (equal weights; the selection generator of :rnd, so the same entrances as :rnd);
      :e0.45:tfp:hall2   theta prior from all candidates, discrepancy from all candidates (at most P41A_DL_CAP, a uniform
                         random subset), equal weights;
      :e0.45:tfp:hallA   as :hall2 at every search step with candidates (ret_on="cand"): no response distance anywhere
                         (its sets in the order of the entrance index), M1 start weight 1/2 (as :tfploc:M1); random
                         positions of its own, r0 + P41A_HALLA_RI and the next (64/65: it draws at more steps than ref,
                         so on ref's positions its draws would be ref's, shifted);
      :e0.45:tfp:top1th  theta prior from the response-nearest entrance alone (weight 1), discrepancy from the response
                         rule's retained set with its weights.
    Trigger and k_t of rnd2, hall2, top1th: the response rule's; M1 start weight: the reference's rule."""
    from calib.recall.driver import HeadSpec
    if local.endswith(GATE):
        base = base + GATE
    mk = dict(mix="M1", alpha=tuned.get("alpha", 0.05), pi_start=tuned.get("pi_start", "half"))
    mh = dict(mk, pi_start="half")            # no search distance: the M1 start weight is 1/2
    alt = [a for a in tuned.get("alt", []) if a["name"] == "e0.45"][0]
    ks = dict(eps=alt["eps"], beta=alt["beta"], m=alt["m"])
    tf = tuned["tf"]
    tk = dict(tf_q=float(tf["q"]), tf_h=float(tf["h"]), tf_wflat=float(tf["wflat"]), tf_fc=str(tf.get("fc", "post")))
    if tk["tf_fc"] != "pred":
        raise ValueError("v4.1a profiles: tuned['tf']['fc'] must be 'pred'")
    pf = tf.get("particle") if isinstance(tf.get("particle"), dict) else {}
    kp = dict(tk, tf_rep="particle", tf_M=int(pf.get("M", 0)))
    r0 = int(pf.get("rng_index", 60))
    H = [HeadSpec(f"{base}:off", disabled=True)]

    def pair(name, ri, m1=mk, **kw):
        H.append(HeadSpec(name, rng_index=ri, **kw))
        H.append(HeadSpec(f"{name}:M1", rng_index=ri + 1, **kw, **m1))
    ref = f"{base}:e0.45:tfp"
    hk = dict(th_fuse="hist", **kp, **ks)
    pair(ref, r0, **hk)                                                      # base heads of p4o<cell>
    pair(f"{base}:e0.45:tfpflat", r0 + 2, th_fuse="flat", **kp, **ks)
    pair(f"{ref}:rnd", r0, ret_theta="random", **hk)                         # theta-only controls of p4o<cell>
    pair(f"{ref}:hall", r0, ret_theta="all", **hk)
    pair(f"{base}:tfploc", 84, m1=mh, th_fuse="flat", tf_delta="fresh", tf_on="always", **kp, **ks)   # improved local (p4)
    pair(f"{ref}:rnd2", r0, ret_theta="random", ret_delta="same", **hk)
    pair(f"{ref}:hall2", r0, ret_theta="all", ret_delta="same", dl_cap=P41A_DL_CAP, **hk)
    ra = r0 + P41A_HALLA_RI                                                   # hallA: random positions of its own
    if {ra, ra + 1} & {r0, r0 + 1, r0 + 2, r0 + 3, 84, 85}:
        raise ValueError(f"v4.1a profiles: hallA's random positions {ra}, {ra + 1} are taken by another head")
    pair(f"{ref}:hallA", ra, m1=mh, ret_theta="all", ret_delta="same", dl_cap=P41A_DL_CAP, ret_on="cand", **hk)
    pair(f"{ref}:top1th", r0, ret_theta="top1", **hk)
    return H
# ---------------------------------------------------------------------------------------------------- end of v4.1a block


# ---------------------------------------------------------------------------------------------------- version v4.2 full
# Version v4.2 full (docs/notes/recall_versions.md, workdoc section "v4.2 full"): the coverage gate of the particle fused
# head's theta likelihood set per head (HeadSpec.tf_kappa), so that the reference and its controls run under the gate
# settings no gate (kappa = 0), tempered (kappa = 4) and binary gate (kappa = inf) in one pass on the same stream, with
# one local learner and common random numbers: the change points, the archive and the borrowed discrepancy are common to
# every gate setting of a job.  The gate of the local learner is that of the cell: profiles p42<cell>, cell = design
# (H: design H; P: design H with every batch partial, MRConfig.partial_share = 1, job field and key suffix "_ps1") +
# local gate ("": none; "g": the binary gate, method suffix -Gate, as p41aH; "k": the tempered gate with kappa =
# P42_LOCAL_KAPPA, method suffix -Gk4, calib/recall/local.py).  The method under gate setting K is head <type>@K in the
# cell whose local learner has the same gate (summarize_v42, method level).  Design S6 is left out: its
# batches always reach the four quarters of [0, 1] (6 stratified inputs), so alpha_t = 1 for every batch and every kappa
# gives the same numbers (checked in test_recall_v42f).  Jobs: seeds P42_SEEDS unless --seeds, phases reset and random,
# tau sources oracle, wcusum and bocpd, intervals, theta_ci and seg_diag (no oracle_diag: the tables read no oracle
# column), version "v4.2 full".  Default output folder figs/recall/s02/v4.2/full/<cell>, default tuned file
# figs/recall/s02/v4.1/tuned_v41a.json (no new tuned value; the kappa values are fixed a priori, those of the v4.2
# screen).
P42_LOCAL_KAPPA = 4.0                   # the tempered gate of the local learner in the cells Hk and Pk: suffix -Gk4
P42_CELLS = {"H": (None, ""), "Hg": (None, GATE), "Hk": (None, "-Gk4"),     # cell -> (MRConfig.partial_share of its
             "P": (1.0, ""), "Pg": (1.0, GATE), "Pk": (1.0, "-Gk4")}        # design H streams, local method suffix)
P42_PROFILES = {"p42" + c: c for c in P42_CELLS}
P42_OUT = "figs/recall/s02/v4.2/full"
P42_TUNED = P41A_TUNED
P42_SEEDS = (10, 11, 12)
P42_VERSION = "v4.2 full"
P42_GATES = (0.0, 4.0, float("inf"))    # gate settings of every head type: no gate, tempered (kappa = 4), binary gate
P42_REF_KAPPAS = (2.0, 8.0)             # further kappa values of the reference (and its M1 twin) alone


def heads_v42(profile: str, base: str, tuned: Dict, local: str):
    """Heads of a v4.2 full job.  For each gate setting g in P42_GATES (name suffix theta_fuse_pf.kappa_tag(g): k0, k4,
    kinf): the improved local :tfploc:<g>, the flat-prior head :e0.45:tfpflat:<g>, the reference :e0.45:tfp:<g> with its
    M1 twin :e0.45:tfp:<g>:M1, and the all-history control :e0.45:tfp:hall:<g> (theta prior from all candidates,
    discrepancy from the response set; the cheapest all-history control of p41a), each with the spec of the p41a head of
    its type and tf_kappa = g; then the reference and its M1 twin at the kappa values P42_REF_KAPPAS.  Random positions:
    those of the p41a heads (:tfploc 84, :tfpflat 62, ref 60 / 61, hall 60), the same for every kappa: the heads of one
    type differ only in their theta likelihood and draw the same random numbers (each head has its own generator objects,
    driver.Head), and each head's fuser has the seed of the fuser without kappa.  The local learner (method name local)
    must have the gate of the cell (P42_CELLS); the head names carry it after the tau source's base name (-Gate, -Gk4),
    as in heads_v41a."""
    from calib.recall.driver import HeadSpec
    from calib.recall.theta_fuse_pf import kappa_tag
    from calib.recall.local import split_tgate, tgate_suffix
    want = P42_CELLS[P42_PROFILES[profile]][1]
    lk = split_tgate(local)[1]
    got = GATE if local.endswith(GATE) else (tgate_suffix(lk) if lk is not None else "")
    if got != want:
        raise ValueError(f"{profile}: the local learner's gate is that of the cell (method suffix {want or 'none'!r}); "
                         f"got {local!r}")
    base = base + want                  # the head names carry the local learner's gate, as in heads_v41a
    mk = dict(mix="M1", alpha=tuned.get("alpha", 0.05), pi_start=tuned.get("pi_start", "half"))
    alt = [a for a in tuned.get("alt", []) if a["name"] == "e0.45"][0]
    ks = dict(eps=alt["eps"], beta=alt["beta"], m=alt["m"])
    tf = tuned["tf"]
    tk = dict(tf_q=float(tf["q"]), tf_h=float(tf["h"]), tf_wflat=float(tf["wflat"]), tf_fc=str(tf.get("fc", "post")))
    if tk["tf_fc"] != "pred":
        raise ValueError("v4.2 full profiles: tuned['tf']['fc'] must be 'pred'")
    pf = tf.get("particle") if isinstance(tf.get("particle"), dict) else {}
    kp = dict(tk, tf_rep="particle", tf_M=int(pf.get("M", 0)))
    r0 = int(pf.get("rng_index", 60))
    ref = f"{base}:e0.45:tfp"
    hk = dict(th_fuse="hist", **kp, **ks)
    H = []
    for k in P42_GATES:
        g, tag = dict(tf_kappa=float(k)), kappa_tag(k)
        H.append(HeadSpec(f"{base}:tfploc:{tag}", rng_index=84, th_fuse="flat", tf_delta="fresh", tf_on="always", **kp, **ks, **g))
        H.append(HeadSpec(f"{base}:e0.45:tfpflat:{tag}", rng_index=r0 + 2, th_fuse="flat", **kp, **ks, **g))
        H.append(HeadSpec(f"{ref}:{tag}", rng_index=r0, **hk, **g))
        H.append(HeadSpec(f"{ref}:{tag}:M1", rng_index=r0 + 1, **hk, **mk, **g))
        H.append(HeadSpec(f"{ref}:hall:{tag}", rng_index=r0, ret_theta="all", **hk, **g))
    for k in P42_REF_KAPPAS:
        g, tag = dict(tf_kappa=float(k)), kappa_tag(k)
        H.append(HeadSpec(f"{ref}:{tag}", rng_index=r0, **hk, **g))
        H.append(HeadSpec(f"{ref}:{tag}:M1", rng_index=r0 + 1, **hk, **mk, **g))
    return H
# ---------------------------------------------------------------------------------------------------- end of v4.2 full block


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
    elif profile in ("yxc", "yxc2"):
        # cyclic version of the repository's sudden environment: the four a2 values of the sudden grid recur in the
        # order 1, 2, 3, 4, 1, ... for YXC_CYCLES cycles; batches as in the original (size 20, whole of [0, 1]).
        # yxc2 (opt-in): the same jobs with sid=2, the particle heads' random streams also keyed by the stream's own
        # settings (L, mag, ...), which the stream configuration of a yx stream omits; yxc keeps the earlier numbers
        ex = dict(sid=2) if profile == "yxc2" else {}
        for ts in ("oracle", "wcusum", "bocpd"):
            for seed in (seeds_override or TEST_SEEDS[:5]):
                for L in (120, 200):
                    for mag in (1.0, 2.0, 3.0):
                        add(seed, "na", "YX", 0.2, ts, PS_LOCAL[ts], True, K=4, nseg=4 * YXC_CYCLES, intervals=True,
                            env="sudden_cyc", bs=20, L=L, mag=mag, cycles=YXC_CYCLES, **ex)
    elif profile in P4_PROFILES:
        # version v4 (Phase 1 diagnostics): one cell per profile (P4_CELLS), seeds P4_SEEDS unless --seeds; every job
        # with interval diagnostics, the theta interval (theta_ci) and the nearest-earlier-regime distance (seg_diag)
        design, g, bs, rec = P4_CELLS[P4_PROFILES[profile]]
        sig = tuned.get("sigma_eps", 0.05)
        ex = dict(version="v4", theta_ci=True, seg_diag=True)
        if bs:
            ex["sbs"] = bs
        if rec is not None:
            ex["recur"] = rec
        for seed in (seeds_override or P4_SEEDS):
            for phase in ("reset", "random"):
                for ts in ("oracle", "wcusum", "bocpd"):
                    add(seed, phase, design, sig, ts, PS_LOCAL[ts] + g, True, intervals=True, **ex)
    elif profile in P4O_PROFILES:
        # version v4o (retrieval diagnostics): the jobs of the v4 profile of the same cell, with the oracle diagnostics
        # columns (oracle_diag)
        design, g, bs, rec = P4_CELLS[P4O_PROFILES[profile]]
        sig = tuned.get("sigma_eps", 0.05)
        ex = dict(version="v4o", theta_ci=True, seg_diag=True, oracle_diag=True)
        if bs:
            ex["sbs"] = bs
        if rec is not None:
            ex["recur"] = rec
        for seed in (seeds_override or P4_SEEDS):
            for phase in ("reset", "random"):
                for ts in ("oracle", "wcusum", "bocpd"):
                    add(seed, phase, design, sig, ts, PS_LOCAL[ts] + g, True, intervals=True, **ex)
    elif profile in P41A_PROFILES:
        # version v4.1a: the jobs of the v4o profile of the same cell (job keys, factors, oracle_diag), version "v4.1a"
        design, g, bs, rec = P4_CELLS[P41A_PROFILES[profile]]
        sig = tuned.get("sigma_eps", 0.05)
        ex = dict(version="v4.1a", theta_ci=True, seg_diag=True, oracle_diag=True)
        if bs:
            ex["sbs"] = bs
        if rec is not None:
            ex["recur"] = rec
        for seed in (seeds_override or P4_SEEDS):
            for phase in ("reset", "random"):
                for ts in ("oracle", "wcusum", "bocpd"):
                    add(seed, phase, design, sig, ts, PS_LOCAL[ts] + g, True, intervals=True, **ex)
    elif profile in P42_PROFILES:
        # version v4.2 full: design H streams (cells P*: every batch partial, MRConfig.partial_share = 1), the local
        # learner with the cell's gate (none, -Gate or -Gk4), version "v4.2 full"; no oracle_diag (the tables read no
        # oracle column)
        ps, lsfx = P42_CELLS[P42_PROFILES[profile]]
        sig = tuned.get("sigma_eps", 0.05)
        ex = dict(version=P42_VERSION, theta_ci=True, seg_diag=True)
        if ps is not None:
            ex["partial_share"] = float(ps)
        for seed in (seeds_override or P42_SEEDS):
            for phase in ("reset", "random"):
                for ts in ("oracle", "wcusum", "bocpd"):
                    add(seed, phase, "H", sig, ts, PS_LOCAL[ts] + lsfx, True, intervals=True, **ex)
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
    if j.get("recur") is not None:                                # controlled recurrence (v4 profiles)
        drift += f"_rec{j['recur']:g}"
    if j.get("partial_share") is not None:                        # share of partial batches (v4.2 full profile p42P)
        drift += f"_ps{j['partial_share']:g}"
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
        rss = float(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)
        return rss / 2 ** 20 if sys.platform == "darwin" else rss / 1024.0     # bytes on macOS, KB on Linux
    except Exception:
        return float("nan")


def _has_particle(heads) -> bool:
    """A job with particle heads (HeadSpec.tf_rep = "particle") writes pfdiag/<job>.csv.gz."""
    return any(h.th_fuse != "none" and h.tf_rep != "grid" for h in heads)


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
            # a job of particle heads also needs its diagnostics file (it is written before the meta file)
            subs = ("raw", "retr", "labels") + (("pfdiag",) if "pfdiag" in done.get("files", ()) or _has_particle(heads) else ())
            same = done.get("signature") == sig and all((od / sub / f"{key}.csv.gz").exists() for sub in subs)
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
                if j.get("sid") == 2:
                    # opt-in (profile yxc2): the particle heads' stream number also from the stream's own settings
                    st.sid_extra = repr(sorted((k, j[k]) for k in ("env", "bs", "L", "mag", "total_T", "drift", "jump", "cycles") if k in j))
            else:
              st = make_stream(j["seed"], MRConfig(K=j["K"], rho_s=j["rho_s"], phase_mode=j["phase"], design=j["design"],
                                                   n_segments=j["n_segments"], drift=float(j.get("drift", 0.0)),
                                                   **({"batch_size": int(j["sbs"])} if j.get("sbs") else {}),
                                                   **({"recur": float(j["recur"])} if j.get("recur") is not None else {}),
                                                   **({"partial_share": float(j["partial_share"])} if j.get("partial_share") is not None else {}),
                                                   lam=float(j["lam"]) if j.get("lam") is not None else 1.0))
            tau_src = j["tau_source"] if j["delay"] == 0 else f"delayed{j['delay']}"
            pc = PassConfig(local_method=j["local"], sigma_eps=j["sigma_eps"], tau_source=tau_src, delay=j["delay"],
                            share_learners=bool(j.get("share_learners", True)), intervals=bool(j.get("intervals", False)),
                            theta_ci=bool(j.get("theta_ci", False)), seg_diag=bool(j.get("seg_diag", False)),
                            oracle_diag=bool(j.get("oracle_diag", False)))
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
        if j.get("recur") is not None:
            fac["recur"] = j["recur"]
        if j.get("partial_share") is not None:
            fac["partial_share"] = j["partial_share"]
        if j.get("version"):
            fac["version"] = j["version"]
        pfdiag = meta.pop("pfdiag", None)          # particle heads only (opt-in): diagnostics rows, a file of their own
        files = ["raw", "retr", "labels"] + (["pfdiag"] if pfdiag is not None else [])
        if j.get("version"):
            meta["files"] = files                 # v4 jobs: the files the job wrote (the resume check reads it)
        for sub, data in (("raw", rows), ("retr", retr), ("labels", labs)) + ((("pfdiag", pfdiag),) if pfdiag is not None else ()):
            (od / sub).mkdir(parents=True, exist_ok=True)
            df = pd.DataFrame(data)
            if sub == "pfdiag" and df.empty and j.get("version"):
                # v4 jobs: no particle head had a match: an empty file that still carries the column names the summaries
                # read (earlier jobs keep their files; the summaries handle a file without them)
                df = pd.DataFrame(columns=["head", "kind", "t", "tau", "n", "ess", "mean_p", "sd_p", "theta_star"])
            for k, v in fac.items():
                df[k] = v
            df["seed"] = j["seed"]; df["sigma_eps"] = j["sigma_eps"]; df["tau_source"] = tau_src; df["local"] = j["local"]
            tmp = od / sub / f"{key}.tmp.csv.gz"          # write, then rename: a crash never leaves a half file
            df.to_csv(tmp, index=False)
            os.replace(tmp, od / sub / f"{key}.csv.gz")
        meta.update(job=j, key=key, wall=time.time() - t0, stream=stream_summary(st),
                    heads=[_head_meta(h) for h in heads], fast_fit=dict(fastfit.STATS, on=bool(j.get("fast_fit", True))),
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
                      dict(tf_rep="grid", tf_M=0, tf_pseed=0),     # particle side experiment
                      dict(dist="grid", qw="softmax", tf_delta="borrow", tf_on="match"),   # v4: Phase 1 diagnostics
                      dict(oracle=False, ret_theta="resp", ret_delta="resp", ret_sel="match", tf_prior="start")]   # v4o
# version v4.1a: its HeadSpec fields with their defaults (left out of a job signature while both have them, so the
# finished folders of every earlier profile stay finished)
_LATER_HEAD_FIELDS.append(dict(ret_on="match", dl_cap=0))
# version v4.2 full: the per-head gate (left out of a job signature while it is None)
_LATER_HEAD_FIELDS.append(dict(tf_kappa=None))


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


def _head_meta(h) -> Dict:
    """A head's settings for the job's meta file: its fields (asdict), without tf_kappa while it is None (version v4.2
    full), so that the meta file of every earlier profile is byte for byte the one written before the field existed."""
    d = asdict(h)
    if d.get("tf_kappa") is None:
        d.pop("tf_kappa", None)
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
    if a.profile in P4_PROFILES and not a.tuned:
        a.tuned = P4_TUNED                        # v4 profiles: the v4 tuned file unless another is given
    if a.profile in P4O_PROFILES and not a.tuned:
        a.tuned = P4O_TUNED                       # v4o profiles: the v4o tuned file unless another is given
    if a.profile in P41A_PROFILES and not a.tuned:
        a.tuned = P41A_TUNED                      # v4.1a profiles: the v4.1a tuned file unless another is given
    if a.profile in P42_PROFILES and not a.tuned:
        a.tuned = P42_TUNED                       # v4.2 full profiles: the v4.1a tuned file unless another is given
    tuned = json.loads(Path(a.tuned).read_text()) if a.tuned else {}
    out_dir = a.out_dir or (f"{P4_OUT}/{P4_PROFILES[a.profile]}" if a.profile in P4_PROFILES else
                            f"{P4O_OUT}/{P4O_PROFILES[a.profile]}" if a.profile in P4O_PROFILES else f"figs/recall/{a.profile}")
    if a.profile in P41A_PROFILES and not a.out_dir:
        out_dir = f"{P41A_OUT}/{P41A_PROFILES[a.profile]}"     # v4.1a profiles: default folder
    if a.profile in P42_PROFILES and not a.out_dir:
        out_dir = f"{P42_OUT}/{P42_PROFILES[a.profile]}"       # v4.2 full profiles: default folder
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
