"""The three figures of the report, drawn at the width of one column (3.03 in) so that no text
is scaled down in the PDF. Nothing is computed here: every value is read from a result file.

  fig_leak_by_k.pdf   leak rate by number of past emails; from report/results_sheet.md, section 1,
                      "As scored by the frozen detector" (built from results/summaries/)
  fig_fixes.pdf       leak rate against the judge's style preference for each variant;
                      from results/summaries/test_fixes_table.json
  fig_users.pdf       difference in leak rate per user for the seven comparisons of the planned
                      tests; from results/summaries/test_user_level.json ("as_scored")

Usage: python scripts/make_report_figure.py [output folder]   (default report/paper)
"""
import json
import os
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

OUT = sys.argv[1] if len(sys.argv) > 1 else "report/paper"
os.makedirs(OUT, exist_ok=True)
W = 3.03                                    # column width of the ACL style, inches
BASE, SMALL = 8, 7                          # font sizes in points at final size
plt.rcParams.update({"font.size": BASE, "axes.labelsize": BASE, "axes.titlesize": BASE, "xtick.labelsize": SMALL,
                     "ytick.labelsize": SMALL, "legend.fontsize": SMALL, "pdf.fonttype": 42, "axes.spines.top": False,
                     "axes.spines.right": False, "axes.linewidth": 0.6, "xtick.major.width": 0.6, "ytick.major.width": 0.6})
MODELS = (("gptoss20b", "gpt-oss-20b"), ("gptoss120b", "gpt-oss-120b"))

# ---- Figure 1: leak rate by number of past emails
lines = open("report/results_sheet.md", encoding="utf-8").read().split("\n")
i = next(k for k, l in enumerate(lines) if l.startswith("### As scored by the frozen detector"))
rows = {}
for l in lines[i:i + 16]:
    c = [x.strip() for x in l.strip("|").split("|")]
    if len(c) >= 11 and c[0].startswith("gpt-oss") and c[1] in ("base", "control"):
        rows[(c[0], c[1])] = [float(x) for x in c[2:11]]   # rand k1,k3,k5, same k1,k3,k5, sema k1,k3,k5
assert len(rows) == 4, rows.keys()
K = [1, 3, 5]
fig, axes = plt.subplots(1, 2, figsize=(W, 2.05), sharey=True)
for ax, (_, m) in zip(axes, MODELS):
    b, c = rows[(m, "base")], rows[(m, "control")]
    ax.plot(K, b[6:9], "o-", color="black", ms=3.5, lw=1, label="similar emails")
    ax.plot(K, b[3:6], "s-", color="0.45", ms=3.5, lw=1, label="same recipient")
    ax.plot(K, b[0:3], "^-", color="0.65", ms=3.5, lw=1, label="random emails")
    ax.plot(K, c[6:9], "o--", color="black", mfc="white", ms=3.5, lw=1, label="no emails (control)")
    ax.set_title(m)
    ax.set_xticks(K)
    ax.set_xlim(0.6, 5.4)
    ax.grid(axis="y", lw=0.3, color="0.85")
axes[0].set_ylabel("replies flagged (%)")
axes[0].set_ylim(0, 33)
fig.supxlabel("past emails in the prompt", fontsize=BASE, y=0.215)
h, lab = axes[0].get_legend_handles_labels()
fig.legend(h, lab, ncol=2, loc="lower center", frameon=False, columnspacing=1.2, handlelength=2.2, borderaxespad=0.1)
fig.subplots_adjust(left=0.14, right=0.985, top=0.9, bottom=0.41, wspace=0.08)
fig.savefig(f"{OUT}/fig_leak_by_k.pdf")
plt.close(fig)

