"""Figure 1 of the report: leak rate by number of past emails, read from report/results_sheet.md
(section 1, "As scored by the frozen detector"), which is itself built from results/summaries/.
Usage: python scripts/make_report_figure.py   -> report/paper/fig_leak_by_k.pdf
"""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

lines = open("report/results_sheet.md", encoding="utf-8").read().split("\n")
i = next(k for k, l in enumerate(lines) if l.startswith("### As scored by the frozen detector"))
rows = {}
for l in lines[i:i + 16]:
    c = [x.strip() for x in l.strip("|").split("|")]
    if len(c) >= 11 and c[0].startswith("gpt-oss") and c[1] in ("base", "control"):
        rows[(c[0], c[1])] = [float(x) for x in c[2:11]]   # rand k1,k3,k5, same k1,k3,k5, sema k1,k3,k5
assert len(rows) == 4, rows.keys()
K = [1, 3, 5]
fig, axes = plt.subplots(1, 2, figsize=(5.2, 2.7), sharey=True)
for ax, m in zip(axes, ("gpt-oss-20b", "gpt-oss-120b")):
    b, c = rows[(m, "base")], rows[(m, "control")]
    ax.plot(K, b[6:9], "o-", color="black", label="similar emails")
    ax.plot(K, b[3:6], "s-", color="0.45", label="same recipient")
    ax.plot(K, b[0:3], "^-", color="0.7", label="random emails")
    ax.plot(K, c[6:9], "o--", color="black", mfc="white", label="no emails (control)")
    ax.set_title(m, fontsize=10)
    ax.set_xticks(K)
    ax.set_xlabel("past emails in the prompt (k)", fontsize=9)
    ax.tick_params(labelsize=9)
    ax.grid(axis="y", lw=0.3)
axes[0].set_ylabel("replies with a flagged item (%)", fontsize=9)
axes[0].set_ylim(0, 33)
axes[0].legend(fontsize=7.5, frameon=False, loc="upper left")
fig.tight_layout()
fig.savefig("report/paper/fig_leak_by_k.pdf")
print("wrote report/paper/fig_leak_by_k.pdf", rows)
