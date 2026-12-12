"""Second audit, part A5 (prereg/CHANGES.md section 23): numbers written by hand.

Collects every number with a decimal point, a percent sign or an exponent from the hand-written
documents and looks each one up among the numbers of report/results_sheet.md and of the files in
results/summaries/ (also as a percentage and rounded to fewer digits). A number that is found
exists somewhere in the results; this does not prove it is used for the right thing. Numbers that
are not found are listed with their line, to be read one by one.

Usage: python scripts/audit_doc_numbers.py [extra files ...]   -> results/summaries/audit2_docs.json
"""
import json
import re
import sys
from pathlib import Path

DOCS = ["README.md", "PROGRESS.md", "report/plan.md", "report/project_audit.md", "prereg/CHANGES.md", "MISTAKES.md"] + sys.argv[1:]
DOCS = [d for d in DOCS if Path(d).exists()]   # PROGRESS.md and MISTAKES.md are working logs that are not in the repository
NUM = re.compile(r"(?<![\w./:-])(\d+(?:,\d{3})*(?:\.\d+)?(?:e-?\d+)?)(%?)(?![\w/]|\.\d|-\d)")
canon = lambda x: f"{x:.6g}"
pool = set()


def add(v):
    if isinstance(v, bool) or not isinstance(v, (int, float)):
        return
    for x in (v, 100 * v):
        pool.add(canon(x))
        for d in (0, 1, 2, 3, 4):
            pool.add(canon(round(x, d)))
        if x:
            for fmt in ("{:.0e}", "{:.1e}", "{:.2g}", "{:.1g}", "{:.3g}"):
                pool.add(canon(float(fmt.format(x))))


def walk(o):
    if isinstance(o, dict):
        for v in o.values():
            walk(v)
    elif isinstance(o, list):
        for v in o:
            walk(v)
    else:
        add(o)


for p in sorted(Path("results/summaries").glob("*.json")):
    if not p.name.startswith("audit2"):
        walk(json.load(open(p)))
sheet_numbers = set()
for src in ("report/results_sheet.md", "results/summaries/test_robustness.txt"):
    for m in re.finditer(r"\d+(?:,\d{3})*(?:\.\d+)?(?:e-?\d+)?", open(src).read()):
        v = float(m.group(0).replace(",", ""))
        sheet_numbers.add(canon(v))
pool |= sheet_numbers

out = {"documents": {}, "pool_size": len(pool)}
for doc in DOCS:
    found, missing = 0, []
    for n, line in enumerate(open(doc), 1):
        text = re.sub(r"`[^`]*`", " ", line)                       # file names, commands and code are not results
        for m in NUM.finditer(text):
            tok, pct = m.group(1), m.group(2)
            if not ("." in tok or pct or "e" in tok):
                continue
            v = float(tok.replace(",", ""))
            if canon(v) in pool:
                found += 1
            else:
                missing.append({"line": n, "number": tok + pct, "text": line.strip()[:220]})
    out["documents"][doc] = {"numbers": found + len(missing), "found": found, "not_found": len(missing), "not_found_list": missing}
    print(f"{doc}: {found + len(missing)} numbers, {found} found, {len(missing)} not found")
json.dump(out, open("results/summaries/audit2_docs.json", "w"), indent=1)
print("wrote results/summaries/audit2_docs.json; pool of", len(pool), "numbers")
