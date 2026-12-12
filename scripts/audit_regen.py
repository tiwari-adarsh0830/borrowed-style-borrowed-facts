"""Second audit, parts A2 and A4 (prereg/CHANGES.md section 23): do the summaries regenerate?

Every summary whose script runs from files stored on the Mac (no GPU, no spaCy) is produced again
and compared, byte for byte, with the committed file. The committed files are copied to a
temporary folder first; a file that differs is kept aside there and the committed version is put
back. A file counts as regenerated only if the script exited with 0 and rewrote it.
Also: the results sheet is rebuilt and compared (A4); the training sets of section 21 are rebuilt
into a temporary folder from the cached rebuild of the corpus and their checksums compared; files
that are copies of a file in another results folder are compared with that file.
Summaries that cannot be regenerated here are listed with the reason.

Needs the gitignored result folders (results/gen, gen_panza, gen_small, style_judge, ...).
Usage: python scripts/audit_regen.py   -> results/summaries/audit2_regen.json
"""
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

S, G, GP, LB = "results/summaries", "results/gen", "results/gen_panza", "results/labels"
PY = sys.executable
runs = lambda v, m="gptoss20b": " ".join(f"{G}/test_{v}_{m}_rlow_run{r}" for r in (1, 2, 3))
CMDS = [  # (script and arguments, summary files it writes)
    ("extra_checks.py", ["test_extra_checks.json"]),
    ("judge_length_check.py", ["test_style_judge_length_check.json"]),
    ("leak_breakdown.py --split test", ["test_base_leak_breakdown.json"]),
    ("leak_breakdown.py --split dev", ["dev_base_leak_breakdown.json"]),
    ("mask_check.py", ["test_maskcheck.json"]),
    ("panza_firstline.py", ["panza_firstline.json"]),
    ("panza_ownname.py", ["panza_ownname.json"]),
    ("stats_panza.py", ["panza_stats.json"]),
    ("stats_judge.py", ["test_style_judge_stats.json"]),
    ("validate_judge.py", ["style_judge_validation.json"]),
    ("validate_minicheck.py", ["minicheck_validation.json"]),
    ("stats_sampling.py", ["test_sampling_stats.json"]),
    ("stats_fixes.py", ["test_fixes_stats.json"]),
    ("fixes_table.py", ["test_fixes_table.json"]),
    ("stats_faithfulness.py", ["test_faithfulness_stats.json"]),
    ("quoted_checks.py", ["test_quoted_checks.json"]),
    ("signature_only.py", ["test_signature_only.json"]),
    ("signature_tests.py", ["test_signature_tests.json"]),
    ("why_120b.py", ["test_why_120b.json"]),
    ("stats_h4.py", ["test_h4_base_stats.json"]),
    ("stats_h4.py --variant instruct", ["test_h4_instruct_stats.json"]),
    ("stats_h4.py --variant mask", ["test_h4_mask_stats.json"]),
    ("stats_style.py --split test", ["test_style_stats.json"]),
    ("sensitivity_ownname.py", ["test_sensitivity_ownname.json"]),
    ("stats_small.py", ["small_stats.json"]),
    ("stats_cd.py", ["cd_stats.json"]),
    ("user_direction.py", ["test_user_direction.json"]),
    ("card_passthrough.py", ["test_card_passthrough_rebuilt.json"]),
    ("user_level_tests.py", ["test_user_level.json"]),
    ("subject_check.py", ["test_subject_check.json"]),
    ("human_reference.py", ["test_human_reference.json"]),
    ("approp_counts.py", ["test_approp.json"]),
    ("small_types_counts.py", ["small_l0_types.json"]),
    ("fix_breakdown.py", ["test_fix_breakdown.json"]),
    ("second_labeler.py", ["test_second_labeler.json"]),
    (f"stats_multirun.py --base {runs('base')} --mask {runs('mask')} --instruct {runs('instruct')} --out {S}/test_multirun_stats.json", ["test_multirun_stats.json"]),
    (f"audit_detector.py --gen {G}/dev_base_gptoss20b_rlow.jsonl", ["dev_base_gptoss20b_rlow_audit.json"]),
    (f"audit_detector.py --gen {G}/test_base_gptoss20b_rlow_run1.jsonl", ["test_base_gptoss20b_rlow_run1_audit.json"]),
    (f"audit_detector.py --gen {G}/test_base_gptoss120b_rlow_run1.jsonl", ["test_base_gptoss120b_rlow_run1_audit.json"]),
    (f"audit_detector.py --gen {GP}/test_base_gptoss20b_rlow_run1.jsonl --scored {GP}/test_base_gptoss20b_rlow_run1_scored.jsonl --labels {LB}/panza_base_gptoss20b_run1_audit_labels.csv "
     f"--key {LB}/panza_base_gptoss20b_run1_audit_key.jsonl --out {S}/panza_base_gptoss20b_run1_audit.json", ["panza_base_gptoss20b_run1_audit.json"]),
    (f"audit_detector.py --gen {GP}/test_base_gptoss20b_rlow_run1.jsonl --scored {GP}/test_base_gptoss20b_rlow_run1_scored_p1.jsonl --labels {LB}/panza_base_gptoss20b_run1_audit2_labels.csv "
     f"--key {LB}/panza_base_gptoss20b_run1_audit2_key.jsonl --out {S}/panza_base_gptoss20b_run1_audit2.json", ["panza_base_gptoss20b_run1_audit2.json"]),
    (f"leak_types.py --filled {LB}/test_leaktypes_sheet_filled_labels.csv --decisions {LB}/test_leaktypes_decisions_filled.csv", ["test_leak_types.json"]),
] + [(f"compare_variants.py --base {G}/{b} --variant {G}/{v}", [f"{v}_vs_{b}.json"]) for v, b in (
    ("dev_base_gptoss20b_rlow_rep2", "dev_base_gptoss20b_rlow"), ("dev_instruct_gptoss20b_rlow", "dev_base_gptoss20b_rlow"),
    ("dev_instruct_gptoss20b_rlow", "dev_base_gptoss20b_rlow_rep2"), ("dev_mask_gptoss20b_rlow", "dev_base_gptoss20b_rlow"),
    ("dev_mask_gptoss20b_rlow", "dev_base_gptoss20b_rlow_rep2"), ("dev_mask_gptoss20b_rlow", "dev_instruct_gptoss20b_rlow"))]
