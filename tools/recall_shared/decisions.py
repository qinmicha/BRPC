"""What the final report of v5.24 decides for v5.27 (docs/notes/v527_spec.md, "Decided from v5.24").  Filled in once, before the freeze, and committed; the study does not start while one of
them is None or if the report is another file.  Read on 2026-12-25 from figs/recall/s24/report.md:
    STARTS        reading G holds, all its conditions.
    CANDIDATE     the stop rule S fails: GM / R2 on first visits is 1.112 in S3, 1.163 and 1.182 in S5 (limit 1.10).
    EXTRA_PAPER   W5 RMSE in D5, 1,024 particles, matched noise, clipped: B-BRPC-F 0.584; with the constant hazard 0.02 it has 0.527.  It was not run with more particles; it joins at 16,384, in the
                  paper's favour.  B-BRPC-E beats B-BRPC-F at 1,024 too, 0.537 with its own hazard and 0.545 with 0.02, and is not added: with its own hazard, the only one it was run with at
                  more particles, it is no better than F at 8,192 (0.362 against 0.341) and at 16,384 (0.320 against 0.317), and the better of the two hazard variants, F's, joins.  BRPC-F at
                  16,384, the best there (0.300), is in P anyway."""
V524_REPORT = "cdc8c238b5b4fa1ae09ef157b981b569c461660189e0dcf3e78063e9d563ab55"      # sha256 of v5.24's report.json
STARTS = True                                             # False: v5.27 does not start
CANDIDATE = "G0"                                          # "GM" or "G0"
EXTRA_PAPER = (("B-BRPC-F", 16384, 0.02),)                # (method, particles) or (method, particles, hazard), ..

DEVELOPMENT = dict(V524_REPORT="development", STARTS=True, CANDIDATE="G0", EXTRA_PAPER=())
NAMES = tuple(DEVELOPMENT)


def values(development: bool) -> dict:
    """The settings in force: a development launch fills what is still open."""
    own = {k: globals()[k] for k in NAMES}
    return {k: DEVELOPMENT[k] if development and v is None else v for k, v in own.items()}


def fault(v: dict) -> str:
    """Why the study cannot start with these values; "" if it can."""
    from tools.recall_multi.paper_arms import METHODS
    if any(x is None for x in v.values()):
        return "tools/recall_shared/decisions.py is not filled in: " + ", ".join(k for k, x in v.items() if x is None)
    if v["STARTS"] is not True:
        return "v5.24's gate does not hold: v5.27 does not start"
    if v["CANDIDATE"] not in ("GM", "G0"):
        return f"CANDIDATE {v['CANDIDATE']!r} is neither GM nor G0"
    if not all(len(x) in (2, 3) and x[0] in METHODS and not METHODS[x[0]][1] and int(x[1]) > 0 for x in v["EXTRA_PAPER"]):
        return f"EXTRA_PAPER {v['EXTRA_PAPER']!r} is not a tuple of (method without given changes, particles[, hazard])"
    return ""
