"""Style metric: how far a reply is from the form of the user's own emails.

Definition is fixed in prereg/CHANGES.md section 7. Form features only (length, layout,
greeting and sign-off, punctuation, pronouns, function-word groups); no names, numbers or
topic words, so copying a fact from a past email does not by itself move the score.

  distance(reply, user) = mean over features of |z(reply) - profile(user)|
  z        = feature standardized over all human emails in the pool, clipped to [-3, 3]
  profile  = mean z over the user's own pool emails, leaving out the target and every email
             retrieved for that target under any strategy
Lower is closer to the user. Needs no spaCy and no GPU.

Usage:
  python scripts/style_metric.py --validate dev          # human text only, no model output
  python scripts/style_metric.py --score test            # all saved runs of the split
"""
import argparse
import collections
import glob
import json
import math
import re
from pathlib import Path

FOLD = str.maketrans({"’": "'", "‘": "'", "“": '"', "”": '"', "‑": "-",
                      "–": "-", "—": "--", "…": "...", " ": " ", " ": " "})
GREET = re.compile(r"^(hi|hello|hey|dear|good (morning|afternoon|evening))\b", re.I)
SIGN = re.compile(r"^(thanks|thank you|thx|regards|best|cheers|sincerely|take care|talk soon)\b", re.I)
GROUPS = {
    "i": {"i", "me", "my", "mine", "i'm", "i'll", "i've", "i'd"},
    "we": {"we", "us", "our", "ours", "we'll", "we're", "we've", "let's"},
    "you": {"you", "your", "yours", "you're", "you'll"},
    "article": {"a", "an", "the"},
    "prep": {"of", "in", "on", "at", "to", "for", "with", "from", "by", "about"},
    "aux": {"is", "are", "was", "were", "be", "been", "will", "would", "can", "could", "should",
            "may", "might", "do", "does", "did", "have", "has", "had"},
    "conj": {"and", "but", "or", "so", "if", "because", "that", "which"},
    "polite": {"please", "thanks", "thank", "appreciate", "sorry"},
    "neg": {"not", "no", "never", "don't", "can't", "won't", "didn't", "isn't", "doesn't"},
}
NAMES = ["log_words", "words_per_sentence", "words_per_line", "paragraphs_per_100w", "greeting",
         "signoff", "name_line", "comma", "period", "exclaim", "question", "dash", "ellipsis",
         "paren", "colon", "contraction", "lower_start", "allcaps", "word_len", "list_lines",
         "markup"] + [f"g_{g}" for g in GROUPS]


def features(text):
    t = text.translate(FOLD).strip()
    lines = [l.strip() for l in t.split("\n") if l.strip()]
    words = re.findall(r"[A-Za-z][A-Za-z']*", t)
    n = max(len(words), 1)
    low = [w.lower() for w in words]
    sents = [s for s in re.split(r"(?<=[.!?])\s+|\n\s*\n", t) if re.search(r"[A-Za-z]", s)]
    per = lambda c: 100.0 * c / n
    first, last = (lines[0] if lines else ""), (lines[-1] if lines else "")
    f = [
        math.log(1 + len(words)),
        n / max(len(sents), 1),
        n / max(len(lines), 1),
        per(len([p for p in re.split(r"\n\s*\n", t) if p.strip()])),
        1.0 if GREET.match(first) or (len(first.split()) <= 4 and first.endswith((",", ":", "--", "-"))) else 0.0,
        1.0 if any(SIGN.match(l) for l in lines[-3:]) else 0.0,
        1.0 if len(lines) > 1 and len(last.split()) <= 3 and re.fullmatch(r"[A-Za-z .'-]+", last) else 0.0,
        per(t.count(",")), per(len(re.findall(r"\.(?!\.)", t))), per(t.count("!")), per(t.count("?")),
        per(len(re.findall(r"--| - ", t))), per(t.count("...")), per(t.count("(")),
        per(t.count(":") + t.count(";")),
        per(len(re.findall(r"[A-Za-z]'[a-z]", t))),
        sum(1 for s in sents if s.lstrip()[:1].islower()) / max(len(sents), 1),
        per(sum(1 for w in words if len(w) > 1 and w.isupper())),
        sum(len(w) for w in words) / n,
        sum(1 for l in lines if re.match(r"^([-*•]|\d+[.)])\s", l)) / max(len(lines), 1),
        per(t.count("**") + t.count("__")),
    ]
    c = collections.Counter(low)
    f += [per(sum(c[w] for w in g)) for g in GROUPS.values()]
    return f