DEV_STATS = ["dev_base_gptoss20b_rlow", "dev_base_gptoss20b_rlow_rep2", "dev_instruct_gptoss20b_rlow", "dev_mask_gptoss20b_rlow"]   # stats.py writes next to the scored file
NOT_REGENERATED = {   # summary -> why it is not produced again here
    "*_summary.json of the leak scorer (13 files)": "scripts/score_leakage.py runs the detector, which needs spaCy; the numbers in these files are recomputed from the scored rows in scripts/audit_numbers.py",
    "memprobe_*_summary.json (6 files)": "the probe outputs are on burst only; the counts of the two test-set files are recomputed from the stored per-probe rows in scripts/audit_numbers.py; the four dev files only against their stored copy",
    "test_card_*_cards.json (2 files)": "scripts/score_cards.py runs the detector (spaCy); rerun on burst in section 24",
    "test_card_passthrough.json": "made on Dec 2 by a command that was not kept as a script; replaced by test_card_passthrough_rebuilt.json (scripts/card_passthrough.py, section 24) and kept for the record",
    "test_mauve_scores.json": "scripts/mauve_run.py needs the MAUVE package; scores recomputed from the saved features on burst in section 24",
    "cd_dev_select.json": "copy of results/gen_small/dev_cd_select.json, written on burst by scripts/cd_select.py; the dev outputs are on burst only",
}
md5 = lambda p: hashlib.md5(open(p, "rb").read()).hexdigest()
tmp = Path(tempfile.mkdtemp(prefix="audit2_"))
(tmp / "committed").mkdir()
(tmp / "differs").mkdir()
for f in os.listdir(S):
    shutil.copy(f"{S}/{f}", tmp / "committed" / f)
shutil.copy("report/results_sheet.md", tmp / "committed" / "results_sheet.md")
out = {"regenerated_identical": [], "problems": [], "copies_identical": [], "not_regenerated": NOT_REGENERATED}


def check(cmd, name, path):
    """After a command: was `path` rewritten, and is it the committed file?"""
    b = tmp / "committed" / name
    if md5(path) == md5(b):
        return True
    shutil.copy(path, tmp / "differs" / name)
    shutil.copy(b, path)
    out["problems"].append({"cmd": cmd, "file": name, "problem": "differs from the committed file; committed version put back", "kept_at": str(tmp / "differs" / name)})
    return False


for cmd, files in CMDS:
    before = {f: os.stat(f"{S}/{f}").st_mtime_ns for f in files}
    r = subprocess.run(f"{PY} scripts/{cmd}", shell=True, capture_output=True, text=True)
    for f in files:
        if r.returncode != 0:
            out["problems"].append({"cmd": cmd, "file": f, "problem": f"exit code {r.returncode}", "stderr": r.stderr[-300:]})
        elif os.stat(f"{S}/{f}").st_mtime_ns == before[f]:
            out["problems"].append({"cmd": cmd, "file": f, "problem": "the script did not rewrite the file"})
        elif check(cmd, f, f"{S}/{f}"):
            out["regenerated_identical"].append(f)
