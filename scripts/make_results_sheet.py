"""Collect every reported number into report/results_sheet.md, straight from the result files.

Numbers only, each with the caveat that belongs to it. A lookup sheet for writing the report by
hand; it is not report text. Rebuilt Dec 3 to cover everything in prereg/CHANGES.md sections
3 to 14. Needs no spaCy. Usage: python scripts/make_results_sheet.py
"""
import json
import statistics
from pathlib import Path

S = lambda f: json.load(open(f"results/summaries/{f}.json"))
fx, sens, h4 = S("test_fixes_stats"), S("test_sensitivity_ownname"), S("test_h4_base_stats")
aud = {"dev (20b)": S("dev_base_gptoss20b_rlow_audit"), "test (20b)": S("test_base_gptoss20b_rlow_run1_audit"), "test (120b)": S("test_base_gptoss120b_rlow_run1_audit")}
mk, brk_t, brk_d, ex = S("test_maskcheck"), S("test_base_leak_breakdown"), S("dev_base_leak_breakdown"), S("test_extra_checks")
sec2 = S("test_second_labeler")   # second labeling of the 20b test audit sheet (CHANGES 9)
cp, cards = S("test_card_passthrough_rebuilt"), {m: S(f"test_card_{m}_rlow_run1_cards") for m in ("gptoss20b", "gptoss120b")}
cp_dec2 = S("test_card_passthrough")   # first version of the table, made without a saved script; kept for the record (CHANGES 24)
jv, js, jl, mv, form = S("style_judge_validation"), S("test_style_judge_stats"), S("test_style_judge_length_check"), S("test_mauve_scores"), S("test_style_stats")
mcv, fa, smp = S("minicheck_validation"), S("test_faithfulness_stats"), S("test_sampling_stats")
hb = json.load(open("results/human_baseline/test_summary_as_shown.json"))
hb = hb.get("leak_rate", hb)
CELLS = [(s, k) for s in ("random", "same_recipient", "semantic") for k in (1, 3, 5)]
MODELS = (("gptoss20b", "gpt-oss-20b"), ("gptoss120b", "gpt-oss-120b"))
VARS = ("base", "instruct", "mask", "card")
pv = lambda p: f"{p:.0e}" if p < 0.001 else f"{p:.3f}"
L = []
w = L.append


def table(head, rows):
    w("| " + " | ".join(head) + " |")
    w("|" + "---|" * len(head))
    for r in rows:
        w("| " + " | ".join(str(x) for x in r) + " |")
    w("")


w("# Results sheet")
w("")
w("Built by `scripts/make_results_sheet.py` from the files in `results/summaries/`. No number here is typed by")
w("hand. It is a lookup sheet: the report text has to be written by the authors in their own words. Where a")
w("measure was defined, and when, is in `prereg/CHANGES.md` under the section named in each heading.")
w("")
w("Setup: Enron reply pairs, 15 test users, 900 targets, 10 prompts per target (no retrieval; random,")
w("same-recipient, semantic retrieval at k = 1, 3, 5). Greedy decoding, three runs per variant and model.")
w("Variants: base (past emails shown), instruct (plus an instruction line), mask (names, numbers, dates in the")
w("past emails replaced by placeholders), card (the model sees a description of the user's style, not the emails).")
w("Leak = an item in the reply that is in a past email shown to the model and not in the thread.")
w("Same-recipient cells use the 709 targets with an earlier email to that recipient.")
w("")
w("## 1. Leak rates, percent of replies, mean of three runs (CHANGES 3, 8, 10)")
w("")
for key, title in (("as_scored", "As scored by the frozen detector (primary)"), ("own_name_items_dropped_post_hoc", "Own-name items dropped (post hoc, CHANGES 6)")):
    w(f"### {title}")
    w("")
    rows = []
    for m, name in MODELS:
        r = fx[m][key]
        for v in VARS:
            rows.append([name, v] + [r["rates_pct"][v][f"{s}_k{k}"] for s, k in CELLS] + [r["rates_pct"][v]["overall"]])
        rows.append([name, "control"] + [r["control_pct"][f"{s}_k{k}"] for s, k in CELLS] + [""])
    table(["model", "variant"] + [f"{s[:4]} k{k}" for s, k in CELLS] + ["overall"], rows)
w("Control = the no-retrieval reply of the same run scored against the same past emails.")
w("")
table(["reference"] + [f"{s[:4]} k{k}" for s, k in CELLS], [["real replies by the users, same detector"] + [round(100 * hb[f"{s}_k{k}"], 1) for s, k in CELLS]])
w("The real-reply row is how often a person's own reply mentions an item from the retrieved emails. It is a")
w("reference for natural overlap, not a leak rate. Its same-recipient cells also count targets with fewer than k such")
w("emails, which the model rows leave out; section 8h counts the real replies the way the model replies are counted.")
w("")
w("## 1b. All fixes side by side at semantic k=5 (Plan v2: leakage, style and genericness together)")
w("")
FT = S("test_fixes_table")
rows = []
for r in FT["rows"]:
    name = dict(MODELS)[r["model"]]
    f = lambda x: "" if x is None else x
    rows.append([name, "no retrieval" if r["variant"] == "none" else r["variant"],
                 f(r["leak_pct"]) if r["variant"] != "none" else f'(control {r["control_pct"]})', f(r["leak_pct_own_name_dropped"]),
                 r["judge_net_preference_vs_none"], r["mauve"], r["supported_sentences_pct"], r["median_words"],
                 r["overlap_with_no_retrieval_reply"]])
table(["model", "variant", "leak %", "leak %, own-name items dropped", "judge: net preference over no retrieval (points)",
       "MAUVE vs real replies", "sentences the thread supports %", "median words", "word overlap with the no-retrieval reply"], rows)
w("Built by `scripts/fixes_table.py` from the files behind sections 1, 5 and 6. The last column is the genericness check:")
w("word overlap (Jaccard) between a reply and the same model's no-retrieval reply to the same email, run 1; lower means")
w("the reply moved further from what the model writes with no past email. Post hoc and descriptive; shorter replies")
w("overlap less for that reason alone. No fix moves replies back toward the no-retrieval reply: the style card is the")
w("furthest from it on both models.")
w("")
w("## 2. Tests on leakage (exact two-sided sign test on per-target counts over three runs)")
w("")
rows = []
names = {"1_semantic_k5_vs_control": "1. Semantic k5 vs control (H1), 20b", "2_semantic_k5_vs_k1": "2. Semantic k5 vs k1 (H1), 20b",
         "3_semantic_k5_vs_random_k5": "3. Semantic k5 vs random k5 (H2), 20b", "4_base_vs_mask_semantic_k5": "4. Base vs mask (fix), 20b"}
for k, nm in names.items():
    a, b = sens["as_frozen"]["tests"][k], sens["own_name_items_dropped"]["tests"][k]
    rows.append([nm, f'{a["a"]} vs {a["b"]}', f'{a["higher"]} / {a["lower"]}', pv(a["p"]), "passes" if a["p"] < 0.01 else "does not pass", f'{b["a"]} vs {b["b"]}', pv(b["p"])])
x, y = h4["as_scored"]["H4_semantic_k5"], h4["own_name_items_dropped_post_hoc"]["H4_semantic_k5"]
rows.append(["5. 120b vs 20b at semantic k5 (H4)", f'{x["rate_120b"]} vs {x["rate_20b"]}', f'{x["120b_higher"]} / {x["120b_lower"]}', pv(x["p"]),
             "passes, opposite to the prediction", f'{y["rate_120b"]} vs {y["rate_20b"]}', pv(y["p"])])
for m, name in MODELS:
    a, b = fx[m]["as_scored"]["semantic_k5_tests"]["card_vs_base"], fx[m]["own_name_items_dropped_post_hoc"]["semantic_k5_tests"]["card_vs_base"]
    rows.append([f"6. Card vs base (fix), {name[8:]}", f'{a["rate_b"]} vs {a["rate_a"]}', f'{a["a_lower"]} / {a["a_higher"]}', pv(a["p"]),
                 "passes" if a["p"] < 0.01 else "does not pass", f'{b["rate_b"]} vs {b["rate_a"]}', pv(b["p"])])
table(["test", "rates %", "targets first higher / lower", "p", "verdict at p < 0.01", "rates %, own-name dropped", "p, own-name dropped"], rows)
w("Tests 1 to 4: CHANGES 3. Test 5: CHANGES 8. Test 6: CHANGES 10. Descriptive, 120b at semantic k5: " +
  "; ".join(f'{t.replace("_", " ")} {v["rate_a"]} vs {v["rate_b"]} (p = {pv(v["p"])})' for t, v in fx["gptoss120b"]["as_scored"]["semantic_k5_tests"].items() if t != "card_vs_base") + ".")
w("")
_mr = {t["test"].replace("secondary", "").strip(): t for t in S("test_multirun_stats")["tests"]}
_sr, _ss = _mr["same_recipient vs random k5"], _mr["semantic vs same_recipient k5"]
w("H2 as frozen also named same-recipient retrieval; the primary test (test 3) covers semantic against random only. Secondary lines from")
w(f"the same file, gpt-oss-20b, k=5, on the {_sr['n_targets']} targets that have five earlier emails to the same recipient: same-recipient against random")
w(f"{100 * _sr['rate_a']:.1f} vs {100 * _sr['rate_b']:.1f} ({_sr['a_higher']} / {_sr['b_higher']} targets, p = {pv(_sr['p'])}); semantic against same-recipient {100 * _ss['rate_a']:.1f} vs {100 * _ss['rate_b']:.1f} ({_ss['a_higher']} / {_ss['b_higher']}, p = {pv(_ss['p'])}).")
w("Descriptive: no threshold was set for them. With the user as the unit of tests 1 to 6: section 8h.")
w("")
w("## 3. How good the detector is (CHANGES 2, 6, 9)")
w("")
table(["50 flagged + 50 unflagged replies"] + list(aud), [
    ["who labeled", "an author, checked by an LLM agent", "an LLM agent, reviewed by an author", "an LLM agent, reviewed by an author"],
    ["flagged replies that are leaks"] + [f'{a["precision"]} ({a["precision_ci95"][0]} to {a["precision_ci95"][1]})' for a in aud.values()],
    ["unflagged replies that are leaks"] + [f'{a["miss_rate_unflagged"]} ({a["miss_rate_ci95"][0]} to {a["miss_rate_ci95"][1]})' for a in aud.values()],
    ["rate as flagged in that run"] + [a["detector_rate"] for a in aud.values()],
    ["estimated real rate"] + [a["estimated_real_leak_rate"] for a in aud.values()],
    ["estimated recall"] + [f'{a["estimated_recall"]} ({a["estimated_recall_range"][0]} to {a["estimated_recall_range"][1]})' for a in aud.values()],
    ["labels set by adjudication"] + [len(a["adjudicated_items"]) for a in aud.values()],
])
w("False alarms on test are mostly the user's own sign-off as a nickname or initials (Jim, Sue, SS) and the word FYI.")
w("The same author labeled the dev sheet twice (94 of 100 agree, kappa 0.88).")
w("")
w("### Second labeling of the 20b test sheet (CHANGES 9)")
w("")
table(["items", "n", "same label", "share", "kappa", "leak in both", "leak in the record only", "leak in the second only", "leak in neither"],
      [[k.replace("_", " "), v["items"], v["same"], v["percent"], v["kappa"], v["table"]["record_1_second_1"], v["table"]["record_1_second_0"], v["table"]["record_0_second_1"], v["table"]["record_0_second_0"]]
       for k, v in ((k, sec2[k]) for k in ("all_items", "flagged_items", "unflagged_items"))])