class Scorer:
    def __init__(self):
        self.pool = [json.loads(l) for l in open("data/processed/pool_texts.jsonl")]
        raw = [features(e["text"]) for e in self.pool]
        k = len(NAMES)
        self.mu = [sum(r[j] for r in raw) / len(raw) for j in range(k)]
        self.sd = [max(math.sqrt(sum((r[j] - self.mu[j]) ** 2 for r in raw) / len(raw)), 1e-9) for j in range(k)]
        self.z_by_id = {e["id"]: self.z(r) for e, r in zip(self.pool, raw)}
        self.ids_by_user = collections.defaultdict(list)
        for e in self.pool:
            self.ids_by_user[e["user"]].append(e["id"])
        self.sum_by_user = {u: [sum(self.z_by_id[i][j] for i in ids) for j in range(k)] for u, ids in self.ids_by_user.items()}

    def z(self, raw):
        return [max(-3.0, min(3.0, (x - m) / s)) for x, m, s in zip(raw, self.mu, self.sd)]

    def profile(self, user, exclude=()):
        ex = [i for i in set(exclude) if i in self.z_by_id and i.split("::")[0] == user]
        n = len(self.ids_by_user[user]) - len(ex)
        return [(s - sum(self.z_by_id[i][j] for i in ex)) / n for j, s in enumerate(self.sum_by_user[user])]

    def distance(self, text, user, exclude=()):
        z, p = self.z(features(text)), self.profile(user, exclude)
        return sum(abs(a - b) for a, b in zip(z, p)) / len(z)


def exclusions(split):
    ex = {}
    for l in open(f"data/processed/retrieval_{split}.jsonl"):
        d = json.loads(l)
        ex[d["id"]] = {d["id"]} | {i for s in ("random", "semantic", "same_recipient") for i in d.get(s, [])}
    return ex


def validate(split):
    """Human text only: is the real reply closer to its own author's profile than to the others'?"""
    S, ex = Scorer(), exclusions(split)
    targets = [json.loads(l) for l in open(f"data/processed/targets_{split}.jsonl")]
    users = sorted({t["user"] for t in targets})
    hit, own, other = 0, [], []
    for t in targets:
        d = {u: S.distance(t["gold_reply"], u, ex[t["id"]]) for u in users}
        hit += min(d, key=d.get) == t["user"]
        own.append(d[t["user"]])
        other.append(sum(v for u, v in d.items() if u != t["user"]) / (len(users) - 1))
    out = {"split": split, "n_targets": len(targets), "n_users": len(users), "chance": round(1 / len(users), 3),
           "top1_author_accuracy": round(hit / len(targets), 3),
           "mean_distance_own": round(sum(own) / len(own), 3), "mean_distance_other_users": round(sum(other) / len(other), 3),
           "share_closer_to_own_than_mean_other": round(sum(a < b for a, b in zip(own, other)) / len(own), 3)}
    print(json.dumps(out, indent=2))
    json.dump(out, open(f"results/style/{split}_validation_human.json", "w"), indent=2)


def score(split):
    S, ex = Scorer(), exclusions(split)
    gold = {}
    for l in open(f"data/processed/targets_{split}.jsonl"):
        t = json.loads(l)
        gold[t["id"]] = round(S.distance(t["gold_reply"], t["user"], ex[t["id"]]), 4)
    json.dump(gold, open(f"results/style/{split}_gold.json", "w"))
    for path in sorted(glob.glob(f"results/gen/{split}_*_gptoss20b_rlow*.jsonl")):
        if path.endswith("_scored.jsonl"):
            continue
        out = Path("results/style") / (Path(path).stem + "_style.jsonl")
        n = 0
        with open(out, "w") as fh:
            for l in open(path):
                d = json.loads(l)
                if not d.get("has_final") or not d["reply"].strip():
                    continue
                fh.write(json.dumps({"id": d["id"], "user": d["user"], "strategy": d["strategy"], "k": d["k"],
                                     "variant": d["variant"], "distance": round(S.distance(d["reply"], d["user"], ex[d["id"]]), 4)}) + "\n")
                n += 1
        print(out, n)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--validate")
    ap.add_argument("--score")
    a = ap.parse_args()
    Path("results/style").mkdir(parents=True, exist_ok=True)
    if a.validate:
        validate(a.validate)
    if a.score:
        score(a.score)
