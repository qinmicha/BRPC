"""The constants of the code against the numbers in the specification's own sentences.  Outside the manifest's key; it runs before a manifest is written."""
from __future__ import annotations

import math
import re

import numpy as np

from tools.recall_multi import exact
from tools.recall_multi import filters as F
from tools.recall_multi import scores as M
from tools.recall_multi import streams as S

from . import arms as A
from . import decisions as D
from . import filters, readings, report, shared, streams
from . import run_v527 as V


def wanted() -> dict:
    L, ds, g, G, one, two = readings.LIMITS, S.Design(), A.G0, A.G0_LARGER, A.STAGES[1], A.STAGES[2]
    percent = lambda x: 100.0 * x
    return {
        r"Closed segments of at least (\d) batches enter the archive": [shared.SHORTEST],
        r"M \((\d+), (\d+), (\d+) or (\d+)\) and the variance beside the curve \((\d), (\d), (\d) or (\d) times noise\^2\)": [*shared.SIZES, *shared.NOISES],
        r"residual mean square less that variance, at least a (quarter) of it": [shared.FLOOR],
        r"s_t\^2 = max\(([\d.]+)\^2 \+ v, min SSE of the corrected rows / rows\) \(family S": [A.NOISE],
        r"mean of f over (\d+) particles, \+ b\^ \(0 without SJ\), \+ ridge fit of the open segment's own residuals \((ten) cosines per input\)": [filters.THIN, filters.OWN],
        r"## Arms \((two) repetitions;": [A.REPS],
        r"stored regimes as jump prior \(m = 1/(\d)\)": [1 / F.M_PRIOR],
        r"exact filter of the flat model \(grid, (\d+) points per axis\)": [exact.POINTS],
        r"B-BRPC-F, C-BRPC-F, BRPC-F with ([\d,]+) and ([\d,]+) particles, raw and clipped": list(A.PARTICLES),
        r"- P in V5_55 on the first (\d+) streams and in D5 on (\d+), all configurations; the three methods at the published ([\d,]+) particles": [
            A.PAPER_STREAMS[A.MAIN], A.PAPER_STREAMS["D5"], A.PUBLISHED],
        r"PB = B-BRPC-F at ([\d,]+) and PB\+SJ own on (\d+) streams": [A.DESCRIBED[1], A.FEW],
        r"- Budgets \(stay / jump points\): d = 5: ([\d,]+) / (\d+) AND ([\d,]+) / ([\d,]+),.*?d = 3: ([\d,]+) / (\d+)\.": [g.stay, g.jump, G.stay, G.jump, g.stay, g.jump],
        r"## Streams \(AddSinFamily, (eight) inputs, (\d+) rows a batch, (\d) regimes x (\d) visits x (\d+) batches, box \[0, 3\]\^d;": [ds.inputs, ds.rows, ds.regimes, ds.visits, ds.length],
        r"theta_r uniform on the box, at least ([\d.]+) apart": [ds.apart],
        r"mean squares share x ([\d.]+) and \(1 - share\) x ([\d.]+) \(family D's size": [streams.TOTAL] * 2,
        r"family D's rule \(gap >= ([\d.]+), target in \[([\d.]+), ([\d.]+)\]\)": [streams.GAP, *streams.INSIDE],
        r"\| cell \(d = 5, share (\d+) %\) \|": [percent(streams.SHARE)],
        r"V5U no return \| (\d+) regimes, one visit each": [ds.unseen],
        r"b and c_r are cosines of degree (\d+), (\d+), (\d+), (\d+) and (\d+) \|": list(streams.ROUGH),
        r"in (\d+) random products of cosines of two inputs": [streams.PRODUCTS],
        r"b turns by (\d+) degrees over the stream": [math.degrees(streams.TURN)],
        r"log-uniform on \[([\d.]+), ([\d.]+)\], every arm and P told ([\d.]+)": [*streams.SOUND, streams.NOISE],
        r"95 % bootstrap over streams \(([\d,]+)\)": [M.RESAMPLES],
        r'"Clearly lower" \(against the paper\'s code\) = ratio <= ([\d.]+), upper end < 1, better in at least (three quarters) of the streams': [L["clearly"], L["share"]],
        r"on W5 with the upper end < (\d) and better in at least (three quarters) of the streams\. Size": [1, L["share"]],
        r'"at least (\d+) %" if the upper end <= ([\d.]+) at both budgets, "less than (\d+) %" if the lower end > ([\d.]+) at both': [percent(1 - L["size"]), L["size"], percent(1 - L["size"]), L["size"]],
        r"resampled from (\d+) development streams of V5_00 G0 meets N in ([\d.]+), GM in ([\d.]+), both in ([\d.]+), because": [report.KNOWN[k] for k in ("streams", "G0", "GM", "both")],
        r"one stream \(([\d]+), smaller budget\) that settles in another basin": [report.WORSE["seed"]],
        r"worse in both \(W5 ([\d.]+) and ([\d.]+) against ([\d.]+) and ([\d.]+), ratio ([\d.]+)\); over the other streams GM\+SJ / GM is ([\d.]+) \[([\d.]+), ([\d.]+)\]": [
            *report.WORSE["with_"], *report.WORSE["without"], report.WORSE["ratio"], *report.WORSE["rest"]],
        r"Development seeds (\d+)-(\d+) and (\d+)-(\d+);": [V.DEVELOPMENT[0], 9543, 9700, V.DEVELOPMENT[-1]],
        r"B-BRPC-F with hazard ([\d.]+) at ([\d,]+); one run": [v for m, n, *h in D.EXTRA_PAPER for v in (*h, n)],
        r"the best of (seven) configurations of BRPC": [len(A.contest(D.values(False)))],
        r"## Stage 1: V5_55 (\d+) streams, S5 (\d+), V5_00 (\d+), V3_55 (\d+), V5U (\d+), V5W (\d+); seeds from (\d+)": [*(one[c] for c in ("V5_55", "S5", "V5_00", "V3_55", "V5U", "V5W")), V.FIRST],
        r"of G0\+SJ to E\+SJ <= ([\d.]+) x the exact arm's RMSE, and the correction's ratio G0\+SJ / G0 within (\d+) % of E\+SJ / E": [L["distance"], percent(L["correction"])],
        r"S5 on W5, theta and response, <= ([\d.]+) with the upper end <= ([\d.]+), on W1 and W3 <= ([\d.]+) with the upper end <= ([\d.]+); V5_00": [*L["known"], *L["known_early"]],
        r"V5_00 on W5, theta and response, <= ([\d.]+) with the upper end <= ([\d.]+), on W1 and W3 <= ([\d.]+) with the upper end <= ([\d.]+)\.": [*L["nothing"], *L["nothing_early"]],
        r"Y\. Response, V5_55: C\+SJ / C <= ([\d.]+) with the upper end < 1, better in three quarters": [L["response"]],
        r"nothing can be recalled: W3 <= ([\d.]+) with the upper end < 1, W1 <= ([\d.]+) with the upper end <= ([\d.]+), both filters": [L["first_late"], *L["first_early"]],
        r"only if C\+SH / C\+SJ <= ([\d.]+) with the upper end < 1": [L["choice"]],
        r"the theta ratio C\+SJ / C is above ([\d.]+) or its upper end is not below 1": [L["stop"]],
        r"## Stage 2: d = 5: V5_25 (\d+) streams, V5_90, D5, V5R, V5I, V5T, V5M, V5Q (\d+) each; d = 3 with E: S3, V3_00, V3_90, D3, (\d+) each;.*?seeds from (\d+)": [
            two["V5_25"], *{two[c] for c in ("V5_90", "D5", *readings.BREAK)}, *{two[c] for c in ("S3", "V3_00", "V3_90", "D3")}, V.FIRST],
        r"V5_25 has limits for C\+SJ / C, the other filter is printed beside it \(7\): W5 <= ([\d.]+) with the upper end <= ([\d.]+); W1 and W3 <= ([\d.]+) with the upper end <= ([\d.]+)": [*L["harm"], *L["little"]],
        r'"no harm" = GM\+SJ / GM and G0\+SJ / G0 <= ([\d.]+) with the upper end <= ([\d.]+) on W5': [*L["harm"]]}