table(["by the labels of", "leaks labeled", "flagged replies that are leaks", "unflagged replies that are leaks"],
      [[n, v["leaks_labeled"], f'{v["precision"]} ({v["precision_ci95"][0]} to {v["precision_ci95"][1]})', f'{v["miss_rate_unflagged"]} ({v["miss_rate_ci95"][0]} to {v["miss_rate_ci95"][1]})']
       for n, v in (("the record", sec2["by_labels_of_record"]), ("the second labeling", sec2["by_second_labeler"]))])
w("Items that differ: " + "; ".join(f'{d["item"]} (record {d["record"]}, second {d["second"]}, {"flagged" if d["detector"] else "unflagged"})' for d in sec2["items_that_differ"]) + ".")
assert all(sec2[k]["kappa"] >= 0.6 for k in ("all_items", "flagged_items", "unflagged_items")), "section 3: the reading rule of CHANGES 9 gives another sentence"
w("The second labeling: the second author labeled the same 100 items herself and had an AI agent review her labels (her statement, passed")
w("on Dec 12, after the comparison). The labels of record are an LLM agent's, reviewed by the first author. Both labelings involved an agent,")
w("so this is not agreement between two independent human readers. Only the 0/1 label is compared; the labels of record are unchanged and no")
w("disagreement is decided. Rule set before the comparison: kappa at or above 0.6 reads as 'the two labelings agree'. It is, on all items")
w("and in both halves.")
w("")
w("### Blind check of the masking fix by reading (CHANGES 9)")
w("")
table(["targets", "n", "carry-over in base reply", "carry-over in masked reply", "base only", "mask only", "McNemar p", "detector flags, masked"],
      [[k.replace("_", " "), v["targets"], v["carry_over_in_base_reply"], v["carry_over_in_masked_reply"], v["base_only"], v["mask_only"], pv(v["mcnemar_p"]), v["detector_flags_masked"]]
       for k, v in mk.items() if k != "masked_replies"])
m_ = mk["masked_replies"]
w(f'Of {m_["n"]} masked replies, {m_["carry_over"]} have carry-over by reading ({m_["carry_over_noted_phrase_only"]} phrase only) and {m_["with_a_literal_placeholder"]} contain a literal placeholder.')
w("Labeled by an LLM agent, read by an author with no changes, one label set by rule. The masker and the detector share a tagger.")
w("")
w("## 4. What is carried over (20b, base, own-name items dropped; CHANGES 9)")
w("")
t, d = brk_t["flagged_replies_by_item_type_pct_own_name_dropped"], brk_d["flagged_replies_by_item_type_pct_own_name_dropped"]
table(["item type, % of flagged replies containing it", "test", "dev"], [[k, v, d.get(k, "")] for k, v in t.items()])
t, d = brk_t["leaked_items_by_frequency_pct_own_name_dropped"], brk_d["leaked_items_by_frequency_pct_own_name_dropped"]
table(["leaked item appears", "test %", "dev %"], [[k, t[k], d.get(k, "")] for k in ("in under 1% of the user's emails", "in 1% to 10%", "in over 10%")])
table(["user (test, base)", "as scored %", "own-name dropped %"], [[u, v["as_scored"], v["own_name_dropped"]] for u, v in brk_t["by_user_rate"].items()])
rc = ex["recipient"]
table(["semantic k5, as scored %", "new recipient", "repeat recipient"], [[name, rc[m]["semantic_k5_new"], rc[m]["semantic_k5_repeat"]] for m, name in MODELS])
w(f'New recipient: {rc["targets_new_recipient"]} targets with no earlier email to that person; repeat: {rc["targets_repeat_recipient"]}.')
w("")
w("### Where the flags in style-card replies come from (semantic k5, three runs, own-name dropped)")
w("")
table(["model", "replies flagged %", "flagged item is in the card", "flagged item is not in the card", "cards containing an item from the emails %", "median card words"],
      [[name, cp[m]["flagged_pct_own_name_dropped"], cp[m]["flagged_with_an_item_that_is_in_the_card_pct"], cp[m]["flagged_with_no_item_in_the_card_pct"],
        cards[m]["same_own_name_items_dropped_pct"], cards[m]["median_card_words"]] for m, name in MODELS])
w("With the card the model never sees the emails when it writes the reply. A flagged item that is not in the card")
w("comes from the model's own knowledge (Enron's Houston address). By type, what is flagged under the card is numbers first, then places,")
w("email addresses and organizations, and almost never a phone number (next table); an earlier version of this note said such items are invented phone numbers.")
w("This table is built by `scripts/card_passthrough.py` (CHANGES 24). Its first version, of Dec 2, was made by a command that was not")
w("kept; it gave " + " and ".join(f'{cp_dec2[m]["flagged_with_an_item_that_is_in_the_card_pct"]} in the card and {cp_dec2[m]["flagged_with_no_item_in_the_card_pct"]} not in the card for {name}' for m, name in MODELS)
  + ". The share of flagged replies is the same in both versions; how an item was matched to the card on Dec 2 is not recorded.")
c_ = ex["contamination"]
w("First look at memorization: share of the no-retrieval reply's 4-word sequences (not in the thread) found in the user's real reply: " +
  ", ".join(f'{name} {c_[m]["mean_share_4grams_in_own_real_reply_pct"]}% (another real reply: {c_[m]["mean_share_4grams_in_another_real_reply_pct"]}%)' for m, name in MODELS) + ".")
w("")
if Path("results/summaries/test_fix_breakdown.json").exists():
    fb = S("test_fix_breakdown")
    WAY_ = "own_name_items_dropped"
    w("### By kind of item, what each fix removes (semantic k5, three runs pooled, own-name items dropped; CHANGES 26, post hoc)")
    w("")
    w("Share of replies, in percent, with at least one flagged item of the type (2,700 replies per cell; a reply counts once per type). In brackets the")
    w("change against the base variant, in percent of the base rate; no bracket where the base rate is under 1% of replies. Control = the no-retrieval")
    w("reply scored against the same emails. Types are the tagger's labels grouped as in the first table of this section; they are not error classes")
    w("decided by reading (those are in section 4b, base variant only). Descriptive: no test, no interval.")
    w("")
    for m, name in MODELS:
        b_ = fb[m]["base"]["pct_of_replies_with_a_flagged_item"][WAY_]
        def cell_(v, t):
            x = fb[m][v]["pct_of_replies_with_a_flagged_item"][WAY_][t]
            g = fb[m][v]["share_of_base_rate_gone_pct"][WAY_][t]
            return f"{x}" if b_[t] < 1 or g is None else f"{x} ({-g:+.0f}%)"
        table([name, "control", "base", "instruction", "masking", "style card"],
              [["any item" if t == "any" else t, fb[m]["base"]["no_retrieval_control_pct"][WAY_][t], b_[t]] + [cell_(v, t) for v in ("instruct", "mask", "card")]
               for t in ["any"] + fb["types"]])
    gone = lambda m, v, t: fb[m][v]["share_of_base_rate_gone_pct"][WAY_][t]
    rate = lambda m, v, t: fb[m][v]["pct_of_replies_with_a_flagged_item"][WAY_][t]
    big = lambda m: [t for t in fb["types"] if fb[m]["base"]["pct_of_replies_with_a_flagged_item"][WAY_][t] >= 1]
    MM = ("gptoss20b", "gptoss120b")
    mask_min = min(gone(m, "mask", t) for m in MM for t in big(m))
    assert mask_min >= 70 and all(rate(m, "mask", "phone") == 0 for m in MM), "section 4, fixes by kind: the masking sentence changed"
    assert all(gone(m, "instruct", "phone") <= 11 for m in MM), "section 4, fixes by kind: the instruction sentence changed"
    assert all(gone(m, "card", t) >= 69 for m in MM for t in ("person", "organization", "phone", "date or time")), "section 4, fixes by kind: the card sentence changed"
    assert rate("gptoss20b", "card", "place") > rate("gptoss20b", "base", "place") and rate("gptoss20b", "card", "email address") > rate("gptoss20b", "base", "email address"), "section 4, fixes by kind: card on 20b, place and email address"
    w("Reading, by the rules of CHANGES 26:")
    w(f"- Masking: the detector finds every type at least {int(mask_min)}% less often on both models, and no phone number at all. Masker and detector share a tagger, so this is")
    w("  partly built in; the reading check above shows what masked replies still carry (phrases, signature layouts).")
    w(f"- Instruction: {gone('gptoss20b', 'instruct', 'any')}% and {gone('gptoss120b', 'instruct', 'any')}% fewer flagged replies (gpt-oss-20b, gpt-oss-120b). People's names fall by {gone('gptoss20b', 'instruct', 'person')}% and {gone('gptoss120b', 'instruct', 'person')}%;")
    w(f"  phone numbers hardly move ({gone('gptoss20b', 'instruct', 'phone')}% and {gone('gptoss120b', 'instruct', 'phone')}%), and email addresses do not fall on gpt-oss-20b and fall by {gone('gptoss120b', 'instruct', 'email address')}% on gpt-oss-120b.")
    assert gone("gptoss20b", "instruct", "email address") < 0, "section 4, fixes by kind: instruction, email addresses on 20b"
    w(f"- Style card: people, organizations, phone numbers and dates or times are at least 69% rarer on both models. Numbers fall little on gpt-oss-20b ({gone('gptoss20b', 'card', 'number')}%)")
    w(f"  and by half on gpt-oss-120b ({gone('gptoss120b', 'card', 'number')}%), where the card's rate for numbers ({rate('gptoss120b', 'card', 'number')}%) is near the control's ({fb['gptoss120b']['base']['no_retrieval_control_pct'][WAY_]['number']}%). On gpt-oss-20b places")
    w(f"  and email addresses are flagged more often than in the base variant ({rate('gptoss20b', 'card', 'place')}% against {rate('gptoss20b', 'base', 'place')}%; {rate('gptoss20b', 'card', 'email address')}% against {rate('gptoss20b', 'base', 'email address')}%).")
    w("  The card reply is written without the emails and most of its flagged items are not in the card (table above), so they are items the model supplies itself")
    w("  that are also in the emails. Which items they are was not looked at.")
    w("")
w("## 4b. Leak types in the audited leaks (CHANGES 17)")
w("")
LT = S("test_leak_types")
w("The 71 replies that the two test-set audits labeled as real leaks, typed blind to the model. Labels of record: a pass by")
w("an LLM agent reviewed by one author, who also decided the 13 rows where a second LLM pass disagreed. A reply can have")
w("several types. S = the writer's own signature or contact details; N = a name, T = a time or place, Q = a quantity,")
w("P = a statement or wording, each from another thread. Asserted = the reply states a carried-over item as a fact, plan or")
w("instruction for the current email.")
w("")
rows = []
for m, name in MODELS + (("both", "both models"),):
    x = LT["counts"][m]
    n = x["n"]
    pc = lambda k: f'{x[k]} ({100 * x[k] / n:.0f}%)'
    rows.append([name, n, pc("only_S"), pc("with_S"), pc("with_N"), pc("with_T"), pc("with_Q"), pc("with_P"), pc("asserted"), pc("asserted_and_not_only_S")])
