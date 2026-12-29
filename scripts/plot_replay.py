"""Chart of the synthetic cache replay: block hit rate per policy and condition."""
import json
from collections import defaultdict
from pathlib import Path

import numpy as np

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

TEAL, ORANGE, GRAY, INK, MUTED = "#005E73", "#B44316", "#8A8FA3", "#1F2230", "#6B6F80"
plt.rcParams.update({"font.size": 10, "axes.spines.top": False, "axes.spines.right": False,
                     "axes.edgecolor": "#C9CCD6", "axes.labelcolor": INK, "text.color": INK,
                     "xtick.color": MUTED, "ytick.color": INK, "axes.titleweight": "bold",
                     "axes.titlelocation": "left", "axes.titlesize": 12})

runs = json.loads(Path("results/replay.json").read_text())
groups = defaultdict(list)
for r in runs:
    groups[(r["active"], r["capacity"])].append(r)
policies = [("lru", "LRU (drop least recently used)", GRAY), ("twice", "Admit on second use", TEAL),
            ("partition", "Equal share per tenant", ORANGE)]
keys = sorted(groups, key=lambda k: (k[1], k[0]))
fig, ax = plt.subplots(figsize=(8.2, 4.4), layout="constrained")
for y, key in enumerate(keys):
    for j, (name, label, colour) in enumerate(policies):
        hits = 100 * np.array([r[name]["hit"] for r in groups[key]])
        yy = y + (j - 1) * 0.22
        ax.scatter(hits, np.full(len(hits), yy), s=12, color=colour, alpha=0.35, lw=0)
        ax.scatter(hits.mean(), yy, s=70, color=colour, zorder=3, label=label if y == 0 else None)
    means = sorted(((100 * np.mean([r[p[0]]["hit"] for r in groups[key]]), p[1].split(" (")[0]) for p in policies),
                   reverse=True)
    note = f"best: {means[0][1]}" + (f"\n(tied with {means[1][1].lower()})" if means[0][0] - means[1][0] < 0.25 else "")
    ax.text(26.5, y, note, va="center", fontsize=9, color=MUTED)
ax.set_yticks(range(len(keys)), [f"{a} returning users\nper tenant, {c} blocks" for a, c in keys])
ax.set_xlim(0, 34)
ax.set_xlabel("share of prompt blocks found in the cache (%, higher is better)")
ax.grid(axis="x", color="#ECEDF1")
ax.legend(frameon=False, loc="upper center", bbox_to_anchor=(0.45, -0.13), ncol=3)
ax.set_title("No cache policy wins in every condition")
fig.text(0.01, -0.1, "Big dot: mean of 10 made-up traces of 2,000 requests from 4 tenants. Small dots: single traces. "
         "A tie means less than 0.25 points apart.", fontsize=8, color=MUTED)
Path("docs/figures").mkdir(parents=True, exist_ok=True)
fig.savefig("docs/figures/replay.png", dpi=200, bbox_inches="tight")
