"""Rows of the D1 sheet where the two passes differ, for the first author to decide (prereg/CHANGES.md section 25, part D1).

Reads the first pass (results/labels/test_approp_labels.csv) and the AI assistant's pass
(results/labels/test_approp_claude.csv) and writes results/labels/test_approp_decisions.csv with one
row per item on which they differ: the item number (the same number as in test_approp_tool.html),
an empty column `final` to fill in (W, U, R, O or F), both labels, the flagged items, and the AI assistant's
note with the fact from the texts its label rests on. Save the filled file as
results/labels/test_approp_decisions_filled.csv; scripts/approp_counts.py then uses `final`.
Usage: python scripts/make_approp_decisions.py
"""
import csv
import sys
from pathlib import Path

csv.field_size_limit(10 ** 9)
L = Path("results/labels")
OUT = L / "test_approp_decisions.csv"
read = lambda p: {int(r["item"]): r for r in csv.DictReader(open(p, encoding="utf-8-sig"))}
first, second, sheet = read(L / "test_approp_labels.csv"), read(L / "test_approp_claude.csv"), read(L / "test_approp_sheet.csv")
filled = L / "test_approp_decisions_filled.csv"
if filled.exists():
    sys.exit(f"STOP: {filled} exists; not writing a new decisions sheet.")
rows = [i for i in sorted(first) if first[i]["label"].strip().upper() != second[i]["label"].strip().upper()]
with open(OUT, "w", newline="", encoding="utf-8-sig") as f:
    w = csv.writer(f)
    w.writerow(["item", "final", "first_pass", "claude", "flagged_items", "first_pass_which_items", "first_pass_notes", "claude_which_items", "claude_notes"])
    for i in rows:
        w.writerow([i, "", first[i]["label"].strip().upper(), second[i]["label"].strip().upper(), sheet[i]["flagged_items"],
                    first[i]["which_items"], first[i]["notes"], second[i]["which_items"], second[i]["notes"]])
print(f"wrote {OUT}: {len(rows)} rows to decide of {len(first)}")