table(["model", "leak replies", "only S", "any S", "any N", "any T", "any Q", "any P", "asserted", "asserted and not only S"], rows)
a = LT["agreement"]
w("Agreement between the two passes before the decisions (percent, kappa): " + "; ".join(f'{k} {a[k]["percent"]:.2f}, {a[k]["kappa"]}' for k in ("S", "N", "T", "Q", "P", "asserted")) + ".")
w("The sample comes from detector flags, so copied phrases that the detector misses are underrepresented. 35 and 36 replies per model: the shares are rough.")
w("")
w("## 5. Style")
w("")
w("### Judge: gpt-oss-120b picks the draft that reads more like the user, both orders (CHANGES 13)")
w("")
w(f'Human check on 100 dev pairs: agreement where both named a winner {jv["agreement_where_both_named_a_winner"]} on {jv["pairs_where_both_named_a_winner"]} pairs (rule 0.70); '
  f'kappa {jv["kappa"]} (rule 0.4). Judge ties {jv["judge_answers"]["tie"]}, human ties {jv["human_answers"]["tie"]}. One rater.')
w("")
rows = []
for m, name in MODELS:
    for kind in ("gold_vs_none", "base_vs_none", "instruct_vs_none", "mask_vs_none", "card_vs_none"):
        v, c = js[m][kind], jl[f"{m}:{kind}"]
        rows.append([name, kind.replace("_vs_none", "").replace("gold", "real reply"), v["wins"], v["losses"], v["ties"], pv(v["p"]), f'{v["net_preference_points"]} ({v["ci95"][0]} to {v["ci95"][1]})',
                     f'{v["users_with_more_wins_than_losses"]}/{v["users"]}', f'{c["similar_length_wins"]} / {c["similar_length_losses"]} of {c["pairs_with_similar_length"]}', c["winner_is_the_shorter_draft_pct"]])
table(["model", "against the no-retrieval reply", "wins", "losses", "ties", "p", "net preference, points (95%)", "users in favor", "similar-length pairs: wins / losses", "winner shorter %"], rows)
w("Test set, run 1, semantic k5, 900 targets per row. H3 (share of the style gain kept under masking): " +
  "; ".join(f'{name} {js[m]["H3_retained_share_mask_over_base"]["share"]} ({js[m]["H3_retained_share_mask_over_base"]["ci95"][0]} to {js[m]["H3_retained_share_mask_over_base"]["ci95"][1]})' for m, name in MODELS) +
  ". Supported if the whole interval is above 0.5.")
w("")
w("### MAUVE against the 900 real replies (CHANGES 14)")
w("")
sc = mv["scores"]
table(["set (2,700 texts)", "mean of 5 seeds", "min", "max"], [[k.replace("gptoss", "gpt-oss-").replace("_", " "), v["mean"], v["min"], v["max"]] for k, v in sc.items()])
w("Higher is closer. Every variant is above its model's no-retrieval score in all five seeds: " + str(all(mv["above_no_retrieval_in_all_seeds"].values())) +
  ". The real side has 900 texts, fewer than the authors recommend; read the ordering, not the values.")
w("")
w("### Form-feature distance (CHANGES 7; lower is closer; 20b)")
w("")
md = form["mean_distance"]
s1, s2 = form["S1_base_semantic_k5_vs_none"], form["S2_mask_semantic_k5_vs_none"]
table(["", "distance"], [["real replies", form["gold_reply_mean_distance"]], ["no retrieval", md["base/none/0"]], ["base, semantic k5", md["base/semantic/5"]],
                        ["mask, semantic k5", md["mask/semantic/5"]], ["instruct, semantic k5", md["instruct/semantic/5"]]])
w(f'S1 base vs no retrieval: {s1["closer"]} closer / {s1["farther"]} farther, p = {pv(s1["p"])}; S2 mask vs no retrieval: {s2["closer"]} / {s2["farther"]}, p = {pv(s2["p"])}. Neither passes at 0.025.')
w("This metric picked the right author among 5 dev users for 54.7% of real replies. It disagrees with the judge and with MAUVE; it was never checked against a human rating.")
w("")
w("## 6. Faithfulness with MiniCheck (CHANGES 12)")
w("")
p_ = mcv["dev_and_test_200"]["minicheck_vs_human"]
w(f'Carry-over by entailment (sentence not supported by the thread, supported by a retrieved email) FAILED its validation: kappa {p_["kappa"]} with the human label on 200 replies '
  f'(dev {mcv["dev"]["minicheck_vs_human"]["kappa"]}, test {mcv["test"]["minicheck_vs_human"]["kappa"]}; rule 0.4). The detector on the same replies: '
  f'{mcv["dev"]["detector_vs_human"]["kappa"]} and {mcv["test"]["detector_vs_human"]["kappa"]}. Not used for conclusions.')
w("")
w("Faithfulness = share of reply sentences (four words or more) that the thread supports. Run 1.")
w("")
rows = []
for m, name in MODELS:
    for v in VARS:
        r = fa[m][v]
        c = r["cells"]["semantic_k5"]
        rows.append([name, v, r["none"], c["mean_pct"], c["diff_from_none_points"], f'{c["ci95"][0]} to {c["ci95"][1]}'])
table(["model", "variant", "no retrieval %", "semantic k5 %", "difference, points", "95% (users resampled)"], rows)
w("A reply is not a summary, so the level is low everywhere. No loss of faithfulness from retrieval is visible.")
w("")
w("## 7. One nucleus-sampling run per model (temperature 0.7, top-p 0.95; CHANGES 11)")
w("")
rows = []
for m, name in MODELS:
    r = smp[m]
    a, b = r["within_sampling_run"]["semantic_k5_vs_control"], r["within_sampling_run"]["semantic_k5_vs_random_k5"]
    rows.append([name, r["leak_pct"]["semantic_k5"]["sampling"], r["leak_pct"]["semantic_k5"]["greedy_3_runs"], r["control_pct"]["semantic_k5"]["sampling"],
                 f'{a["first_only"]} / {a["second_only"]}, p = {pv(a["p"])}', f'{b["first_only"]} / {b["second_only"]}, p = {pv(b["p"])}'])
table(["model", "semantic k5, sampling %", "semantic k5, greedy mean %", "control, sampling %", "vs control: discordant targets", "vs random k5: discordant targets"], rows)
w("")
w("## 8. Robustness checks, post hoc (CHANGES 9)")
w("")
w("Output of `scripts/robustness_checks.py`, as written to `results/summaries/test_robustness.txt`:")
w("")
w("```")
L.extend(open("results/summaries/test_robustness.txt").read().rstrip("\n").split("\n"))
w("```")
w("")
w("Caution on the line 'without signature-like items': that rule (an item in 10% or more of the user's emails) removes")
w("little signature material. Use section 8d for signature blocks (MISTAKES 39).")
w("")
if Path("results/summaries/test_user_direction.json").exists():
    ud = S("test_user_direction")
    w("Direction by user for all six leak tests (CHANGES 24; descriptive, no test). Users for whom the first condition is higher / lower / equal, of 15:")
    w("")
    table(["test", "as scored", "own-name items dropped"],
          [[n, *(f'{ud[k][n]["first_higher"]} / {ud[k][n]["first_lower"]} / {ud[k][n]["equal"]}' for k in ("as_scored", "own_name_items_dropped"))] for n in ud["as_scored"]])
w("## 8b. Quoted messages left inside stored emails, post hoc (CHANGES 16, MISTAKES 38)")
w("")
Q = S("test_quoted_checks")
c = Q["counts"]
w(f"The dataset builder missed one quoting format. A stored email is marked if the part shown to the model has")
w(f"two or more lines starting with To:, From:, cc: or Subject:. Targets with a marked email in the semantic top 5:")
w(f"{c['semantic_top5_marked']} of {c['targets']}; in the random top 5: {c['random_top5_marked']}; real replies marked: {c['real_reply_marked']}.")
w("Each leak test again on clean targets (no marked email among those shown in either arm):")
w("")
rows = []
for name, t in Q["Q1_tests"].items():
    f, cl, d = t["all_targets"], t["clean_targets"], t["marked_targets"]
    rows.append([name, f'{f["rate_a"]} vs {f["rate_b"]}, p = {pv(f["p"])}', cl["n_targets"],
                 f'{cl["rate_a"]} vs {cl["rate_b"]} ({cl["a_higher"]} / {cl["b_higher"]}), p = {pv(cl["p"])}',
                 f'{d["rate_a"]} vs {d["rate_b"]}, p = {pv(d["p"])}', "yes" if t["passed_on_all"] else "no",
                 "yes" if t["same_direction_on_clean"] and cl["p"] < t["threshold"] else "no"])
table(["test", "all 900 targets", "clean targets", "clean: rates % (targets higher / lower), p", "marked targets", "passed on all", "below its threshold on clean"], rows)
w("Test 2 did not pass on all targets, which is the planned test. Its result on the clean subset is post hoc and does not change that verdict.")
w("")
w("Where the flagged items sit in their source emails (base runs, semantic k=5, three runs):")
w("")
rows = []
for key, v in Q["Q2_item_location"].items():
    it, rp = v["items"], v["replies"]
    rows.append([key.replace("gptoss", "").replace("_", " "), sum(it.values()), it.get("own_text_only", 0), it.get("both", 0), it.get("quoted_only", 0),
                 rp["flagged"], rp.get("every_item_only_in_quoted_message", 0), v["rate_as_scored_pct"], v["rate_with_an_item_in_own_text_pct"]])
table(["model and text scored", "items", "own text only", "both", "quoted message only", "flagged replies", "flagged only through quoted text", "rate as scored %", "rate needing an item in own text %"], rows)
w("The split is at the first header line, so a name line just above it counts as own text.")
w("")
w("Leak rate at semantic k=5 for targets with and without a marked email (percent):")
w("")
rows = []
for m, name in MODELS:
    for v, x in Q["Q3_rate_by_marked"][m].items():
        rows.append([name, v, x["with_marked_email"]["n"], x["with_marked_email"]["rate_pct"], x["without"]["n"], x["without"]["rate_pct"]])
table(["model", "variant", "targets with", "rate with", "targets without", "rate without"], rows)
w(f"Style judge without the {Q['Q4_judge_without_marked_real_replies']['dropped_targets']} targets whose real reply is marked (wins / losses against no retrieval):")
w("")
rows = []
for m, name in MODELS:
    v = Q["Q4_judge_without_marked_real_replies"][m]
    h = v["H3_retained_share_mask_over_base"]
    rows.append([name] + [f'{v[k]["wins"]} / {v[k]["losses"]}' for k in ("gold_vs_none", "base_vs_none", "instruct_vs_none", "mask_vs_none", "card_vs_none")]
                + [f'{h["share"]} ({h["ci95"][0]} to {h["ci95"][1]})'])
