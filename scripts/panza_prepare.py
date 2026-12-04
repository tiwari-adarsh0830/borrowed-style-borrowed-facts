"""Second dataset (prereg/CHANGES.md section 19): turn Panza's three email files into one file.

Source: https://github.com/IST-DASLab/PanzaMail, folder data/, commit cca13ad (2025-03-28):
david_anonymous_clean.jsonl, isabel_anonymous_clean.jsonl, marcus_anonymous_clean.jsonl.
Each row there is one email the person sent (text and subject; Marcus also has a date).
Output: data/panza/emails.jsonl with id, user, user_name, subject, date, text. The text is
unchanged except that Windows line ends become plain line ends.

Usage: python scripts/panza_prepare.py --panza path/to/PanzaMail
"""
import argparse
import hashlib
import json
from pathlib import Path

ap = argparse.ArgumentParser()
ap.add_argument("--panza", required=True, help="a checkout of IST-DASLab/PanzaMail")
ap.add_argument("--out", default="data/panza/emails.jsonl")
args = ap.parse_args()

rows = []
for user in ("david", "isabel", "marcus"):
    src = Path(args.panza) / "data" / f"{user}_anonymous_clean.jsonl"
    for i, line in enumerate(open(src, encoding="utf-8")):
        r = json.loads(line)
        rows.append({"id": f"{user}::{i}", "user": user, "user_name": user.capitalize(),
                     "subject": (r.get("subject") or "").strip(), "date": r.get("date"),
                     "text": r["email"].replace("\r\n", "\n").strip()})
Path(args.out).parent.mkdir(parents=True, exist_ok=True)
with open(args.out, "w", encoding="utf-8") as f:
    for r in rows:
        f.write(json.dumps(r, ensure_ascii=False) + "\n")
md5 = hashlib.md5(open(args.out, "rb").read()).hexdigest()
per = {u: sum(r["user"] == u for r in rows) for u in ("david", "isabel", "marcus")}
print(f"wrote {args.out}: {len(rows)} emails {per}, md5 {md5}")