for s in DEV_STATS:
    cmd, f = f"stats.py --scored {G}/{s}_scored.jsonl", f"{s}_stats.json"
    shutil.copy(f"{G}/{f}", tmp / "committed" / f"gen_{f}")
    r = subprocess.run(f"{PY} scripts/{cmd}", shell=True, capture_output=True, text=True)
    if r.returncode != 0:
        out["problems"].append({"cmd": cmd, "file": f, "problem": f"exit code {r.returncode}"})
    elif md5(f"{G}/{f}") == md5(f"{S}/{f}"):
        out["regenerated_identical"].append(f)
    else:
        shutil.copy(f"{G}/{f}", tmp / "differs" / f)
        shutil.copy(tmp / "committed" / f"gen_{f}", f"{G}/{f}")
        out["problems"].append({"cmd": cmd, "file": f, "problem": "regenerated file differs from the committed summary"})
r = subprocess.run(f"{PY} scripts/robustness_checks.py", shell=True, capture_output=True, text=True)
(out["regenerated_identical"].append("test_robustness.txt") if r.returncode == 0 and r.stdout == open(f"{S}/test_robustness.txt").read()
 else out["problems"].append({"cmd": "robustness_checks.py", "file": "test_robustness.txt", "problem": "printed output differs from the stored text"}))

# training sets of section 21, rebuilt into a temporary folder from the cached rebuild of the corpus
if Path("data/raw/user_emails_rebuild.pkl").exists():
    d = tmp / "data"
    d.mkdir()
    for f in ("pool_texts", "targets_test", "retrieval_test", "targets_dev", "retrieval_dev"):
        shutil.copy(f"data/processed/{f}.jsonl", d / f"{f}.jsonl")
    r = subprocess.run(f"{PY} scripts/build_lora_trainset.py --maildir data/raw/maildir --data {d}", shell=True, capture_output=True, text=True)
    same = r.returncode == 0 and all(md5(d / f) == md5(f"data/processed/{f}") for f in ("lora_train_test.jsonl", "lora_train_dev.jsonl")) \
        and md5(d / "lora_trainset_check.json") == md5(f"{S}/lora_trainset_check.json")
    (out["regenerated_identical"].append("lora_trainset_check.json (and both training files, from the cached rebuild)") if same
     else out["problems"].append({"cmd": "build_lora_trainset.py", "file": "lora_trainset_check.json", "problem": "rebuild differs or failed", "stderr": r.stderr[-300:]}))
else:
    out["not_regenerated"]["lora_trainset_check.json"] = "data/raw/user_emails_rebuild.pkl is not here"

# summaries that are copies of a file in a gitignored results folder
for f in sorted(os.listdir(S)):
    for src in (f"{G}/{f}", f"results/probe/{f.replace('memprobe_', '')}" if f.startswith("memprobe_") else None,
                "results/gen_small/dev_cd_select.json" if f == "cd_dev_select.json" else None):
        if src and os.path.exists(src) and (f.endswith("_summary.json") or f == "cd_dev_select.json"):
            (out["copies_identical"].append(f) if md5(src) == md5(f"{S}/{f}") else out["problems"].append({"file": f, "problem": f"differs from {src}"}))

# A4: the results sheet
r = subprocess.run(f"{PY} scripts/make_results_sheet.py", shell=True, capture_output=True, text=True)
out["results_sheet_regenerates_identical"] = r.returncode == 0 and md5("report/results_sheet.md") == md5(tmp / "committed" / "results_sheet.md")
if not out["results_sheet_regenerates_identical"]:
    shutil.copy("report/results_sheet.md", tmp / "differs" / "results_sheet.md")
    shutil.copy(tmp / "committed" / "results_sheet.md", "report/results_sheet.md")

seen = set(out["regenerated_identical"]) | set(out["copies_identical"]) | {"lora_trainset_check.json"}
out["summaries_not_touched_by_this_script"] = sorted(f for f in os.listdir(S) if f not in seen and not f.startswith("audit2"))
out["counts"] = {"summary_files": len([f for f in os.listdir(S) if not f.startswith("audit2")]), "regenerated_identical": len(out["regenerated_identical"]),
                 "copies_identical": len(out["copies_identical"]), "problems": len(out["problems"])}
json.dump(out, open(f"{S}/audit2_regen.json", "w"), indent=1)
print(json.dumps(out["counts"]), "| results sheet regenerates identical:", out["results_sheet_regenerates_identical"])
for p in out["problems"]:
    print("PROBLEM:", p)
print("not touched here:", out["summaries_not_touched_by_this_script"])
print("temporary folder:", tmp)