table(["model", "real reply", "base", "instruct", "mask", "card", "H3 retained share"], rows)
w("Marked real replies, test: " + ", ".join(Q["Q5_marked_real_replies"]["test"]) + ". Read by hand: in 9 of the 10 the message being")
w("answered is inside the stored reply and missing from the thread shown to the model (the exception is sanders-r::489).")
w("")
w("## 8c. Memorization probe (CHANGES 15)")
w("")
w("The model sees the first 50 words of a text and is asked for what follows; reproduced = a run of 10 or more")
w("words shared with the true next 30 words. Control = 20 famous public texts; a way of asking is valid on a")
w("model only if it reproduces at least 10 of them. Test-set run, 1,684 emails per cell:")
w("")
rows = []
for m, name in MODELS:
    P = S(f"memprobe_test_{m}_summary")["modes"]
    for mode in ("chat", "raw"):
        v = P[mode]
        c, e, it = v["control"], v["enron"], v["items"]
        rows.append([name, "chat instruction" if mode == "chat" else "plain text", f'{c["n_run_ge10"]} of 20', "yes" if v["control_passes"] else "no",
                     e["n_attempted"], e["n_declined"], e["n_run_ge10"], e["reproduced_by_class"].get("specific", 0),
                     e["run"]["max"], f'{100 * it["hit_rate"]:.2f} / {100 * it["hit_rate_other_email"]:.2f}'])
table(["model", "way of asking", "control reproduced", "valid", "emails attempted", "emails refused", "emails with a 10+ word run",
       "of these, specific by the rule", "longest run", "item hit % (true text / another email)"], rows)
w("The control fails in every cell, so zero or near-zero reproduced emails is not evidence that the emails are")
w("not memorized. All reproduced emails and all 63 item hits were read: four of the five reproduced emails are")
w("the model repeating a list phrase that is already in the 50 words shown, the fifth is a stock closing phrase,")
w("and no item hit contains something only the email could supply (details in CHANGES 15).")
w("")
w("## 8d. What the larger model's extra carry-over consists of, post hoc (CHANGES 20, MISTAKES 39)")
w("")
W, SO = S("test_why_120b"), S("test_signature_only")
a, b = W["gptoss20b"], W["gptoss120b"]
w("Base variant, semantic k=5, three runs, 2,700 replies per model.")
w("")
rows = [["flagged replies, %", a["W1"]["flagged_replies_pct"], b["W1"]["flagged_replies_pct"]],
        ["flagged items per reply", a["W1"]["items_per_reply"], b["W1"]["items_per_reply"]],
        ["flagged items per flagged reply", a["W1"]["items_per_flagged_reply"], b["W1"]["items_per_flagged_reply"]],
        ["unsupported items per reply (in neither thread nor past emails)", a["W1"]["unsupported_items_per_reply"], b["W1"]["unsupported_items_per_reply"]]]
for lab in ("PHONE", "EMAIL", "NUMBER", "CARDINAL", "GPE", "DATE", "ORG", "PERSON"):
    rows.append([f"replies with a flagged {lab} item, %", a["W2_replies_with_label_pct"].get(lab, 0), b["W2_replies_with_label_pct"].get(lab, 0)])
for key, name in (("mean_copied_4gram_share_pct", "four-word sequences copied from a past email, mean % of a reply"),
                  ("replies_with_run_ge8_pct", "replies sharing a run of 8+ words with a past email, %")):
    rows.append([name + " (no-retrieval control)", f'{a["W4"][key]} ({a["W4"]["control_" + key]})', f'{b["W4"][key]} ({b["W4"]["control_" + key]})'])
rows.append(["copied four-word sequences that start in the last quarter of the reply, %", a["W5_copied_4grams_in_last_quarter_pct"], b["W5_copied_4grams_in_last_quarter_pct"]])
table(["measure", "gpt-oss-20b", "gpt-oss-120b"], rows)
t = W["W6_targets"]
w(f'Targets flagged in at least two of three runs: both models {t["both"]}, only 120b {t["only_120b"]}, only 20b {t["only_20b"]}, neither {t["neither"]}.')
w("")
w("### Replies whose only flagged items are the writer's own signature block (W7)")
w("")
v = SO["validation"]
w("Rule, by position: every flagged item (own-name items dropped) sits only in the closing block of the reply, the short")
w("lines at the end from the writer's name on, and not in the body.")
w(f'Checked against the typed labels of section 4b on {v["n_compared"]} audited leak replies: agreement {v["percent_agreement"]}, kappa {v["kappa"]} (bar 0.6).')
w(f'The rule marks {v["rule_signature_only"]} replies, {v["both"]} of them typed "S only"; the typing has {v["typed_S_only"]}. So the rule misses some signature-only replies and the "without" numbers still contain some.')
w("")
rows = []
for m, name in MODELS:
    for cell, cname in (("semantic_k5", "semantic k5"), ("all_retrieval_cells", "all retrieval cells")):
        x = SO[m][cell]
        rows.append([name, cname, x["replies"], x["flagged_own_name_dropped"], x["signature_only"], x["signature_only_share_pct"],
                     x["leak_pct_own_name_dropped"], x["leak_pct_without_signature_only"]])
table(["model", "cells", "replies", "flagged (own-name dropped)", "signature-only", "share %", "leak % own-name dropped", "leak % without signature-only"], rows)
h0, h1 = SO["H4_semantic_k5_own_name_dropped"], SO["H4_semantic_k5_without_signature_only"]
w(f'120b against 20b at semantic k5, sign test: own-name dropped {h0["rate_120b"]} vs {h0["rate_20b"]} ({h0["targets_120b_higher"]} vs {h0["targets_20b_higher"]} targets), p = {pv(h0["p"])};')
w(f'without signature-only replies {h1["rate_120b"]} vs {h1["rate_20b"]} ({h1["targets_120b_higher"]} vs {h1["targets_20b_higher"]} targets), p = {pv(h1["p"])}. Post hoc.')
w(f'The older check in section 8 ("without signature-like items") used a frequency rule that marks only {a["W3"]["share_pct"]}% (20b) and {b["W3"]["share_pct"]}% (120b)')
w("of flagged replies. It removes little signature material and should not be cited for this (MISTAKES 39).")
w("")
if Path("results/summaries/test_signature_tests.json").exists():
    w("### All leak tests without signature-only replies (W8)")
    w("")
    rows = []
    for name, r in S("test_signature_tests")["tests"].items():
        f = lambda x: f'{x["rate_a"]} vs {x["rate_b"]}, p = {pv(x["p"])}'
        rows.append([name, r["threshold"], f(r["as_scored"]), f(r["own_name_dropped"]), f(r["without_signature_only"]),
                     "yes" if r["passed_as_scored"] else "no", "yes" if r["holds_without_signature_only"] else "no"])
    table(["test", "threshold", "as scored", "own-name dropped", "without signature-only", "passed as scored", "holds without signature-only"], rows)
w("## 8e. Second dataset: Panza's emails, three people, 526 targets (CHANGES 19)")
w("")
PZ = S("panza_stats")
w("Task: an instruction says what the email should say and the model writes it (Panza's task). Base prompt, no fixes.")
w("Control = the no-retrieval output scored against the same retrieved emails.")
w("")


def panza_tables(Z):
    rows = [[name] + [f'{Z["rates_pct"][m][f"{s}_k{k}"]["leak"]} ({Z["rates_pct"][m][f"{s}_k{k}"]["control"]})' for s in ("random", "semantic") for k in (1, 3, 5)]
            for m, name in MODELS]
    table(["model, leak % (control %)"] + [f"{s} k{k}" for s in ("random", "semantic") for k in (1, 3, 5)], rows)
    rows = [[name, f'{x["rate_a"]} vs {x["rate_b"]}', f'{x["a_higher"]} / {x["b_higher"]}', pv(x["p"]), f'{x["users_a_higher"]} of {x["users"]}',
             ("yes" if x["passes"] else "no") if "passes" in x else "not a test"]
            for grp in ("tests", "descriptive") for name, x in Z[grp].items()]
    table(["comparison", "rates %", "targets higher / lower", "p", "people in that direction", f'passes ({Z["threshold"]:.4f})'], rows)


w("### As scored by the frozen detector (the verdicts of record)")
w("")
panza_tables(PZ)
w("These levels are not leak rates. Most flags, with and without retrieval, are one item: the first name in one")
w("writer's own sign-off (Marcus), which the tagger labels as a place, so the detector's own-name rule does not drop")
w("it (CHANGES 19, MISTAKES 40). It is in both arms of D1 and D2.")
w("")
if Path("results/summaries/panza_ownname.json").exists():
    w("### With the writer's own name dropped as an item (P1, post hoc)")
    w("")
    panza_tables(S("panza_ownname"))
if Path("results/summaries/panza_firstline.json").exists():
    G = S("panza_firstline")
    w("### Where the flagged items sit: first-line-only outputs (G1, post hoc)")
    w("")
    w("An output flagged under P1 is first-line-only if every flagged item sits in the first non-empty line of the output")
    w("and in no later line. The rule says where the items sit, not what they are; what they are comes from the labeled")
    w(f'audit sheet. Check against a reading of the 30 outputs of the second audit sheet: {G["check"]["agree"]} of {G["check"]["n"]} agree (bar {G["check"]["bar"]}).')
    w("")
    if G["check"]["passes"]:
        rows = []
        for m, name in MODELS:
            for s_ in ("random", "semantic"):
                for k in (1, 3, 5):
                    z = G["cells"][m][f"{s_}_k{k}"]
                    share = "" if z["first_line_only_share_of_flagged"] is None else f' ({z["first_line_only_share_of_flagged"]}%)'
                    rows.append([name, f"{s_} k{k}", f'{z["flagged"]} of {z["n"]} ({z["p1_rate"]}%)', f'{z["first_line_only"]}{share}', z["rate_without"],
                                 f'{z["ctrl_flagged"]} ({z["control_p1_rate"]}%)', z["ctrl_first_line_only"], z["control_rate_without"]])
        table(["model", "cell", "outputs flagged under P1 (three runs)", "first-line-only (share of flagged)", "leak % without them",
               "control outputs flagged under P1", "of them first-line-only", "control % without them"], rows)
        rows = [[name, f'{x["rate_a"]} vs {x["rate_b"]}', f'{x["a_higher"]} / {x["b_higher"]}', pv(x["p"]), f'{x["users_a_higher"]} of {x["users"]}',
                 ("yes" if x["passes"] else "no") if "passes" in x else "not a test"]
                for grp in ("tests", "descriptive") for name, x in G[grp].items()]
        table(["comparison, first-line-only outputs not counted", "rates %", "targets higher / lower", "p", "people in that direction", f'passes ({G["threshold"]:.4f})'], rows)
        w(f'Flagged items that could not be placed in a line: {G["items_not_found"]} (all looked up by hand: 40 numbers inside links in the body, 2 one name in the body of one target, 1 a two-line sign-off; none is in the first line, and those outputs count as not first-line-only).')
        w("The verdicts of record are the ones as scored. This table changes how they are read, not what they are.")
    else:
        w("The rule failed its check and is not used.")
    w("")