WORDS = {"quarter": 0.25, "three quarters": 0.75, "two": 2, "seven": 7, "eight": 8, "ten": 10}


def check() -> None:
    text = " ".join((V.ROOT / V.SPEC).read_text(encoding="utf-8").split())
    if set(A.STAGES[1]) != {"V5_55", "S5", "V5_00", "V3_55", "V5U", "V5W"} or set(A.STAGES[2]) != {"V5_25", "V5_90", "D5", *readings.BREAK, "S3", "V3_00", "V3_90", "D3"}:
        V.fail("the cells are not the specification's")
    if text.count("CHANGED after the development results were known and before any run of the study: until then") != len(report.CHANGED):
        V.fail("the changed rules are not the specification's")
    corrected = re.search(r"CORRECTED on 2026-12-25 after the start of stage 1 \(08:30\) and before any result was read, (.*?) The numbers mark the places below\.", text)
    if text.count("CORRECTED") != 1 or not corrected or re.findall(r"\((\d)\) ", corrected.group(1)) != [str(k + 1) for k in range(len(report.CORRECTED))]:
        V.fail("the corrections after the start are not the specification's")
    if f"; candidate C = {D.CANDIDATE}, see below)" not in text or f"v5.27 starts. C = {D.CANDIDATE}, because" not in text or {m for m, *_ in D.EXTRA_PAPER} != {"B-BRPC-F"}:
        V.fail("the decisions from v5.24 are not the specification's")
    for pattern, numbers in wanted().items():
        found = re.search(pattern, text)
        got = [float(WORDS[v]) if v in WORDS else float(v.replace(",", "")) for v in found.groups()] if found else None
        if got is None or len(got) != len(numbers) or not np.allclose(got, numbers, rtol=0, atol=1e-9):
            V.fail(f"the constants are not those of {V.SPEC}: {pattern!r} has {got}, the code {numbers}")
