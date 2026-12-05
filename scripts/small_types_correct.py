"""Correction of rows of the adapter reading sample that were typed against the guide
(prereg/CHANGES.md section 21, "CORRECTION OF ROWS TYPED AGAINST THE GUIDE").

Rule: a row is set to X (nothing carried over) with asserted 0 if every flagged item the sheet
shows for it is "fyi" or a sign-off form of the row's user as fixed in the fourth way of counting
of section 21 (jim for steffes-j; sue, ss for scott-s; ss for shackleton-s; mhc for cash-m).
No other row and no other letter is changed. The rule must select exactly the rows listed in
EXPECTED (the rows named in section 21 before this script was run); otherwise nothing is written.
The typed sheet (results/labels/small_l0_types_sheet_filled.csv) is not changed. The corrected sheet
is written next to it; a corrected row keeps its typed answer in the notes.
Needs no spaCy. Usage: python scripts/small_types_correct.py   -> results/labels/small_l0_types_sheet_corrected.csv
"""
import csv
import json
import re
import sys
from pathlib import Path

csv.field_size_limit(10 ** 9)
L = Path("results/labels")
SIGNOFF = {"steffes-j": {"jim"}, "scott-s": {"sue", "ss"}, "shackleton-s": {"ss"}, "cash-m": {"mhc"}}
EXPECTED = [1, 2, 5, 8, 11, 12, 14, 16, 22, 23, 26]
ITEM = re.compile(r"^[A-Z_]+:(.*) \(in \d+ training emails?\)$")


def items(cell):
    """'ORG:fyi (in 15 training emails); PERSON:jim (in 129 training emails)' -> ['fyi', 'jim']"""
    out = []
    for part in cell.split(";"):
        part = part.strip()
        if not part:
            continue
        m = ITEM.match(part)
        if not m:
            sys.exit(f"STOP: cannot read the flagged item {part!r}")
        out.append(m.group(1).strip())
    return out


if __name__ == "__main__":
    key = {k["item"]: k for k in map(json.loads, open(L / "small_l0_types_key.jsonl"))}
    shown = {int(r["item"]): items(r["flagged_items"]) for r in csv.DictReader(open(L / "small_l0_types_sheet.csv", encoding="utf-8-sig"))}
    typed = list(csv.DictReader(open(L / "small_l0_types_sheet_filled.csv", encoding="utf-8-sig")))
    if set(shown) != set(key) or {int(r["item"]) for r in typed} != set(key):
        sys.exit("STOP: the sheet, the key and the typed sheet do not hold the same rows")
    sel = sorted(i for i, its in shown.items() if its and all(t == "fyi" or t in SIGNOFF.get(key[i]["user"], ()) for t in its))
    if sel != EXPECTED:
        sys.exit(f"STOP: the rule selects rows {sel}, not the rows named in CHANGES 21 {EXPECTED}; nothing written")
    with open(L / "small_l0_types_sheet_corrected.csv", "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["item", "types", "asserted", "notes"])
        w.writeheader()
        for r in typed:
            i, row = int(r["item"]), {c: (r.get(c) or "") for c in ("item", "types", "asserted", "notes")}
            if i in sel:
                was = f'typed {row["types"].strip() or "nothing"}, asserted {row["asserted"].strip() or "empty"}'
                row["notes"] = (row["notes"].strip() + "; " if row["notes"].strip() else "") + \
                    f'corrected to X by the rule of CHANGES 21 (only flagged: {", ".join(shown[i])}); {was}'
                row["types"], row["asserted"] = "X", "0"
                print(f'row {i}: {was} -> X, 0   (only flagged: {", ".join(shown[i])}; user {key[i]["user"]})')
            w.writerow(row)
    print(f"{len(sel)} rows corrected; wrote {L / 'small_l0_types_sheet_corrected.csv'}; the typed sheet is unchanged")