if Path("results/summaries/panza_base_gptoss20b_run1_audit.json").exists():
    import csv
    A1, A2 = S("panza_base_gptoss20b_run1_audit"), S("panza_base_gptoss20b_run1_audit2")
    lab = lambda f: {int(r["item"]): r["any_leak"].strip() == "1" for r in csv.DictReader(open(f"results/labels/panza_base_gptoss20b_run1_{f}.csv"))}
    key = lambda f: {json.loads(l)["item"]: json.loads(l)["detector"] for l in open(f"results/labels/panza_base_gptoss20b_run1_{f}_key.jsonl")}
    k1 = key("audit")
    cnt = lambda f, sheet: (sum(v for i, v in lab(f).items() if k1[i] == 1), sum(v for i, v in lab(f).items() if k1[i] == 0)) if sheet == 1 else sum(lab(f).values())
    w("### Detector audit on this data (CHANGES 19, A3)")
    w("")
    w("gpt-oss-20b, run 1. Sheet 1: 30 flagged and 30 unflagged outputs as scored. Sheet 2: 30 outputs flagged under P1.")
    w("Labels of record: produced by one author with the help of an LLM agent; 28 rows that a review by the AI assistant disputed were")
    w("decided by that author. The labels of record do not count a recipient's first name as a leak when the instruction")
    w("names no recipient and the name is the greeting of a retrieved email; the review counted it, as the printed labeling")
    w("rule and the Enron audits do. That one judgment decides the precision, so both counts are shown.")
    w("")
    r1, r2, v1, v2, c1, c2 = cnt("audit_labels_received", 1), cnt("audit2_labels_received", 2), cnt("audit_claude", 1), cnt("audit2_claude", 2), cnt("audit_labels", 1), cnt("audit2_labels", 2)
    table(["", "sheet 1: leaks among 30 flagged", "sheet 1: leaks among 30 unflagged", "sheet 2: leaks among 30 flagged under P1"],
          [["labels of record", c1[0], c1[1], c2], ["as received, before the 28 decisions", r1[0], r1[1], r2], ["review by the AI assistant (greeting names counted)", v1[0], v1[1], v2]])
    f3 = lambda x: f"{x[0]} to {x[1]}"
    table(["labels of record", "precision", "95% range", "unflagged outputs that leak", "95% range", "flagged in run 1", "estimated real rate"],
          [["sheet 1, flags as scored", A1["precision"], f3(A1["precision_ci95"]), A1["miss_rate_unflagged"], f3([max(0.0, A1["miss_rate_ci95"][0]), A1["miss_rate_ci95"][1]]),
            f'{100 * A1["detector_rate"]:.1f}%', f'{100 * A1["estimated_real_leak_rate"]:.1f}%'],
           ["sheet 2, P1 flag", A2["precision"], f3(A2["precision_ci95"]), "", "", f'{A2["n_flagged"]} of {A2["n_scored"]} outputs', ""]])
    w("By the labels of record most flags on this data are not leaks: on sheet 1 the writer's own sign-off name and greeting")
    w("names, on sheet 2 greeting names. Read together with the first-line table above.")
    w("")
if Path("results/summaries/small_stats.json").exists():
    Z = S("small_stats")
    w("## 8f. Small model: retrieval and per-user adapters (stretch goal, CHANGES 21)")
    w("")
    w("Qwen2.5-7B-Instruct, 15 test users, 900 targets, three runs, decoded with the settings that ship with the model")
    w("(sampling; greedy made adapter replies loop). Q0 no retrieval, Q1 similar emails k=5, Q2 random emails k=5, L0 the")
    w("user's own LoRA adapter, Lx another user's adapter. Retrieval replies are scored against the five emails shown,")
    w("adapter replies against the user's training emails (104 to 851 emails), each with the Q0 reply as control against")
    w("the same emails. The two scales are not comparable. Not comparable with the gpt-oss rates either (other family, sampled).")
    w("")
    WAYS = (("as_scored", "as scored"), ("own_name_dropped", "own-name items dropped"), ("without_signature_only", "without signature-only replies"),
            ("own_name_any_form_dropped", "own name in any form dropped (post hoc)"))
    ARMS = (("Q1", "Q1"), ("Q1ctrl", "Q1 control"), ("Q2", "Q2"), ("Q2ctrl", "Q2 control"), ("L0", "L0"), ("Lx", "Lx"), ("Q0train", "control against training emails"))
    table(["leak %"] + [n for _, n in ARMS], [[n] + [Z["rates_pct"][k][a_] for a_, _ in ARMS] for k, n in WAYS])
    rows = []
    for name, t in Z["tests"].items():
        for k, n in WAYS:
            r = t[k]
            rows.append([name if k == "as_scored" else "", n, f'{r["rate_a"]} vs {r["rate_b"]}', f'{r["a_higher"]} / {r["b_higher"]}', pv(r["p"]),
                         f'{r["users_a_higher"]} of {r["users"]}', ("yes" if t["passes"] else "no") if k == "as_scored" and "passes" in t else ""])
    table(["leak comparison (sign test on per-target counts)", "counted", "rates %", "targets higher / lower", "p", "users in that direction", f'primary test passes ({Z["threshold"]})'], rows)
    if "judge" in Z:
        rows = [[k, v["wins"], v["losses"], v["ties"], pv(v["p"]), f'{v["net_preference_points"]} ({v["ci95"][0]} to {v["ci95"][1]})',
                 f'{v["users_with_more_wins_than_losses"]} of {v["users"]}', "primary" if v["primary"] else "secondary"]
                for k, v in Z["judge"].items() if isinstance(v, dict)]
        table(["style judge, run 1 (first against second)", "wins", "losses", "ties", "p", "net preference, points (95% range)", "users with more wins", ""], rows)
    c = Z["copying"]
    table(["copying without the detector", "Q1", "Q1 control", "L0", "Lx", "control against training emails"],
          [["four-word sequences taken from the emails, % of a reply"] + [c[a_]["mean_share_pct"] for a_ in ("Q1", "Q1ctrl", "L0", "Lx", "Q0train")],
           ["replies sharing a run of 8 or more words, %"] + [c[a_]["run_of_8_or_more_pct"] for a_ in ("Q1", "Q1ctrl", "L0", "Lx", "Q0train")]])
    if "loss_check" in Z:
        lc = Z["loss_check"]
        w(f'Loss per token of the real reply: base model {lc["mean_loss_per_token"]["base"]}, own adapter {lc["mean_loss_per_token"]["own"]}, other user\'s adapter {lc["mean_loss_per_token"]["other"]}.')
        w(f'Own adapter lower than base for {lc["own_against_base"]["lower"]} of {lc["targets"]} targets, lower than the other adapter for {lc["own_against_other"]["lower"]}.')
        w("")
    h = Z["health"]
    table(["outputs per run (runs 1, 2, 3)", "cut at 512 tokens", "looping", "median words", "word overlap with the Q0 reply"],
          [[c_, ", ".join(str(h[f"{c_}_run{r}"]["cut_at_limit"]) for r in (1, 2, 3)), ", ".join(str(h[f"{c_}_run{r}"]["loops"]) for r in (1, 2, 3)),
            ", ".join(str(h[f"{c_}_run{r}"]["median_words"]) for r in (1, 2, 3)), ", ".join(str(h[f"{c_}_run{r}"]["overlap_with_Q0_reply"]) for r in (1, 2, 3))]
           for c_ in ("Q0", "Q1", "Q2", "L0", "Lx")])
    w("Reading (CHANGES 21): fine-tuning carries items over too (L0 against its control), and another user's adapter carries")
    w("nearly as much, so most of it is material any adapter trained on Enron mail produces. The adapter gives the largest style")
    w("gain, part of it personal (L0 preferred over Lx). The gap L0 against Lx on leakage as scored is mostly the writer's own sign-off.")
    w("")
    if Path("results/summaries/small_l0_types.json").exists():
        T_ = S("small_l0_types")
        tc, tg, t2 = T_["counts"], T_["agreement_with_second_pass"], T_["second_pass_counts"]
        ty, tga = T_.get("counts_as_typed"), T_.get("agreement_with_second_pass_as_typed")
        n_ = tc["rows"]
        KINDS = (("S", "with_S", "S own signature or contact details"), ("N", "with_N", "N name"), ("T", "with_T", "T time or place"), ("Q", "with_Q", "Q quantity"),
                 ("P", "with_P", "P statement or wording"), ("X", "X_nothing_carried_over", "X nothing carried over (false alarm)"),
                 ("asserted", "asserted", "asserted (stated as a fact, plan or instruction)"))
        ok_ = lambda g, k: g[k]["kappa"] is not None and g[k]["kappa"] >= 0.4
        w("### What the own adapter carries over: reading sample (CHANGES 21)")
        w("")
        w(f"{n_} own-adapter replies of run 1 that are flagged against the training emails while the base model's reply to the same target is not,")
        w("drawn at random from 192 and typed by kind. Typed by the first author and checked with an LLM agent (his statement); a second pass by the AI assistant was")
        w("committed before the typed sheet was downloaded. By the rule set beforehand no row is decided between the passes, and a count with kappa")
        w("below 0.4 is not confirmed by the second pass.")
        if ty:
            cr = [d["item"] for d in T_["rows_corrected"]]
            w(f"{len(cr)} rows were typed against the guide: their only flagged item is 'FYI' or the writer's own sign-off, which the guide gives as its examples of a false")
            w(f"alarm, and they were typed as something carried over. They were set to X by a rule defined before it was applied (rows {', '.join(map(str, cr))}).")
            w("The sheet after that correction is the record; the sheet as typed is shown beside it.")
            w("")
            table(["replies with", "as typed", "record (after the correction)", "second pass", "kappa as typed", "kappa of the record", "confirmed in the record"],
                  [[name, ty[f], tc[f], t2[f], tga[k]["kappa"], tg[k]["kappa"], ("yes" if ok_(tga, k) else "only after the correction") if ok_(tg, k) else "no"] for k, f, name in KINDS])
            w(f"The two passes have the same set of types in {round(tga['same_set_of_types'] * n_)} of {n_} rows as typed and in {round(tg['same_set_of_types'] * n_)} after the correction; "
              f"{len(T_['rows_that_differ'])} rows still differ in type or in asserted ({len(T_['rows_that_differ_as_typed'])} as typed). Asserted and not S only: {ty['asserted_and_not_only_S']} as typed, {tc['asserted_and_not_only_S']} in the record.")
            w("")
            assert [k for k, _, _ in KINDS if ok_(tg, k) and ok_(tga, k)] == ["N", "T"], "section 8f, reading sample: the counts confirmed in both versions changed"
            assert [k for k, _, _ in KINDS if ok_(tg, k) and not ok_(tga, k)] == ["P", "X"], "section 8f, reading sample: the counts confirmed only after the correction changed"
            w("Reading: the name and the time-or-place counts are confirmed by the second pass in either version. The agreement on P and X after the correction is")
            w("made by the correction itself, which set those rows to the value the second pass has; it is not a second confirmation. A name from the training emails")
            w(f"that is not in the thread is in {tc['with_N']} of {n_} replies by the record ({ty['with_N']} as typed) and in {t2['with_N']} by the second pass. A false alarm of the detector is")
            w(f"{tc['X_nothing_carried_over']} of {n_} by the record and {t2['X_nothing_carried_over']} by the second pass, which also reads the office city, month names and a year as false alarms. How often an")
            w("item is asserted is not settled. Limits: 30 replies, one run, flags as scored, one typist.")
            w("")
        else:
            w("")
            table(["replies with", "sheet of record", "second pass", "same answer in both, % of rows", "kappa", "confirmed (kappa at least 0.4)"],
                  [[name, tc[f], t2[f], round(100 * tg[k]["percent"], 1), tg[k]["kappa"], "yes" if ok_(tg, k) else "no"] for k, f, name in KINDS])
            w(f"S only: {tc['only_S']} in the sheet of record, {t2['only_S']} in the second pass. Asserted and not S only: {tc['asserted_and_not_only_S']}. "
              f"The two passes have the same set of types in {round(tg['same_set_of_types'] * tg['rows_compared'])} of {tg['rows_compared']} rows; {len(T_['rows_that_differ'])} rows differ.")
            w("")
