"""Fill a report template with tables copied verbatim from summary files.

    python -m calib.recall.build_report --template calib/recall/report_p1.tmpl.md \
        --tables figs/recall/p1/summary/tables.md figs/recall/p1/summary/theta_diag.md --out figs/recall/REPORT.md

Several files may be given to --tables; a heading is looked up in them in the order given.

A marker line in the template has the form

    {{table: <text contained in a heading of tables.md> | keep=col1,col2 | where=<regex> | drop=<regex> | file=2}}

and is replaced by the first markdown table under that heading.  ``keep`` selects columns by name (in
that order), ``where`` keeps rows matching the regex, ``drop`` removes rows matching the regex, and
``file=k`` looks the heading up in the k-th ``--tables`` file only (counted from 1), for reports that
quote two runs with the same headings.  The numbers are never retyped, so the report cannot drift from
the summary files.
"""
from __future__ import annotations

import argparse
import re
from pathlib import Path
from typing import List


def _cells(line: str) -> List[str]:
    return [c.strip() for c in line.strip().strip("|").split("|")]


def get_table(lines: List[str], heading: str, keep=None, where=None, drop=None) -> str:
    idx = [i for i, l in enumerate(lines) if l.startswith("#") and heading in l]
    if not idx:
        raise KeyError(f"heading not found: {heading!r}")
    i = idx[0] + 1
    while i < len(lines) and not lines[i].startswith("|"):
        if lines[i].startswith("#"):
            raise KeyError(f"no table under heading: {heading!r}")
        i += 1
    tab = []
    while i < len(lines) and lines[i].startswith("|"):
        tab.append(lines[i]); i += 1
    head, body = _cells(tab[0]), [_cells(l) for l in tab[2:]]
    if where:
        body = [r for r in body if re.search(where, " | ".join(r))]
    if drop:
        body = [r for r in body if not re.search(drop, " | ".join(r))]
    if keep:
        missing = [k for k in keep if k not in head]
        if missing:
            raise KeyError(f"columns {missing} not in table {heading!r}: {head}")
        ix = [head.index(k) for k in keep]
        head, body = [head[j] for j in ix], [[r[j] for j in ix] for r in body]
    out = ["| " + " | ".join(head) + " |", "|" + "---|" * len(head)]
    out += ["| " + " | ".join(r) + " |" for r in body]
    return "\n".join(out)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--template", required=True)
    ap.add_argument("--tables", required=True, nargs="+", help="one or more summary files, searched in this order")
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    per_file = [Path(f).read_text(encoding="utf-8").splitlines() + [""] for f in a.tables]
    lines = [l for fl in per_file for l in fl]
    out = []
    for line in Path(a.template).read_text(encoding="utf-8").splitlines():
        mt = re.fullmatch(r"\{\{table:(.*)\}\}", line.strip())
        if not mt:
            out.append(line)
            continue
        parts = [p.strip() for p in mt.group(1).split(" | ")]
        opts = dict(p.split("=", 1) for p in parts[1:])
        keep = [c.strip() for c in opts["keep"].split(",")] if "keep" in opts else None
        src = per_file[int(opts["file"]) - 1] if "file" in opts else lines
        out.append(get_table(src, parts[0], keep, opts.get("where"), opts.get("drop")))
    Path(a.out).write_text("\n".join(out) + "\n", encoding="utf-8")
    print("wrote", a.out)


if __name__ == "__main__":
    main()