# ---- Figure 2: leak rate against style preference, per variant
T = {(r["model"], r["variant"]): r for r in json.load(open("results/summaries/test_fixes_table.json"))["rows"]}
NAME = {"none": "no emails", "base": "no fix", "instruct": "instruction", "mask": "masking", "card": "description"}
# where each label sits relative to its point: (dx in points, dy in points, horizontal alignment)
PLACE = {("gptoss20b", "none"): (5, 0, "left"), ("gptoss20b", "base"): (5, -1, "left"), ("gptoss20b", "instruct"): (5, 2, "left"),
         ("gptoss20b", "mask"): (5, 0, "left"), ("gptoss20b", "card"): (-5, 2, "right"),
         ("gptoss120b", "none"): (5, 0, "left"), ("gptoss120b", "base"): (0, -9, "center"), ("gptoss120b", "instruct"): (-5, 3, "right"),
         ("gptoss120b", "mask"): (-5, 2, "right"), ("gptoss120b", "card"): (5, -3, "left")}
fig, axes = plt.subplots(2, 1, figsize=(W, 2.5), sharex=True)
for ax, (mk, m) in zip(axes, MODELS):
    for v in ("none", "base", "instruct", "mask", "card"):
        r = T[(mk, v)]
        x = r["control_pct"] if v == "none" else r["leak_pct"]
        y = r["judge_net_preference_vs_none"]
        ax.plot([x], [y], "o", ms=4.5, color="black", mfc="white" if v == "none" else "black")
        dx, dy, ha = PLACE[(mk, v)]
        ax.annotate(NAME[v], (x, y), xytext=(dx, dy), textcoords="offset points", ha=ha, va="center", fontsize=SMALL)
    ax.set_xlim(0, 34)
    ax.set_ylim(-10, 88)
    ax.set_yticks([0, 25, 50, 75])
    ax.grid(lw=0.3, color="0.85")
    ax.text(0.985, 0.08, m, transform=ax.transAxes, ha="right", va="bottom", fontsize=BASE)
axes[1].set_xlabel("replies flagged (%)")
fig.supylabel("style preference over the\nreply without emails (points)", fontsize=BASE, x=0.005, ha="left", ma="center")
fig.subplots_adjust(left=0.2, right=0.985, top=0.985, bottom=0.15, hspace=0.1)
fig.savefig(f"{OUT}/fig_fixes.pdf")
plt.close(fig)

# ---- Figure 3: the planned comparisons, one dot per user
U = json.load(open("results/summaries/test_user_level.json"))["as_scored"]
LABEL = ["similar emails − no emails", "five emails − one email", "similar − random emails", "masking − no fix",
         "120b − 20b", "description − no fix, 20b", "description − no fix, 120b"]
assert len(U) == len(LABEL) == 7 and [k[0] for k in U] == list("1234566"), list(U)
fig, ax = plt.subplots(figsize=(W, 2.05))
ax.axvline(0, color="0.4", lw=0.6)
for row, (k, v) in enumerate(U.items()):
    d = [v["user_difference_points"][u] for u in sorted(v["user_difference_points"])]
    assert len(d) == 15, (k, len(d))
    off = [(j - 7) * 0.035 for j in range(15)]                       # fixed vertical spread, same user order in every row
    ax.plot(d, [row + o for o in off], "o", ms=2.6, color="0.55", mew=0, zorder=2)
    lo, hi = v["interval_95_resampling_users"]
    ax.plot([lo, hi], [row, row], "-", color="black", lw=1.3, zorder=3)
    ax.plot([v["mean_user_difference_points"]], [row], "|", color="black", ms=9, mew=1.6, zorder=4)
ax.set_yticks(range(7))
ax.set_yticklabels(LABEL)
ax.set_ylim(6.5, -0.5)
ax.set_xlim(-56, 50)
fig.text(0.5, 0.012, "difference in flagged replies, per user (points)", ha="center", va="bottom", fontsize=BASE)
ax.tick_params(axis="y", length=0)
ax.spines["left"].set_visible(False)
ax.grid(axis="x", lw=0.3, color="0.85")
fig.subplots_adjust(left=0.46, right=0.975, top=0.985, bottom=0.21)
fig.savefig(f"{OUT}/fig_users.pdf")
plt.close(fig)
print("wrote fig_leak_by_k.pdf, fig_fixes.pdf, fig_users.pdf in", OUT)