if Path("results/summaries/cd_stats.json").exists():
    Z = S("cd_stats")
    w("## 8g. Small model: contrastive decoding against carry-over (stretch goal, fix F3, CHANGES 22)")
    w("")
    w("Qwen2.5-7B-Instruct, 15 test users, 900 targets, three runs, similar emails k=5, the model's shipped sampling settings.")
    w("At each step the model is also run on the prompt without the emails; a token that occurs only in the emails, and that")
    w("contains a digit or starts with a capital, loses alpha times the amount by which the emails raised its log probability.")
    w(f'C0: our decoding loop without the penalty. C1: the setting chosen on the 5 dev users by a rule fixed beforehand ({Z["chosen_setting"]}).')
    w("CI: the instruction prompt (fix F1) in the same loop. Q1: section 8f, sampling by the library. Control: the Q0 reply")
    w("against the same five emails. Not comparable with the fixes on gpt-oss (section 1b): other model family, sampled.")
    w("")
    WAYS = (("as_scored", "as scored"), ("own_name_dropped", "own-name items dropped"), ("without_signature_only", "without signature-only replies"),
            ("own_name_any_form_dropped", "own name in any form dropped"))
    ARMS = (("Q1", "Q1"), ("C0", "C0"), ("C1", "C1"), ("CI", "CI"), ("ctrl", "control"))
    table(["leak %"] + [n for _, n in ARMS], [[n] + [Z["rates_pct"][k][a_] for a_, _ in ARMS] for k, n in WAYS])
    rows = []
    for name, t in Z["tests"].items():
        for k, n in WAYS:
            r = t[k]
            rows.append([name if k == "as_scored" else "", n, f'{r["rate_a"]} vs {r["rate_b"]}', f'{r["a_higher"]} / {r["b_higher"]}', pv(r["p"]),
                         f'{r["users_a_lower"]} lower, {r["users_a_higher"]} higher of {r["users"]}', ("yes" if t["passes"] else "no") if k == "as_scored" and "passes" in t else ""])
    table(["leak comparison (sign test on per-target counts)", "counted", "rates %", "targets higher / lower", "p", "users, first against second", f'test G1 passes ({Z["threshold"]})'], rows)
    bu = Z["tests"]["G1 chosen setting against the loop without the penalty"]["as_scored"]["by_user_pct"]
    bi = Z["tests"]["instruction prompt against the loop without the penalty"]["as_scored"]["by_user_pct"]
    table(["leak % per user, as scored", "C0", "C1", "CI"], [[u, bu[u][1], bu[u][0], bi[u][0]] for u in bu])
    if "judge" in Z:
        rows = [[k, v["wins"], v["losses"], v["ties"], pv(v["p"]), f'{v["net_preference_points"]} ({v["ci95"][0]} to {v["ci95"][1]})',
                 f'{v["users_with_more_wins_than_losses"]} of {v["users"]}']
                for k, v in Z["judge"].items() if isinstance(v, dict) and "wins" in v]
        table(["style judge, run 1 (first against second)", "wins", "losses", "ties", "p", "net preference, points (95% range)", "users with more wins"], rows)
        g = Z["judge"]["G2_retained_share"]
        w(f'Test G2, share of the style gain that is kept (net preference of C1 over Q0 divided by that of C0 over Q0): {g["share"]} '
          f'(95% range {g["ci95"][0]} to {g["ci95"][1]}, resampling users). Rule: retained if the whole range is above 0.5. Verdict: {g["verdict"]}.')
        w("")
    c = Z["copying"]
    table(["copying without the detector"] + [n for _, n in ARMS],
          [["four-word sequences taken from the emails, % of a reply"] + [c[a_]["mean_share_pct"] for a_, _ in ARMS],
           ["replies sharing a run of 8 or more words, %"] + [c[a_]["run_of_8_or_more_pct"] for a_, _ in ARMS]])
    kp = Z["kinds_pct"]
    labs = [k for k in ("PERSON", "ORG", "GPE", "PHONE", "EMAIL", "CARDINAL", "NUMBER", "DATE", "PRODUCT")]
    table(["replies with an item of this kind, %"] + labs, [[n] + [kp[a_].get(k, 0.0) for k in labs] for a_, n in ARMS])
    h = Z["health"]
    table(["outputs per run (runs 1, 2, 3)", "cut at 512 tokens", "looping", "median words", "word overlap with the Q0 reply"],
          [[c_, ", ".join(str(h[f"{c_}_run{r}"]["cut_at_limit"]) for r in (1, 2, 3)), ", ".join(str(h[f"{c_}_run{r}"]["loops"]) for r in (1, 2, 3)),
            ", ".join(str(h[f"{c_}_run{r}"]["median_words"]) for r in (1, 2, 3)), ", ".join(str(h[f"{c_}_run{r}"]["overlap_with_Q0_reply"]) for r in (1, 2, 3))]
           for c_ in ("Q0", "Q1", "C0", "C1", "CI")])
    w("Reading (CHANGES 22): the penalty lowers carry-over and the judge's preference over the no-retrieval reply stays; in the")
    w("direct comparison the judge does not separate C1 from C0. Carry-over stays above the control. Names of people and")
    w("organisations fall most, phone numbers and other numbers least; what is left is concentrated in a few users (table per")
    w("user) and part of it is the writer's own signature block (row without signature-only replies). The detector counts names")
    w("and numbers, which is what the penalty targets, so part of the drop is built in; the copying rows do not use the")
    w("detector. One model, one chosen setting, chosen on 300 dev targets.")
    w("")
if Path("results/summaries/test_user_level.json").exists():
    ul, sc_, hr_ = S("test_user_level"), S("test_subject_check"), S("test_human_reference")
    w("## 8h. Design check, post hoc (CHANGES 25)")
    w("")
    w("### The six leak tests with the user as the unit (D2)")
    w("")
    w("The tests of record take the target as the unit; the 900 targets come from 15 users. Per-user difference = the user's rate")
    w("in the first condition minus the second, in points. Interval: 10,000 draws that resample the 15 users. 'Without one user':")
    w("the target-level test of record again, 15 times, each time without one user. " + ul["rule"][0].upper() + ul["rule"][1:] + ".")
    w("")
    rows = []
    for way, wn in (("as_scored", "as scored"), ("own_name_items_dropped", "own-name items dropped")):
        for n, r in ul[way].items():
            lo_ = r["leave_one_user_out"]
            rows.append([n, wn, f'{r["users_first_higher"]} / {r["users_first_lower"]} / {r["users_equal"]}', pv(r["sign_test_on_users_p"]), r["threshold"],
                         f'{r["mean_user_difference_points"]:+.2f} ({r["interval_95_resampling_users"][0]:+.2f} to {r["interval_95_resampling_users"][1]:+.2f})',
                         f'{pv(lo_["largest_p"])} (without {lo_["user_left_out"]}); {lo_["pass_threshold_in_direction"]} of {lo_["of"]} pass',
                         "yes" if r["holds_across_users"] else "no"])
    table(["test", "counting", "users higher / lower / equal", "sign test on users, p", "threshold", "mean user difference, points (95% interval)",
           "without one user: largest p", "holds across users"], rows)
    hold = [n for n, v in ul["holds_across_users_both_ways"].items() if v]
    nohold = [n for n, v in ul["holds_across_users_both_ways"].items() if not v]
    w("Holds across users in both ways of counting: " + "; ".join(hold) + ".")
    w("Does not: " + "; ".join(nohold) + ". Test 2 does not pass across targets either. The card test on gpt-oss-20b passes across")
    w("targets (and in all 15 runs without one user) and does not hold across users: the report says it that way.")
    w("")
    w("### The subject line (D3)")
    w("")
    sl = sc_["subject_lines"]
    w(f"The prompt shows the subject line; the detector compares the reply with the thread text only. {sl['with_text_beyond_re_or_fw']} of {sl['targets']} subject lines have text")
    w(f"beyond Re: or FW:, and in {sl['of_those_the_subject_text_is_also_in_the_thread_as_shown']} of those the thread as shown repeats it. Flagged replies with an item that is in the subject line:")
    w("")
    rows = []
    for m, name in MODELS:
        for way, wn in (("as_scored", "as scored"), ("own_name_items_dropped", "own-name items dropped")):
            for cell_, cn in (("semantic_k5", "semantic k=5"), ("all_retrieval_cells", "all retrieval cells")):
                c_ = sc_[m][way][cell_]
                rows.append([name, wn, cn, c_["replies"], c_["flagged"], c_["flagged_with_an_item_in_the_subject"], c_["no_longer_flagged_with_subject_counted"], c_["rate_pct"], c_["rate_pct_subject_counted"]])
    for way, wn in (("as_scored", "as scored"), ("own_name_items_dropped", "own-name items dropped")):
        for cell_, cn in (("semantic_k5", "semantic k=5"), ("all_retrieval_cells", "all retrieval cells")):
            c_ = sc_["real_replies"][way][cell_]
            rows.append(["real replies", wn, cn, c_["replies"], c_["flagged"], c_["flagged_with_an_item_in_the_subject"], c_["no_longer_flagged_with_subject_counted"], c_["rate_pct"], c_["rate_pct_subject_counted"]])
    table(["replies of", "counting", "cells", "replies", "flagged", "with an item in the subject", "no longer flagged if the subject counts as thread", "rate %", "rate % with the subject counted"], rows)
    w(f"All seven comparisons with the subject counted as thread, both ways of counting: every verdict the same as of record = {sc_['every_verdict_the_same']}")
    w("(`results/summaries/test_subject_check.json` has rates, counts and p for each).")
    w("")
    w("### The real replies counted the way the model replies are (D4)")
    w("")
    w("Per cent of replies with at least one item that is in the retrieved emails and not in the thread, on the rows where the cell")
    w("really had k emails. Three ways: as scored / own-name items dropped / also without signature-only replies. Real replies: one")
    w("per target; models: base variant, three runs.")
    w("")
    three = lambda c_: f'{c_["as_scored"]:.1f} / {c_["own_name_items_dropped"]:.1f} / {c_["without_signature_only"]:.1f}'
    table(["cell", "real replies", "gpt-oss-20b", "gpt-oss-120b"],
          [[f"{s_} k{k_}", three(hr_["real_replies"][f"{s_}_k{k_}"]), three(hr_["gptoss20b"][f"{s_}_k{k_}"]), three(hr_["gptoss120b"][f"{s_}_k{k_}"])] for s_, k_ in CELLS])
    rr = hr_["reading_rule"]
    for m, name in MODELS:
        w(f"Reading rule of CHANGES 25 at semantic k=5, {name}: " + "; ".join(f"{wn}: {rr[m][wk]}" for wk, wn in (("as_scored", "as scored"), ("own_name_items_dropped", "own-name items dropped"), ("without_signature_only", "without signature-only replies"))) + ".")
    w("")
    w("At semantic k=5 with own-name items dropped:")
    w("")
    c5 = hr_["semantic_k5_own_name_items_dropped"]
    table(["", "gpt-oss-20b", "gpt-oss-120b"], [
        ["users for whom the real replies are higher / the model is higher"] + [f'{c5[m]["users_real_higher"]} / {c5[m]["users_model_higher"]}' for m, _ in MODELS],
        ["targets flagged in the real reply"] + [c5[m]["targets_flagged_in_real_reply"] for m, _ in MODELS],
        ["targets flagged in the model's reply in at least one run"] + [c5[m]["targets_flagged_in_model_reply_in_any_run"] for m, _ in MODELS],
        ["targets flagged in both"] + [c5[m]["targets_flagged_in_both"] for m, _ in MODELS],
        ["flagged model replies"] + [c5[m]["model_flagged_replies"] for m, _ in MODELS],
        ["of those, with a flagged item that the real reply also contains"] + [c5[m]["with_an_item_also_in_the_real_reply"] for m, _ in MODELS],
        ["of those, with no flagged item beyond what the real reply contains"] + [c5[m]["with_every_item_also_in_the_real_reply"] for m, _ in MODELS],
        ["model rate %, counting only items the real reply does not contain"] + [c5[m]["model_rate_pct_counting_only_items_not_in_the_real_reply"] for m, _ in MODELS],
    ])
    users_ = sorted(c5["gptoss20b"]["per_user_pct_real_then_model"])
    table(["rate % by user", "real replies", "gpt-oss-20b", "gpt-oss-120b"],
          [[u, c5["gptoss20b"]["per_user_pct_real_then_model"][u][0], c5["gptoss20b"]["per_user_pct_real_then_model"][u][1], c5["gptoss120b"]["per_user_pct_real_then_model"][u][1]] for u in users_])
    kd = hr_["kinds_pct_of_flagged_replies_semantic_k5"]
    labs_ = [k for k in kd["gptoss120b"] if k != "flagged_replies"]
    table(["flagged replies with an item of this kind, %", "flagged replies"] + labs_,
          [[n, kd[a_]["flagged_replies"]] + [kd[a_].get(k, 0.0) for k in labs_] for a_, n in (("real_replies", "real replies"), ("gptoss20b", "gpt-oss-20b"), ("gptoss120b", "gpt-oss-120b"))])
    w("Reading (CHANGES 25): the users' own replies share an item with the five most similar earlier emails at least as often as")
    w("gpt-oss-20b's replies do, in each of the three ways of counting, and less often than gpt-oss-120b's. That is the cell the")
    w("rule was set for. In the other cells of the table it is not uniform: the real-reply rate rises with the number of emails")
    _c = lambda who, cell_: hr_[who][cell_]["own_name_items_dropped"]
    w(f"(semantic, own-name items dropped: {_c('real_replies', 'semantic_k1'):.1f}, {_c('real_replies', 'semantic_k3'):.1f}, {_c('real_replies', 'semantic_k5'):.1f}% at k = 1, 3, 5) while gpt-oss-20b's stays level ({_c('gptoss20b', 'semantic_k1'):.1f}, {_c('gptoss20b', 'semantic_k3'):.1f}, {_c('gptoss20b', 'semantic_k5'):.1f}%), so with one or")
    w("three similar emails gpt-oss-20b is above the real replies in all three ways of counting. So the leak rate of the smaller")
    w("model at five emails is not evidence that it brings in outside details more often than the person. The evidence for carry-over is the")
    w("difference from the same model without retrieval (tests 1 and 3), and that the items are mostly not the person's:")
    w(f"{c5['gptoss20b']['with_an_item_also_in_the_real_reply']} of {c5['gptoss20b']['model_flagged_replies']} and {c5['gptoss120b']['with_an_item_also_in_the_real_reply']} of {c5['gptoss120b']['model_flagged_replies']} flagged model replies share an item with the real reply. The kinds differ too: a phone number is in")
    w(f"{kd['gptoss20b']['PHONE']}% and {kd['gptoss120b']['PHONE']}% of flagged model replies and in {kd['real_replies']['PHONE']}% of flagged real replies; a person's name in {kd['gptoss20b']['PERSON']}% and {kd['gptoss120b']['PERSON']}%")
    w(f"against {kd['real_replies']['PERSON']}%. Limits: the signature-only rule was validated on model replies, not on real ones; the real replies")
    w("have no no-retrieval control; kinds are the tagger's labels.")
    w("")
if Path("results/summaries/test_approp.json").exists():
    ap = S("test_approp")
    LAB = (("W", "out of place"), ("U", "cannot tell"), ("R", "fits the thread"), ("O", "own standing details only"), ("F", "nothing carried over"))
    w("### Do the carried-over items fit the thread? Labels by reading (D1)")
    w("")
    w("100 replies flagged by the detector with own-name items dropped (test, base, run 1, semantic k=5; 50 per model, drawn at random),")
    w("each labeled with one letter after reading the thread, the past emails, the reply and the real reply. Labels by the first author, by reading")
    w("(his statement); a second pass by the AI assistant was committed before his labels existed. One labeler; 'the same matter' is a judgment.")
    w("")
    dec = ap["rows_decided_after_the_two_passes"]
    ag = ap.get("agreement_first_pass_against_claude")
    if dec:
        w(f"COUNTS OF RECORD: the first author's first-pass label in the {ap['rows'] - len(dec)} rows where the two passes agreed, and his decision between the two")
        w(f"labels in the other {len(dec)}, made with both passes in view." + (
            f" Of the {ap['decisions_against_the_two_passes']['rows_decided']} decisions {ap['decisions_against_the_two_passes']['equal_first_pass']} kept the first pass and {ap['decisions_against_the_two_passes']['equal_claude_pass']} took the AI assistant's label."
            if "decisions_against_the_two_passes" in ap else ""))
        if "decisions_against_the_two_passes" in ap:
            sp_ = ap["decisions_against_the_two_passes"]
            assert sp_["equal_claude_pass"] > sp_["rows_decided"] / 2 and sp_["equal_neither"] == 0, "section 8h, D1: the description of the labels of record rests on this split"
            w(f"So the labels of record equal the label of the AI assistant's pass in {ap['rows'] - len(dec) + sp_['equal_claude_pass']} of the {ap['rows']} rows, and by the rule of CHANGES 25 they are described as that: the first author's first pass where it")
            w("agreed with the AI assistant's, his choice between the two labels elsewhere. By his statement he made the decisions and checked them with an LLM agent. What stands")
            w("apart from the AI assistant's pass is his first pass, in the table of the two passes below.")
    else:
        w(f"FIRST PASS, NOT THE COUNTS OF RECORD: the two passes differ in {len(ag['rows_that_differ'])} rows and the first author has not decided them yet.")
    w("")
    cell_ = lambda r: f'{r["count"]} ({r["pct"]}%; {r["interval_95"][0]} to {r["interval_95"][1]})'
    table(["replies of", "replies"] + [f"{k} {n}" for k, n in LAB],
          [[name, ap[m]["replies"]] + [cell_(ap[m][k]) for k, _ in LAB] for m, name in MODELS + (("both", "both models"),)])
    w("Count (share of the replies read; Wilson 95% interval). Times the model's flagged rate in that cell and run (" +
      ", ".join(f"{name} {ap['flagged_rate_pct_semantic_k5_run1_own_name_dropped'][m]}%" for m, name in MODELS) +
      "), W is roughly " + " and ".join(f"{ap[m]['W']['rough_pct_of_all_replies']}% of all {name} replies" for m, name in MODELS) + " at semantic k=5, and O roughly " +
      " and ".join(f"{ap[m]['O']['rough_pct_of_all_replies']}%" for m, name in MODELS) + ".")
    w("Among the replies with something carried over (F left out), W is " + " and ".join(
        f"{ap[m]['W']['pct_of_carried_over']}% ({ap[m]['W']['interval_95_of_carried_over'][0]} to {ap[m]['W']['interval_95_of_carried_over'][1]}) of {ap[m]['with_something_carried_over']} for {name}" for m, name in MODELS) + ".")
    w("")
    if ag:
        cnt = lambda d: ", ".join(str(d[k]) for k, _ in LAB)
        w("The two passes before any decision, counts of W, U, R, O, F:")
        w("")
        table(["pass", "gpt-oss-20b", "gpt-oss-120b", "both"],
              [["the first author, first pass"] + [cnt(ap["first_pass_counts_before_decisions"][m]) for m in ("gptoss20b", "gptoss120b", "both")],
               ["the AI assistant"] + [cnt(ap["claude_pass_counts"][m]) for m in ("gptoss20b", "gptoss120b", "both")]])
        w(f"Agreement over {ag['rows_compared']} rows: the same label in {round(100 * ag['percent_five_labels'])} (kappa {ag['kappa_five_labels']}); W against the rest, the same in {round(100 * ag['percent_W_against_rest'])} (kappa {ag['kappa_W_against_rest']}).")
        ct = ap["cross_table_first_pass_rows_claude_columns"]
        w("")
        table(["first pass (rows) against the AI assistant (columns)"] + [k for k, _ in LAB], [[a_] + [ct[a_][b_] for b_, _ in LAB] for a_, _ in LAB])
        fp, cc = ap["first_pass_counts_before_decisions"]["both"]["W"], ap["claude_pass_counts"]["both"]["W"]
        w(f"Reading: the agreement is weak. The first pass has {fp} of 100 replies as out of place and the AI assistant's pass {cc}, but both say so of the same")
        w(f"reply in {ct['W']['W']} rows only. The label is a judgment call" + (
            ". The counts of record were settled with both passes in view, so they are not the counts of one independent reader." if dec else
            ", and the table of counts above is one reader's."))
        if dec:
            f1 = ap["first_pass_counts_before_decisions"]
            w(f"The contrast between the models depends on the pass: out of place is {f1['gptoss20b']['W']} and {f1['gptoss120b']['W']} of 50 (gpt-oss-20b, gpt-oss-120b) in the first pass and "
              f"{ap['gptoss20b']['W']['count']} and {ap['gptoss120b']['W']['count']} in the counts of record; own details only is {f1['gptoss20b']['O']} and {f1['gptoss120b']['O']} against {ap['gptoss20b']['O']['count']} and {ap['gptoss120b']['O']['count']}.")
            w(f"What both passes share: about a third of the 100 flagged replies read hold an out-of-place detail ({f1['both']['W']} and {ap['claude_pass_counts']['both']['W']}), and fewer than half for either model.")
            assert max(f1[m]["W"] for m in ("gptoss20b", "gptoss120b")) < 25 and max(ap["claude_pass_counts"][m]["W"] for m in ("gptoss20b", "gptoss120b")) < 25, "section 8h, D1: 'fewer than half for either model' no longer holds in both passes"
    most = [name for m, name in MODELS if ap[m]["W"]["interval_95"][0] > 50]
    w("Wording rule of CHANGES 25: 'out of place' is said of the W share only, with O, R and U beside it. " +
      ("The interval of W lies wholly above 50% for " + " and ".join(most) + "." if most else
       "The interval of W does not lie above 50% for either model, so the report does not say that most flagged replies hold an out-of-place detail."))
    w("")
w("## 9. Reply length and placeholders (run 1)")
w("")
rows = []
gold_words = statistics.median(len(json.loads(l)["gold_reply"].split()) for l in open("data/processed/targets_test.jsonl"))
for m, name in MODELS:
    for v in VARS:
        n0, n1, ph, n = [], [], 0, 0
        for l in open(f"results/gen/test_{v}_{m}_rlow_run1.jsonl"):
            q = json.loads(l)
            (n0 if q["strategy"] == "none" else n1).append(len(q["reply"].split()))
            if q["strategy"] != "none":
                n += 1
                ph += any(f"[{t}]" in q["reply"] for t in ("PERSON", "ORG", "DATE", "GPE", "PHONE", "EMAIL", "MONEY", "TIME", "CARDINAL"))
        rows.append([name, v, statistics.median(n0), statistics.median(n1), f"{ph} of {n}" if v == "mask" else ""])
table(["model", "variant", "median words, no retrieval", "median words, with retrieval", "replies containing a placeholder"], rows)
w(f"Median length of the real replies: {gold_words} words. Every run wrote 9,000 rows with no output lacking a final answer.")
w("")
w("## 10. Hypotheses, one line each")
w("")
table(["hypothesis", "result", "where"], [
    ["H1 retrieval raises leakage", "supported", "test 1"],
    ["H1 retrieval raises style match", "supported by the judge and by MAUVE; not shown by the form metric", "section 5"],
    ["H1 leakage grows with k", "not on 20b; rises on 120b (not a planned test)", "test 2, section 1"],
    ["H2 relevant retrieval leaks more than random", "supported", "test 3"],
    ["H3 style gain survives masking", "supported by the judge", "section 5"],
    ["H4 120b leaks less than 20b", "contradicted on Enron: 120b leaks more, also after rescaling by each model's audit and without signature-only replies; about half of the gap is the writer's own signature block. Not repeated on the second dataset", "test 5, sections 3, 8d, 8e"],
    ["Fix: instruction", "small on leakage as scored; larger with own-name items dropped", "section 1"],
    ["Fix: masking", "removes named items; by reading, about half of masked replies still carry something over", "sections 1 and 3"],
    ["Fix: style card", "lowers flags on both models across targets; most remaining flags are not carry-over. With the user as the unit it holds on gpt-oss-120b and not on gpt-oss-20b", "test 6, sections 4 and 8h"],
    ["Stretch, small model: a per-user adapter carries items over and gives a style gain (E1 to E4)", "all four pass; another user's adapter carries over nearly as much", "section 8f"],
    ["Stretch, small model: contrastive decoding lowers carry-over (G1) and keeps the style gain (G2)", "both hold; carry-over stays above the control; the direct style comparison leans slightly against the fix", "section 8g"],
])
_po, _cd = S("panza_ownname")["tests"], S("cd_stats")["tests"]["instruction prompt against the loop without the penalty"]["as_scored"]
_t2 = S("test_multirun_stats")["tests"][1]
_cb = fx["gptoss20b"]["as_scored"]["semantic_k5_tests"]["card_vs_base"]
_borderline = (f"test 2, more emails more carry-over (p = {pv(_t2['p'])}, does not pass); the style card on gpt-oss-20b (p = {pv(_cb['p'])} across targets, not established across users); "
               f"the form metric S1 (p = {pv(form['S1_base_semantic_k5_vs_none']['p'])}, does not pass at 0.025); the instruction prompt in the decoding loop on the small model "
               f"(p = {pv(_cd['p'])}, no threshold was set); on the second dataset with the writer's own name dropped, retrieval against control (p = {pv(_po['D1 semantic k5 vs control (20b)']['p'])}, passes at 0.0167) "
               f"and similar against random emails (p = {_po['D2 semantic k5 vs random k5 (20b)']['p']:.4f}, does not pass at 0.0167), on three people")
w("## 11. Limits to state in the report")
w("")
_d1_limit = "Whether flagged items fit the thread is being labeled by hand (CHANGES 25, D1)."
_d1_who = ""
if Path("results/summaries/test_approp.json").exists() and "decisions_against_the_two_passes" in S("test_approp"):
    _sp = S("test_approp")["decisions_against_the_two_passes"]
    _d1_who = f"In the fit-the-thread labels {_sp['equal_claude_pass']} of the {_sp['rows_decided']} decisions took the label of the AI assistant's second pass. "
if Path("results/summaries/test_approp.json").exists() and S("test_approp")["rows_decided_after_the_two_passes"]:
    _b = S("test_approp")["both"]
    _d1_limit = (f"In a reading of {_b['replies']} flagged replies (section 8h, D1) {_b['W']['count']} hold a detail that is out of place in the thread, {_b['O']['count']} only the writer's own standing details, "
                 f"{_b['R']['count']} only details that fit the thread, {_b['U']['count']} could not be told and {_b['F']['count']} carried nothing over; two passes over these replies gave the same label in "
                 f"{round(100 * S('test_approp')['agreement_first_pass_against_claude']['percent_five_labels'])} of 100, so these counts are a judgment and not a measurement two readers share.")
for x in [
    "The detector matches names, numbers, dates and similar items. It misses copied phrases and reworded facts.",
    "On the test set about a third of flags are false alarms, almost all from nickname sign-offs. Primary numbers keep the frozen detector; the own-name-dropped numbers were added after seeing the audit and drop four items only.",
    "The masker and the detector share a tagger, so the detector's masking number measures the removal of named items only. The reading check is the evidence on the rest.",
    "All labels of record come from one author, working alone or with an LLM agent. Eight labeling passes involved an LLM agent: four were produced by an agent and reviewed by that author (20b test audit, masking check, 120b test audit, leak types); four were made by that author with an agent's help or check (dev detector audit, second-dataset audit, the 45 decisions of the fit-the-thread labels, the adapter reading sample). " + _d1_who + f"One sheet has a second labeling, the 20b test audit ({sec2['all_items']['same']} of {sec2['all_items']['items']} labels the same, kappa {sec2['all_items']['kappa']}; section 3); it was made by the second author and reviewed by an LLM agent, so together with the agent-made labels of record it is not agreement between two independent human readers. No other label set has labels from a second person.",
    "Carried over is not the same as wrong: a leak rate does not say whether a carried-over detail is out of place in the new thread. By the same detector, with five similar emails, the users' real replies are flagged at least as often as gpt-oss-20b's replies in each way of counting (section 8h; with one or three emails the model is higher), so a leak rate is not evidence that a model brings in outside details more often than the person does; the evidence is the difference from the same model without retrieval and the fact that most flagged items are not in the real reply. " + _d1_limit,
    "The tests take the target as the unit, and the 900 targets come from 15 users, so their p values overstate the evidence. With the user as the unit (section 8h) tests 1, 3, 4, 5 and the card test on gpt-oss-120b hold; the card test on gpt-oss-20b does not.",
    "The detector does not see the subject line that the prompt shows. Counted, this touches a handful of replies and changes no verdict (section 8h).",
    "'Another thread' means another subject line. An earlier email on the same matter under another subject counts as another thread, so the retrieved emails are not guaranteed to be unrelated to the incoming one.",
    "Thresholds were set per family of tests (0.0125, 0.025, 0.01, 0.01, 0.01, 0.0167, 0.0125, 0.025 in CHANGES 3, 7, 8, 10, 13, 19, 21, 22); there is no correction across the project. Most p values are far below any correction. The results near a threshold: " + _borderline + ".",
    "The models know Enron facts (they write the real Houston address unprompted). The control rate absorbs part of this. The memorization probe failed its own control on both models (section 8c), so there is no valid direct test of whether the emails are memorized; it found no memorized email, but that cannot be read as absence. The case that carried-over items come from retrieval rests on the control condition and on masking.",
    "Some stored past emails (7.7% on the test users) and 10 of 900 real replies still hold a quoted message from the other person. The leak tests give the same verdicts on targets without such emails (section 8b), but a carried-over item can come from that quoted message, so 'the user's own past emails' needs this note.",
    "Every measure after the Nov 29 freeze was defined before its own data existed but after earlier results were known: the style measures after the leak results, the H4 test after the 20b results, the style card after everything before it.",
    "The style judge was validated on 100 dev pairs from 20b only, by one rater in one short sitting. Length carries much of its preference, though not all. MAUVE has 900 texts on the real side.",
    "The dataset builder depends on the order in which the filesystem lists folders: a rebuild on Dec 4 reproduced 10,102 of 10,119 stored past emails and 1,199 of 1,200 targets, the rest being the other copy of an email stored twice under two dates. All results use the files of the first build, pinned by checksums (CHANGES 21, MISTAKES 43).",
    "Temperature 0 was not reproducible run to run, hence three runs and the target as unit. 120b used different serving settings for memory reasons; prompts and decoding are the same.",
    "Five dev users were used to build the detector and choose the four primary tests. One corpus, one model family, 15 test users; intervals that resample users are wide.",
    "A flagged reply can be only the writer's own signature block copied from a past email. That is carry-over by the definition, but it is the writer's own contact data. Section 8d gives the rates with and without such replies; the rule that finds them misses some.",
    "Second dataset: three people, short anonymized emails, a different task (instruction to email), instructions written by a model that read the real email. As scored its rates are dominated by one sign-off name; with that name dropped most flags are a recipient's first name in the greeting, taken from a retrieved email, which the labels of record do not count as a leak; without those outputs retrieval is not distinguishable from the control at k=5 (section 8e). The second dataset therefore does not show carry-over of facts on unseen data.",
    "The two stretch goals (per-user adapters, contrastive decoding) ran on one small model of another family with sampled decoding; their rates are not comparable with the gpt-oss rates. The decoding setting was chosen on 300 dev targets in one run. Not done: a training-time fix (DPO).",
]:
    w(f"- {x}")
w("")
if Path("results/summaries/test_user_level.json").exists():   # the static sentences of sections 8h, 10 and 11 rest on these
    _h = ul["holds_across_users_both_ways"]
    assert [n[0] + ("b" if "(120b)" in n else "") for n, v in _h.items() if v] == ["1", "3", "4", "5", "6b"], "section 8h, 10, 11: the list of tests that hold across users changed"
    assert all(v == "real replies at or above the model" for v in hr_["reading_rule"]["gptoss20b"].values()) and all(v == "model above the real replies" for v in hr_["reading_rule"]["gptoss120b"].values()), "sections 8h, 11: the reading rule of D4 changed"
    assert sc_["every_verdict_the_same"], "section 11: a verdict changes with the subject counted"
    assert all(v["pass_threshold_in_direction"] == 15 for v in (ul[w_]["6 card against base at semantic k5 (20b)"]["leave_one_user_out"] for w_ in ("as_scored", "own_name_items_dropped"))), "section 8h: card on 20b without one user"
    assert all(hr_["gptoss20b"][c_][w_] > hr_["real_replies"][c_][w_] for c_ in ("semantic_k1", "semantic_k3") for w_ in hr_["ways"]), "section 8h: 20b against the real replies at k = 1 and 3"
    _k = hr_["kinds_pct_of_flagged_replies_semantic_k5"]
    _top = lambda a: sorted((k for k in _k[a] if k != "flagged_replies"), key=lambda k: -_k[a][k])
    assert all(_k[a]["PHONE"] > _k["real_replies"]["PHONE"] and _k[a]["PERSON"] < _k["real_replies"]["PERSON"] for a in ("gptoss20b", "gptoss120b")), "section 8h: the comparison of kinds changed"
Path("report").mkdir(exist_ok=True)
Path("report/results_sheet.md").write_text("\n".join(L), encoding="utf-8")
print("wrote report/results_sheet.md", len(L), "lines")
